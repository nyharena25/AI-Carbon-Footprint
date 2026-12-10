"""
ui/utils/ai_prompt.py — Profile-tailored AI Assistant & Deterministic Report Engine.

Supports three distinct audiences:
  - company    : Executive & Legal GHG Protocol / CSRD / SBTi audit report
  - individual : Beginner-friendly personal coach leading with user savings & benefits
  - family     : Family-friendly advisor covering household members, kids' ages & family gains

Uses live OpenRouter / OpenAI when configured; falls back cleanly to a structured,
data-grounded built-in advisory engine so the report is always complete and meaningful.
"""

from __future__ import annotations

import json
import os
from typing import Any

from src.models.co2_calculator import (
    CO2Calculator,
    COUNTRY_PROFILES,
    PARIS_15C_PER_PERSON_KG,
)


def has_ai() -> bool:
    """True if any AI API key is configured (OpenRouter or OpenAI)."""
    return bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY"))


def _top_sources(report: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    return sorted(report.get("emissions", []), key=lambda e: e["value_kgco2e"], reverse=True)[:limit]


def build_ai_prompt(
    report: dict[str, Any],
    profile: dict[str, Any],
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) tailored to company, individual, or family."""
    utype = profile.get("user_type") or "company"
    cname = profile.get("country_name", "World average")
    ccode = profile.get("country_code", "WORLD")
    cmeta = COUNTRY_PROFILES.get(ccode, COUNTRY_PROFILES["WORLD"])
    total_kg = report["total_kgco2e"]
    total_t = report["total_tco2e"]
    detail = json.dumps(
        [
            {"category": e["category"], "scope": e["scope"], "kgCO2e": round(e["value_kgco2e"], 1)}
            for e in report.get("emissions", [])
        ],
        indent=2,
    )

    if utype == "company":
        corp = CO2Calculator.corporate_risk_metrics(
            total_kgco2e=total_kg,
            employees=int(profile.get("employees_count", 50)),
            revenue_musd=float(profile.get("revenue_musd", 5.0)),
            sector=profile.get("sector", "Services"),
            country_code=ccode,
        )
        system = (
            "You are a Principal Corporate Carbon & ESG Legal Advisor (GHG Protocol, ISO 14064-1, "
            "EU CSRD/ESRS E1, SBTi 1.5°C). Write an authoritative, board-ready assessment using exact "
            "figures from the data. Never invent numbers."
        )
        user = f"""COMPANY PROFILE
- Organization: {report['company_name']} | Year: {report['reporting_year']} | Country: {cname} ({corp['region']})
- Sector: {profile.get('sector', 'Services')} | Employees: {profile.get('employees_count', 50)} | Revenue: ${profile.get('revenue_musd', 5.0):.1f}M
- Consolidation: {profile.get('consolidation', 'Operational control')} | Framework: {profile.get('framework', 'GHG Protocol / CSRD')}

VERIFIED INVENTORY (2024–2025 international factors)
- Total: {total_t:.2f} tCO₂e ({total_kg:,.0f} kgCO₂e)
- Scope 1: {report['scope1_kgco2e']/1000:.2f} t ({report['scope1_pct']:.1f}%) | Scope 2: {report['scope2_kgco2e']/1000:.2f} t ({report['scope2_pct']:.1f}%) | Scope 3: {report['scope3_kgco2e']/1000:.2f} t ({report['scope3_pct']:.1f}%)
- Intensity: {corp['tco2e_per_employee']} tCO₂e/employee (sector benchmark: {corp['sector_benchmark_t_per_emp']} t/emp) | {corp['tco2e_per_musd']} tCO₂e/$M
- Carbon price risk: ${corp['ets_exposure_usd']:,.0f}/yr at EU ETS ($75/t) | ${corp['shadow_2030_exposure_usd']:,.0f}/yr at 2030 shadow price ($130/t)
- SBTi 1.5°C next-year target: {corp['sbti_next_year_tco2e']} tCO₂e (-4.2%/yr)

SOURCES:
{detail}

Write 5 concise, high-impact Markdown sections:
1. ## Executive Assessment & Materiality
2. ## Legal, Regulatory & Financial Risk (CSRD/ESRS E1, ISO 14064-1, CBAM/carbon tax, audit gaps)
3. ## Scope 1–2–3 Hotspot Diagnostics
4. ## Prioritized Abatement Roadmap (Quick wins <6m, CapEx 6–18m, Structural 18m+ with tCO₂e & financial impact)
5. ## Governance & Data Quality Next Steps"""
        return system, user

    if utype == "family":
        fam = CO2Calculator.family_adult_equivalents(
            adults=int(profile.get("adults", 2)),
            teens_13_17=int(profile.get("teens_13_17", 0)),
            children_6_12=int(profile.get("children_6_12", 0)),
            toddlers_0_5=int(profile.get("toddlers_0_5", 0)),
        )
        per_eq_t = total_kg / max(fam["adult_equivalents"], 1.0) / 1000.0
        system = (
            "You are a warm, practical Family Sustainability & Household Budget Advisor. "
            "Avoid corporate jargon (never say Scope 1/2/3 or CSRD). Speak directly to parents and children. "
            "Always lead with concrete benefits for the family: money saved per year, healthier meals, "
            "cleaner indoor air for children, and fun habits kids can join."
        )
        user = f"""FAMILY PROFILE
- Household: {report['company_name']} | Country: {cname} (national avg: {cmeta['per_capita_tco2e']} t/person)
- Members: {fam['headcount']} total ({fam['counts']['adult']} adults, {fam['counts']['teen_13_17']} teens 13–17, {fam['counts']['child_6_12']} children 6–12, {fam['counts']['toddler_0_5']} toddlers 0–5)
- Age-weighted adult equivalents: {fam['adult_equivalents']} | Age-adjusted Paris 1.5°C family budget: {fam['paris_budget_kg']/1000:.2f} tCO₂e/yr
- Current household total: {total_t:.2f} tCO₂e/yr ({per_eq_t:.2f} tCO₂e per adult-equivalent)

HOUSEHOLD SOURCES:
{detail}

Write 4 clear, warm Markdown sections:
1. ## Your Family Snapshot (plain-English verdict for your household size & kids' ages)
2. ## What Each Part of Family Life Contributes (home, food, school runs & travel, goods)
3. ## Your Family Action Plan (3 practical changes with estimated $/yr savings & kgCO₂e saved)
4. ## What Your Family Gains (budget savings, children's health, indoor air quality, daily comfort & future impact)"""
        return system, user

    # Individual (beginner-friendly, user benefits first)
    country_avg_kg = cmeta["per_capita_tco2e"] * 1000.0
    system = (
        "You are a friendly, zero-jargon Personal Climate & Savings Coach. "
        "Never use corporate jargon like Scope 1/2/3, ESRS, or CSRD. Keep it short, honest, and motivating. "
        "Always put the user's personal benefits FIRST (money saved per year, health, convenience, time)."
    )
    user = f"""PERSONAL PROFILE
- Name: {report['company_name']} | Country: {cname} (country avg: {country_avg_kg/1000:.1f} tCO₂e/yr, Paris 1.5°C target: 2.5 tCO₂e/yr)
- Your total: {total_t:.2f} tCO₂e/yr ({total_kg:,.0f} kgCO₂e/yr)

YOUR ACTIVITIES:
{detail}

Write 3 crisp, friendly Markdown sections:
1. ## Where You Stand (clear Good / Room to Improve / High verdict vs {cname} average and 2.5 t target)
2. ## Top 3 Changes That Pay You Back First (for each: what to change, how to do it easily, estimated $/yr saved + health/lifestyle benefit + CO₂ cut)
3. ## Your Next 30-Day Quick Win (one easy habit to start this week)"""
    return system, user


def build_deterministic_advisory(report: dict[str, Any], profile: dict[str, Any]) -> str:
    """
    Structured, data-grounded advisory report generated locally with exact numbers.
    Ensures every user gets a complete, actionable report even without an LLM API key.
    """
    utype = profile.get("user_type") or "company"
    cname = profile.get("country_name", "World average")
    ccode = profile.get("country_code", "WORLD")
    cmeta = COUNTRY_PROFILES.get(ccode, COUNTRY_PROFILES["WORLD"])
    total_kg = report["total_kgco2e"]
    total_t = report["total_tco2e"]
    top = _top_sources(report, 3)
    top1 = top[0] if top else {"category": "Primary source", "value_kgco2e": 0.0, "scope": 3}
    top1_pct = (top1["value_kgco2e"] / max(total_kg, 1e-9)) * 100

    if utype == "company":
        emp = int(profile.get("employees_count", 50))
        rev = float(profile.get("revenue_musd", 5.0))
        sector = profile.get("sector", "Services")
        corp = CO2Calculator.corporate_risk_metrics(total_kg, emp, rev, sector, ccode)
        s1_t, s2_t, s3_t = report["scope1_kgco2e"] / 1000, report["scope2_kgco2e"] / 1000, report["scope3_kgco2e"] / 1000
        csrd_note = (
            "**Mandatory / High Likelihood** under EU CSRD (ESRS E1) thresholds — full Scope 1, 2 & material Scope 3 assurance required."
            if corp["csrd_applicable"]
            else "Below direct EU CSRD thresholds today, but exposed via **enterprise buyer supply-chain questionnaires (CDP / EcoVadis / Scope 3 pass-through)**."
        )
        cbam_note = (
            "Sector falls under **EU CBAM** embedded-emissions reporting risk for EU-bound goods."
            if corp["cbam_exposed"]
            else "No direct EU CBAM border-tariff exposure identified for this sector."
        )
        hotspots = "\n".join(
            f"- **{e['category']}** (Scope {e['scope']}): **{e['value_kgco2e']/1000:.2f} tCO₂e** ({e['value_kgco2e']/max(total_kg,1e-9)*100:.1f}%)"
            for e in top
        )
        return f"""## 1. Executive Assessment & Materiality
**{report['company_name']}** recorded **{total_t:.2f} tCO₂e** in {report['reporting_year']} (**{corp['tco2e_per_employee']} tCO₂e/employee**, **{corp['tco2e_per_musd']} tCO₂e/$M revenue**), sitting at **{corp['vs_sector_pct']:.0f}%** of the {sector} peer benchmark ({corp['sector_benchmark_t_per_emp']} tCO₂e/employee). The dominant driver is **{top1['category']}** ({top1_pct:.1f}% of inventory).

## 2. Legal, Regulatory & Financial Risk
- **Disclosure Status:** {csrd_note}
- **Border & Sector Risk:** {cbam_note}
- **Carbon Pricing Exposure:** At current EU ETS pricing ($75/tCO₂e), implicit carbon liability is **${corp['ets_exposure_usd']:,.0f}/year**, rising to **${corp['shadow_2030_exposure_usd']:,.0f}/year** under the IEA 2030 shadow carbon price ($130/tCO₂e).
- **Methodology & Assurance:** Calculated with 2024–2025 Ember/IEA, UK DESNZ 2024, ADEME Base Empreinte, and IPCC AR6 GWP100 factors. Retain utility bills, fuel receipts, and supplier invoices for ISO 14064-1 / limited assurance audit trails.

## 3. Scope 1–2–3 Hotspot Diagnostics
- **Scope 1 (Direct):** {s1_t:.2f} tCO₂e ({report['scope1_pct']:.1f}%) — fuel combustion, owned fleet, and fugitive refrigerants.
- **Scope 2 (Purchased Energy):** {s2_t:.2f} tCO₂e ({report['scope2_pct']:.1f}%) — facility electricity and cloud compute.
- **Scope 3 (Value Chain):** {s3_t:.2f} tCO₂e ({report['scope3_pct']:.1f}%) — business travel, commuting, logistics, waste, and purchased goods.

**Top Material Hotspots:**
{hotspots}

## 4. Prioritized Abatement Roadmap
- **Quick Win (< 6 months):** Target **{top1['category']}** with operational controls (travel rail-first policy, LED/HVAC schedules, or certified 100% renewable PPA/GO tariff) → **est. −{top1['value_kgco2e']*0.25/1000:.2f} tCO₂e/yr** and **${top1['value_kgco2e']*0.25/1000*75:,.0f}/yr** carbon-risk avoided.
- **Medium Term (6–18 months):** Transition company vehicles to EVs/hybrids, switch HVAC to low-GWP refrigerants (R-32/R-290), and migrate compute to high-renewable cloud regions → **est. −{total_t*0.18:.2f} tCO₂e/yr**.
- **Structural (18–36 months):** Engage top 20% suppliers by spend for primary product-level carbon data (PACT/ISO 14067) to replace spend-based EEIO estimates and hit the **SBTi 1.5°C target of {corp['sbti_2030_tco2e']} tCO₂e by {report['reporting_year']+5}**.

## 5. Governance Next Steps
Assign an executive owner, switch Scope 2 reporting to dual location + market-based tracking, and establish quarterly KPI reviews against the **−4.2%/yr SBTi 1.5°C trajectory ({corp['sbti_next_year_tco2e']} tCO₂e next year)**."""

    if utype == "family":
        fam = CO2Calculator.family_adult_equivalents(
            adults=int(profile.get("adults", 2)),
            teens_13_17=int(profile.get("teens_13_17", 0)),
            children_6_12=int(profile.get("children_6_12", 0)),
            toddlers_0_5=int(profile.get("toddlers_0_5", 0)),
        )
        budget_t = fam["paris_budget_kg"] / 1000.0
        per_eq_t = total_t / max(fam["adult_equivalents"], 1.0)
        ratio = total_kg / max(fam["paris_budget_kg"], 1.0)
        verdict = (
            "Great job — your household is already within the Paris 1.5°C family budget!"
            if ratio <= 1.0
            else "You're making progress, with clear savings opportunities that directly help your family budget."
            if ratio <= 1.8
            else "Your household footprint is above target, which also means big savings are sitting in your monthly bills."
        )
        est_savings = int(max(250, min(3200, total_t * 145)))
        kids_total = fam["counts"]["teen_13_17"] + fam["counts"]["child_6_12"] + fam["counts"]["toddler_0_5"]
        kids_note = (
            f"With **{kids_total} child(ren)** at home, cutting car idling, gas/oil heating, and food waste immediately improves indoor air quality and lowers grocery + energy bills."
            if kids_total > 0
            else "Small adjustments to home energy, weekly meals, and travel can save hundreds per year without sacrificing comfort."
        )
        return f"""## 1. Your Family Snapshot
{verdict} For your household of **{fam['headcount']}** (**{fam['adult_equivalents']}** age-weighted adult equivalents), your total is **{total_t:.2f} tCO₂e/year** (**{per_eq_t:.2f} t per adult-equivalent** vs. your age-adjusted 1.5°C budget of **{budget_t:.2f} t/year** and {cname}'s average of **{cmeta['per_capita_tco2e']} t/person**).

## 2. What Drives Your Family Footprint
Your biggest source is **{top1['category']}** (**{top1['value_kgco2e']/1000:.2f} tCO₂e**, **{top1_pct:.0f}%** of the household total). {kids_note}

## 3. Practical Family Action Plan
- **Cut Home Energy Waste (−15–25% bills):** Lower thermostat by 1°C, seal drafts, run appliances on eco/off-peak cycles, and switch to a green electricity tariff → **save ~${int(est_savings*0.35):,}/yr** + warmer, draft-free rooms.
- **Smarter Family Meals (2–3 plant-rich dinners/week + zero-waste meal prep):** Replacing 3 red-meat family meals per week cuts food emissions by ~30% → **save ~${int(est_savings*0.35):,}/yr** on groceries while boosting family nutrition.
- **Cleaner School Runs & Holidays:** Carpool/walk/bike short trips (<3 km) and swap one short flight for a train or regional trip → **save ~${int(est_savings*0.30):,}/yr** + healthier daily movement for everyone.

## 4. What Your Family Gains Together
- **Household Budget:** Up to **~${est_savings:,}/year** kept in your family's pocket for savings, activities, or holidays.
- **Children's Health & Well-Being:** Cleaner indoor air (less indoor NO₂/particulates), active outdoor routines, and balanced whole-food meals.
- **Home Comfort & Resilience:** Lower winter/summer utility spikes and a cooler, safer climate future for your kids."""

    # Individual (simple, user benefits first)
    country_avg_t = cmeta["per_capita_tco2e"]
    verdict = (
        "**Great news — you're in a strong spot!** You are at or near the 2.5 tCO₂e climate-safe target."
        if total_kg <= PARIS_15C_PER_PERSON_KG * 1.1
        else f"**Not bad — below {cname}'s average ({country_avg_t:.1f} t/yr)**, with a few easy wins left."
        if total_t <= country_avg_t
        else f"**Above {cname}'s average ({country_avg_t:.1f} t/yr)** — the upside is that fixing your top 1–2 habits will save you real money right away."
    )
    est_save = int(max(180, min(2200, total_t * 165)))
    return f"""## 1. Where You Stand
{verdict} Your current annual footprint is **{total_t:.2f} tCO₂e/year** ({total_kg:,.0f} kgCO₂e). Your #1 driver is **{top1['category']}** (**{top1_pct:.0f}%** of your total).

## 2. Top 3 Changes — What's In It For You
1. **Tackle {top1['category']} first:** Cutting this by 30% saves **~{top1['value_kgco2e']*0.30:,.0f} kgCO₂e/yr** and keeps **~${int(est_save*0.45):,}/yr** in your wallet.
2. **Easy Food & Energy Upgrade:** Swap red meat 2–3 days/week and shift to a clean electricity tariff / LED + smart thermostat → **save ~${int(est_save*0.35):,}/yr**, lower monthly bills, and boost heart health.
3. **Smarter Travel:** Take train/transit or combine errands for short car trips, and choose direct economy flights when flying → **save ~${int(est_save*0.20):,}/yr** plus less traffic stress.

## 3. Your 30-Day Quick Win
Pick **one** habit from above this week (like one meat-free weekday or trimming 10% off your home electricity bill). You'll see the payoff on your next monthly bill — and cut your footprint without changing your lifestyle."""


def run_ai(report: dict[str, Any], profile: dict[str, Any]) -> tuple[str, str]:
    """
    Generate the tailored narrative report.
    Returns (markdown_text, source_label) where source_label is 'live_ai' or 'builtin_advisor'.
    """
    if has_ai():
        try:
            from src.utils.carbon_agent import run_carbon_agent

            sys_p, usr_p = build_ai_prompt(report, profile)
            res = run_carbon_agent(usr_p, system_prompt=sys_p)
            if "error" not in res and res.get("answer"):
                return res["answer"], f"live_ai ({res.get('agent', 'LLM')})"
        except Exception:
            pass

    return build_deterministic_advisory(report, profile), "builtin_advisor"


def ask_advisor_followup(
    question: str,
    report: dict[str, Any],
    profile: dict[str, Any],
) -> str:
    """Answer a user follow-up question grounded in their exact report numbers."""
    sys_p, usr_p = build_ai_prompt(report, profile)
    if has_ai():
        try:
            from src.utils.carbon_agent import run_carbon_agent

            prompt = f"{usr_p}\n\nUSER FOLLOW-UP QUESTION:\n{question}\nAnswer concisely using the exact numbers above."
            res = run_carbon_agent(prompt, system_prompt=sys_p)
            if "error" not in res and res.get("answer"):
                return res["answer"]
        except Exception:
            pass

    # Concise local Q&A fallback grounded in report data
    q = question.lower()
    total_t = report["total_tco2e"]
    top = _top_sources(report, 2)
    t1 = top[0] if top else {"category": "your largest source", "value_kgco2e": 0}
    if any(k in q for k in ("save", "money", "cost", "budget", "roi", "price")):
        return (
            f"Focusing on **{t1['category']}** ({t1['value_kgco2e']/1000:.2f} tCO₂e) delivers the fastest payback: "
            f"a 30% reduction cuts **~{t1['value_kgco2e']*0.3/1000:.2f} tCO₂e/yr** and saves an estimated "
            f"**${max(120, int(total_t * 140)):,}/yr** in direct energy/fuel/carbon costs."
        )
    if any(k in q for k in ("legal", "law", "csrd", "sbti", "tax", "compliance", "audit")):
        return (
            f"At **{total_t:.2f} tCO₂e/yr**, your implicit carbon-price exposure is **${total_t*75:,.0f}/yr** (EU ETS $75/t) "
            f"and **${total_t*130:,.0f}/yr** at 2030 shadow pricing ($130/t). To align with **SBTi 1.5°C**, target "
            f"**{total_t*0.958:.2f} tCO₂e** next year (−4.2%/yr) and archive source utility/fuel invoices for ISO 14064-1 assurance."
        )
    return (
        f"Based on your **{total_t:.2f} tCO₂e** footprint, your highest-leverage step is reducing **{t1['category']}** "
        f"({t1['value_kgco2e']/max(report['total_kgco2e'],1e-9)*100:.0f}% of total). "
        "Add `OPENROUTER_API_KEY` or `OPENAI_API_KEY` in `.env` for open-ended live AI conversations."
    )
