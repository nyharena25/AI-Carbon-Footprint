"""
ui/utils/validators.py — CSV/PDF validation and parsing engine.

Relevance scoring: 0-100
  ≥ 70 → valid (green badge)
  45-69 → partial (yellow badge)
  < 45  → invalid → file REFUSED before parsing
"""
import io
import math
import streamlit as st
import pandas as pd

CARB_KWS = [
    "co2","carbon","emission","kwh","energy","electricity","fuel","diesel",
    "petrol","gas","scope","ghg","greenhouse","kgco2","footprint","vehicle",
    "flight","distance","km","litre","mwh","co2e","tco2",
]
IRREL_KWS = [
    "invoice","salary","payroll","marketing","hr","recruitment","earnings",
    "revenue","profit","loss","balance sheet","social media","brand","advertisement",
]


def rel_score(text: str, columns: list = None) -> dict:
    tl    = text.lower()
    co2c  = [c for c in (columns or []) if any(x in c.lower() for x in ["co2","carbon","emission","footprint"])]
    engc  = [c for c in (columns or []) if any(x in c.lower() for x in ["kwh","energy","fuel","distance","km"])]
    colh  = [c for c in (columns or []) if any(kw in c.lower() for kw in CARB_KWS)]
    txth  = [kw for kw in CARB_KWS  if kw in tl]
    irr   = [kw for kw in IRREL_KWS if kw in tl]
    sc = 0
    if co2c:
        sc += 60
    sc += min(len(engc) * 10, 30)
    sc += min(len(txth) * 3, 30)
    sc += min(len(colh) * 5, 20)
    sc -= min(len(irr) * 8, 40)
    sc = max(0, min(100, sc))
    if sc >= 70:
        lv, rs = "valid", f"Carbon data confirmed ({len(co2c)} CO₂ columns)"
    elif sc >= 45:
        lv, rs = "partial", f"Some relevant data ({len(txth)} terms matched)"
    else:
        lv, rs = "invalid", f"No carbon data — irrelevant terms: {irr[:3]}"
    return {"score": sc, "level": lv, "reason": rs, "co2_cols": co2c, "energy_cols": engc}


