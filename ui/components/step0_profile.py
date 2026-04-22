"""
ui/components/step0_profile.py — Profile selection, country, period mode.

Country is selected ONCE here and propagated to all subsequent steps.
Period mode determines how entered quantities are annualised.
"""
import streamlit as st

from ui.utils.icons   import ico
from ui.utils.session import COUNTRIES, get_calc

try:
    from src.models.co2_calculator import ELECTRICITY_FACTORS
except ImportError:
    ELECTRICITY_FACTORS = {}


def render() -> None:
    st.markdown(
        '<div style="max-width:600px">'
        '<h2 style="font-size:1.2rem;font-weight:700;letter-spacing:-.02em;color:var(--t1);margin-bottom:4px">Set up your profile</h2>'
        '<p style="font-size:.82rem;color:var(--t2);margin-bottom:16px">These details personalise questions, emission factors, and the AI report. Set them once here.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Profile cards ──────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3, gap="medium")
    for col, ptype, icon_n, title, desc in [
        (col1, "company",    "building", "Company",    "SME, startup, corporate or public organisation.\nScope 1, 2 & 3 reporting."),
        (col2, "individual", "person",   "Individual", "Measure your personal carbon footprint.\nCar, home energy, flights."),
        (col3, "family",     "family",   "Family",     "Your household's combined footprint.\nAll family members included."),
    ]:
        with col:
            sel  = (st.session_state.user_type == ptype)
            icol = "var(--brand)" if sel else "var(--t3)"
            chk  = f'<div class="pck">{ico("check",11,"var(--brand)")} Selected</div>' if sel else ""
            st.markdown(
                f'<div class="pc {"sel" if sel else ""}">'
                f'<div class="piwrap">{ico(icon_n,20,icol)}</div>'
                f'<div class="pt">{title}</div>'
                f'<div class="pd">{desc.replace(chr(10),"<br>")}</div>'
                f'{chk}</div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Select  {title}", key=f"p_{ptype}", type="primary" if sel else "secondary"):
                st.session_state.user_type = ptype
                st.rerun()

    if not st.session_state.user_type:
        st.markdown('<div class="binf">Select a profile above to continue.</div>', unsafe_allow_html=True)
        return

    # ── Location & context ─────────────────────────────────────────────────────
    utype = st.session_state.user_type
    st.markdown("<div class='stitle'>Location & context</div>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="tip">{ico("globe",13,"var(--brand)")} &nbsp;'
        f'Your country sets the electricity grid emission factor for every calculation — '
        f'selected once here, applied automatically.</div>',
        unsafe_allow_html=True,
    )

    country_names = list(COUNTRIES.keys())
    cur_idx = country_names.index(st.session_state.user_country) if st.session_state.user_country in country_names else 0
    YEARS = [2026, 2025, 2024, 2023, 2022, 2021]

    # Keep period mode valid when switching profile types
    period_allowed = ["annual", "monthly"] if utype == "company" else ["annual", "monthly", "daily"]
    if st.session_state.user_period not in period_allowed:
        st.session_state.user_period = "annual"

    # Separate widget state prevents stale value glitches when options change
    if "_period_mode_widget" not in st.session_state:
        st.session_state._period_mode_widget = st.session_state.user_period
    if st.session_state._period_mode_widget not in period_allowed:
        st.session_state._period_mode_widget = st.session_state.user_period

    if utype == "company":
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            chosen_country = st.selectbox("Country / region", country_names, index=cur_idx)
        with c2:
            sectors = ["Manufacturing","Services","Retail","Technology","Transport","Construction","Healthcare","Finance","Energy","Agriculture","Other"]
            si = sectors.index(st.session_state.user_sector) if st.session_state.user_sector in sectors else 1
            st.session_state.user_sector = st.selectbox("Sector", sectors, index=si)
        with c3:
            sizes = ["< 10","10-50","50-250","250-1000","1000+"]
            szi = sizes.index(st.session_state.user_size) if st.session_state.user_size in sizes else 1
            st.session_state.user_size = st.selectbox("Employees", sizes, index=szi)
        with c4:
            yi = YEARS.index(st.session_state.year) if st.session_state.year in YEARS else 1
            st.session_state.year = st.selectbox("Reporting year", YEARS, index=yi)

        objectives = ["Internal awareness","Regulatory reporting (CSRD / SEC)","Voluntary net zero","SBTi validation","Client / investor requirement"]
        oi = objectives.index(st.session_state.user_objective) if st.session_state.user_objective in objectives else 0
        st.session_state.user_objective = st.selectbox("Objective", objectives, index=oi)

        # Companies: annual or monthly only
        period_opts = {"annual": "Annual total (full year)", "monthly": "Monthly average"}
        selected_period = st.radio(
            "Data entry mode", period_allowed,
            format_func=lambda x: period_opts[x],
            index=period_allowed.index(st.session_state._period_mode_widget),
            key="_period_mode_widget",
            horizontal=True,
        )
        st.session_state.user_period = selected_period

    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            chosen_country = st.selectbox("Country of residence", country_names, index=cur_idx)
        with c2:
            objs = ["Personal awareness","Reduce my footprint","Benchmark / comparison","Academic / study"]
            oi = objs.index(st.session_state.user_objective) if st.session_state.user_objective in objs else 0
            st.session_state.user_objective = st.selectbox("Why are you measuring?", objs, index=oi)
        with c3:
            yi = YEARS.index(st.session_state.year) if st.session_state.year in YEARS else 1
            st.session_state.year = st.selectbox("Year", YEARS, index=yi)

        # Individuals/families: all three options
        period_opts_ind = {"annual": "Annual (full year)", "monthly": "Monthly average", "daily": "Daily average"}
        selected_period = st.radio(
            "Data entry mode", period_allowed,
            format_func=lambda x: period_opts_ind[x],
            index=period_allowed.index(st.session_state._period_mode_widget),
            key="_period_mode_widget",
            horizontal=True,
        )
        st.session_state.user_period = selected_period

    # Persist country
    st.session_state.user_country      = chosen_country
    st.session_state.user_country_code = COUNTRIES[chosen_country]
    cc_key = COUNTRIES[chosen_country]

    # Show grid intensity
    if cc_key in ELECTRICITY_FACTORS:
        gi = ELECTRICITY_FACTORS[cc_key]
        st.markdown(
            f'<div style="margin-top:8px;font-size:.76rem;color:var(--t2)">'
            f'{ico("zap",13,"var(--brand)")} &nbsp;Grid emission factor for <strong>{chosen_country}</strong>: '
            f'<span style="font-family:DM Mono;color:var(--brand);font-weight:500">{gi*1000:.0f} gCO₂/kWh</span>'
            f' &nbsp;(IEA 2023) — applied automatically to all electricity entries.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    if st.button("Continue to data entry  →", type="primary"):
        st.session_state.step = 1
        st.rerun()
