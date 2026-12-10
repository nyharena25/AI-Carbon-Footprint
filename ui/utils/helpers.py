"""
ui/utils/helpers.py — Formatting, period conversion, scope labels, profile-aware benchmarks,
and anti-duplicate source management.
"""

from __future__ import annotations

import hashlib
import re

import streamlit as st

from src.models.co2_calculator import (
    CO2Calculator,
    COUNTRY_PROFILES,
    PARIS_15C_PER_PERSON_KG,
)


def fmt(v: float) -> str:
    return f"{v / 1000:,.2f} tCO₂e" if abs(v) >= 1000 else f"{v:,.1f} kgCO₂e"


def safe_name(s: str) -> str:
    """Sanitize string for use in filenames."""
    return re.sub(r"[^\w\-]", "_", s.strip()) or "report"


def period_mult() -> tuple[int, str, str]:
    """Return (annual_multiplier, label, short_unit) for extensive quantities."""
    p = st.session_state.get("user_period", "annual")
    return {
        "annual": (1, "annual", "yr"),
        "monthly": (12, "monthly", "mo"),
        "daily": (365, "daily", "day"),
    }.get(p, (1, "annual", "yr"))


def scope_label(s: int, utype: str = "company") -> tuple[str, str]:
    """Return (css_class, human_label) tailored to profile vocabulary."""
    labels = {
        "company": {
            1: ("p1", "Scope 1 · Direct"),
            2: ("p2", "Scope 2 · Energy"),
            3: ("p3", "Scope 3 · Value Chain"),
        },
        "individual": {
            1: ("p1", "Car & Heating"),
            2: ("p2", "Electricity"),
            3: ("p3", "Food, Travel & Lifestyle"),
        },
        "family": {
            1: ("p1", "Home Heating & Cars"),
            2: ("p2", "Home Electricity"),
            3: ("p3", "Food, Trips & Household"),
        },
    }
    return labels.get(utype, labels["company"]).get(s, ("p3", "Other"))


def scope_hex_color(label_text: str) -> str:
    """Real hex color for Streamlit canvas DataFrame styling (CSS vars fail on canvas)."""
    s1 = {"Scope 1 · Direct", "Car & Heating", "Home Heating & Cars"}
    s2 = {"Scope 2 · Energy", "Electricity", "Home Electricity"}
    if label_text in s1:
        return "color: #C0392B; font-weight: 600"
    if label_text in s2:
        return "color: #B7770D; font-weight: 600"
    return "color: #1D4ED8; font-weight: 600"


def spill(s: int) -> str:
    utype = st.session_state.get("user_type") or "company"
    cls, lbl = scope_label(s, utype)
    return f'<span class="{cls}">{lbl}</span>'


def scope_kpi_labels(utype: str) -> tuple[str, str, str]:
    if utype == "individual":
        return ("Car & heating", "Electricity", "Food, travel & lifestyle")
    if utype == "family":
        return ("Heating & family cars", "Home electricity", "Food, trips & goods")
    return ("Scope 1 · Direct", "Scope 2 · Energy", "Scope 3 · Value chain")


LCLR = {
    "exemplary": "#15803D",
    "good": "#16A34A",
    "moderate": "#D97706",
    "high": "#EA580C",
    "critical": "#B91C1C",
}

LLBL = {
    "exemplary": "EXEMPLARY",
    "good": "ON TRACK",
    "moderate": "ROOM TO IMPROVE",
    "high": "HIGH FOOTPRINT",
    "critical": "ACTION NEEDED",
}


