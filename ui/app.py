"""
ui/app.py — CarbonOS main entry point.

Run with:
    python -m streamlit run ui/app.py --server.port 8502

Architecture:
    ui/app.py                  ← this file (routing only, ~60 lines)
    ui/styles/theme.py         ← CSS design system
    ui/utils/session.py        ← state, constants, vocabulary
    ui/utils/helpers.py        ← fmt, period, scope, add_src, anti-duplicate
    ui/utils/validators.py     ← CSV/PDF validation and parsing
    ui/utils/ai_prompt.py      ← OpenRouter-aware AI prompt builder
    ui/utils/icons.py          ← SVG icon library
    ui/components/step0_profile.py  ← profile + country + period
    ui/components/step1_sources.py  ← data entry forms (flight fix included)
    ui/components/step2_review.py   ← review + report generation trigger
    ui/components/step3_report.py   ← full report with AI analysis
"""
import sys
import os

# Ensure project root is on sys.path so src.* imports work
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Load environment variables from project .env for Streamlit runtime
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"), override=False)
except Exception:
    # Keep UI usable even if python-dotenv is unavailable
    pass

import streamlit as st

st.set_page_config(
    page_title="CarbonOS",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from ui.styles.theme      import inject_css
from ui.utils.session     import init_state, get_calc
from ui.utils.icons       import ico
from ui.utils.helpers     import safe_name

# ── Imports that may fail gracefully ──────────────────────────────────────────
try:
    from src.models.co2_calculator import ELECTRICITY_FACTORS
except ImportError:
    ELECTRICITY_FACTORS = {}

# ── Bootstrap ─────────────────────────────────────────────────────────────────
inject_css()
init_state()

# ── Header ────────────────────────────────────────────────────────────────────
h1, h2, h3 = st.columns([1, 5, 4])
with h1:
    st.markdown(
        f'<div style="padding-top:3px">'
        f'<div class="hlogo">{ico("leaf",18,"white")}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
with h2:
    st.markdown(
        '<div class="hdr" style="padding-bottom:0;border:none;margin-bottom:0">'
        '<div><div class="hname">CarbonOS</div>'
        '<div class="htag">GHG Protocol · Scopes 1, 2, 3 · IEA 2023 · ADEME · IPCC AR6</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
with h3:
    st.session_state.company = st.text_input(
        "org", value=st.session_state.company,
        label_visibility="collapsed",
        placeholder="Organisation / your name",
    )

st.markdown("<hr style='margin:10px 0 18px;border:none;border-top:1px solid var(--brd)'>", unsafe_allow_html=True)

# ── Step progress bar ─────────────────────────────────────────────────────────
s     = st.session_state.step
steps = [("0","Profile"),("1","Data entry"),("2","Review"),("3","Report")]

bar = '<div class="sbar">'
for i, (n, lbl) in enumerate(steps):
    cls_b = "done" if i < s else ("active" if i == s else "")
    cls_l = cls_b
    inner = ico("check",11,"white") if i < s else f'<span style="font-size:.68rem;font-weight:600">{n}</span>'
    bar += (
        f'<div class="sitem">'
        f'<div class="sbub {cls_b}">{inner}</div>'
        f'<span class="slbl {cls_l}">{lbl}</span>'
        f'</div>'
    )
    if i < len(steps) - 1:
        bar += f'<div class="sconn {"done" if i < s else ""}"></div>'
bar += '</div>'
st.markdown(bar, unsafe_allow_html=True)

# ── Guard — calculator must be available ──────────────────────────────────────
if get_calc() is None:
    st.error(
        "Cannot load CO2Calculator. "
        "Check that `src/models/co2_calculator.py` exists and `src/` is importable."
    )
    st.stop()

# ── Step routing ──────────────────────────────────────────────────────────────
from ui.components.step0_profile import render as render_profile
from ui.components.step1_sources import render as render_sources
from ui.components.step2_review  import render as render_review
from ui.components.step3_report  import render as render_report

if s == 0:
    render_profile()
elif s == 1:
    render_sources()
elif s == 2:
    render_review()
elif s == 3:
    render_report()

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    '<div style="margin-top:2.5rem;padding-top:.7rem;border-top:1px solid var(--brd);'
    'color:var(--t3);font-size:.64rem;text-align:center">'
    'GHG Protocol Corporate Standard &nbsp;·&nbsp; IEA 2023 &nbsp;·&nbsp; '
    'ADEME Base Carbone 2023 &nbsp;·&nbsp; IPCC AR6 GWP100 &nbsp;·&nbsp; '
    'Aviation RF ×1.9 (ICAO)'
    '</div>',
    unsafe_allow_html=True,
)
