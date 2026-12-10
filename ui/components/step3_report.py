"""
ui/components/step3_report.py — Three distinct profile-tailored carbon reports:
  1. Company    : Executive & Legal Report (GHG Sankey, SBTi 1.5°C & Carbon Risk chart,
                  CSRD/ISO 14064-1/CBAM legal risk register, abatement roadmap, AI Advisor)
  2. Individual : Simple Good/Bad Verdict, User Benefits First ($$ saved, health, time),
                  clean visual charts, 30-day action plan, friendly AI Coach
  3. Family     : Age-Weighted Household Report, Member Share chart, Family Benefits Matrix
                  (budget savings, kids' health, indoor air, comfort), Family Action Plan
"""

from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.models.co2_calculator import (
    AGE_BRACKET_WEIGHTS,
    COUNTRY_PROFILES,
    SBTI_ANNUAL_REDUCTION_PCT,
)
from ui.utils.ai_prompt import ask_advisor_followup
from ui.utils.helpers import (
    LCLR,
    LLBL,
    fmt,
    profile_climate_ctx,
    safe_name,
    scope_hex_color,
    scope_kpi_labels,
    scope_label,
)
from ui.utils.icons import ico
from ui.utils.session import get_profile_context

SCOPE_CLR = {1: "#C0392B", 2: "#B7770D", 3: "#1D4ED8"}


def _render_ai_advisor_section(report: dict, profile: dict, title: str, placeholder: str) -> None:
    """Shared AI Advisor display + interactive follow-up Q&A."""
    ai_text = st.session_state.get("ai_report") or ""
    src_lbl = st.session_state.get("ai_source", "builtin_advisor")
    badge_txt = (
        f"Live AI Assistant · {src_lbl.replace('live_ai ', '')}"
        if src_lbl.startswith("live_ai")
        else "Smart Carbon Advisor · Data-Grounded Analysis (add API key in .env for live LLM)"
    )

    st.markdown(f"<div class='stitle'>{title}</div>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="airep"><div class="aibadge">{ico("sparkle", 11, "var(--brand)")} &nbsp;{badge_txt}</div>'
        f"{ai_text}</div>",
        unsafe_allow_html=True,
    )

    with st.expander("Ask the AI Advisor a follow-up question about your report", expanded=False):
        q = st.text_input("Your question", placeholder=placeholder, key="advisor_q_input")
        if st.button("Ask Advisor", type="primary", key="advisor_q_btn") and q.strip():
            with st.spinner("Analyzing your numbers…"):
                ans = ask_advisor_followup(q.strip(), report, profile)
            st.session_state.advisor_chat.append((q.strip(), ans))

        for prev_q, prev_a in reversed(st.session_state.get("advisor_chat", [])):
            st.markdown(
                f'<div class="bcard bcard-accent">'
                f'<div class="btitle">{ico("sparkle", 13, "var(--brand)")} {prev_q}</div>'
                f'<div class="bdesc">{prev_a}</div></div>',
                unsafe_allow_html=True,
            )


