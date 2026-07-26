import asyncio
import os
import json
import uuid
from celery import shared_task
from app.tasks.worker import celery_app


@celery_app.task(bind=True, name="app.tasks.transcribe_tasks.run_transcribe_job")
def run_transcribe_job(self, competitor_id: str, source_url: str, source_type: str, job_id: str):
    from app.services.transcriber import Transcriber
    from app.models.transcription import Transcription
    from app.database import async_session
    from app.config import get_settings

    settings = get_settings()

    async def _execute():
        transcriber = Transcriber()
        audio_dir = os.path.join(settings.audio_dir, job_id)
        os.makedirs(audio_dir, exist_ok=True)

        try:
            audio_path = await transcriber.download_audio(source_url, audio_dir)
            result = await transcriber.transcribe(audio_path)

            async with async_session() as db:
                transcription = Transcription(
                    competitor_id=competitor_id,
                    source_url=source_url,
                    source_type=source_type,
                    title=f"Transcription from {source_type}",
                    full_text=result["full_text"],
                    duration_seconds=result.get("duration_seconds"),
                    language=result.get("language"),
                    segments_json=json.dumps(result.get("segments", [])),
                    job_id=job_id,
                    status="completed",
                )
                db.add(transcription)
                await db.commit()

            return {"job_id": job_id, "status": "completed"}

        except Exception as e:
            async with async_session() as db:
                transcription = Transcription(
                    competitor_id=competitor_id,
                    source_url=source_url,
                    source_type=source_type,
                    title=f"Failed transcription from {source_type}",
                    full_text=f"Error: {str(e)}",
                    job_id=job_id,
                    status="failed",
                )
                db.add(transcription)
                await db.commit()
            return {"job_id": job_id, "status": "failed", "error": str(e)}

    return _run_async(_execute())


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()
