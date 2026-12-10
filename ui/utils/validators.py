"""
ui/utils/validators.py — Fast, vectorized, multi-language CSV / Excel / PDF extractor.

Fixes vs legacy parser:
  - Vectorized numeric parsing (no row-by-row iterrows slowdown)
  - Multi-language headers (EN / FR / ES / DE)
  - Proper column-type routing (CO2e vs Electricity kWh/MWh vs Fuel vs Distance km vs Waste vs Spend)
  - Direct Excel reading without CSV round-trip
  - Supports European & US decimal/thousand formats (1 250,50 / 1,250.50 / 1.250,50)
"""

from __future__ import annotations

import io
import math
import re
from typing import Any

import pandas as pd
import streamlit as st

CARB_KWS = [
    "co2", "carbon", "carbone", "emission", "émission", "kwh", "mwh", "energy", "énergie",
    "electricity", "électricité", "strom", "fuel", "carburant", "diesel", "petrol", "essence",
    "gas", "gaz", "scope", "ghg", "ges", "greenhouse", "kgco2", "tco2", "footprint", "empreinte",
    "vehicle", "véhicule", "flight", "vol", "distance", "km", "litre", "liter", "waste", "déchet",
    "refrigerant", "frigorigène", "freight", "fret", "spend", "dépense", "montant", "heating", "chauffage",
]

IRREL_KWS = [
    "salary", "payroll", "salaire", "recruitment", "recrutement", "social media",
    "advertisement", "publicité", "dividend", "dividende", "birthday", "recipe",
]

_CO2_COL_HINTS = ("co2", "co2e", "carbon", "carbone", "emission", "émission", "ghg", "ges", "footprint", "empreinte")
_ELEC_COL_HINTS = ("kwh", "mwh", "electric", "électri", "strom", "power_kwh", "energy_kwh", "énergie")
_FUEL_COL_HINTS = ("fuel", "carburant", "diesel", "petrol", "essence", "gas_m3", "gaz", "litre", "liter", "heating_oil")
_DIST_COL_HINTS = ("distance", "km", "mileage", "flight_km", "vol_km", "trajet", "commute")
_WASTE_COL_HINTS = ("waste", "déchet", "garbage", "trash", "recycl")
_SPEND_COL_HINTS = ("spend", "dépense", "cost_usd", "amount_usd", "montant", "achat", "procurement")
_LABEL_COL_HINTS = ("categ", "type", "source", "name", "nom", "label", "description", "site", "activity", "activité", "poste")
_SCOPE_COL_HINTS = ("scope", "portée")


