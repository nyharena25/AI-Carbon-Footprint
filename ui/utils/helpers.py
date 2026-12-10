"""
ui/utils/helpers.py — Pure utility functions: formatting, period conversion,
scope labels, source management, climate context, anti-duplicate guard.

Period logic (GHG Protocol compliant):
  Electricity, Fuel, Transport, Cloud, Waste — extensive quantities
    → multiply by period factor to annualise: monthly×12, daily×365

  Flight — DISCRETE EVENT, NOT a continuous rate
    → user enters total trips per year directly, period factor is NEVER applied
    → see add_src_flight() which bypasses period_mult()
"""
import re
import hashlib
import streamlit as st


# ── Formatting ────────────────────────────────────────────────────────────────
def fmt(v: float) -> str:
    return f"{v/1000:.3f} tCO₂e" if v >= 1000 else f"{v:.1f} kgCO₂e"


def safe_name(s: str) -> str:
    """Sanitize string for use in filenames."""
    return re.sub(r'[^\w\-]', '_', s.strip()) or "report"


# ── Period conversion ─────────────────────────────────────────────────────────
def period_mult() -> tuple:
    """
    Return (annual_multiplier, label, short_unit) for the current period mode.

    GHG Protocol rule: all reported emissions are ANNUAL.
    Extensive quantities (kWh, litres, km, kg, CPU hours) can be entered in
    daily or monthly quantities and multiplied to obtain the annual total.

    Flights are NOT handled here — see add_src_flight().
    """
    p = st.session_state.get("user_period", "annual")
    return {
        "annual":  (1,   "annual",  "yr"),
        "monthly": (12,  "monthly", "mo"),
        "daily":   (365, "daily",   "day"),
    }.get(p, (1, "annual", "yr"))


# ── Scope labels ──────────────────────────────────────────────────────────────
def scope_label(s: int, utype: str = "company") -> tuple:
    """Return (css_class, human_label) for a scope number."""
    labels = {
        "company":    {1: ("p1","Direct emissions"),  2: ("p2","Purchased energy"),     3: ("p3","Value chain")},
        "individual": {1: ("p1","Vehicle & heating"), 2: ("p2","Electricity & energy"), 3: ("p3","Travel & activities")},
        "family":     {1: ("p1","Vehicle & heating"), 2: ("p2","Electricity & energy"), 3: ("p3","Travel & activities")},
    }
    d = labels.get(utype, labels["company"])
    return d.get(s, ("p3", "Value chain"))


def spill(s: int) -> str:
    utype = st.session_state.get("user_type") or "company"
    cls, lbl = scope_label(s, utype)
    return f'<span class="{cls}">{lbl}</span>'


def scope_kpi_labels(utype: str) -> tuple:
    if utype in ("individual", "family"):
        return ("Vehicle & heating", "Electricity & energy", "Travel & activities")
    return ("Direct emissions", "Purchased energy", "Value chain")


# ── Climate context ───────────────────────────────────────────────────────────
LCLR = {"exemplary":"#16A34A","good":"#22C55E","moderate":"#F59E0B","high":"#EF4444","critical":"#B91C1C"}
LLBL = {"exemplary":"EXEMPLARY","good":"GOOD","moderate":"TO IMPROVE","high":"HIGH RISK","critical":"URGENT"}


def climate_ctx(kg: float) -> dict:
    paris = 2500
    globe = 6300
    eu = 8200
    pct = kg / paris * 100
    days = kg / (paris / 365)
    if pct < 10:
        lv, msg = "exemplary", "Excellent — well within the Paris 1.5°C trajectory."
    elif pct < 30:
        lv, msg = "good", "Below global average — approaching Paris targets."
    elif pct < 60:
        lv, msg = "moderate", "Moderate footprint — reduction measures recommended."
    elif pct < 100:
        lv, msg = "high", "Approaching the annual Paris budget — significant action needed."
    else:
        lv, msg = "critical", f"Exceeds Paris 1.5°C annual budget by {pct/100:.1f}× — urgent action."
    return {
        "level": lv, "msg": msg,
        "pct_paris": round(pct, 1), "days_paris": round(days, 1),
        "pct_globe": round(kg / globe * 100, 1),
        "pct_eu":    round(kg / eu * 100, 1),
    }


# ── Source management (anti-duplicate) ───────────────────────────────────────
def _entry_hash(d: dict) -> str:
    """Hash a source dict for duplicate detection."""
    key = f"{d.get('category','')}|{d.get('value_kgco2e',0):.4f}|{d.get('scope',0)}"
    return hashlib.md5(key.encode()).hexdigest()[:8]


def add_src(r) -> bool:
    """
    Annualise an EmissionResult using the current period mode and append to
    sources list. Returns False and shows a warning if the source is a duplicate.

    IMPORTANT: Flight emissions must use add_src_flight() instead.
    Extensive quantities (kWh, litres, km/day, kg, CPU h) are annualised here.
    """
    mult, p_lbl, p_unit = period_mult()
    d = r.to_dict()

    if mult > 1:
        d["value_kgco2e"] = round(d["value_kgco2e"] * mult, 4)
        d["category"]     = f"{d['category']} ({p_lbl}×{mult})"
        d["metadata"]["period"]     = p_lbl
        d["metadata"]["multiplier"] = mult

    h = _entry_hash(d)
    if h == st.session_state.get("_last_added_hash", ""):
        st.warning("This source was already added. Change the value before adding again.")
        return False

    st.session_state.sources.append(d)
    st.session_state["_last_added_hash"] = h
    st.session_state.report     = None
    st.session_state.ai_report  = None
    return True


def add_src_flight(r, trips_per_year: int) -> bool:
    """
    Add a flight source.

    Flights are DISCRETE EVENTS, not continuous rates.
    The user enters distance for ONE trip. We multiply by trips_per_year.
    The period mode (monthly/daily/annual) is IGNORED for flights.

    GHG Protocol Cat. 6 (Business Travel) and Cat. 7 (Employee Commuting)
    both require ANNUAL totals — so we just scale by trip count.
    """
    d = r.to_dict()
    if trips_per_year > 1:
        d["value_kgco2e"] = round(d["value_kgco2e"] * trips_per_year, 4)
        d["category"]     = f"{d['category']} ×{trips_per_year} trips/yr"
        d["metadata"]["trips_per_year"] = trips_per_year

    h = _entry_hash(d)
    if h == st.session_state.get("_last_added_hash", ""):
        st.warning("This flight was already added. Change values before adding again.")
        return False

    st.session_state.sources.append(d)
    st.session_state["_last_added_hash"] = h
    st.session_state.report    = None
    st.session_state.ai_report = None
    return True
