# 🏗️ Architecture — AI Carbon Footprint Manager

## Overview

The system is organized in **5 independent layers** that communicate through clear interfaces.
Each layer can be understood, tested, and replaced without touching the others.

```
┌─────────────────────────────────────────────────────────────────────┐
│  LAYER 1 — USER INTERFACE                                           │
│  carbon_ui.py (Streamlit)    calculate_carbon_footprint.py          │
│  decarbonization_protocol.py  search_engine_2.0.py                  │
└────────────────────┬────────────────────────────────────────────────┘
                     │ HTTP (localhost:8000) or direct Python import
┌────────────────────▼────────────────────────────────────────────────┐
│  LAYER 2 — REST API                                                 │
│  src/api/main.py (FastAPI)                                          │
│  ├── /api/v1/calculate    ← emission calculations                   │
│  ├── /api/v1/companies    ← company CRUD                            │
│  ├── /api/v1/reports      ← report management                       │
│  ├── /api/v1/decarbonization ← SBTi goals + tracking               │
│  ├── /api/v1/integrations ← external carbon APIs                   │
│  ├── /api/v1/agent        ← natural language queries                │
│  └── /api/v1/auth         ← JWT tokens                             │
└────────────────────┬────────────────────────────────────────────────┘
                     │ Python function calls
┌────────────────────▼────────────────────────────────────────────────┐
│  LAYER 3 — BUSINESS LOGIC                                           │
│  src/models/co2_calculator.py    ← GHG Protocol math engine         │
│  src/utils/carbon_agent.py       ← LangGraph ReACT agent            │
│  tools/tools.py                  ← LangChain tools                  │
└────────────────────┬────────────────────────────────────────────────┘
                     │ SQLAlchemy ORM calls
┌────────────────────▼────────────────────────────────────────────────┐
│  LAYER 4 — DATA                                                     │
│  src/database/models.py          ← ORM + Pydantic schemas           │
│  SQLite (dev) / PostgreSQL (prod)                                   │
│  Database/Indexes/VectorStoreIndex ← LlamaIndex RAG index           │
└────────────────────┬────────────────────────────────────────────────┘
                     │ HTTP / API keys
┌────────────────────▼────────────────────────────────────────────────┐
│  LAYER 5 — EXTERNAL SERVICES                                        │
│  OpenAI API          ← LLM for agents                               │
│  Google Custom Search ← web search tool                             │
│  CarbonInterface     ← electricity/flight emission estimates        │
│  Climatiq            ← emission factor database                     │
│  ElectricityMaps     ← real-time grid carbon intensity              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Layer 1 — User Interface

### carbon_ui.py (our new UI, v4)

```
carbon_ui.py
├── CSS + page config
├── compute_relevance_score()   ← validation engine (0-100 score)
├── parse_csv_smart()           ← CSV/Excel parsing + validation
├── parse_pdf_smart()           ← PDF parsing + off-topic refusal
├── render_paginated_table()    ← large file display (no crash)
├── climate_context()           ← Paris Agreement benchmarks
│
├── STEP 1: Add sources
│   ├── File import expander    ← CSV/Excel/PDF + aggregation modes
│   └── Manual source forms     ← Electricity, Fuel, Flight, Transport,
│                                  Cloud compute, Waste
├── STEP 2: Review
│   └── Paginated table + confirmation
│
└── STEP 3: Results
    ├── KPI cards (Total, S1, S2, S3)
    ├── Climate assessment alert
    ├── Paris Agreement progress bars
    ├── Scope pie chart + category bar chart
    ├── Environmental equivalents (SVG icons)
    └── Reduction recommendations
