import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    competitor_id: Mapped[str] = mapped_column(String(36), ForeignKey("competitors.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    full_report: Mapped[str] = mapped_column(Text, nullable=True)
    pricing_intel: Mapped[str] = mapped_column(Text, nullable=True)
    feature_intel: Mapped[str] = mapped_column(Text, nullable=True)
    messaging_intel: Mapped[str] = mapped_column(Text, nullable=True)
    trend_signals: Mapped[str] = mapped_column(Text, nullable=True)
    job_id: Mapped[str] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
