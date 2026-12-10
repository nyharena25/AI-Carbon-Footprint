# CarbonOS — AI Carbon Footprint Manager

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B.svg)](https://streamlit.io)
[![GHG Protocol](https://img.shields.io/badge/GHG_Protocol-Scopes_1_2_3-0F4C3A.svg)](https://ghgprotocol.org)
[![Tests](https://img.shields.io/badge/Tests-72_passing-15803D.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Full-stack carbon accounting and decarbonization platform for Companies, Individuals, and Families.**
> 2024–2025 international emission datasets · Adaptive 3-profile UI · Dedicated automatic mobile app · FastAPI + Streamlit + AI Advisor

---

## Highlights

### 3 Tailored User Experiences (Distinct UI, Inputs & Reports)

| Profile | Visual Identity | Data Entry | Report & Outputs |
|---------|----------------|------------|------------------|
| **Company / ESG** | Executive slate & deep emerald | FTE, revenue ($M), consolidation boundary, Scope 1 (fuels, owned fleet, HVAC refrigerants), Scope 2 (dual location-based & market-based PPA/REC renewable %), Scope 3 (Cat 1 USEEIO spend, Cat 4 freight, Cat 5 waste, Cat 6 flights, Cat 7 commute), cloud/GPU, file import | **GHG Protocol Scope 1–2–3 Sankey diagram**, **10-year SBTi 1.5°C trajectory** (`−4.2%/yr`), **CSRD / ESRS E1, ISO 14064-1 & CBAM Legal Risk Register**, EU ETS (`$75/t`) & 2030 shadow carbon pricing (`$130/t`) exposure, auditable inventory table, Executive AI Advisor |
| **Individual** | Clean, beginner-friendly mint & teal | **Quick 60s Mode** (5 everyday questions: home, diet, commute, flights, shopping) + **Advanced Mode toggle** (exact kWh, green tariff %, fuel litres/m³, vehicle km, bill uploads) | Plain-English **Good / Room to Improve / High** verdict vs. national average & 2.5 tCO₂e target, simple charts, **user-benefits-first actions** (estimated annual savings, health & time perks before CO₂), Personal AI Coach |
| **Family / Household** | Warm linen, forest green & amber | Exact household composition (**Adults 18+, Teens 13–17, Children 6–12, Toddlers 0–5**), home size (m²), heating system + pre-calibrated 1-click Guided Family Estimator | Household total & per adult-equivalent vs. **age-adjusted family 1.5°C budget**, **age-weighted member share breakdown**, **Family Benefits Matrix** (budget savings, cleaner indoor air & kids' health, everyday comfort & kid-friendly habits), Family AI Advisor |

### Dedicated Mobile Application (Automatic Screen Detection)

- **Zero manual toggle buttons:** [ui/utils/viewport.py](ui/utils/viewport.py) detects mobile phones server-side (`User-Agent`) and narrow viewports client-side (`<= 768px`, including live window resizes and mobile simulators), automatically routing to [ui/mobile/app_mobile.py](ui/mobile/app_mobile.py).
- **Mobile-native architecture:** Single-column Organic Biophilic layout, **pinned 4-tab bottom navigation dock** (`Home · Log · Report · Coach`) with `env(safe-area-inset-bottom)` safe-area clearance, `48px` touch targets, `16px` inputs (prevents iOS focus zoom), circular SVG score ring, `2×2` Bento KPIs, compact progress bars, chat-bubble AI Coach with 1-tap quick prompts, and `prefers-reduced-motion` support.

### Fast Multi-Language Data Extraction & AI Advisor

- **Vectorized file importer** ([ui/utils/validators.py](ui/utils/validators.py)): Parses CSV (auto-detects `,` / `;` separators & European/US decimals like `1 250,50`), direct Excel (`.xlsx`/`.xls`), and text PDFs in **English, French, Spanish, and German**, routing columns accurately to CO₂e, electricity kWh/MWh, fuels, transport/flight km, waste kg, or procurement spend.
- **Profile-tailored AI Advisor** ([ui/utils/ai_prompt.py](ui/utils/ai_prompt.py), [src/utils/carbon_agent.py](src/utils/carbon_agent.py)): Supports **OpenRouter** (`OPENROUTER_API_KEY`) and **OpenAI** (`OPENAI_API_KEY`) with fast single-shot report generation, a LangGraph ReACT tool-calling agent for `/api/v1/agent/query`, interactive follow-up Q&A on reports, and a complete data-grounded built-in advisory fallback when running without an API key.
- **Proxy-safe backend bridge** ([ui/utils/backend_api.py](ui/utils/backend_api.py)): Bypasses `HTTP_PROXY` for loopback addresses (`127.0.0.1` / `localhost`), caches health checks (15s TTL), and falls back gracefully to local `CO2Calculator` computation if the API server is offline.

---

## 2024–2025 International Emission Datasets

All factors are centralized in [src/data/emission_factors.py](src/data/emission_factors.py):

| Domain | Source | Coverage |
|--------|--------|----------|
| **Grid Electricity** | Ember Global Electricity Review & IEA 2024–2025 | 39 countries + World average, dual location & market-based (renewable %) |
| **Fuels, Aviation, Transport, Waste** | UK DESNZ / DEFRA 2024 & ADEME Base Empreinte 2024 | 8 fuels, 4 flight haul tiers × 4 cabins (RF ×1.9), 21 transport/freight modes, 9 waste streams |
| **Fugitive Refrigerants** | IPCC AR6 WG1 GWP100 | R-410A, R-134a, R-32, R-404A, R-407C, R-290, R-744 |
| **Scope 3 Procurement (Cat 1)** | US EPA USEEIO v2.0 / Exiobase | 10 spend-based corporate categories (`kgCO₂e / USD`) |
| **Diet, Goods & Benchmarks** | Poore & Nemecek / OWID / Global Carbon Project 2024 / CDP | 6 diet profiles, 3 lifestyle tiers, OECD/ADEME age-bracket weights, 39 national per-capita averages, 11 corporate sector benchmarks |
| **Cloud & AI Compute** | Cloud Carbon Footprint (CCF) 2024 | AWS, GCP, Azure, Generic PUE + GPU TDP (`T4 → H100`) |

---

## Quick Start

### Local (Python 3.11+)

```bash
git clone git@github.com:nyharena25/AI-Carbon-Footprint.git
cd AI-Carbon-Footprint

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env             # optional: add OPENROUTER_API_KEY or OPENAI_API_KEY

# Terminal 1 — FastAPI backend
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Streamlit UI (auto-detects desktop vs mobile)
python -m streamlit run ui/app.py --server.port 8502
```

Open: `http://127.0.0.1:8502` (UI) · `http://127.0.0.1:8000/docs` (Swagger API)

### Docker Compose

```bash
docker compose -f docker/docker-compose.yml up --build
```

---

## Project Architecture

```text
AI-Carbon-Footprint/
├── src/
│   ├── data/
│   │   └── emission_factors.py   # 2024–2025 international factors & benchmarks
│   ├── models/
│   │   └── co2_calculator.py     # GHG Protocol engine, age-weighted family & corporate risk
│   ├── database/
│   │   ├── models.py             # SQLAlchemy ORM + Pydantic v2 schemas
│   │   └── migrations/           # Alembic migrations (SQLite dev / PostgreSQL prod)
│   ├── api/
│   │   ├── main.py               # FastAPI app & middleware
│   │   ├── middleware/auth.py    # HS256 JWT & static API-key auth
│   │   └── routes/               # calculate, companies, reports, decarbonization,
│   │                             # integrations, agent, auth
│   └── utils/
│       └── carbon_agent.py       # OpenRouter / OpenAI LLM & LangGraph ReACT agent
├── ui/
│   ├── app.py                    # Entry point + automatic desktop/mobile router
│   ├── components/               # Desktop 4-step wizard (step0..step3)
│   ├── mobile/                   # Dedicated mobile app (4-tab dock + mobile CSS)
│   ├── styles/theme.py           # Profile-adaptive desktop CSS themes
│   └── utils/                    # viewport, backend_api, validators, ai_prompt, helpers, icons, session
├── tests/                        # 72 pytest unit & API tests (isolated in-memory SQLite)
├── docker/                       # Dockerfile, Dockerfile.streamlit, docker-compose.yml
├── docs/ARCHITECTURE.md          # Detailed system architecture & data flow
├── alembic.ini
├── pyproject.toml
├── requirements.txt
└── LICENSE                       # MIT License
```

---

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Service health check |
| `POST` | `/api/v1/calculate/` | Full multi-scope calculation (Scopes 1, 2, 3 + custom imports) |
| `POST` | `/api/v1/calculate/electricity` | Scope 2 — electricity (location or market-based renewable %) |
| `POST` | `/api/v1/calculate/fuel` | Scope 1 — stationary/mobile fuel combustion |
| `POST` | `/api/v1/calculate/flight` | Scope 3 — aviation (4 haul tiers × 4 cabins × trips/yr) |
| `POST` | `/api/v1/calculate/cloud` | Scope 2 — cloud & GPU compute |
| `POST` | `/api/v1/calculate/save` | Calculate and persist a report for an existing company |
| `GET` | `/api/v1/calculate/emission-factors` | Full 2024–2025 emission factor & country benchmark catalog |
| `POST/GET/DELETE` | `/api/v1/companies/` | Company CRUD |
| `GET/PATCH` | `/api/v1/reports/{report_id}` | Report retrieval & status workflow (`draft` → `submitted` → `verified`) |
| `POST` | `/api/v1/decarbonization/goals` | Define SBTi / Paris 1.5°C / Net Zero target |
| `GET` | `/api/v1/decarbonization/progress/{company_id}` | Track decarbonization trajectory |
| `GET` | `/api/v1/decarbonization/compare/{a}/{b}` | Side-by-side company comparison |
| `POST` | `/api/v1/agent/query` | Natural-language carbon calculation query (ReACT agent) |
| `GET` | `/api/v1/integrations/status` | External carbon API status (CarbonInterface, Climatiq, ElectricityMaps) |
| `POST` | `/api/v1/auth/token` | Issue HS256 JWT access token |

---

## Testing & Linting

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
ruff check src/ ui/ tests/
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for architecture details.

---

## Disclaimer & License

Emission calculations use published 2024–2025 international reference factors for decision support and sustainability reporting preparation; statutory disclosures (e.g. CSRD/ESRS E1, ISO 14064-1) should undergo independent third-party verification against primary invoices.

Released under the **[MIT License](LICENSE)** — Copyright © 2026 Ny Harena (`nyharena25`).
