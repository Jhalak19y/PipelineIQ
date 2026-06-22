"""
Intelligent Data Cleaning Engine (Module 3 of the project spec).

Four cleaning strategies, each opt-in and individually toggleable so
a user (or future API caller) can choose exactly what gets auto-fixed
versus what stays flagged for manual review:

  1. Missing value imputation  - mean / median / mode, chosen per
                                  column based on dtype and skew
  2. String cleanup             - strip whitespace, collapse internal
                                  spaces, remove non-printable chars
  3. Standardization             - canonicalize known variant spellings
                                  (e.g. "USA" / "U.S.A" -> "United States")
  4. Outlier handling           - cap values outside IQR or Z-score
                                  bounds rather than silently deleting
                                  rows, which would distort row counts
                                  and downstream quality metrics

Design choice: cleaning never happens silently. Every change is
recorded in a CleaningReport so the AI Insights engine and the
dashboard can show "here's exactly what was changed and why" —
this is what separates a trustworthy auto-cleaner from a black box
that quietly rewrites your data.
"""

import re
from dataclasses import dataclass, field
from enum import Enum

import numpy as np
import pandas as pd


class ImputationStrategy(str, Enum):
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    SKIP = "skip"


class OutlierStrategy(str, Enum):
    IQR = "iqr"
    ZSCORE = "zscore"
    NONE = "none"


@dataclass
class CleaningChange:
    column: str
    change_type: str  # "imputation" | "string_cleanup" | "standardization" | "outlier_cap"
    rows_affected: int
    detail: str


@dataclass
class CleaningReport:
    changes: list[CleaningChange] = field(default_factory=list)
    total_cells_changed: int = 0
    rows_before: int = 0
    rows_after: int = 0


# Known canonical mappings — case-insensitive lookup.
# Extendable: add more domains (country names, status labels, etc.)
# without touching the cleaning logic itself.
STANDARDIZATION_MAP: dict[str, dict[str, str]] = {
    "country": {
        "usa": "United States",
        "u.s.a": "United States",
        "u.s.a.": "United States",
        "us": "United States",
        "united states of america": "United States",
        "uk": "United Kingdom",
        "u.k.": "United Kingdom",
        "england": "United Kingdom",
        "india": "India",
        "bharat": "India",
    },
}


def _choose_imputation_strategy(series: pd.Series) -> ImputationStrategy:
    """
    Picks a sensible default strategy based on dtype:
      - numeric, low skew  -> mean
      - numeric, high skew -> median (robust to outliers like salary)
      - categorical/text   -> mode (most frequent value)
    """
    if pd.api.types.is_numeric_dtype(series):
        non_null = series.dropna()
        if len(non_null) < 3:
            return ImputationStrategy.MEDIAN
        skew = non_null.skew()
        return ImputationStrategy.MEDIAN if abs(skew) > 1.0 else ImputationStrategy.MEAN
    return ImputationStrategy.MODE


def impute_missing_values(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    strategy_overrides: dict[str, ImputationStrategy] | None = None,
) -> tuple[pd.DataFrame, list[CleaningChange]]:
    """
    Fills missing values column-by-column. Returns a new dataframe
    (never mutates the input) plus a log of exactly what was changed.
    """
    df = df.copy()
    changes: list[CleaningChange] = []
    strategy_overrides = strategy_overrides or {}
    target_columns = columns or [c for c in df.columns if df[c].isna().any()]

    for col in target_columns:
        if col not in df.columns:
            continue
        missing_count = int(df[col].isna().sum())
        if missing_count == 0:
            continue

        strategy = strategy_overrides.get(col, _choose_imputation_strategy(df[col]))
        if strategy == ImputationStrategy.SKIP:
            continue

        if strategy == ImputationStrategy.MEAN:
            fill_value = df[col].mean()
        elif strategy == ImputationStrategy.MEDIAN:
            fill_value = df[col].median()
        else:  # MODE
            mode_values = df[col].mode()
            fill_value = mode_values.iloc[0] if not mode_values.empty else None

        if fill_value is None:
            continue

        df[col] = df[col].fillna(fill_value)
        changes.append(CleaningChange(
            column=col,
            change_type="imputation",
            rows_affected=missing_count,
            detail=f"Filled {missing_count} missing value(s) using {strategy.value} "
                   f"({round(fill_value, 2) if isinstance(fill_value, (int, float)) else fill_value!r}).",
        ))

    return df, changes


def clean_string_columns(
    df: pd.DataFrame, columns: list[str] | None = None
) -> tuple[pd.DataFrame, list[CleaningChange]]:
    """
    Strips leading/trailing whitespace, collapses internal multi-space
    runs, and removes non-printable characters from text columns.
    """
    df = df.copy()
    changes: list[CleaningChange] = []
    target_columns = columns or [c for c in df.columns if df[c].dtype == object]

    for col in target_columns:
        if col not in df.columns:
            continue

        original = df[col].astype(str)
        cleaned = (
            original
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
            .str.replace(r"[^\x20-\x7E]", "", regex=True)  # strip non-printable
        )
        changed_mask = (original != cleaned) & df[col].notna()
        rows_affected = int(changed_mask.sum())

        if rows_affected > 0:
            df[col] = cleaned.where(df[col].notna(), df[col])
            changes.append(CleaningChange(
                column=col,
                change_type="string_cleanup",
                rows_affected=rows_affected,
                detail=f"Trimmed whitespace and removed invalid characters in {rows_affected} value(s).",
            ))

    return df, changes


