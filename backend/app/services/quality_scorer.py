"""
Data Quality Scoring System (Module 6 of the project spec).

Computes a weighted quality score from six dimensions:
  Completeness, Consistency, Accuracy, Uniqueness, Validity, Timeliness

Each dimension is scored 0-100, then combined into a single overall
score using configurable weights. This score is what drives the
pipeline status (Healthy / Warning / Critical) and alert triggers.
"""

from dataclasses import dataclass

import pandas as pd

from app.services.duplicate_detector import DuplicateReport
from app.services.validator import ValidationResult

# Weights must sum to 1.0
SCORE_WEIGHTS = {
    "completeness": 0.25,
    "consistency": 0.15,
    "accuracy": 0.20,
    "uniqueness": 0.20,
    "validity": 0.15,
    "timeliness": 0.05,
}


@dataclass
class QualityScoreBreakdown:
    completeness: float
    consistency: float
    accuracy: float
    uniqueness: float
    validity: float
    timeliness: float
    overall_score: float


def _score_completeness(df: pd.DataFrame, validation: ValidationResult) -> float:
    """% of non-missing cells across the whole dataset."""
    total_cells = df.shape[0] * df.shape[1]
    if total_cells == 0:
        return 100.0
    missing_cells = sum(validation.missing_values.values())
    return round(max(0.0, 100.0 * (1 - missing_cells / total_cells)), 2)


def _score_consistency(validation: ValidationResult, total_rows: int) -> float:
    """Penalizes business-rule violations (e.g. order_date > delivery_date)."""
    if total_rows == 0:
        return 100.0
    violations = sum(validation.business_rule_violations.values())
    return round(max(0.0, 100.0 * (1 - violations / total_rows)), 2)


def _score_accuracy(validation: ValidationResult, total_rows: int) -> float:
    """Penalizes type and range violations — values that exist but are wrong."""
    if total_rows == 0:
        return 100.0
    bad = sum(validation.type_violations.values()) + sum(validation.range_violations.values())
    return round(max(0.0, 100.0 * (1 - bad / total_rows)), 2)


def _score_uniqueness(duplicates: DuplicateReport, total_rows: int) -> float:
    """Penalizes exact + fuzzy duplicate rows."""
    if total_rows == 0:
        return 100.0
    dup_count = duplicates.exact_duplicate_count + duplicates.fuzzy_duplicate_count
    return round(max(0.0, 100.0 * (1 - dup_count / total_rows)), 2)


def _score_validity(validation: ValidationResult, total_rows: int) -> float:
    """Penalizes pattern violations (e.g. malformed emails)."""
    if total_rows == 0:
        return 100.0
    violations = sum(validation.pattern_violations.values())
    return round(max(0.0, 100.0 * (1 - violations / total_rows)), 2)


def _score_timeliness(schema_drift_detected: bool) -> float:
    """
    Simplified timeliness score: full marks unless schema drift was
    detected, which usually signals an upstream source has changed
    without the pipeline being updated to match — a freshness/trust risk.
    """
    return 70.0 if schema_drift_detected else 100.0


def compute_quality_score(
    df: pd.DataFrame,
    validation: ValidationResult,
    duplicates: DuplicateReport,
    schema_drift_detected: bool = False,
) -> QualityScoreBreakdown:
    total_rows = len(df)

    completeness = _score_completeness(df, validation)
    consistency = _score_consistency(validation, total_rows)
    accuracy = _score_accuracy(validation, total_rows)
    uniqueness = _score_uniqueness(duplicates, total_rows)
    validity = _score_validity(validation, total_rows)
    timeliness = _score_timeliness(schema_drift_detected)

    overall = (
        completeness * SCORE_WEIGHTS["completeness"]
        + consistency * SCORE_WEIGHTS["consistency"]
        + accuracy * SCORE_WEIGHTS["accuracy"]
        + uniqueness * SCORE_WEIGHTS["uniqueness"]
        + validity * SCORE_WEIGHTS["validity"]
        + timeliness * SCORE_WEIGHTS["timeliness"]
    )

    return QualityScoreBreakdown(
        completeness=completeness,
        consistency=consistency,
        accuracy=accuracy,
        uniqueness=uniqueness,
        validity=validity,
        timeliness=timeliness,
        overall_score=round(overall, 2),
    )
