"""
Schema Drift Detection (Module 5 of the project spec).

Compares a dataset's current schema against its last known schema
snapshot to catch: columns added, columns removed, columns renamed,
or data types changed — exactly the scenario from the research where
`customer_id` silently changes from INT to STRING between pipeline runs.
"""

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class SchemaDrift:
    columns_added: list[str] = field(default_factory=list)
    columns_removed: list[str] = field(default_factory=list)
    type_changes: dict[str, dict[str, str]] = field(default_factory=dict)
    has_drift: bool = False


def snapshot_schema(df: pd.DataFrame) -> dict[str, str]:
    """Captures column name -> dtype as a simple JSON-serializable dict."""
    return {col: str(dtype) for col, dtype in df.dtypes.items()}


def detect_schema_drift(
    current_schema: dict[str, str],
    previous_schema: dict[str, str] | None,
) -> SchemaDrift:
    """
    Diffs two schema snapshots. If `previous_schema` is None (first
    time this dataset source has been seen), there's nothing to
    compare against, so no drift is reported.
    """
    drift = SchemaDrift()

    if previous_schema is None:
        return drift

    current_cols = set(current_schema.keys())
    previous_cols = set(previous_schema.keys())

    drift.columns_added = sorted(current_cols - previous_cols)
    drift.columns_removed = sorted(previous_cols - current_cols)

    for col in current_cols & previous_cols:
        if current_schema[col] != previous_schema[col]:
            drift.type_changes[col] = {
                "previous": previous_schema[col],
                "current": current_schema[col],
            }

    drift.has_drift = bool(
        drift.columns_added or drift.columns_removed or drift.type_changes
    )

    return drift
