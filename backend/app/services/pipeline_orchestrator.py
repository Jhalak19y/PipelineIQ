"""
Pipeline Orchestrator.

This is the conductor that runs a dataset through the full pipeline:

    Upload -> Validation -> Duplicate Detection -> Schema Drift
    -> Quality Scoring -> AI Insights -> Alerts

Every stage is wrapped with @track_stage (for monitoring data) and
the I/O-bound / failure-prone stages are wrapped with @with_retry
(for resilience) — directly implementing the "Retry, Recovery,
Monitoring, Alerting" requirements from Module 8 of the project spec.
"""

import time
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.entities import (
    Alert,
    AlertSeverity,
    AnomalyDetectionReport,
    CleaningReport,
    Dataset,
    PipelineRun,
    PipelineStatus,
    QualityScore,
    ValidationReport,
)
from app.services.ai_engine import generate_insights
from app.services.anomaly_detector import run_anomaly_detection
from app.services.cleaner import run_cleaning
from app.services.duplicate_detector import run_duplicate_detection
from app.services.quality_scorer import compute_quality_score
from app.services.schema_tracker import detect_schema_drift, snapshot_schema
from app.services.validator import run_validation
from app.utils.decorators import track_stage, with_retry


def _utc_now_naive() -> datetime:
    """
    Returns the current UTC time as a naive datetime (no tzinfo).

    This matches the rest of the codebase's convention (every model's
    `default=datetime.utcnow` produces naive datetimes) and is required
    for PostgreSQL's plain `TIMESTAMP WITHOUT TIME ZONE` columns —
    mixing naive and timezone-aware datetimes in the same column
    raises a DataError at the driver level on Postgres, even though
    SQLite silently allows it. Using pd.Timestamp.utcnow() here instead
    would produce a tz-aware datetime and reproduce that bug.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


@track_stage("validation")
@with_retry(max_attempts=2)
async def _stage_validate(df: pd.DataFrame):
    return run_validation(df)


@track_stage("duplicate_detection")
@with_retry(max_attempts=2)
async def _stage_duplicates(df: pd.DataFrame):
    return run_duplicate_detection(df, fuzzy_threshold=settings.DUPLICATE_FUZZY_MATCH_THRESHOLD)


@track_stage("cleaning")
async def _stage_cleaning(df: pd.DataFrame):
    return run_cleaning(df)


@track_stage("schema_drift")
async def _stage_schema_drift(current_schema: dict, previous_schema: dict | None):
    return detect_schema_drift(current_schema, previous_schema)


@track_stage("quality_scoring")
async def _stage_quality_score(df, validation, duplicates, has_drift):
    return compute_quality_score(df, validation, duplicates, has_drift)


@track_stage("ai_insights")
@with_retry(max_attempts=2, exceptions=(ConnectionError, TimeoutError))
async def _stage_ai_insights(validation, duplicates, score, drift):
    return await generate_insights(validation, duplicates, score, drift)


@track_stage("anomaly_detection")
async def _stage_anomaly_detection(
    df, current_row_count, current_quality_score, current_duration_ms,
    row_count_history, quality_score_history, duration_history,
):
    return run_anomaly_detection(
        df, current_row_count, current_quality_score, current_duration_ms,
        row_count_history, quality_score_history, duration_history,
    )


async def _fetch_recent_run_history(
    db: AsyncSession, dataset_id: str, limit: int = 5
) -> tuple[list[int], list[float], list[float]]:
    """
    Pulls the last `limit` completed runs for this dataset to use as
    the baseline for anomaly detection. Without this, "sudden drop"
    has nothing to be sudden relative to.

    Note: row_count is currently tracked at the Dataset level (one
    value per uploaded file), not per PipelineRun. This means row-count
    anomaly detection only becomes meaningful once the schema tracks
    row_count per run (e.g. for datasets that get re-ingested/appended
    over time). For v1, row_count_history is left empty so that check
    is skipped rather than silently comparing a single static value
    against itself — duration and quality score history are fully
    real and active.
    """
    result = await db.execute(
        select(PipelineRun, QualityScore.overall_score)
        .join(QualityScore, QualityScore.pipeline_run_id == PipelineRun.id)
        .where(
            PipelineRun.dataset_id == dataset_id,
            PipelineRun.status != PipelineStatus.FAILED,
        )
        .order_by(PipelineRun.started_at.desc())
        .limit(limit)
    )
    rows = result.all()

    row_count_history: list[int] = []  # see docstring — not yet tracked per-run
    duration_history = [run.duration_ms for run, _ in rows if run.duration_ms is not None]
    quality_score_history = [score for _, score in rows]

    return row_count_history, quality_score_history, duration_history


def _build_anomaly_alerts(pipeline_run_id: str, anomaly_report) -> list[Alert]:
    alerts: list[Alert] = []
    for anomaly in anomaly_report.historical_anomalies:
        severity = AlertSeverity.CRITICAL if anomaly.severity == "critical" else AlertSeverity.WARNING
        alerts.append(Alert(
            pipeline_run_id=pipeline_run_id,
            severity=severity,
            title=f"Anomaly detected: {anomaly.metric}",
            message=anomaly.message,
        ))
    if anomaly_report.row_outliers:
        alerts.append(Alert(
            pipeline_run_id=pipeline_run_id,
            severity=AlertSeverity.WARNING,
            title="Row-level outliers detected",
            message=(
                f"{len(anomaly_report.row_outliers)} row(s) flagged as multivariate "
                f"outliers by Isolation Forest — values unusual in combination, "
                f"even where individual fields passed range checks."
            ),
        ))
    return alerts


def _build_alerts(pipeline_run_id: str, score, drift) -> list[Alert]:
    alerts: list[Alert] = []

    if score.overall_score < settings.QUALITY_SCORE_CRITICAL_THRESHOLD:
        alerts.append(Alert(
            pipeline_run_id=pipeline_run_id,
            severity=AlertSeverity.CRITICAL,
            title="Quality score critical",
            message=f"Overall quality score dropped to {score.overall_score}, below the "
                     f"critical threshold of {settings.QUALITY_SCORE_CRITICAL_THRESHOLD}.",
        ))
    elif score.overall_score < settings.QUALITY_SCORE_WARNING_THRESHOLD:
        alerts.append(Alert(
            pipeline_run_id=pipeline_run_id,
            severity=AlertSeverity.WARNING,
            title="Quality score below threshold",
            message=f"Overall quality score is {score.overall_score}, below the warning "
                     f"threshold of {settings.QUALITY_SCORE_WARNING_THRESHOLD}.",
        ))

    if drift.has_drift:
        alerts.append(Alert(
            pipeline_run_id=pipeline_run_id,
            severity=AlertSeverity.WARNING,
            title="Schema drift detected",
            message=f"Columns added: {drift.columns_added or 'none'}, "
                     f"removed: {drift.columns_removed or 'none'}, "
                     f"type changes: {list(drift.type_changes.keys()) or 'none'}.",
        ))

    return alerts


def _status_from_score(overall_score: float) -> PipelineStatus:
    if overall_score < settings.QUALITY_SCORE_CRITICAL_THRESHOLD:
        return PipelineStatus.CRITICAL
    if overall_score < settings.QUALITY_SCORE_WARNING_THRESHOLD:
        return PipelineStatus.WARNING
    return PipelineStatus.HEALTHY


async def run_pipeline(
    db: AsyncSession,
    dataset: Dataset,
    df: pd.DataFrame,
    previous_schema: dict | None = None,
) -> PipelineRun:
    """
    Runs the full pipeline for a single dataset and persists every
    stage's output. Returns the completed PipelineRun with all
    relationships populated.
    """
    run = PipelineRun(dataset_id=dataset.id, status=PipelineStatus.RUNNING)
    db.add(run)
    await db.flush()  # assigns run.id without committing yet

    start = time.perf_counter()
    try:
        validation = await _stage_validate(df)
        duplicates = await _stage_duplicates(df)

        cleaned_df, cleaning_report = await _stage_cleaning(df)

        current_schema = snapshot_schema(cleaned_df)
        drift = await _stage_schema_drift(current_schema, previous_schema)

        # Quality scoring runs against the cleaned dataframe, since that's
        # what actually represents the dataset's final state — but
        # duplicates are recomputed too, since cleaning (e.g. string
        # trimming) can reveal exact duplicates that weren't visible
        # in the raw, messier data.
        duplicates_post_clean = await _stage_duplicates(cleaned_df)

        score = await _stage_quality_score(cleaned_df, validation, duplicates_post_clean, drift.has_drift)
        insights = await _stage_ai_insights(validation, duplicates_post_clean, score, drift)

        row_count_history, quality_score_history, duration_history = (
            await _fetch_recent_run_history(db, dataset.id)
        )
        current_duration_so_far_ms = (time.perf_counter() - start) * 1000
        anomaly_report = await _stage_anomaly_detection(
            cleaned_df, len(cleaned_df), score.overall_score, current_duration_so_far_ms,
            row_count_history, quality_score_history, duration_history,
        )

        db.add(ValidationReport(
            pipeline_run_id=run.id,
            missing_values=validation.missing_values,
            type_violations=validation.type_violations,
            range_violations=validation.range_violations,
            pattern_violations=validation.pattern_violations,
            duplicate_rows={
                "exact": duplicates.exact_duplicate_rows,
                "fuzzy_count": duplicates.fuzzy_duplicate_count,
            },
            schema_drift={
                "columns_added": drift.columns_added,
                "columns_removed": drift.columns_removed,
                "type_changes": drift.type_changes,
            },
            total_issues=validation.total_issues,
        ))

        db.add(CleaningReport(
            pipeline_run_id=run.id,
            changes=[
                {
                    "column": c.column,
                    "change_type": c.change_type,
                    "rows_affected": c.rows_affected,
                    "detail": c.detail,
                }
                for c in cleaning_report.changes
            ],
            total_cells_changed=cleaning_report.total_cells_changed,
            rows_before=cleaning_report.rows_before,
            rows_after=cleaning_report.rows_after,
        ))

        db.add(QualityScore(
            pipeline_run_id=run.id,
            completeness=score.completeness,
            consistency=score.consistency,
            accuracy=score.accuracy,
            uniqueness=score.uniqueness,
            validity=score.validity,
            timeliness=score.timeliness,
            overall_score=score.overall_score,
        ))

        for alert in _build_alerts(run.id, score, drift):
            db.add(alert)

        db.add(AnomalyDetectionReport(
            pipeline_run_id=run.id,
            historical_anomalies=[
                {
                    "metric": a.metric,
                    "current_value": a.current_value,
                    "historical_average": a.historical_average,
                    "deviation_pct": a.deviation_pct,
                    "severity": a.severity,
                    "message": a.message,
                }
                for a in anomaly_report.historical_anomalies
            ],
            row_outliers=[
                {
                    "row_index": o.row_index,
                    "anomaly_score": o.anomaly_score,
                    "columns_considered": o.columns_considered,
                }
                for o in anomaly_report.row_outliers
            ],
            has_anomalies=anomaly_report.has_anomalies,
        ))

        for alert in _build_anomaly_alerts(run.id, anomaly_report):
            db.add(alert)

        run.status = _status_from_score(score.overall_score)
        run.completed_at = _utc_now_naive()
        run.duration_ms = (time.perf_counter() - start) * 1000

        dataset.schema_snapshot = current_schema
        dataset.row_count = len(cleaned_df)

        return run

    except Exception as exc:
        run.status = PipelineStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = _utc_now_naive()
        run.duration_ms = (time.perf_counter() - start) * 1000
        raise