def _render_downloads(report: dict, profile: dict) -> None:
    """Bottom action bar with restart & Markdown / JSON / CSV exports."""
    ai_text = st.session_state.get("ai_report") or ""
    emissions = report["emissions"]
    total_kg = report["total_kgco2e"]

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        if st.button("New assessment", type="primary", use_container_width=True):
            st.session_state.update(sources=[], report=None, ai_report=None, advisor_chat=[], step=0)
            st.rerun()
    with c2:
        md_full = (
            f"# Carbon Footprint Report — {report['company_name']} ({report['reporting_year']})\n\n"
            f"- Profile: {profile['user_type'].capitalize()} | Country: {profile['country_name']}\n"
            f"- Total: {fmt(total_kg)} ({report['total_tco2e']:.3f} tCO₂e)\n"
            f"- Scope 1: {fmt(report['scope1_kgco2e'])} | Scope 2: {fmt(report['scope2_kgco2e'])} | Scope 3: {fmt(report['scope3_kgco2e'])}\n\n"
            f"{ai_text}\n"
        )
        st.download_button(
            "Download Report (.md)",
            data=md_full,
            file_name=f"carbon_report_{safe_name(report['company_name'])}_{report['reporting_year']}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with c3:
        st.download_button(
            "Download Data (.json)",
            data=json.dumps({"profile": profile, "report": report}, indent=2),
            file_name=f"carbon_{safe_name(report['company_name'])}_{report['reporting_year']}.json",
            mime="application/json",
            use_container_width=True,
        )
    with c4:
        csv_out = "category,scope,kgco2e,tco2e\n" + "\n".join(
            f'"{e["category"]}",{e["scope"]},{e["value_kgco2e"]:.3f},{e["value_kgco2e"]/1000:.5f}'
            for e in emissions
        )
        st.download_button(
            "Download Table (.csv)",
            data=csv_out,
            file_name=f"carbon_{safe_name(report['company_name'])}_{report['reporting_year']}.csv",
            mime="text/csv",
            use_container_width=True,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# 1. COMPANY EXECUTIVE & LEGAL REPORT
# ═══════════════════════════════════════════════════════════════════════════════

def _render_company_report(r: dict, profile: dict, ctx: dict) -> None:
    corp = ctx["corp"]
    total_kg = r["total_kgco2e"]
    total_t = r["total_tco2e"]
    emissions = r["emissions"]
    year = r["reporting_year"]

    # Executive Hero Banner
    st.markdown(
        f'<div class="hero">'
        f'<div class="hero-sub">{profile["framework"]} · {profile["consolidation"]} · {profile["country_name"]}</div>'
        f'<div class="hero-title">Corporate GHG Inventory & Risk Disclosure — {r["company_name"]} ({year})</div>'
        f'<div class="hero-desc">Prepared with 2024–2025 Ember/IEA, UK DESNZ 2024, ADEME Base Empreinte & IPCC AR6 GWP100 factors · '
        f'{profile["sector"]} · {profile["employees_count"]:,} FTE · ${profile["revenue_musd"]:,.1f}M Revenue</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # 4 Executive KPI Cards
    st.markdown(
        f'<div class="krow">'
        f'<div class="kc kt"><div class="kl">Total GHG Inventory</div><div class="kv">{total_t:,.2f} tCO₂e</div><div class="ks">{len(emissions)} audited sources</div></div>'
        f'<div class="kc ks1"><div class="kl">Per-Employee Intensity</div><div class="kv">{corp["tco2e_per_employee"]:.2f} t/FTE</div><div class="ks">{corp["vs_sector_pct"]:.0f}% of {profile["sector"]} avg ({corp["sector_benchmark_t_per_emp"]} t)</div></div>'
        f'<div class="kc ks2"><div class="kl">Revenue Intensity</div><div class="kv">{corp["tco2e_per_musd"]:.1f} t/$M</div><div class="ks">SBTi next-yr target: {corp["sbti_next_year_tco2e"]} t</div></div>'
        f'<div class="kc ks3"><div class="kl">Carbon Price Risk</div><div class="kv">${corp["ets_exposure_usd"]:,.0f}/yr</div><div class="ks">2030 shadow ($130/t): ${corp["shadow_2030_exposure_usd"]:,.0f}/yr</div></div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # ── REAL GOVERNMENT / ENTERPRISE DIAGRAM 1: GHG Protocol Sankey Flow ─────
    st.markdown("<div class='stitle'>GHG Protocol Scope 1–2–3 Flow Diagram (Sankey — ADEME / CDP Standard)</div>", unsafe_allow_html=True)
    top_em = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)[:10]
    node_labels = [e["category"][:34] for e in top_em]
    scope_idx_start = len(node_labels)
    node_labels.extend(["Scope 1 · Direct", "Scope 2 · Energy", "Scope 3 · Value Chain", f"Total ({total_t:,.2f} tCO₂e)"])
    total_idx = len(node_labels) - 1

    node_colors = [SCOPE_CLR[e["scope"]] for e in top_em] + ["#C0392B", "#B7770D", "#1D4ED8", "#0F4C3A"]
    src_idx, tgt_idx, vals, link_clrs = [], [], [], []
    scope_totals = {1: 0.0, 2: 0.0, 3: 0.0}
    rgba_map = {1: "rgba(192,57,43,0.28)", 2: "rgba(183,119,13,0.28)", 3: "rgba(29,78,216,0.28)"}

    for idx, e in enumerate(top_em):
        sc = int(e["scope"])
        t_val = max(e["value_kgco2e"] / 1000.0, 0.001)
        src_idx.append(idx)
        tgt_idx.append(scope_idx_start + (sc - 1))
        vals.append(t_val)
        link_clrs.append(rgba_map[sc])
        scope_totals[sc] += t_val

    for sc in (1, 2, 3):
        if scope_totals[sc] > 0:
            src_idx.append(scope_idx_start + (sc - 1))
            tgt_idx.append(total_idx)
            vals.append(scope_totals[sc])
            link_clrs.append(rgba_map[sc])

    fig_sankey = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(
            pad=16,
            thickness=18,
            line=dict(color="rgba(15,23,42,0.15)", width=0.8),
            label=node_labels,
            color=node_colors,
        ),
        link=dict(source=src_idx, target=tgt_idx, value=vals, color=link_clrs),
    ))
    fig_sankey.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit", size=11, color="#0F172A"),
        margin=dict(t=10, b=10, l=10, r=10),
        height=310,
    )
    st.plotly_chart(fig_sankey, use_container_width=True)

    # ── REAL GOVERNMENT / ENTERPRISE DIAGRAM 2: SBTi 1.5°C Pathway & Scope Split ─
    c_left, c_right = st.columns([1.35, 1], gap="medium")
    with c_left:
        st.markdown("<div class='stitle'>SBTi 1.5°C Decarbonization Pathway (10-Year Trajectory)</div>", unsafe_allow_html=True)
        yrs = list(range(year, year + 11))
        bau = [round(total_t * (1.02 ** i), 2) for i in range(11)]
        sbti = [round(total_t * ((1 - SBTI_ANNUAL_REDUCTION_PCT / 100) ** i), 2) for i in range(11)]
        netzero = [round(total_t * max(0.10, 1 - 0.09 * i), 2) for i in range(11)]

        fig_path = go.Figure()
        fig_path.add_trace(go.Scatter(x=yrs, y=bau, name="Business-as-Usual (+2%/yr)", line=dict(color="#DC2626", dash="dash", width=2)))
        fig_path.add_trace(go.Scatter(
            x=yrs, y=sbti, name="SBTi 1.5°C (−4.2%/yr)",
            line=dict(color="#0F4C3A", width=3),
            fill="tonexty", fillcolor="rgba(15,76,58,0.10)",
        ))
        fig_path.add_trace(go.Scatter(x=yrs, y=netzero, name="Accelerated Net-Zero", line=dict(color="#1D4ED8", dash="dot", width=2)))
        fig_path.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(title="tCO₂e / year", gridcolor="#E2E8F0"),
            xaxis=dict(title="Year", dtick=2),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=10)),
            margin=dict(t=28, b=28, l=42, r=12),
            height=260,
            font=dict(family="Outfit", color="#334155"),
        )
        st.plotly_chart(fig_path, use_container_width=True)

    with c_right:
        st.markdown("<div class='stitle'>Scope 1 / 2 / 3 Split</div>", unsafe_allow_html=True)
        l1, l2, l3 = scope_kpi_labels("company")
        fig_pie = go.Figure(go.Pie(
            labels=[l1, l2, l3],
            values=[r["scope1_kgco2e"] / 1000, r["scope2_kgco2e"] / 1000, r["scope3_kgco2e"] / 1000],
            marker_colors=["#C0392B", "#B7770D", "#1D4ED8"],
            hole=0.58,
            textinfo="percent",
            hovertemplate="%{label}<br><b>%{value:.2f} tCO₂e</b><extra></extra>",
        ))
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=16, b=16, l=8, r=8),
            height=260,
            font=dict(family="Outfit", color="#334155"),
            legend=dict(orientation="h", y=-0.1, font=dict(size=10)),
            annotations=[dict(text=f"<b>{total_t:,.1f}t</b>", x=0.5, y=0.5, showarrow=False, font=dict(size=14, family="DM Mono", color="#0F4C3A"))],
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Legal, Regulatory & Financial Risk Register ──────────────────────────
    st.markdown("<div class='stitle'>Legal Compliance & Carbon Risk Register</div>", unsafe_allow_html=True)
    r1, r2, r3 = st.columns(3, gap="small")
    with r1:
        csrd_cls = "bcard-danger" if corp["csrd_applicable"] else "bcard-warn"
        csrd_tag = "MANDATORY LIKELY" if corp["csrd_applicable"] else "SUPPLY-CHAIN IMPACT"
        csrd_txt = (
            "Exceeds EU CSRD size/revenue criteria — ESRS E1 Scope 1, 2 & material Scope 3 disclosure with limited assurance."
            if corp["csrd_applicable"]
            else "Below direct CSRD thresholds, but enterprise clients increasingly require Scope 3 supplier disclosures (CDP / EcoVadis)."
        )
        st.markdown(
            f'<div class="bcard {csrd_cls}"><div class="btitle">{ico("scale", 15, "var(--brand)")} EU CSRD / ESRS E1</div>'
            f'<div class="bdesc">{csrd_txt}</div>'
            f'<div class="bmeta"><span class="bchip bchip-warn">{csrd_tag}</span></div></div>',
            unsafe_allow_html=True,
        )
    with r2:
        s3_mandatory = r["scope3_pct"] >= 40.0
        st.markdown(
            f'<div class="bcard {"bcard-warn" if s3_mandatory else "bcard-ok"}">'
            f'<div class="btitle">{ico("shield", 15, "var(--brand)")} SBTi & ISO 14064-1 Audit</div>'
            f'<div class="bdesc">Scope 3 represents <strong>{r["scope3_pct"]:.1f}%</strong> of total inventory '
            f'({"≥40% threshold: SBTi requires a formal Scope 3 target" if s3_mandatory else "below 40% SBTi Scope 3 threshold"}). '
            f'Maintain primary invoice evidence for verification.</div>'
            f'<div class="bmeta"><span class="bchip">−4.2%/yr SBTi 1.5°C</span></div></div>',
            unsafe_allow_html=True,
        )
    with r3:
        cbam_txt = (
            f"High carbon-tariff exposure under EU CBAM for {profile['sector']} exports. "
            if corp["cbam_exposed"]
            else f"No direct EU CBAM tariff on {profile['sector']}, but shadow carbon pricing affects financing & tenders. "
        )
        st.markdown(
            f'<div class="bcard bcard-accent"><div class="btitle">{ico("wallet", 15, "var(--brand)")} Carbon Pricing Exposure</div>'
            f'<div class="bdesc">{cbam_txt}Current EU ETS ($75/t): <strong>${corp["ets_exposure_usd"]:,.0f}/yr</strong>. '
            f'2030 shadow price ($130/t): <strong>${corp["shadow_2030_exposure_usd"]:,.0f}/yr</strong>.</div>'
            f'<div class="bmeta"><span class="bchip bchip-risk">2030 risk: ${corp["shadow_2030_exposure_usd"]:,.0f}</span></div></div>',
            unsafe_allow_html=True,
        )

    # AI Executive Report
    _render_ai_advisor_section(
        r, profile,
        title="AI Executive & Legal Advisory Report",
        placeholder="e.g., How do we cut Scope 3 fastest before our CSRD audit? Or what is our ROI on switching to a green PPA?",
    )

    # Full Audit Inventory Table
    st.markdown("<div class='stitle'>Auditable GHG Inventory Breakdown</div>", unsafe_allow_html=True)
    df_d = pd.DataFrame([
        {
            "Source / Category": e["category"],
            "GHG Scope": scope_label(e["scope"], "company")[1],
            "kgCO₂e": round(e["value_kgco2e"], 2),
            "tCO₂e": round(e["value_kgco2e"] / 1000.0, 4),
            "Share (%)": f"{e['value_kgco2e'] / max(total_kg, 1e-9) * 100:.1f}%",
        }
        for e in sorted(emissions, key=lambda x: x["value_kgco2e"], reverse=True)
    ])
    st.dataframe(
        df_d.style.map(scope_hex_color, subset=["GHG Scope"]),
        hide_index=True,
        use_container_width=True,
        height=min(420, 48 + len(emissions) * 34),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# 2. INDIVIDUAL REPORT (SIMPLE, GOOD/BAD VERDICT, USER BENEFITS FIRST)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_individual_report(r: dict, profile: dict, ctx: dict) -> None:
    total_t = r["total_tco2e"]
    emissions = r["emissions"]
    cname = profile["country_name"]
    country_avg_t = ctx["country_avg_kg"] / 1000.0
    level = ctx["level"]
    color = LCLR[level]

    verdict_headline = {
        "exemplary": "Great job — your footprint is LOW!",
        "good": "Good news — you're in a solid spot!",
        "moderate": "Not bad — below country average, with easy wins left",
        "high": "A bit high — and fixing your top 2 habits will save you real money",
        "critical": "High footprint — big monthly bill savings are waiting for you",
    }[level]

    est_savings = int(max(180, min(2200, total_t * 165)))

    st.markdown(
        f'<div class="hero">'
        f'<div class="hero-sub">Your Personal Carbon & Savings Snapshot · {cname} · {r["reporting_year"]}</div>'
        f'<div class="hero-title">{verdict_headline}</div>'
        f'<div class="hero-desc">Your annual footprint is <strong>{total_t:.2f} tCO₂e/year</strong> '
        f'(vs. {cname} average <strong>{country_avg_t:.1f} t</strong> & climate-safe goal <strong>2.5 t</strong>). '
        f'Simple tweaks could save you roughly <strong>~${est_savings:,}/year</strong>.</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # Visual Gauge
    st.markdown(
        f'<div class="gwrap">'
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px">'
        f'<span style="font-size:.8rem;font-weight:700;color:{color}">{LLBL[level]}</span>'
        f'<span style="font-family:DM Mono;font-size:.86rem;font-weight:600;color:var(--t1)">{total_t:.2f} tCO₂e / year</span>'
        f"</div>"
        f'<div class="gtrack"><div class="gneedle" style="left:{ctx["gauge_pct"]:.1f}%"></div></div>'
        f'<div class="gticks"><span>Great (&lt;2.5t)</span><span>Good</span><span>Country avg ({country_avg_t:.1f}t)</span><span>High</span></div>'
        f'<div class="gmsg">{ctx["msg"]}</div></div>',
        unsafe_allow_html=True,
    )

    # Two simple beginner-friendly charts
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown("<div class='stitle'>You vs. Country Average vs. Target</div>", unsafe_allow_html=True)
        fig_cmp = go.Figure(go.Bar(
            x=[total_t, country_avg_t, 2.5],
            y=["You", f"{cname} avg", "Climate target"],
            orientation="h",
            marker_color=[color, "#94A3B8", "#16A34A"],
            text=[f"{total_t:.2f} t", f"{country_avg_t:.1f} t", "2.5 t"],
            textposition="outside",
        ))
        fig_cmp.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="tCO₂e / year", gridcolor="#E2E8F0"),
            yaxis=dict(autorange="reversed"),
            margin=dict(t=8, b=28, l=10, r=55),
            height=220,
            font=dict(family="Outfit", color="#334155"),
        )
        st.plotly_chart(fig_cmp, use_container_width=True)

    with c2:
        st.markdown("<div class='stitle'>What Makes Up Your Footprint</div>", unsafe_allow_html=True)
        top_em = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)[:6]
        fig_b = go.Figure(go.Bar(
            x=[e["value_kgco2e"] / 1000 for e in top_em],
            y=[e["category"][:28] for e in top_em],
            orientation="h",
            marker_color="#0D7A6F",
            text=[fmt(e["value_kgco2e"]) for e in top_em],
            textposition="outside",
        ))
        fig_b.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="tCO₂e / year", gridcolor="#E2E8F0"),
            yaxis=dict(autorange="reversed"),
            margin=dict(t=8, b=28, l=10, r=65),
            height=220,
            font=dict(family="Outfit", color="#334155"),
        )
        st.plotly_chart(fig_b, use_container_width=True)

    # User Benefits First — Top 3 Practical Swaps
    st.markdown("<div class='stitle'>What To Change & What You Gain First</div>", unsafe_allow_html=True)
    top = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)
    top1 = top[0] if top else {"category": "Home energy", "value_kgco2e": 0}
    b1, b2, b3 = st.columns(3, gap="small")
    with b1:
        st.markdown(
            f'<div class="bcard bcard-ok">'
            f'<div class="btitle">{ico("wallet", 15, "#15803D")} 1. Trim {top1["category"][:26]}</div>'
            f'<div class="bdesc">Cutting your #1 source by just 30% puts real cash back in your pocket every month without giving up what you enjoy.</div>'
            f'<div class="bmeta"><span class="bchip bchip-money">Save ~${int(est_savings*0.45):,}/yr</span>'
            f'<span class="bchip">−{fmt(top1["value_kgco2e"]*0.30)}</span></div></div>',
            unsafe_allow_html=True,
        )
    with b2:
        st.markdown(
            f'<div class="bcard bcard-accent">'
            f'<div class="btitle">{ico("utensils", 15, "var(--brand)")} 2. Smarter Weekly Meals</div>'
            f'<div class="bdesc">Swapping 2–3 red-meat meals per week for tasty plant-rich dishes cuts grocery bills, improves energy & heart health.</div>'
            f'<div class="bmeta"><span class="bchip bchip-money">Save ~${int(est_savings*0.30):,}/yr</span>'
            f'<span class="bchip bchip-health">Better health</span></div></div>',
            unsafe_allow_html=True,
        )
    with b3:
        st.markdown(
            f'<div class="bcard bcard-accent">'
            f'<div class="btitle">{ico("zap", 15, "var(--brand)")} 3. Cut Bill Waste & Transit</div>'
            f'<div class="bdesc">Switch to a clean tariff, lower heating by 1°C, and combine car errands or take rail for short trips — less stress, lower bills.</div>'
            f'<div class="bmeta"><span class="bchip bchip-money">Save ~${int(est_savings*0.25):,}/yr</span>'
            f'<span class="bchip bchip-health">Less traffic stress</span></div></div>',
            unsafe_allow_html=True,
        )

    _render_ai_advisor_section(
        r, profile,
        title="Your Personal AI Coach Plan",
        placeholder="e.g., How can I save $500 a year while cutting my emissions?",
    )


