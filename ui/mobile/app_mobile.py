"""
ui/mobile/app_mobile.py — Dedicated Mobile-First CarbonOS Application.

Completely separate page architecture built specifically for 375–480px phones:
  - Single-column thumb-friendly layout with 48px touch targets
  - Pinned 4-tab bottom navigation dock (Home · Log · Report · Coach)
  - SVG circular score gauge, 2x2 Bento KPIs, compact progress bars, and chat-style AI Coach
  - Zero wide tables, zero multi-column cramping, full state sync with Desktop view
"""

from __future__ import annotations

import json

import plotly.graph_objects as go
import streamlit as st

from src.models.co2_calculator import (
    AGE_BRACKET_WEIGHTS,
    CO2Calculator,
    COUNTRY_PROFILES,
    DIET_FACTORS_KG_PER_YEAR,
    ELECTRICITY_FACTORS,
    FlightClass,
    FuelType,
    LIFESTYLE_GOODS_KG_PER_YEAR,
    REFRIGERANT_GWP100,
    SBTI_ANNUAL_REDUCTION_PCT,
    SECTOR_BENCHMARKS_TCO2E_PER_EMP,
    SPEND_EEIO_FACTORS,
)
from ui.mobile.theme_mobile import inject_mobile_css
from ui.utils.ai_prompt import ask_advisor_followup, run_ai
from ui.utils.backend_api import calculate_report
from ui.utils.helpers import (
    LCLR,
    LLBL,
    add_src,
    add_src_flight,
    fmt,
    profile_climate_ctx,
    safe_name,
)
from ui.utils.icons import ico
from ui.utils.session import COUNTRIES, get_calc, get_profile_context
from ui.utils.validators import parse_csv, parse_excel, parse_pdf


def _svg_ring(pct: float, label: str) -> str:
    """Crisp circular SVG progress ring for mobile hero cards."""
    clamped = max(4.0, min(100.0, float(pct)))
    r = 34
    circ = 2 * 3.14159 * r
    offset = circ * (1.0 - clamped / 100.0)
    return (
        f'<svg aria-label="{label}" width="84" height="84" viewBox="0 0 84 84" style="flex-shrink:0">'
        f'<circle cx="42" cy="42" r="{r}" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="8"/>'
        f'<circle cx="42" cy="42" r="{r}" fill="none" stroke="#FFFFFF" stroke-width="8" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{offset:.1f}" '
        f'transform="rotate(-90 42 42)"/>'
        f'<text x="42" y="46" text-anchor="middle" fill="#FFFFFF" '
        f'font-family="DM Mono, monospace" font-size="14" font-weight="600">{label}</text>'
        f"</svg>"
    )


