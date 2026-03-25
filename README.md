# 🌱 AI Carbon Footprint Manager

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-purple.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.55-red.svg)](https://streamlit.io)
[![LangChain](https://img.shields.io/badge/LangChain-1.2-blue.svg)](https://langchain.com)
[![GHG Protocol](https://img.shields.io/badge/GHG_Protocol-Compliant-brightgreen.svg)](https://ghgprotocol.org)
[![Tests](https://img.shields.io/badge/Tests-57_passing-success.svg)](./tests)

> **Automated agentic platform for corporate carbon footprint management.**
> GHG Protocol Scopes 1, 2, 3 · ReACT AI agents · 3 live carbon APIs · FastAPI + Streamlit

---

## What this project does

This platform lets companies calculate, track and reduce their carbon footprint by combining:

- **AI agents** (LangChain/LangGraph ReACT) that reason over company documents
- **GHG Protocol calculator** with real emission factors (IEA 2023, ADEME, IPCC AR6)
- **REST API** with 7 route groups: calculation, companies, reports, decarbonization
- **Smart file import** — CSV/Excel/PDF with relevance validation (refuses off-topic docs)
- **Live data** from ElectricityMaps (real-time grid intensity) and CarbonInterface

---

## Quick start (3 minutes)

```bash
git clone https://github.com/satyanshu404/AI-carbon-footprint-manager
cd AI-carbon-footprint-manager

# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env   # set OPENAI_API_KEY and OPENAI_BASE_URL

# Terminal 1 — API
python -m uvicorn src.api.main:app --reload --port 8000

# Terminal 2 — UI
python -m streamlit run carbon_ui.py --server.port 8502
```

Open: http://localhost:8502 (UI) · http://localhost:8000/docs (API)

### OpenRouter Integration (NEW)

This project now supports **OpenRouter** — access 100+ models (GPT-4, Claude, Mistral, LLaMA) through one API:

```bash
# In .env
OPENAI_API_KEY=sk-or-v1-...  # Get from https://openrouter.ai/keys
OPENAI_BASE_URL=https://openrouter.ai/api/v1
MODEL_NAME=openai/gpt-4o-mini  # or mistralai/mistral-7b-instruct, etc.
```

**Benefits:**
- 💰 Cost optimization: Route simple tasks to cheaper models ($0.06/1M tokens)
- 🔄 Automatic fallback: If one model fails, try alternatives
- 📊 Usage tracking: Monitor token consumption and costs
- 🔌 Backward compatible: Works with existing OpenAI keys

See [docs/OPENROUTER_INTEGRATION.md](docs/OPENROUTER_INTEGRATION.md) for full guide.

---

## Project structure

```
AI-carbon-footprint-manager/
├── carbon_ui.py                   # Streamlit UI v4 — smart import, GHG dashboard
├── calculate_carbon_footprint.py  # Original: image/document analysis agent
├── decarbonization_protocol.py    # Tracking agent — SBTi, comparisons
├── search_engine_2.0.py           # RAG search engine (LlamaIndex self-route)
├── extract_data_model.py          # Data model template extractor
├── generate_data_models_2.0.py    # Company data model creator
├── constants.py                   # All config constants, centralized
│
├── src/
│   ├── api/
│   │   ├── main.py                # FastAPI app, all routers
│   │   ├── middleware/auth.py     # JWT HS256
│   │   └── routes/               # calculate, companies, reports, decarbonization,
│   │                              # integrations, agent, auth
│   ├── models/
│   │   └── co2_calculator.py     # GHG Protocol engine — Scopes 1, 2, 3
│   ├── database/
│   │   ├── models.py             # SQLAlchemy ORM + Pydantic schemas
│   │   └── migrations/           # Alembic scripts
│   └── utils/
│       └── carbon_agent.py       # LangGraph ReACT agent + 7 CO2 tools
│
├── tools/                        # LangChain tools (original repo)
├── prompts/prompts.py            # All LLM prompts
├── templates/                    # Output schemas (compact/simple)
├── Database/Indexes/             # LlamaIndex VectorStoreIndex (persisted)
├── tests/                        # 57 tests — pytest + in-memory SQLite
└── docker/                       # Dockerfile + docker-compose
```

---

## API — main endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/calculate/` | Full multi-scope footprint |
| POST | `/api/v1/calculate/electricity` | Scope 2 — electricity |
| POST | `/api/v1/calculate/fuel` | Scope 1 — combustion |
| POST | `/api/v1/calculate/flight` | Scope 3 — aviation |
| POST | `/api/v1/calculate/cloud` | Scope 2 — cloud compute |
| GET  | `/api/v1/calculate/emission-factors` | All factors (transparency) |
| POST | `/api/v1/companies/` | Create company |
| POST | `/api/v1/decarbonization/goals` | Set SBTi/Paris target |
| GET  | `/api/v1/decarbonization/progress/{id}` | Track trajectory |
| POST | `/api/v1/agent/query` | Natural language query |
| GET  | `/api/v1/integrations/electricitymaps/intensity/{zone}` | Live grid |

---

## Tests

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
# 57 passed · co2_calculator.py: 97% coverage
```

---

## Emission factors

| Source | Coverage | Year |
|--------|----------|------|
| IEA Electricity Factors | 22 countries | 2023 |
| ADEME Base Carbone | Fuels, transport, waste | 2023 |
| IPCC AR6 GWP100 | All GHGs | 2021 |
| ICAO + RF ×1.9 | Aviation | 2023 |
| SPECpower | Server TDP (T4→H100) | 2023 |

---

## Research context

Hitachi AI Research. Implements:
- Self-Route RAG (arxiv 2407.16833) — VectorStoreIndex or long-context LLM
- ReACT agents (arxiv 2210.03629) — Reason → Act → Observe
- GHG Protocol Corporate Standard
- IPCC SR1.5 Paris Agreement targets

---

*See `docs/` for architecture, workflow, and analysis guide.*
