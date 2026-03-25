# ⚙️ Workflows — AI Carbon Footprint Manager

## The 6 independent workflows

The system has 6 distinct workflows. Each is launched separately and serves a different purpose.

```
Workflow 1: Manual calculation      → carbon_ui.py (step 1 manual)
Workflow 2: File import             → carbon_ui.py (step 1 file)
Workflow 3: Agent image analysis    → calculate_carbon_footprint.py
Workflow 4: RAG search              → search_engine_2.0.py
Workflow 5: Data model creation     → generate_data_models_2.0.py
Workflow 6: Decarbonization tracking→ decarbonization_protocol.py
```

---

## Workflow 1 — Manual carbon calculation

**Entry point:** `carbon_ui.py` → Step 1 → manual form

```
User fills form
    │
    ├── Electricity → calc.electricity_consumption(kwh, country)
    ├── Fuel        → calc.fuel_combustion(FuelType, qty)
    ├── Flight      → calc.flight(km, pax, class)
    ├── Transport   → calc.vehicle_km(type, km, occupancy)
    ├── Cloud       → calc.cloud_compute(provider, cpu_h, gpu_h)
    └── Waste       → calc.waste(kg, type)
         │
         ▼
    Preview shown (live calculation, no button needed)
         │
    User clicks "Add"
         │
    st.session_state.sources.append(result.to_dict())
         │
    Running total updated in right panel
         │
    "Continue →" → Step 2 (Review)
         │
    "Calculate" button
         │
    calc.build_report(EmissionResult list) → CarbonFootprintReport
         │
    Step 3 — Results
    ├── KPI cards (total, scope 1/2/3)
    ├── Climate assessment (Paris budget %)
    ├── Pie chart + bar chart (Plotly)
    ├── Environmental equivalents (trees, km, flights, budget days)
    ├── Reduction recommendations (contextual)
    └── Download JSON / CSV
```

---

## Workflow 2 — File import

**Entry point:** `carbon_ui.py` → Step 1 → "Import from file" expander

```
User uploads file (CSV / Excel / PDF)
    │
    ├── Size check: > 50MB → error, stop
    │
    ├── CSV/Excel path:
    │   parse_csv_smart(bytes)
    │   ├── Try encodings: utf-8-sig, utf-8, latin-1, cp1252
    │   ├── compute_relevance_score(columns + sample text)
    │   │   ├── Score 0-100
    │   │   ├── < 45 → REFUSE with explanation
    │   │   └── ≥ 70 → ACCEPT
    │   ├── Strategy A: direct CO2 column found
    │   │   └── iterate rows → float(co2_value) → EmissionResult dict
    │   └── Strategy B: kWh column found
    │       └── iterate rows → calc.electricity_consumption(kwh, country)
    │
    └── PDF path:
        parse_pdf_smart(bytes)
        ├── Extract text (pypdf or PyPDF2)
        ├── < 50 chars → "scanned PDF, use CSV"
        ├── compute_relevance_score(text[:3000])
        │   └── < 45 → REFUSE "not a carbon document"
        └── regex patterns for Scope 1/2/3 values
            └── deduplicated entries
    │
    ▼
Validation badge shown (score/100 + reason)
    │
Preview table — render_paginated_table()
├── 50 rows per page, st.selectbox navigation
├── Summary bar: total rows, columns, entries, kgCO2e total
└── NO infinite scroll, NO WebSocket crash
    │
Aggregation choice (if > 500 entries):
├── "Sum all into 1 entry"
├── "Import by scope (3 entries)"
└── "Import all N entries"
    │
"Import entries" button
    └── entries appended to st.session_state.sources
```

---

## Workflow 3 — Agent image/document analysis

**Entry point:** `calculate_carbon_footprint.py`

```
User uploads image (jpg/png/webp)
    │
Image saved to SaveDirectoryConstants().CALCULATOR_IMAGE_PATH
    │
LangChain agent invoked with prompt:
  "Analyze this image and calculate the carbon footprint"
    │
Agent tools available:
  ├── files_in_directory()     ← list available files
  ├── retrieve_data_using_llm()← RAG retrieval
  ├── get_image_content()      ← read/describe image
  ├── read_files()             ← read local files
  ├── google_search()          ← search for emission factors
  └── code_generator_and_executer() ← generate + run Python
    │
ReACT loop (Reason → Act → Observe → repeat)
    │
Final answer displayed in Streamlit
    │
Note: Uses LangChain ConversationBufferMemory → context preserved
      across multiple turns in same session
```

---

## Workflow 4 — RAG search engine

**Entry point:** `search_engine_2.0.py`

```
User enters company name or query
    │
Self-Route Decision (arxiv 2407.16833):
    ├── Query is short / simple → Long-context LLM (direct)
    └── Query needs retrieval  → VectorStoreIndex (RAG)
         │
         ▼ (RAG path)
LlamaIndex VectorStoreIndex.as_retriever()
    ├── similarity_top_k = 5
    └── Searches: company data models, ESG reports, PACT documentation
         │
Output format selection:
    ├── Custom compact → templates/custom_output_schema_compact.txt
    ├── Custom simple  → templates/custom_output_schema_simple.txt
    └── General data model
         │
LLM synthesizes response from retrieved chunks
    │
Structured data model returned (JSON)
```

---

## Workflow 5 — Data model creation

**Entry point:** `generate_data_models_2.0.py`

