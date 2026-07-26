from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.competitor import Competitor
from app.models.report import Report
from app.schemas.report import ReportRequest, ReportResponse, ReportJobResponse
from app.tasks.scrape_tasks import run_report_job
import uuid

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/generate", response_model=ReportJobResponse)
async def generate_report(data: ReportRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Competitor).where(Competitor.id == data.competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    job_id = str(uuid.uuid4())
    task = run_report_job.delay(data.competitor_id, job_id)

    return ReportJobResponse(
        job_id=job_id,
        status="queued",
        message=f"Report generation started for {competitor.name}. Task ID: {task.id}",
    )


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    competitor_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    query = select(Report)
    if competitor_id:
        query = query.where(Report.competitor_id == competitor_id)
    query = query.order_by(Report.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(report_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
