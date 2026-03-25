"""
carbon_ui.py v6 — CarbonOS
Light theme · Modern SVG icons · Country selected ONCE in Step 0
All profile data (sector, size, country, objective) flows into AI report
Production-ready UX with step indicator, context bars, audit-proof design
"""
import json, sys, os, io, math
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from src.models.co2_calculator import (
        CO2Calculator, FuelType, FlightClass, CloudProvider,
        EmissionResult, ELECTRICITY_FACTORS
    )
    _CALC_OK = True
except ImportError:
    CO2Calculator = FuelType = FlightClass = CloudProvider = EmissionResult = None
    ELECTRICITY_FACTORS = {}
    _CALC_OK = False

from dotenv import load_dotenv
load_dotenv(override=True)
OPENAI_KEY           = os.getenv("OPENAI_API_KEY", "")
ELECTRICITY_MAPS_KEY = os.getenv("ELECTRICITY_MAPS_API_KEY", "")
HAS_AI               = bool(OPENAI_KEY)

st.set_page_config(page_title="CarbonOS", page_icon="🌿",
                   layout="wide", initial_sidebar_state="collapsed")

# ── Design System — Light, editorial, warm stone palette ──────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
:root{
  --bg:#F7F6F3; --surf:#FFF; --surf2:#F0EEE9;
  --brd:#E2DED8; --brd2:#C8C3BB;
  --t1:#1C1B18; --t2:#5C574F; --t3:#9B9589;
  --brand:#1A5C35; --blt:#EBF5EE; --bmid:#2D7A4A;
  --s1c:#C0392B; --s1l:#FDF0EE;
  --s2c:#B7770D; --s2l:#FEF9EE;
  --s3c:#1D4ED8; --s3l:#EFF4FF;
  --ok:#15803D; --okl:#DCFCE7;
  --wn:#B45309; --wnl:#FEF3C7;
  --er:#B91C1C; --erl:#FEE2E2;
  --r:10px;
  --sh:0 1px 3px rgba(0,0,0,.07),0 1px 2px rgba(0,0,0,.05);
  --shm:0 4px 12px rgba(0,0,0,.08),0 2px 4px rgba(0,0,0,.05);
}
html,body,[class*="css"]{font-family:'Outfit',sans-serif;color:var(--t1);}
.stApp{background:var(--bg);}

/* Header */
.hdr{display:flex;align-items:center;gap:12px;padding-bottom:16px;border-bottom:1px solid var(--brd);margin-bottom:20px;}
.hlogo{width:34px;height:34px;background:var(--brand);border-radius:8px;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.hname{font-size:1.15rem;font-weight:700;color:var(--t1);letter-spacing:-.02em;}
.htag{font-size:.68rem;color:var(--t3);}

/* Step bar */
.sbar{display:flex;align-items:center;margin-bottom:24px;}
.sitem{display:flex;align-items:center;flex:1;}
.sbub{width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.7rem;font-weight:600;flex-shrink:0;background:var(--surf);border:1.5px solid var(--brd2);color:var(--t3);transition:all .2s;}
.sbub.done{background:var(--brand);border-color:var(--brand);color:#fff;}
.sbub.active{background:var(--blt);border-color:var(--brand);color:var(--brand);}
.slbl{font-size:.7rem;font-weight:500;margin-left:7px;color:var(--t3);}
.slbl.active{color:var(--brand);font-weight:600;}
.slbl.done{color:var(--t2);}
.sconn{flex:1;height:1.5px;background:var(--brd);margin:0 6px;}
.sconn.done{background:var(--brand);}

/* Profile cards */
.pgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0;}
.pc{background:var(--surf);border:2px solid var(--brd);border-radius:12px;padding:20px 16px;box-shadow:var(--sh);transition:border-color .15s;}
.pc.sel{border-color:var(--brand);background:var(--blt);}
.piwrap{width:40px;height:40px;background:var(--surf2);border-radius:9px;display:flex;align-items:center;justify-content:center;margin-bottom:10px;}
.pc.sel .piwrap{background:rgba(26,92,53,.12);}
.pt{font-size:.9rem;font-weight:600;margin-bottom:3px;}
.pd{font-size:.73rem;color:var(--t2);line-height:1.5;}
.pck{font-size:.7rem;font-weight:600;color:var(--brand);margin-top:8px;display:flex;align-items:center;gap:4px;}

/* Grid intensity badge (country) */
.gibadge{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);border:1px solid rgba(26,92,53,.2);border-radius:6px;padding:4px 10px;font-size:.75rem;font-weight:500;}

/* Context bar */
.ctxbar{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:9px 14px;display:flex;gap:18px;flex-wrap:wrap;margin:8px 0;}
.ctxi{font-size:.74rem;color:var(--t2);}
.ctxi strong{color:var(--t1);font-weight:600;}

/* Source card */
.scard{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:9px 13px;margin:3px 0;}
.scrow{display:flex;align-items:center;justify-content:space-between;}
.sclbl{font-size:.79rem;color:var(--t2);}
.scval{font-family:'DM Mono';font-size:.84rem;font-weight:500;color:var(--brand);}

/* Preview */
.prev{background:var(--blt);border:1px solid rgba(26,92,53,.2);border-radius:8px;padding:9px 14px;display:flex;justify-content:space-between;align-items:center;margin:9px 0;}
.prevl{font-size:.77rem;color:var(--brand);}
.prevv{font-family:'DM Mono';font-size:.9rem;font-weight:500;color:var(--brand);}