def profile_climate_ctx(kg: float, profile: dict) -> dict:
    """
    Accurate, profile-aware climate benchmark context:
      - Company    : benchmarked against sector tCO2e/employee (CDP/SBTi 2024)
      - Family     : benchmarked against age-weighted household 1.5°C budget
      - Individual : benchmarked against 2.5 tCO2e 1.5°C target + national per-capita avg
    """
    utype = profile.get("user_type") or "company"
    ccode = profile.get("country_code", "WORLD")
    cmeta = COUNTRY_PROFILES.get(ccode, COUNTRY_PROFILES["WORLD"])
    country_avg_kg = cmeta["per_capita_tco2e"] * 1000.0

    if utype == "company":
        corp = CO2Calculator.corporate_risk_metrics(
            total_kgco2e=kg,
            employees=int(profile.get("employees_count", 50)),
            revenue_musd=float(profile.get("revenue_musd", 5.0)),
            sector=profile.get("sector", "Services"),
            country_code=ccode,
        )
        pct = corp["vs_sector_pct"]
        if pct < 50:
            lv, msg = "exemplary", f"Well below the {profile.get('sector')} benchmark ({corp['sector_benchmark_t_per_emp']} tCO₂e/employee)."
        elif pct < 90:
            lv, msg = "good", f"Outperforming {profile.get('sector')} sector peers — maintain SBTi −4.2%/yr trajectory."
        elif pct < 120:
            lv, msg = "moderate", f"Near the {profile.get('sector')} sector average — targeted abatement needed for SBTi 1.5°C."
        elif pct < 160:
            lv, msg = "high", "Above sector peers — elevated regulatory & carbon-pricing risk."
        else:
            lv, msg = "critical", "Significantly above sector benchmark — urgent decarbonization roadmap recommended."
        return {
            "level": lv,
            "msg": msg,
            "gauge_pct": min(pct * 0.55, 98.0),
            "budget_kg": corp["sector_benchmark_t_per_emp"] * int(profile.get("employees_count", 50)) * 1000.0,
            "corp": corp,
            "country_avg_kg": country_avg_kg,
        }

    if utype == "family":
        fam = CO2Calculator.family_adult_equivalents(
            adults=int(profile.get("adults", 2)),
            teens_13_17=int(profile.get("teens_13_17", 0)),
            children_6_12=int(profile.get("children_6_12", 0)),
            toddlers_0_5=int(profile.get("toddlers_0_5", 0)),
        )
        budget_kg = fam["paris_budget_kg"]
        fam_country_kg = fam["adult_equivalents"] * country_avg_kg
        pct = (kg / max(budget_kg, 1.0)) * 100.0
        if pct <= 80:
            lv, msg = "exemplary", "Fantastic! Your whole household sits comfortably inside the climate-safe budget."
        elif pct <= 115:
            lv, msg = "good", "Great balance — your family is right around the 1.5°C household target."
        elif pct <= 180:
            lv, msg = "moderate", "Typical family footprint — a few smart swaps will save real money every month."
        elif pct <= 260:
            lv, msg = "high", "Above target — high energy, food, or travel bills you can easily trim."
        else:
            lv, msg = "critical", "High household footprint — big budget savings waiting in your top 2 categories."
        return {
            "level": lv,
            "msg": msg,
            "gauge_pct": min(pct / 3.0, 98.0),
            "pct_budget": round(pct, 1),
            "budget_kg": budget_kg,
            "country_avg_kg": fam_country_kg,
            "fam": fam,
        }

    # Individual
    pct = (kg / PARIS_15C_PER_PERSON_KG) * 100.0
    if pct <= 80:
        lv, msg = "exemplary", "Excellent! You are well within the Paris 1.5°C personal target."
    elif pct <= 120:
        lv, msg = "good", "Good job — close to the 2.5 tCO₂e target and far below most peers."
    elif kg <= country_avg_kg:
        lv, msg = "moderate", f"Below {cmeta['name']}'s average ({cmeta['per_capita_tco2e']} t/yr) — easy wins left."
    elif pct <= 350:
        lv, msg = "high", f"Above {cmeta['name']}'s average — tackling your top source will save you money fast."
    else:
        lv, msg = "critical", "High personal footprint — small changes to travel, food, or energy will have huge payoff."
    return {
        "level": lv,
        "msg": msg,
        "gauge_pct": min(pct / 3.5, 98.0),
        "pct_budget": round(pct, 1),
        "budget_kg": PARIS_15C_PER_PERSON_KG,
        "country_avg_kg": country_avg_kg,
        "days_paris": round(kg / (PARIS_15C_PER_PERSON_KG / 365.0), 1),
    }


def _entry_hash(d: dict) -> str:
    key = f"{d.get('category', '')}|{d.get('value_kgco2e', 0):.4f}|{d.get('scope', 0)}"
    return hashlib.md5(key.encode()).hexdigest()[:8]


def add_src(r, annualize: bool = True) -> bool:
    """Append an EmissionResult (optionally scaled by period_mult) with duplicate guard."""
    d = r.to_dict()
    if annualize:
        mult, p_lbl, _ = period_mult()
        if mult > 1:
            d["value_kgco2e"] = round(d["value_kgco2e"] * mult, 4)
            d["category"] = f"{d['category']} ({p_lbl}×{mult})"
            d["metadata"]["period"] = p_lbl
            d["metadata"]["multiplier"] = mult

    h = _entry_hash(d)
    if h == st.session_state.get("_last_added_hash", ""):
        st.warning("This exact source was just added. Adjust values to add another.")
        return False

    st.session_state.sources.append(d)
    st.session_state["_last_added_hash"] = h
    st.session_state.report = None
    st.session_state.ai_report = None
    return True


def add_src_flight(r, trips_per_year: int) -> bool:
    """Add a flight source (already scaled by trips_per_year inside CO2Calculator.flight)."""
    d = r.to_dict()
    if trips_per_year > 1 and "trips/yr" not in d["category"]:
        d["category"] = f"{d['category']} ×{trips_per_year} trips/yr"

    h = _entry_hash(d)
    if h == st.session_state.get("_last_added_hash", ""):
        st.warning("This flight was already added. Change values before adding again.")
        return False

    st.session_state.sources.append(d)
    st.session_state["_last_added_hash"] = h
    st.session_state.report = None
    st.session_state.ai_report = None
    return True