def _generate_mobile_report(profile: dict) -> bool:
    """Compute report via backend API (or local fallback) and prepare tailored advisor."""
    if not st.session_state.sources:
        return False
    with st.spinner("Calculating 2024–2025 footprint…"):
        res = calculate_report(st.session_state.sources, profile["company"], profile["year"])
        st.session_state.report = res["report"]
        st.session_state.backend_debug = res["debug"]
    with st.spinner("Preparing advisor…"):
        narrative, src_lbl = run_ai(st.session_state.report, profile)
        st.session_state.ai_report = narrative
        st.session_state.ai_source = src_lbl
    return True


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1: HOME (Profile Selector, Live Score Ring, Country & Boundary Sheet)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_tab_home(profile: dict) -> None:
    utype = st.session_state.get("user_type") or "individual"
    st.session_state.user_type = utype
    total_kg = sum(float(s["value_kgco2e"]) for s in st.session_state.sources)
    ctx = profile_climate_ctx(total_kg, profile) if total_kg > 0 else None

    # Hero with live circular ring
    if total_kg > 0 and ctx:
        ring_val = f"{total_kg / 1000:.1f}t" if total_kg >= 1000 else f"{total_kg:.0f}kg"
        ring_svg = _svg_ring(ctx["gauge_pct"], ring_val)
        hero_sub = LLBL[ctx["level"]]
        hero_desc = ctx["msg"]
    else:
        ring_svg = _svg_ring(12.0, "Start")
        hero_sub = f"{utype.capitalize()} mode · 2024–2025 data"
        hero_desc = "Pick your profile below, log your key habits in 60 seconds, and get your tailored plan."

    st.markdown(
        f'<div class="m-hero m-anim">'
        f'<div class="m-hero-kicker">{hero_sub}</div>'
        f'<div class="m-ring-row">{ring_svg}'
        f'<div class="m-ring-meta">'
        f'<div class="m-ring-big">{fmt(total_kg) if total_kg > 0 else "CarbonOS"}</div>'
        f'<div class="m-ring-sub">{hero_desc}</div>'
        f"</div></div></div>",
        unsafe_allow_html=True,
    )

    # 1-Tap Profile Picker (Vertical Thumb Cards)
    st.markdown('<div class="m-sec">Choose Your Mode</div>', unsafe_allow_html=True)
    modes = [
        ("individual", "person", "Individual", "Quick 60s estimate or exact bills · Savings & personal perks first"),
        ("family", "family", "Family / Household", "Age-weighted for adults, teens, kids & toddlers · Family budget & health"),
        ("company", "building", "Company / ESG", "GHG Scope 1–2–3 · CSRD/ISO legal risk & carbon price exposure"),
    ]
    for key, icon_n, title, desc in modes:
        sel = utype == key
        st.markdown(
            f'<div class="m-card {"m-card-sel" if sel else ""}" style="margin-bottom:6px">'
            f'<div class="m-ctitle">{ico(icon_n, 16, "var(--m-pri)")} {title}'
            f'{" <span class=m-chip style=margin-left:auto>Active</span>" if sel else ""}</div>'
            f'<div class="m-cdesc">{desc}</div></div>',
            unsafe_allow_html=True,
        )
        if not sel:
            if st.button(f"Switch to {title}", key=f"m_pick_{key}", type="secondary", use_container_width=True):
                st.session_state.user_type = key
                st.session_state.sources = []
                st.session_state.report = None
                st.session_state.ai_report = None
                st.rerun()

    # Profile Settings Sheet (Country + Profile-specific details)
    st.markdown('<div class="m-sec">Your Setup</div>', unsafe_allow_html=True)
    with st.container():
        st.session_state.company = st.text_input(
            "Name / Household / Organization",
            value=st.session_state.company,
            key="m_org_name",
        )
        c_names = list(COUNTRIES.keys())
        c_idx = c_names.index(st.session_state.user_country) if st.session_state.user_country in c_names else 0
        chosen_c = st.selectbox("Country (2024–2025 grid factor)", c_names, index=c_idx, key="m_country")
        st.session_state.user_country = chosen_c
        st.session_state.user_country_code = COUNTRIES[chosen_c]
        cc_key = COUNTRIES[chosen_c]
        gi = ELECTRICITY_FACTORS.get(cc_key, 0.445)
        cmeta = COUNTRY_PROFILES.get(cc_key, COUNTRY_PROFILES["WORLD"])
        st.markdown(
            f'<div class="m-chips" style="margin-bottom:10px">'
            f'<span class="m-chip">{ico("zap", 12, "var(--m-pri)")} {gi*1000:.0f} gCO₂e/kWh</span>'
            f'<span class="m-chip">{chosen_c} avg: {cmeta["per_capita_tco2e"]:.1f} t/person</span>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if utype == "company":
            sectors = list(SECTOR_BENCHMARKS_TCO2E_PER_EMP.keys())
            si = sectors.index(st.session_state.user_sector) if st.session_state.user_sector in sectors else 0
            st.session_state.user_sector = st.selectbox("Industry sector", sectors, index=si, key="m_sector")
            c1, c2 = st.columns(2)
            with c1:
                st.session_state.employees_count = st.number_input(
                    "Employees (FTE)", 1, 500_000, int(st.session_state.employees_count), step=5, key="m_fte"
                )
            with c2:
                st.session_state.revenue_musd = st.number_input(
                    "Revenue ($M)", 0.1, 500_000.0, float(st.session_state.revenue_musd), step=1.0, key="m_rev"
                )
        elif utype == "family":
            st.markdown('<div style="font-size:.8rem;font-weight:700;margin:6px 0 4px">Household members & kids\' ages</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                st.session_state.fam_adults = st.number_input("Adults (18+)", 1, 10, int(st.session_state.fam_adults), key="m_fa")
                st.session_state.fam_children_6_12 = st.number_input("Kids (6–12 yrs)", 0, 10, int(st.session_state.fam_children_6_12), key="m_fc")
            with c2:
                st.session_state.fam_teens_13_17 = st.number_input("Teens (13–17 yrs)", 0, 10, int(st.session_state.fam_teens_13_17), key="m_ft")
                st.session_state.fam_toddlers_0_5 = st.number_input("Toddlers (0–5 yrs)", 0, 10, int(st.session_state.fam_toddlers_0_5), key="m_fd")
            st.session_state.fam_home_sqm = st.slider("Home size (m²)", 30, 400, int(st.session_state.fam_home_sqm), step=10, key="m_sqm")
            fam = CO2Calculator.family_adult_equivalents(
                st.session_state.fam_adults,
                st.session_state.fam_teens_13_17,
                st.session_state.fam_children_6_12,
                st.session_state.fam_toddlers_0_5,
            )
            st.markdown(
                f'<div class="m-card m-card-pri"><div class="m-cdesc">'
                f'<strong>{fam["headcount"]} members</strong> ({fam["adult_equivalents"]} age-weighted adult-eq) · '
                f'Family 1.5°C target: <strong>{fam["paris_budget_kg"]/1000:.2f} tCO₂e/yr</strong></div></div>',
                unsafe_allow_html=True,
            )

    if st.button("Start Logging Data →", type="primary", use_container_width=True, key="m_go_log"):
        st.session_state.mobile_tab = "log"
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2: LOG (One-Handed Single-Column Quick Capture)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_tab_log(calc: CO2Calculator, profile: dict) -> None:
    utype = profile["user_type"]
    cc_key = profile["country_code"]
    cname = profile["country_name"]
    total = sum(float(s["value_kgco2e"]) for s in st.session_state.sources)
    n = len(st.session_state.sources)

    # Compact live counter strip
    st.markdown(
        f'<div class="m-live-strip m-anim">'
        f'<div><div class="m-tlbl">Logged ({n} items)</div>'
        f'<div class="m-tval" style="color:var(--m-pri);margin-top:1px">{fmt(total)}</div></div>'
        f'<span class="m-pill">{cname}</span></div>',
        unsafe_allow_html=True,
    )

    # Profile-tailored 1-column mobile capture
    if utype == "individual":
        adv = st.toggle("Advanced mode (exact kWh / litres / bills)", value=bool(st.session_state.ind_advanced), key="m_ind_adv")
        st.session_state.ind_advanced = adv
        if not adv:
            home_opts = {"Studio (~1,500 kWh/yr)": (1500.0, 400.0), "Apartment (~2,800 kWh/yr)": (2800.0, 750.0), "House (~4,800 kWh/yr)": (4800.0, 1400.0)}
            h_lbl = st.selectbox("Home type", list(home_opts.keys()), index=1, key="m_ih")
            green = st.checkbox("100% green electricity tariff", value=False, key="m_ig")
            diet_k = st.selectbox("Weekly diet", list(DIET_FACTORS_KG_PER_YEAR.keys()), index=4, format_func=lambda k: DIET_FACTORS_KG_PER_YEAR[k]["label"], key="m_id")
            comm_map = {"Walk / Bike": None, "Public transit": "metro", "Electric car": "car_electric", "Hybrid car": "car_hybrid", "Petrol/Diesel car": "car_petrol_medium", "Motorcycle": "motorcycle"}
            c_lbl = st.selectbox("Daily transport", list(comm_map.keys()), index=1, key="m_ic")
            dkm = st.slider("Daily distance (km/day)", 0, 100, 18, disabled=(comm_map[c_lbl] is None), key="m_ikm")
            fls = st.number_input("Return flights per year", 0, 20, 1, key="m_ifl")
            shop_k = st.selectbox("Shopping & goods", list(LIFESTYLE_GOODS_KG_PER_YEAR.keys()), index=1, format_func=lambda k: LIFESTYLE_GOODS_KG_PER_YEAR[k]["label"], key="m_is")
            if st.button("Calculate & View My Plan →", type="primary", use_container_width=True, key="m_ind_go"):
                kwh_e, gas_e = home_opts[h_lbl]
                items = [
                    calc.electricity_consumption(kwh_e, cc_key, "market_based" if green else "location_based", 100.0 if green else 0.0).to_dict(),
                    calc.fuel_combustion(FuelType.NATURAL_GAS, gas_e).to_dict(),
                    calc.diet(diet_k, 1.0).to_dict(),
                    calc.lifestyle_goods(shop_k, 1.0).to_dict(),
                    calc.waste(320.0, "mixed").to_dict(),
                ]
                items[1]["category"] = "Home heating"
                if comm_map[c_lbl] and dkm > 0:
                    v = calc.vehicle_km(comm_map[c_lbl], dkm * 300.0, 1).to_dict()
                    v["category"] = f"Daily travel ({c_lbl})"
                    items.append(v)
                if fls > 0:
                    items.append(calc.flight(1500.0, 1, FlightClass.ECONOMY, trips_per_year=int(fls) * 2).to_dict())
                st.session_state.sources = items
                _generate_mobile_report(profile)
                st.session_state.mobile_tab = "report"
                st.rerun()
        else:
            with st.expander("Add exact Electricity / Fuel / Car / Flight", expanded=True):
                cat = st.selectbox("Item type", ["Electricity (kWh)", "Fuel (L/m³)", "Driving / Transit (km)", "Flight"], key="m_ia_cat")
                if cat == "Electricity (kWh)":
                    kwh = st.number_input("Annual kWh", 0.0, value=3000.0, step=100.0, key="m_ia_kwh")
                    ren = st.slider("Green tariff %", 0, 100, 0, key="m_ia_ren")
                    if st.button("Add Electricity", use_container_width=True, key="m_ia_ek", disabled=kwh <= 0):
                        if add_src(calc.electricity_consumption(kwh, cc_key, "market_based" if ren else "location_based", float(ren)), annualize=False):
                            st.rerun()
                elif cat == "Fuel (L/m³)":
                    ft = st.selectbox("Fuel", ["natural_gas", "petrol", "diesel", "heating_oil"], key="m_ia_ft")
                    qty = st.number_input("Annual quantity", 0.0, value=500.0, step=25.0, key="m_ia_fq")
                    if st.button("Add Fuel", use_container_width=True, key="m_ia_fk", disabled=qty <= 0):
                        if add_src(calc.fuel_combustion(FuelType(ft), qty), annualize=False):
                            st.rerun()
                elif cat == "Driving / Transit (km)":
                    vt = st.selectbox("Mode", ["car_petrol_medium", "car_diesel_medium", "car_electric", "motorcycle", "bus", "metro", "train_intercity"], key="m_ia_vt")
                    km = st.number_input("Annual km", 0.0, value=6000.0, step=200.0, key="m_ia_vkm")
                    if st.button("Add Travel", use_container_width=True, key="m_ia_vk", disabled=km <= 0):
                        if add_src(calc.vehicle_km(vt, km, 1), annualize=False):
                            st.rerun()
                else:
                    fkm = st.number_input("One-way km", 0.0, value=1500.0, step=100.0, key="m_ia_fkm")
                    ftr = st.number_input("One-way flights/yr", 1, value=2, key="m_ia_ftr")
                    if st.button("Add Flights", use_container_width=True, key="m_ia_flk", disabled=fkm <= 0):
                        if add_src_flight(calc.flight(fkm, 1, FlightClass.ECONOMY, trips_per_year=int(ftr)), int(ftr)):
                            st.rerun()

    elif utype == "family":
        fam = CO2Calculator.family_adult_equivalents(profile["adults"], profile["teens_13_17"], profile["children_6_12"], profile["toddlers_0_5"])
        sqm = profile["home_sqm"]
        est_elec = round(1400 + fam["adult_equivalents"] * 950 + sqm * 12, -1)
        elec_kwh = st.number_input("Household electricity (kWh/yr)", 0.0, value=float(est_elec), step=200.0, key="m_fe")
        green_h = st.checkbox("Green electricity plan", value=False, key="m_fg")
        heat_sel = st.selectbox("Home heating", ["natural_gas", "heat_pump", "electricity", "heating_oil", "wood_pellets"], key="m_fh")
        st.session_state.fam_heating = heat_sel
        fdiet = st.selectbox("Family meals", list(DIET_FACTORS_KG_PER_YEAR.keys()), index=4, format_func=lambda k: DIET_FACTORS_KG_PER_YEAR[k]["label"], key="m_fdiet")
        fcar = st.selectbox("Family car", ["car_petrol_medium", "car_diesel_medium", "car_hybrid", "car_electric", "none"], key="m_fcar")
        fckm = st.slider("Family car km / year", 0, 40_000, 14_000, step=500, disabled=(fcar == "none"), key="m_fckm")
        ffl = st.number_input("Family holiday return flights / yr", 0, 8, 1, key="m_ffl")
        frec = st.checkbox("Regular recycling & composting", value=True, key="m_frec")
        if st.button("Build Family Report →", type="primary", use_container_width=True, key="m_fam_go"):
            est_heat_kwh = sqm * 95 * (0.45 if heat_sel == "heat_pump" else 1.0)
            items = [
                calc.electricity_consumption(elec_kwh, cc_key, "market_based" if green_h else "location_based", 100.0 if green_h else 0.0).to_dict(),
                calc.diet(fdiet, fam["food_equivalents"]).to_dict(),
                calc.lifestyle_goods("moderate", fam["adult_equivalents"]).to_dict(),
                calc.waste(fam["headcount"] * (210.0 if frec else 360.0), "recycled" if frec else "mixed").to_dict(),
            ]
            items[0]["category"] = f"Home electricity ({elec_kwh:,.0f} kWh)"
            if heat_sel in ("heat_pump", "electricity"):
                ht = calc.electricity_consumption(est_heat_kwh, cc_key, "market_based" if green_h else "location_based", 100.0 if green_h else 0.0).to_dict()
            elif heat_sel == "heating_oil":
                ht = calc.fuel_combustion(FuelType.HEATING_OIL, est_heat_kwh / 10.0).to_dict()
            elif heat_sel == "wood_pellets":
                ht = calc.fuel_combustion(FuelType.WOOD_PELLETS, est_heat_kwh / 4.8).to_dict()
            else:
                ht = calc.fuel_combustion(FuelType.NATURAL_GAS, est_heat_kwh / 10.5).to_dict()
            ht["category"] = f"Home heating ({heat_sel.replace('_', ' ')})"
            items.append(ht)
            if fcar != "none" and fckm > 0:
                vc = calc.vehicle_km(fcar, float(fckm), 1).to_dict()
                vc["category"] = f"Family car & school runs ({fckm:,} km)"
                items.append(vc)
            if ffl > 0:
                pax = max(fam["counts"]["adult"], fam["headcount"] - profile["toddlers_0_5"])
                fl = calc.flight(1500.0, pax, FlightClass.ECONOMY, trips_per_year=int(ffl) * 2).to_dict()
                fl["category"] = f"Family holidays ({pax} seats × {ffl} trip)"
                items.append(fl)
            st.session_state.sources = items
            _generate_mobile_report(profile)
            st.session_state.mobile_tab = "report"
            st.rerun()

    else:
        # Company Mobile Accordions (clean 1-column progressive disclosure)
        with st.expander("Scope 1 · Fuels & HVAC Refrigerants", expanded=True):
            ft = st.selectbox("Fuel", ["diesel", "natural_gas", "petrol", "heating_oil"], key="m_cft")
            fq = st.number_input("Annual quantity (L / m³)", 0.0, value=2000.0, step=100.0, key="m_cfq")
            if st.button("Add Scope 1 Fuel", use_container_width=True, key="m_caf", disabled=fq <= 0):
                if add_src(calc.fuel_combustion(FuelType(ft), fq), annualize=False):
                    st.rerun()
            ref = st.selectbox("Refrigerant leak", list(REFRIGERANT_GWP100.keys()), key="m_cref")
            rkg = st.number_input("kg leaked / yr", 0.0, value=0.0, step=0.5, key="m_crkg")
            if st.button("Add Refrigerant", type="secondary", use_container_width=True, key="m_car", disabled=rkg <= 0):
                if add_src(calc.refrigerant_leakage(ref, rkg), annualize=False):
                    st.rerun()

        with st.expander("Scope 2 · Electricity (Location / Market)", expanded=False):
            kwh = st.number_input("Annual kWh", 0.0, value=50_000.0, step=1000.0, key="m_ckwh")
            ren = st.slider("Certified renewable PPA/REC (%)", 0, 100, 0, key="m_cren")
            if st.button("Add Scope 2 Electricity", use_container_width=True, key="m_cae", disabled=kwh <= 0):
                if add_src(calc.electricity_consumption(kwh, cc_key, "market_based" if ren else "location_based", float(ren)), annualize=False):
                    st.rerun()

        with st.expander("Scope 3 · Flights, Procurement & Commute", expanded=False):
            sp_cat = st.selectbox("Procurement spend (USEEIO)", list(SPEND_EEIO_FACTORS.keys()), format_func=lambda k: SPEND_EEIO_FACTORS[k]["label"], key="m_cspc")
            sp_amt = st.number_input("Annual spend ($ USD)", 0.0, value=100_000.0, step=5000.0, key="m_cspa")
            if st.button("Add Scope 3 Spend", use_container_width=True, key="m_casp", disabled=sp_amt <= 0):
                if add_src(calc.purchased_goods_spend(sp_cat, sp_amt), annualize=False):
                    st.rerun()
            fl_km = st.number_input("Flight one-way km", 0.0, value=1500.0, step=100.0, key="m_cflk")
            fl_tr = st.number_input("Total one-way legs / yr", 1, value=10, key="m_cflt")
            if st.button("Add Business Flights", type="secondary", use_container_width=True, key="m_cafl", disabled=fl_km <= 0):
                if add_src_flight(calc.flight(fl_km, 1, FlightClass.ECONOMY, trips_per_year=int(fl_tr)), int(fl_tr)):
                    st.rerun()

    # Mobile File Upload (all profiles)
    with st.expander("Upload Bill / CSV / Excel / PDF", expanded=False):
        up = st.file_uploader("Choose file", type=["csv", "xlsx", "xls", "pdf"], key="m_file_up")
        if up:
            fb, nm = up.getvalue(), up.name.lower()
            res = parse_pdf(fb, cc_key) if nm.endswith(".pdf") else (parse_excel(fb, nm, cc_key) if nm.endswith((".xlsx", ".xls")) else parse_csv(fb, nm, cc_key))
            if res.get("error"):
                st.error(res["error"])
            else:
                st.success(f"Found {len(res['entries'])} entries ({fmt(res['stats']['total_kgco2e'])})")
                if st.button("Import All Entries", type="primary", use_container_width=True, key="m_imp_go"):
                    st.session_state.sources.extend(res["entries"])
                    st.session_state.report = None
                    st.rerun()

    # Logged items list with 48px remove action + Generate CTA
    if st.session_state.sources:
        st.markdown('<div class="m-sec">Logged Sources</div>', unsafe_allow_html=True)
        for i, src in enumerate(st.session_state.sources[:10]):
            c1, c2 = st.columns([4.2, 1])
            with c1:
                st.markdown(
                    f'<div class="m-card" style="padding:10px 12px;margin-bottom:4px">'
                    f'<div class="m-bar-top" style="margin:0">'
                    f'<span class="m-bar-lbl">{src["category"][:32]}</span>'
                    f'<span class="m-bar-val">{fmt(src["value_kgco2e"])}</span></div></div>',
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("✕", key=f"m_del_{i}", type="secondary", use_container_width=True):
                    st.session_state.sources.pop(i)
                    st.session_state.report = None
                    st.rerun()

        if st.button("Generate Full Report →", type="primary", use_container_width=True, key="m_gen_rep"):
            _generate_mobile_report(profile)
            st.session_state.mobile_tab = "report"
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3: REPORT (Mobile-Native Visual Story Cards)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_tab_report(profile: dict) -> None:
    if not st.session_state.report:
        if st.session_state.sources:
            _generate_mobile_report(profile)
        else:
            st.markdown(
                f'<div class="m-card m-anim" style="text-align:center;padding:28px 16px">'
                f'{ico("bar-chart", 28, "var(--m-pri)")}'
                f'<div class="m-ctitle" style="justify-content:center;margin-top:8px">No report yet</div>'
                f'<div class="m-cdesc">Log your habits or company data first to see your tailored mobile report.</div></div>',
                unsafe_allow_html=True,
            )
            if st.button("Go to Log Tab →", type="primary", use_container_width=True, key="m_rep_log"):
                st.session_state.mobile_tab = "log"
                st.rerun()
            return

    r = st.session_state.report
    utype = profile["user_type"]
    total_kg = r["total_kgco2e"]
    total_t = r["total_tco2e"]
    emissions = sorted(r["emissions"], key=lambda e: e["value_kgco2e"], reverse=True)
    ctx = profile_climate_ctx(total_kg, profile)
    color = LCLR[ctx["level"]]

    # Mobile Hero with Score Ring
    ring_svg = _svg_ring(ctx["gauge_pct"], f"{total_t:.1f}t")
    st.markdown(
        f'<div class="m-hero m-anim">'
        f'<div class="m-hero-kicker">{LLBL[ctx["level"]]} · {profile["country_name"]} · {r["reporting_year"]}</div>'
        f'<div class="m-ring-row">{ring_svg}'
        f'<div class="m-ring-meta">'
        f'<div class="m-ring-big">{total_t:.2f} tCO₂e</div>'
        f'<div class="m-ring-sub">{ctx["msg"]}</div>'
        f"</div></div></div>",
        unsafe_allow_html=True,
    )

    # Profile-Specific 2x2 Bento + Mobile-Native Charts & Cards
    if utype == "company":
        corp = ctx["corp"]
        st.markdown(
            f'<div class="m-bento">'
            f'<div class="m-tile"><div class="m-tlbl">Intensity</div><div class="m-tval">{corp["tco2e_per_employee"]:.1f} t/FTE</div><div class="m-tsub">{corp["vs_sector_pct"]:.0f}% of {profile["sector"]}</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">Revenue</div><div class="m-tval">{corp["tco2e_per_musd"]:.1f} t/$M</div><div class="m-tsub">{profile["employees_count"]} FTE</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">EU ETS Risk</div><div class="m-tval" style="color:#B91C1C">${corp["ets_exposure_usd"]:,.0f}</div><div class="m-tsub">2030: ${corp["shadow_2030_exposure_usd"]:,.0f}</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">SBTi Next Yr</div><div class="m-tval" style="color:#0F4C3A">{corp["sbti_next_year_tco2e"]:.1f} t</div><div class="m-tsub">−4.2% / year</div></div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        # Compact mobile SBTi trajectory sparkline
        yrs = list(range(r["reporting_year"], r["reporting_year"] + 6))
        bau = [round(total_t * (1.02 ** i), 2) for i in range(6)]
        sbti = [round(total_t * ((1 - SBTI_ANNUAL_REDUCTION_PCT / 100) ** i), 2) for i in range(6)]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=yrs, y=bau, name="BAU", line=dict(color="#DC2626", dash="dash", width=2)))
        fig.add_trace(go.Scatter(x=yrs, y=sbti, name="SBTi 1.5°C", line=dict(color="#0F4C3A", width=3), fill="tonexty", fillcolor="rgba(15,76,58,0.12)"))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            height=190, margin=dict(t=24, b=24, l=36, r=8),
            legend=dict(orientation="h", y=1.12, font=dict(size=10)),
            font=dict(family="Outfit", size=11),
        )
        st.markdown('<div class="m-sec">5-Year SBTi 1.5°C Trajectory</div>', unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        # Mobile Legal Risk Cards
        st.markdown('<div class="m-sec">Legal & Compliance Risks</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="m-card {"m-card-er" if corp["csrd_applicable"] else "m-card-wn"}">'
            f'<div class="m-ctitle">{ico("scale", 15, "var(--m-pri)")} CSRD / ESRS E1 & ISO 14064-1</div>'
            f'<div class="m-cdesc">{"Mandatory CSRD size/revenue threshold met — assured Scope 1/2/3 reporting required." if corp["csrd_applicable"] else "Exposed via enterprise buyer Scope 3 questionnaires (CDP / EcoVadis)."} '
            f'Scope 3 share: <strong>{r["scope3_pct"]:.0f}%</strong>.</div></div>',
            unsafe_allow_html=True,
        )

    elif utype == "family":
        fam = ctx["fam"]
        est_save = int(max(300, min(3500, total_t * 145)))
        st.markdown(
            f'<div class="m-bento">'
            f'<div class="m-tile"><div class="m-tlbl">Family Size</div><div class="m-tval">{fam["headcount"]} people</div><div class="m-tsub">{fam["adult_equivalents"]} adult-eq</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">1.5°C Budget</div><div class="m-tval">{fam["paris_budget_kg"]/1000:.1f} t/yr</div><div class="m-tsub" style="color:{color};font-weight:600">{ctx["pct_budget"]:.0f}% used</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">Potential Savings</div><div class="m-tval" style="color:#15803D">~${est_save:,}</div><div class="m-tsub">Per year in bills</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">Per Adult-Eq</div><div class="m-tval">{total_t/max(fam["adult_equivalents"],1):.1f} t</div><div class="m-tsub">Home {profile["home_sqm"]} m²</div></div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        # Age-weighted member bars (far cleaner than pie chart on 375px phones!)
        st.markdown('<div class="m-sec">Age-Weighted Family Share</div>', unsafe_allow_html=True)
        bars_html = '<div class="m-card">'
        for k, sh in fam["member_shares"].items():
            cnt = fam["counts"][k]
            bars_html += (
                f'<div class="m-bar-item"><div class="m-bar-top">'
                f'<span class="m-bar-lbl">{AGE_BRACKET_WEIGHTS[k]["label"]} (×{cnt})</span>'
                f'<span class="m-bar-val">{total_t*sh:.2f} t ({sh*100:.0f}%)</span></div>'
                f'<div class="m-bar-track"><div class="m-bar-fill" style="width:{sh*100:.1f}%;background:var(--m-pri)"></div></div></div>'
            )
        bars_html += "</div>"
        st.markdown(bars_html, unsafe_allow_html=True)

        # Family Benefits Cards
        st.markdown('<div class="m-sec">What Your Family Gains</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="m-card m-card-ok"><div class="m-ctitle">{ico("wallet", 15, "#15803D")} Keep ~${est_save:,}/year in your budget</div>'
            f'<div class="m-cdesc">Lower heating waste, smart grocery planning, and shorter school-run driving pay back every month.</div></div>'
            f'<div class="m-card m-card-pri"><div class="m-ctitle">{ico("heart", 15, "var(--m-pri)")} Healthier kids & cleaner indoor air</div>'
            f'<div class="m-cdesc">Less indoor gas/oil combustion & car idling reduces asthma triggers while plant-rich family meals boost nutrition.</div></div>',
            unsafe_allow_html=True,
        )

    else:
        # Individual Mobile — Simple & Benefits First
        country_avg_t = ctx["country_avg_kg"] / 1000.0
        est_save = int(max(180, min(2200, total_t * 165)))
        st.markdown(
            f'<div class="m-bento">'
            f'<div class="m-tile"><div class="m-tlbl">Potential Savings</div><div class="m-tval" style="color:#15803D">~${est_save:,}/yr</div><div class="m-tsub">Money kept in pocket</div></div>'
            f'<div class="m-tile"><div class="m-tlbl">vs {profile["country_name"]}</div><div class="m-tval">{total_t:.1f} vs {country_avg_t:.1f}t</div><div class="m-tsub">Target: 2.5 t/yr</div></div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        top1 = emissions[0] if emissions else {"category": "Primary habit", "value_kgco2e": 0}
        st.markdown('<div class="m-sec">Top Actions — Benefits First</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="m-card m-card-ok"><div class="m-ctitle">{ico("wallet", 15, "#15803D")} 1. Trim {top1["category"][:24]}</div>'
            f'<div class="m-cdesc">A 30% cut saves <strong>~${int(est_save*0.45):,}/yr</strong> right away and removes {fmt(top1["value_kgco2e"]*0.3)}.</div>'
            f'<div class="m-chips"><span class="m-chip m-chip-money">Save ~${int(est_save*0.45):,}/yr</span></div></div>'
            f'<div class="m-card m-card-pri"><div class="m-ctitle">{ico("utensils", 15, "var(--m-pri)")} 2. 2–3 Plant-Rich Meals/Week</div>'
            f'<div class="m-cdesc">Lower grocery bills, better energy & heart health — saves ~${int(est_save*0.30):,}/yr.</div>'
            f'<div class="m-chips"><span class="m-chip m-chip-money">Save ~${int(est_save*0.30):,}/yr</span><span class="m-chip">Health boost</span></div></div>',
            unsafe_allow_html=True,
        )

    # Top Sources Progress Breakdown (replaces wide desktop DataFrame!)
    st.markdown('<div class="m-sec">Top Emission Drivers</div>', unsafe_allow_html=True)
    src_html = '<div class="m-card">'
    for e in emissions[:6]:
        pct = e["value_kgco2e"] / max(total_kg, 1e-9) * 100
        src_html += (
            f'<div class="m-bar-item"><div class="m-bar-top">'
            f'<span class="m-bar-lbl">{e["category"][:30]}</span>'
            f'<span class="m-bar-val">{fmt(e["value_kgco2e"])} ({pct:.0f}%)</span></div>'
            f'<div class="m-bar-track"><div class="m-bar-fill" style="width:{pct:.1f}%;background:var(--m-pri)"></div></div></div>'
        )
    src_html += "</div>"
    st.markdown(src_html, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Open AI Coach →", type="primary", use_container_width=True, key="m_to_coach"):
            st.session_state.mobile_tab = "coach"
            st.rerun()
    with c2:
        st.download_button(
            "Download JSON",
            data=json.dumps({"profile": profile, "report": r}, indent=2),
            file_name=f"carbon_mobile_{safe_name(r['company_name'])}.json",
            mime="application/json",
            use_container_width=True,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4: COACH (Native Chat-Style Mobile AI Assistant)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_tab_coach(profile: dict) -> None:
    utype = profile["user_type"]
    if not st.session_state.report:
        st.markdown(
            f'<div class="m-card m-anim" style="text-align:center;padding:26px 16px">'
            f'{ico("sparkle", 28, "var(--m-pri)")}'
            f'<div class="m-ctitle" style="justify-content:center;margin-top:8px">Your AI Carbon Coach</div>'
            f'<div class="m-cdesc">Calculate your footprint first so the advisor can give exact, personalized numbers.</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Log My Data →", type="primary", use_container_width=True, key="m_coach_log"):
            st.session_state.mobile_tab = "log"
            st.rerun()
        return

    r = st.session_state.report
    ai_text = st.session_state.get("ai_report") or ""
    st.markdown(
        f'<div class="m-card m-card-pri m-anim">'
        f'<div class="m-ctitle">{ico("sparkle", 16, "var(--m-pri)")} {utype.capitalize()} Advisory Brief</div>'
        f'<div class="m-cdesc">{ai_text}</div></div>',
        unsafe_allow_html=True,
    )

    # 1-Tap Quick Prompt Chips (Thumb-friendly mobile shortcuts!)
    st.markdown('<div class="m-sec">Quick Questions</div>', unsafe_allow_html=True)
    quick_qs = {
        "company": ["What is our biggest legal & carbon price risk?", "How do we cut Scope 3 fastest?"],
        "individual": ["How can I save the most money first?", "What's one easy habit for this week?"],
        "family": ["How can we save the most on family bills?", "Best healthy habits kids can join?"],
    }[utype]
    for idx, qtxt in enumerate(quick_qs):
        if st.button(qtxt, key=f"m_qq_{idx}", type="secondary", use_container_width=True):
            ans = ask_advisor_followup(qtxt, r, profile)
            st.session_state.advisor_chat.append((qtxt, ans))
            st.rerun()

    # Chat transcript
    for prev_q, prev_a in st.session_state.get("advisor_chat", []):
        st.markdown(f'<div class="m-bubble-u">{prev_q}</div><div class="m-bubble-a">{prev_a}</div>', unsafe_allow_html=True)

    user_q = st.text_input("Ask anything about your report", placeholder="Type a question…", key="m_chat_in")
    if st.button("Send", type="primary", use_container_width=True, key="m_chat_send") and user_q.strip():
        ans = ask_advisor_followup(user_q.strip(), r, profile)
        st.session_state.advisor_chat.append((user_q.strip(), ans))
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN MOBILE ENTRY POINT + PINNED 4-TAB BOTTOM DOCK
# ═══════════════════════════════════════════════════════════════════════════════

def render_mobile_app() -> None:
    """Render the dedicated Mobile-First CarbonOS application."""
    if "mobile_tab" not in st.session_state:
        st.session_state.mobile_tab = "home"

    utype = st.session_state.get("user_type") or "individual"
    st.session_state.user_type = utype
    inject_mobile_css(utype)

    profile = get_profile_context()
    calc = get_calc()

    # Compact Mobile App Bar (clean, zero desktop switcher clutter)
    st.markdown(
        f'<div class="m-topbar"><div class="m-brand">'
        f'<div class="m-logo">{ico("leaf", 18, "white")}</div>'
        f'<div><div class="m-title">CarbonOS</div>'
        f'<div class="m-sub">{utype.capitalize()} · 2024–2025 GHG</div></div>'
        f'</div><span class="m-pill">{profile["country_code"]}</span></div>',
        unsafe_allow_html=True,
    )

    # Active Tab Body
    tab = st.session_state.mobile_tab
    if tab == "home":
        _render_tab_home(profile)
    elif tab == "log":
        _render_tab_log(calc, profile)
    elif tab == "report":
        _render_tab_report(profile)
    else:
        _render_tab_coach(profile)

    # Pinned Native-Style 4-Tab Bottom Navigation Dock (Stateful Streamlit Buttons)
    with st.container():
        st.markdown('<div class="m-dock-anchor"></div>', unsafe_allow_html=True)
        b1, b2, b3, b4 = st.columns(4)
        nav_items = [
            (b1, "home", "Home"),
            (b2, "log", f"Log ({len(st.session_state.sources)})" if st.session_state.sources else "Log"),
            (b3, "report", "Report"),
            (b4, "coach", "Coach"),
        ]
        for col, key, lbl in nav_items:
            with col:
                if st.button(
                    lbl,
                    key=f"m_nav_{key}",
                    type="primary" if tab == key else "secondary",
                    use_container_width=True,
                ):
                    st.session_state.mobile_tab = key
                    st.rerun()
