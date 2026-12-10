"""
src/utils/carbon_agent.py
LangChain ReACT agent — OpenRouter + OpenAI compatible.

Priority:
  1. OPENROUTER_API_KEY → https://openrouter.ai/api/v1
  2. OPENAI_API_KEY + OPENAI_BASE_URL
  3. OPENAI_API_KEY alone
"""
from __future__ import annotations

import json
import logging
import os
import time

logger = logging.getLogger(__name__)
_agent = None


def _get_llm():
    from langchain_openai import ChatOpenAI

    or_key = os.getenv("OPENROUTER_API_KEY", "")
    oa_key = os.getenv("OPENAI_API_KEY", "")
    base_url = os.getenv("OPENAI_BASE_URL", "")

    if or_key:
        model = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
        llm = ChatOpenAI(
            model=model,
            temperature=0,
            api_key=or_key,
            base_url=base_url or "https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost:8502"),
                "X-Title": os.getenv("OPENROUTER_APP_NAME", "CarbonOS"),
            },
        )
        return llm, f"OpenRouter ({model})"
    if oa_key:
        model = os.getenv("MODEL_NAME", "gpt-4o-mini")
        kw = {"model": model, "temperature": 0, "api_key": oa_key}
        if base_url:
            kw["base_url"] = base_url
        return ChatOpenAI(**kw), f"OpenAI ({model})"
    raise RuntimeError("No API key. Set OPENROUTER_API_KEY or OPENAI_API_KEY in .env")


def _build_tools():
    from langchain_core.tools import tool
    from src.models.co2_calculator import (
        CO2Calculator,
        CloudProvider,
        ELECTRICITY_FACTORS,
        FUEL_EMISSION_FACTORS,
        FlightClass,
        FuelType,
        TRANSPORT_FACTORS,
    )

    calc = CO2Calculator()

    @tool
    def calculate_electricity(input_json: str) -> str:
        """Calculate Scope 2 CO2 from electricity. Input JSON: {"kwh": float, "country_code": "FR"}"""
        try:
            d = json.loads(input_json)
            return json.dumps(
                calc.electricity_consumption(float(d["kwh"]), d.get("country_code", "WORLD")).to_dict()
            )
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_fuel(input_json: str) -> str:
        """Calculate Scope 1 CO2 from fuel. Input JSON: {"fuel_type": "diesel", "quantity": 100}. Types: petrol,diesel,natural_gas,lpg,coal,heating_oil"""
        try:
            d = json.loads(input_json)
            return json.dumps(
                calc.fuel_combustion(FuelType(d["fuel_type"]), float(d["quantity"])).to_dict()
            )
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_flight(input_json: str) -> str:
        """Calculate Scope 3 CO2 from flights (includes radiative forcing x1.9).
        Input JSON: {"distance_km": 5840, "passengers": 1, "flight_class": "economy", "trips_per_year": 1}
        IMPORTANT: Flights are discrete events. Use trips_per_year for annual total, NOT period multipliers."""
        try:
            d = json.loads(input_json)
            trips = int(d.get("trips_per_year", 1))
            r = calc.flight(
                float(d["distance_km"]),
                int(d.get("passengers", 1)),
                FlightClass(d.get("flight_class", "economy")),
            )
            rd = r.to_dict()
            if trips > 1:
                rd["value_kgco2e"] = round(rd["value_kgco2e"] * trips, 4)
                rd["metadata"]["trips_per_year"] = trips
            return json.dumps(rd)
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_transport(input_json: str) -> str:
        """Calculate CO2 from ground transport. Input JSON: {"vehicle_type": "car_petrol_medium", "km": 100, "occupancy": 1}"""
        try:
            d = json.loads(input_json)
            return json.dumps(
                calc.vehicle_km(d["vehicle_type"], float(d["km"]), int(d.get("occupancy", 1))).to_dict()
            )
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_cloud(input_json: str) -> str:
        """Calculate Scope 2 CO2 from cloud compute. Input JSON: {"provider":"aws","cpu_hours":100,"gpu_type":"a100","gpu_hours":10}"""
        try:
            d = json.loads(input_json)
            return json.dumps(
                calc.cloud_compute(
                    CloudProvider(d.get("provider", "generic")),
                    float(d.get("cpu_hours", 0)),
                    d.get("gpu_type"),
                    float(d.get("gpu_hours", 0)),
                ).to_dict()
            )
        except Exception as e:
            return f"Error: {e}"

    @tool
    def convert_to_equivalents(input_json: str) -> str:
        """Convert kgCO2e to equivalents. Input JSON: {"kgco2e": 1000}"""
        try:
            kg = float(json.loads(input_json)["kgco2e"])
            return json.dumps({
                "kgco2e": kg,
                "trees": CO2Calculator.tree_equivalent(kg),
                "car_km": CO2Calculator.car_km_equivalent(kg),
            })
        except Exception as e:
            return f"Error: {e}"

    @tool
    def list_emission_factors(category: str) -> str:
        """List emission factors. Input: electricity, fuel, or transport"""
        c = category.lower()
        if "electricity" in c:
            return json.dumps(ELECTRICITY_FACTORS)
        if "fuel" in c:
            return json.dumps({k.value: v for k, v in FUEL_EMISSION_FACTORS.items()})
        if "transport" in c:
            return json.dumps(TRANSPORT_FACTORS)
        return json.dumps({"categories": ["electricity", "fuel", "transport"]})

    return [
        calculate_electricity,
        calculate_fuel,
        calculate_flight,
        calculate_transport,
        calculate_cloud,
        convert_to_equivalents,
        list_emission_factors,
    ]


