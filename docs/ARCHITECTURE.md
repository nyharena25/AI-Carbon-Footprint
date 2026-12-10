# Architecture — CarbonOS (AI Carbon Footprint Manager)

## System Layers

```text
Browser / Phone
  │
  ▼
ui/app.py ──► ui/utils/viewport.py (auto User-Agent + viewport width <= 768px)
  ├── Desktop (> 768px)  ──► ui/components/step0..step3 + ui/styles/theme.py
  └── Mobile  (<= 768px) ──► ui/mobile/app_mobile.py   + ui/mobile/theme_mobile.py
        │
        │  HTTP via ui/utils/backend_api.py (proxy-safe loopback + local fallback)
        ▼
FastAPI Backend (src/api/main.py)
  ├── /api/v1/calculate        ──► src/models/co2_calculator.py + src/data/emission_factors.py
  ├── /api/v1/companies        ──► src/database/models.py (SQLAlchemy)
  ├── /api/v1/reports          ──► src/database/models.py
  ├── /api/v1/decarbonization  ──► SBTi / Paris trajectory & peer comparison
  ├── /api/v1/integrations     ──► CarbonInterface, Climatiq, ElectricityMaps (httpx)
  ├── /api/v1/agent            ──► src/utils/carbon_agent.py (LangGraph ReACT / direct LLM)
  └── /api/v1/auth             ──► src/api/middleware/auth.py (HS256 JWT / API key)
        │
        ▼
SQLite (local dev/test) or PostgreSQL (Docker / prod) via Alembic migrations
```

## Calculation & Benchmark Engine

- **[src/data/emission_factors.py](../src/data/emission_factors.py)** — Centralized 2024–2025 international factors (Ember/IEA 2024–2025 across 39 countries, UK DESNZ 2024, ADEME Base Empreinte 2024, IPCC AR6 GWP100, USEEIO v2.0, Global Carbon Project 2024, CCF 2024).
- **[src/models/co2_calculator.py](../src/models/co2_calculator.py)** — GHG Protocol Scope 1, 2 (dual location & market-based renewable %), and 3 engine, plus:
  - `family_adult_equivalents()` — OECD/ADEME age-weighted household scaling (`adult=1.0`, `teen 13–17=0.85`, `child 6–12=0.60`, `toddler 0–5=0.35`).
  - `corporate_risk_metrics()` — `tCO₂e/FTE`, `tCO₂e/$M revenue`, sector peer comparison, EU ETS (`$75/t`) and 2030 shadow (`$130/t`) carbon pricing exposure, CSRD & CBAM flags, SBTi `−4.2%/yr` trajectory.

## UI Architecture (`ui/`)

- **Automatic Device Routing:** `ui/utils/viewport.py` detects mobile phones on first render via HTTP `User-Agent` and monitors `window.parent.innerWidth` on load and resize (`<= 768px` → dedicated Mobile Page, `> 768px` → Desktop Page). Both views share the exact same `st.session_state`, calculator, file parser, and AI advisor.
- **Desktop (`ui/components/`):** 4-step workflow tailored per profile (`company`, `individual`, `family`), featuring a GHG Protocol Sankey flow diagram, 10-year SBTi 1.5°C trajectory chart, CSRD/ISO/CBAM legal risk register, benefits-first personal plan, and age-weighted family report.
- **Mobile (`ui/mobile/`):** Dedicated single-column Organic Biophilic mobile app with a pinned 4-tab bottom navigation dock (`Home`, `Log`, `Report`, `Coach`), `48px` touch targets, circular SVG score ring, `2×2` Bento KPIs, compact progress bars, and chat-bubble AI Coach.
- **File Extraction (`ui/utils/validators.py`):** Vectorized EN/FR/ES/DE parser for CSV, direct Excel, and text PDFs with European/US number normalization and activity-column routing.

## LLM & Advisor Configuration

Key resolution order in [src/utils/carbon_agent.py](../src/utils/carbon_agent.py):
1. `OPENROUTER_API_KEY` → OpenRouter (`OPENAI_BASE_URL` or `https://openrouter.ai/api/v1`) with `MODEL_NAME` (default `openai/gpt-4o-mini`).
2. `OPENAI_API_KEY` (+ optional `OPENAI_BASE_URL`) → OpenAI or compatible gateway.
3. No key configured → [ui/utils/ai_prompt.py](../ui/utils/ai_prompt.py) generates a complete data-grounded built-in advisory report and handles follow-up Q&A locally.

## Database & Migrations

- Local default: `sqlite:///./carbon_footprint.db` (auto-created on API startup; tests isolate in `sqlite:///:memory:`).
- Production / Docker: PostgreSQL via `DATABASE_URL` and Alembic (`alembic upgrade head`, configured in [alembic.ini](../alembic.ini) and [src/database/migrations/env.py](../src/database/migrations/env.py)).
