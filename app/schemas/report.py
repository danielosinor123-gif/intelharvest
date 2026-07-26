from datetime import datetime
from pydantic import BaseModel


class ReportRequest(BaseModel):
    competitor_id: str


class ReportResponse(BaseModel):
    id: str
    competitor_id: str
    title: str
    summary: str | None
    full_report: str | None
    pricing_intel: str | None
    feature_intel: str | None
    messaging_intel: str | None
    trend_signals: str | None
    job_id: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ReportJobResponse(BaseModel):
    job_id: str
    status: str
    message: str