def get_agent():
    global _agent
    if _agent is not None:
        return _agent
    try:
        llm, backend = _get_llm()
    except RuntimeError as e:
        logger.warning(str(e))
        return None
    try:
        from langchain_core.messages import SystemMessage
        from langgraph.prebuilt import create_react_agent

        system = SystemMessage(content=(
            "You are a senior carbon footprint analyst, GHG Protocol certified.\n"
            "Always use tools to compute emissions. Never guess numeric values.\n"
            "Scope: 1=direct fuels, 2=electricity/cloud, 3=flights/transport/waste.\n"
            "For full footprint reports, produce structured Markdown: executive summary, "
            "scope breakdown, hotspots, action plan (with savings), trajectory."
        ))
        _agent = create_react_agent(llm, _build_tools(), prompt=system)
        logger.info("Carbon agent ready — %s", backend)
        return _agent
    except ImportError as e:
        logger.error("Missing dep: %s", e)
        return None
    except Exception as e:
        logger.error("Agent init failed: %s", e)
        return None


def run_carbon_agent(query: str, system_prompt: str | None = None) -> dict:
    """Run a carbon analysis query. Returns dict with answer or error."""
    t0 = time.time()
    # Direct LLM call when a structured profile report prompt is supplied (faster & cleaner than ReACT loop)
    if system_prompt is not None:
        try:
            llm, backend = _get_llm()
            from langchain_core.messages import HumanMessage, SystemMessage

            resp = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=query)])
            answer = resp.content if hasattr(resp, "content") else str(resp)
            return {
                "query": query,
                "answer": answer or "No response.",
                "agent": backend,
                "latency_ms": int((time.time() - t0) * 1000),
            }
        except RuntimeError as e:
            return {"error": str(e), "query": query}
        except Exception as e:
            logger.error("Direct LLM advisor error: %s", e)
            return {"error": str(e), "query": query}

    agent = get_agent()
    if agent is None:
        hint = "OPENROUTER_API_KEY" if not os.getenv("OPENROUTER_API_KEY") else "OPENAI_API_KEY"
        return {"error": f"Agent unavailable — set {hint} in .env"}
    try:
        result = agent.invoke({"messages": [("user", query)]})
        msgs = result.get("messages", [])
        answer = next(
            (m.content for m in reversed(msgs) if hasattr(m, "content") and m.content),
            "No response.",
        )
        return {
            "query": query,
            "answer": answer,
            "agent": "ReACT/LangGraph",
            "latency_ms": int((time.time() - t0) * 1000),
        }
    except Exception as e:
        logger.error("Agent error: %s", e)
        return {"error": str(e), "query": query}
