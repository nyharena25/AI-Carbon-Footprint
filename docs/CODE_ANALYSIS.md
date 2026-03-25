# 🔍 Code Analysis Guide — What to Read and Why

## Reading order (most important first)

```
Priority 1 — Core logic (understand before anything else)
  src/models/co2_calculator.py     440 lines  ← MOST IMPORTANT
  constants.py                      78 lines

Priority 2 — API surface (what callers interact with)
  src/api/main.py                   99 lines
  src/api/routes/calculate.py      215 lines
  src/database/models.py           236 lines

Priority 3 — UI logic (what users interact with)
  carbon_ui.py                     834 lines

Priority 4 — Intelligence layer
  src/utils/carbon_agent.py        165 lines

Priority 5 — Tests (understand what is verified)
  tests/test_calculator.py         341 lines
  tests/test_api.py                232 lines
  tests/conftest.py                 72 lines
```

---

## File-by-file analysis

### `src/models/co2_calculator.py` — the core

**What it does:** All GHG Protocol math. Input → kgCO2e output.

**Structure:**
```
Lines 1-50    Enums (FuelType, FlightClass, FlightHaul, CloudProvider)
Lines 51-110  Emission factor tables (constants)
Lines 111-145 EmissionResult dataclass (value, scope, category, unit, metadata)
Lines 146-175 CarbonFootprintReport dataclass (aggregation, totals, percentages)
Lines 176-440 CO2Calculator class
  Lines 185-200  fuel_combustion()          → Scope 1
  Lines 202-215  vehicle_km()               → Scope 1
  Lines 217-235  electricity_consumption()  → Scope 2
  Lines 237-265  cloud_compute()            → Scope 2 (formula: E × PUE × grid × (1-RE))
  Lines 267-295  flight()                   → Scope 3 (RF × 1.9 included)
  Lines 297-315  freight_transport()        → Scope 3
  Lines 317-335  employee_commute()         → Scope 3
  Lines 337-355  waste()                    → Scope 3
  Lines 357-375  build_report()             → CarbonFootprintReport
  Lines 377-390  tree_equivalent()          static
  Lines 392-395  car_km_equivalent()        static
  Lines 397-400  smartphone_charges_equivalent() static
```

**What to verify:**
- Emission factor values match primary sources (IEA, ADEME, ICAO)
- Scope classification is correct (1=direct, 2=purchased energy, 3=value chain)
- Cloud formula includes PUE correctly
- Flight radiative forcing: factor already includes RF in FLIGHT_FACTORS values

**Key numbers to spot-check:**
```
FR electricity:   0.0571 kgCO2e/kWh  ← IEA 2023: 57 gCO2/kWh ✓
DE electricity:   0.3850 kgCO2e/kWh  ← IEA 2023: 385 gCO2/kWh ✓
Diesel:           2.6833 kgCO2e/L    ← ADEME: 2.683 ✓
Natural gas:      2.0420 kgCO2e/m³   ← ADEME: 2.042 ✓
Car petrol medium:0.1921 kgCO2e/km   ← ADEME: 192 gCO2/km ✓
Long haul economy:0.1950 kgCO2e/pax-km ← ICAO + RF ✓
```

---

### `src/api/routes/calculate.py` — API calculation endpoints

**What it does:** Receives HTTP requests, delegates to CO2Calculator, returns JSON.

**Structure:**
```
Lines 1-20    Imports, router init, calc = CO2Calculator()
Lines 21-75   _process_full_input()  ← converts Pydantic schemas to EmissionResult list
Lines 77-115  POST /                 ← full calculation, returns CalculationResponse
Lines 117-130 POST /electricity
Lines 132-145 POST /fuel
Lines 147-162 POST /flight
Lines 164-180 POST /cloud
Lines 182-215 POST /save            ← calculate + persist to DB
Lines 217-230 GET  /emission-factors
```

**What to verify:**
- `_process_full_input()`: are all input types handled?
- Error handling: invalid fuel_type, unknown vehicle_type → 422 not 500
- `/save`: should it require auth? (currently unprotected)
- `CalculationResponse` includes `equivalents` dict — correct formula?

---

### `src/database/models.py` — data persistence

**What it does:** ORM definitions and Pydantic schemas.

**Structure:**
```
Lines 1-30    Engine setup (DATABASE_URL, SessionLocal)
Lines 31-55   CompanyORM table + indexes
Lines 57-85   FootprintReportORM table + indexes
Lines 87-110  EmissionEntryORM table
Lines 112-130 DecarbonizationGoalORM table
Lines 132-140 create_tables() + get_db() dependency
Lines 142-200 Pydantic schemas (Create/Read pairs)
Lines 202-236 Input/Output schemas for calculations
```

**Known issues to address:**
```python
# Issue 1: cascade delete not explicit
company_id = Column(String(36), ForeignKey("companies.id"), nullable=False)
# Should be: ForeignKey("companies.id", ondelete="CASCADE")

# Issue 2: JSON metadata untyped
extra_metadata = Column(JSON)
# No schema validation — any dict can be stored

# Issue 3: updated_at not auto-updating on SQLite
updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
# onupdate doesn't work for SQLite with SQLAlchemy < 2.x in some cases
```

---

### `carbon_ui.py` — Streamlit UI

**What it does:** Complete user interface, file parsing, climate context.

**Critical sections:**

