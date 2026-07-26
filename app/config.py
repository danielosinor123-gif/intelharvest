from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/intelharvest"
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str = ""
    assemblyai_api_key: str = ""
    scrape_timeout: int = 30
    scrape_headless: bool = True
    whisper_model: str = "base"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    secret_key: str = "change-me-in-production"
    audio_dir: str = "audio"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
