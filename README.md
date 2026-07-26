# IntelHarvest

**Competitive intelligence platform with web scraping, transcription, and AI-powered analysis.**

IntelHarvest is a backend API that monitors your competitors by scraping their websites, transcribing their audio/video content, and generating detailed intelligence reports using GPT-4.

---

## Features

- **Web Scraping Engine** — Headless browser scraping via Playwright with change detection (diff hashing)
- **Audio Transcription** — Transcribe YouTube videos, podcasts, and audio files using OpenAI Whisper (local) or AssemblyAI (cloud)
- **AI Intelligence Reports** — GPT-4 powered competitive analysis covering pricing, features, messaging, and trends
- **Change Detection** — Content hashing to detect when competitor pages change
- **Async Job Queue** — Celery + Redis for background scraping and transcription jobs
- **Scheduled Monitoring** — Weekly automated scraping of all tracked competitors
- **REST API** — Full CRUD with pagination, filtering, and auto-generated Swagger docs

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | [FastAPI](https://fastapi.tiangolo.com/) (Python 3.11+) |
| Scraping | [Playwright](https://playwright.dev/) + [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) |
| Transcription | [OpenAI Whisper](https://github.com/openai/whisper) (local) or [AssemblyAI](https://www.assemblyai.com/) (cloud) |
| AI Analysis | [OpenAI GPT-4](https://platform.openai.com/) |
| Database | [PostgreSQL](https://www.postgresql.org/) via [SQLAlchemy 2.0](https://docs.sqlalchemy.org/) |
| Migrations | [Alembic](https://alembic.sqlalchemy.org/) |
| Task Queue | [Celery](https://docs.celeryq.dev/) + [Redis](https://redis.io/) |
| Video Download | [yt-dlp](https://github.com/yt-dlp/yt-dlp) |

---

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- ffmpeg (for audio processing)
- yt-dlp (for YouTube downloads)

### Quick Start

```bash
git clone https://github.com/danielosinor123-gif/intelharvest.git
cd intelharvest
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
playwright install chromium
```

### Configuration

```bash
cp .env.example .env
```

Edit `.env` with your database URL, Redis URL, and OpenAI API key.

### Run with Docker

```bash
docker compose up -d
```

This starts PostgreSQL, Redis, the API server (port 8000), Celery worker, and Celery beat scheduler.

### Run Locally

```bash
# Start database and Redis only
docker compose up -d postgres redis

# Start the API
uvicorn app.main:app --reload --port 8000

# Start the Celery worker (separate terminal)
celery -A app.tasks.worker worker -l info -c 2

# Start the scheduler (separate terminal)
celery -A app.tasks.worker beat -l info
```

Open [http://localhost:8000/docs] for the interactive Swagger UI.

---

## API Endpoints

### Competitors

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/competitors` | Add a competitor to track |
| `GET` | `/api/competitors` | List all competitors |
| `GET` | `/api/competitors/{id}` | Get competitor details |
| `PUT` | `/api/competitors/{id}` | Update competitor |
| `DELETE` | `/api/competitors/{id}` | Remove competitor |

### Scraping

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/scrape` | Trigger a scrape job |
| `GET` | `/api/scrape/results` | List scrape results |
| `GET` | `/api/scrape/results/{id}` | Get specific result |

### Transcription

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/transcribe` | Submit URL for transcription |
| `GET` | `/api/transcribe/results` | List transcriptions |
| `GET` | `/api/transcribe/results/{id}` | Get transcription + segments |

### Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/reports/generate` | Generate an intel report |
| `GET` | `/api/reports` | List all reports |
| `GET` | `/api/reports/{id}` | Get full report |

---

## Usage Example

### 1. Add a competitor

```bash
curl -X POST http://localhost:8000/api/competitors \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corp",
    "domain": "https://acme.com",
    "pricing_url": "https://acme.com/pricing",
    "blog_url": "https://acme.com/blog",
    "youtube_channel_url": "https://youtube.com/@acme"
  }'
```

### 2. Scrape their website

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"competitor_id": "<id-from-step-1>"}'
```

### 3. Transcribe their latest video

```bash
curl -X POST http://localhost:8000/api/transcribe \
  -H "Content-Type: application/json" \
  -d '{
    "competitor_id": "<id>",
    "source_url": "https://youtube.com/watch?v=...",
    "source_type": "youtube"
  }'
```

### 4. Generate an intelligence report

```bash
curl -X POST http://localhost:8000/api/reports/generate \
  -H "Content-Type: application/json" \
  -d '{"competitor_id": "<id>"}'
```

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    FastAPI (port 8000)                     │
│  REST API  •  Swagger docs  •  CORS                       │
└───────────┬──────────────┬──────────────┬────────────────┘
            │              │              │
     ┌──────▼──────┐ ┌────▼─────┐ ┌─────▼──────┐
     │  Competitors │ │ Scraping │ │Transcription│
     │  CRUD API    │ │   API    │ │    API     │
     └──────┬──────┘ └────┬─────┘ └─────┬──────┘
            │              │              │
            │        ┌─────▼──────┐ ┌────▼──────────┐
            │        │  Celery    │ │   Celery      │
            │        │  Worker    │ │   Worker      │
            │        │ (scrape)   │ │ (transcribe)  │
            │        └─────┬──────┘ └────┬──────────┘
            │              │              │
     ┌──────▼──────────────▼──────────────▼──────────┐
     │              PostgreSQL + Redis                │
     └───────────────────────────────────────────────┘

     ┌───────────────────────────────────────────────┐
     │              External Services                │
     │  Playwright • Whisper • AssemblyAI • OpenAI   │
     └───────────────────────────────────────────────┘
```

---

## Project Structure

```
intelharvest/
├── app/
│   ├── main.py              # FastAPI application entry
│   ├── config.py            # Settings via pydantic-settings
│   ├── database.py          # SQLAlchemy async engine + session
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── competitor.py
│   │   ├── scrape_result.py
│   │   ├── transcription.py
│   │   └── report.py
│   ├── schemas/             # Pydantic request/response schemas
│   ├── api/                 # Route handlers
│   │   ├── competitors.py
│   │   ├── scraping.py
│   │   ├── transcription.py
│   │   └── reports.py
│   ├── services/            # Business logic
│   │   ├── scraper.py       # Playwright scraping engine
│   │   ├── transcriber.py   # Whisper / AssemblyAI pipeline
│   │   └── analyzer.py      # GPT-4 analysis
│   └── tasks/               # Celery async tasks
│       ├── worker.py        # Celery app config + beat schedule
│       ├── scrape_tasks.py
│       └── transcribe_tasks.py
├── alembic/                 # Database migrations
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit with conventional commits: `git commit -m "feat: add my feature"`
4. Push and open a Pull Request

Please run `pytest` and ensure all tests pass before submitting.

---

## License

MIT
