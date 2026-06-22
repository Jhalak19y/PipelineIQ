"""
Monitoring API (Module 7 of the project spec).

GET /api/monitoring/overview - aggregate stats for the dashboard's
                                Overview page (total/active/failed
                                pipelines, average quality score).
GET /api/monitoring/trends   - quality score over time
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.entities import Alert, Dataset, PipelineRun, PipelineStatus, QualityScore

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)) -> dict:
    total_datasets = (await db.execute(select(func.count(Dataset.id)))).scalar_one()
    total_runs = (await db.execute(select(func.count(PipelineRun.id)))).scalar_one()

    failed_runs = (
        await db.execute(
            select(func.count(PipelineRun.id)).where(PipelineRun.status == PipelineStatus.FAILED)
        )
    ).scalar_one()

    healthy_runs = (
        await db.execute(
            select(func.count(PipelineRun.id)).where(PipelineRun.status == PipelineStatus.HEALTHY)
        )
    ).scalar_one()

    avg_quality = (await db.execute(select(func.avg(QualityScore.overall_score)))).scalar_one()

    unacknowledged_alerts = (
        await db.execute(select(func.count(Alert.id)).where(Alert.acknowledged.is_(False)))
    ).scalar_one()

    return {
        "total_datasets": total_datasets,
        "total_pipeline_runs": total_runs,
        "healthy_runs": healthy_runs,
        "failed_runs": failed_runs,
        "success_rate_pct": round(100 * (1 - failed_runs / total_runs), 2) if total_runs else 100.0,
        "average_quality_score": round(avg_quality, 2) if avg_quality is not None else None,
        "unacknowledged_alerts": unacknowledged_alerts,
    }


@router.get("/trends")
async def get_quality_trends(db: AsyncSession = Depends(get_db)) -> list[dict]:
    """Returns quality score over time, for the Quality Dashboard trend chart."""
    result = await db.execute(
        select(PipelineRun.started_at, QualityScore.overall_score)
        .join(QualityScore, QualityScore.pipeline_run_id == PipelineRun.id)
        .order_by(PipelineRun.started_at.asc())
        .limit(100)
    )
    rows = result.all()
    return [
        {"timestamp": started_at.isoformat(), "quality_score": score}
        for started_at, score in rows
    ]
