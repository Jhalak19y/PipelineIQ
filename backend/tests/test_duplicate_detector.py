"""Unit tests for the duplicate detection engine."""

import pandas as pd

from app.services.duplicate_detector import run_duplicate_detection


def test_detects_exact_duplicates():
    df = pd.DataFrame({
        "name": ["Alice", "Alice", "Bob"],
        "email": ["alice@example.com", "alice@example.com", "bob@example.com"],
    })
    report = run_duplicate_detection(df)
    assert report.exact_duplicate_count == 1


def test_detects_fuzzy_duplicate_name_typo():
    df = pd.DataFrame({
        "name": ["Jhalak Yadav", "Jhalak Yadaw", "Completely Different"],
    })
    report = run_duplicate_detection(df, fuzzy_columns=["name"], fuzzy_threshold=90.0)
    assert report.fuzzy_duplicate_count == 1
    assert report.fuzzy_matches[0].similarity_score >= 90.0


def test_no_false_positive_for_distinct_names():
    df = pd.DataFrame({"name": ["Alice Johnson", "Bob Smith", "Carol Lee"]})
    report = run_duplicate_detection(df, fuzzy_columns=["name"], fuzzy_threshold=90.0)
    assert report.fuzzy_duplicate_count == 0


def test_no_false_positive_for_sequential_ids():
    """
    Regression test: "Person 1" vs "Person 2" must NOT be flagged as a
    fuzzy duplicate, even though character-similarity metrics score
    them above the threshold. They're different sequential IDs, not
    typos of the same name.
    """
    df = pd.DataFrame({
        "name": [f"Person {i}" for i in range(1, 15)],
    })
    report = run_duplicate_detection(df, fuzzy_columns=["name"], fuzzy_threshold=90.0)
    assert report.fuzzy_duplicate_count == 0


def test_real_typo_still_detected_alongside_sequential_ids():
    """
    Ensures the sequential-ID guard doesn't accidentally suppress
    genuine typo-based duplicates in the same dataset.
    """
    df = pd.DataFrame({
        "name": ["Person 1", "Person 2", "Person 3", "Jhalak Yadav", "Jhalak Yadaw"],
    })
    report = run_duplicate_detection(df, fuzzy_columns=["name"], fuzzy_threshold=90.0)
    assert report.fuzzy_duplicate_count == 1
    assert {report.fuzzy_matches[0].value_a, report.fuzzy_matches[0].value_b} == {
        "Jhalak Yadav", "Jhalak Yadaw"
    }


def test_no_false_positive_for_sequential_email_ids():
    """
    Regression test: "person1@example.com" vs "person2@example.com"
    must NOT be flagged. The numeric ID sits before the '@', not at
    the literal end of the string, so the guard has to detect a
    number followed by any non-alphanumeric boundary, not just EOL.
    """
    df = pd.DataFrame({
        "email": [f"person{i}@example.com" for i in range(1, 20)],
    })
    report = run_duplicate_detection(df, fuzzy_columns=["email"], fuzzy_threshold=90.0)
    assert report.fuzzy_duplicate_count == 0
