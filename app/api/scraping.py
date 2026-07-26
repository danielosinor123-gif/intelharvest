from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.competitor import Competitor
from app.models.scrape_result import ScrapeResult
from app.schemas.scrape import ScrapeRequest, ScrapeResultResponse, ScrapeJobResponse
from app.tasks.scrape_tasks import run_scrape_job
import uuid

router = APIRouter(prefix="/scrape", tags=["scraping"])


@router.post("", response_model=ScrapeJobResponse)
async def trigger_scrape(data: ScrapeRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Competitor).where(Competitor.id == data.competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    urls_to_scrape = []
    if data.urls:
        for url in data.urls:
            urls_to_scrape.append({"url": url, "page_type": "general"})
    else:
        if competitor.domain:
            urls_to_scrape.append({"url": competitor.domain, "page_type": "homepage"})
        if competitor.pricing_url:
            urls_to_scrape.append({"url": competitor.pricing_url, "page_type": "pricing"})
        if competitor.blog_url:
            urls_to_scrape.append({"url": competitor.blog_url, "page_type": "blog"})

    if not urls_to_scrape:
        raise HTTPException(status_code=400, detail="No URLs to scrape. Add domain or specific URLs.")

    job_id = str(uuid.uuid4())
    task = run_scrape_job.delay(data.competitor_id, urls_to_scrape, job_id)

    return ScrapeJobResponse(
        job_id=job_id,
        status="queued",
        message=f"Scrape job started for {len(urls_to_scrape)} URLs. Task ID: {task.id}",
    )


@router.get("/results", response_model=list[ScrapeResultResponse])
async def list_results(
    competitor_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    query = select(ScrapeResult)
    if competitor_id:
        query = query.where(ScrapeResult.competitor_id == competitor_id)
    query = query.order_by(ScrapeResult.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/results/{result_id}", response_model=ScrapeResultResponse)
async def get_result(result_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ScrapeResult).where(ScrapeResult.id == result_id))
    scrape_result = result.scalar_one_or_none()
    if not scrape_result:
        raise HTTPException(status_code=404, detail="Scrape result not found")
    return scrape_result