def standardize_values(
    df: pd.DataFrame, columns: list[str] | None = None
) -> tuple[pd.DataFrame, list[CleaningChange]]:
    """
    Maps known variant spellings to a single canonical form using
    STANDARDIZATION_MAP. Column matching is by name (case-insensitive)
    against the map's keys (e.g. a column literally named "country").
    """
    df = df.copy()
    changes: list[CleaningChange] = []
    columns_lower = {c.lower(): c for c in df.columns}

    target_keys = columns or list(STANDARDIZATION_MAP.keys())

    for map_key in target_keys:
        actual_col = columns_lower.get(map_key.lower())
        if not actual_col or map_key not in STANDARDIZATION_MAP:
            continue

        mapping = STANDARDIZATION_MAP[map_key]
        original = df[actual_col].astype(str)
        lowered = original.str.strip().str.lower()
        standardized = lowered.map(mapping).fillna(original)

        changed_mask = (standardized != original) & df[actual_col].notna()
        rows_affected = int(changed_mask.sum())

        if rows_affected > 0:
            df[actual_col] = standardized.where(df[actual_col].notna(), df[actual_col])
            changes.append(CleaningChange(
                column=actual_col,
                change_type="standardization",
                rows_affected=rows_affected,
                detail=f"Standardized {rows_affected} variant spelling(s) in '{actual_col}' "
                       f"to a single canonical form.",
            ))

    return df, changes


def handle_outliers(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    strategy: OutlierStrategy = OutlierStrategy.IQR,
    zscore_threshold: float = 3.0,
) -> tuple[pd.DataFrame, list[CleaningChange]]:
    """
    Caps (does not delete) outlier values in numeric columns, using
    either the IQR method (cap at Q1 - 1.5*IQR / Q3 + 1.5*IQR) or
    Z-score (cap at mean +/- threshold * std).

    Capping instead of dropping preserves row count and avoids
    silently losing other valid fields in the same row.
    """
    if strategy == OutlierStrategy.NONE:
        return df, []

    df = df.copy()
    changes: list[CleaningChange] = []
    target_columns = columns or list(df.select_dtypes(include=[np.number]).columns)

    for col in target_columns:
        if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
            continue

        series = df[col].dropna()
        if len(series) < 4:
            continue

        if strategy == OutlierStrategy.IQR:
            q1, q3 = series.quantile(0.25), series.quantile(0.75)
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        else:  # ZSCORE
            mean, std = series.mean(), series.std()
            if std == 0:
                continue
            lower, upper = mean - zscore_threshold * std, mean + zscore_threshold * std

        out_of_bounds = df[col].notna() & ((df[col] < lower) | (df[col] > upper))
        rows_affected = int(out_of_bounds.sum())

        if rows_affected > 0:
            df.loc[df[col] < lower, col] = lower
            df.loc[df[col] > upper, col] = upper
            changes.append(CleaningChange(
                column=col,
                change_type="outlier_cap",
                rows_affected=rows_affected,
                detail=f"Capped {rows_affected} outlier value(s) in '{col}' to the "
                       f"[{round(lower, 2)}, {round(upper, 2)}] bound ({strategy.value}).",
            ))

    return df, changes


def run_cleaning(
    df: pd.DataFrame,
    impute: bool = True,
    clean_strings: bool = True,
    standardize: bool = True,
    handle_outliers_flag: bool = True,
    outlier_strategy: OutlierStrategy = OutlierStrategy.IQR,
) -> tuple[pd.DataFrame, CleaningReport]:
    """
    Runs the full cleaning pipeline in a fixed, sensible order:
    strings first (so standardization matches cleanly on trimmed
    text), then standardization, then imputation (so mode/mean
    calculations use cleaned values), then outlier capping last
    (since imputed values could themselves be borderline outliers
    worth capping).
    """
    report = CleaningReport(rows_before=len(df))
    working_df = df.copy()

    if clean_strings:
        working_df, string_changes = clean_string_columns(working_df)
        report.changes.extend(string_changes)

    if standardize:
        working_df, standardization_changes = standardize_values(working_df)
        report.changes.extend(standardization_changes)

    if impute:
        working_df, imputation_changes = impute_missing_values(working_df)
        report.changes.extend(imputation_changes)

    if handle_outliers_flag:
        working_df, outlier_changes = handle_outliers(working_df, strategy=outlier_strategy)
        report.changes.extend(outlier_changes)

    report.total_cells_changed = sum(c.rows_affected for c in report.changes)
    report.rows_after = len(working_df)

    return working_df, report
