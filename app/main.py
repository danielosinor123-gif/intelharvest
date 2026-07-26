from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import engine, Base
from app.api.competitors import router as competitors_router
from app.api.scraping import router as scraping_router
from app.api.transcription import router as transcription_router
from app.api.reports import router as reports_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="IntelHarvest",
    description="Competitive Intelligence Platform — scrape, transcribe, and analyze your competitors",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(competitors_router, prefix="/api")
app.include_router(scraping_router, prefix="/api")
app.include_router(transcription_router, prefix="/api")
app.include_router(reports_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "IntelHarvest",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "competitors": "/api/competitors",
            "scrape": "/api/scrape",
            "transcribe": "/api/transcribe",
            "reports": "/api/reports",
        },
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
