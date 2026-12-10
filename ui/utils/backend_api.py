"""
ui/utils/backend_api.py — Fast, proxy-safe Streamlit-to-FastAPI bridge.
Bypasses HTTP_PROXY for loopback addresses (127.0.0.1 / localhost / ::1)
so local calls never fail with HTTP 400 "Direct IP access is not allowed".
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Tuple
from urllib import error, parse, request

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
_HEALTH_CACHE: dict[str, Any] = {"ts": 0.0, "url": "", "result": None}
_HEALTH_TTL_SEC = 15.0


def get_backend_base_url() -> str:
    """Resolve backend URL from env, with local default."""
    base = os.getenv("BACKEND_URL") or os.getenv("API_BASE_URL") or "http://127.0.0.1:8000"
    return base.rstrip("/")


def _open_url(req: request.Request, timeout: int):
    """Open URL, bypassing system HTTP_PROXY for localhost/loopback endpoints."""
    host = (parse.urlparse(req.full_url).hostname or "").lower()
    if host in _LOOPBACK_HOSTS:
        opener = request.build_opener(request.ProxyHandler({}))
        return opener.open(req, timeout=timeout)
    return request.urlopen(req, timeout=timeout)


def health_check(timeout: int = 3, force: bool = False) -> Dict[str, Any]:
    """Ping backend health endpoint (cached for 15s to keep UI reruns instant)."""
    url = f"{get_backend_base_url()}/api/health"
    now = time.monotonic()
    if (
        not force
        and _HEALTH_CACHE["result"] is not None
        and _HEALTH_CACHE["url"] == url
        and (now - _HEALTH_CACHE["ts"]) < _HEALTH_TTL_SEC
    ):
        return _HEALTH_CACHE["result"]

    try:
        req = request.Request(url, method="GET")
        with _open_url(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            status = resp.getcode()
        res = {
            "url": url,
            "status_code": status,
            "ok": 200 <= status < 300,
            "body": body[:1000],
        }
    except Exception as exc:
        res = {
            "url": url,
            "status_code": None,
            "ok": False,
            "body": "",
            "error": str(exc),
        }

    _HEALTH_CACHE.update(ts=now, url=url, result=res)
    return res


def _annualized(value: float, md: Dict[str, Any]) -> float:
    mult = md.get("multiplier", 1)
    try:
        return float(value) * float(mult)
    except Exception:
        return float(value)


def build_payload_from_sources(
    sources: List[Dict[str, Any]],
    company_name: str,
    reporting_year: int,
) -> Tuple[Dict[str, Any], List[str]]:
    """Convert UI source entries to FullCalculationInput payload format."""
    payload: Dict[str, Any] = {
        "company_name": company_name,
        "reporting_year": reporting_year,
        "electricity": [],
        "fuels": [],
        "refrigerants": [],
        "flights": [],
        "transport": [],
        "freight": [],
        "commute": [],
        "cloud_compute": [],
        "waste": [],
        "purchased_goods": [],
        "diet": [],
        "lifestyle_goods": [],
        "custom_emissions": [],
    }
    unmapped: List[str] = []

    for idx, src in enumerate(sources):
        md = src.get("metadata") or {}
        label = src.get("category", f"source_{idx}")

        if "kwh" in md:
            payload["electricity"].append({
                "kwh": _annualized(md.get("kwh", 0), md),
                "country_code": md.get("country", "WORLD"),
                "method": md.get("method", "location_based"),
                "renewable_pct": float(md.get("renewable_pct", 0.0)),
            })
            continue

        if "fuel_type" in md and "quantity" in md:
            payload["fuels"].append({
                "fuel_type": md.get("fuel_type"),
                "quantity": _annualized(md.get("quantity", 0), md),
            })
            continue

        if "refrigerant" in md and "kg_leaked" in md:
            payload["refrigerants"].append({
                "refrigerant": md.get("refrigerant"),
                "kg_leaked": _annualized(md.get("kg_leaked", 0), md),
            })
            continue

        if "distance_km" in md and "passengers" in md:
            trips = max(int(md.get("trips_per_year", 1)), 1)
            payload["flights"].append({
                "distance_km": float(md.get("distance_km", 0)),
                "passengers": int(md.get("passengers", 1)),
                "flight_class": md.get("class", "economy"),
                "trips_per_year": trips,
                "include_radiative_forcing": bool(md.get("radiative_forcing_included", True)),
            })
            continue

        if "mode" in md and "tonne_km" in md:
            payload["freight"].append({
                "mode": md.get("mode"),
                "tonne_km": _annualized(md.get("tonne_km", 0), md),
            })
            continue

        if "vehicle" in md and "km_per_day" in md:
            payload["commute"].append({
                "vehicle_type": md.get("vehicle"),
                "km_per_day": float(md.get("km_per_day", 0)),
                "working_days": int(md.get("working_days", 220)),
                "employees": int(md.get("employees", 1)),
            })
            continue

        if "vehicle_type" in md and "km" in md:
            payload["transport"].append({
                "vehicle_type": md.get("vehicle_type"),
                "km": _annualized(md.get("km", 0), md),
                "occupancy": int(md.get("occupancy", 1)),
                "scope": src.get("scope"),
            })
            continue

        if "provider" in md and "cpu_hours" in md:
            payload["cloud_compute"].append({
                "provider": md.get("provider"),
                "cpu_hours": _annualized(md.get("cpu_hours", 0), md),
                "gpu_type": md.get("gpu_type"),
                "gpu_hours": _annualized(md.get("gpu_hours", 0), md),
                "region_country": md.get("region_country", "WORLD"),
            })
            continue

        if "waste_kg" in md and "waste_type" in md:
            payload["waste"].append({
                "waste_kg": _annualized(md.get("waste_kg", 0), md),
                "waste_type": md.get("waste_type", "mixed"),
            })
            continue

        if "spend_category" in md and "amount_usd" in md:
            payload["purchased_goods"].append({
                "category": md.get("spend_category"),
                "amount_usd": _annualized(md.get("amount_usd", 0), md),
            })
            continue

        if "diet_type" in md:
            payload["diet"].append({
                "diet_type": md.get("diet_type"),
                "adult_equivalents": float(md.get("adult_equivalents", 1.0)),
            })
            continue

        if "lifestyle_level" in md:
            payload["lifestyle_goods"].append({
                "level": md.get("lifestyle_level"),
                "adult_equivalents": float(md.get("adult_equivalents", 1.0)),
            })
            continue

        if "value_kgco2e" in src and float(src["value_kgco2e"]) > 0:
            payload["custom_emissions"].append({
                "scope": int(src.get("scope", 3)),
                "category": label,
                "value_kgco2e": float(src["value_kgco2e"]),
                "unit": str(src.get("unit", "kgCO2e")),
                "metadata": md,
            })
            continue

        unmapped.append(label)

    return payload, unmapped


def _calculate_locally(
    sources: List[Dict[str, Any]],
    company_name: str,
    reporting_year: int,
) -> Dict[str, Any]:
    """Direct CO2Calculator fallback when the FastAPI server isn't running."""
    from src.models.co2_calculator import CO2Calculator, EmissionResult

    calc = CO2Calculator()
    results = [
        EmissionResult(
            value_kgco2e=float(s["value_kgco2e"]),
            scope=int(s.get("scope", 3)),
            category=str(s.get("category", "Emission source")),
            unit=str(s.get("unit", "kgCO2e")),
            metadata=dict(s.get("metadata") or {}),
        )
        for s in sources
        if float(s.get("value_kgco2e", 0)) > 0
    ]
    report = calc.build_report(results, company_name, reporting_year)
    d = report.to_dict()
    total = report.total_kgco2e
    d["equivalents"] = {
        "trees_needed_per_year": CO2Calculator.tree_equivalent(total),
        "car_km_equivalent": CO2Calculator.car_km_equivalent(total),
        "smartphone_charges": CO2Calculator.smartphone_charges_equivalent(total),
    }
    return d


