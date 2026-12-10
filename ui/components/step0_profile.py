"""
ui/components/step0_profile.py — Tailored profile onboarding for Company, Individual, and Family.
"""

from __future__ import annotations

import streamlit as st

from src.models.co2_calculator import (
    CO2Calculator,
    COUNTRY_PROFILES,
    ELECTRICITY_FACTORS,
    SECTOR_BENCHMARKS_TCO2E_PER_EMP,
)
from ui.utils.icons import ico
from ui.utils.session import COUNTRIES


def render() -> None:
    st.markdown(
        '<div class="anim-in" style="max-width:680px">'
        '<h2 style="font-size:1.25rem;font-weight:700;letter-spacing:-.02em;color:var(--t1);margin-bottom:4px">'
        "Choose your assessment profile</h2>"
        '<p style="font-size:.83rem;color:var(--t2);margin-bottom:16px">'
        "Each profile adapts the questions, international 2024–2025 emission factors, benchmarks, "
        "interface theme, and report to what actually matters for you.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # ── 3 Profile Cards ───────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3, gap="medium")
    cards = [
        (
            col1,
            "company",
            "building",
            "Company / Organization",
            "Full GHG Protocol Scope 1, 2 & 3 inventory, CSRD/ISO 14064-1 legal risk, carbon pricing exposure & SBTi roadmap.",
            "Executive · Technical",
        ),
        (
            col2,
            "individual",
            "person",
            "Individual",
            "Beginner-friendly quick estimate or advanced meter mode. Clear verdict plus savings & lifestyle perks first.",
            "Simple · Benefit-First",
        ),
        (
            col3,
            "family",
            "family",
            "Family / Household",
            "Tailored to adults + children's age brackets (0–5, 6–12, 13–17) with household budget savings & kids' health gains.",
            "Family-Friendly · Age-Weighted",
        ),
    ]
    for col, ptype, icon_n, title, desc, tag in cards:
        with col:
            sel = st.session_state.user_type == ptype
            icol = "white" if sel else "var(--brand)"
            chk = f'<div class="pck">{ico("check", 12, "var(--brand)")} Active profile</div>' if sel else ""
            st.markdown(
                f'<div class="pc {"sel" if sel else ""}">'
                f'<div class="piwrap">{ico(icon_n, 20, icol)}</div>'
                f'<div class="pt">{title}</div>'
                f'<div class="pd">{desc}</div>'
                f'<span class="ptag">{tag}</span>'
                f"{chk}</div>",
                unsafe_allow_html=True,
            )
            if st.button(
                f"Select {title.split(' ')[0]}",
                key=f"p_{ptype}",
                type="primary" if sel else "secondary",
                use_container_width=True,
            ):
                if st.session_state.user_type != ptype:
                    st.session_state.user_type = ptype
                    st.session_state.sources = []
                    st.session_state.report = None
                    st.session_state.ai_report = None
                    if ptype == "company" and st.session_state.company in ("My Organisation", "My Household"):
                        st.session_state.company = "Acme Corp"
                    elif ptype == "individual" and st.session_state.company in ("My Organisation", "Acme Corp", "My Household"):
                        st.session_state.company = "Personal Profile"
                    elif ptype == "family" and st.session_state.company in ("My Organisation", "Acme Corp", "Personal Profile"):
                        st.session_state.company = "My Household"
                st.rerun()

    if not st.session_state.user_type:
        st.markdown(
            '<div class="binf">Select a profile above to configure your tailored workspace.</div>',
            unsafe_allow_html=True,
        )
        return

    utype = st.session_state.user_type
    country_names = list(COUNTRIES.keys())
    cur_idx = country_names.index(st.session_state.user_country) if st.session_state.user_country in country_names else 0
    years = [2026, 2025, 2024, 2023]

    # ── COMPANY CONFIGURATION ─────────────────────────────────────────────────
    if utype == "company":
        st.markdown("<div class='stitle'>Corporate Boundary & Compliance Setup</div>", unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            chosen_country = st.selectbox("Headquarters / grid country", country_names, index=cur_idx)
        with c2:
            sectors = list(SECTOR_BENCHMARKS_TCO2E_PER_EMP.keys())
            si = sectors.index(st.session_state.user_sector) if st.session_state.user_sector in sectors else 0
            st.session_state.user_sector = st.selectbox("Industry sector", sectors, index=si)
        with c3:
            st.session_state.employees_count = st.number_input(
                "Full-time employees (FTE)",
                min_value=1,
                max_value=500_000,
                value=int(st.session_state.employees_count),
                step=5,
                help="Used for tCO₂e/employee intensity, sector peer benchmark, and CSRD threshold check.",
            )
        with c4:
            st.session_state.revenue_musd = st.number_input(
                "Annual revenue ($M USD)",
                min_value=0.1,
                max_value=500_000.0,
                value=float(st.session_state.revenue_musd),
                step=1.0,
                help="Used for carbon intensity (tCO₂e/$M) and CSRD / SEC applicability.",
            )

        r1, r2, r3 = st.columns(3)
        with r1:
            yi = years.index(st.session_state.year) if st.session_state.year in years else 1
            st.session_state.year = st.selectbox("Reporting fiscal year", years, index=yi)
        with r2:
            cons_opts = ["Operational control", "Financial control", "Equity share"]
            ci = cons_opts.index(st.session_state.consolidation) if st.session_state.consolidation in cons_opts else 0
            st.session_state.consolidation = st.selectbox(
                "GHG consolidation approach",
                cons_opts,
                index=ci,
                help="GHG Protocol Chapter 3 organizational boundary.",
            )
        with r3:
            fw_opts = [
                "GHG Protocol + CSRD (ESRS E1)",
                "ISO 14064-1 Verification",
                "SBTi Net-Zero / 1.5°C",
                "SEC Climate Disclosure",
                "Voluntary ESG / CDP",
            ]
            fi = fw_opts.index(st.session_state.framework) if st.session_state.framework in fw_opts else 0
            st.session_state.framework = st.selectbox("Primary legal / reporting framework", fw_opts, index=fi)

        period_opts = {"annual": "Annual totals (full fiscal year)", "monthly": "Monthly averages (×12)"}
        cur_p = st.session_state.user_period if st.session_state.user_period in period_opts else "annual"
        st.session_state.user_period = st.radio(
            "Activity data period",
            list(period_opts.keys()),
            format_func=lambda x: period_opts[x],
            index=list(period_opts.keys()).index(cur_p),
            horizontal=True,
        )

    # ── INDIVIDUAL CONFIGURATION ──────────────────────────────────────────────
    elif utype == "individual":
        st.markdown("<div class='stitle'>Quick Personal Setup</div>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            chosen_country = st.selectbox("Where do you live?", country_names, index=cur_idx)
        with c2:
            yi = years.index(st.session_state.year) if st.session_state.year in years else 1
            st.session_state.year = st.selectbox("Year", years, index=yi)
        with c3:
            goals = ["Save money & cut bills", "Know if my footprint is good or bad", "Live healthier & lower impact"]
            gi = goals.index(st.session_state.user_objective) if st.session_state.user_objective in goals else 0
            st.session_state.user_objective = st.selectbox("What matters most to you?", goals, index=gi)

        mode_choice = st.radio(
            "How would you like to enter your data?",
            ["general", "advanced"],
            format_func=lambda m: (
                "Quick & Easy (General questions — takes 60 seconds)"
                if m == "general"
                else "Advanced (I know my exact kWh, fuel litres, or have bills to upload)"
            ),
            index=1 if st.session_state.ind_advanced else 0,
            horizontal=True,
        )
        st.session_state.ind_advanced = mode_choice == "advanced"
        st.session_state.user_period = "annual"

    # ── FAMILY CONFIGURATION ──────────────────────────────────────────────────
    else:
        st.markdown("<div class='stitle'>Your Household & Children Setup</div>", unsafe_allow_html=True)
        st.markdown(
            f'<div class="tip">{ico("heart", 13, "var(--brand)")} &nbsp;'
            "Every family member has different needs — a toddler, a school-age child, and a teenager use very "
            "different energy, food, and transport. Tell us who lives at home so your estimate and family budget are accurate.</div>",
            unsafe_allow_html=True,
        )

        f1, f2, f3 = st.columns(3)
        with f1:
            chosen_country = st.selectbox("Country where your family lives", country_names, index=cur_idx)
        with f2:
            yi = years.index(st.session_state.year) if st.session_state.year in years else 1
            st.session_state.year = st.selectbox("Year", years, index=yi)
        with f3:
            st.session_state.fam_home_sqm = st.number_input(
                "Home size (m²)",
                min_value=20,
                max_value=800,
                value=int(st.session_state.fam_home_sqm),
                step=10,
                help="Used to accurately estimate home heating & electricity if you don't have exact bills handy.",
            )

        st.markdown(
            '<div style="font-size:.8rem;font-weight:600;color:var(--t1);margin:10px 0 4px">'
            "Household members & children's age brackets</div>",
            unsafe_allow_html=True,
        )
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.session_state.fam_adults = st.number_input("Adults (18+)", min_value=1, max_value=10, value=int(st.session_state.fam_adults))
        with m2:
            st.session_state.fam_teens_13_17 = st.number_input("Teens (13–17 yrs)", min_value=0, max_value=10, value=int(st.session_state.fam_teens_13_17))
        with m3:
            st.session_state.fam_children_6_12 = st.number_input("Children (6–12 yrs)", min_value=0, max_value=10, value=int(st.session_state.fam_children_6_12))
        with m4:
            st.session_state.fam_toddlers_0_5 = st.number_input("Toddlers (0–5 yrs)", min_value=0, max_value=10, value=int(st.session_state.fam_toddlers_0_5))

        heat_map = {
            "heat_pump": "Electric Heat Pump (most efficient)",
            "natural_gas": "Natural Gas Boiler",
            "electricity": "Electric Radiators / Baseboard",
            "heating_oil": "Heating Oil Boiler",
            "wood_pellets": "Wood Pellets / Biomass",
        }
        cur_h = st.session_state.fam_heating if st.session_state.fam_heating in heat_map else "natural_gas"
        st.session_state.fam_heating = st.selectbox(
            "Main home heating system",
            list(heat_map.keys()),
            format_func=lambda k: heat_map[k],
            index=list(heat_map.keys()).index(cur_h),
        )
        st.session_state.user_period = "annual"

        fam = CO2Calculator.family_adult_equivalents(
            adults=st.session_state.fam_adults,
            teens_13_17=st.session_state.fam_teens_13_17,
            children_6_12=st.session_state.fam_children_6_12,
            toddlers_0_5=st.session_state.fam_toddlers_0_5,
        )
        st.markdown(
            f'<div class="ctxbar">'
            f'<span class="ctxi">{ico("family", 13, "var(--brand)")} <strong>{fam["headcount"]}</strong> family members</span>'
            f'<span class="ctxi">{ico("sliders", 13, "var(--brand)")} Age-weighted scale: <strong>{fam["adult_equivalents"]} adult-eq</strong></span>'
            f'<span class="ctxi">{ico("target", 13, "var(--brand)")} Age-adjusted Paris 1.5°C family budget: <strong>{fam["paris_budget_kg"]/1000:.2f} tCO₂e/yr</strong></span>'
            f"</div>",
            unsafe_allow_html=True,
        )

    # ── Persist country & show live 2024–2025 international factor strip ──────
    st.session_state.user_country = chosen_country
    st.session_state.user_country_code = COUNTRIES[chosen_country]
    cc_key = COUNTRIES[chosen_country]
    gi = ELECTRICITY_FACTORS.get(cc_key, ELECTRICITY_FACTORS["WORLD"])
    cmeta = COUNTRY_PROFILES.get(cc_key, COUNTRY_PROFILES["WORLD"])

    st.markdown(
        f'<div style="margin-top:8px;font-size:.77rem;color:var(--t2)">'
        f'{ico("zap", 13, "var(--brand)")} &nbsp;<strong>{chosen_country}</strong> (2024–2025 data): '
        f'<span style="font-family:DM Mono;color:var(--brand);font-weight:600">{gi * 1000:.0f} gCO₂e/kWh</span> grid intensity (Ember/IEA) '
        f'&nbsp;·&nbsp; National average: <strong>{cmeta["per_capita_tco2e"]:.1f} tCO₂e/person/yr</strong> (Global Carbon Project 2024)'
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    cta = {
        "company": "Continue to GHG Inventory →",
        "individual": "Continue to My Habits →",
        "family": "Continue to Family Consumption →",
    }[utype]
    if st.button(cta, type="primary"):
        st.session_state.step = 1
        st.rerun()
