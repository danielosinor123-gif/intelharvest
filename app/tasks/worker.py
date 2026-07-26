from celery import Celery
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "intelharvest",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.scrape_tasks", "app.tasks.transcribe_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "weekly-scrape-all": {
            "task": "app.tasks.scrape_tasks.scrape_all_competitors",
            "schedule": 604800.0,
        },
    },
)
