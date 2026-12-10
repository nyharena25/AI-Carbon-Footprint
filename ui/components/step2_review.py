"""
ui/components/step2_review.py — Fast review table (fixed hex styling) & report generation.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.utils.ai_prompt import has_ai, run_ai
from ui.utils.backend_api import calculate_report, get_backend_base_url, health_check
from ui.utils.helpers import fmt, profile_climate_ctx, scope_hex_color, scope_label
from ui.utils.icons import ico
from ui.utils.session import get_profile_context


def render() -> None:
    if not st.session_state.sources:
        st.markdown('<div class="bwn">No emission sources added yet.</div>', unsafe_allow_html=True)
        if st.button("← Go back"):
            st.session_state.step = 1
            st.rerun()
        return

    profile = get_profile_context()
    utype = profile["user_type"]
    cname = profile["country_name"]
    live_ai = has_ai()
    health = health_check()

    st.markdown(
        f'<div class="anim-in">'
        f'<h2 style="font-size:1.18rem;font-weight:700;color:var(--t1);margin-bottom:6px">'
        f'Review — {profile["company"]} · {profile["year"]}</h2>'
        f'<div class="ctxbar">'
        f'<span class="ctxi">{ico("map-pin", 13, "var(--brand)")} <strong>{cname}</strong></span>'
        f'<span class="ctxi">{ico("sliders", 13, "var(--t2)")} <strong>{utype.capitalize()}</strong> profile</span>'
        f'<span class="ctxi">{ico("bar-chart", 13, "var(--t2)")} <strong>{len(st.session_state.sources)}</strong> sources</span>'
        f"</div></div>",
        unsafe_allow_html=True,
    )

    if health.get("ok"):
        st.markdown(
            f'<div class="bok">{ico("check", 13, "var(--ok)")} &nbsp;'
            f'FastAPI engine connected at <code>{get_backend_base_url()}</code> (HTTP {health.get("status_code")})</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="binf">{ico("zap", 13, "var(--s3c)")} &nbsp;'
            f"FastAPI server offline ({get_backend_base_url()}) — will run accurate local GHG calculation automatically.</div>",
            unsafe_allow_html=True,
        )

    # Sources review table — uses real HEX colors so Streamlit canvas renders cleanly!
    rows = [
        {
            "Category": s["category"],
            "Emission type": scope_label(s["scope"], utype)[1],
            "kgCO₂e": round(float(s["value_kgco2e"]), 2),
            "tCO₂e": round(float(s["value_kgco2e"]) / 1000.0, 4),
        }
        for s in st.session_state.sources
    ]
    df = pd.DataFrame(rows)
    st.dataframe(
        df.style.map(scope_hex_color, subset=["Emission type"]),
        hide_index=True,
        use_container_width=True,
        height=min(360, 44 + len(rows) * 35),
    )

    total = sum(float(s["value_kgco2e"]) for s in st.session_state.sources)
    ctx = profile_climate_ctx(total, profile)
    if utype == "company":
        bench_line = f"{ctx['corp']['tco2e_per_employee']} tCO₂e/FTE · {ctx['corp']['vs_sector_pct']:.0f}% of {profile['sector']} sector benchmark"
    elif utype == "family":
        bench_line = f"{ctx['pct_budget']:.0f}% of age-adjusted family 1.5°C budget ({ctx['budget_kg']/1000:.2f} t/yr)"
    else:
        bench_line = f"{ctx['pct_budget']:.0f}% of 2.5 tCO₂e target · {cname} avg: {ctx['country_avg_kg']/1000:.1f} t/yr"

    st.markdown(
        f'<div style="background:var(--blt);border:1px solid var(--brd);border-radius:var(--r);'
        f'padding:14px 18px;margin:10px 0;display:flex;justify-content:space-between;align-items:center">'
        f'<span style="font-size:.85rem;font-weight:700;color:var(--brand)">Total · {len(rows)} sources</span>'
        f'<div style="text-align:right">'
        f'<div style="font-family:DM Mono;font-size:1.22rem;font-weight:600;color:var(--brand)">{fmt(total)}</div>'
        f'<div style="font-size:.72rem;color:var(--t2)">{bench_line}</div>'
        f"</div></div>",
        unsafe_allow_html=True,
    )

    advisor_note = (
        "Live AI Advisor enabled (OpenRouter / OpenAI) — tailored narrative will be generated."
        if live_ai
        else "Built-in Advisory Engine active — full tailored report generated immediately (add OPENROUTER_API_KEY or OPENAI_API_KEY in .env for live LLM mode)."
    )
    st.markdown(
        f'<div class="tip">{ico("sparkle", 13, "var(--brand)")} &nbsp;{advisor_note}</div>',
        unsafe_allow_html=True,
    )

    cb1, cb2 = st.columns(2)
    with cb1:
        if st.button("← Edit sources", type="secondary", use_container_width=True):
            st.session_state.step = 1
            st.rerun()
    with cb2:
        btn_lbl = {
            "company": "Generate Executive & Legal Report →",
            "individual": "Show My Verdict & Savings Plan →",
            "family": "Generate Our Family Report →",
        }[utype]
        if st.button(btn_lbl, type="primary", use_container_width=True):
            with st.spinner("Computing 2024–2025 GHG inventory…"):
                try:
                    api_result = calculate_report(
                        st.session_state.sources,
                        profile["company"],
                        profile["year"],
                    )
                except Exception as e:
                    st.session_state.backend_debug = {
                        "request_url": f"{get_backend_base_url()}/api/v1/calculate/",
                        "error": str(e),
                    }
                    st.error(f"Calculation failed: {e}")
                    return

                st.session_state.report = api_result["report"]
                st.session_state.backend_debug = api_result["debug"]

            with st.spinner("Preparing tailored advisor report…"):
                narrative, src_lbl = run_ai(st.session_state.report, profile)
                st.session_state.ai_report = narrative
                st.session_state.ai_source = src_lbl
                st.session_state.advisor_chat = []

            st.session_state.step = 3
            st.rerun()

    if st.session_state.get("backend_debug"):
        with st.expander("Calculation & API debug details", expanded=False):
            st.json(st.session_state.backend_debug)
