# Architecture — AI Carbon Footprint Manager

## Layers

```text
Streamlit UI (ui/app.py)
  │  HTTP via ui/utils/backend_api.py (BACKEND_URL, default http://127.0.0.1:8000)
  ▼
FastAPI Backend (src/api/main.py)
  ├── /api/v1/calculate        → src/models/co2_calculator.py
  ├── /api/v1/companies        → src/database/models.py (SQLAlchemy)
  ├── /api/v1/reports          → src/database/models.py
  ├── /api/v1/decarbonization  → trajectory & SBTi tracking
  ├── /api/v1/integrations     → CarbonInterface, Climatiq, ElectricityMaps (httpx)
  ├── /api/v1/agent            → src/utils/carbon_agent.py (LangGraph ReACT)
  └── /api/v1/auth             → src/api/middleware/auth.py (HS256 JWT / API key)
  │
  ▼
SQLite (dev/test) or PostgreSQL (Docker / prod) via Alembic migrations
```

## UI flow (`ui/`)

1. **Step 0 (`ui/components/step0_profile.py`)** — Choose profile (`company`, `individual`, `family`), country (sets IEA grid factor), reporting year, and entry period (`annual`, `monthly`, `daily`).
2. **Step 1 (`ui/components/step1_sources.py`)** — Add emissions manually or import CSV/Excel/PDF files validated by `ui/utils/validators.py` (relevance score 0–100; files scoring `< 45` are refused). Extensive quantities scale by period; flights scale by `trips_per_year` to preserve haul classification.
3. **Step 2 (`ui/components/step2_review.py`)** — Review all sources, send them to `POST /api/v1/calculate/` via `ui/utils/backend_api.py`, and optionally invoke `ui/utils/ai_prompt.py` → `src/utils/carbon_agent.py` for the 5-section narrative report.
4. **Step 3 (`ui/components/step3_report.py`)** — Display climate urgency gauge, scope KPIs, Plotly charts, Paris 1.5°C benchmarks, environmental equivalents, AI report, and JSON/CSV downloads.

## LLM configuration (`src/utils/carbon_agent.py`)

Key resolution order:
1. `OPENROUTER_API_KEY` → calls OpenRouter (`OPENAI_BASE_URL` or `https://openrouter.ai/api/v1`) with `MODEL_NAME` (default `openai/gpt-4o-mini`).
2. `OPENAI_API_KEY` (+ optional `OPENAI_BASE_URL`) → calls OpenAI or any OpenAI-compatible gateway.
3. No key configured → calculation, API, and UI continue working; AI endpoints return a clear error dict instead of crashing.

## Database & migrations

- Local default: `sqlite:///./carbon_footprint.db` (auto-created on API startup via `create_tables()`).
- Production / Docker: PostgreSQL via `DATABASE_URL` and Alembic (`alembic upgrade head`, configured in [alembic.ini](../alembic.ini) and [src/database/migrations/env.py](../src/database/migrations/env.py)).
