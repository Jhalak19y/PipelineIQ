"""
Core ORM models for PipelineIQ.

Entities:
  Dataset           - a single uploaded file and its metadata
  ValidationReport  - results of running the validation engine on a dataset
  QualityScore      - the computed quality score breakdown for a dataset
  PipelineRun       - one end-to-end execution of the pipeline (upload -> insights)
  Alert             - a triggered alert tied to a pipeline run
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class PipelineStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    FAILED = "failed"


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    file_type: Mapped[str] = mapped_column(String, nullable=False)
    file_path: Mapped[str] = mapped_column(String, nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    column_count: Mapped[int] = mapped_column(Integer, default=0)
    schema_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pipeline_runs: Mapped[list["PipelineRun"]] = relationship(back_populates="dataset")


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.id"))
    status: Mapped[PipelineStatus] = mapped_column(
        Enum(PipelineStatus), default=PipelineStatus.PENDING
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped["Dataset"] = relationship(back_populates="pipeline_runs")
    validation_report: Mapped["ValidationReport | None"] = relationship(
        back_populates="pipeline_run", uselist=False
    )
    cleaning_report: Mapped["CleaningReport | None"] = relationship(
        back_populates="pipeline_run", uselist=False
    )
    quality_score: Mapped["QualityScore | None"] = relationship(
        back_populates="pipeline_run", uselist=False
    )
    anomaly_report: Mapped["AnomalyDetectionReport | None"] = relationship(
        back_populates="pipeline_run", uselist=False
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="pipeline_run")


class ValidationReport(Base):
    __tablename__ = "validation_reports"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.id"))

    missing_values: Mapped[dict] = mapped_column(JSON, default=dict)
    type_violations: Mapped[dict] = mapped_column(JSON, default=dict)
    range_violations: Mapped[dict] = mapped_column(JSON, default=dict)
    pattern_violations: Mapped[dict] = mapped_column(JSON, default=dict)
    duplicate_rows: Mapped[dict] = mapped_column(JSON, default=dict)
    schema_drift: Mapped[dict] = mapped_column(JSON, default=dict)

    total_issues: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pipeline_run: Mapped["PipelineRun"] = relationship(back_populates="validation_report")


class QualityScore(Base):
    __tablename__ = "quality_scores"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.id"))

    completeness: Mapped[float] = mapped_column(Float, default=0.0)
    consistency: Mapped[float] = mapped_column(Float, default=0.0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    uniqueness: Mapped[float] = mapped_column(Float, default=0.0)
    validity: Mapped[float] = mapped_column(Float, default=0.0)
    timeliness: Mapped[float] = mapped_column(Float, default=0.0)

    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pipeline_run: Mapped["PipelineRun"] = relationship(back_populates="quality_score")


class CleaningReport(Base):
    __tablename__ = "cleaning_reports"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.id"))

    changes: Mapped[list] = mapped_column(JSON, default=list)
    total_cells_changed: Mapped[int] = mapped_column(Integer, default=0)
    rows_before: Mapped[int] = mapped_column(Integer, default=0)
    rows_after: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pipeline_run: Mapped["PipelineRun"] = relationship(back_populates="cleaning_report")


class AnomalyDetectionReport(Base):
    __tablename__ = "anomaly_reports"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.id"))

    historical_anomalies: Mapped[list] = mapped_column(JSON, default=list)
    row_outliers: Mapped[list] = mapped_column(JSON, default=list)
    has_anomalies: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    pipeline_run: Mapped["PipelineRun"] = relationship(back_populates="anomaly_report")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.id"))
    severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity))
    title: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(Text)
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    acknowledged: Mapped[bool] = mapped_column(default=False)

    pipeline_run: Mapped["PipelineRun"] = relationship(back_populates="alerts")
