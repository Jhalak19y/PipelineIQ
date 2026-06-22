"""Unit tests for the validation engine."""

import pandas as pd
import pytest

from app.services.validator import run_validation


def test_detects_missing_values():
    df = pd.DataFrame({"name": ["A", None, "C"], "age": [25, 30, None]})
    result = run_validation(df)
    assert result.missing_values["name"] == 1
    assert result.missing_values["age"] == 1


def test_detects_range_violations():
    df = pd.DataFrame({"name": ["A", "B"], "age": [25, 250]})
    result = run_validation(df)
    assert result.range_violations.get("age") == 1


def test_detects_pattern_violations_for_email():
    df = pd.DataFrame({"email": ["valid@example.com", "bad@@example", "also.valid@x.co"]})
    result = run_validation(df)
    assert result.pattern_violations.get("email") == 1


def test_detects_business_rule_violation_order_before_delivery():
    df = pd.DataFrame({
        "order_date": ["2026-01-10", "2026-02-01"],
        "delivery_date": ["2026-01-05", "2026-02-10"],  # first row violates rule
    })
    result = run_validation(df)
    assert result.business_rule_violations.get("order_date/delivery_date") == 1


def test_clean_dataset_has_zero_issues():
    df = pd.DataFrame({
        "name": ["Alice", "Bob"],
        "age": [30, 40],
        "email": ["alice@example.com", "bob@example.com"],
    })
    result = run_validation(df)
    assert result.total_issues == 0
