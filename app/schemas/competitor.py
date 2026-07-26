from datetime import datetime
from pydantic import BaseModel, HttpUrl


class CompetitorCreate(BaseModel):
    name: str
    domain: str
    description: str | None = None
    youtube_channel_url: str | None = None
    podcast_rss_url: str | None = None
    blog_url: str | None = None
    pricing_url: str | None = None
    tags: str | None = None


class CompetitorResponse(BaseModel):
    id: str
    name: str
    domain: str
    description: str | None
    youtube_channel_url: str | None
    podcast_rss_url: str | None
    blog_url: str | None
    pricing_url: str | None
    tags: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompetitorUpdate(BaseModel):
    name: str | None = None
    domain: str | None = None
    description: str | None = None
    youtube_channel_url: str | None = None
    podcast_rss_url: str | None = None
    blog_url: str | None = None
    pricing_url: str | None = None
    tags: str | None = None
