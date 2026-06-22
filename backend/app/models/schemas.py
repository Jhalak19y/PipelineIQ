"""
Pydantic schemas for API request/response shapes.

Kept separate from the SQLAlchemy ORM models (app.models.entities)
so the API contract can evolve independently of the database schema.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_type: str
    row_count: int
    column_count: int
    uploaded_at: datetime


class ValidationReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    missing_values: dict
    type_violations: dict
    range_violations: dict
    pattern_violations: dict
    duplicate_rows: dict
    schema_drift: dict
    total_issues: int


class QualityScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    completeness: float
    consistency: float
    accuracy: float
    uniqueness: float
    validity: float
    timeliness: float
    overall_score: float


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    severity: str
    title: str
    message: str
    triggered_at: datetime
    acknowledged: bool


class CleaningReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    changes: list
    total_cells_changed: int
    rows_before: int
    rows_after: int


class AnomalyReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    historical_anomalies: list
    row_outliers: list
    has_anomalies: bool


class AIInsightsOut(BaseModel):
    executive_summary: str
    root_causes: list[str]
    suggested_fixes: list[str]
    mock_mode: bool


class PipelineRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    dataset_id: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    duration_ms: float | None
    error_message: str | None


class PipelineRunDetailOut(BaseModel):
    run: PipelineRunOut
    dataset: DatasetOut
    validation: ValidationReportOut | None
    cleaning_report: CleaningReportOut | None
    quality_score: QualityScoreOut | None
    anomaly_report: AnomalyReportOut | None
    alerts: list[AlertOut]
    ai_insights: AIInsightsOut | None
