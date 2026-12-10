"""
ui/components/step2_review.py — Review sources + trigger report generation.
"""
import streamlit as st
import pandas as pd

from ui.utils.icons    import ico
from ui.utils.helpers  import fmt, scope_label
from ui.utils.ai_prompt import run_ai, has_ai
from ui.utils.backend_api import calculate_report, health_check, get_backend_base_url


def render() -> None:
    if not st.session_state.sources:
        st.markdown('<div class="bwn">No sources added yet.</div>', unsafe_allow_html=True)
        if st.button("← Go back"):
            st.session_state.step = 1
            st.rerun()
        return

    utype  = st.session_state.user_type or "company"
    cname  = st.session_state.user_country
    sector = st.session_state.user_sector
    size   = st.session_state.user_size
    obj    = st.session_state.user_objective
    HAS_AI = has_ai()
    health = health_check()

    st.markdown(
        f'<h2 style="font-size:1.1rem;font-weight:700;color:var(--t1);margin-bottom:6px">'
        f'Review — {st.session_state.company} · {st.session_state.year}</h2>'
        f'<div class="ctxbar">'
        f'<span class="ctxi">{ico("person",13,"var(--t2)")} &nbsp;<strong>{utype.capitalize()}</strong></span>'
        f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;<strong>{cname}</strong></span>'
        f'{"<span class=ctxi>" + ico("briefcase",13,"var(--t2)") + " &nbsp;<strong>" + sector + "</strong> · " + size + "</span>" if utype == "company" else ""}'
        f'<span class="ctxi">{ico("target",13,"var(--t2)")} &nbsp;{obj}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not health.get("ok"):
        st.markdown(
            f'<div class="ber">Backend unreachable at <code>{get_backend_base_url()}</code>. '
            f'Request URL: <code>{health.get("url")}</code>. '
            f'Error: {health.get("error", health.get("body", "unknown error"))}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="binf">Backend connected: <code>{health.get("url")}</code> '
            f'(HTTP {health.get("status_code")})</div>',
            unsafe_allow_html=True,
        )

    # Sources table
    def color_emission(v: str) -> str:
        m = {
            "Direct emissions": "color:var(--s1c)", "Vehicle & heating":    "color:var(--s1c)",
            "Purchased energy": "color:var(--s2c)", "Electricity & energy": "color:var(--s2c)",
            "Value chain":      "color:var(--s3c)", "Travel & activities":  "color:var(--s3c)",
        }
        return m.get(v, "")

    rows = [{"Category": s["category"], "Emission type": scope_label(s["scope"], utype)[1], "kgCO₂e": round(s["value_kgco2e"], 2)} for s in st.session_state.sources]
    df = pd.DataFrame(rows)
    st.dataframe(df.style.map(color_emission, subset=["Emission type"]), hide_index=True, height=min(360, 42+len(rows)*33))

    total = sum(s["value_kgco2e"] for s in st.session_state.sources)
    pct_p = total / 2500 * 100
    st.markdown(
        f'<div style="background:var(--blt);border:1px solid rgba(26,92,53,.2);border-radius:10px;'
        f'padding:12px 16px;margin:9px 0;display:flex;justify-content:space-between;align-items:center">'
        f'<span style="font-size:.82rem;font-weight:600;color:var(--brand)">Total · {len(rows)} sources</span>'
        f'<div style="text-align:right">'
        f'<div style="font-family:DM Mono;font-size:1.15rem;font-weight:500;color:var(--brand)">{fmt(total)}</div>'
        f'<div style="font-size:.68rem;color:var(--brand);opacity:.75">{pct_p:.0f}% of Paris 1.5°C budget</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    if not HAS_AI:
        st.markdown(
            f'<div class="binf">{ico("sparkle",13,"var(--s3c)")} &nbsp;'
            f'Set <code>OPENROUTER_API_KEY</code> or <code>OPENAI_API_KEY</code> in <code>.env</code> '
            f'to enable the AI narrative report.</div>',
            unsafe_allow_html=True,
        )

    cb1, cb2 = st.columns(2)
    with cb1:
        if st.button("← Edit sources", type="secondary"):
            st.session_state.step = 1
            st.rerun()
    with cb2:
        btn_lbl = "Generate AI report" if HAS_AI else "Generate report"
        if st.button(btn_lbl, type="primary"):
            with st.spinner("Calculating emissions via backend API…"):
                try:
                    api_result = calculate_report(
                        st.session_state.sources,
                        st.session_state.company,
                        st.session_state.year,
                    )
                except Exception as e:
                    st.session_state.backend_debug = {
                        "request_url": f"{get_backend_base_url()}/api/v1/calculate/",
                        "error": str(e),
                    }
                    st.error(f"Backend calculation failed: {e}")
                    return

                st.session_state.report = api_result["report"]
                st.session_state.backend_debug = api_result["debug"]
                if st.session_state.backend_debug.get("unmapped_sources"):
                    st.warning(
                        "Some sources could not be mapped to backend payload and were skipped: "
                        + ", ".join(st.session_state.backend_debug["unmapped_sources"])
                    )

            if HAS_AI:
                with st.spinner("AI writing report… (30–60 s)"):
                    try:
                        st.session_state.ai_report = run_ai(
                            st.session_state.report, utype,
                            st.session_state.company, st.session_state.year,
                            sector, size, cname, obj,
                        )
                    except Exception as e:
                        st.session_state.ai_report = f"AI failed: {e}"

            st.session_state.step = 3
            st.rerun()

    if st.session_state.get("backend_debug"):
        with st.expander("Backend request debug", expanded=False):
            st.json(st.session_state.backend_debug)
