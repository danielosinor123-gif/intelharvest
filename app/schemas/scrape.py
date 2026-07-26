from datetime import datetime
from pydantic import BaseModel


class ScrapeRequest(BaseModel):
    competitor_id: str
    urls: list[str] | None = None
    page_types: list[str] | None = None


class ScrapeResultResponse(BaseModel):
    id: str
    competitor_id: str
    url: str
    page_type: str
    title: str | None
    content: str | None
    content_length: int
    changed: bool
    job_id: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ScrapeJobResponse(BaseModel):
    job_id: str
    status: str
    message: str
