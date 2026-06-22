"""
AI Insight Engine (Module 9 of the project spec).

Generates:
  - Executive summary of the pipeline run
  - Root cause analysis for quality drops
  - Suggested fixes

Runs in MOCK MODE by default (app.core.config.settings.AI_MOCK_MODE),
producing rule-based, deterministic insights from the actual
validation/quality data — no API key required, so the project runs
and demos fully out of the box.

To go live: implement `_call_openai()` and flip AI_MOCK_MODE to False
in .env. Every other function in this module stays the same, since
they only depend on `generate_insights()`'s return shape.
"""

from dataclasses import dataclass, field

from app.core.config import settings
from app.services.duplicate_detector import DuplicateReport
from app.services.quality_scorer import QualityScoreBreakdown
from app.services.schema_tracker import SchemaDrift
from app.services.validator import ValidationResult


@dataclass
class AIInsights:
    executive_summary: str
    root_causes: list[str] = field(default_factory=list)
    suggested_fixes: list[str] = field(default_factory=list)
    mock_mode: bool = True


def _worst_dimension(score: QualityScoreBreakdown) -> tuple[str, float]:
    dimensions = {
        "completeness": score.completeness,
        "consistency": score.consistency,
        "accuracy": score.accuracy,
        "uniqueness": score.uniqueness,
        "validity": score.validity,
        "timeliness": score.timeliness,
    }
    worst_name = min(dimensions, key=lambda k: dimensions[k])
    return worst_name, dimensions[worst_name]


def _generate_mock_insights(
    validation: ValidationResult,
    duplicates: DuplicateReport,
    score: QualityScoreBreakdown,
    drift: SchemaDrift,
) -> AIInsights:
    """
    Rule-based insight generation that reads like an AI summary but
    is fully deterministic — built from the same data a real LLM
    call would be given as context.
    """
    worst_dim, worst_value = _worst_dimension(score)

    summary = (
        f"Overall data quality score is {score.overall_score}/100. "
        f"The weakest dimension is {worst_dim} at {worst_value}/100, "
        f"with {validation.total_issues} total validation issues and "
        f"{duplicates.exact_duplicate_count + duplicates.fuzzy_duplicate_count} "
        f"duplicate records detected across the dataset."
    )

    root_causes: list[str] = []
    if validation.missing_values:
        top_col = max(validation.missing_values, key=validation.missing_values.get)
        root_causes.append(
            f"{validation.missing_values[top_col]} missing values concentrated in "
            f"'{top_col}' are the largest driver of the completeness score drop."
        )
    if duplicates.fuzzy_duplicate_count:
        root_causes.append(
            f"{duplicates.fuzzy_duplicate_count} near-duplicate records were found "
            f"(e.g. name/email variants), inflating row counts and skewing uniqueness."
        )
    if validation.pattern_violations:
        root_causes.append(
            f"{sum(validation.pattern_violations.values())} values failed format "
            f"validation (e.g. malformed emails), reducing the validity score."
        )
    if drift.has_drift:
        root_causes.append(
            "Schema drift was detected since the last run — column structure or "
            "types changed upstream without the pipeline being updated to match."
        )
    if not root_causes:
        root_causes.append("No significant quality issues detected in this run.")

    fixes: list[str] = []
    if validation.missing_values:
        fixes.append("Add a NOT NULL constraint or default-value rule at ingestion for high-missing columns.")
    if duplicates.fuzzy_duplicate_count:
        fixes.append("Introduce a fuzzy-match dedup step before records are written to the warehouse.")
    if validation.pattern_violations:
        fixes.append("Validate format (e.g. email regex) at the API/ingestion boundary, not after storage.")
    if drift.has_drift:
        fixes.append("Add a schema contract check that fails the pipeline early on unexpected schema changes.")
    if not fixes:
        fixes.append("Continue current validation rules — no immediate action required.")

    return AIInsights(
        executive_summary=summary,
        root_causes=root_causes,
        suggested_fixes=fixes,
        mock_mode=True,
    )


async def _call_openai(prompt: str) -> str:
    """
    Placeholder for real OpenAI integration. Left intentionally
    unimplemented until an API key is supplied — see module docstring.
    """
    raise NotImplementedError(
        "Real OpenAI integration not yet wired up. Set AI_MOCK_MODE=False "
        "and implement this function once an API key is available."
    )


async def generate_insights(
    validation: ValidationResult,
    duplicates: DuplicateReport,
    score: QualityScoreBreakdown,
    drift: SchemaDrift,
) -> AIInsights:
    """
    Single entry point used by the rest of the app. Internally decides
    whether to use the mock generator or a real LLM call, based on config.
    """
    if settings.AI_MOCK_MODE:
        return _generate_mock_insights(validation, duplicates, score, drift)

    # Real-mode path (not active until AI_MOCK_MODE=False and _call_openai is implemented)
    raise NotImplementedError("Live AI mode is not yet configured.")
