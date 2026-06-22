"""
Duplicate Detection Engine (Module 4 of the project spec).

Two layers of detection:
  1. Exact duplicates  - identical rows after normalization
  2. Fuzzy duplicates   - near-identical values caught via rapidfuzz,
                          e.g. "Jhalak Yadav" vs "Jhalak Yadaw"

This directly answers "Problem 2: Duplicate Data" from the research —
the same entity (a person, a customer) showing up as multiple records
because of typos, formatting differences, or partial data entry.

Known false-positive guard:
  Short strings that differ only in a trailing sequential number
  (e.g. "Person 1" vs "Person 2", "Employee 14" vs "Employee 142")
  score deceptively high under character-similarity metrics like
  token_sort_ratio, even though the numeric suffix makes them
  *semantically* different entities, not typos of each other. This
  module explicitly excludes such pairs rather than relying on the
  similarity score alone, since no fixed threshold can distinguish
  "Yadav/Yadaw" (a 1-character typo, same identity) from "Person
  1/Person 2" (a 1-character difference, different identity) on
  string similarity alone — the numeric suffix needs special handling.
"""

import re
from dataclasses import dataclass, field

import pandas as pd
from rapidfuzz import fuzz

_NUMBER_BEFORE_BOUNDARY = re.compile(r"(\d+)(?=[^a-zA-Z0-9]|$)")


def _differs_only_in_id_number(val_a: str, val_b: str) -> bool:
    """
    True if val_a and val_b are identical except for a numeric ID
    segment that differs — covers both "Person 1" / "Person 2" (number
    at the end) and "person1@example.com" / "person2@example.com"
    (number followed by a non-alphanumeric boundary like '@'). This
    signals distinct sequential IDs rather than a typo of the same
    entity, and no fixed similarity threshold can reliably tell these
    apart from genuine near-duplicates on string similarity alone.
    """
    match_a = _NUMBER_BEFORE_BOUNDARY.search(val_a)
    match_b = _NUMBER_BEFORE_BOUNDARY.search(val_b)
    if not match_a or not match_b:
        return False

    prefix_a = val_a[: match_a.start()].strip().lower()
    suffix_a = val_a[match_a.end():].strip().lower()
    prefix_b = val_b[: match_b.start()].strip().lower()
    suffix_b = val_b[match_b.end():].strip().lower()

    if prefix_a != prefix_b or suffix_a != suffix_b:
        return False

    return match_a.group(1) != match_b.group(1)


@dataclass
class FuzzyMatch:
    row_a: int
    row_b: int
    column: str
    value_a: str
    value_b: str
    similarity_score: float


@dataclass
class DuplicateReport:
    exact_duplicate_count: int = 0
    exact_duplicate_rows: list[int] = field(default_factory=list)
    fuzzy_matches: list[FuzzyMatch] = field(default_factory=list)
    fuzzy_duplicate_count: int = 0


def detect_exact_duplicates(df: pd.DataFrame) -> tuple[int, list[int]]:
    """Finds fully identical rows (after whitespace/case normalization)."""
    normalized = df.apply(
        lambda col: col.astype(str).str.strip().str.lower() if col.dtype == object else col
    )
    duplicate_mask = normalized.duplicated(keep="first")
    duplicate_rows = normalized.index[duplicate_mask].tolist()
    return len(duplicate_rows), duplicate_rows


def detect_fuzzy_duplicates(
    df: pd.DataFrame,
    column: str,
    threshold: float = 90.0,
    max_comparisons: int = 5000,
) -> list[FuzzyMatch]:
    """
    Pairwise fuzzy comparison within a single column (e.g. 'name' or
    'email') using rapidfuzz's token_sort_ratio, which is resilient to
    word order and minor formatting differences.

    `max_comparisons` caps the O(n^2) pairwise comparison cost — for
    very large datasets, a real production version would use blocking
    or vectorized similarity (e.g. via rapidfuzz.process.cdist) instead
    of a naive nested loop. This bound keeps the demo responsive.
    """
    if column not in df.columns:
        return []

    values = df[column].dropna().astype(str)
    matches: list[FuzzyMatch] = []
    comparisons = 0
    indices = values.index.tolist()

    for i in range(len(indices)):
        if comparisons >= max_comparisons:
            break
        for j in range(i + 1, len(indices)):
            if comparisons >= max_comparisons:
                break
            comparisons += 1

            idx_a, idx_b = indices[i], indices[j]
            val_a, val_b = values[idx_a], values[idx_b]

            if val_a.strip().lower() == val_b.strip().lower():
                continue  # already caught by exact duplicate detection

            if _differs_only_in_id_number(val_a, val_b):
                continue  # e.g. "person1@x.com" vs "person2@x.com" — different IDs, not a typo

            score = fuzz.token_sort_ratio(val_a, val_b)
            if score >= threshold:
                matches.append(
                    FuzzyMatch(
                        row_a=int(idx_a),
                        row_b=int(idx_b),
                        column=column,
                        value_a=val_a,
                        value_b=val_b,
                        similarity_score=round(score, 2),
                    )
                )

    return matches


def run_duplicate_detection(
    df: pd.DataFrame,
    fuzzy_columns: list[str] | None = None,
    fuzzy_threshold: float = 90.0,
) -> DuplicateReport:
    """
    Runs exact duplicate detection across the whole row, plus fuzzy
    matching on specified text columns (defaults to any column with
    'name' or 'email' in it, since those are the most common sources
    of near-duplicate entities).
    """
    report = DuplicateReport()

    exact_count, exact_rows = detect_exact_duplicates(df)
    report.exact_duplicate_count = exact_count
    report.exact_duplicate_rows = exact_rows

    if fuzzy_columns is None:
        fuzzy_columns = [
            c for c in df.columns
            if "name" in c.lower() or "email" in c.lower()
        ]

    all_matches: list[FuzzyMatch] = []
    for col in fuzzy_columns:
        all_matches.extend(
            detect_fuzzy_duplicates(df, col, threshold=fuzzy_threshold)
        )

    report.fuzzy_matches = all_matches
    report.fuzzy_duplicate_count = len(all_matches)

    return report
