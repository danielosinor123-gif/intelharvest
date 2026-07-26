import asyncio
import json
from celery import shared_task
from sqlalchemy import select
from app.tasks.worker import celery_app


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="app.tasks.scrape_tasks.run_scrape_job")
def run_scrape_job(self, competitor_id: str, urls: list[dict], job_id: str):
    from app.services.scraper import WebScraper
    from app.models.scrape_result import ScrapeResult
    from app.models.competitor import Competitor
    from app.database import async_session

    async def _execute():
        from hashlib import sha256

        scraper = WebScraper()
        await scraper.start()

        try:
            results = await scraper.scrape_competitor_pages(urls)

            async with async_session() as db:
                for r in results:
                    prev = await db.execute(
                        select(ScrapeResult)
                        .where(ScrapeResult.competitor_id == competitor_id)
                        .where(ScrapeResult.url == r["url"])
                        .order_by(ScrapeResult.created_at.desc())
                        .limit(1)
                    )
                    prev_result = prev.scalar_one_or_none()
                    prev_hash = prev_result.content_hash if prev_result else None
                    changed = prev_hash is not None and prev_hash != r.get("content_hash")

                    scrape_entry = ScrapeResult(
                        competitor_id=competitor_id,
                        url=r["url"],
                        page_type=r["page_type"],
                        title=r["title"],
                        content=r["content"],
                        content_hash=r.get("content_hash"),
                        previous_hash=prev_hash,
                        changed=changed,
                        content_length=r.get("content_length", 0),
                        job_id=job_id,
                        status="completed",
                    )
                    db.add(scrape_entry)

                await db.commit()
        finally:
            await scraper.stop()

    _run_async(_execute())
    return {"job_id": job_id, "status": "completed", "urls_scraped": len(urls)}


@celery_app.task(bind=True, name="app.tasks.scrape_tasks.scrape_all_competitors")
def scrape_all_competitors(self):
    from app.models.competitor import Competitor
    from app.database import async_session

    async def _execute():
        async with async_session() as db:
            result = await db.execute(select(Competitor))
            competitors = result.scalars().all()

        for comp in competitors:
            urls = []
            if comp.domain:
                urls.append({"url": comp.domain, "page_type": "homepage"})
            if comp.pricing_url:
                urls.append({"url": comp.pricing_url, "page_type": "pricing"})
            if comp.blog_url:
                urls.append({"url": comp.blog_url, "page_type": "blog"})

            if urls:
                import uuid
                run_scrape_job.delay(comp.id, urls, str(uuid.uuid4()))

        return {"competitors_scraped": len(competitors)}

    return _run_async(_execute())


@celery_app.task(bind=True, name="app.tasks.scrape_tasks.run_report_job")
def run_report_job(self, competitor_id: str, job_id: str):
    from app.services.analyzer import IntelligenceAnalyzer
    from app.models.competitor import Competitor
    from app.models.scrape_result import ScrapeResult
    from app.models.transcription import Transcription
    from app.models.report import Report
    from app.database import async_session
    import json

    async def _execute():
        analyzer = IntelligenceAnalyzer()

        async with async_session() as db:
            comp = await db.get(Competitor, competitor_id)
            if not comp:
                return {"error": "Competitor not found"}

            scrape_q = await db.execute(
                select(ScrapeResult)
                .where(ScrapeResult.competitor_id == competitor_id)
                .where(ScrapeResult.status == "completed")
                .order_by(ScrapeResult.created_at.desc())
                .limit(20)
            )
            scrape_data = [
                {"url": s.url, "page_type": s.page_type, "title": s.title, "content": s.content}
                for s in scrape_q.scalars().all()
            ]

            trans_q = await db.execute(
                select(Transcription)
                .where(Transcription.competitor_id == competitor_id)
                .where(Transcription.status == "completed")
                .order_by(Transcription.created_at.desc())
                .limit(10)
            )
            trans_data = [
                {"source_type": t.source_type, "title": t.title, "full_text": t.full_text}
                for t in trans_q.scalars().all()
            ]

            report_data = await analyzer.generate_full_report(comp.name, scrape_data, trans_data)

            report = Report(
                competitor_id=competitor_id,
                title=report_data.get("title", f"Report: {comp.name}"),
                summary=report_data.get("summary"),
                full_report=json.dumps(report_data, indent=2),
                pricing_intel=report_data.get("pricing_intel"),
                feature_intel=report_data.get("feature_intel"),
                messaging_intel=report_data.get("messaging_intel"),
                trend_signals=report_data.get("trend_signals"),
                job_id=job_id,
                status="completed",
            )
            db.add(report)
            await db.commit()

        return {"job_id": job_id, "status": "completed"}

    return _run_async(_execute())
