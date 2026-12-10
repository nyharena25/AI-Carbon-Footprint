"""
ui/components/step1_sources.py — Data entry forms.

Key fix: Flights use trips_per_year (discrete events), NOT period_mult().
All other sources use period_mult() for monthly/daily annualisation.
Anti-duplicate guard via _last_added_hash in session state.
"""
import io
import streamlit as st
import pandas as pd

from ui.utils.icons import ico
from ui.utils.helpers import add_src, add_src_flight, fmt, period_mult, spill
from ui.utils.session import get_calc, get_vocab
from ui.utils.validators import paged_table, parse_csv, parse_pdf

try:
    from src.models.co2_calculator import (
        FuelType, FlightClass, CloudProvider, ELECTRICITY_FACTORS
    )
    _CALC_OK = True
except ImportError:
    FuelType = FlightClass = CloudProvider = None
    ELECTRICITY_FACTORS = {}
    _CALC_OK = False


def render() -> None:
    calc   = get_calc()
    utype  = st.session_state.user_type or "company"
    cc_key = st.session_state.user_country_code
    cname  = st.session_state.user_country

    if not calc or not _CALC_OK:
        st.error("Cannot load CO2Calculator — check src/models/co2_calculator.py")
        return

    left, right = st.columns([3, 2], gap="large")

    with left:
        # Context bar
        type_icon = {"company":"building","individual":"person","family":"family"}.get(utype,"person")
        gi_str = f'{ELECTRICITY_FACTORS.get(cc_key,0)*1000:.0f} gCO₂/kWh' if cc_key in ELECTRICITY_FACTORS else ""
        _, p_lbl, _ = period_mult()
        period_badge = {"annual":"Annual","monthly":"Monthly","daily":"Daily"}.get(st.session_state.user_period,"Annual")
        st.markdown(
            f'<div class="ctxbar">'
            f'<span class="ctxi">{ico(type_icon,13,"var(--t2)")} &nbsp;<strong>{utype.capitalize()}</strong></span>'
            f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;<strong>{cname}</strong>'
            f'{"<span style=font-family:DM Mono;font-size:.7rem;color:var(--brand)> " + gi_str + "</span>" if gi_str else ""}</span>'
            f'<span class="ctxi">{ico("briefcase",13,"var(--t2)")} &nbsp;{st.session_state.company} · {st.session_state.year}</span>'
            f'<span class="ctxi">{ico("clock",13,"var(--brand)")} &nbsp;'
            f'<span class="gibadge" style="font-size:.7rem;padding:2px 8px">{period_badge} data</span></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # File import
        with st.expander("  Import from file  (CSV / Excel / PDF)", expanded=False):
            st.markdown(
                f'<div class="tip">{ico("file",13,"var(--brand)")} &nbsp;'
                f'Files validated before processing. Grid factor for <strong>{cname}</strong> '
                f'applied automatically to kWh columns. Max 50 MB.</div>',
                unsafe_allow_html=True,
            )
            uploaded = st.file_uploader("file", type=["csv","xlsx","xls","pdf"], label_visibility="collapsed")
            if uploaded:
                if len(uploaded.getvalue()) > 50*1024*1024:
                    st.error("File too large — max 50 MB.")
                else:
                    fb = uploaded.getvalue()
                    name = uploaded.name.lower()
                    with st.spinner("Validating…"):
                        if name.endswith(".pdf"):
                            result = parse_pdf(fb)
                        elif name.endswith((".xlsx",".xls")):
                            try:
                                df_x = pd.read_excel(io.BytesIO(fb))
                                result = parse_csv(df_x.to_csv(index=False).encode(), name)
                            except Exception as e:
                                result = {"error": str(e), "entries": [], "df": None}
                        else:
                            result = parse_csv(fb, name)

                    val = result.get("validation", {})
                    if val:
                        sc = val.get("score", 0)
                        badge = "vbadge-ok" if sc>=70 else "vbadge-wn" if sc>=45 else "vbadge-er"
                        lbl   = "✓ Valid" if sc>=70 else "⚠ Partial" if sc>=45 else "✕ Refused"
                        st.markdown(
                            f'<span class="{badge}">{lbl}</span> '
                            f'<span style="font-size:.73rem;color:var(--t2)">{sc}/100 — {val.get("reason","")}</span>',
                            unsafe_allow_html=True,
                        )
                    if result.get("error"):
                        st.markdown(f'<div class="ber">{result["error"]}</div>', unsafe_allow_html=True)
                    else:
                        entries = result["entries"]
                        stats = result.get("stats", {})
                        dfr = result.get("df")
                        st.markdown(
                            f'<div class="bok">{ico("check",13,"var(--ok)")} &nbsp;'
                            f'<strong>{len(entries):,}</strong> entries — <strong>{fmt(stats.get("total_kgco2e",0))}</strong></div>',
                            unsafe_allow_html=True,
                        )
                        if dfr is not None and not dfr.empty:
                            paged_table(dfr, entries, stats)
                        elif entries:
                            st.dataframe(
                                pd.DataFrame([{"Category":e["category"][:50],"Scope":e["scope"],"kgCO₂e":round(e["value_kgco2e"],2)} for e in entries[:100]]),
                                hide_index=True, height=180,
                            )
                        im = (
                            st.radio("Import as", ["Sum all → 1 entry", "By scope (up to 3 entries)", f"All {len(entries):,} entries"], horizontal=True)
                            if len(entries) > 500 else f"All {len(entries):,} entries"
                        )
                        if st.button("Import", type="primary", key="imp_btn"):
                            if "Sum all" in im:
                                st.session_state.sources.append({"value_kgco2e":sum(e["value_kgco2e"] for e in entries),"scope":3,"category":f"Import: {uploaded.name}","unit":"kgCO₂e","metadata":{"source":"file","rows":len(entries)}})
                            elif "scope" in im:
                                for sc2 in [1,2,3]:
                                    se = [e for e in entries if e["scope"]==sc2]
                                    if se:
                                        st.session_state.sources.append({"value_kgco2e":sum(e["value_kgco2e"] for e in se),"scope":sc2,"category":f"Import S{sc2}: {uploaded.name}","unit":"kgCO₂e","metadata":{"rows":len(se)}})
                            else:
                                for e in entries:
                                    st.session_state.sources.append(e)
                            st.session_state.report = None
                            st.session_state.ai_report = None
                            st.success(f"Imported {len(entries):,} entries.")
                            st.rerun()

        # Manual source forms
        st.markdown("<div class='stitle'>Add source</div>", unsafe_allow_html=True)
        all_cats = ["Electricity","Fuel combustion","Flight","Ground transport","Cloud compute","Waste"]
        vis_cats = [c for c in all_cats if get_vocab(c) is not None]
        src_type = st.radio(
            "cat", vis_cats, horizontal=True, label_visibility="collapsed",
            format_func=lambda x: (get_vocab(x) or ("",))[0].split(" — ")[0],
        )
        vocab = get_vocab(src_type)
        if vocab:
            _, tip = vocab
            st.markdown(f'<div class="tip">{tip}</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

        # Period-aware defaults for manual source entries
        period_defaults = {
            "daily": 5.0,
            "monthly": 10.0,
            "annual": 100.0,
        }
        source_default_value = period_defaults.get(st.session_state.user_period, 100.0)

        # ── Electricity ────────────────────────────────────────────────────────
        if src_type == "Electricity":
            c1, c2 = st.columns([2, 1])
            with c1:
                kwh = st.number_input("Energy (kWh)", 0.0, value=source_default_value, step=5.0,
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
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("zap",12,"var(--brand)")} &nbsp;{kwh:,.0f} kWh · {cname}' + _per +
                f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',
                unsafe_allow_html=True,
            )
            if mult > 1:
                st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source", type="primary", key="ae", disabled=(kwh <= 0)):
                if add_src(r):
                    st.success(f"Added {fmt(annualised)}")
                    st.rerun()

        # ── Fuel combustion ────────────────────────────────────────────────────
        elif src_type == "Fuel combustion":
            FUELS = {"Petrol / Gasoline":("petrol","litres"),"Diesel":("diesel","litres"),"Natural Gas":("natural_gas","m³"),"LPG":("lpg","litres"),"Coal":("coal","kg"),"Heating Oil":("heating_oil","litres")}
            c1, c2 = st.columns(2)
            with c1:
                fl = st.selectbox("Fuel type", list(FUELS.keys()))
            fk, unit = FUELS[fl]
            with c2:
                qty = st.number_input(f"Quantity ({unit})", 0.0, value=source_default_value, step=5.0)
            r = calc.fuel_combustion(FuelType(fk), qty)
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("flame",12,"var(--brand)")} &nbsp;{qty:,.0f} {unit} · {fl}' + _per +
                f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',
                unsafe_allow_html=True,
            )
            if mult > 1:
                st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source", type="primary", key="af", disabled=(qty <= 0)):
                if add_src(r):
                    st.success(f"Added {fmt(annualised)}")
                    st.rerun()

        # ── Flight — FIXED: trips/year, NOT period multiplier ──────────────────
        elif src_type == "Flight":
            st.markdown(
                f'<div class="tip" style="background:var(--s3l);border-color:var(--s3c)">'
                f'{ico("plane",12,"var(--s3c)")} &nbsp;'
                f'<strong>Flights are entered as events per year</strong>, not by period. '
                f'Enter the distance of <em>one trip</em> and how many times per year you make it. '
                f'The period mode (monthly/daily) does not apply to flights.</div>',
                unsafe_allow_html=True,
            )
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                km = st.number_input("Distance per trip (km)", 0.0, value=0.0, step=100.0, help="Paris→NYC ≈ 5,840 km one way.")
            with c2:
                pax = st.number_input("Passengers", 1, value=1)
            with c3:
                cls = st.selectbox("Cabin", ["Economy","Business","First"])
            with c4:
                trips = st.number_input("Trips / year", 1, value=1, step=1, help="Round trips count as 2. Example: 2 round trips = 4.")
            haul = "short" if km<1500 else "medium" if km<3500 else "long"
            r = calc.flight(km, pax, FlightClass(cls.lower()))
            annual_total = r.value_kgco2e * trips
            st.markdown(
                f'<div class="prev">'
                f'<span class="prevl">{ico("plane",12,"var(--brand)")} &nbsp;{km:,.0f} km · {pax} pax · {cls} ({haul}) × {trips} trips/yr</span>'
                f'<span class="prevv">{fmt(annual_total)} /yr</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if trips > 1:
                st.markdown(
                    f'<div class="tip" style="font-size:.72rem">'
                    f'{ico("repeat",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} per trip × {trips} trips = <strong>{fmt(annual_total)} / year</strong>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            if st.button("Add source", type="primary", key="afl", disabled=(km <= 0)):
                if add_src_flight(r, trips):
                    st.success(f"Added {fmt(annual_total)} /yr")
                    st.rerun()

        # ── Ground transport ───────────────────────────────────────────────────
        elif src_type == "Ground transport":
            VEHS = {"Car · Petrol medium":"car_petrol_medium","Car · Petrol large":"car_petrol_large","Car · Diesel medium":"car_diesel_medium","Car · Electric":"car_electric","Motorcycle":"motorcycle","Bus":"bus","Train · intercity":"train_intercity","Train · TGV":"train_tgv","Metro":"metro"}
            c1, c2, c3 = st.columns(3)
            with c1:
                vl = st.selectbox("Vehicle", list(VEHS.keys()))
            with c2:
                vkm = st.number_input("km", 0.0, value=source_default_value, step=5.0)
            with c3:
                occ = st.number_input("Occupants", 1, value=1)
            try:
                r = calc.vehicle_km(VEHS[vl], vkm, occ)
                mult, p_lbl, p_unit = period_mult()
                annualised = r.value_kgco2e * mult
                _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
                _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
                st.markdown(
                    f'<div class="prev"><span class="prevl">{ico("car",12,"var(--brand)")} &nbsp;{vkm:,.0f} km · {vl}' + _per +
                    f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',
                    unsafe_allow_html=True,
                )
                if mult > 1:
                    st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
                if st.button("Add source", type="primary", key="at", disabled=(vkm <= 0)):
                    if add_src(r):
                        st.success(f"Added {fmt(annualised)}")
                        st.rerun()
            except ValueError as e:
                st.error(str(e))

        # ── Cloud compute ──────────────────────────────────────────────────────
        elif src_type == "Cloud compute":
            PROVS = {"AWS":"aws","Google Cloud (GCP)":"gcp","Microsoft Azure":"azure","Generic":"generic"}
            GPUS  = {"None":None,"T4 (70W)":"t4","V100 (250W)":"v100","A100 (400W)":"a100","H100 (700W)":"h100"}
            c1, c2 = st.columns(2)
            with c1:
                pl    = st.selectbox("Provider", list(PROVS.keys()))
                cpu_h = st.number_input("CPU hours", 0.0, value=0.0, step=1.0)
            with c2:
                gl    = st.selectbox("GPU type", list(GPUS.keys()))
                gpu_h = st.number_input("GPU hours", 0.0, value=0.0, step=1.0, disabled=(gl=="None"))
            r = calc.cloud_compute(CloudProvider(PROVS[pl]), cpu_hours=cpu_h, gpu_type=GPUS[gl], gpu_hours=gpu_h if GPUS[gl] else 0)
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("cloud",12,"var(--brand)")} &nbsp;{pl} · {cpu_h:.0f}h CPU{f" + {gpu_h:.0f}h {gl}" if GPUS[gl] else ""}' + _per +
                f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',
                unsafe_allow_html=True,
            )
            if mult > 1:
                st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source", type="primary", key="ac", disabled=(cpu_h <= 0 and gpu_h <= 0)):
                if add_src(r):
                    st.success(f"Added {fmt(annualised)}")
                    st.rerun()

        # ── Waste ──────────────────────────────────────────────────────────────
        elif src_type == "Waste":
            WASTES = {"Mixed waste":"mixed","Paper / cardboard":"paper","Food waste":"food","Plastic":"plastic","Electronic waste":"electronic","Glass":"glass","Metal":"metal"}
            c1, c2 = st.columns(2)
            with c1:
                wl = st.selectbox("Waste type", list(WASTES.keys()))
            with c2:
                wkg = st.number_input("kg", 0.0, value=source_default_value, step=5.0)
            r = calc.waste(wkg, WASTES[wl])
            mult, p_lbl, p_unit = period_mult()
            annualised = r.value_kgco2e * mult
            _per = f' <span style="font-size:.7rem;opacity:.7">per {p_unit}</span>' if mult > 1 else ""
            _yr  = '<span style="font-size:.7rem;opacity:.7"> /yr</span>' if mult > 1 else ""
            st.markdown(
                f'<div class="prev"><span class="prevl">{ico("trash",12,"var(--brand)")} &nbsp;{wkg:,.0f} kg · {wl}' + _per +
                f'</span><span class="prevv">{fmt(annualised)}' + _yr + '</span></div>',
                unsafe_allow_html=True,
            )
            if mult > 1:
                st.markdown(f'<div class="tip" style="font-size:.72rem">{ico("clock",11,"var(--brand)")} &nbsp;{fmt(r.value_kgco2e)} × {mult} ({p_lbl}) = <strong>{fmt(annualised)} / year</strong></div>', unsafe_allow_html=True)
            if st.button("Add source", type="primary", key="aw", disabled=(wkg <= 0)):
                if add_src(r):
                    st.success(f"Added {fmt(annualised)}")
                    st.rerun()

    # ── Right panel ────────────────────────────────────────────────────────────
    with right:
        n     = len(st.session_state.sources)
        total = sum(x["value_kgco2e"] for x in st.session_state.sources)
        st.markdown(
            f'<div style="font-size:.78rem;font-weight:600;color:var(--t2);margin-bottom:7px">'
            f'{ico("bar-chart",13,"var(--t2)")} &nbsp;Sources ({n})</div>',
            unsafe_allow_html=True,
        )
        if not st.session_state.sources:
            st.markdown(
                f'<div class="empty"><div style="margin-bottom:7px">{ico("file",22,"var(--brd2)")}</div>'
                f'No sources yet.<br>Add data on the left or import a file.</div>',
                unsafe_allow_html=True,
            )
        else:
            pct_p = total / 2500 * 100
            st.markdown(
                f'<div class="rtot"><div class="rtlbl">Running total</div>'
                f'<div class="rtval">{fmt(total)}</div>'
                f'<div class="rtsub">{pct_p:.0f}% of Paris 1.5°C annual budget</div></div>',
                unsafe_allow_html=True,
            )
            if n <= 13:
                for i, src in enumerate(st.session_state.sources):
                    cat_icon = next((v for k,v in {"electricity":"zap","fuel":"flame","flight":"plane","transport":"car","cloud":"cloud","waste":"trash"}.items() if k in src["category"].lower()), "leaf")
                    cc2, cd = st.columns([5, 1])
                    with cc2:
                        st.markdown(
                            f'<div class="scard"><div class="scrow">'
                            f'<div><div class="sclbl">{ico(cat_icon,11,"var(--t3)")} &nbsp;{src["category"][:44]}</div>'
                            f'<div style="margin-top:2px">{spill(src["scope"])}</div></div>'
                            f'<div class="scval">{fmt(src["value_kgco2e"])}</div>'
                            f'</div></div>',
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
                    pd.DataFrame([{"Category":s["category"][:38],"Scope":s["scope"],"kgCO₂e":round(s["value_kgco2e"],1)} for s in st.session_state.sources]),
                    hide_index=True, height=260,
                )

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='stick'>", unsafe_allow_html=True)
        if st.session_state.sources:
            ca, cb = st.columns(2)
            with ca:
                if st.button("Review & analyse  →", type="primary", use_container_width=True):
                    st.session_state.step = 2
                    st.rerun()
            with cb:
                if st.button("Clear all", type="secondary", use_container_width=True):
                    st.session_state.sources = []
                    st.session_state.report  = None
                    st.session_state.ai_report = None
                    st.rerun()
        else:
            st.button("Review & analyse  →", type="primary", disabled=True, use_container_width=True)
        if st.button("← Edit profile", type="secondary", use_container_width=True, key="back0"):
            st.session_state.step = 0
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