```
Input: company ESG documents / reports
    │
Step 1 — extract_data_model.py
    ├── Agent reads documentation
    ├── Extracts PACT-compliant data model template
    └── Saves to data_model_schemas/pact_data_model.json
    │
Step 2 — generate_data_models_2.0.py
    ├── Agent reads company-specific data (Excel, PDF, HTML)
    ├── Identifies products and services
    ├── Maps to PACT template structure
    └── Saves to data/data_model/{company}_data_model.json
    │
Output example (jsw_energy_data_model.json):
    {
      "company": "JSW Energy",
      "products": [...],
      "emissions": { "scope1": ..., "scope2": ..., "scope3": ... },
      "methodology": "PACT Initiative"
    }
```

---

## Workflow 6 — Decarbonization tracking

**Entry point:** `decarbonization_protocol.py` or `/api/v1/decarbonization/`

```
Mode A — Automatic full tracking:
    Agent generates 15-20 key assessment questions
    ├── "What is your current Scope 1 baseline?"
    ├── "Do you have renewable energy certificates?"
    └── ...
    Agent retrieves answers from company data (RAG)
    → Progress report generated

Mode B — Custom user-defined tracking:
    User asks specific question
    Agent retrieves relevant data from VectorStoreIndex
    → Targeted answer

Mode C — Side-by-side comparison:
    Two company IDs provided
    → latest_metrics(company_a) + latest_metrics(company_b)
    → Delta table + winner (lower footprint)

SBTi trajectory calculation:
    baseline_tco2e → target_tco2e (reduction_pct%)
    years_elapsed / years_total → expected_pct
    gap_pct = achieved_pct - expected_pct
    ├── gap ≥ +2%  → "ahead"
    ├── gap ≥ -2%  → "on_track"
    ├── gap ≥ -10% → "behind"
    └── gap < -10% → "critical"
```

---

## Data flow — full calculation cycle

```
1. INPUT
   User enters: 50,000 kWh (France), 1,000L diesel, 2× Paris-NYC flights

2. CALCULATION (src/models/co2_calculator.py)
   electricity_consumption(50000, "FR") = 50000 × 0.0571 = 2,855 kgCO2e  [Scope 2]
   fuel_combustion(DIESEL, 1000)        = 1000  × 2.6833 = 2,683 kgCO2e  [Scope 1]
   flight(5840, 2, ECONOMY)             = 5840  × 0.195  × 2 = 2,278 kgCO2e [Scope 3]

3. REPORT
   total = 7,816 kgCO2e = 7.816 tCO2e
   scope1_pct = 34% · scope2_pct = 37% · scope3_pct = 29%

4. CLIMATE CONTEXT (carbon_ui.py → climate_context())
   paris_budget = 2,500 kgCO2e/person/year
   pct_of_paris = 7816 / 2500 × 100 = 312%
   days_of_paris = 7816 / (2500/365) = 1,142 days
   level = "critical"

5. OUTPUT
   ├── KPI cards with scope breakdown
   ├── "⚠ Exceeds Paris budget by 3.1× — urgent action required"
   ├── Progress bars vs Paris / World / EU averages
   ├── "312 trees needed to offset over 1 year"
   ├── "7.1 Paris → New York flights equivalent"
   └── Recommendations: renewable electricity + reduce flights
```

---

## Session state lifecycle (carbon_ui.py)

```
Session starts:
  step = 1, sources = [], report = None

Step 1 actions:
  "Add" button   → sources.append(result); report = None (invalidated)
  "✕" button     → sources.pop(i); report = None
  "Clear all"    → sources = []; report = None
  "Continue →"   → step = 2

Step 2 actions:
  "← Edit"       → step = 1
  "Calculate"    → report = calc.build_report(...).to_dict(); step = 3

Step 3 actions:
  "New calculation" → sources = []; report = None; step = 1
  "Download JSON"   → st.download_button (no state change)
  "Download CSV"    → st.download_button (no state change)

Note: report is invalidated (set to None) whenever sources change,
      ensuring Step 3 always shows fresh results.
```

---

## Error handling map

| Layer | Error type | Handler | User message |
|-------|-----------|---------|-------------|
| File upload | > 50 MB | `carbon_ui.py` | "File too large: X MB. Max 50 MB." |
| File upload | Relevance < 45 | `compute_relevance_score` | "Not carbon data. Score X/100. Reason: ..." |
| File upload | PDF no text | `parse_pdf_smart` | "Scanned PDF — use text-based PDF or CSV" |
| CSV parse | No CO2 col | `parse_csv_smart` | "No usable columns found. Expected: kWh, CO2e..." |
| API input | kwh ≤ 0 | Pydantic `gt=0` | 422 Unprocessable Entity |
| API input | Unknown fuel | FastAPI route | 422 "Unknown fuel_type: ..." |
| API input | Empty request | `calculate.py` | 422 "At least one emission source required" |
| Auth | Invalid token | `auth.py` | 401 "Invalid token: ..." |
| Auth | Expired token | `auth.py` | 401 "Token expired" |
| External API | No key | `integrations.py` | 503 "API_KEY not configured" |
| External API | Network error | `integrations.py` | 503 HTTP error code |
| Agent | No OpenAI key | `carbon_agent.py` | `{"error": "Agent unavailable..."}` |
| DB | Company exists | `companies.py` | 409 "Company already exists" |
| DB | Not found | routes | 404 "Not found" |