def calculate_report(
    sources: List[Dict[str, Any]],
    company_name: str,
    reporting_year: int,
    timeout: int = 15,
) -> Dict[str, Any]:
    """Call backend full calculation API (with automatic local fallback if offline)."""
    payload, unmapped = build_payload_from_sources(sources, company_name, reporting_year)
    url = f"{get_backend_base_url()}/api/v1/calculate/"
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )

    try:
        with _open_url(req, timeout=timeout) as resp:
            response_status = resp.getcode()
            response_body = resp.read().decode("utf-8", errors="replace")
    except error.HTTPError as exc:
        response_status = exc.code
        response_body = exc.read().decode("utf-8", errors="replace")
    except Exception as exc:
        # Backend unreachable — compute accurately locally so the user is never blocked
        local_report = _calculate_locally(sources, company_name, reporting_year)
        return {
            "report": local_report,
            "debug": {
                "mode": "local_fallback",
                "request_url": url,
                "reason": str(exc),
                "unmapped_sources": unmapped,
            },
        }

    debug = {
        "mode": "api",
        "request_url": url,
        "request_payload": payload,
        "response_status": response_status,
        "response_body": response_body[:2000],
        "unmapped_sources": unmapped,
    }

    if not (200 <= response_status < 300):
        raise RuntimeError(
            f"Backend request failed with HTTP {response_status}: {response_body[:500]}"
        )

    return {
        "report": json.loads(response_body),
        "debug": debug,
    }
