"""
ui/utils/ai_prompt.py — AI prompt builder and runner.

Uses OpenRouter as the LLM backend (via OPENAI_BASE_URL env variable).
Falls back gracefully when no API key is configured.

OpenRouter integration:
  - Set OPENROUTER_API_KEY in .env
  - Set OPENAI_BASE_URL=https://openrouter.ai/api/v1
  - Set MODEL_NAME=openai/gpt-4o  (or any OpenRouter model)
  The carbon_agent uses src/utils/llm_factory.py for all LLM instantiation.
"""
import json
import os
import streamlit as st


def build_ai_prompt(
    r: dict, utype: str, company: str, year: int,
    sector: str, size: str, cname: str, obj: str,
    period: str = "annual",
) -> str:
    """Build the structured 5-section GHG Protocol analysis prompt."""
    detail = json.dumps(
        [{"category": e["category"], "scope": e["scope"], "kgCO2e": round(e["value_kgco2e"], 1)}
         for e in r["emissions"]],
        indent=2,
    )
    mult_map = {
        "annual":  (1,   "annual total"),
        "monthly": (12,  "monthly average ×12 annualised"),
        "daily":   (365, "daily average ×365 annualised"),
    }
    _, period_desc = mult_map.get(period, (1, "annual total"))

    profile = {
        "company":    f"Company: {company}, sector: {sector}, {size} employees, country: {cname}",
        "individual": f"Individual, country: {cname}",
        "family":     f"Family, country: {cname}",
    }.get(utype, company)

    sbti_next = r["total_kgco2e"] * 0.958
    paris_gap = max(0, r["total_kgco2e"] - 2500)

    return f"""You are a senior decarbonisation expert (GHG Protocol, IPCC AR6).
Write a professional structured English report. Use specific numbers from the data.
No generic advice — every recommendation must reference a named emission source.

PROFILE: {profile}
YEAR: {year} | PERIOD: {period_desc} | OBJECTIVE: {obj}
TOTAL: {r['total_kgco2e']:.1f} kgCO₂e = {r['total_tco2e']:.3f} tCO₂e
Scope 1 (direct): {r['scope1_kgco2e']:.1f} kgCO₂e ({r['scope1_pct']:.0f}%)
Scope 2 (electricity): {r['scope2_kgco2e']:.1f} kgCO₂e ({r['scope2_pct']:.0f}%)
Scope 3 (value chain): {r['scope3_kgco2e']:.1f} kgCO₂e ({r['scope3_pct']:.0f}%)

EMISSION SOURCES:
{detail}

REFERENCES:
- Paris 1.5°C per-person budget: 2,500 kgCO₂e/yr
- World average: 6,300 kgCO₂e/yr | EU average: 8,200 kgCO₂e/yr
- SBTi 1.5°C pathway: -4.2% absolute emissions per year
- IEA 2023 electricity factors | ADEME Base Carbone | IPCC AR6 GWP100

Write exactly 5 sections in Markdown:

## 1. Executive Summary
3-4 sentences: total emissions, dominant source (name it + %), % of Paris 1.5°C budget,
risk level in **bold** (EXEMPLARY / GOOD / MODERATE / HIGH RISK / URGENT).

## 2. Scope Analysis
For each scope with emissions > 0: volume, %, the specific sources driving it, key insight.

## 3. Critical Hotspots
Top 2-3 emission sources by volume. For each: exact kgCO₂e, % of total, why it matters.

## 4. Prioritised Action Plan
**Action 1 (Quick win, < 3 months):** [specific action referencing a named source]
  → Estimated reduction: X kgCO₂e (-Y%)
**Action 2 (Medium term, 3-12 months):** [specific action]
  → Estimated reduction: X kgCO₂e (-Y%)
**Action 3 (Long term, > 1 year):** [structural change]
  → Estimated reduction: X kgCO₂e (-Y%)

## 5. Decarbonisation Trajectory
- Current annual footprint: {r['total_kgco2e']:.0f} kgCO₂e
- SBTi 1.5°C next-year target: {sbti_next:.0f} kgCO₂e (−4.2%)
- Gap to Paris 1.5°C budget: {paris_gap:.0f} kgCO₂e to reduce
- Recommended primary KPI: [one specific, measurable indicator]
"""


def run_ai(
    r: dict, utype: str, company: str, year: int,
    sector: str, size: str, cname: str, obj: str,
) -> str:
    """
    Invoke the carbon agent and return the narrative report text.
    Returns an error string (starting with 'AI unavailable') on failure.
    """
    try:
        from src.utils.carbon_agent import run_carbon_agent
        period = st.session_state.get("user_period", "annual")
        prompt = build_ai_prompt(r, utype, company, year, sector, size, cname, obj, period)
        res = run_carbon_agent(prompt)
        if "error" in res:
            return f"AI unavailable: {res['error']}"
        answer = res.get("answer", "")
        if not answer:
            return "AI unavailable: Empty response from model."
        return answer
    except Exception as e:
        return f"AI unavailable: {e}"


def has_ai() -> bool:
    """True if any AI API key is configured (OpenRouter or OpenAI)."""
    return bool(
        os.getenv("OPENROUTER_API_KEY") or
        os.getenv("OPENAI_API_KEY")
    )