```

### Original Streamlit apps (repo)

```
calculate_carbon_footprint.py   ← Upload image → agent analyzes → CO2 estimate
decarbonization_protocol.py     ← 3 modes: auto tracking / custom Q&A / side-by-side
search_engine_2.0.py            ← company name → product data model (compact/simple)
extract_data_model.py           ← documentation → JSON data model template
generate_data_models_2.0.py     ← templates → company-specific data models
```

---

## Layer 2 — REST API

### Application (src/api/main.py)

```python
FastAPI app
├── lifespan           # DB tables created on startup
├── CORS middleware     # allow all origins (restrict in prod)
├── GZip middleware     # compress responses > 1KB
├── Error handlers      # ValueError → 422, Exception → 500
└── 7 routers included
```

### Route groups

```
/api/v1/calculate/
├── POST /              FullCalculationInput → CalculationResponse
├── POST /electricity   ElectricityInput → EmissionResult dict
├── POST /fuel          FuelInput → EmissionResult dict
├── POST /flight        FlightInput → EmissionResult dict
├── POST /cloud         CloudComputeInput → EmissionResult dict
├── POST /save          FullCalculationInput + company_id → report_id (DB)
└── GET  /emission-factors → all factors as JSON

/api/v1/companies/
├── POST /              CompanyCreate → CompanyRead (201)
├── GET  /              list, skip/limit pagination
├── GET  /{id}          CompanyRead
└── DELETE /{id}        204

/api/v1/reports/
├── GET  /{report_id}   FootprintReportRead
├── GET  /company/{id}  list, ordered by year desc
└── PATCH /{id}/status  draft → submitted → verified

/api/v1/decarbonization/
├── POST /goals         DecarbonizationGoalCreate → goal + sbti note
├── GET  /progress/{id} ProgressReport (trajectory, days_remaining)
├── GET  /compare/{a}/{b} side-by-side metrics
└── GET  /frameworks    SBTi, Paris 1.5°C, Net Zero 2050 reference

/api/v1/integrations/
├── POST /carboninterface/electricity
├── POST /carboninterface/flight
├── POST /climatiq/electricity
├── GET  /electricitymaps/intensity/{zone}
├── GET  /electricitymaps/breakdown/{zone}
└── GET  /status        which API keys are configured

/api/v1/agent/
├── POST /query         natural language → ReACT agent → answer
└── GET  /examples

/api/v1/auth/
└── POST /token         username+password → JWT bearer token
```

### Authentication (src/api/middleware/auth.py)

```
JWT HS256 (no external library — pure Python hmac + hashlib)
├── create_token(subject, expires_in=86400)  → signed JWT
├── verify_token(token) → payload dict or raises ValueError
└── get_current_user()  → FastAPI dependency

Modes:
  AUTH_ENABLED=false  → all requests pass (development default)
  AUTH_ENABLED=true   → JWT required OR static API_KEY header
```

---

## Layer 3 — Business Logic

### CO2 Calculator (src/models/co2_calculator.py)

This is the core of the entire system. All calculations are deterministic, traceable, and unit-tested.

```
CO2Calculator
│
├── SCOPE 1 — Direct emissions
│   ├── fuel_combustion(FuelType, quantity) → kgCO2e
│   └── vehicle_km(vehicle_type, km, occupancy) → kgCO2e
│
├── SCOPE 2 — Purchased energy
│   ├── electricity_consumption(kwh, country_code) → kgCO2e
│   └── cloud_compute(provider, cpu_h, gpu_type, gpu_h) → kgCO2e
│        Formula: Energy(kWh) × PUE × GridIntensity × (1 - renewable_pct)
│
├── SCOPE 3 — Value chain
│   ├── flight(km, passengers, class, RF=True) → kgCO2e
│   │    Radiative forcing ×1.9 included (IPCC AR6)
│   ├── freight_transport(mode, tonne_km) → kgCO2e
│   ├── employee_commute(vehicle, km/day, days, employees) → kgCO2e
│   └── waste(kg, waste_type) → kgCO2e
│
├── build_report(results, company, year) → CarbonFootprintReport
│    .total_kgco2e / .scope1/2/3_kgco2e / .to_dict()
│
└── Static equivalents
     tree_equivalent(kg) → trees needed (21 kg CO2/tree/yr, FAO)
     car_km_equivalent(kg) → km in petrol car (192 gCO2/km, ADEME)
     smartphone_charges_equivalent(kg) → charges (5g CO2/charge)
