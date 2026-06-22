"""Unit tests for the data cleaning engine (Module 3)."""

import pandas as pd

from app.services.cleaner import (
    OutlierStrategy,
    clean_string_columns,
    handle_outliers,
    impute_missing_values,
    run_cleaning,
    standardize_values,
)


def test_impute_missing_values_uses_mean_for_low_skew_numeric():
    df = pd.DataFrame({"age": [20, 22, 24, 26, None]})
    cleaned, changes = impute_missing_values(df)
    assert cleaned["age"].isna().sum() == 0
    assert len(changes) == 1
    assert changes[0].column == "age"


def test_impute_missing_values_uses_mode_for_text():
    df = pd.DataFrame({"city": ["Delhi", "Delhi", "Mumbai", None]})
    cleaned, changes = impute_missing_values(df)
    assert cleaned["city"].isna().sum() == 0
    assert cleaned.loc[3, "city"] == "Delhi"  # most frequent value


def test_impute_does_not_mutate_original_dataframe():
    df = pd.DataFrame({"age": [20, None, 30]})
    original_na_count = df["age"].isna().sum()
    impute_missing_values(df)
    assert df["age"].isna().sum() == original_na_count  # original untouched


def test_clean_string_columns_strips_and_collapses_whitespace():
    df = pd.DataFrame({"name": ["  Jhalak   Yadav  ", "Rahul"]})
    cleaned, changes = clean_string_columns(df)
    assert cleaned.loc[0, "name"] == "Jhalak Yadav"
    assert len(changes) == 1


def test_standardize_values_maps_country_variants():
    df = pd.DataFrame({"country": ["USA", "U.S.A", "India", "UK"]})
    cleaned, changes = standardize_values(df)
    assert cleaned["country"].tolist() == ["United States", "United States", "India", "United Kingdom"]
    assert len(changes) == 1
    # "India" is already canonical, so only USA, U.S.A, and UK count as actual changes
    assert changes[0].rows_affected == 3


def test_standardize_values_no_change_for_unmapped_column():
    df = pd.DataFrame({"notes": ["hello", "world"]})
    cleaned, changes = standardize_values(df)
    assert changes == []


def test_handle_outliers_caps_extreme_values_iqr():
    df = pd.DataFrame({"salary": [50000, 52000, 51000, 53000, 5000000]})
    cleaned, changes = handle_outliers(df, strategy=OutlierStrategy.IQR)
    assert cleaned["salary"].max() < 5000000
    assert len(changes) == 1
    assert changes[0].rows_affected == 1


def test_handle_outliers_preserves_row_count():
    df = pd.DataFrame({"salary": [50000, 52000, 51000, 53000, 5000000]})
    cleaned, _ = handle_outliers(df, strategy=OutlierStrategy.IQR)
    assert len(cleaned) == len(df)  # capping, not dropping


def test_handle_outliers_skips_columns_with_too_few_values():
    df = pd.DataFrame({"salary": [50000, 60000]})  # below min 4 needed
    cleaned, changes = handle_outliers(df, strategy=OutlierStrategy.IQR)
    assert changes == []


def test_run_cleaning_full_pipeline_combines_all_steps():
    df = pd.DataFrame({
        "name": ["  Alice  ", "Bob", None],
        "age": [25, None, 30],
        "country": ["USA", "India", "U.S.A"],
        "salary": [50000, 52000, 5000000],
    })
    cleaned, report = run_cleaning(df)

    assert cleaned["name"].isna().sum() == 0  # imputed
    assert cleaned["age"].isna().sum() == 0  # imputed
    assert "United States" in cleaned["country"].tolist()  # standardized
    assert report.rows_before == 3
    assert report.rows_after == 3  # row count preserved
    assert report.total_cells_changed > 0
    assert len(report.changes) > 0


def test_run_cleaning_respects_disabled_flags():
    df = pd.DataFrame({"age": [25, None, 30]})
    cleaned, report = run_cleaning(df, impute=False)
    assert cleaned["age"].isna().sum() == 1  # imputation skipped
    assert all(c.change_type != "imputation" for c in report.changes)
