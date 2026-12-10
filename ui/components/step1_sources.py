"""
ui/components/step1_sources.py — Tailored data entry for Company, Individual, and Family.

- Company    : Complete GHG Protocol Scope 1, 2 (location + market-based renewable%), 3 (flights,
               commute, freight, spend EEIO, waste), refrigerants, cloud + vectorized CSV/Excel/PDF import.
- Individual : Beginner-friendly General Quick Estimator (60s) + toggleable Advanced meter/bill mode.
- Family     : Age-weighted Household Quick Estimator (adults + kids 0–5 / 6–12 / 13–17) + granular tabs.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.models.co2_calculator import (
    CO2Calculator,
    CloudProvider,
    DIET_FACTORS_KG_PER_YEAR,
    ELECTRICITY_FACTORS,
    FlightClass,
    FuelType,
    LIFESTYLE_GOODS_KG_PER_YEAR,
    REFRIGERANT_GWP100,
    SPEND_EEIO_FACTORS,
)
from ui.utils.helpers import add_src, add_src_flight, fmt, period_mult, profile_climate_ctx, spill
from ui.utils.icons import ico
from ui.utils.session import get_calc, get_profile_context
from ui.utils.validators import paged_table, parse_csv, parse_excel, parse_pdf


def _render_file_importer(cname: str, cc_key: str) -> None:
    """Fast vectorized multi-language CSV / Excel / PDF importer."""
    st.markdown(
        f'<div class="tip">{ico("file", 13, "var(--brand)")} &nbsp;'
        f"Supports CSV, Excel (.xlsx/.xls), and text PDFs in English/French/Spanish/German. "
        f"Auto-detects CO₂e, kWh/MWh, fuels, km, waste, or spend columns. Grid factor for <strong>{cname}</strong> applied automatically.</div>",
        unsafe_allow_html=True,
    )
    uploaded = st.file_uploader("Upload activity file", type=["csv", "xlsx", "xls", "pdf"], label_visibility="collapsed")
    if not uploaded:
        return
    if len(uploaded.getvalue()) > 50 * 1024 * 1024:
        st.error("File too large — max 50 MB.")
        return

    fb = uploaded.getvalue()
    name = uploaded.name.lower()
    with st.spinner("Extracting data…"):
        if name.endswith(".pdf"):
            result = parse_pdf(fb, country_code=cc_key)
        elif name.endswith((".xlsx", ".xls")):
            result = parse_excel(fb, name, country_code=cc_key)
        else:
            result = parse_csv(fb, name, country_code=cc_key)

    val = result.get("validation", {})
    if val:
        sc = val.get("score", 0)
        badge = "vbadge-ok" if sc >= 70 else ("vbadge-wn" if sc >= 45 else "vbadge-er")
        lbl = "✓ Verified" if sc >= 70 else ("⚠ Partial" if sc >= 45 else "✕ Refused")
        st.markdown(
            f'<span class="{badge}">{lbl}</span> '
            f'<span style="font-size:.74rem;color:var(--t2)">{sc}/100 — {val.get("reason", "")}</span>',
            unsafe_allow_html=True,
        )

    if result.get("error"):
        st.markdown(f'<div class="ber">{result["error"]}</div>', unsafe_allow_html=True)
        return

    entries = result["entries"]
    stats = result.get("stats", {})
    dfr = result.get("df")
    st.markdown(
        f'<div class="bok">{ico("check", 13, "var(--ok)")} &nbsp;'
        f'<strong>{len(entries):,}</strong> entries extracted ({stats.get("detected_mode", "auto")}) — '
        f'<strong>{fmt(stats.get("total_kgco2e", 0))}</strong></div>',
        unsafe_allow_html=True,
    )
    if dfr is not None and not dfr.empty:
        paged_table(dfr, entries, stats)
    elif entries:
        st.dataframe(
            pd.DataFrame([
                {"Category": e["category"][:50], "Scope": e["scope"], "kgCO₂e": round(e["value_kgco2e"], 2)}
                for e in entries[:100]
            ]),
            hide_index=True,
            height=170,
        )

    mode = (
        st.radio(
            "Import mode",
            ["Sum by scope (up to 3 rows)", f"All {len(entries):,} rows"],
            horizontal=True,
        )
        if len(entries) > 200
        else f"All {len(entries):,} rows"
    )
    if st.button("Add imported data", type="primary", key="imp_btn"):
        if "Sum by scope" in mode:
            for sc_num in (1, 2, 3):
                grp = [e for e in entries if e["scope"] == sc_num]
                if grp:
                    st.session_state.sources.append({
                        "value_kgco2e": round(sum(e["value_kgco2e"] for e in grp), 3),
                        "scope": sc_num,
                        "category": f"Import S{sc_num}: {uploaded.name}"[:60],
                        "unit": "kgCO₂e",
                        "metadata": {"source": "file", "rows": len(grp)},
                    })
        else:
            st.session_state.sources.extend(entries)
        st.session_state.report = None
        st.session_state.ai_report = None
        st.success(f"Imported {len(entries):,} entries.")
        st.rerun()


def _render_company_entry(calc: CO2Calculator, cc_key: str, cname: str) -> None:
    """Complete corporate GHG Protocol Scope 1, 2 & 3 entry workspace."""
    mult, p_lbl, _ = period_mult()
    t1, t2, t3, t4 = st.tabs([
        "Scope 1 · Direct",
        "Scope 2 · Energy & Cloud",
        "Scope 3 · Value Chain",
        "Import File (CSV/XLSX/PDF)",
    ])

    with t1:
        s1_type = st.radio(
            "Scope 1 source",
            ["Stationary / Mobile Fuels", "Company Fleet (km)", "Fugitive Refrigerants (HVAC)"],
            horizontal=True,
        )
        if s1_type == "Stationary / Mobile Fuels":
            fuels = {
                "Diesel": ("diesel", "litres"),
                "Petrol / Gasoline": ("petrol", "litres"),
                "Natural Gas": ("natural_gas", "m³"),
                "Heating Oil": ("heating_oil", "litres"),
                "LPG": ("lpg", "litres"),
                "Coal": ("coal", "kg"),
                "Wood Pellets (biogenic non-CO₂)": ("wood_pellets", "kg"),
            }
            c1, c2 = st.columns(2)
            with c1:
                fl = st.selectbox("Fuel type", list(fuels.keys()), key="co_fl")
            fk, unit = fuels[fl]
            with c2:
                qty = st.number_input(f"Quantity ({unit})", 0.0, value=1000.0, step=50.0, key="co_fqty")
            r = calc.fuel_combustion(FuelType(fk), qty)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("flame", 13, "var(--brand)")} {qty:,.0f} {unit} {fl}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Scope 1 Fuel", type="primary", key="co_add_fuel", disabled=qty <= 0):
                if add_src(r):
                    st.rerun()

        elif s1_type == "Company Fleet (km)":
            vehs = {
                "Diesel Van / Light Commercial": "van_diesel",
                "Petrol Car (medium)": "car_petrol_medium",
                "Diesel Car (medium)": "car_diesel_medium",
                "Hybrid Car": "car_hybrid",
                "Electric Fleet Car": "car_electric",
            }
            c1, c2 = st.columns(2)
            with c1:
                vl = st.selectbox("Owned fleet vehicle", list(vehs.keys()), key="co_vl")
            with c2:
                vkm = st.number_input("Distance driven (km)", 0.0, value=25000.0, step=500.0, key="co_vkm")
            r = calc.vehicle_km(vehs[vl], vkm, occupancy=1, scope=1)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("car", 13, "var(--brand)")} {vkm:,.0f} km · {vl}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Fleet Distance", type="primary", key="co_add_fleet", disabled=vkm <= 0):
                if add_src(r):
                    st.rerun()

        else:
            st.markdown(
                '<div class="tip">HVAC, chillers, and cold storage leak ~5–15% of refrigerant charge per year. '
                "A single 5 kg R-410A leak equals <strong>11.3 tCO₂e</strong> (IPCC AR6 GWP100).</div>",
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                ref = st.selectbox(
                    "Refrigerant gas",
                    list(REFRIGERANT_GWP100.keys()),
                    format_func=lambda k: f"{k} (GWP100 = {REFRIGERANT_GWP100[k]:,.0f})",
                    key="co_ref",
                )
            with c2:
                kg_leak = st.number_input("Annual top-up / leakage (kg)", 0.0, value=2.0, step=0.5, key="co_rkg")
            r = calc.refrigerant_leakage(ref, kg_leak)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("snowflake", 13, "var(--brand)")} {kg_leak:.1f} kg {ref}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Refrigerant Leakage", type="primary", key="co_add_ref", disabled=kg_leak <= 0):
                if add_src(r):
                    st.rerun()

    with t2:
        s2_type = st.radio("Scope 2 source", ["Purchased Electricity", "Cloud & AI Compute"], horizontal=True)
        if s2_type == "Purchased Electricity":
            c1, c2 = st.columns(2)
            with c1:
                kwh = st.number_input("Purchased electricity (kWh)", 0.0, value=50_000.0, step=1000.0, key="co_kwh")
                method = st.selectbox(
                    "GHG Protocol Scope 2 method",
                    ["location_based", "market_based"],
                    format_func=lambda m: (
                        f"Location-based ({cname} grid: {ELECTRICITY_FACTORS.get(cc_key, 0.445)*1000:.0f} g/kWh)"
                        if m == "location_based"
                        else "Market-based (Certified PPA / GO / REC renewable %)"
                    ),
                    key="co_s2m",
                )
            with c2:
                ren_pct = (
                    st.slider("Certified renewable electricity (%)", 0, 100, 50, key="co_ren")
                    if method == "market_based"
                    else 0
                )
                if method == "location_based":
                    st.markdown(
                        f'<div class="tip" style="margin-top:24px">Location-based uses the physical grid average for '
                        f"<strong>{cname}</strong>. Switch to Market-based if you hold certified RECs/GOs or a PPA.</div>",
                        unsafe_allow_html=True,
                    )
            r = calc.electricity_consumption(kwh, cc_key, method=method, renewable_pct=float(ren_pct))
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("zap", 13, "var(--brand)")} {kwh:,.0f} kWh · {method} ({ren_pct}% RE)</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Electricity", type="primary", key="co_add_elec", disabled=kwh <= 0):
                if add_src(r):
                    st.rerun()
        else:
            provs = {"AWS": "aws", "Google Cloud (GCP)": "gcp", "Microsoft Azure": "azure", "On-Premise / Generic": "generic"}
            gpus = {"None": None, "T4 (70W)": "t4", "V100 (250W)": "v100", "A100 (400W)": "a100", "H100 (700W)": "h100"}
            c1, c2 = st.columns(2)
            with c1:
                pl = st.selectbox("Provider", list(provs.keys()), key="co_cprov")
                cpu_h = st.number_input("Server CPU hours", 0.0, value=8760.0, step=100.0, key="co_cpuh")
            with c2:
                gl = st.selectbox("GPU accelerator", list(gpus.keys()), key="co_gpu")
                gpu_h = st.number_input("GPU hours", 0.0, value=0.0, step=10.0, disabled=(gl == "None"), key="co_gpuh")
            r = calc.cloud_compute(CloudProvider(provs[pl]), cpu_h, gpus[gl], gpu_h if gpus[gl] else 0.0, cc_key)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("cloud", 13, "var(--brand)")} {pl} · {cpu_h:,.0f}h CPU</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Cloud Compute", type="primary", key="co_add_cloud", disabled=(cpu_h <= 0 and gpu_h <= 0)):
                if add_src(r):
                    st.rerun()

    with t3:
        s3_type = st.radio(
            "Scope 3 category",
            [
                "Cat 1 · Purchased Goods (Spend)",
                "Cat 4 · Freight Logistics",
                "Cat 5 · Operational Waste",
                "Cat 6 · Business Flights",
                "Cat 7 · Employee Commuting",
            ],
            horizontal=True,
        )
        if s3_type.startswith("Cat 1"):
            c1, c2 = st.columns(2)
            with c1:
                cat_k = st.selectbox(
                    "Procurement category (USEEIO 2024)",
                    list(SPEND_EEIO_FACTORS.keys()),
                    format_func=lambda k: f"{SPEND_EEIO_FACTORS[k]['label']} ({SPEND_EEIO_FACTORS[k]['kgco2e_per_usd']} kg/$)",
                    key="co_spend_cat",
                )
            with c2:
                amt = st.number_input("Annual spend ($ USD)", 0.0, value=100_000.0, step=5000.0, key="co_spend_amt")
            r = calc.purchased_goods_spend(cat_k, amt)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("shopping-bag", 13, "var(--brand)")} ${amt:,.0f} · {SPEND_EEIO_FACTORS[cat_k]["label"]}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Purchased Goods", type="primary", key="co_add_spend", disabled=amt <= 0):
                if add_src(r):
                    st.rerun()

        elif s3_type.startswith("Cat 4"):
            fmodes = {
                "Road Freight — Full Truck (HGV)": "cargo_truck_full",
                "Rail Freight": "cargo_rail",
                "Container Sea Ship": "cargo_ship",
                "Air Freight (incl. RF)": "cargo_air",
            }
            c1, c2 = st.columns(2)
            with c1:
                fm = st.selectbox("Freight mode", list(fmodes.keys()), key="co_fm")
            with c2:
                tkm = st.number_input("Tonne-kilometres (tonnes × km)", 0.0, value=25_000.0, step=1000.0, key="co_tkm")
            r = calc.freight_transport(fmodes[fm], tkm)
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("truck", 13, "var(--brand)")} {tkm:,.0f} t·km · {fm}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Freight", type="primary", key="co_add_freight", disabled=tkm <= 0):
                if add_src(r):
                    st.rerun()

        elif s3_type.startswith("Cat 5"):
            wmap = {
                "Mixed commercial waste": "mixed",
                "Paper & cardboard": "paper",
                "Food / canteen waste": "food",
                "Plastic": "plastic",
                "Electronic / IT waste (WEEE)": "electronic",
                "Recycled stream": "recycled",
            }
            c1, c2 = st.columns(2)
            with c1:
                wl = st.selectbox("Waste stream", list(wmap.keys()), key="co_wl")
            with c2:
                wkg = st.number_input("Weight (kg)", 0.0, value=2000.0, step=100.0, key="co_wkg")
            r = calc.waste(wkg, wmap[wl])
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("trash", 13, "var(--brand)")} {wkg:,.0f} kg · {wl}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e * mult)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Waste", type="primary", key="co_add_waste", disabled=wkg <= 0):
                if add_src(r):
                    st.rerun()

        elif s3_type.startswith("Cat 6"):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                km = st.number_input("One-way distance (km)", 0.0, value=1200.0, step=100.0, key="co_flkm")
            with c2:
                pax = st.number_input("Travelers", 1, value=2, key="co_flpax")
            with c3:
                cls_map = {"Economy": "economy", "Premium Economy": "premium_economy", "Business": "business", "First": "first"}
                cls_lbl = st.selectbox("Cabin class", list(cls_map.keys()), key="co_flcls")
            with c4:
                trips = st.number_input("One-way legs / yr", 1, value=6, key="co_fltr", help="1 return trip = 2 legs.")
            r = calc.flight(km, int(pax), FlightClass(cls_map[cls_lbl]), trips_per_year=int(trips))
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("plane", 13, "var(--brand)")} {km:,.0f} km · {pax} pax · {cls_lbl} × {trips} legs/yr</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Business Flights", type="primary", key="co_add_fl", disabled=km <= 0):
                if add_src_flight(r, int(trips)):
                    st.rerun()

        else:
            cmodes = {
                "Petrol car (medium)": "car_petrol_medium",
                "Diesel car (medium)": "car_diesel_medium",
                "Electric car": "car_electric",
                "Bus": "bus",
                "Metro / Tram": "metro",
                "Intercity Train": "train_intercity",
                "High-Speed Rail (TGV)": "train_tgv",
            }
            c1, c2, c3 = st.columns(3)
            with c1:
                cm = st.selectbox("Commute mode", list(cmodes.keys()), key="co_cm")
            with c2:
                emp_n = st.number_input("Employees using mode", 1, value=max(1, int(st.session_state.employees_count // 2)), key="co_cemp")
            with c3:
                kmd = st.number_input("Round-trip km / day", 1.0, value=20.0, step=2.0, key="co_ckmd")
            r = calc.employee_commute(cmodes[cm], kmd, working_days=220, employees=int(emp_n))
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("car", 13, "var(--brand)")} {emp_n} staff × {kmd:.0f} km/day × 220d · {cm}</span>'
                f'<span class="prevv">{fmt(r.value_kgco2e)} /yr</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Add Employee Commuting", type="primary", key="co_add_comm"):
                if add_src(r, annualize=False):
                    st.rerun()

    with t4:
        _render_file_importer(cname, cc_key)


def _render_individual_entry(calc: CO2Calculator, cc_key: str, cname: str) -> None:
    """Beginner-friendly General Quick Estimate + optional Advanced Meter Mode."""
    adv = st.toggle(
        "Advanced mode — I know my exact kWh, fuel litres, or want to upload bills",
        value=bool(st.session_state.ind_advanced),
        key="ind_adv_toggle",
    )
    st.session_state.ind_advanced = adv

    if not adv:
        st.markdown(
            f'<div class="tip">{ico("sparkle", 13, "var(--brand)")} &nbsp;'
            "Answer 5 simple everyday questions — no utility bills required. Click the button at the bottom to compute your annual footprint in one click.</div>",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            home_opts = {
                "Small studio / shared room (~1,500 kWh/yr)": (1500.0, 400.0),
                "Apartment (~2,800 kWh/yr)": (2800.0, 750.0),
                "House (~4,800 kWh/yr)": (4800.0, 1400.0),
            }
            home_lbl = st.selectbox("1. Your home", list(home_opts.keys()), index=1, key="ind_home")
            green_elec = st.checkbox("My home uses a 100% green electricity tariff", value=False, key="ind_green")
            diet_k = st.selectbox(
                "2. Your typical diet",
                list(DIET_FACTORS_KG_PER_YEAR.keys()),
                index=4,
                format_func=lambda k: DIET_FACTORS_KG_PER_YEAR[k]["label"],
                key="ind_diet",
            )
            shop_k = st.selectbox(
                "3. Shopping, clothes & tech",
                list(LIFESTYLE_GOODS_KG_PER_YEAR.keys()),
                index=1,
                format_func=lambda k: LIFESTYLE_GOODS_KG_PER_YEAR[k]["label"],
                key="ind_shop",
            )
        with c2:
            comm_map = {
                "Walk / Bicycle only": None,
                "Metro / Bus / Train": "metro",
                "Electric car": "car_electric",
                "Small / Hybrid car": "car_hybrid",
                "Petrol / Diesel car": "car_petrol_medium",
                "Motorcycle / Scooter": "motorcycle",
            }
            comm_lbl = st.selectbox("4. Main daily transport", list(comm_map.keys()), index=1, key="ind_comm")
            daily_km = st.slider("Average daily travel (km/day)", 0, 120, 18, disabled=(comm_map[comm_lbl] is None), key="ind_dkm")
            flights_short = st.number_input("5a. Short/medium return flights per year (<3,500 km)", 0, 30, 1, key="ind_fls")
            flights_long = st.number_input("5b. Long-haul return flights per year (>3,500 km)", 0, 15, 0, key="ind_fll")

        if st.button("Build my personal estimate →", type="primary", use_container_width=True, key="ind_build"):
            kwh_est, gas_est = home_opts[home_lbl]
            items = [
                calc.electricity_consumption(
                    kwh_est, cc_key,
                    method="market_based" if green_elec else "location_based",
                    renewable_pct=100.0 if green_elec else 0.0,
                ).to_dict(),
                calc.fuel_combustion(FuelType.NATURAL_GAS, gas_est).to_dict(),
                calc.diet(diet_k, 1.0).to_dict(),
                calc.lifestyle_goods(shop_k, 1.0).to_dict(),
                calc.waste(320.0, "mixed").to_dict(),
            ]
            items[1]["category"] = "Home heating (estimated gas)"
            if comm_map[comm_lbl] and daily_km > 0:
                v = calc.vehicle_km(comm_map[comm_lbl], daily_km * 300.0, occupancy=1).to_dict()
                v["category"] = f"Daily transport ({comm_lbl})"
                items.append(v)
            if flights_short > 0:
                items.append(calc.flight(1200.0, 1, FlightClass.ECONOMY, trips_per_year=int(flights_short) * 2).to_dict())
            if flights_long > 0:
                items.append(calc.flight(6500.0, 1, FlightClass.ECONOMY, trips_per_year=int(flights_long) * 2).to_dict())
            st.session_state.sources = items
            st.session_state.report = None
            st.session_state.ai_report = None
            st.success("Personal baseline built! Review it on the right or proceed to your plan.")
            st.rerun()
        return

    # Advanced Individual Mode
    t1, t2, t3, t4 = st.tabs(["Home Energy", "Transport & Flights", "Food, Goods & Waste", "Upload Bill/CSV"])
    with t1:
        c1, c2 = st.columns(2)
        with c1:
            kwh = st.number_input("Annual electricity (kWh)", 0.0, value=3200.0, step=100.0, key="ia_kwh")
            ren = st.slider("Green tariff renewable share (%)", 0, 100, 0, key="ia_ren")
            r = calc.electricity_consumption(kwh, cc_key, "market_based" if ren > 0 else "location_based", float(ren))
            if st.button("Add Electricity", type="primary", key="ia_ae", disabled=kwh <= 0):
                if add_src(r, annualize=False):
                    st.rerun()
        with c2:
            fmap = {"Natural Gas (m³)": "natural_gas", "Heating Oil (L)": "heating_oil", "Petrol (L)": "petrol", "Diesel (L)": "diesel", "Wood Pellets (kg)": "wood_pellets"}
            fl = st.selectbox("Home heating / fuel", list(fmap.keys()), key="ia_fl")
            qty = st.number_input("Annual quantity", 0.0, value=600.0, step=25.0, key="ia_fq")
            r2 = calc.fuel_combustion(FuelType(fmap[fl]), qty)
            if st.button("Add Fuel", type="primary", key="ia_af", disabled=qty <= 0):
                if add_src(r2, annualize=False):
                    st.rerun()

    with t2:
        c1, c2 = st.columns(2)
        with c1:
            vmap = {"Petrol car": "car_petrol_medium", "Diesel car": "car_diesel_medium", "Hybrid car": "car_hybrid", "Electric car": "car_electric", "Motorcycle": "motorcycle", "Bus": "bus", "Train": "train_intercity", "Metro": "metro"}
            vl = st.selectbox("Vehicle / transit", list(vmap.keys()), key="ia_vl")
            vkm = st.number_input("Annual km", 0.0, value=8000.0, step=200.0, key="ia_vkm")
            occ = st.number_input("Avg occupants", 1, value=1, key="ia_occ")
            r = calc.vehicle_km(vmap[vl], vkm, int(occ))
            if st.button("Add Transport", type="primary", key="ia_at", disabled=vkm <= 0):
                if add_src(r, annualize=False):
                    st.rerun()
        with c2:
            fkm = st.number_input("Flight distance one-way (km)", 0.0, value=1500.0, step=100.0, key="ia_fkm")
            fcls = st.selectbox("Cabin", ["economy", "premium_economy", "business", "first"], key="ia_fcls")
            ftrips = st.number_input("One-way flights / yr", 1, value=2, key="ia_ftr")
            rf = calc.flight(fkm, 1, FlightClass(fcls), trips_per_year=int(ftrips))
            if st.button("Add Flights", type="primary", key="ia_afl", disabled=fkm <= 0):
                if add_src_flight(rf, int(ftrips)):
                    st.rerun()

    with t3:
        c1, c2, c3 = st.columns(3)
        with c1:
            dk = st.selectbox("Diet", list(DIET_FACTORS_KG_PER_YEAR.keys()), index=4, format_func=lambda k: DIET_FACTORS_KG_PER_YEAR[k]["label"], key="ia_dk")
            if st.button("Add Diet", type="primary", key="ia_ad"):
                if add_src(calc.diet(dk, 1.0), annualize=False):
                    st.rerun()
        with c2:
            lk = st.selectbox("Shopping & goods", list(LIFESTYLE_GOODS_KG_PER_YEAR.keys()), index=1, format_func=lambda k: LIFESTYLE_GOODS_KG_PER_YEAR[k]["label"], key="ia_lk")
            if st.button("Add Lifestyle Goods", type="primary", key="ia_al"):
                if add_src(calc.lifestyle_goods(lk, 1.0), annualize=False):
                    st.rerun()
        with c3:
            wkg = st.number_input("Annual household waste (kg)", 0.0, value=350.0, step=25.0, key="ia_wkg")
            wt = st.selectbox("Waste type", ["mixed", "food", "plastic", "paper", "electronic", "recycled"], key="ia_wt")
            if st.button("Add Waste", type="primary", key="ia_aw", disabled=wkg <= 0):
                if add_src(calc.waste(wkg, wt), annualize=False):
                    st.rerun()

    with t4:
        _render_file_importer(cname, cc_key)


def _render_family_entry(calc: CO2Calculator, cc_key: str, cname: str) -> None:
    """Age-weighted Family Data Entry (1-click Household Estimator + Granular Tabs)."""
    fam = CO2Calculator.family_adult_equivalents(
        adults=st.session_state.fam_adults,
        teens_13_17=st.session_state.fam_teens_13_17,
        children_6_12=st.session_state.fam_children_6_12,
        toddlers_0_5=st.session_state.fam_toddlers_0_5,
    )
    sqm = int(st.session_state.fam_home_sqm)
    heating = st.session_state.fam_heating

    # Smart defaults scaled to exact family size & home m²
    est_elec_kwh = round(1400 + fam["adult_equivalents"] * 950 + sqm * 12, -1)
    est_heat_kwh = round(sqm * 95 * (0.45 if heating == "heat_pump" else 1.0), -1)

    t_quick, t_detail, t_file = st.tabs([
        "Guided Family Estimator (Recommended)",
        "Fine-Tune Individual Items",
        "Upload Family Bills (CSV/PDF)",
    ])

    with t_quick:
        st.markdown(
            f'<div class="tip">{ico("family", 13, "var(--brand)")} &nbsp;'
            f"Pre-calibrated for your household of <strong>{fam['headcount']}</strong> "
            f"(<strong>{fam['adult_equivalents']}</strong> age-weighted adult-eq, <strong>{sqm} m²</strong> home). "
            "Adjust any slider below to match your real family routine!</div>",
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            elec_kwh = st.number_input(
                "Annual household electricity (kWh/yr)",
                min_value=0.0,
                value=float(est_elec_kwh),
                step=200.0,
                help=f"Typical for {fam['headcount']} members in {sqm} m²: ~{est_elec_kwh:,.0f} kWh/yr.",
                key="fam_ekwh",
            )
            green_home = st.checkbox("Green / 100% renewable electricity plan", value=False, key="fam_green")
            fam_diet = st.selectbox(
                "Family weekly meals & groceries",
                list(DIET_FACTORS_KG_PER_YEAR.keys()),
                index=4,
                format_func=lambda k: DIET_FACTORS_KG_PER_YEAR[k]["label"],
                key="fam_diet_sel",
            )
            fam_goods = st.selectbox(
                "Clothes, toys, school gear & electronics",
                list(LIFESTYLE_GOODS_KG_PER_YEAR.keys()),
                index=1,
                format_func=lambda k: LIFESTYLE_GOODS_KG_PER_YEAR[k]["label"],
                key="fam_goods_sel",
            )
        with c2:
            car_map = {
                "No family car (public transit / walking)": None,
                "Electric family car": "car_electric",
                "Hybrid family car": "car_hybrid",
                "Petrol family car / SUV": "car_petrol_medium",
                "Large Petrol SUV": "car_petrol_large",
                "Diesel family car": "car_diesel_medium",
            }
            car_lbl = st.selectbox("Primary family car (school runs, errands, weekends)", list(car_map.keys()), index=3, key="fam_car")
            car_km = st.number_input(
                "Total family car km per year (all cars combined)",
                0.0,
                value=14_000.0,
                step=500.0,
                disabled=(car_map[car_lbl] is None),
                key="fam_ckm",
            )
            hol_flights = st.number_input(
                "Family holiday return flights / year (whole family)",
                0,
                10,
                1,
                help="Count return trips for all family members flying together.",
                key="fam_fl",
            )
            hol_dist = st.number_input(
                "Typical holiday flight distance one-way (km)",
                0.0,
                value=1500.0,
                step=200.0,
                disabled=(hol_flights == 0),
                key="fam_fdist",
            )
            recycles = st.checkbox("We recycle & compost food scraps regularly", value=True, key="fam_rec")

        if st.button("Calculate our family footprint →", type="primary", use_container_width=True, key="fam_build"):
            items = []
            # 1. Home electricity
            if elec_kwh > 0:
                el = calc.electricity_consumption(
                    elec_kwh, cc_key,
                    method="market_based" if green_home else "location_based",
                    renewable_pct=100.0 if green_home else 0.0,
                ).to_dict()
                el["category"] = f"Home electricity ({elec_kwh:,.0f} kWh/yr)"
                items.append(el)

            # 2. Home heating based on selected heating system
            if heating in ("heat_pump", "electricity"):
                ht = calc.electricity_consumption(
                    est_heat_kwh, cc_key,
                    method="market_based" if green_home else "location_based",
                    renewable_pct=100.0 if green_home else 0.0,
                ).to_dict()
                ht["category"] = f"Home heating ({heating.replace('_', ' ')})"
                items.append(ht)
            elif heating == "natural_gas":
                gas_m3 = est_heat_kwh / 10.5
                ht = calc.fuel_combustion(FuelType.NATURAL_GAS, gas_m3).to_dict()
                ht["category"] = f"Home heating (gas, ~{gas_m3:,.0f} m³/yr)"
                items.append(ht)
            elif heating == "heating_oil":
                oil_l = est_heat_kwh / 10.0
                ht = calc.fuel_combustion(FuelType.HEATING_OIL, oil_l).to_dict()
                ht["category"] = f"Home heating (oil, ~{oil_l:,.0f} L/yr)"
                items.append(ht)
            elif heating == "wood_pellets":
                wood_kg = est_heat_kwh / 4.8
                ht = calc.fuel_combustion(FuelType.WOOD_PELLETS, wood_kg).to_dict()
                ht["category"] = f"Home heating (wood pellets, ~{wood_kg:,.0f} kg/yr)"
                items.append(ht)

            # 3. Age-weighted family food & groceries
            items.append(calc.diet(fam_diet, fam["food_equivalents"]).to_dict())

            # 4. Family car & school runs (total vehicle emissions, occupancy=1 so household bears full car emissions)
            if car_map[car_lbl] and car_km > 0:
                vc = calc.vehicle_km(car_map[car_lbl], car_km, occupancy=1).to_dict()
                vc["category"] = f"Family car & school runs ({car_km:,.0f} km/yr)"
                items.append(vc)

            # 5. Family holiday flights
            if hol_flights > 0 and hol_dist > 0:
                fl_pax = max(1, fam["headcount"] - st.session_state.fam_toddlers_0_5)  # toddlers <2 often lap, still count conservative seats
                fl_pax = max(fl_pax, fam["counts"]["adult"])
                fl = calc.flight(hol_dist, fl_pax, FlightClass.ECONOMY, trips_per_year=int(hol_flights) * 2).to_dict()
                fl["category"] = f"Family holidays ({fl_pax} seats × {hol_flights} return trip{'s' if hol_flights > 1 else ''})"
                items.append(fl)

            # 6. Goods, toys, clothing (age-weighted)
            items.append(calc.lifestyle_goods(fam_goods, fam["adult_equivalents"]).to_dict())

            # 7. Household waste
            waste_kg = fam["headcount"] * (210.0 if recycles else 360.0)
            ws = calc.waste(waste_kg, "recycled" if recycles else "mixed").to_dict()
            ws["category"] = f"Household bins ({waste_kg:,.0f} kg/yr, {'recycling' if recycles else 'mixed'})"
            items.append(ws)

            st.session_state.sources = items
            st.session_state.report = None
            st.session_state.ai_report = None
            st.success("Family footprint calculated! Review items on the right or continue to your Family Report.")
            st.rerun()

    with t_detail:
        c1, c2 = st.columns(2)
        with c1:
            ex_km = st.number_input("Add extra car / school-run km/yr", 0.0, value=3000.0, step=200.0, key="fd_km")
            ex_v = st.selectbox("Vehicle", ["car_petrol_medium", "car_diesel_medium", "car_electric", "bus", "train_intercity"], key="fd_v")
            if st.button("Add Extra Mobility", type="primary", key="fd_add_v", disabled=ex_km <= 0):
                if add_src(calc.vehicle_km(ex_v, ex_km, 1), annualize=False):
                    st.rerun()
        with c2:
            ex_fl_km = st.number_input("Add extra flight distance (one-way km)", 0.0, value=1200.0, step=100.0, key="fd_fkm")
            ex_fl_pax = st.number_input("Family members flying", 1, value=fam["headcount"], key="fd_fpax")
            if st.button("Add Extra Flight", type="primary", key="fd_add_f", disabled=ex_fl_km <= 0):
                if add_src_flight(calc.flight(ex_fl_km, int(ex_fl_pax), FlightClass.ECONOMY, trips_per_year=2), 2):
                    st.rerun()

    with t_file:
        _render_file_importer(cname, cc_key)


def render() -> None:
    calc = get_calc()
    profile = get_profile_context()
    utype = profile["user_type"]
    cc_key = profile["country_code"]
    cname = profile["country_name"]

    left, right = st.columns([3.1, 1.9], gap="large")

    with left:
        # Context bar
        gi_str = f"{ELECTRICITY_FACTORS.get(cc_key, 0.445) * 1000:.0f} gCO₂e/kWh"
        extra_chip = ""
        if utype == "company":
            extra_chip = f'<span class="ctxi">{ico("briefcase", 13, "var(--t2)")} <strong>{profile["sector"]}</strong> · {profile["employees_count"]} FTE · ${profile["revenue_musd"]:.1f}M</span>'
        elif utype == "family":
            fam = CO2Calculator.family_adult_equivalents(profile["adults"], profile["teens_13_17"], profile["children_6_12"], profile["toddlers_0_5"])
            extra_chip = f'<span class="ctxi">{ico("family", 13, "var(--t2)")} <strong>{fam["headcount"]} members</strong> ({fam["adult_equivalents"]} adult-eq) · {profile["home_sqm"]} m²</span>'
        else:
            extra_chip = f'<span class="ctxi">{ico("sliders", 13, "var(--t2)")} {"Advanced meter mode" if profile["ind_advanced"] else "Quick estimate mode"}</span>'

        st.markdown(
            f'<div class="ctxbar">'
            f'<span class="ctxi">{ico("map-pin", 13, "var(--brand)")} <strong>{cname}</strong> ({gi_str})</span>'
            f"{extra_chip}"
            f'<span class="ctxi">{ico("clock", 13, "var(--t2)")} {profile["year"]}</span>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if utype == "company":
            _render_company_entry(calc, cc_key, cname)
        elif utype == "family":
            _render_family_entry(calc, cc_key, cname)
        else:
            _render_individual_entry(calc, cc_key, cname)

    # ── Right Panel: Live Running Total & Sources ─────────────────────────────
    with right:
        n = len(st.session_state.sources)
        total = sum(x["value_kgco2e"] for x in st.session_state.sources)
        st.markdown(
            f'<div style="font-size:.8rem;font-weight:700;color:var(--t2);margin-bottom:7px">'
            f'{ico("bar-chart", 14, "var(--brand)")} &nbsp;Added sources ({n})</div>',
            unsafe_allow_html=True,
        )
        if not st.session_state.sources:
            st.markdown(
                f'<div class="empty"><div style="margin-bottom:8px">{ico("file", 24, "var(--brd2)")}</div>'
                "No entries yet.<br>Fill out the form on the left or upload a file.</div>",
                unsafe_allow_html=True,
            )
        else:
            ctx = profile_climate_ctx(total, profile)
            if utype == "company":
                sub = f"{ctx['corp']['tco2e_per_employee']} t/FTE · {ctx['corp']['vs_sector_pct']:.0f}% of {profile['sector']} avg"
            elif utype == "family":
                sub = f"{ctx['pct_budget']:.0f}% of age-adjusted family 1.5°C budget ({ctx['budget_kg']/1000:.1f} t)"
            else:
                sub = f"{ctx['pct_budget']:.0f}% of 2.5 tCO₂e target · {cname} avg: {ctx['country_avg_kg']/1000:.1f} t"

            st.markdown(
                f'<div class="rtot"><div class="rtlbl">Running annual total</div>'
                f'<div class="rtval">{fmt(total)}</div>'
                f'<div class="rtsub">{sub}</div></div>',
                unsafe_allow_html=True,
            )
            if n <= 12:
                for i, src in enumerate(st.session_state.sources):
                    cc2, cd = st.columns([5, 1])
                    with cc2:
                        st.markdown(
                            f'<div class="scard"><div class="scrow">'
                            f'<div><div class="sclbl">{src["category"][:42]}</div>'
                            f'<div style="margin-top:3px">{spill(src["scope"])}</div></div>'
                            f'<div class="scval">{fmt(src["value_kgco2e"])}</div>'
                            f"</div></div>",
                            unsafe_allow_html=True,
                        )
                    with cd:
                        if st.button("✕", key=f"d_{i}", help="Remove", type="secondary"):
                            st.session_state.sources.pop(i)
                            st.session_state.report = None
                            st.session_state.ai_report = None
                            st.rerun()
            else:
                st.dataframe(
                    pd.DataFrame([
                        {"Category": s["category"][:36], "Scope": s["scope"], "kgCO₂e": round(s["value_kgco2e"], 1)}
                        for s in st.session_state.sources
                    ]),
                    hide_index=True,
                    height=260,
                )

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='stick'>", unsafe_allow_html=True)
        if st.session_state.sources:
            ca, cb = st.columns(2)
            with ca:
                if st.button("Review & report →", type="primary", use_container_width=True):
                    st.session_state.step = 2
                    st.rerun()
            with cb:
                if st.button("Clear all", type="secondary", use_container_width=True):
                    st.session_state.sources = []
                    st.session_state.report = None
                    st.session_state.ai_report = None
                    st.rerun()
        else:
            st.button("Review & report →", type="primary", disabled=True, use_container_width=True)
        if st.button("← Back to setup", type="secondary", use_container_width=True, key="back0"):
            st.session_state.step = 0
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
