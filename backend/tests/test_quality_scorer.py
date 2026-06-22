"""Unit tests for the quality scoring system."""

import pandas as pd

from app.services.duplicate_detector import DuplicateReport
from app.services.quality_scorer import compute_quality_score
from app.services.validator import ValidationResult


def test_perfect_dataset_scores_100():
    df = pd.DataFrame({"name": ["Alice", "Bob"], "age": [30, 40]})
    validation = ValidationResult()
    duplicates = DuplicateReport()

    score = compute_quality_score(df, validation, duplicates)

    assert score.overall_score == 100.0
    assert score.completeness == 100.0
    assert score.uniqueness == 100.0


def test_missing_values_reduce_completeness():
    df = pd.DataFrame({"name": ["Alice", None], "age": [30, 40]})
    validation = ValidationResult(missing_values={"name": 1})
    duplicates = DuplicateReport()

    score = compute_quality_score(df, validation, duplicates)

    assert score.completeness < 100.0
    assert score.overall_score < 100.0


def test_duplicates_reduce_uniqueness():
    df = pd.DataFrame({"name": ["Alice", "Alice"]})
    validation = ValidationResult()
    duplicates = DuplicateReport(exact_duplicate_count=1)

    score = compute_quality_score(df, validation, duplicates)

    assert score.uniqueness < 100.0


def test_schema_drift_reduces_timeliness():
    df = pd.DataFrame({"name": ["Alice"]})
    validation = ValidationResult()
    duplicates = DuplicateReport()

    score_with_drift = compute_quality_score(df, validation, duplicates, schema_drift_detected=True)
    score_without_drift = compute_quality_score(df, validation, duplicates, schema_drift_detected=False)

    assert score_with_drift.timeliness < score_without_drift.timeliness
