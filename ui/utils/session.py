"""
ui/utils/session.py — Session state defaults, 2024–2025 country catalog, and profile context.
"""

from __future__ import annotations

import streamlit as st

from src.models.co2_calculator import COUNTRY_PROFILES

# Sorted country name -> ISO code map (39 countries + World average)
COUNTRIES: dict[str, str] = {
    meta["name"]: code
    for code, meta in sorted(
        COUNTRY_PROFILES.items(),
        key=lambda kv: (kv[0] == "WORLD", kv[1]["name"]),
    )
}

DEFS: dict = {
    "step": 0,
    "sources": [],
    "report": None,
    "ai_report": None,
    "ai_source": "",
    "advisor_chat": [],
    "backend_debug": None,
    "company": "My Organisation",
    "year": 2025,
    "user_type": None,          # "company" | "individual" | "family"
    "user_country": "France",
    "user_country_code": "FR",
    "user_period": "annual",    # "annual" | "monthly" | "daily"
    "_last_added_hash": "",
    # Company-specific fields
    "user_sector": "Technology",
    "employees_count": 50,
    "revenue_musd": 5.0,
    "consolidation": "Operational control",
    "framework": "GHG Protocol + CSRD (ESRS E1)",
    "user_objective": "Regulatory reporting (CSRD / ISO 14064-1)",
    # Individual-specific fields
    "ind_advanced": False,
    # Family-specific fields
    "fam_adults": 2,
    "fam_teens_13_17": 0,
    "fam_children_6_12": 1,
    "fam_toddlers_0_5": 0,
    "fam_home_sqm": 110,
    "fam_heating": "natural_gas",
}


def init_state() -> None:
    """Initialise session state keys with defaults (idempotent)."""
    for k, v in DEFS.items():
        if k not in st.session_state:
            st.session_state[k] = v


def get_profile_context() -> dict:
    """Build a normalized profile context dict for calculators, charts, and AI advisor."""
    return {
        "user_type": st.session_state.get("user_type") or "company",
        "company": st.session_state.get("company", "My Organisation"),
        "year": st.session_state.get("year", 2025),
        "country_name": st.session_state.get("user_country", "France"),
        "country_code": st.session_state.get("user_country_code", "FR"),
        "period": st.session_state.get("user_period", "annual"),
        "sector": st.session_state.get("user_sector", "Technology"),
        "employees_count": int(st.session_state.get("employees_count", 50)),
        "revenue_musd": float(st.session_state.get("revenue_musd", 5.0)),
        "consolidation": st.session_state.get("consolidation", "Operational control"),
        "framework": st.session_state.get("framework", "GHG Protocol + CSRD (ESRS E1)"),
        "objective": st.session_state.get("user_objective", ""),
        "ind_advanced": bool(st.session_state.get("ind_advanced", False)),
        "adults": int(st.session_state.get("fam_adults", 2)),
        "teens_13_17": int(st.session_state.get("fam_teens_13_17", 0)),
        "children_6_12": int(st.session_state.get("fam_children_6_12", 1)),
        "toddlers_0_5": int(st.session_state.get("fam_toddlers_0_5", 0)),
        "home_sqm": int(st.session_state.get("fam_home_sqm", 110)),
        "heating": st.session_state.get("fam_heating", "natural_gas"),
    }


@st.cache_resource
def get_calc():
    """Singleton CO2Calculator — cached across reruns."""
    from src.models.co2_calculator import CO2Calculator

    return CO2Calculator()
