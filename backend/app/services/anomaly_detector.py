"""
Anomaly Detection Engine (Module 8 of the project spec).

Detects:
  - Sudden row count drops/spikes vs. recent pipeline history
  - Sudden data quality score drops vs. recent pipeline history
  - Distribution anomalies within a single dataset (Isolation Forest
    on numeric columns) — e.g. a salary value wildly outside the
    normal cluster, even if it technically passed range validation
  - Pipeline runtime slowdowns vs. recent average duration

Two detection strategies are used deliberately:
  1. Statistical thresholds (z-score / % change) for time-series style
     signals (row count, quality score, runtime) where we're comparing
     a single new value against a short recent history.
  2. Isolation Forest for in-dataset outlier detection, since it
     handles multivariate numeric outliers (a row that's only
     unusual when several columns are considered together) better
     than single-column range checks.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


@dataclass
class HistoricalAnomaly:
    metric: str
    current_value: float
    historical_average: float
    deviation_pct: float
    severity: str  # "warning" | "critical"
    message: str


@dataclass
class RowOutlier:
    row_index: int
    anomaly_score: float
    columns_considered: list[str]


@dataclass
class AnomalyReport:
    historical_anomalies: list[HistoricalAnomaly] = field(default_factory=list)
    row_outliers: list[RowOutlier] = field(default_factory=list)
    has_anomalies: bool = False


def _check_metric_deviation(
    metric_name: str,
    current_value: float,
    history: list[float],
    warning_pct: float = 30.0,
    critical_pct: float = 50.0,
) -> HistoricalAnomaly | None:
    """
    Compares a current metric (row count, quality score, runtime) to
    the average of recent historical runs. Flags it if the deviation
    exceeds the warning/critical thresholds.

    Needs at least 2 prior data points to establish a baseline —
    with fewer, there's no meaningful "normal" to compare against.
    """
    if len(history) < 2:
        return None

    avg = sum(history) / len(history)
    if avg == 0:
        return None

    deviation_pct = abs(current_value - avg) / avg * 100

    if deviation_pct < warning_pct:
        return None

    severity = "critical" if deviation_pct >= critical_pct else "warning"
    direction = "dropped" if current_value < avg else "spiked"

    return HistoricalAnomaly(
        metric=metric_name,
        current_value=round(current_value, 2),
        historical_average=round(avg, 2),
        deviation_pct=round(deviation_pct, 2),
        severity=severity,
        message=(
            f"{metric_name} {direction} to {round(current_value, 2)}, "
            f"a {round(deviation_pct, 1)}% deviation from the recent average "
            f"of {round(avg, 2)}."
        ),
    )


def detect_historical_anomalies(
    current_row_count: int,
    current_quality_score: float,
    current_duration_ms: float,
    row_count_history: list[int],
    quality_score_history: list[float],
    duration_history: list[float],
) -> list[HistoricalAnomaly]:
    """
    Runs all time-series anomaly checks against the supplied history
    (most recent runs for the same dataset/pipeline, oldest excluded
    by the caller as needed).
    """
    anomalies: list[HistoricalAnomaly] = []

    row_anomaly = _check_metric_deviation(
        "row_count", current_row_count, [float(x) for x in row_count_history]
    )
    if row_anomaly:
        anomalies.append(row_anomaly)

    quality_anomaly = _check_metric_deviation(
        "quality_score", current_quality_score, quality_score_history,
        warning_pct=15.0, critical_pct=30.0,  # quality score is 0-100, tighter thresholds
    )
    if quality_anomaly:
        anomalies.append(quality_anomaly)

    duration_anomaly = _check_metric_deviation(
        "pipeline_duration_ms", current_duration_ms, duration_history,
        warning_pct=50.0, critical_pct=100.0,  # runtime is naturally noisier
    )
    if duration_anomaly:
        anomalies.append(duration_anomaly)

    return anomalies


def detect_row_outliers(
    df: pd.DataFrame,
    contamination: float = 0.05,
    min_rows: int = 10,
) -> list[RowOutlier]:
    """
    Runs Isolation Forest over the numeric columns of the dataset to
    find rows that are multivariate outliers — unusual when several
    numeric fields are considered together, even if each individual
    value would pass a simple range check.

    Skipped for very small datasets (< min_rows) since Isolation
    Forest needs enough data to learn what "normal" looks like;
    flagging outliers in a 5-row sample isn't statistically meaningful.
    """
    numeric_df = df.select_dtypes(include=[np.number]).dropna()

    if len(numeric_df) < min_rows or numeric_df.shape[1] == 0:
        return []

    model = IsolationForest(contamination=contamination, random_state=42)
    predictions = model.fit_predict(numeric_df)
    scores = model.decision_function(numeric_df)

    outliers: list[RowOutlier] = []
    for idx, pred, score in zip(numeric_df.index, predictions, scores):
        if pred == -1:  # -1 means Isolation Forest flagged this row as an outlier
            outliers.append(RowOutlier(
                row_index=int(idx),
                anomaly_score=round(float(score), 4),
                columns_considered=list(numeric_df.columns),
            ))

    return outliers


def run_anomaly_detection(
    df: pd.DataFrame,
    current_row_count: int,
    current_quality_score: float,
    current_duration_ms: float,
    row_count_history: list[int] | None = None,
    quality_score_history: list[float] | None = None,
    duration_history: list[float] | None = None,
) -> AnomalyReport:
    """Single entry point combining historical + in-dataset anomaly checks."""
    historical = detect_historical_anomalies(
        current_row_count,
        current_quality_score,
        current_duration_ms,
        row_count_history or [],
        quality_score_history or [],
        duration_history or [],
    )
    row_outliers = detect_row_outliers(df)

    return AnomalyReport(
        historical_anomalies=historical,
        row_outliers=row_outliers,
        has_anomalies=bool(historical or row_outliers),
    )