```

**Emission factor tables (module-level dicts):**

```
ELECTRICITY_FACTORS     → dict[country_code, kgCO2e/kWh]  (22 countries, IEA 2023)
FUEL_EMISSION_FACTORS   → dict[FuelType, {unit, kgco2e}]   (6 fuels, ADEME 2023)
FLIGHT_FACTORS          → dict[haul, dict[class, factor]]  (ICAO + RF)
TRANSPORT_FACTORS       → dict[vehicle_type, kgCO2e/km]    (10 modes, ADEME)
CLOUD_FACTORS           → dict[CloudProvider, {pue, grid, renewable}]
SERVER_TDP_WATTS        → dict[gpu_type, watts]            (SPECpower)
```

### Carbon Agent (src/utils/carbon_agent.py)

```
LangGraph ReACT agent (compatible langchain >= 1.0, langgraph >= 1.0)

Tools registered:
  calculate_electricity(json) → calls CO2Calculator.electricity_consumption()
  calculate_fuel(json)        → calls CO2Calculator.fuel_combustion()
  calculate_flight(json)      → calls CO2Calculator.flight()
  calculate_transport(json)   → calls CO2Calculator.vehicle_km()
  calculate_cloud(json)       → calls CO2Calculator.cloud_compute()
  convert_to_equivalents(json)→ trees, car km, phone charges
  list_emission_factors(cat)  → returns factor tables

Flow:
  user query → ChatOpenAI (gpt-4o, temp=0) → tool selection
  → tool execution → observation → next reasoning step
  → final answer with kgCO2e + context
```

---

## Layer 4 — Data

### Database models (src/database/models.py)

```
Tables:
  companies             id, name(unique), sector, country, employees, revenue_usd
  footprint_reports     id, company_id(FK), year, total/s1/s2/s3_kgco2e, status
  emission_entries      id, report_id(FK), scope, category, value_kgco2e, source
  decarbonization_goals id, company_id(FK), target_year, baseline_tco2e, framework

Indexes:
  ix_companies_name           (name) unique
  ix_reports_company_year     (company_id, reporting_year)

Relationships:
  Company → FootprintReport (1:many, cascade delete)
  FootprintReport → EmissionEntry (1:many, cascade delete)

Pydantic schemas (request/response):
  CompanyCreate / CompanyRead
  FootprintReportCreate / FootprintReportRead
  ElectricityInput / FuelInput / FlightInput / TransportInput
  CloudComputeInput / WasteInput / FullCalculationInput
  CalculationResponse / ProgressReport
```

### RAG Index (Database/Indexes/VectorStoreIndex/)

```
One index per document (persisted JSON files):
  default__vector_store.json  ← embedding vectors
  docstore.json               ← document chunks + metadata
  index_store.json            ← index metadata

Documents indexed:
  JSW Energy planet-positive.pdf
  TataSteel-IR23_Climate-Change-Report.pdf
  98_Towards_Decarbonising_Transport_2023_compressed.pdf
  impact-report.pdf
  sustainability-reports.html, sustainability.html
  jsw_energy_data_model.json, TataSteel_data_model.json
```

---

## Key design decisions

### Why direct Python import instead of HTTP in the UI?

`carbon_ui.py` imports `CO2Calculator` directly — no HTTP roundtrip to the API. This means:
- Calculations work even if the API server is not running
- Zero network latency for calculations
- The API is for external integrations, not for the UI itself

### Why LangGraph instead of LangChain AgentExecutor?

LangChain 1.x deprecated `AgentExecutor`. LangGraph's `create_react_agent` is the current recommended approach — it uses a compiled state graph instead of a loop, which handles tool errors and retries more cleanly.

### Why SQLite as default?

Zero configuration for development. Switch to PostgreSQL by setting `DATABASE_URL=postgresql://...` in `.env`. The SQLAlchemy abstraction means zero code changes.

### Why HS256 JWT without PyJWT?

Reduces dependencies. The implementation uses Python's built-in `hmac` and `hashlib` — mathematically equivalent to PyJWT HS256 but with no extra install. In production, swap for PyJWT if needed.
