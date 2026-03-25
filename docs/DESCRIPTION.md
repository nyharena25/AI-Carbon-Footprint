# 📋 Project Description — AI Carbon Footprint Manager

## In one sentence

An automated agentic platform that helps companies measure, understand and reduce their carbon footprint — combining a GHG Protocol-compliant calculator, AI agents, and live external APIs in a single deployable system.

---

## The problem it solves

Companies need to report their carbon emissions (ESG regulations, investor requirements, net zero commitments) but face three obstacles:

1. **Data is scattered** — electricity bills, fuel invoices, travel records, supplier ESG reports are in different formats (PDF, Excel, CSV, HTML)
2. **Calculations are complex** — GHG Protocol has 15 Scope 3 categories, 22+ country emission factors, radiative forcing for aviation, PUE for cloud
3. **Context is missing** — a number like "12,000 kgCO2e" means nothing without comparison to Paris Agreement targets or industry benchmarks

This platform addresses all three.

---

## Who it is for

| User | What they do |
|------|-------------|
| **Sustainability manager** | Upload ESG reports → get structured carbon footprint → download report |
| **Data analyst** | Upload CSV datasets (energy consumption, vehicle fleet) → automatic calculation |
| **ESG consultant** | Compare client companies side by side on decarbonization trajectory |
| **AI researcher** (Hitachi) | Test ReACT agents on document analysis, RAG over ESG data |
| **Developer** | Use the REST API to integrate carbon calculations into other systems |

---

## What makes it different

### 1. Intelligent file validation
Most carbon tools crash or silently produce wrong results with unexpected files. This system scores every uploaded document (0-100) before processing:

```
Marketing brochure      → score 5/100   → "Not carbon data. Refusing."
HR payroll CSV          → score 0/100   → "No emission columns found."
GHG Protocol report     → score 85/100  → "Carbon data confirmed. Proceed."
Carbon_Emission.csv     → score 100/100 → "Direct CO2 column detected."
```

### 2. All emission factors are traceable
Every calculation is backed by a named source:
- France electricity: IEA 2023 = 57 gCO2/kWh
- Diesel: ADEME Base Carbone 2023 = 2.683 kgCO2e/litre
- Aviation: ICAO + IPCC AR6 radiative forcing × 1.9
- Cloud: SPECpower TDP × PUE × grid intensity × (1 - renewable%)

### 3. Context, not just numbers
Results are shown against Paris Agreement benchmarks:
- "This footprint = 312% of the Paris 1.5°C annual per-person budget"
- "Equivalent to 1,142 days of carbon budget"
- "3.1× the 2,500 kgCO2e annual allocation"

### 4. Six ways to input data
Users can enter emissions through manual forms, file upload (CSV/Excel/PDF), the REST API, or natural language via the AI agent.

---

## Technical stack

### Why these technologies were chosen

**Python + FastAPI** — FastAPI's async support and automatic OpenAPI generation make it ideal for a data-intensive calculation service. Pydantic validation catches bad inputs before they reach the calculator.

**Streamlit** — Rapid prototyping of data dashboards without frontend framework overhead. Suitable for research tools.

**LangChain/LangGraph** — ReACT agents can reason over multi-step calculations ("first find the emission factor for France, then multiply by the kWh, then convert to equivalents"). LangGraph's compiled graph handles tool errors more cleanly than the deprecated AgentExecutor.

**LlamaIndex** — Vector store optimized for document retrieval. The self-routing approach (arxiv 2407.16833) avoids unnecessary API calls for simple queries.

**SQLAlchemy + Alembic** — ORM abstraction allows SQLite in development and PostgreSQL in production with zero code changes. Alembic handles schema migrations.

**Plotly** — Interactive charts that render in Streamlit without additional setup.

---

## Scope of calculations

### Scope 1 — Direct emissions
What the company directly controls and burns:
- Fuel combustion (petrol, diesel, natural gas, LPG, coal, heating oil)
- Company-owned vehicle fleet

### Scope 2 — Purchased energy
Energy bought from external providers:
- Electricity (22 country grid factors, IEA 2023)
- Cloud computing (AWS, GCP, Azure, generic — includes PUE and renewable share)

### Scope 3 — Value chain
Everything else (often 70-90% of total for most companies):
- Business travel: flights (with radiative forcing), train, car
- Employee commuting (10 vehicle types)
- Freight transport (truck, ship, air — per tonne-km)
- Waste (7 types: mixed, paper, food, plastic, e-waste, glass, metal)

---

## Decarbonization frameworks supported

| Framework | Annual reduction | Target |
|-----------|-----------------|--------|
| SBTi 1.5°C | 4.2% absolute/year | Science-based |
| Paris 1.5°C | 7.6% absolute/year | 45% by 2030 vs 2010 |
| Net Zero 2050 | 3.3% absolute/year | Net zero by 2050 |
| Custom | User-defined | Flexible |

The tracking agent computes trajectory (ahead / on_track / behind / critical) based on actual reports vs expected linear path.

---

## Limitations and known gaps

**What the system does NOT do:**
- Scope 3 categories 1-4 and 8-15 (purchased goods, capital goods, investments, product use, end-of-life) — would require full supply chain data
- Uncertainty quantification — calculations return point estimates, not confidence intervals
- Life cycle assessment (LCA) — requires product-specific data
- Real-time IoT sensor integration — data must be manually entered or uploaded

**Data quality dependencies:**
- Emission factors update annually — the IEA publishes new electricity factors each May
- Company-reported data quality is not verified
- PDF extraction quality depends on PDF structure (scanned PDFs yield no text)

---

## Project history

This system was built in stages during the session:

| Phase | What was built |
|-------|---------------|
| 1 | AGENTS.md — analyzed original repo structure |
| 2 | `src/models/co2_calculator.py` — GHG Protocol engine (the original was marked INCOMPLETE) |
| 3 | `src/api/` — complete REST API (7 route groups) |
| 4 | `src/database/models.py` — ORM + Alembic migrations |
| 5 | `src/utils/carbon_agent.py` — LangGraph ReACT agent |
| 6 | `tests/` — 57 tests with GHG Protocol benchmarks |
| 7 | `docker/` — multi-stage Dockerfile + docker-compose |
| 8 | `carbon_ui.py` v1→v4 — Streamlit UI, iteratively fixed |
| 9 | File validation engine — relevance scoring, pagination |
| 10 | This documentation |

The original repo's `calculate_carbon_footprint.py` was marked **INCOMPLETE** in the README. It has been completed as `carbon_ui.py` with a different approach (Streamlit form UI) while the original file (LangChain image agent) is preserved intact.