# ═══════════════════════════════════════════════════════════════════════════════
# 3. FAMILY REPORT (AGE-WEIGHTED HOUSEHOLD + CONCRETE FAMILY BENEFITS)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_family_report(r: dict, profile: dict, ctx: dict) -> None:
    fam = ctx["fam"]
    total_t = r["total_tco2e"]
    emissions = r["emissions"]
    cname = profile["country_name"]
    budget_t = fam["paris_budget_kg"] / 1000.0
    per_eq_t = total_t / max(fam["adult_equivalents"], 1.0)
    fam_country_t = ctx["country_avg_kg"] / 1000.0
    level = ctx["level"]
    color = LCLR[level]
    est_savings = int(max(300, min(3500, total_t * 145)))

    counts = fam["counts"]
    members_parts = [f"{counts['adult']} adult{'s' if counts['adult'] > 1 else ''}"]
    if counts["teen_13_17"]:
        members_parts.append(f"{counts['teen_13_17']} teen{'s' if counts['teen_13_17'] > 1 else ''} (13–17)")
    if counts["child_6_12"]:
        members_parts.append(f"{counts['child_6_12']} child{'ren' if counts['child_6_12'] > 1 else ''} (6–12)")
    if counts["toddler_0_5"]:
        members_parts.append(f"{counts['toddler_0_5']} toddler{'s' if counts['toddler_0_5'] > 1 else ''} (0–5)")
    members_str = " · ".join(members_parts)

    st.markdown(
        f'<div class="hero">'
        f'<div class="hero-sub">Family Carbon & Household Well-Being Report · {cname} · {r["reporting_year"]}</div>'
        f'<div class="hero-title">{r["company_name"]} — {total_t:.2f} tCO₂e / year</div>'
        f'<div class="hero-desc">Household: <strong>{members_str}</strong> ({fam["adult_equivalents"]} age-weighted adult-eq) · '
        f'<strong>{per_eq_t:.2f} t/adult-eq</strong> vs. age-adjusted 1.5°C family budget of <strong>{budget_t:.2f} t/yr</strong></div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # 4 Family KPI Cards
    st.markdown(
        f'<div class="krow">'
        f'<div class="kc kt"><div class="kl">Whole Family Total</div><div class="kv">{total_t:.2f} tCO₂e</div><div class="ks">{fam["headcount"]} members · {profile["home_sqm"]} m²</div></div>'
        f'<div class="kc ks2"><div class="kl">Per Adult-Equivalent</div><div class="kv">{per_eq_t:.2f} t/eq</div><div class="ks">{cname} avg: {COUNTRY_PROFILES.get(profile["country_code"], COUNTRY_PROFILES["WORLD"])["per_capita_tco2e"]:.1f} t/person</div></div>'
        f'<div class="kc ks3"><div class="kl">Family 1.5°C Budget</div><div class="kv">{budget_t:.2f} t/yr</div><div class="ks" style="color:{color};font-weight:600">{LLBL[level]} ({ctx["pct_budget"]:.0f}%)</div></div>'
        f'<div class="kc ks1"><div class="kl">Potential Family Savings</div><div class="kv" style="color:#15803D">~${est_savings:,}/yr</div><div class="ks">Utility + fuel + grocery bills</div></div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # Family Charts: Breakdown + Age-Weighted Member Share
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown("<div class='stitle'>Where Your Household Emissions Go</div>", unsafe_allow_html=True)
        top_em = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)
        fig_fam = go.Figure(go.Bar(
            x=[e["value_kgco2e"] / 1000 for e in top_em],
            y=[e["category"][:30] for e in top_em],
            orientation="h",
            marker_color=["#2D6A4F" if i == 0 else "#40916C" if i == 1 else "#D97706" for i in range(len(top_em))],
            text=[fmt(e["value_kgco2e"]) for e in top_em],
            textposition="outside",
        ))
        fig_fam.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="tCO₂e / year", gridcolor="#E9DFD2"),
            yaxis=dict(autorange="reversed"),
            margin=dict(t=8, b=28, l=10, r=68),
            height=250,
            font=dict(family="Outfit", color="#5E5347"),
        )
        st.plotly_chart(fig_fam, use_container_width=True)

    with c2:
        st.markdown("<div class='stitle'>Age-Weighted Share & Benchmark</div>", unsafe_allow_html=True)
        mem_labels = [f"{AGE_BRACKET_WEIGHTS[k]['label']} (×{counts[k]})" for k in fam["member_shares"]]
        mem_vals = [round(total_t * share, 2) for share in fam["member_shares"].values()]
        fig_mem = go.Figure(go.Pie(
            labels=mem_labels,
            values=mem_vals,
            hole=0.55,
            marker_colors=["#2D6A4F", "#D97706", "#0284C7", "#E07A5F"],
            textinfo="label+percent",
            hovertemplate="%{label}<br><b>%{value:.2f} tCO₂e</b><extra></extra>",
        ))
        fig_mem.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=12, b=12, l=8, r=8),
            height=250,
            showlegend=False,
            font=dict(family="Outfit", size=11, color="#5E5347"),
            annotations=[dict(text=f"<b>{fam['headcount']}</b><br>members", x=0.5, y=0.5, showarrow=False, font=dict(size=12, color="#2D6A4F"))],
        )
        st.plotly_chart(fig_mem, use_container_width=True)

    # Family Comparison bar strip
    st.markdown(
        f'<div class="bench"><div class="bh"><span class="bl">Your family ({total_t:.2f} t) vs. typical {cname} family of same size ({fam_country_t:.1f} t)</span>'
        f'<span class="bp">{(total_t/max(fam_country_t,0.1)*100):.0f}%</span></div>'
        f'<div class="btrack"><div class="bfill" style="--w:{min(total_t/max(fam_country_t,0.1)*100,100):.1f}%;width:{min(total_t/max(fam_country_t,0.1)*100,100):.1f}%;background:{color}"></div></div></div>',
        unsafe_allow_html=True,
    )

    # What Your Family Gains Together (Benefits Matrix)
    st.markdown("<div class='stitle'>What Your Family Members Gain When You Take Care Together</div>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3, gap="small")
    with b1:
        st.markdown(
            f'<div class="bcard bcard-ok">'
            f'<div class="btitle">{ico("wallet", 15, "#15803D")} Stronger Family Budget</div>'
            f'<div class="bdesc">Lowering heating waste, cutting food spoilage, and optimizing school-run driving can keep '
            f'<strong>~${est_savings:,}/year</strong> for family outings, education, or savings.</div>'
            f'<div class="bmeta"><span class="bchip bchip-money">Up to ${est_savings:,}/yr saved</span></div></div>',
            unsafe_allow_html=True,
        )
    with b2:
        st.markdown(
            f'<div class="bcard bcard-accent">'
            f'<div class="btitle">{ico("heart", 15, "#0369A1")} Healthier Kids & Cleaner Home Air</div>'
            f'<div class="bdesc">Moving away from gas/oil combustion and idling cars lowers indoor NO₂ and fine particles — '
            f'better for children\'s lungs, sleep, and asthma prevention, while plant-rich meals boost daily nutrition.</div>'
            f'<div class="bmeta"><span class="bchip bchip-health">Cleaner air & healthier meals</span></div></div>',
            unsafe_allow_html=True,
        )
    with b3:
        st.markdown(
            f'<div class="bcard bcard-warn">'
            f'<div class="btitle">{ico("home", 15, "#B45309")} Everyday Comfort & Kid Habits</div>'
            f'<div class="bdesc">Draft-proofing and smart thermostats keep rooms cozy year-round. Kids love joining "meat-free Taco night", '
            f'biking/walking school runs, and tracking monthly energy savings together.</div>'
            f'<div class="bmeta"><span class="bchip bchip-warn">Fun family routines</span></div></div>',
            unsafe_allow_html=True,
        )

    _render_ai_advisor_section(
        r, profile,
        title="Your Family Carbon Advisor & Action Plan",
        placeholder="e.g., What are the easiest changes for a family with young kids to cut our energy & grocery bills?",
    )


def render() -> None:
    r = st.session_state.report
    if not r:
        st.warning("No calculation results yet.")
        if st.button("← Start over"):
            st.session_state.step = 0
            st.rerun()
        return

    profile = get_profile_context()
    ctx = profile_climate_ctx(r["total_kgco2e"], profile)
    utype = profile["user_type"]

    if utype == "company":
        _render_company_report(r, profile, ctx)
    elif utype == "family":
        _render_family_report(r, profile, ctx)
    else:
        _render_individual_report(r, profile, ctx)

    _render_downloads(r, profile)
