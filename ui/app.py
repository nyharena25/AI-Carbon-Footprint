"""
ui/app.py — CarbonOS main entry point.

Run with:
    python -m streamlit run ui/app.py --server.port 8502
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(ROOT, ".env"), override=False)
except Exception:
    pass

import streamlit as st  # noqa: E402

st.set_page_config(
    page_title="CarbonOS — Carbon Footprint Platform",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from ui.components.step0_profile import render as render_profile  # noqa: E402
from ui.components.step1_sources import render as render_sources  # noqa: E402
from ui.components.step2_review import render as render_review  # noqa: E402
from ui.components.step3_report import render as render_report  # noqa: E402
from ui.mobile.app_mobile import render_mobile_app  # noqa: E402
from ui.styles.theme import inject_css  # noqa: E402
from ui.utils.icons import ico  # noqa: E402
from ui.utils.session import get_calc, init_state  # noqa: E402
from ui.utils.viewport import detect_mobile_mode  # noqa: E402

# ── Bootstrap ─────────────────────────────────────────────────────────────────
init_state()

# Route mobile phones & narrow viewports (< 768px) to the dedicated Mobile App Page
if detect_mobile_mode():
    render_mobile_app()
    st.stop()

utype = st.session_state.get("user_type")
inject_css(utype)

# ── Profile-aware header ──────────────────────────────────────────────────────
_PROFILE_META = {
    "company": ("Enterprise ESG & GHG Protocol", "building", "Organisation name"),
    "individual": ("Personal Footprint & Savings", "person", "Your name"),
    "family": ("Household & Family Carbon Guide", "family", "Family name (e.g. The Martin Family)"),
}
subtitle, badge_ico, placeholder = _PROFILE_META.get(
    utype or "", ("2024–2025 International GHG Platform · Ember · DESNZ · ADEME · IPCC AR6", "leaf", "Organisation or name")
)

h1, h2, h3 = st.columns([0.6, 5.4, 4])
with h1:
    st.markdown(
        f'<div style="padding-top:2px"><div class="hlogo">{ico(badge_ico, 20, "white")}</div></div>',
        unsafe_allow_html=True,
    )
with h2:
    mode_pill = (
        f' <span class="pbadge">{ico(badge_ico, 11, "var(--brand)")} {utype.capitalize()} mode</span>'
        if utype
        else ""
    )
    st.markdown(
        f'<div class="hdr"><div>'
        f'<div class="hname">CarbonOS{mode_pill}</div>'
        f'<div class="htag">{subtitle}</div>'
        f"</div></div>",
        unsafe_allow_html=True,
    )
with h3:
    st.session_state.company = st.text_input(
        "name",
        value=st.session_state.company,
        label_visibility="collapsed",
        placeholder=placeholder,
    )

st.markdown(
    "<hr style='margin:10px 0 18px;border:none;border-top:1px solid var(--brd)'>",
    unsafe_allow_html=True,
)

# ── Step progress bar ─────────────────────────────────────────────────────────
s = st.session_state.step
step_labels = {
    "company": [("0", "Organization"), ("1", "GHG Inventory"), ("2", "Audit & Review"), ("3", "Executive Report")],
    "individual": [("0", "About You"), ("1", "Your Habits"), ("2", "Quick Check"), ("3", "Your Plan")],
    "family": [("0", "Your Family"), ("1", "Home & Life"), ("2", "Family Review"), ("3", "Family Report")],
}.get(utype or "", [("0", "Profile"), ("1", "Data Entry"), ("2", "Review"), ("3", "Report")])

bar = '<div class="sbar">'
for i, (n, lbl) in enumerate(step_labels):
    cls = "done" if i < s else ("active" if i == s else "")
    inner = ico("check", 12, "white") if i < s else f'<span style="font-size:.7rem;font-weight:700">{n}</span>'
    bar += (
        f'<div class="sitem">'
        f'<div class="sbub {cls}">{inner}</div>'
        f'<span class="slbl {cls}">{lbl}</span>'
        f"</div>"
    )
    if i < len(step_labels) - 1:
        bar += f'<div class="sconn {"done" if i < s else ""}"></div>'
bar += "</div>"
st.markdown(bar, unsafe_allow_html=True)

# ── Guard — calculator must be available ──────────────────────────────────────
if get_calc() is None:
    st.error("Cannot load CO2Calculator. Check that `src/models/co2_calculator.py` is importable.")
    st.stop()

# ── Step routing ──────────────────────────────────────────────────────────────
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
    '<div style="margin-top:2.5rem;padding-top:.8rem;border-top:1px solid var(--brd);'
    'color:var(--t3);font-size:.66rem;text-align:center">'
    "GHG Protocol Corporate Standard &nbsp;·&nbsp; Ember / IEA 2024–2025 &nbsp;·&nbsp; "
    "UK DESNZ / DEFRA 2024 &nbsp;·&nbsp; ADEME Base Empreinte 2024 &nbsp;·&nbsp; "
    "IPCC AR6 GWP100 &nbsp;·&nbsp; USEEIO v2.0 &nbsp;·&nbsp; Global Carbon Project 2024"
    "</div>",
    unsafe_allow_html=True,
)
