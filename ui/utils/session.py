"""
ui/utils/session.py — Session state defaults, constants, vocabulary per profile.
"""
import os
import streamlit as st

# ── Countries ─────────────────────────────────────────────────────────────────
COUNTRIES = {
    "France":"FR", "Germany":"DE", "United Kingdom":"GB", "Norway":"NO",
    "Sweden":"SE", "Spain":"ES", "Italy":"IT", "Poland":"PL", "USA":"US",
    "China":"CN", "India":"IN", "Australia":"AU", "Brazil":"BR",
    "Canada":"CA", "Japan":"JP", "South Africa":"ZA", "World average":"WORLD",
}

# ── Session defaults ──────────────────────────────────────────────────────────
DEFS: dict = {
    "step": 0, "sources": [], "report": None, "ai_report": None,
    "backend_debug": None,
    "company": "My Organisation", "year": 2025,
    "user_type": None,
    "user_country": "France",
    "user_country_code": "FR",
    "user_sector": "Services",
    "user_size": "10-50",
    "user_objective": "Internal awareness",
    "user_period": "annual",   # "annual" | "monthly" | "daily"
    "_last_added_hash": "",    # duplicate-add guard
}

# ── Vocabulary per profile ────────────────────────────────────────────────────
# Each entry: (short_label, tooltip_text) | None = hidden for this profile
VOCAB: dict = {
    "company": {
        "Electricity":      ("Electricity — buildings",    "Scope 2 — purchased electricity for offices, factories, data centres. France 57 gCO₂/kWh vs Poland 773 gCO₂/kWh."),
        "Fuel combustion":  ("Fleet & combustion",         "Scope 1 — company-owned vehicles, boilers, generators, industrial processes."),
        "Flight":           ("Business travel — flights",  "Scope 3, Cat. 6 — total flights per year for business. Radiative forcing ×1.9 included (IPCC AR6)."),
        "Ground transport": ("Business travel — ground",   "Scope 1 (owned fleet) or Scope 3 Cat. 7 (employee commuting)."),
        "Cloud compute":    ("Cloud & IT infrastructure",  "Scope 2 — energy × PUE × grid intensity × (1 - renewable%). GCP 96% renewable, AWS 85%, Azure 82%."),
        "Waste":            ("Operational waste",          "Scope 3, Cat. 5. E-waste: 7.0 kgCO₂e/kg. Glass: 0.013 kgCO₂e/kg."),
    },
    "individual": {
        "Electricity":      ("Home electricity",       "Your annual kWh from your utility bill."),
        "Fuel combustion":  ("Car & home heating",     "Petrol/diesel for your car; gas or heating oil for your home."),
        "Flight":           ("Flights & air travel",   "Total flights per year — holidays, visits. Radiative forcing ×1.9 (IPCC AR6)."),
        "Ground transport": ("Daily transport",        "Car, bus, train — typical travel patterns."),
        "Cloud compute":    None,
        "Waste":            ("Household waste",        "Your weekly bins — mixed, recycling, food waste."),
    },
    "family": {
        "Electricity":      ("Family electricity bill","Total household kWh — check your utility bill."),
        "Fuel combustion":  ("Cars & home heating",    "Fuel for all family cars and home heating."),
        "Flight":           ("Family flights",         "All flights by all family members per year."),
        "Ground transport": ("Family transport",       "School runs, commutes, weekend travel."),
        "Cloud compute":    None,
        "Waste":            ("Family waste",           "Weekly household bins."),
    },
}


def init_state() -> None:
    """Initialise session state keys with defaults (idempotent)."""
    for k, v in DEFS.items():
        if k not in st.session_state:
            st.session_state[k] = v


def get_vocab(cat: str):
    utype = st.session_state.get("user_type") or "company"
    return VOCAB.get(utype, VOCAB["company"]).get(cat)


@st.cache_resource
def get_calc():
    """Singleton CO2Calculator — cached across reruns."""
    try:
        from src.models.co2_calculator import CO2Calculator
        return CO2Calculator()
    except ImportError:
        return None