def _parse_number_series(series: pd.Series) -> pd.Series:
    """Vectorized parser handling '1 250,50', '1,250.50', '1.250,50', and trailing units."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    s = series.astype(str).str.strip()
    # Strip currency symbols, units, and whitespace thousand separators
    s = s.str.replace(r"[^\d,.\-]", "", regex=True)

    # Handle European format: both '.' and ',' present with ',' last -> 1.250,50
    both_eu = s.str.contains(r"\..*,", regex=True)
    s = s.where(~both_eu, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))

    # Handle US format: both ',' and '.' present with '.' last -> 1,250.50
    both_us = s.str.contains(r",.*\.", regex=True)
    s = s.where(~both_us, s.str.replace(",", "", regex=False))

    # Single comma acting as decimal separator (e.g. '42,5') vs thousand ('1,250')
    only_comma = s.str.contains(",", regex=False) & ~s.str.contains(r"\.", regex=True)
    dec_comma = only_comma & s.str.contains(r",\d{1,2}$", regex=True)
    thou_comma = only_comma & ~dec_comma
    s = s.where(~dec_comma, s.str.replace(",", ".", regex=False))
    s = s.where(~thou_comma, s.str.replace(",", "", regex=False))

    return pd.to_numeric(s, errors="coerce")


def _find_col(columns: list[str], hints: tuple[str, ...]) -> str | None:
    for col in columns:
        cl = str(col).lower()
        if any(h in cl for h in hints):
            return col
    return None


def rel_score(text: str, columns: list[str] | None = None) -> dict[str, Any]:
    """Score how likely a document contains carbon/energy/activity data (0–100)."""
    tl = text.lower()
    cols = [str(c) for c in (columns or [])]
    co2c = [c for c in cols if any(h in c.lower() for h in _CO2_COL_HINTS)]
    actc = [
        c for c in cols
        if any(h in c.lower() for h in (_ELEC_COL_HINTS + _FUEL_COL_HINTS + _DIST_COL_HINTS + _WASTE_COL_HINTS + _SPEND_COL_HINTS))
    ]
    colh = [c for c in cols if any(kw in c.lower() for kw in CARB_KWS)]
    txth = [kw for kw in CARB_KWS if kw in tl]
    irr = [kw for kw in IRREL_KWS if kw in tl]

    sc = 0
    if co2c:
        sc += 65
    if actc:
        sc += 45 + min((len(actc) - 1) * 15, 25)
    sc += min(len(txth) * 4, 30)
    sc += min(len(colh) * 6, 20)
    sc -= min(len(irr) * 10, 50)
    sc = max(0, min(100, sc))

    if sc >= 70:
        lv, rs = "valid", f"Carbon / activity data confirmed ({len(co2c)} CO₂, {len(actc)} activity cols)"
    elif sc >= 45:
        lv, rs = "partial", f"Relevant data detected ({len(txth)} carbon/energy terms matched)"
    else:
        lv, rs = "invalid", f"No carbon/activity data found (unrelated terms: {irr[:3]})"

    return {
        "score": sc,
        "level": lv,
        "reason": rs,
        "co2_cols": co2c,
        "energy_cols": actc,
    }


def _extract_from_dataframe(df: pd.DataFrame, country_code: str = "WORLD") -> dict[str, Any]:
    """Vectorized extraction from a DataFrame into normalized emission entries."""
    from src.models.co2_calculator import CO2Calculator, FuelType

    if df is None or df.empty:
        return {"error": "File is empty or could not be parsed.", "entries": [], "df": None}

    df = df.dropna(how="all").copy()
    cols = [str(c) for c in df.columns]
    df.columns = cols

    sample_txt = " ".join(cols) + " " + df.head(5).to_string()
    val = rel_score(sample_txt, cols)
    if val["level"] == "invalid":
        return {
            "error": (
                f"File does not appear to contain carbon or activity data "
                f"(relevance {val['score']}/100 — {val['reason']}).\n"
                "Expected columns such as CO2e, kWh, fuel/litres, distance/km, waste/kg, or spend."
            ),
            "entries": [],
            "df": df,
            "validation": val,
        }

    calc = CO2Calculator()
    label_col = _find_col(cols, _LABEL_COL_HINTS)
    scope_col = _find_col(cols, _SCOPE_COL_HINTS)
    entries: list[dict[str, Any]] = []
    detected_mode = "unknown"

    labels = (
        df[label_col].fillna("Entry").astype(str).str.slice(0, 60)
        if label_col
        else pd.Series([f"Row {i + 1}" for i in range(len(df))], index=df.index)
    )

    def _scope_series(default_scope: int) -> pd.Series:
        if not scope_col:
            return pd.Series([default_scope] * len(df), index=df.index)
        parsed = df[scope_col].astype(str).str.extract(r"([123])")[0]
        return pd.to_numeric(parsed, errors="coerce").fillna(default_scope).astype(int)

    # 1) Direct CO2e column (highest accuracy)
    co2_col = _find_col(cols, _CO2_COL_HINTS)
    if co2_col:
        detected_mode = f"Direct CO₂e ({co2_col})"
        nums = _parse_number_series(df[co2_col])
        cl = co2_col.lower()
        unit_mult = 1_000_000.0 if "kt" in cl else (1000.0 if ("tco2" in cl or "tonne" in cl or "ton" in cl) else 1.0)
        vals = nums * unit_mult
        valid = vals.notna() & (vals > 0) & (vals < 1e10)
        scopes = _scope_series(3)
        for lbl, v, sc_num in zip(labels[valid], vals[valid], scopes[valid]):
            entries.append({
                "value_kgco2e": round(float(v), 3),
                "scope": int(sc_num),
                "category": str(lbl),
                "unit": "kgCO₂e",
                "metadata": {"source": "file_co2", "column": co2_col},
            })

    # 2) Electricity kWh / MWh column
    elif (elec_col := _find_col(cols, _ELEC_COL_HINTS)):
        detected_mode = f"Electricity ({elec_col})"
        nums = _parse_number_series(df[elec_col])
        mult = 1000.0 if "mwh" in elec_col.lower() else 1.0
        vals = nums * mult
        valid = vals.notna() & (vals > 0)
        for lbl, kwh in zip(labels[valid], vals[valid]):
            r = calc.electricity_consumption(float(kwh), country_code).to_dict()
            r["category"] = f"{lbl} ({float(kwh):,.0f} kWh)"[:60]
            entries.append(r)

    # 3) Fuel litres / m³ column
    elif (fuel_col := _find_col(cols, _FUEL_COL_HINTS)):
        detected_mode = f"Fuel ({fuel_col})"
        fl = fuel_col.lower()
        ftype = (
            FuelType.NATURAL_GAS if ("gas" in fl or "gaz" in fl)
            else FuelType.PETROL if ("petrol" in fl or "essence" in fl)
            else FuelType.DIESEL
        )
        nums = _parse_number_series(df[fuel_col])
        valid = nums.notna() & (nums > 0)
        for lbl, qty in zip(labels[valid], nums[valid]):
            r = calc.fuel_combustion(ftype, float(qty)).to_dict()
            r["category"] = f"{lbl} ({ftype.value})"[:60]
            entries.append(r)

    # 4) Distance / transport km column
    elif (dist_col := _find_col(cols, _DIST_COL_HINTS)):
        detected_mode = f"Transport / Flights ({dist_col})"
        dl = dist_col.lower()
        is_flight = "flight" in dl or "vol" in dl or "air" in dl
        nums = _parse_number_series(df[dist_col])
        valid = nums.notna() & (nums > 0)
        for lbl, km in zip(labels[valid], nums[valid]):
            if is_flight:
                r = calc.flight(float(km)).to_dict()
            else:
                r = calc.vehicle_km("car_petrol_medium", float(km)).to_dict()
            r["category"] = f"{lbl} ({float(km):,.0f} km)"[:60]
            entries.append(r)

    # 5) Waste kg column
    elif (waste_col := _find_col(cols, _WASTE_COL_HINTS)):
        detected_mode = f"Waste ({waste_col})"
        nums = _parse_number_series(df[waste_col])
        valid = nums.notna() & (nums > 0)
        for lbl, kg in zip(labels[valid], nums[valid]):
            r = calc.waste(float(kg), "mixed").to_dict()
            r["category"] = f"{lbl} ({float(kg):,.0f} kg)"[:60]
            entries.append(r)

    # 6) Spend USD/EUR column (Scope 3 Cat 1 EEIO)
    elif (spend_col := _find_col(cols, _SPEND_COL_HINTS)):
        detected_mode = f"Spend EEIO ({spend_col})"
        nums = _parse_number_series(df[spend_col])
        valid = nums.notna() & (nums > 0)
        for lbl, amt in zip(labels[valid], nums[valid]):
            r = calc.purchased_goods_spend("professional_services", float(amt)).to_dict()
            r["category"] = f"{lbl} (${float(amt):,.0f})"[:60]
            entries.append(r)

    if not entries:
        return {
            "error": "No usable positive numeric values found in carbon/activity columns.",
            "entries": [],
            "df": df,
            "validation": val,
        }

    stats = {
        "rows_total": len(df),
        "rows_valid": len(entries),
        "detected_mode": detected_mode,
        "total_kgco2e": sum(e["value_kgco2e"] for e in entries),
    }
    return {"entries": entries, "df": df, "validation": val, "stats": stats, "error": None}


def parse_csv(fb: bytes, filename: str = "", country_code: str | None = None) -> dict[str, Any]:
    """Parse CSV bytes (auto-detects separator ',' or ';' and encoding)."""
    cc = country_code or st.session_state.get("user_country_code", "WORLD")
    try:
        df = None
        for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
            try:
                df = pd.read_csv(io.BytesIO(fb), encoding=enc, sep=None, engine="python")
                break
            except UnicodeDecodeError:
                continue
        return _extract_from_dataframe(df, cc)
    except Exception as e:
        return {"error": f"CSV parse error: {e}", "entries": [], "df": None}


def parse_excel(fb: bytes, filename: str = "", country_code: str | None = None) -> dict[str, Any]:
    """Read Excel (.xlsx / .xls) directly without intermediate CSV serialization."""
    cc = country_code or st.session_state.get("user_country_code", "WORLD")
    try:
        df = pd.read_excel(io.BytesIO(fb))
        return _extract_from_dataframe(df, cc)
    except Exception as e:
        return {"error": f"Excel parse error: {e}", "entries": [], "df": None}


def parse_pdf(fb: bytes, country_code: str | None = None) -> dict[str, Any]:
    """Extract Scope 1/2/3 totals, CO2e figures, or utility kWh values from PDF reports/bills."""
    cc = country_code or st.session_state.get("user_country_code", "WORLD")
    text = ""
    try:
        import pypdf

        reader = pypdf.PdfReader(io.BytesIO(fb))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        return {"error": f"PDF read error: {e}", "entries": []}

    if len(text.strip()) < 40:
        return {"error": "PDF appears to be a scanned image — no selectable text. Export to CSV/Excel.", "entries": []}

    val = rel_score(text[:4000])
    if val["level"] == "invalid":
        return {
            "error": f"PDF does not contain carbon or energy data (score {val['score']}/100). {val['reason']}",
            "entries": [],
            "validation": val,
        }

    entries: list[dict[str, Any]] = []
    co2_patterns = [
        (r"(?:scope|portée)\s*1[^:\n]{0,35}[:\-]\s*([\d\s,\.]+)\s*(kt|mt|t|kg)?\s*CO2", 1, "PDF — Scope 1"),
        (r"(?:scope|portée)\s*2[^:\n]{0,35}[:\-]\s*([\d\s,\.]+)\s*(kt|mt|t|kg)?\s*CO2", 2, "PDF — Scope 2"),
        (r"(?:scope|portée)\s*3[^:\n]{0,35}[:\-]\s*([\d\s,\.]+)\s*(kt|mt|t|kg)?\s*CO2", 3, "PDF — Scope 3"),
        (r"([\d,\.]+)\s*(kt|mt|t|kg)\s*CO2e?", 3, "PDF — Reported CO₂e"),
    ]
    unit_map = {"kg": 1.0, "t": 1000.0, "kt": 1_000_000.0, "mt": 1_000_000_000.0}

    for pattern, scope, label in co2_patterns:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            raw_s = m.group(1).replace(" ", "").replace(",", "")
            try:
                raw = float(raw_s)
            except ValueError:
                continue
            unit = (m.group(2) or "t").lower().strip()
            kg = raw * unit_map.get(unit, 1000.0)
            if 5 < kg < 1e10 and not any(abs(e["value_kgco2e"] - kg) < 1 for e in entries):
                entries.append({
                    "value_kgco2e": round(kg, 2),
                    "scope": scope,
                    "category": label,
                    "unit": f"{raw:g} {unit}CO₂e",
                    "metadata": {"source": "pdf"},
                })

    # Fallback: extract utility electricity bill kWh / MWh
    if not entries:
        from src.models.co2_calculator import CO2Calculator

        calc = CO2Calculator()
        for m in re.finditer(r"([\d,\.]+)\s*(mwh|kwh)\b", text, re.IGNORECASE):
            try:
                val_num = float(m.group(1).replace(",", ""))
            except ValueError:
                continue
            kwh = val_num * (1000.0 if m.group(2).lower() == "mwh" else 1.0)
            if 10 <= kwh <= 1e9:
                r = calc.electricity_consumption(kwh, cc).to_dict()
                r["category"] = f"PDF utility bill ({kwh:,.0f} kWh)"
                entries.append(r)
                break

    if not entries:
        return {
            "error": f"PDF matched carbon terms ({val['score']}/100) but no numeric CO₂e or kWh values were found.",
            "entries": [],
            "validation": val,
        }

    return {
        "entries": entries,
        "validation": val,
        "stats": {"total_kgco2e": sum(e["value_kgco2e"] for e in entries), "detected_mode": "PDF text extraction"},
        "error": None,
    }


def paged_table(df: pd.DataFrame, entries: list[dict], stats: dict, page_size: int = 50) -> None:
    from ui.utils.helpers import fmt

    n = len(df)
    pages = max(1, math.ceil(n / page_size))
    c1, c2 = st.columns([3, 2])
    with c1:
        mode = stats.get("detected_mode", "")
        mode_tag = f' · <span style="color:var(--brand)">{mode}</span>' if mode else ""
        st.markdown(
            f'<div style="padding:6px 0">'
            f'<span style="margin-right:12px;font-size:.75rem;color:var(--t2)"><strong>{n:,}</strong> rows</span>'
            f'<span style="margin-right:12px;font-size:.75rem;color:var(--t2)"><strong>{len(entries):,}</strong> extracted</span>'
            f'<span style="font-size:.75rem;color:var(--t2)">Total <strong>{fmt(stats.get("total_kgco2e", 0))}</strong>{mode_tag}</span>'
            f"</div>",
            unsafe_allow_html=True,
        )
    with c2:
        page = (
            st.selectbox(
                "Page",
                range(1, pages + 1),
                format_func=lambda x: f"Page {x}/{pages}",
                label_visibility="collapsed",
            )
            - 1
            if pages > 1
            else 0
        )
    st.dataframe(df.iloc[page * page_size : min((page + 1) * page_size, n)], hide_index=False, height=220)
