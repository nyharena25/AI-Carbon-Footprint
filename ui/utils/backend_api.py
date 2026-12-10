"""
ui/utils/backend_api.py - Streamlit to FastAPI bridge utilities.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, List, Tuple
from urllib import request, error


def get_backend_base_url() -> str:
    """Resolve backend URL from env, with local default."""
    base = os.getenv("BACKEND_URL") or os.getenv("API_BASE_URL") or "http://127.0.0.1:8000"
    return base.rstrip("/")


def health_check(timeout: int = 5) -> Dict[str, Any]:
    """Ping backend health endpoint and return debug details."""
    url = f"{get_backend_base_url()}/api/health"
    try:
        req = request.Request(url, method="GET")
        with request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            status = resp.getcode()
        return {
            "url": url,
            "status_code": status,
            "ok": 200 <= status < 300,
            "body": body[:1000],
        }
    except Exception as exc:
        return {
            "url": url,
            "status_code": None,
            "ok": False,
            "body": "",
            "error": str(exc),
        }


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
        "flights": [],
        "transport": [],
        "cloud_compute": [],
        "waste": [],
        "custom_emissions": [],
    }
    unmapped: List[str] = []

    for idx, src in enumerate(sources):
        md = src.get("metadata") or {}
        label = src.get("category", f"source_{idx}")

        if "kwh" in md:
            payload["electricity"].append(
                {
                    "kwh": _annualized(md.get("kwh", 0), md),
                    "country_code": md.get("country", "WORLD"),
                    "method": md.get("method", "location_based"),
                }
            )
            continue

        if "fuel_type" in md and "quantity" in md:
            payload["fuels"].append(
                {
                    "fuel_type": md.get("fuel_type"),
                    "quantity": _annualized(md.get("quantity", 0), md),
                }
            )
            continue

        if "distance_km" in md and "passengers" in md:
            trips = max(int(md.get("trips_per_year", 1)), 1)
            payload["flights"].append(
                {
                    "distance_km": float(md.get("distance_km", 0)),
                    "passengers": int(md.get("passengers", 1)),
                    "flight_class": md.get("class", "economy"),
                    "trips_per_year": trips,
                    "include_radiative_forcing": bool(md.get("radiative_forcing_included", True)),
                }
            )
            continue

        if "vehicle_type" in md and "km" in md:
            payload["transport"].append(
                {
                    "vehicle_type": md.get("vehicle_type"),
                    "km": _annualized(md.get("km", 0), md),
                    "occupancy": int(md.get("occupancy", 1)),
                }
            )
            continue

        if "provider" in md and "cpu_hours" in md:
            payload["cloud_compute"].append(
                {
                    "provider": md.get("provider"),
                    "cpu_hours": _annualized(md.get("cpu_hours", 0), md),
                    "gpu_type": md.get("gpu_type"),
                    "gpu_hours": _annualized(md.get("gpu_hours", 0), md),
                    "region_country": md.get("region_country", "WORLD"),
                }
            )
            continue

        if "waste_kg" in md and "waste_type" in md:
            payload["waste"].append(
                {
                    "waste_kg": _annualized(md.get("waste_kg", 0), md),
                    "waste_type": md.get("waste_type", "mixed"),
                }
            )
            continue

        if "value_kgco2e" in src and float(src["value_kgco2e"]) > 0:
            payload["custom_emissions"].append(
                {
                    "scope": int(src.get("scope", 3)),
                    "category": label,
                    "value_kgco2e": float(src["value_kgco2e"]),
                    "unit": str(src.get("unit", "kgCO2e")),
                    "metadata": md,
                }
            )
            continue

        unmapped.append(label)

    return payload, unmapped


def calculate_report(
    sources: List[Dict[str, Any]],
    company_name: str,
    reporting_year: int,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Call backend full calculation API and return report plus debug payload."""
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
        with request.urlopen(req, timeout=timeout) as resp:
            response_status = resp.getcode()
            response_body = resp.read().decode("utf-8", errors="replace")
    except error.HTTPError as exc:
        response_status = exc.code
        response_body = exc.read().decode("utf-8", errors="replace")

    debug = {
        "request_url": url,
        "request_payload": payload,
        "response_status": response_status,
        "response_body": response_body[:3000],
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