```
Lines 1-40    Imports + page config
Lines 41-140  CSS (dark theme, IBM Plex font)
Lines 142-155 CO2Calculator top-level import (fix for NameError)
Lines 157-185 Session state initialization
Lines 187-260 compute_relevance_score() — validation engine
Lines 262-360 parse_csv_smart() — CSV/Excel parsing
Lines 362-420 parse_pdf_smart() — PDF parsing + refusal
Lines 422-450 render_paginated_table() — no-crash table
Lines 452-465 climate_context() — Paris benchmarks
Lines 467-470 Header + step bar
Lines 472-680 STEP 1: Add sources
  Lines 472-560 File import expander
  Lines 562-660 Manual source forms
  Lines 662-680 Right panel + sticky button
Lines 682-720 STEP 2: Review
Lines 722-834 STEP 3: Results
```

**The validation engine (lines 187-260):**

```python
# How scoring works:
direct_co2_cols   → +60 pts  (strongest signal)
energy_cols × 10  → +30 pts max
text_keywords × 3 → +30 pts max
column_hits × 5   → +20 pts max
irrel_hits × 8    → -40 pts max (penalty)

# Thresholds:
≥ 70 → green badge "valid"    → proceed
45-69 → yellow badge "partial"→ proceed with warning
< 45  → red badge "invalid"   → REFUSE with message

# Your CSV Carbon_Emission.csv:
CarbonEmission column → +60 (direct CO2 col)
text hits → +15
total → 100/100 ✓
```

**The pagination solution (lines 422-450):**

```python
# Problem solved: 10,000 rows caused WebSocket crash because:
# OLD: for row in df: st.markdown(...) → 10,000 Streamlit calls
# NEW: render_paginated_table() uses 1 st.dataframe() call per page

def render_paginated_table(df, entries, stats, page_size=50):
    page_count = ceil(len(df) / page_size)
    page = st.selectbox(...)  # 1 call
    start, end = page*50, min((page+1)*50, len(df))
    st.dataframe(df.iloc[start:end])  # 1 call — no loop
```

---

### `src/utils/carbon_agent.py` — AI agent

**What it does:** Natural language → CO2 calculation via LangGraph ReACT.

**Structure:**
```
Lines 1-15    Imports
Lines 16-17   Module-level cache: _agent = None
Lines 19-110  _build_tools() → 7 @tool decorated functions
Lines 112-155 get_agent() → creates LangGraph compiled graph
Lines 157-165 run_carbon_agent(query) → invokes agent, extracts answer
```

**LangGraph 1.x pattern used:**
```python
# create_react_agent from langgraph.prebuilt (not langchain.agents)
from langgraph.prebuilt import create_react_agent

_agent = create_react_agent(llm, tools, prompt=system_message)

# Invocation
result = _agent.invoke({"messages": [("user", query)]})
# Response format: {"messages": [HumanMessage, AIMessage, ToolMessage, ...]}
# Extract last AI message content
```

---

## What the tests cover

### `tests/test_calculator.py` — 45 tests

```
TestElectricity (5)   — France/Poland/world/unknown country/metadata
TestFuelCombustion (5)— petrol/diesel/natural gas/scope check
TestFlights (5)       — short/medium/long haul, passengers, RF
TestVehicleTransport (4)— petrol/electric/occupancy/unknown vehicle error
TestCloudCompute (3)  — GCP vs generic, GPU, scope check
TestWaste (2)         — mixed waste, e-waste vs glass
TestEquivalents (2)   — tree, car km
TestReport (3)        — totals, dict structure, pct sum
TestAPIHealth (2)     — /root, /api/health
TestCalculateAPI (8)  — electricity/fuel/flight/cloud/full/empty/invalid/factors
TestCompaniesAPI (3)  — create/list/notfound
TestIntegrationsAPI (2)— status/no-key behavior
TestGHGProtocolBenchmarks (3)— CDG-JFK range, France kWh, natural gas
```

### What is NOT tested (gaps)

```
carbon_ui.py
  compute_relevance_score()     ← no tests
  parse_csv_smart()             ← no tests
  parse_pdf_smart()             ← no tests
  render_paginated_table()      ← no tests
  climate_context()             ← no tests

src/api/routes/
  decarbonization progress      ← partially tested
  integrations (with real keys) ← not tested (mocked)
  agent route (real OpenAI)     ← not tested

src/database/models.py
  cascade delete behavior       ← not tested
  migration scripts             ← not tested
```

---

## Known issues

| # | Location | Issue | Severity | Fix |
|---|----------|-------|----------|-----|
| 1 | `constants.py:43` | `JWT_SECRET="change-me..."` default | 🔴 Critical | Set strong secret in .env |
| 2 | `tools/utils.py` | `code_generator_and_executer` runs arbitrary Python | 🔴 Critical | Sandbox with Docker --network none |
| 3 | `src/api/routes/calculate.py` | `/save` endpoint has no auth | 🟠 High | Add `Depends(require_auth)` |
| 4 | `src/database/models.py:62` | No `ondelete="CASCADE"` on FK | 🟡 Medium | Add to ForeignKey |
| 5 | `carbon_ui.py` | French column names not detected (émissions, consommation) | 🟡 Medium | Add French keywords to CARBON_KEYWORDS |
| 6 | `src/api/routes/calculate.py` | No upper bound on kWh/km inputs | 🟡 Medium | Add `lt=1e9` validators |
| 7 | `.env.example:21` | `AUTH_ENABLED=false` default | 🟡 Medium | Document: set true in prod |
| 8 | `carbon_ui.py:263` | relevance threshold 45 may be too low for partial | 🟢 Low | Tune with more test docs |