def parse_csv(fb: bytes, filename: str = "") -> dict:
    try:
        df = None
        for enc in ["utf-8-sig","utf-8","latin-1","cp1252"]:
            try:
                df = pd.read_csv(io.BytesIO(fb), encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        if df is None or df.empty:
            return {"error": "Could not parse file.", "entries": [], "df": None}

        val = rel_score(" ".join(df.columns) + " " + df.head(5).to_string(), df.columns.tolist())
        if val["level"] == "invalid":
            return {
                "error": (
                    f"File does not contain carbon data.\n"
                    f"Score: {val['score']}/100 — {val['reason']}\n"
                    f"Expected: kWh, CO2e, CarbonEmission, fuel, distance columns."
                ),
                "entries": [], "df": df, "validation": val,
            }

        entries  = []
        cc_key   = st.session_state.user_country_code

        if val["co2_cols"]:
            cc2   = val["co2_cols"][0]
            cat_c = next(
                (c for c in df.columns if any(x in c.lower() for x in ["categ","type","source","name","label"])),
                None,
            )
            for i, row in df.iterrows():
                try:
                    v = float(str(row[cc2]).replace(",", "."))
                    if v <= 0 or v > 1_000_000:
                        continue
                    cat = str(row[cat_c]) if cat_c else f"Entry {i+1}"
                    if "tco2" in cc2.lower() or "tonne" in cc2.lower():
                        v *= 1000
                    entries.append({
                        "value_kgco2e": round(v, 2), "scope": 3,
                        "category": str(cat)[:60], "unit": "kgCO₂e",
                        "metadata": {"source": "csv", "column": cc2},
                    })
                except (ValueError, TypeError):
                    continue

        elif val["energy_cols"]:
            try:
                from src.models.co2_calculator import CO2Calculator
                _calc = CO2Calculator()
                kwh_c = next(
                    (c for c in val["energy_cols"] if "kwh" in c.lower() or "energy" in c.lower()),
                    val["energy_cols"][0],
                )
                for _, row in df.iterrows():
                    try:
                        kwh = float(str(row[kwh_c]).replace(",", "."))
                        if kwh <= 0:
                            continue
                        r2 = _calc.electricity_consumption(kwh, cc_key)
                        entries.append(r2.to_dict())
                    except (ValueError, TypeError):
                        continue
            except ImportError:
                return {"error": "CO2Calculator not available.", "entries": [], "df": df, "validation": val}

        if not entries:
            return {"error": "No usable numeric values found.", "entries": [], "df": df, "validation": val}

        stats = {
            "rows_total":   len(df),
            "rows_valid":   len(entries),
            "total_kgco2e": sum(e["value_kgco2e"] for e in entries),
        }
        return {"entries": entries, "df": df, "validation": val, "stats": stats, "error": None}

    except Exception as e:
        return {"error": f"Parse error: {e}", "entries": [], "df": None}


def parse_pdf(fb: bytes) -> dict:
    import re
    text = ""
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(fb))
        text = "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception:
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(fb))
            text = "\n".join(p.extract_text() or "" for p in reader.pages)
        except Exception as e:
            return {"error": f"PDF read error: {e}", "entries": []}

    if len(text.strip()) < 50:
        return {"error": "PDF is scanned — no extractable text. Export to CSV.", "entries": []}

    val = rel_score(text[:3000])
    if val["level"] == "invalid":
        return {
            "error": (
                f"PDF does not contain carbon data (score {val['score']}/100).\n"
                f"{val['reason']}"
            ),
            "entries": [], "validation": val,
        }

    entries = []
    patterns = [
        (r"[Ss]cope\s*1[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2", 1),
        (r"[Ss]cope\s*2[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2", 2),
        (r"[Ss]cope\s*3[^:\n]{0,30}:\s*([\d,\.]+)\s*(kt|mt|t|kg)?[\s]*CO2", 3),
        (r"([\d,\.]+)\s*(kt|mt|t|kg)\s*CO2e?", 3),
    ]
    for pattern, scope in patterns:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            try:
                raw  = float(m.group(1).replace(",", ""))
                unit = (m.group(2) or "t").lower().strip()
                kg   = raw * {"kg":1,"t":1000,"kt":1_000_000,"mt":1_000_000_000}.get(unit, 1000)
                if 10 < kg < 100_000_000 and not any(abs(e["value_kgco2e"]-kg) < 1 for e in entries):
                    entries.append({
                        "value_kgco2e": round(kg, 2), "scope": scope,
                        "category": f"PDF — Scope {scope}", "unit": f"{raw} {unit}CO₂e",
                        "metadata": {"source": "pdf"},
                    })
            except (ValueError, TypeError, IndexError):
                continue

    if not entries:
        return {
            "error": f"PDF has carbon keywords (score {val['score']}/100) but no numeric values. Try CSV export.",
            "entries": [], "validation": val,
        }

    return {
        "entries":    entries,
        "validation": val,
        "stats":      {"total_kgco2e": sum(e["value_kgco2e"] for e in entries)},
        "error":      None,
    }


def paged_table(df: "pd.DataFrame", entries: list, stats: dict, page_size: int = 50) -> None:
    from ui.utils.helpers import fmt
    n = len(df)
    pages = math.ceil(n / page_size)
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown(
            f'<div style="padding:6px 0">'
            f'<span style="margin-right:14px;font-size:.75rem;color:var(--t2)"><strong>{n:,}</strong> rows</span>'
            f'<span style="margin-right:14px;font-size:.75rem;color:var(--t2)"><strong>{len(entries):,}</strong> entries</span>'
            f'<span style="font-size:.75rem;color:var(--t2)">Total <strong>{fmt(stats.get("total_kgco2e",0))}</strong></span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c2:
        page = (
            st.selectbox("Page", range(1, pages+1),
                         format_func=lambda x: f"Page {x}/{pages}",
                         label_visibility="collapsed") - 1
        ) if pages > 1 else 0
    st.dataframe(df.iloc[page*page_size : min((page+1)*page_size, n)], hide_index=False, height=240)
