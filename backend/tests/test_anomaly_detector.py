"""Unit tests for the anomaly detection engine (Module 8)."""

import numpy as np
import pandas as pd

from app.services.anomaly_detector import (
    detect_historical_anomalies,
    detect_row_outliers,
    run_anomaly_detection,
)


def test_no_anomaly_with_insufficient_history():
    anomalies = detect_historical_anomalies(
        current_row_count=100,
        current_quality_score=90.0,
        current_duration_ms=50.0,
        row_count_history=[100],  # only 1 prior point — not enough
        quality_score_history=[90.0],
        duration_history=[50.0],
    )
    assert anomalies == []


def test_detects_quality_score_drop():
    anomalies = detect_historical_anomalies(
        current_row_count=100,
        current_quality_score=50.0,  # sharp drop
        current_duration_ms=50.0,
        row_count_history=[],
        quality_score_history=[92.0, 94.0, 90.0],
        duration_history=[],
    )
    quality_anomalies = [a for a in anomalies if a.metric == "quality_score"]
    assert len(quality_anomalies) == 1
    assert quality_anomalies[0].severity == "critical"


def test_no_anomaly_for_stable_metrics():
    anomalies = detect_historical_anomalies(
        current_row_count=100,
        current_quality_score=91.0,
        current_duration_ms=52.0,
        row_count_history=[],
        quality_score_history=[90.0, 92.0, 91.0],
        duration_history=[50.0, 51.0, 53.0],
    )
    assert anomalies == []


def test_detects_runtime_slowdown():
    anomalies = detect_historical_anomalies(
        current_row_count=100,
        current_quality_score=90.0,
        current_duration_ms=5000.0,  # massive slowdown
        row_count_history=[],
        quality_score_history=[],
        duration_history=[50.0, 55.0, 48.0],
    )
    duration_anomalies = [a for a in anomalies if a.metric == "pipeline_duration_ms"]
    assert len(duration_anomalies) == 1


def test_row_outlier_detection_finds_extreme_value():
    rng = np.random.default_rng(42)
    normal_salaries = rng.normal(70000, 5000, 30)
    salaries = np.append(normal_salaries, [500000])  # one extreme outlier
    df = pd.DataFrame({"salary": salaries, "age": rng.integers(25, 55, 31)})

    outliers = detect_row_outliers(df, contamination=0.1, min_rows=10)

    assert len(outliers) >= 1


def test_row_outlier_skipped_for_tiny_dataset():
    df = pd.DataFrame({"salary": [50000, 60000, 1000000]})
    outliers = detect_row_outliers(df, min_rows=10)
    assert outliers == []  # below min_rows threshold, should skip rather than false-flag


def test_run_anomaly_detection_combines_both_checks():
    rng = np.random.default_rng(1)
    df = pd.DataFrame({
        "salary": np.append(rng.normal(70000, 5000, 20), [900000]),
        "age": rng.integers(25, 55, 21),
    })

    report = run_anomaly_detection(
        df,
        current_row_count=21,
        current_quality_score=40.0,
        current_duration_ms=100.0,
        quality_score_history=[90.0, 92.0, 88.0],
    )

    assert report.has_anomalies is True
    assert len(report.historical_anomalies) >= 1
    assert len(report.row_outliers) >= 1
