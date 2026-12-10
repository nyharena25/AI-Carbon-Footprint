"""
ui/components/step3_report.py — Full carbon footprint report.

Sections:
  1. Header + context bar
  2. Urgency gauge
  3. KPI row (4 cards)
  4. Scope pie + sources bar chart
  5. Source comparison (ranked bars + priority action)
  6. Paris Agreement benchmarks
  7. Environmental equivalents
  8. AI Analysis (narrative report)
  9. Detailed breakdown table
  10. Download actions
"""
import json
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from ui.utils.icons   import ico
from ui.utils.helpers import fmt, safe_name, scope_label, scope_kpi_labels, climate_ctx, LCLR, LLBL
from ui.utils.ai_prompt import has_ai

try:
    from src.models.co2_calculator import CO2Calculator
    _CALC_OK = True
except ImportError:
    CO2Calculator = None
    _CALC_OK = False

SCOPE_CLR = {1: "#C0392B", 2: "#B7770D", 3: "#1D4ED8"}


def render() -> None:
    r = st.session_state.report
    if not r:
        st.warning("No results.")
        st.button("← Restart", on_click=lambda: st.session_state.update(step=0))
        return

    total_kg  = r["total_kgco2e"]
    ctx       = climate_ctx(total_kg)
    emissions = r["emissions"]
    utype     = st.session_state.user_type or "company"
    cname     = st.session_state.user_country
    HAS_AI    = has_ai()

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        f'<h2 style="font-size:1.1rem;font-weight:700;color:var(--t1);margin-bottom:4px">'
        f'Carbon Report — {r["company_name"]} · {r["reporting_year"]}</h2>'
        f'<div class="ctxbar" style="margin-bottom:12px">'
        f'<span class="ctxi">{ico("person",13,"var(--t2)")} &nbsp;{utype.capitalize()}</span>'
        f'<span class="ctxi">{ico("map-pin",13,"var(--t2)")} &nbsp;{cname}</span>'
        f'<span class="ctxi">{ico("leaf",13,"var(--t2)")} &nbsp;GHG Protocol · {len(emissions)} sources</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── Urgency gauge ─────────────────────────────────────────────────────────
    level  = ctx["level"]
    pct_p  = ctx["pct_paris"]
    color  = LCLR[level]
    needle = min(pct_p / 2, 98)
    st.markdown(
        f'<div class="gwrap">'
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:5px">'
        f'<span style="font-size:.76rem;font-weight:600;color:var(--t2)">Climate urgency — {pct_p:.0f}% of Paris 1.5°C annual budget</span>'
        f'<span style="font-family:DM Mono;font-size:.78rem;color:var(--t1)">{fmt(total_kg)}</span>'
        f'</div>'
        f'<div class="gtrack"><div class="gneedle" style="left:{needle}%"></div></div>'
        f'<div class="gticks"><span>Exemplary</span><span>On track</span><span>Paris limit</span><span>Critical</span></div>'
        f'<div class="glevel" style="color:{color}">{LLBL[level]}</div>'
        f'<div class="gmsg">{ctx["msg"]}</div></div>',
        unsafe_allow_html=True,
    )

    # ── KPI row ───────────────────────────────────────────────────────────────
    lbl1, lbl2, lbl3 = scope_kpi_labels(utype)
    st.markdown(
        f'<div class="krow">'
        f'<div class="kc kt"><div class="kl">Total footprint</div><div class="kv">{fmt(total_kg)}</div><div class="ks">{r["total_tco2e"]:.3f} tCO₂e</div></div>'
        f'<div class="kc ks1"><div class="kl">{lbl1}</div><div class="kv">{fmt(r["scope1_kgco2e"])}</div><div class="ks">{r["scope1_pct"]:.0f}% of total</div></div>'
        f'<div class="kc ks2"><div class="kl">{lbl2}</div><div class="kv">{fmt(r["scope2_kgco2e"])}</div><div class="ks">{r["scope2_pct"]:.0f}% of total</div></div>'
        f'<div class="kc ks3"><div class="kl">{lbl3}</div><div class="kv">{fmt(r["scope3_kgco2e"])}</div><div class="ks">{r["scope3_pct"]:.0f}% of total</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── Charts ────────────────────────────────────────────────────────────────
    col_pie, col_bar = st.columns(2, gap="medium")
    with col_pie:
        fig = go.Figure(go.Pie(
            labels=[lbl1, lbl2, lbl3],
            values=[r["scope1_kgco2e"], r["scope2_kgco2e"], r["scope3_kgco2e"]],
            marker_colors=["#C0392B","#B7770D","#1D4ED8"],
            hole=0.57, textinfo="percent",
            hovertemplate="%{label}<br><b>%{value:.1f} kgCO₂e</b><extra></extra>",
        ))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=14,b=6,l=6,r=6), height=220,
            font=dict(color="#5C574F",family="Outfit"),
            legend=dict(font=dict(size=10),bgcolor="rgba(0,0,0,0)"),
            annotations=[dict(text=f"<b>{fmt(total_kg)}</b>",x=.5,y=.5,showarrow=False,
                              font=dict(size=11,color="#1A5C35",family="DM Mono"))],
        )
        st.plotly_chart(fig, width="stretch")

    with col_bar:
        cats = [e["category"][:30]+("…" if len(e["category"])>30 else "") for e in emissions]
        vals = [e["value_kgco2e"] for e in emissions]
        clrs = [SCOPE_CLR[e["scope"]] for e in emissions]
        fig2 = go.Figure(go.Bar(
            x=vals, y=cats, orientation="h",
            marker_color=clrs, marker_line_width=0,
            text=[fmt(v) for v in vals], textposition="outside",
            textfont=dict(size=9,color="#5C574F",family="DM Mono"),
            hovertemplate="%{y}<br><b>%{x:.1f} kgCO₂e</b><extra></extra>",
        ))
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(color="#9B9589",gridcolor="#E2DED8",title="kgCO₂e"),
            yaxis=dict(color="#5C574F",autorange="reversed"),
            margin=dict(t=6,b=6,l=6,r=70), height=220,
            font=dict(color="#5C574F",family="Outfit"),
        )
        st.plotly_chart(fig2, width="stretch")

    # ── Source comparison ─────────────────────────────────────────────────────
    if len(emissions) >= 2:
        st.markdown("<div class='stitle'>Source comparison</div>", unsafe_allow_html=True)
        sorted_em = sorted(emissions, key=lambda e: e["value_kgco2e"], reverse=True)
        max_val   = sorted_em[0]["value_kgco2e"]

        def priority(pct):
            if pct >= 50:
                return ("#C0392B", "#FDF0EE", "Major source")
            if pct >= 25:
                return ("#D97706", "#FEF3C7", "High impact")
            if pct >= 10:
                return ("#B7770D", "#FEF9EE", "Moderate")
            return ("#15803D", "#DCFCE7", "Low impact")

        rows_html = ""
        for e in sorted_em:
            pct    = e["value_kgco2e"] / max(total_kg, 1e-9) * 100
            bar_w  = e["value_kgco2e"] / max(max_val, 1e-9) * 100
            cls, lbl_txt = scope_label(e["scope"], utype)
            txt_c, bg_c, prio_lbl = priority(pct)
            rows_html += (
                f'<div style="background:{bg_c};border:1px solid rgba(0,0,0,.06);border-radius:8px;padding:10px 14px;margin:5px 0">'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px">'
                f'<div style="font-size:.82rem;font-weight:600;color:var(--t1)">{e["category"][:50]}</div>'
                f'<div style="display:flex;align-items:center;gap:10px">'
                f'<span style="font-family:DM Mono;font-size:.84rem;font-weight:500;color:{txt_c}">{fmt(e["value_kgco2e"])}</span>'
                f'<span style="font-size:.68rem;font-weight:600;color:{txt_c};background:white;padding:1px 7px;border-radius:20px;border:1px solid {txt_c}20">{pct:.1f}%</span>'
                f'</div></div>'
                f'<div style="height:6px;background:rgba(0,0,0,.06);border-radius:3px;margin-bottom:6px">'
                f'<div style="height:100%;width:{bar_w:.1f}%;background:{txt_c};border-radius:3px"></div></div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center">'
                f'<span class="{cls}">{lbl_txt}</span>'
                f'<span style="font-size:.7rem;color:{txt_c};font-weight:600">{prio_lbl}</span>'
                f'</div></div>'
            )
        st.markdown(rows_html, unsafe_allow_html=True)

        # Priority action card
        top     = sorted_em[0]
        top_pct = top["value_kgco2e"] / max(total_kg, 1e-9) * 100
        second  = sorted_em[1] if len(sorted_em) > 1 else None
        saving  = top["value_kgco2e"] * 0.5
        action_hints = {
            1: {"company":"Electrify fleet and switch to heat pumps","individual":"Switch to an electric vehicle or improve home insulation","family":"Replace petrol cars with EVs; upgrade home heating"},
            2: {"company":"Purchase renewable energy certificates or sign a PPA","individual":"Switch to a green electricity tariff","family":"Switch to a renewable energy supplier"},
            3: {"company":"Replace short-haul flights with video calls or rail","individual":"Reduce flight frequency — one less return flight saves 500–2,000 kgCO₂e","family":"Choose train over short flights; reduce holiday flying"},
        }
        hint = action_hints.get(top["scope"], {}).get(utype, "Reduce the biggest source first for maximum impact")
        second_note = ""
        if second:
            sp = second["value_kgco2e"] / max(total_kg, 1e-9) * 100
            second_note = f' Your second largest source is <strong>{second["category"][:40]}</strong> at <strong>{sp:.0f}%</strong>.'

        st.markdown(
            f'<div style="background:var(--blt);border:1px solid rgba(26,92,53,.2);border-radius:10px;padding:16px 18px;margin-top:10px">'
            f'<div style="display:flex;align-items:flex-start;gap:12px">'
            f'<div style="flex-shrink:0;width:32px;height:32px;background:var(--brand);border-radius:8px;display:flex;align-items:center;justify-content:center">'
            f'{ico("target",16,"white")}</div>'
            f'<div><div style="font-size:.85rem;font-weight:700;color:var(--brand);margin-bottom:5px">Priority action</div>'
            f'<div style="font-size:.82rem;color:var(--t1);line-height:1.6">'
            f'<strong>{top["category"][:50]}</strong> accounts for <strong>{top_pct:.0f}%</strong> of your total. '
            f'Cutting it by 50% saves <strong>{fmt(saving)}</strong> per year.{second_note}</div>'
            f'<div style="font-size:.78rem;color:var(--brand);margin-top:7px;font-weight:500">'
            f'{ico("arrow-r",12,"var(--brand)")} &nbsp;{hint}</div>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )

    # ── Paris benchmarks ──────────────────────────────────────────────────────
    st.markdown("<div class='stitle'>Paris Agreement benchmarks</div>", unsafe_allow_html=True)
    if total_kg < 500:
        st.markdown(
            f'<div class="binf">{ico("clock",13,"var(--s3c)")} &nbsp;'
            f'<strong>Partial calculation note</strong> — {fmt(total_kg)} appears to be a single activity, '
            f'not a full annual footprint. The Paris 1.5°C budget (2,500 kgCO₂e) is an <em>annual per-person</em> '
            f'allocation. Add more sources to see the complete picture.</div>',
            unsafe_allow_html=True,
        )
    for label, pct, color, ref in [
        (f"This footprint ({fmt(total_kg)}) =", ctx["pct_paris"],"#C0392B","Paris 1.5°C annual per-person budget (2,500 kgCO₂e)"),
        ("vs. global average",                  ctx["pct_globe"],"#B7770D","World average per-person emissions (6,300 kgCO₂e)"),
        ("vs. EU average",                      ctx["pct_eu"],   "#1D4ED8","EU average per-person emissions (8,200 kgCO₂e)"),
    ]:
        st.markdown(
            f'<div class="bench"><div class="bh"><span class="bl">{label}</span><span class="bp">{pct:.1f}%</span></div>'
            f'<div style="font-size:.7rem;color:var(--t3);margin-bottom:4px">{ref}</div>'
            f'<div class="btrack"><div class="bfill" style="width:{min(pct,100)}%;background:{color}"></div></div></div>',
            unsafe_allow_html=True,
        )
    st.markdown(
        f'<div class="tip">{ico("clock",12,"var(--brand)")} &nbsp;This represents '
        f'<strong>{ctx["days_paris"]:.1f} days</strong> of a person\'s annual Paris-compatible carbon budget. '
        f'IPCC: global emissions must fall <strong>43% by 2030</strong> vs 2019.</div>',
        unsafe_allow_html=True,
    )

    # ── Environmental equivalents ─────────────────────────────────────────────
    st.markdown("<div class='stitle'>Environmental equivalents</div>", unsafe_allow_html=True)
    if _CALC_OK:
        trees  = CO2Calculator.tree_equivalent(total_kg)
        car_km = CO2Calculator.car_km_equivalent(total_kg)
    else:
        trees  = total_kg / 21
        car_km = total_kg / 0.192
    e1, e2, e3, e4 = st.columns(4, gap="small")
    for col, icon_n, icol, val, lbl, sub in [
        (e1,"tree","#1A5C35",f"{trees:,.0f}",       "trees to offset",  "21 kg CO₂/yr each (FAO)"),
        (e2,"car", "#B7770D",f"{car_km:,.0f} km",   "petrol car",       "192 gCO₂/km (ADEME 2023)"),
        (e3,"plane","#C0392B",f"{total_kg/1100:.1f}×","Paris → New York","~1,100 kgCO₂e incl. RF"),
        (e4,"clock","#1D4ED8",f"{ctx['days_paris']:.1f} days","of Paris budget","annual 1.5°C allocation"),
    ]:
        with col:
            st.markdown(
                f'<div class="imp">'
                f'<div style="display:flex;justify-content:center;margin-bottom:8px">{ico(icon_n,20,icol)}</div>'
                f'<div class="impv">{val}</div>'
                f'<div class="impl">{lbl}</div>'
                f'<div class="imps">{sub}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ── AI Analysis ───────────────────────────────────────────────────────────
    ai_text    = st.session_state.get("ai_report")
    ai_is_error = bool(ai_text) and any(k in ai_text for k in [
        "AI unavailable","AI failed","Error code","insufficient_quota","quota exceeded",
    ])

    if ai_text and not ai_is_error:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        st.markdown(
            f'<div class="airep">'
            f'<div class="aibadge">{ico("sparkle",10,"var(--brand)")} &nbsp;Generated by AI · GHG Protocol</div>'
            f'{ai_text}</div>',
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            st.download_button("Download AI report (.md)", data=ai_text,
                file_name=f"ai_report_{safe_name(r['company_name'])}_{r['reporting_year']}.md",
                mime="text/markdown")
        with c2:
            full = (f"# Carbon Report — {r['company_name']} · {r['reporting_year']}\n"
                    f"Total: {fmt(total_kg)} | S1: {fmt(r['scope1_kgco2e'])} | S2: {fmt(r['scope2_kgco2e'])} | S3: {fmt(r['scope3_kgco2e'])}\n\n{ai_text}")
            st.download_button("Download full report (.txt)", data=full,
                file_name=f"carbon_report_{safe_name(r['company_name'])}_{r['reporting_year']}.txt",
                mime="text/plain")

    elif ai_is_error:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        if "quota" in ai_text.lower() or "429" in ai_text:
            err_title = "API quota exceeded"
            err_body  = ("Your API key has no remaining credits. "
                         "For OpenRouter: <strong>openrouter.ai → Credits</strong>. "
                         "For OpenAI: <strong>platform.openai.com → Settings → Billing</strong>.")
        elif "401" in ai_text or "Unauthorized" in ai_text:
            err_title = "Invalid API key"
            err_body  = "Check that <code>OPENROUTER_API_KEY</code> or <code>OPENAI_API_KEY</code> in <code>.env</code> is correct."
        else:
            err_title = "AI analysis unavailable"
            err_body  = "The AI agent could not complete the report. The numerical results above are still valid."
        st.markdown(
            f'<div class="bwn"><strong>{err_title}</strong> — {err_body}'
            f'<br><span style="font-size:.72rem;color:var(--t3);margin-top:4px;display:block">'
            f'The numerical report above is complete and accurate. AI analysis is optional.</span></div>',
            unsafe_allow_html=True,
        )

    elif not HAS_AI:
        st.markdown("<div class='stitle'>AI Analysis</div>", unsafe_allow_html=True)
        st.markdown(
            '<div class="binf">Set <code>OPENROUTER_API_KEY</code> or <code>OPENAI_API_KEY</code> '
            'in <code>.env</code> to enable the AI narrative report.</div>',
            unsafe_allow_html=True,
        )

    # ── Detailed breakdown ────────────────────────────────────────────────────
    st.markdown("<div class='stitle'>Detailed breakdown</div>", unsafe_allow_html=True)
    df_d = pd.DataFrame([{
        "Category":      e["category"],
        "Emission type": scope_label(e["scope"], utype)[1],
        "kgCO₂e":       round(e["value_kgco2e"], 3),
        "tCO₂e":        round(e["value_kgco2e"]/1000, 5),
        "% of total":   f"{e['value_kgco2e']/max(total_kg,1e-9)*100:.1f}%",
    } for e in emissions])

    def color_scope(v: str) -> str:
        m = {
            "Direct emissions":"color:#C0392B","Vehicle & heating":"color:#C0392B",
            "Purchased energy":"color:#B7770D","Electricity & energy":"color:#B7770D",
            "Value chain":"color:#1D4ED8","Travel & activities":"color:#1D4ED8",
        }
        return m.get(v, "")

    st.dataframe(df_d.style.map(color_scope, subset=["Emission type"]), hide_index=True, height=min(460, 48+len(emissions)*33))

    # ── Actions ───────────────────────────────────────────────────────────────
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    ca, cb, cc = st.columns(3, gap="medium")
    with ca:
        if st.button("New calculation", type="primary"):
            st.session_state.update(sources=[], report=None, ai_report=None, step=0)
            st.rerun()
    with cb:
        st.download_button(
            "Download JSON", data=json.dumps(r, indent=2),
            file_name=f"carbon_{safe_name(r['company_name'])}_{r['reporting_year']}.json",
            mime="application/json",
        )
    with cc:
        csv_out = "category,scope,kgco2e,tco2e\n" + "\n".join(
            f"{e['category']},{e['scope']},{e['value_kgco2e']:.3f},{e['value_kgco2e']/1000:.5f}"
            for e in emissions
        )
        st.download_button(
            "Download CSV", data=csv_out,
            file_name=f"carbon_{safe_name(r['company_name'])}_{r['reporting_year']}.csv",
            mime="text/csv",
        )
