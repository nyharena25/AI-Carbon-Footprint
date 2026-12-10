# AI Carbon Footprint Manager

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-purple.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-red.svg)](https://streamlit.io)
[![GHG Protocol](https://img.shields.io/badge/GHG_Protocol-Compliant-brightgreen.svg)](https://ghgprotocol.org)

> **Automated platform for corporate and personal carbon footprint management.**
> GHG Protocol Scopes 1, 2, 3 · LangGraph ReACT agent · External carbon APIs · FastAPI + Streamlit

---

## Features

- **GHG Protocol calculator** ([src/models/co2_calculator.py](src/models/co2_calculator.py)) — Scope 1 (fuels, vehicles), Scope 2 (electricity, cloud compute), Scope 3 (flights with ICAO RF ×1.9, freight, commuting, waste) using IEA 2023, ADEME, UK DESNZ, and IPCC AR6 factors.
- **FastAPI REST API** ([src/api/main.py](src/api/main.py)) — 7 route groups: calculation, companies, reports, decarbonization tracking, live external APIs (CarbonInterface, Climatiq, ElectricityMaps), AI agent, and JWT/API-key auth.
- **Streamlit UI** ([ui/app.py](ui/app.py)) — 4-step wizard (Profile → Sources / CSV-Excel-PDF import with relevance validation → Review → Report + AI narrative).
- **ReACT AI agent** ([src/utils/carbon_agent.py](src/utils/carbon_agent.py)) — OpenRouter and OpenAI compatible LangGraph agent backed by the calculator tools.

---

## Quick start

```bash
git clone git@github.com:nyharena25/AI-Carbon-Footprint.git
cd AI-Carbon-Footprint

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env             # optional: set OPENROUTER_API_KEY or OPENAI_API_KEY

# Terminal 1 — FastAPI backend
python -m uvicorn src.api.main:app --reload --port 8000

# Terminal 2 — Streamlit UI
python -m streamlit run ui/app.py --server.port 8502
```

Open: `http://localhost:8502` (UI) · `http://localhost:8000/docs` (Swagger API)

### Docker Compose

```bash
docker compose -f docker/docker-compose.yml up --build
```

---

## Project structure

```text
AI-Carbon-Footprint/
├── src/
│   ├── api/
│   │   ├── main.py               # FastAPI app & router registration
│   │   ├── middleware/auth.py    # HS256 JWT & static API key auth
│   │   └── routes/               # calculate, companies, reports, decarbonization,
│   │                             # integrations, agent, auth
│   ├── database/
│   │   ├── models.py             # SQLAlchemy ORM + Pydantic schemas
│   │   └── migrations/           # Alembic migrations
│   ├── models/
│   │   └── co2_calculator.py     # GHG Protocol engine (Scopes 1, 2, 3)
│   └── utils/
│       └── carbon_agent.py       # LangGraph ReACT agent (OpenRouter / OpenAI)
├── ui/
│   ├── app.py                    # Streamlit entry point
│   ├── components/               # step0_profile, step1_sources, step2_review, step3_report
│   ├── styles/theme.py           # Design system CSS
│   └── utils/                    # backend_api, validators, helpers, ai_prompt, session, icons
├── tests/                        # pytest suite (in-memory SQLite)
├── docker/                       # Dockerfile, Dockerfile.streamlit, docker-compose.yml
├── docs/ARCHITECTURE.md          # System architecture & data flow
├── alembic.ini
├── pyproject.toml
└── requirements.txt
```

---

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/v1/calculate/` | Full multi-scope footprint |
| `POST` | `/api/v1/calculate/electricity` | Scope 2 — electricity |
| `POST` | `/api/v1/calculate/fuel` | Scope 1 — fuel combustion |
| `POST` | `/api/v1/calculate/flight` | Scope 3 — aviation |
| `POST` | `/api/v1/calculate/cloud` | Scope 2 — cloud compute |
| `POST` | `/api/v1/calculate/save` | Calculate and persist report |
| `GET` | `/api/v1/calculate/emission-factors` | All built-in emission factors |
| `POST/GET/DELETE` | `/api/v1/companies/` | Company CRUD |
| `GET/PATCH` | `/api/v1/reports/{report_id}` | Report lookup & status workflow |
| `POST` | `/api/v1/decarbonization/goals` | Set SBTi / Paris 1.5°C target |
| `GET` | `/api/v1/decarbonization/progress/{company_id}` | Track decarbonization trajectory |
| `GET` | `/api/v1/decarbonization/compare/{a}/{b}` | Side-by-side comparison |
| `POST` | `/api/v1/agent/query` | Natural language carbon query |
| `GET` | `/api/v1/integrations/status` | External API configuration status |
| `POST` | `/api/v1/auth/token` | Issue HS256 JWT access token |

---

## Testing & linting

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
ruff check src/ ui/ tests/
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the architecture and data flow overview.
