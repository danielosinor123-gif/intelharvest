from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.competitor import Competitor
from app.models.transcription import Transcription
from app.schemas.transcription import TranscribeRequest, TranscriptionResponse, TranscribeJobResponse
from app.tasks.transcribe_tasks import run_transcribe_job
import uuid

router = APIRouter(prefix="/transcribe", tags=["transcription"])


@router.post("", response_model=TranscribeJobResponse)
async def trigger_transcription(data: TranscribeRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Competitor).where(Competitor.id == data.competitor_id))
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    valid_types = ["youtube", "podcast", "audio"]
    if data.source_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"source_type must be one of: {valid_types}")

    job_id = str(uuid.uuid4())
    task = run_transcribe_job.delay(data.competitor_id, data.source_url, data.source_type, job_id)

    return TranscribeJobResponse(
        job_id=job_id,
        status="queued",
        message=f"Transcription job started. Task ID: {task.id}",
    )


@router.get("/results", response_model=list[TranscriptionResponse])
async def list_transcriptions(
    competitor_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    query = select(Transcription)
    if competitor_id:
        query = query.where(Transcription.competitor_id == competitor_id)
    query = query.order_by(Transcription.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/results/{transcription_id}", response_model=TranscriptionResponse)
async def get_transcription(transcription_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Transcription).where(Transcription.id == transcription_id))
    transcription = result.scalar_one_or_none()
    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")
    return transcription