/* Running total */
.rtot{background:var(--brand);border-radius:10px;padding:13px 16px;margin-bottom:10px;}
.rtlbl{font-size:.67rem;text-transform:uppercase;letter-spacing:.08em;color:rgba(255,255,255,.6);margin-bottom:2px;}
.rtval{font-family:'DM Mono';font-size:1.55rem;font-weight:500;color:#fff;}
.rtsub{font-size:.7rem;color:rgba(255,255,255,.5);margin-top:2px;}

/* Scope pills */
.p1{background:var(--s1l);color:var(--s1c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}
.p2{background:var(--s2l);color:var(--s2c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}
.p3{background:var(--s3l);color:var(--s3c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}

/* KPI row */
.krow{display:grid;grid-template-columns:repeat(4,1fr);gap:11px;margin:13px 0;}
.kc{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:14px 15px;box-shadow:var(--sh);}
.kl{font-size:.66rem;text-transform:uppercase;letter-spacing:.08em;color:var(--t3);margin-bottom:5px;}
.kv{font-family:'DM Mono';font-size:1.15rem;font-weight:500;}
.ks{font-size:.67rem;color:var(--t3);margin-top:2px;}
.kt{border-top:3px solid var(--brand);}.kt .kv{color:var(--brand);}
.ks1{border-top:3px solid var(--s1c);}.ks1 .kv{color:var(--s1c);}
.ks2{border-top:3px solid var(--s2c);}.ks2 .kv{color:var(--s2c);}
.ks3{border-top:3px solid var(--s3c);}.ks3 .kv{color:var(--s3c);}

/* Gauge */
.gwrap{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:16px 18px;box-shadow:var(--sh);margin:11px 0;}
.gtrack{position:relative;height:8px;border-radius:4px;background:linear-gradient(to right,#16a34a,#84cc16,#f59e0b,#ef4444);margin:9px 0 5px;}
.gneedle{position:absolute;top:-4px;width:16px;height:16px;background:white;border:2px solid var(--t1);border-radius:50%;transform:translateX(-50%);box-shadow:0 2px 4px rgba(0,0,0,.18);}
.gticks{display:flex;justify-content:space-between;font-size:.62rem;color:var(--t3);}
.glevel{font-size:.92rem;font-weight:700;margin-top:9px;}
.gmsg{font-size:.76rem;color:var(--t2);margin-top:3px;}

/* Bench bars */
.bench{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:11px 15px;margin:4px 0;}
.bh{display:flex;justify-content:space-between;margin-bottom:5px;}
.bl{font-size:.74rem;color:var(--t2);}
.bp{font-family:'DM Mono';font-size:.78rem;color:var(--t1);}
.btrack{height:6px;background:var(--surf2);border-radius:3px;}
.bfill{height:100%;border-radius:3px;}

/* Impact card */
.imp{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:15px 14px;text-align:center;box-shadow:var(--sh);}
.impv{font-family:'DM Mono';font-size:1.05rem;font-weight:500;color:var(--t1);}
.impl{font-size:.76rem;font-weight:600;color:var(--t2);margin:2px 0;}
.imps{font-size:.67rem;color:var(--t3);line-height:1.4;}

/* AI report */
.airep{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:20px 24px;box-shadow:var(--shm);margin:11px 0;font-size:.82rem;line-height:1.8;color:var(--t2);}
.airep h2,.airep h3{color:var(--brand);font-size:.86rem;font-weight:600;margin:1rem 0 .3rem;border-bottom:1px solid var(--brd);padding-bottom:3px;}
.airep p{margin:.3rem 0;}
.airep ul{padding-left:1.2rem;}
.airep li{margin:.2rem 0;}
.airep strong{color:var(--t1);font-weight:600;}
.aibadge{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);padding:2px 9px;border-radius:20px;font-size:.68rem;font-weight:600;margin-bottom:12px;}

/* Alerts / banners */
.bok{background:var(--okl);border-left:3px solid var(--ok);color:#14532d;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.bwn{background:var(--wnl);border-left:3px solid var(--wn);color:#78350f;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.ber{background:var(--erl);border-left:3px solid var(--er);color:#7f1d1d;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.binf{background:var(--s3l);border-left:3px solid var(--s3c);color:#1e3a8a;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.tip{background:var(--surf2);border-left:3px solid var(--brand);padding:7px 12px;border-radius:0 6px 6px 0;font-size:.75rem;color:var(--t2);margin:7px 0;}

/* Validation */
.vbadge-ok{background:var(--okl);color:var(--ok);border:1px solid rgba(21,128,61,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}
.vbadge-wn{background:var(--wnl);color:var(--wn);border:1px solid rgba(180,83,9,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}
.vbadge-er{background:var(--erl);color:var(--er);border:1px solid rgba(185,28,28,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}

/* Section title */
.stitle{font-size:.85rem;font-weight:600;color:var(--t1);margin:16px 0 6px;display:flex;align-items:center;gap:8px;}
.stitle::after{content:'';flex:1;height:1px;background:var(--brd);}

/* Upload summary */
.ustat{display:inline-block;margin-right:14px;font-size:.75rem;color:var(--t2);}
.ustat strong{color:var(--t1);}

/* Empty state */
.empty{text-align:center;padding:30px 16px;border:2px dashed var(--brd2);border-radius:12px;color:var(--t3);font-size:.8rem;background:var(--surf);}

/* Sticky bottom */
.stick{position:sticky;bottom:0;background:var(--bg);border-top:1px solid var(--brd);padding:10px 0;z-index:100;}

/* Buttons */
.stButton>button{background:var(--brand)!important;color:#fff!important;border:none!important;border-radius:8px!important;font-family:'Outfit',sans-serif!important;font-weight:500!important;font-size:.82rem!important;}
.stButton>button:hover{background:var(--bmid)!important;}
.stButton>button[kind="secondary"]{background:var(--surf)!important;color:var(--t2)!important;border:1px solid var(--brd2)!important;}
.stButton>button:disabled{background:var(--surf2)!important;color:var(--t3)!important;border:1px solid var(--brd)!important;}
div[data-testid="stExpander"]{background:var(--surf)!important;border:1px solid var(--brd)!important;border-radius:var(--r)!important;}
label{color:var(--t2)!important;font-size:.77rem!important;font-weight:500!important;}
</style>
""", unsafe_allow_html=True)


# ── SVG icon library (abstract, no emojis) ────────────────────────────────────
def ico(name: str, size: int = 16, color: str = "currentColor") -> str:
    a = f'width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
    P = {
        "leaf":     f'<svg {a}><path d="M17 8C8 10 5.9 16.17 3.82 19c0 0 5.18-1 9.18-5 0 0-3 4-7 4 3 1 9-1 13-10a10 10 0 000-8 10 10 0 00-2 8z"/></svg>',
        "building": f'<svg {a}><rect x="3" y="3" width="18" height="18" rx="1"/><path d="M9 22V12h6v10M3 9h18M3 15h18"/></svg>',
        "person":   f'<svg {a}><circle cx="12" cy="7" r="4"/><path d="M6 21v-2a6 6 0 0112 0v2"/></svg>',
        "family":   f'<svg {a}><circle cx="7" cy="8" r="3"/><circle cx="17" cy="8" r="3"/><path d="M4 21v-2a4 4 0 018 0v2M13 21v-2a4 4 0 018 0v2"/></svg>',
        "zap":      f'<svg {a}><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
        "flame":    f'<svg {a}><path d="M12 2c0 0-2 4-2 8a4 4 0 008 0c0-2-1-4-2-5 0 0-1 2-3 2-1 0-1-1-1-5z"/><path d="M12 22c-4 0-6-2-6-5s2-5 6-5 6 2 6 5-2 5-6 5z"/></svg>',
        "plane":    f'<svg {a}><path d="M22 2L11 13"/><path d="M22 2L15 22l-4-9-9-4 20-7z"/></svg>',
        "car":      f'<svg {a}><rect x="2" y="11" width="20" height="8" rx="2"/><path d="M6 11V9a2 2 0 012-2h8a2 2 0 012 2v2"/><circle cx="7" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/></svg>',
        "cloud":    f'<svg {a}><path d="M18 10h-1.26A8 8 0 105 20h13a5 5 0 000-10z"/></svg>',
        "trash":    f'<svg {a}><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/></svg>',
        "file":     f'<svg {a}><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        "check":    f'<svg {a}><polyline points="20 6 9 17 4 12"/></svg>',
        "x":        f'<svg {a}><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
        "arrow-r":  f'<svg {a}><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
        "sparkle":  f'<svg {a}><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
        "tree":     f'<svg {a}><path d="M12 22V16"/><path d="M9 16l3-3 3 3"/><path d="M6 12l6-6 6 6"/><path d="M3 8l9-7 9 7"/></svg>',
        "globe":    f'<svg {a}><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 010 20M12 2a15.3 15.3 0 000 20"/></svg>',
        "clock":    f'<svg {a}><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
        "map-pin":  f'<svg {a}><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/></svg>',
        "target":   f'<svg {a}><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
        "download": f'<svg {a}><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
        "briefcase":f'<svg {a}><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/></svg>',
        "bar-chart":f'<svg {a}><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
    }
    return P.get(name, P["sparkle"])


# ── Session state ─────────────────────────────────────────────────────────────
@st.cache_resource
def get_calc():
    return CO2Calculator() if _CALC_OK else None
calc = get_calc()

DEFS = {
    "step": 0, "sources": [], "report": None, "ai_report": None,
    "company": "My Organisation", "year": 2025,
    "user_type": None,
    "user_country": "France",
    "user_country_code": "FR",
    "user_sector": "Services",
    "user_size": "10-50",
    "user_objective": "Internal awareness",
    "user_period": "annual",   # "annual" | "monthly" | "daily"
}
for k, v in DEFS.items():
    if k not in st.session_state:
        st.session_state[k] = v

COUNTRIES = {
    "France":"FR","Germany":"DE","United Kingdom":"GB","Norway":"NO","Sweden":"SE",
    "Spain":"ES","Italy":"IT","Poland":"PL","USA":"US","China":"CN","India":"IN",
    "Australia":"AU","Brazil":"BR","Canada":"CA","Japan":"JP","South Africa":"ZA",
    "World average":"WORLD",
}

# Vocabulary per profile
VOCAB = {
    "company": {
        "Electricity":      ("Electricity — buildings",    "Scope 2 — purchased electricity for offices, factories, data centres. Factors: France 57 gCO₂/kWh vs Poland 773 gCO₂/kWh."),
        "Fuel combustion":  ("Fleet & combustion",         "Scope 1 — company-owned vehicles, boilers, generators, industrial processes."),
        "Flight":           ("Business travel — flights",  "Scope 3, Cat. 6 — flights taken by employees for business. Includes radiative forcing ×1.9 (IPCC AR6)."),
        "Ground transport": ("Business travel — ground",   "Scope 1 (owned fleet) or Scope 3 Cat. 7 (employee commuting)."),
        "Cloud compute":    ("Cloud & IT infrastructure",  "Scope 2 — energy × PUE × grid intensity × (1 - renewable%). GCP 96% renewable, AWS 85%, Azure 82%."),
        "Waste":            ("Operational waste",          "Scope 3, Cat. 5. E-waste: 7.0 kgCO₂e/kg. Glass: 0.013 kgCO₂e/kg."),
    },
    "individual": {
        "Electricity":      ("Home electricity",        "Your annual kWh from your utility bill."),
        "Fuel combustion":  ("Car & home heating",      "Petrol/diesel for your car; gas or heating oil for your home."),
        "Flight":           ("Flights & air travel",    "Personal flights. Includes aviation's extra warming effect (×1.9 IPCC AR6)."),
        "Ground transport": ("Daily transport",         "Car, bus, train — typical travel patterns."),
        "Cloud compute":    None,
        "Waste":            ("Household waste",         "Your weekly bins — mixed, recycling, food waste."),
    },
    "family": {
        "Electricity":      ("Family electricity bill", "Total household kWh — check your utility bill."),
        "Fuel combustion":  ("Cars & home heating",     "Fuel for all family cars and home heating."),
        "Flight":           ("Family flights",          "All flights by any family member."),
        "Ground transport": ("Family transport",        "School runs, commutes, weekend travel."),
        "Cloud compute":    None,
        "Waste":            ("Family waste",            "Weekly household bins."),
    },
}

def get_vocab(cat):
    utype = st.session_state.get("user_type") or "company"
    return VOCAB.get(utype, VOCAB["company"]).get(cat)

def fmt(v): return f"{v/1000:.3f} tCO₂e" if v >= 1000 else f"{v:.1f} kgCO₂e"

def safe_name(s):
    """Sanitize name for filenames — no spaces or special chars."""
    import re
    return re.sub(r'[^\w\-]', '_', s.strip()) or "report"

def period_mult():
    """Return (annual_multiplier, label, short_unit) for current period."""
    p = st.session_state.get("user_period", "annual")
    return {"annual":(1,"annual","yr"),"monthly":(12,"monthly","mo"),"daily":(365,"daily","day")}.get(p,(1,"annual","yr"))

def scope_label(s, utype="company"):
    """Human-readable emission type label based on profile."""
    labels = {
        "company": {
            1: ("p1", "Direct emissions"),
            2: ("p2", "Purchased energy"),
            3: ("p3", "Value chain"),
        },
        "individual": {
            1: ("p1", "Vehicle & heating"),
            2: ("p2", "Electricity & energy"),
            3: ("p3", "Travel & activities"),
        },
        "family": {
            1: ("p1", "Vehicle & heating"),
            2: ("p2", "Electricity & energy"),
            3: ("p3", "Travel & activities"),
        },
    }
    d = labels.get(utype, labels["company"])
    cls, lbl = d.get(s, ("p3", "Value chain"))
    return cls, lbl

def spill(s):
    utype = st.session_state.get("user_type") or "company"
    cls, lbl = scope_label(s, utype)
    return f'<span class="{cls}">{lbl}</span>'

def scope_kpi_labels(utype):
    """Labels for the 3 KPI cards."""
    if utype in ("individual", "family"):
        return ("Vehicle & heating", "Electricity & energy", "Travel & activities")
    return ("Direct emissions", "Purchased energy", "Value chain")

def add_src(r):
    """Store emission result, annualised if user entered monthly/daily values."""
    mult, p_lbl, p_unit = period_mult()
    d = r.to_dict()
    if mult > 1:
        d["value_kgco2e"] = round(d["value_kgco2e"] * mult, 4)
        d["category"]     = f"{d['category']} ({p_lbl}×{mult})"
        d["metadata"]["period"] = p_lbl
        d["metadata"]["multiplier"] = mult
    st.session_state.sources.append(d)
    st.session_state.report     = None
    st.session_state.ai_report  = None

def climate_ctx(kg):
    paris=2500; globe=6300; eu=8200
    pct=kg/paris*100; days=kg/(paris/365)
    if pct<10:   lv,msg="exemplary","Excellent — well within the Paris 1.5°C trajectory."
    elif pct<30: lv,msg="good","Below global average — approaching Paris targets."
    elif pct<60: lv,msg="moderate","Moderate footprint — reduction measures recommended."
    elif pct<100:lv,msg="high","Approaching the annual Paris budget — significant action needed."
    else:        lv,msg="critical",f"Exceeds Paris 1.5°C annual budget by {pct/100:.1f}× — urgent action."
    return {"level":lv,"msg":msg,"pct_paris":round(pct,1),"days_paris":round(days,1),
            "pct_globe":round(kg/globe*100,1),"pct_eu":round(kg/eu*100,1)}

LCLR = {"exemplary":"#16A34A","good":"#22C55E","moderate":"#F59E0B","high":"#EF4444","critical":"#B91C1C"}
LLBL = {"exemplary":"EXEMPLARY","good":"GOOD","moderate":"TO IMPROVE","high":"HIGH RISK","critical":"URGENT"}


# ── Validation engine ─────────────────────────────────────────────────────────
CKWS = ["co2","carbon","emission","kwh","energy","electricity","fuel","diesel","petrol","gas",
        "scope","ghg","greenhouse","kgco2","footprint","vehicle","flight","distance","km","litre","mwh","co2e","tco2"]
IKWS = ["invoice","salary","payroll","marketing","hr","recruitment","earnings","revenue",
        "profit","loss","balance sheet","social media","brand","advertisement"]

def rel_score(text, columns=None):
    tl = text.lower()
    co2c  = [c for c in (columns or []) if any(x in c.lower() for x in ["co2","carbon","emission","footprint"])]
    engc  = [c for c in (columns or []) if any(x in c.lower() for x in ["kwh","energy","fuel","distance","km"])]
    colh  = [c for c in (columns or []) if any(kw in c.lower() for kw in CKWS)]
    txth  = [kw for kw in CKWS if kw in tl]
    irr   = [kw for kw in IKWS if kw in tl]
    sc    = 0
    if co2c: sc += 60
    sc += min(len(engc)*10,30); sc += min(len(txth)*3,30)
    sc += min(len(colh)*5,20);  sc -= min(len(irr)*8,40)
    sc = max(0, min(100, sc))
    if sc>=70:   lv,rs="valid",f"Carbon data confirmed ({len(co2c)} CO₂ columns)"
    elif sc>=45: lv,rs="partial",f"Some relevant data ({len(txth)} terms matched)"
    else:        lv,rs="invalid",f"No carbon data — irrelevant terms found: {irr[:3]}"
    return {"score":sc,"level":lv,"reason":rs,"co2_cols":co2c,"energy_cols":engc}

def parse_csv(fb, filename=""):
    try:
        df = None
        for enc in ["utf-8-sig","utf-8","latin-1","cp1252"]:
            try: df = pd.read_csv(io.BytesIO(fb), encoding=enc); break
            except UnicodeDecodeError: continue
        if df is None or df.empty: return {"error":"Could not parse file.","entries":[],"df":None}
        val = rel_score(" ".join(df.columns) + " " + df.head(5).to_string(), df.columns.tolist())
        if val["level"]=="invalid":
            return {"error":f"File does not contain carbon data.\nScore: {val['score']}/100 — {val['reason']}\nExpected: kWh, CO2e, CarbonEmission, fuel, distance columns.","entries":[],"df":df,"validation":val}
        entries=[]; cc_key=st.session_state.user_country_code
        if val["co2_cols"]:
            cc2=val["co2_cols"][0]
            cat_c=next((c for c in df.columns if any(x in c.lower() for x in ["categ","type","source","name","label"])),None)
            for i,row in df.iterrows():
                try:
                    v=float(str(row[cc2]).replace(",","."))
                    if v<=0 or v>1_000_000: continue
                    cat=str(row[cat_c]) if cat_c else f"Entry {i+1}"
                    if "tco2" in cc2.lower() or "tonne" in cc2.lower(): v*=1000
                    entries.append({"value_kgco2e":round(v,2),"scope":3,"category":str(cat)[:60],"unit":"kgCO₂e","metadata":{"source":"csv","column":cc2}})
                except (ValueError,TypeError): continue
        elif val["energy_cols"] and _CALC_OK:
            kwh_c=next((c for c in val["energy_cols"] if "kwh" in c.lower() or "energy" in c.lower()),val["energy_cols"][0])
            for _,row in df.iterrows():
                try:
                    kwh=float(str(row[kwh_c]).replace(",","."))
                    if kwh<=0: continue
                    r2=calc.electricity_consumption(kwh, cc_key)
                    entries.append(r2.to_dict())
                except (ValueError,TypeError): continue
        if not entries: return {"error":"No usable numeric values found.","entries":[],"df":df,"validation":val}
        stats={"rows_total":len(df),"rows_valid":len(entries),"total_kgco2e":sum(e["value_kgco2e"] for e in entries)}
        return {"entries":entries,"df":df,"validation":val,"stats":stats,"error":None}
    except Exception as e:
        return {"error":f"Parse error: {e}","entries":[],"df":None}

def parse_pdf(fb):
    import re; text=""
    try:
        import pypdf; reader=pypdf.PdfReader(io.BytesIO(fb)); text="\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception:
        try: import PyPDF2; reader=PyPDF2.PdfReader(io.BytesIO(fb)); text="\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as e: return {"error":f"PDF read error: {e}","entries":[]}
    if len(text.strip())<50: return {"error":"PDF is scanned — no extractable text. Export to CSV.","entries":[]}
    val=rel_score(text[:3000])
    if val["level"]=="invalid": return {"error":f"PDF does not contain carbon data (score {val['score']}/100).\n{val['reason']}","entries":[],"validation":val}
    entries=[]
    for pattern,scope in [(r"[Ss]cope\s*1[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2",1),(r"[Ss]cope\s*2[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2",2),(r"[Ss]cope\s*3[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2",3),(r"([\d,\.]+)\s*(kt|mt|t|kg)\s*CO2e?",3)]:
        for m in re.finditer(pattern,text,re.IGNORECASE):
            try:
                raw=float(m.group(1).replace(",","")); unit=(m.group(2) or "t").lower().strip()
                kg=raw*{"kg":1,"t":1000,"kt":1_000_000,"mt":1_000_000_000}.get(unit,1000)
                if 10<kg<100_000_000 and not any(abs(e["value_kgco2e"]-kg)<1 for e in entries):
                    entries.append({"value_kgco2e":round(kg,2),"scope":scope,"category":f"PDF — Scope {scope}","unit":f"{raw} {unit}CO₂e","metadata":{"source":"pdf"}})
            except (ValueError,TypeError,IndexError): continue
    if not entries: return {"error":f"PDF has carbon keywords (score {val['score']}/100) but no numeric values. Try CSV export.","entries":[],"validation":val}
    return {"entries":entries,"validation":val,"stats":{"total_kgco2e":sum(e["value_kgco2e"] for e in entries)},"error":None}

def paged_table(df, entries, stats, page_size=50):
    n=len(df); pages=math.ceil(n/page_size)
    c1,c2=st.columns([3,2])
    with c1:
        st.markdown(f'<div style="padding:6px 0"><span class="ustat"><strong>{n:,}</strong> rows</span><span class="ustat"><strong>{len(entries):,}</strong> entries</span><span class="ustat">Total <strong>{fmt(stats.get("total_kgco2e",0))}</strong></span></div>',unsafe_allow_html=True)
    with c2:
        page=(st.selectbox("Page",range(1,pages+1),format_func=lambda x:f"Page {x}/{pages}",label_visibility="collapsed")-1) if pages>1 else 0
    st.dataframe(df.iloc[page*page_size:min((page+1)*page_size,n)],hide_index=False,height=240)

def build_ai_prompt(r,utype,company,year,sector,size,cname,obj,period='annual'):
    detail=json.dumps([{"category":e["category"],"scope":e["scope"],"kgCO2e":round(e["value_kgco2e"],1)} for e in r["emissions"]],indent=2)
    mult_map={"annual":(1,"annual total"),"monthly":(12,"monthly average ×12 annualised"),"daily":(365,"daily average ×365 annualised")}
    mult_val, period_desc = mult_map.get(period,(1,"annual total"))
    profile={"company":f"Company: {company}, sector: {sector}, {size} employees, country: {cname}","individual":f"Individual, country: {cname}","family":f"Family, country: {cname}"}.get(utype,company)
    return f"""You are a senior decarbonisation expert (GHG Protocol, IPCC AR6). Write a professional structured English report.

PROFILE: {profile}
YEAR: {year} | PERIOD: {period_desc} | OBJECTIVE: {obj}
TOTAL: {r['total_kgco2e']:.1f} kgCO₂e = {r['total_tco2e']:.3f} tCO₂e
Scope 1: {r['scope1_kgco2e']:.1f} ({r['scope1_pct']:.0f}%) | Scope 2: {r['scope2_kgco2e']:.1f} ({r['scope2_pct']:.0f}%) | Scope 3: {r['scope3_kgco2e']:.1f} ({r['scope3_pct']:.0f}%)
SOURCES: {detail}
REFS: Paris 1.5°C per-person budget: 2,500 kgCO₂e/yr | World avg: 6,300 | EU avg: 8,200 | SBTi: -4.2%/yr

Write exactly 5 sections in Markdown. Use specific numbers. No generic advice.

## 1. Executive Summary
3-4 sentences: total, dominant source (name+%), % of Paris budget, risk level **bold** (EXEMPLARY/GOOD/MODERATE/HIGH RISK/URGENT).

## 2. Scope Analysis
For each scope with emissions > 0: volume, %, specific sources, key insight.

## 3. Critical Hotspots
Top 2-3 sources by volume: kgCO₂e, %, why it matters.

## 4. Prioritised Action Plan
**Action 1 (Quick win, <3 months):** → -X kgCO₂e (-Y%)
**Action 2 (Medium, 3-12 months):** → -X kgCO₂e (-Y%)
**Action 3 (Long term, >1 year):** → -X kgCO₂e (-Y%)

## 5. Decarbonisation Trajectory
Current: {r['total_kgco2e']:.0f} kgCO₂e | SBTi next year: {r['total_kgco2e']*0.958:.0f} kgCO₂e | Paris gap: -{max(0,r['total_kgco2e']-2500):.0f} kgCO₂e
Recommended KPI: [one specific measurable indicator]
"""

def run_ai(r, utype, company, year, sector, size, cname, obj):
    """Returns (content, is_error) tuple."""
    try:
        from src.utils.carbon_agent import run_carbon_agent
        res = run_carbon_agent(build_ai_prompt(r,utype,company,year,sector,size,cname,obj))
        if "error" in res:
            return f"AI unavailable: {res['error']}"
        answer = res.get("answer","")
        if not answer:
            return "AI unavailable: Empty response from model."
        return answer
    except Exception as e:
        return f"AI unavailable: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════════════════════════
h1, h2, h3 = st.columns([1, 5, 4])
with h1:
    st.markdown(f'<div style="padding-top:3px"><div class="hlogo">{ico("leaf",18,"white")}</div></div>', unsafe_allow_html=True)
with h2:
    st.markdown('<div class="hdr" style="padding-bottom:0;border:none;margin-bottom:0"><div><div class="hname">CarbonOS</div><div class="htag">GHG Protocol · Scopes 1, 2, 3 · IEA 2023 · ADEME · IPCC AR6</div></div></div>', unsafe_allow_html=True)
with h3:
    st.session_state.company = st.text_input(
        "org", value=st.session_state.company,
        label_visibility="collapsed", placeholder="Organisation / your name",
    )

st.markdown("<hr style='margin:10px 0 18px;border:none;border-top:1px solid var(--brd)'>", unsafe_allow_html=True)

# ── Step bar ──────────────────────────────────────────────────────────────────
s = st.session_state.step
steps = [("0","Profile"),("1","Data entry"),("2","Review"),("3","Report")]
bar = '<div class="sbar">'
for i,(n,lbl) in enumerate(steps):
    cls_b = "done" if i<s else ("active" if i==s else "")
    cls_l = cls_b
    inner = ico("check",11,"white") if i<s else f'<span style="font-size:.68rem;font-weight:600">{n}</span>'
    bar += f'<div class="sitem"><div class="sbub {cls_b}">{inner}</div><span class="slbl {cls_l}">{lbl}</span></div>'
    if i<len(steps)-1:
        bar += f'<div class="sconn {"done" if i<s else ""}"></div>'
bar += '</div>'
st.markdown(bar, unsafe_allow_html=True)

if not _CALC_OK:
    st.error("Cannot load CO2Calculator — check src/models/co2_calculator.py"); st.stop()


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 0 — PROFILE + COUNTRY (selected ONCE, used everywhere)
# ═══════════════════════════════════════════════════════════════════════════════
if s == 0:
    st.markdown('<div style="max-width:600px"><h2 style="font-size:1.2rem;font-weight:700;letter-spacing:-.02em;color:var(--t1);margin-bottom:4px">Set up your profile</h2><p style="font-size:.82rem;color:var(--t2);margin-bottom:16px">These details personalise questions, emission factors, and the AI report. Set them once here.</p></div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3, gap="medium")
    for col, ptype, icon_n, title, desc in [
        (col1,"company",   "building","Company",   "SME, startup, corporate or public organisation.\nScope 1, 2 & 3 reporting."),
        (col2,"individual","person",  "Individual","Measure your personal carbon footprint.\nCar, home energy, flights."),
        (col3,"family",    "family",  "Family",    "Your household's combined footprint.\nAll family members included."),
    ]:
        with col:
            sel = (st.session_state.user_type == ptype)
            icol = "var(--brand)" if sel else "var(--t3)"
            chk  = f'<div class="pck">{ico("check",11,"var(--brand)")} Selected</div>' if sel else ""
            st.markdown(f'<div class="pc {"sel" if sel else ""}"><div class="piwrap">{ico(icon_n,20,icol)}</div><div class="pt">{title}</div><div class="pd">{desc.replace(chr(10),"<br>")}</div>{chk}</div>', unsafe_allow_html=True)
            if st.button(f"Select  {title}", key=f"p_{ptype}", type="primary" if sel else "secondary"):
                st.session_state.user_type = ptype; st.rerun()

    if st.session_state.user_type:
        utype = st.session_state.user_type
        st.markdown("<div class='stitle'>Location & context</div>", unsafe_allow_html=True)
        st.markdown(f'<div class="tip">{ico("globe",13,"var(--brand)")} &nbsp;Your country sets the electricity grid emission factor used in every calculation — selected once here, applied automatically.</div>', unsafe_allow_html=True)

        country_names = list(COUNTRIES.keys())
        cur_idx = country_names.index(st.session_state.user_country) if st.session_state.user_country in country_names else 0

        if utype == "company":
            c1,c2,c3,c4 = st.columns(4)
            with c1: chosen_country = st.selectbox("Country / region", country_names, index=cur_idx)
            with c2:
                sectors = ["Manufacturing","Services","Retail","Technology","Transport","Construction","Healthcare","Finance","Energy","Agriculture","Other"]
                si = sectors.index(st.session_state.user_sector) if st.session_state.user_sector in sectors else 1
                st.session_state.user_sector = st.selectbox("Sector", sectors, index=si)
            with c3:
                sizes = ["< 10","10-50","50-250","250-1000","1000+"]
                szi = sizes.index(st.session_state.user_size) if st.session_state.user_size in sizes else 1
                st.session_state.user_size = st.selectbox("Employees", sizes, index=szi)
            with c4:
                YEARS = [2026,2025,2024,2023,2022,2021]
                yi = YEARS.index(st.session_state.year) if st.session_state.year in YEARS else 1
                st.session_state.year = st.selectbox("Reporting year", YEARS, index=yi)
            objectives = ["Internal awareness","Regulatory reporting (CSRD / SEC)","Voluntary net zero","SBTi validation","Client / investor requirement"]
            oi = objectives.index(st.session_state.user_objective) if st.session_state.user_objective in objectives else 0
            st.session_state.user_objective = st.selectbox("Objective", objectives, index=oi)
            # Period — companies: annual or monthly only
            period_opts = {"annual":"Annual total (full year)","monthly":"Monthly average"}
            cur_p = st.session_state.user_period if st.session_state.user_period in period_opts else "annual"
            chosen_p = st.radio(
                "Data entry mode",
                list(period_opts.keys()),
                format_func=lambda x: period_opts[x],
                index=list(period_opts.keys()).index(cur_p),
                horizontal=True,
            )
            st.session_state.user_period = chosen_p
        else:
            c1,c2,c3 = st.columns(3)
            with c1: chosen_country = st.selectbox("Country of residence", country_names, index=cur_idx)
            with c2:
                objs = ["Personal awareness","Reduce my footprint","Benchmark / comparison","Academic / study"]
                oi = objs.index(st.session_state.user_objective) if st.session_state.user_objective in objs else 0
                st.session_state.user_objective = st.selectbox("Why are you measuring?", objs, index=oi)
            with c3:
                YEARS = [2026,2025,2024,2023,2022,2021]
                yi = YEARS.index(st.session_state.year) if st.session_state.year in YEARS else 1
                st.session_state.year = st.selectbox("Year", YEARS, index=yi)
            # Period — individuals/families: all three options
            period_opts_ind = {"annual":"Annual (full year)","monthly":"Monthly average","daily":"Daily average"}
            cur_p = st.session_state.user_period if st.session_state.user_period in period_opts_ind else "annual"
            chosen_p = st.radio(
                "Data entry mode",
                list(period_opts_ind.keys()),
                format_func=lambda x: period_opts_ind[x],
                index=list(period_opts_ind.keys()).index(cur_p),
                horizontal=True,
            )
            st.session_state.user_period = chosen_p

        st.session_state.user_country      = chosen_country
        st.session_state.user_country_code = COUNTRIES[chosen_country]
        cc_key = COUNTRIES[chosen_country]

        # Show grid intensity for selected country
        if cc_key in ELECTRICITY_FACTORS:
            gi = ELECTRICITY_FACTORS[cc_key]
            st.markdown(f'<div style="margin-top:8px;font-size:.76rem;color:var(--t2)">{ico("zap",13,"var(--brand)")} &nbsp;Grid emission factor for <strong>{chosen_country}</strong>: <span style="font-family:DM Mono;color:var(--brand);font-weight:500">{gi*1000:.0f} gCO₂/kWh</span> &nbsp;(IEA 2023) — applied automatically to all electricity entries.</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        if st.button("Continue to data entry  →", type="primary"):
            st.session_state.step = 1; st.rerun()
    else:
        st.markdown('<div class="binf">Select a profile above to continue.</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1 — DATA ENTRY
# ═══════════════════════════════════════════════════════════════════════════════
elif s == 1:
    utype  = st.session_state.user_type or "company"
    cc_key = st.session_state.user_country_code
    cname  = st.session_state.user_country

    left, right = st.columns([3, 2], gap="large")

    with left:
        # Profile context summary — always visible
        type_icon = {"company":"building","individual":"person","family":"family"}.get(utype,"person")
        gi_str = f'{ELECTRICITY_FACTORS.get(cc_key,0)*1000:.0f} gCO₂/kWh' if cc_key in ELECTRICITY_FACTORS else ""
        mult, p_lbl, p_unit = period_mult()
        period_badge = {"annual":"Annual","monthly":"Monthly","daily":"Daily"}.get(st.session_state.user_period, "Annual")
        st.markdown(
            f'<div class="ctxbar">'
            f'<span class="ctxi">{ico(type_icon,13,"var(--t2)")} &nbsp;<strong>{utype.capitalize()}</strong></span>'
            f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;<strong>{cname}</strong>'
            f'{"<span style=font-family:DM Mono;font-size:.7rem;color:var(--brand)> " + gi_str + "</span>" if gi_str else ""}</span>'
            f'<span class="ctxi">{ico("briefcase",13,"var(--t2)")} &nbsp;{st.session_state.company} · {st.session_state.year}</span>'
            f'<span class="ctxi">{ico("clock",13,"var(--brand)")} &nbsp;<span class="gibadge" style="font-size:.7rem;padding:2px 8px">{period_badge} data</span></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # File import
        with st.expander(f"  Import from file  (CSV / Excel / PDF)", expanded=False):
            st.markdown(f'<div class="tip">{ico("file",13,"var(--brand)")} &nbsp;Files validated before processing. Grid factor for <strong>{cname}</strong> applied automatically to kWh columns. Max 50 MB.</div>', unsafe_allow_html=True)
            uploaded = st.file_uploader("file", type=["csv","xlsx","xls","pdf"], label_visibility="collapsed")
            if uploaded:
                if len(uploaded.getvalue())>50*1024*1024:
                    st.error("File too large — max 50 MB.")
                else:
                    fb=uploaded.getvalue(); name=uploaded.name.lower()
                    with st.spinner("Validating…"):
                        if name.endswith(".pdf"): result=parse_pdf(fb)
                        elif name.endswith((".xlsx",".xls")):
                            try: df_x=pd.read_excel(io.BytesIO(fb)); result=parse_csv(df_x.to_csv(index=False).encode(),name)
                            except Exception as e: result={"error":str(e),"entries":[],"df":None}
                        else: result=parse_csv(fb,name)
                    val=result.get("validation",{})
                    if val:
                        sc=val.get("score",0)
                        badge="vbadge-ok" if sc>=70 else "vbadge-wn" if sc>=45 else "vbadge-er"
                        lbl="✓ Valid" if sc>=70 else "⚠ Partial" if sc>=45 else "✕ Refused"
                        st.markdown(f'<span class="{badge}">{lbl}</span> &nbsp;<span style="font-size:.73rem;color:var(--t2)">{sc}/100 — {val.get("reason","")}</span>', unsafe_allow_html=True)
                    if result.get("error"):
                        st.markdown(f'<div class="ber">{result["error"]}</div>', unsafe_allow_html=True)
                    else:
                        entries=result["entries"]; stats=result.get("stats",{}); dfr=result.get("df")
                        st.markdown(f'<div class="bok">{ico("check",13,"var(--ok)")} &nbsp;<strong>{len(entries):,}</strong> entries — <strong>{fmt(stats.get("total_kgco2e",0))}</strong></div>', unsafe_allow_html=True)
                        if dfr is not None and not dfr.empty: paged_table(dfr,entries,stats)
                        elif entries: st.dataframe(pd.DataFrame([{"Category":e["category"][:50],"Scope":e["scope"],"kgCO₂e":round(e["value_kgco2e"],2)} for e in entries[:100]]),hide_index=True,height=180)
                        im=st.radio("Import as",["Sum all → 1 entry","By scope (up to 3 entries)",f"All {len(entries):,} entries"],horizontal=True) if len(entries)>500 else f"All {len(entries):,} entries"
                        if st.button("Import", type="primary", key="imp_btn"):
                            if "Sum all" in im:
                                st.session_state.sources.append({"value_kgco2e":sum(e["value_kgco2e"] for e in entries),"scope":3,"category":f"Import: {uploaded.name}","unit":"kgCO₂e","metadata":{"source":"file","rows":len(entries)}})
                            elif "scope" in im:
                                for sc2 in [1,2,3]:
                                    se=[e for e in entries if e["scope"]==sc2]
                                    if se: st.session_state.sources.append({"value_kgco2e":sum(e["value_kgco2e"] for e in se),"scope":sc2,"category":f"Import S{sc2}: {uploaded.name}","unit":"kgCO₂e","metadata":{"rows":len(se)}})
                            else:
                                for e in entries: st.session_state.sources.append(e)
                            st.session_state.report=None; st.session_state.ai_report=None
                            st.success(f"Imported {len(entries):,} entries."); st.rerun()

        # Manual entry
        st.markdown("<div class='stitle'>Add source</div>", unsafe_allow_html=True)
        all_cats = ["Electricity","Fuel combustion","Flight","Ground transport","Cloud compute","Waste"]
        vis_cats = [c for c in all_cats if get_vocab(c) is not None]

        src_type = st.radio("cat", vis_cats, horizontal=True, label_visibility="collapsed",
                            format_func=lambda x: (get_vocab(x) or ("",))[0].split(" — ")[0].split(" — ")[0])

        vocab = get_vocab(src_type)
        if vocab:
            _, tip = vocab
            st.markdown(f'<div class="tip">{tip}</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

        if src_type == "Electricity":
            c1, c2 = st.columns([2, 1])
            with c1:
                kwh = st.number_input("Energy (kWh)", 0.0, value=0.0, step=100.0,
                                      help="Annual or monthly kWh from your electricity bill.")
            with c2:
                gi_val = ELECTRICITY_FACTORS.get(cc_key, 0)
                st.markdown(
                    f'<div style="margin-top:26px">'
                    f'<div style="font-size:.68rem;color:var(--t3);font-weight:500;margin-bottom:4px">GRID COUNTRY</div>'
                    f'<div class="gibadge">{ico("map-pin",11,"var(--brand)")} &nbsp;{cname}</div>'
                    f'<div style="font-size:.66rem;color:var(--t3);margin-top:3px">{gi_val*1000:.0f} gCO₂/kWh · IEA 2023</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            r = calc.electricity_consumption(kwh, cc_key)
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(f'<div class="prev"><span class="prevl">{ico("zap",12,"var(--brand)")} &nbsp;{kwh:,.0f} kWh · {cname}' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>', unsafe_allow_html=True)
            if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source", type="primary", key="ae", disabled=(kwh <= 0)):
                add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()

        elif src_type == "Fuel combustion":
            FUELS={"Petrol / Gasoline":("petrol","litres"),"Diesel":("diesel","litres"),"Natural Gas":("natural_gas","m³"),"LPG":("lpg","litres"),"Coal":("coal","kg"),"Heating Oil":("heating_oil","litres")}
            c1,c2=st.columns(2)
            with c1: fl=st.selectbox("Fuel type",list(FUELS.keys()))
            fk,unit=FUELS[fl]
            with c2: qty=st.number_input(f"Quantity ({unit})",0.0,value=0.0,step=10.0)
            r=calc.fuel_combustion(FuelType(fk),qty)
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(f'<div class="prev"><span class="prevl">{ico("flame",12,"var(--brand)")} &nbsp;{qty:,.0f} {unit} · {fl}' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',unsafe_allow_html=True)
            if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source",type="primary",key="af", disabled=(qty <= 0)):
                add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()

        elif src_type == "Flight":
            c1,c2,c3=st.columns(3)
            with c1: km=st.number_input("Distance (km)",0.0,value=0.0,step=100.0,help="Paris→NYC ≈ 5,840 km")
            with c2: pax=st.number_input("Passengers",1,value=1)
            with c3: cls=st.selectbox("Cabin",["Economy","Business","First"])
            haul="short" if km<1500 else "medium" if km<3500 else "long"
            r=calc.flight(km,pax,FlightClass(cls.lower()))
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(f'<div class="prev"><span class="prevl">{ico("plane",12,"var(--brand)")} &nbsp;{km:,.0f} km · {pax} pax · {cls} ({haul})' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',unsafe_allow_html=True)
            if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source",type="primary",key="afl", disabled=(km <= 0)):
                add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()

        elif src_type == "Ground transport":
            VEHS={"Car · Petrol medium":"car_petrol_medium","Car · Petrol large":"car_petrol_large","Car · Diesel medium":"car_diesel_medium","Car · Electric":"car_electric","Motorcycle":"motorcycle","Bus":"bus","Train · intercity":"train_intercity","Train · TGV":"train_tgv","Metro":"metro"}
            c1,c2,c3=st.columns(3)
            with c1: vl=st.selectbox("Vehicle",list(VEHS.keys()))
            with c2: vkm=st.number_input("km",0.0,value=0.0,step=10.0)
            with c3: occ=st.number_input("Occupants",1,value=1)
            try:
                r=calc.vehicle_km(VEHS[vl],vkm,occ)
                mult, p_lbl, p_unit = period_mult()
                annualised = r.value_kgco2e * mult
                _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
                _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
                st.markdown(f'<div class="prev"><span class="prevl">{ico("car",12,"var(--brand)")} &nbsp;{vkm:,.0f} km · {vl}' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',unsafe_allow_html=True)
                if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
                if st.button("Add source",type="primary",key="at", disabled=(vkm <= 0)):
                    add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()
            except ValueError as e: st.error(str(e))

        elif src_type == "Cloud compute":
            PROVS={"AWS":"aws","Google Cloud (GCP)":"gcp","Microsoft Azure":"azure","Generic":"generic"}
            GPUS={"None":None,"T4 (70W)":"t4","V100 (250W)":"v100","A100 (400W)":"a100","H100 (700W)":"h100"}
            c1,c2=st.columns(2)
            with c1: pl=st.selectbox("Provider",list(PROVS.keys())); cpu_h=st.number_input("CPU hours",0.0,value=0.0,step=1.0)
            with c2: gl=st.selectbox("GPU",list(GPUS.keys())); gpu_h=st.number_input("GPU hours",0.0,value=0.0,step=1.0,disabled=(gl=="None"))
            r=calc.cloud_compute(CloudProvider(PROVS[pl]),cpu_hours=cpu_h,gpu_type=GPUS[gl],gpu_hours=gpu_h if GPUS[gl] else 0)
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(f'<div class="prev"><span class="prevl">{ico("cloud",12,"var(--brand)")} &nbsp;{pl} · {cpu_h:.0f}h CPU{f" + {gpu_h:.0f}h {gl}" if GPUS[gl] else ""}' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',unsafe_allow_html=True)
            if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source",type="primary",key="ac", disabled=(cpu_h <= 0 and gpu_h <= 0)):
                add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()

        elif src_type == "Waste":
            WASTES={"Mixed waste":"mixed","Paper / cardboard":"paper","Food waste":"food","Plastic":"plastic","Electronic waste":"electronic","Glass":"glass","Metal":"metal"}
            c1,c2=st.columns(2)
            with c1: wl=st.selectbox("Waste type",list(WASTES.keys()))
            with c2: wkg=st.number_input("kg",0.0,value=0.0,step=5.0)
            r=calc.waste(wkg,WASTES[wl])
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(f'<div class="prev"><span class="prevl">{ico("trash",12,"var(--brand)")} &nbsp;{wkg:,.0f} kg · {wl}' + _per + f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',unsafe_allow_html=True)
            if mult > 1: st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source",type="primary",key="aw", disabled=(wkg <= 0)):
                add_src(r); st.success(f"Added {fmt(annualised)}"); st.rerun()

    # Right panel
    with right:
        n=len(st.session_state.sources); total=sum(x["value_kgco2e"] for x in st.session_state.sources)
        st.markdown(f'<div style="font-size:.78rem;font-weight:600;color:var(--t2);margin-bottom:7px">{ico("bar-chart",13,"var(--t2)")} &nbsp;Sources ({n})</div>', unsafe_allow_html=True)

        if not st.session_state.sources:
            st.markdown(f'<div class="empty"><div style="margin-bottom:7px">{ico("file",22,"var(--brd2)")}</div>No sources yet.<br>Add data on the left or import a file.</div>', unsafe_allow_html=True)
        else:
            pct_p = total/2500*100
            st.markdown(f'<div class="rtot"><div class="rtlbl">Running total</div><div class="rtval">{fmt(total)}</div><div class="rtsub">{pct_p:.0f}% of Paris 1.5°C annual budget</div></div>', unsafe_allow_html=True)
            if n <= 13:
                for i, src in enumerate(st.session_state.sources):
                    cat_icon = next((v for k,v in {"electricity":"zap","fuel":"flame","flight":"plane","transport":"car","cloud":"cloud","waste":"trash"}.items() if k in src["category"].lower()), "leaf")
                    cc2,cd=st.columns([5,1])
                    with cc2:
                        st.markdown(f'<div class="scard"><div class="scrow"><div><div class="sclbl">{ico(cat_icon,11,"var(--t3)")} &nbsp;{src["category"][:44]}</div><div style="margin-top:2px">{spill(src["scope"])}</div></div><div class="scval">{fmt(src["value_kgco2e"])}</div></div></div>', unsafe_allow_html=True)
                    with cd:
                        if st.button("✕", key=f"d_{i}", help="Remove", type="secondary"):
                            st.session_state.sources.pop(i); st.session_state.report=None; st.session_state.ai_report=None; st.rerun()
            else:
                st.dataframe(pd.DataFrame([{"Category":s["category"][:38],"Scope":s["scope"],"kgCO₂e":round(s["value_kgco2e"],1)} for s in st.session_state.sources]),hide_index=True,height=260)

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='stick'>", unsafe_allow_html=True)
        if st.session_state.sources:
            ca,cb=st.columns(2)
            with ca:
                if st.button("Review & analyse  →", type="primary", use_container_width=True):
                    st.session_state.step=2; st.rerun()
            with cb:
                if st.button("Clear all", type="secondary", use_container_width=True):
                    st.session_state.sources=[]; st.session_state.report=None; st.session_state.ai_report=None; st.rerun()
        else:
            st.button("Review & analyse  →", type="primary", disabled=True, use_container_width=True)
        if st.button("← Edit profile", type="secondary", use_container_width=True, key="back0"):
            st.session_state.step=0; st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 2 — REVIEW
# ═══════════════════════════════════════════════════════════════════════════════
elif s == 2:
    if not st.session_state.sources:
        st.markdown('<div class="bwn">No sources added yet.</div>', unsafe_allow_html=True)
        if st.button("← Go back"): st.session_state.step=1; st.rerun()
        st.stop()

    utype  = st.session_state.user_type or "company"
    cname  = st.session_state.user_country
    cc_key = st.session_state.user_country_code
    sector = st.session_state.user_sector
    size   = st.session_state.user_size
    obj    = st.session_state.user_objective

    st.markdown(
        f'<h2 style="font-size:1.1rem;font-weight:700;color:var(--t1);margin-bottom:6px">Review — {st.session_state.company} · {st.session_state.year}</h2>'
        f'<div class="ctxbar">'
        f'<span class="ctxi">{ico("person",13,"var(--t2)")} &nbsp;<strong>{utype.capitalize()}</strong></span>'
        f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;<strong>{cname}</strong></span>'
        f'{"<span class=ctxi>" + ico("briefcase",13,"var(--t2)") + " &nbsp;<strong>" + sector + "</strong> · " + size + "</span>" if utype == "company" else ""}'
        f'<span class="ctxi">{ico("target",13,"var(--t2)")} &nbsp;{obj}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    rows=[{"Category":s["category"],"Emission type":scope_label(s["scope"], utype)[1],"kgCO₂e":round(s["value_kgco2e"],2)} for s in st.session_state.sources]
    df=pd.DataFrame(rows)
    def cs(v):
        colors={"Direct emissions":"color:var(--s1c)","Vehicle & heating":"color:var(--s1c)","Purchased energy":"color:var(--s2c)","Electricity & energy":"color:var(--s2c)","Value chain":"color:var(--s3c)","Travel & activities":"color:var(--s3c)"}
        return colors.get(v,"")
    st.dataframe(df.style.map(cs,subset=["Emission type"]),hide_index=True,height=min(360,42+len(rows)*33))

    total=sum(s["value_kgco2e"] for s in st.session_state.sources)
    pct_p=total/2500*100
    st.markdown(
        f'<div style="background:var(--blt);border:1px solid rgba(26,92,53,.2);border-radius:10px;padding:12px 16px;margin:9px 0;display:flex;justify-content:space-between;align-items:center">'
        f'<span style="font-size:.82rem;font-weight:600;color:var(--brand)">Total · {len(rows)} sources</span>'
        f'<div style="text-align:right"><div style="font-family:DM Mono;font-size:1.15rem;font-weight:500;color:var(--brand)">{fmt(total)}</div>'
        f'<div style="font-size:.68rem;color:var(--brand);opacity:.75">{pct_p:.0f}% of Paris 1.5°C budget</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not HAS_AI:
        st.markdown(f'<div class="binf">{ico("sparkle",13,"var(--s3c)")} &nbsp;Set <code>OPENAI_API_KEY</code> in <code>.env</code> to enable the AI narrative report.</div>', unsafe_allow_html=True)

    cb1,cb2=st.columns(2)
    with cb1:
        if st.button("← Edit sources",type="secondary"): st.session_state.step=1; st.rerun()
    with cb2:
        btn_lbl=f"Generate AI report" if HAS_AI else "Generate report"
        if st.button(btn_lbl,type="primary"):
            with st.spinner("Calculating…"):
                report=calc.build_report([EmissionResult(**{k:src[k] for k in ("value_kgco2e","scope","category","unit","metadata")}) for src in st.session_state.sources],company_name=st.session_state.company,reporting_year=st.session_state.year)
                st.session_state.report=report.to_dict()
            if HAS_AI:
                with st.spinner("AI writing report… (30–60 s)"):
                    try: st.session_state.ai_report=run_ai(st.session_state.report,utype,st.session_state.company,st.session_state.year,sector,size,cname,obj)
                    except Exception as e: st.session_state.ai_report=f"AI failed: {e}"
            st.session_state.step=3; st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3 — FULL REPORT
# ═══════════════════════════════════════════════════════════════════════════════
elif s == 3:
    r=st.session_state.report
    if not r:
        st.warning("No results."); st.button("← Restart",on_click=lambda:st.session_state.update(step=0)); st.stop()

    total_kg=r["total_kgco2e"]; ctx=climate_ctx(total_kg); emissions=r["emissions"]
    utype=st.session_state.user_type or "company"; cname=st.session_state.user_country

    st.markdown(
        f'<h2 style="font-size:1.1rem;font-weight:700;color:var(--t1);margin-bottom:4px">Carbon Report — {r["company_name"]} · {r["reporting_year"]}</h2>'
        f'<div class="ctxbar" style="margin-bottom:12px">'
        f'<span class="ctxi">{ico("person",13,"var(--t2)")} &nbsp;{utype.capitalize()}</span>'
        f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;{cname}</span>'
        f'<span class="ctxi">{ico("leaf",13,"var(--t2)")} &nbsp;GHG Protocol · {len(emissions)} sources</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Urgency gauge
    level=ctx["level"]; pct_p=ctx["pct_paris"]; color=LCLR[level]
    needle=min(pct_p/2, 98)
    st.markdown(
        f'<div class="gwrap"><div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:5px"><span style="font-size:.76rem;font-weight:600;color:var(--t2)">Climate urgency — {pct_p:.0f}% of Paris 1.5°C annual budget</span><span style="font-family:DM Mono;font-size:.78rem;color:var(--t1)">{fmt(total_kg)}</span></div>'
        f'<div class="gtrack"><div class="gneedle" style="left:{needle}%"></div></div>'
        f'<div class="gticks"><span>Exemplary</span><span>On track</span><span>Paris limit</span><span>Critical</span></div>'
        f'<div class="glevel" style="color:{color}">{LLBL[level]}</div>'
        f'<div class="gmsg">{ctx["msg"]}</div></div>',
        unsafe_allow_html=True,
    )

    # KPI row
    lbl1, lbl2, lbl3 = scope_kpi_labels(utype)
    st.markdown(
        f'<div class="krow">'
        f'<div class="kc kt"><div class="kl">Total footprint</div><div class="kv">{fmt(total_kg)}</div><div class="ks">{r["total_tco2e"]:.3f} tCO₂e</div></div>'
        f'<div class="kc ks1"><div class="kl">{lbl1}</div><div class="kv">{fmt(r["scope1_kgco2e"])}</div><div class="ks">{r["scope1_pct"]:.0f}% of total</div></div>'
        f'<div class="kc ks2"><div class="kl">{lbl2}</div><div class="kv">{fmt(r["scope2_kgco2e"])}</div><div class="ks">{r["scope2_pct"]:.0f}% of total</div></div>'
        f'<div class="kc ks3"><div class="kl">{lbl3}</div><div class="kv">{fmt(r["scope3_kgco2e"])}</div><div class="ks">{r["scope3_pct"]:.0f}% of total</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Charts
    SCOPE_CLR = {1:"#C0392B",2:"#B7770D",3:"#1D4ED8"}
    col_pie, col_bar = st.columns(2, gap="medium")
    with col_pie:
        pie_labels = [f"{lbl1}", f"{lbl2}", f"{lbl3}"]
        fig=go.Figure(go.Pie(labels=pie_labels,values=[r["scope1_kgco2e"],r["scope2_kgco2e"],r["scope3_kgco2e"]],marker_colors=["#C0392B","#B7770D","#1D4ED8"],hole=0.57,textinfo="percent",hovertemplate="%{label}<br><b>%{value:.1f} kgCO₂e</b><extra></extra>"))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(t=14,b=6,l=6,r=6),height=220,font=dict(color="#5C574F",family="Outfit"),legend=dict(font=dict(size=10),bgcolor="rgba(0,0,0,0)"),annotations=[dict(text=f"<b>{fmt(total_kg)}</b>",x=.5,y=.5,showarrow=False,font=dict(size=11,color="#1A5C35",family="DM Mono"))])
        st.plotly_chart(fig, width="stretch")
    with col_bar:
        cats=[e["category"][:30]+("…" if len(e["category"])>30 else "") for e in emissions]
        vals=[e["value_kgco2e"] for e in emissions]
        clrs=[SCOPE_CLR[e["scope"]] for e in emissions]
        fig2=go.Figure(go.Bar(x=vals,y=cats,orientation="h",marker_color=clrs,marker_line_width=0,text=[fmt(v) for v in vals],textposition="outside",textfont=dict(size=9,color="#5C574F",family="DM Mono"),hovertemplate="%{y}<br><b>%{x:.1f} kgCO₂e</b><extra></extra>"))
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",xaxis=dict(color="#9B9589",gridcolor="#E2DED8",title="kgCO₂e"),yaxis=dict(color="#5C574F",autorange="reversed"),margin=dict(t=6,b=6,l=6,r=70),height=220,font=dict(color="#5C574F",family="Outfit"))
        st.plotly_chart(fig2, width="stretch")

    # ── Comparative analysis ───────────────────────────────────────────────────
    if len(emissions) >= 2:
        st.markdown("<div class='stitle'>Source comparison</div>", unsafe_allow_html=True)

        # Sort sources biggest → smallest
        sorted_em = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)
        max_val = sorted_em[0]["value_kgco2e"]

        # Priority thresholds
        def priority(pct):
            if pct >= 50:   return ("🔴", "#C0392B", "#FDF0EE", "Major source")
            if pct >= 25:   return ("🟠", "#D97706", "#FEF3C7", "High impact")
            if pct >= 10:   return ("🟡", "#B7770D", "#FEF9EE", "Moderate")
            return              ("🟢", "#15803D", "#DCFCE7", "Low impact")

        # Bar rows
        rows_html = ""
        for e in sorted_em:
            pct     = e["value_kgco2e"] / max(total_kg, 1e-9) * 100
            bar_w   = e["value_kgco2e"] / max(max_val, 1e-9) * 100
            cls, lbl_txt = scope_label(e["scope"], utype)
            dot_c, txt_c, bg_c, prio_lbl = priority(pct)
            rows_html += (
                f'<div style="background:{bg_c};border:1px solid rgba(0,0,0,.06);border-radius:8px;'
                f'padding:10px 14px;margin:5px 0">'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px">'
                f'<div style="font-size:.82rem;font-weight:600;color:var(--t1)">{e["category"][:50]}</div>'
                f'<div style="display:flex;align-items:center;gap:10px">'
                f'<span style="font-family:DM Mono;font-size:.84rem;font-weight:500;color:{txt_c}">{fmt(e["value_kgco2e"])}</span>'
                f'<span style="font-size:.68rem;font-weight:600;color:{txt_c};background:white;'
                f'padding:1px 7px;border-radius:20px;border:1px solid {txt_c}20">{pct:.1f}%</span>'
                f'</div></div>'
                f'<div style="height:6px;background:rgba(0,0,0,.06);border-radius:3px;margin-bottom:6px">'
                f'<div style="height:100%;width:{bar_w:.1f}%;background:{txt_c};border-radius:3px;transition:width .3s"></div></div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center">'
                f'<span style="font-size:.7rem;color:var(--t3)">'
                f'<span class="{cls}">{lbl_txt}</span></span>'
                f'<span style="font-size:.7rem;color:{txt_c};font-weight:600">{prio_lbl}</span>'
                f'</div></div>'
            )
        st.markdown(rows_html, unsafe_allow_html=True)

        # Conclusion card
        top = sorted_em[0]
        top_pct = top["value_kgco2e"] / max(total_kg, 1e-9) * 100
        second = sorted_em[1] if len(sorted_em) > 1 else None

        # Reduction potential if top source cut by 50%
        saving_50pct = top["value_kgco2e"] * 0.5

        # Scope-specific action hint
        action_hints = {
            1: {"company":"Electrify fleet and switch to heat pumps","individual":"Switch to an electric vehicle or improve home insulation","family":"Replace petrol cars with EVs; upgrade home heating"},
            2: {"company":"Purchase renewable energy certificates or sign a PPA","individual":"Switch to a green electricity tariff","family":"Switch to a renewable energy supplier"},
            3: {"company":"Replace short-haul flights with video calls or rail","individual":"Reduce flight frequency — one less return flight saves ~500–2,000 kgCO₂e","family":"Choose train over short flights; reduce holiday flying"},
        }
        hint = action_hints.get(top["scope"],{}).get(utype,"Reduce the biggest source first for maximum impact")

        second_note = ""
        if second:
            second_pct = second["value_kgco2e"] / max(total_kg, 1e-9) * 100
            second_note = f' Your second largest source is <strong>{second["category"][:40]}</strong> at <strong>{second_pct:.0f}%</strong>.'

        st.markdown(
            f'<div style="background:var(--blt);border:1px solid rgba(26,92,53,.2);'
            f'border-radius:10px;padding:16px 18px;margin-top:10px">'
            f'<div style="display:flex;align-items:flex-start;gap:12px">'
            f'<div style="flex-shrink:0;width:32px;height:32px;background:var(--brand);border-radius:8px;'
            f'display:flex;align-items:center;justify-content:center">'
            f'{ico("target",16,"white")}</div>'
            f'<div>'
            f'<div style="font-size:.85rem;font-weight:700;color:var(--brand);margin-bottom:5px">Priority action</div>'
            f'<div style="font-size:.82rem;color:var(--t1);line-height:1.6">'
            f'<strong>{top["category"][:50]}</strong> accounts for <strong>{top_pct:.0f}%</strong> of your total footprint. '
            f'Cutting it by 50% would save <strong>{fmt(saving_50pct)}</strong> per year.'
            f'{second_note}'
            f'</div>'
            f'<div style="font-size:.78rem;color:var(--brand);margin-top:7px;font-weight:500">'
            f'{ico("arrow-r",12,"var(--brand)")} &nbsp;{hint}</div>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )

    # Benchmark bars
    st.markdown("<div class='stitle'>Paris Agreement benchmarks</div>", unsafe_allow_html=True)

    # Partial-calculation note: if total < 500 kgCO2, warn this is likely a partial entry
    if total_kg < 500:
        st.markdown(
            f'<div class="binf">'
            f'{ico("clock",13,"var(--s3c)")} &nbsp;'
            f'<strong>Partial calculation note</strong> — You\'ve entered <strong>{fmt(total_kg)}</strong>, '
            f'which appears to be a single activity rather than a full annual footprint. '
            f'The Paris 1.5°C budget (2,500 kgCO₂e) is an <em>annual per-person</em> allocation. '
            f'Add more sources (electricity, transport, food…) to see your complete picture. '
            f'The country you selected does not change the budget threshold — it only affects '
            f'the electricity grid emission factor.'
            f'</div>',
            unsafe_allow_html=True,
        )

    for label,pct,color,ref in [
        (f"This footprint ({fmt(total_kg)}) =", ctx["pct_paris"],"#C0392B","Paris 1.5°C annual per-person budget (2,500 kgCO₂e)"),
        ("vs. global average", ctx["pct_globe"],"#B7770D","World average per-person emissions (6,300 kgCO₂e)"),
        ("vs. EU average",     ctx["pct_eu"],  "#1D4ED8","EU average per-person emissions (8,200 kgCO₂e)"),
    ]:
        st.markdown(f'<div class="bench"><div class="bh"><span class="bl">{label}</span><span class="bp">{pct:.1f}%</span></div><div style="font-size:.7rem;color:var(--t3);margin-bottom:4px">{ref}</div><div class="btrack"><div class="bfill" style="width:{min(pct,100)}%;background:{color}"></div></div></div>', unsafe_allow_html=True)

    st.markdown(f'<div class="tip">{ico("clock",12,"var(--brand)")} &nbsp;This represents <strong>{ctx["days_paris"]:.1f} days</strong> of a person\'s annual Paris-compatible carbon budget. IPCC: global emissions must fall <strong>43% by 2030</strong> vs 2019.</div>', unsafe_allow_html=True)

    # Equivalents
    st.markdown("<div class='stitle'>Environmental equivalents</div>", unsafe_allow_html=True)
    trees=CO2Calculator.tree_equivalent(total_kg); car_km=CO2Calculator.car_km_equivalent(total_kg)
    e1,e2,e3,e4=st.columns(4,gap="small")
    for col,icon_n,icol,val,lbl,sub in [
        (e1,"tree","#1A5C35",f"{trees:,.0f}","trees to offset","21 kg CO₂/yr each (FAO)"),
        (e2,"car","#B7770D",f"{car_km:,.0f} km","petrol car","192 gCO₂/km (ADEME 2023)"),
        (e3,"plane","#C0392B",f"{total_kg/1100:.1f}×","Paris → New York","~1,100 kgCO₂e incl. RF"),
        (e4,"clock","#1D4ED8",f"{ctx['days_paris']:.1f} days","of Paris budget","annual 1.5°C allocation"),
    ]:
        with col:
            st.markdown(f'<div class="imp"><div style="display:flex;justify-content:center;margin-bottom:8px">{ico(icon_n,20,icol)}</div><div class="impv">{val}</div><div class="impl">{lbl}</div><div class="imps">{sub}</div></div>', unsafe_allow_html=True)

    # AI report
    ai_text = st.session_state.get("ai_report")
    ai_is_error = ai_text and (
        ai_text.startswith("AI unavailable") or
        ai_text.startswith("AI failed") or
        "Error code" in ai_text or
        "insufficient_quota" in ai_text or
        "quota" in ai_text.lower()
    )

    if ai_text and not ai_is_error:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        st.markdown(f'<div class="airep"><div class="aibadge">{ico("sparkle",10,"var(--brand)")} &nbsp;Generated by AI · GHG Protocol</div>{ai_text}</div>', unsafe_allow_html=True)
        c1,c2=st.columns(2)
        with c1: st.download_button("Download AI report (.md)",data=ai_text,file_name=f"ai_report_{safe_name(r['company_name'])}_{r['reporting_year']}.md",mime="text/markdown")
        with c2:
            full=f"# Carbon Report — {r['company_name']} · {r['reporting_year']}\nTotal: {fmt(total_kg)} | S1: {fmt(r['scope1_kgco2e'])} | S2: {fmt(r['scope2_kgco2e'])} | S3: {fmt(r['scope3_kgco2e'])}\n\n{ai_text}"
            st.download_button("Download full report (.txt)",data=full,file_name=f"carbon_report_{safe_name(r['company_name'])}_{r['reporting_year']}.txt",mime="text/plain")
    elif ai_is_error:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        # Parse the error type for a cleaner message
        if "quota" in ai_text.lower() or "429" in ai_text:
            err_title = "OpenAI quota exceeded"
            err_body  = "Your OpenAI API key has no remaining credits. Recharge your account at <strong>platform.openai.com → Settings → Billing</strong>, then retry."
        elif "401" in ai_text or "Unauthorized" in ai_text:
            err_title = "Invalid OpenAI API key"
            err_body  = "Check that <code>OPENAI_API_KEY</code> in your <code>.env</code> file is correct and active."
        else:
            err_title = "AI analysis unavailable"
            err_body  = "The AI agent could not complete the report. The numerical results below are still valid."
        st.markdown(
            f'<div class="bwn">'
            f'<strong>{err_title}</strong> — {err_body}'
            f'<br><span style="font-size:.72rem;color:var(--t3);margin-top:4px;display:block">'
            f'The numerical carbon report above is complete and accurate. AI analysis is optional.</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    elif not HAS_AI:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        st.markdown(f'<div class="binf">Set <code>OPENAI_API_KEY</code> in <code>.env</code> to enable the AI narrative report. The numerical report above is complete.</div>', unsafe_allow_html=True)

    # Detailed breakdown
    st.markdown("<div class='stitle'>Detailed breakdown</div>", unsafe_allow_html=True)
    df_d=pd.DataFrame([{
        "Category":      e["category"],
        "Emission type": scope_label(e["scope"], utype)[1],
        "kgCO₂e":       round(e["value_kgco2e"],3),
        "tCO₂e":        round(e["value_kgco2e"]/1000,5),
        "% of total":   f"{e['value_kgco2e']/max(total_kg,1e-9)*100:.1f}%",
    } for e in emissions])
    def cs2(v):
        m={"Direct emissions":"color:#C0392B","Vehicle & heating":"color:#C0392B","Purchased energy":"color:#B7770D","Electricity & energy":"color:#B7770D","Value chain":"color:#1D4ED8","Travel & activities":"color:#1D4ED8"}
        return m.get(v,"")
    st.dataframe(df_d.style.map(cs2,subset=["Emission type"]),hide_index=True,height=min(460,48+len(emissions)*33))

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    ca,cb,cc2=st.columns(3,gap="medium")
    with ca:
        if st.button("New calculation",type="primary"):
            st.session_state.update(sources=[],report=None,ai_report=None,step=0); st.rerun()
    with cb:
        st.download_button("Download JSON",data=json.dumps(r,indent=2),file_name=f"carbon_{safe_name(r['company_name'])}_{r['reporting_year']}.json",mime="application/json")
    with cc2:
        csv_out="category,scope,kgco2e,tco2e\n"+"\n".join(f"{e['category']},{e['scope']},{e['value_kgco2e']:.3f},{e['value_kgco2e']/1000:.5f}" for e in emissions)
        st.download_button("Download CSV",data=csv_out,file_name=f"carbon_{safe_name(r['company_name'])}_{r['reporting_year']}.csv",mime="text/csv")

# Footer
st.markdown('<div style="margin-top:2.5rem;padding-top:.7rem;border-top:1px solid var(--brd);color:var(--t3);font-size:.64rem;text-align:center">GHG Protocol Corporate Standard &nbsp;·&nbsp; IEA 2023 &nbsp;·&nbsp; ADEME Base Carbone 2023 &nbsp;·&nbsp; IPCC AR6 GWP100 &nbsp;·&nbsp; Aviation RF ×1.9 (ICAO)</div>', unsafe_allow_html=True)