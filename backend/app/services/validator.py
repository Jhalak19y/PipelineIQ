"""
Data Validation Engine (Module 2 of the project spec).

Checks performed:
  - Missing values
  - Data type violations
  - Range violations (numeric bounds)
  - Pattern violations (regex, e.g. email format)
  - Business rule violations (cross-column comparisons)

Design note on generators (Module 1 concept):
  `iter_row_issues()` is a generator, not a function that returns a
  list. For a 2-million-row CSV, building a full list of every row's
  issues in memory before reporting anything would be wasteful and
  slow. A generator yields issues one row at a time as they're found,
  so the caller can stream results, stop early, or aggregate without
  ever holding the whole dataset's issues in memory at once.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Generator

import pandas as pd

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


@dataclass
class RowIssue:
    row_index: int
    column: str
    issue_type: str
    detail: str


@dataclass
class ValidationResult:
    missing_values: dict[str, int] = field(default_factory=dict)
    type_violations: dict[str, int] = field(default_factory=dict)
    range_violations: dict[str, int] = field(default_factory=dict)
    pattern_violations: dict[str, int] = field(default_factory=dict)
    business_rule_violations: dict[str, int] = field(default_factory=dict)
    sample_issues: list[RowIssue] = field(default_factory=list)
    total_issues: int = 0


# Business rules are simple, declarative, and easy to extend without
# touching the validation loop itself.
BUSINESS_RULES = {
    "order_before_delivery": {
        "description": "Order Date must be <= Delivery Date",
        "left_col": "order_date",
        "right_col": "delivery_date",
        "comparator": "lte",
    },
}

# Range rules: column -> (min, max)
DEFAULT_RANGE_RULES: dict[str, tuple[float, float]] = {
    "age": (0, 120),
    "salary": (0, 10_000_000),
    "quantity": (0, 1_000_000),
}

PATTERN_RULES: dict[str, re.Pattern] = {
    "email": EMAIL_PATTERN,
}


def iter_row_issues(df: pd.DataFrame) -> Generator[RowIssue, None, None]:
    """
    Yields RowIssue objects one at a time, scanning the dataframe
    column-by-column and row-by-row only as needed.

    This keeps memory flat regardless of file size — the caller
    decides how many issues to materialize (e.g. only the first
    50 for a UI sample) without us pre-computing all of them.
    """
    columns_lower = {c.lower(): c for c in df.columns}

    # Missing values
    for col in df.columns:
        null_mask = df[col].isna()
        for idx in df.index[null_mask]:
            yield RowIssue(int(idx), col, "missing_value", f"{col} is missing")

    # Range violations
    for rule_col, (low, high) in DEFAULT_RANGE_RULES.items():
        actual_col = columns_lower.get(rule_col)
        if not actual_col:
            continue
        numeric = pd.to_numeric(df[actual_col], errors="coerce")
        out_of_range = numeric.notna() & ((numeric < low) | (numeric > high))
        for idx in df.index[out_of_range]:
            value = df.at[idx, actual_col]
            yield RowIssue(
                int(idx), actual_col, "range_violation",
                f"{value} outside expected range [{low}, {high}]",
            )

    # Pattern violations (e.g. email format)
    for rule_col, pattern in PATTERN_RULES.items():
        actual_col = columns_lower.get(rule_col)
        if not actual_col:
            continue
        for idx, value in df[actual_col].items():
            if pd.isna(value):
                continue
            if not pattern.match(str(value)):
                yield RowIssue(
                    int(idx), actual_col, "pattern_violation",
                    f"'{value}' does not match expected {rule_col} format",
                )

    # Business rules (cross-column)
    for rule_name, rule in BUSINESS_RULES.items():
        left = columns_lower.get(rule["left_col"])
        right = columns_lower.get(rule["right_col"])
        if not left or not right:
            continue
        left_dates = pd.to_datetime(df[left], errors="coerce")
        right_dates = pd.to_datetime(df[right], errors="coerce")
        violation_mask = left_dates.notna() & right_dates.notna() & (left_dates > right_dates)
        for idx in df.index[violation_mask]:
            yield RowIssue(
                int(idx), f"{left}/{right}", "business_rule_violation",
                f"{rule['description']} — violated at row {idx}",
            )


def detect_type_violations(df: pd.DataFrame, expected_types: dict[str, str]) -> dict[str, int]:
    """
    Counts values that don't match an expected dtype per column.
    expected_types example: {"age": "int", "salary": "float"}
    """
    violations: dict[str, int] = {}
    columns_lower = {c.lower(): c for c in df.columns}

    for col_name, expected in expected_types.items():
        actual_col = columns_lower.get(col_name.lower())
        if not actual_col:
            continue
        if expected in ("int", "float"):
            coerced = pd.to_numeric(df[actual_col], errors="coerce")
            bad_count = int((coerced.isna() & df[actual_col].notna()).sum())
        else:
            bad_count = 0
        if bad_count:
            violations[actual_col] = bad_count

    return violations


def run_validation(df: pd.DataFrame, sample_size: int = 50) -> ValidationResult:
    """
    Runs the full validation suite over a dataframe and returns an
    aggregated ValidationResult, while only materializing a bounded
    sample of individual issues (controlled by `sample_size`) thanks
    to the underlying generator.
    """
    result = ValidationResult()
    counters: dict[str, dict[str, int]] = {
        "missing_value": result.missing_values,
        "range_violation": result.range_violations,
        "pattern_violation": result.pattern_violations,
        "business_rule_violation": result.business_rule_violations,
    }

    for issue in iter_row_issues(df):
        bucket = counters.get(issue.issue_type)
        if bucket is not None:
            bucket[issue.column] = bucket.get(issue.column, 0) + 1
        if len(result.sample_issues) < sample_size:
            result.sample_issues.append(issue)
        result.total_issues += 1

    result.type_violations = detect_type_violations(
        df, expected_types={"age": "int", "salary": "float", "quantity": "int"}
    )
    result.total_issues += sum(result.type_violations.values())

    return result
