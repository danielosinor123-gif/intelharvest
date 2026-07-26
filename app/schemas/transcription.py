from datetime import datetime
from pydantic import BaseModel


class TranscribeRequest(BaseModel):
    competitor_id: str
    source_url: str
    source_type: str = "youtube"


class TranscriptionResponse(BaseModel):
    id: str
    competitor_id: str
    source_url: str
    source_type: str
    title: str | None
    full_text: str | None
    duration_seconds: float | None
    language: str | None
    job_id: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TranscribeJobResponse(BaseModel):
    job_id: str
    status: str
    message: str
