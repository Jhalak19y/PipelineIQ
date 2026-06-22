"""
Pipeline API.

POST /api/pipelines/run/{dataset_id}   - runs the full pipeline on a dataset
GET  /api/pipelines/{run_id}           - fetch full results for a run
GET  /api/pipelines                    - list recent runs (for monitoring dashboard)
"""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.session import get_db
from app.models.entities import Dataset, PipelineRun
from app.models.schemas import (
    AIInsightsOut,
    AlertOut,
    AnomalyReportOut,
    CleaningReportOut,
    DatasetOut,
    PipelineRunDetailOut,
    PipelineRunOut,
    QualityScoreOut,
    ValidationReportOut,
)
from app.services.ai_engine import generate_insights
from app.services.duplicate_detector import DuplicateReport
from app.services.file_ingestion import parse_dataset
from app.services.pipeline_orchestrator import run_pipeline
from app.services.quality_scorer import QualityScoreBreakdown
from app.services.schema_tracker import SchemaDrift
from app.services.validator import ValidationResult

router = APIRouter(prefix="/api/pipelines", tags=["pipelines"])


@router.post("/run/{dataset_id}", response_model=PipelineRunOut)
async def run_pipeline_for_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
) -> PipelineRun:
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        df = parse_dataset(Path(dataset.file_path))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not re-read dataset file: {exc}")

    previous_schema = dataset.schema_snapshot or None

    run = await run_pipeline(db, dataset, df, previous_schema=previous_schema)
    await db.flush()
    await db.refresh(run)

    return run


@router.get("", response_model=list[PipelineRunOut])
async def list_pipeline_runs(db: AsyncSession = Depends(get_db)) -> list[PipelineRun]:
    result = await db.execute(
        select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(50)
    )
    return list(result.scalars().all())


@router.get("/{run_id}", response_model=PipelineRunDetailOut)
async def get_pipeline_run(run_id: str, db: AsyncSession = Depends(get_db)) -> PipelineRunDetailOut:
    result = await db.execute(
        select(PipelineRun)
        .where(PipelineRun.id == run_id)
        .options(
            selectinload(PipelineRun.dataset),
            selectinload(PipelineRun.validation_report),
            selectinload(PipelineRun.cleaning_report),
            selectinload(PipelineRun.quality_score),
            selectinload(PipelineRun.anomaly_report),
            selectinload(PipelineRun.alerts),
        )
    )
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Pipeline run not found")

    ai_insights_out = None
    if run.validation_report and run.quality_score:
        vr = run.validation_report
        qs = run.quality_score

        validation_obj = ValidationResult(
            missing_values=vr.missing_values,
            type_violations=vr.type_violations,
            range_violations=vr.range_violations,
            pattern_violations=vr.pattern_violations,
            total_issues=vr.total_issues,
        )
        duplicates_obj = DuplicateReport(
            exact_duplicate_count=len(vr.duplicate_rows.get("exact", [])),
            fuzzy_duplicate_count=vr.duplicate_rows.get("fuzzy_count", 0),
        )
        score_obj = QualityScoreBreakdown(
            completeness=qs.completeness,
            consistency=qs.consistency,
            accuracy=qs.accuracy,
            uniqueness=qs.uniqueness,
            validity=qs.validity,
            timeliness=qs.timeliness,
            overall_score=qs.overall_score,
        )
        drift_obj = SchemaDrift(
            columns_added=vr.schema_drift.get("columns_added", []),
            columns_removed=vr.schema_drift.get("columns_removed", []),
            type_changes=vr.schema_drift.get("type_changes", {}),
            has_drift=bool(
                vr.schema_drift.get("columns_added")
                or vr.schema_drift.get("columns_removed")
                or vr.schema_drift.get("type_changes")
            ),
        )

        insights = await generate_insights(validation_obj, duplicates_obj, score_obj, drift_obj)
        ai_insights_out = AIInsightsOut(
            executive_summary=insights.executive_summary,
            root_causes=insights.root_causes,
            suggested_fixes=insights.suggested_fixes,
            mock_mode=insights.mock_mode,
        )

    return PipelineRunDetailOut(
        run=PipelineRunOut.model_validate(run),
        dataset=DatasetOut.model_validate(run.dataset),
        validation=ValidationReportOut.model_validate(run.validation_report) if run.validation_report else None,
        cleaning_report=CleaningReportOut.model_validate(run.cleaning_report) if run.cleaning_report else None,
        quality_score=QualityScoreOut.model_validate(run.quality_score) if run.quality_score else None,
        anomaly_report=AnomalyReportOut.model_validate(run.anomaly_report) if run.anomaly_report else None,
        alerts=[AlertOut.model_validate(a) for a in run.alerts],
        ai_insights=ai_insights_out,
    )
