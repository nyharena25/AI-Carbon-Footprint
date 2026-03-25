"""
src/utils/carbon_agent.py
LangChain ReACT agent — compatible LangChain >= 1.0 / LangGraph >= 1.0
Uses langgraph.prebuilt.create_react_agent (recommended in langchain 1.x)
"""

from __future__ import annotations
import json
import logging
import os

logger = logging.getLogger(__name__)
_agent = None   # cached compiled graph


def _build_tools():
    from langchain_core.tools import tool
    from src.models.co2_calculator import (
        CO2Calculator, FuelType, FlightClass, CloudProvider
    )
    calc = CO2Calculator()

    @tool
    def calculate_electricity(input_json: str) -> str:
        """Calculate Scope 2 CO2 from electricity. Input JSON: {"kwh": float, "country_code": "FR"}. country_code options: FR, DE, GB, US, CN, IN, WORLD"""
        try:
            data = json.loads(input_json)
            r = calc.electricity_consumption(float(data["kwh"]), data.get("country_code","WORLD"))
            return json.dumps(r.to_dict())
        except Exception as e:
            return f"Error: {e}. Expected: {{\"kwh\": 1000, \"country_code\": \"FR\"}}"

    @tool
    def calculate_fuel(input_json: str) -> str:
        """Calculate Scope 1 CO2 from fuel combustion. Input JSON: {"fuel_type": "diesel", "quantity": 100}. fuel_type: petrol(L), diesel(L), natural_gas(m3), lpg(L), coal(kg), heating_oil(L)"""
        try:
            data = json.loads(input_json)
            r = calc.fuel_combustion(FuelType(data["fuel_type"]), float(data["quantity"]))
            return json.dumps(r.to_dict())
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_flight(input_json: str) -> str:
        """Calculate Scope 3 CO2 from air travel (includes radiative forcing). Input JSON: {"distance_km": 5840, "passengers": 1, "flight_class": "economy"}. flight_class: economy, business, first"""
        try:
            data = json.loads(input_json)
            r = calc.flight(
                distance_km  = float(data["distance_km"]),
                passengers   = int(data.get("passengers", 1)),
                flight_class = FlightClass(data.get("flight_class", "economy")),
            )
            return json.dumps(r.to_dict())
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_transport(input_json: str) -> str:
        """Calculate CO2 from ground transport. Input JSON: {"vehicle_type": "car_petrol_medium", "km": 100, "occupancy": 1}. vehicle_type: car_petrol_medium, car_diesel_medium, car_electric, motorcycle, bus, train_intercity, train_tgv"""
        try:
            data = json.loads(input_json)
            r = calc.vehicle_km(data["vehicle_type"], float(data["km"]), int(data.get("occupancy",1)))
            return json.dumps(r.to_dict())
        except Exception as e:
            return f"Error: {e}"

    @tool
    def calculate_cloud(input_json: str) -> str:
        """Calculate Scope 2 CO2 from cloud computing. Input JSON: {"provider": "aws", "cpu_hours": 100, "gpu_type": "a100", "gpu_hours": 10}. provider: aws, gcp, azure, generic. gpu_type: t4, v100, a100, h100"""
        try:
            data = json.loads(input_json)
            r = calc.cloud_compute(
                provider  = CloudProvider(data.get("provider", "generic")),
                cpu_hours = float(data.get("cpu_hours", 0)),
                gpu_type  = data.get("gpu_type"),
                gpu_hours = float(data.get("gpu_hours", 0)),
            )
            return json.dumps(r.to_dict())
        except Exception as e:
            return f"Error: {e}"

    @tool
    def convert_to_equivalents(input_json: str) -> str:
        """Convert kgCO2e to real-world equivalents (trees per year, car km, smartphone charges). Input JSON: {"kgco2e": 1000}"""
        try:
            kgco2e = float(json.loads(input_json)["kgco2e"])
            return json.dumps({
                "kgco2e": kgco2e,
                "trees_needed_per_year": CO2Calculator.tree_equivalent(kgco2e),
                "car_km_equivalent":     CO2Calculator.car_km_equivalent(kgco2e),
                "smartphone_charges":    CO2Calculator.smartphone_charges_equivalent(kgco2e),
            })
        except Exception as e:
            return f"Error: {e}"

    @tool
    def list_emission_factors(category: str) -> str:
        """List emission factors for a category. Input: 'electricity', 'fuel', or 'transport'"""
        from src.models.co2_calculator import ELECTRICITY_FACTORS, FUEL_EMISSION_FACTORS, TRANSPORT_FACTORS
        cat = category.strip().lower()
        if "electricity" in cat:
            return json.dumps(ELECTRICITY_FACTORS)
        elif "fuel" in cat:
            return json.dumps({k.value: v for k, v in FUEL_EMISSION_FACTORS.items()})
        elif "transport" in cat:
            return json.dumps(TRANSPORT_FACTORS)
        return json.dumps({"categories": ["electricity", "fuel", "transport"]})

    return [calculate_electricity, calculate_fuel, calculate_flight,
            calculate_transport, calculate_cloud, convert_to_equivalents,
            list_emission_factors]


def get_agent():
    """Build and cache the LangGraph ReACT agent. Compatible with langchain >= 1.0"""
    global _agent
    if _agent is not None:
        return _agent
    
    try:
        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent
        from langchain_core.messages import SystemMessage
        from src.config.llm_config import get_openrouter_config, get_model_for_agent
        
        # Get OpenRouter configuration
        config = get_openrouter_config()
        model_name = get_model_for_agent()
        
        # Initialize ChatOpenAI with OpenRouter support
        llm_kwargs = {
            "model": model_name,
            "temperature": 0,
            "api_key": config["api_key"],
        }
        
        # Add base_url if using OpenRouter
        if config["base_url"]:
            llm_kwargs["base_url"] = config["base_url"]
        
        # Add custom headers if provided
        if config.get("default_headers"):
            llm_kwargs["default_headers"] = config["default_headers"]
        
        llm = ChatOpenAI(**llm_kwargs)
        tools = _build_tools()
        system = SystemMessage(content=(
            "You are an expert carbon footprint analyst following GHG Protocol.\n"
            "Always use tools to compute emissions. Never guess values.\n"
            "Identify scope: 1=fuels/direct, 2=electricity/cloud, 3=flights/freight/waste.\n"
            "Return totals in kgCO2e with equivalents."
        ))
        _agent = create_react_agent(llm, tools, prompt=system)
        logger.info(f"✅ Carbon ReACT agent initialized with model: {model_name}")
        return _agent
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return None
    except ImportError as e:
        logger.error(f"Missing dependency: {e}")
        return None
    except Exception as e:
        logger.error(f"Agent initialization failed: {e}")
        return None


def run_carbon_agent(query: str) -> dict:
    """Run a natural language carbon query. Compatible with langgraph 1.x"""
    import time
    agent = get_agent()
    if agent is None:
        return {
            "error": "Agent unavailable — set OPENAI_API_KEY in .env",
            "fallback": "Use /api/v1/calculate/ endpoints directly",
        }
    try:
        from src.config.llm_config import usage_tracker, get_model_for_agent
        
        start_time = time.time()
        result = agent.invoke({"messages": [("user", query)]})
        latency_ms = (time.time() - start_time) * 1000
        
        messages = result.get("messages", [])
        answer = next(
            (m.content for m in reversed(messages) if hasattr(m, "content") and m.content),
            "No response"
        )
        
        # Extract token usage if available
        model_name = get_model_for_agent()
        if hasattr(result, "usage_metadata"):
            usage = result.usage_metadata
            usage_tracker.log_usage(
                model=model_name,
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                latency_ms=latency_ms,
            )
        
        return {
            "query": query,
            "answer": answer,
            "agent": f"ReACT (LangGraph + {model_name})",
            "latency_ms": round(latency_ms, 2),
        }
    except Exception as e:
        logger.error(f"Agent error: {e}")
        return {"error": str(e), "query": query}
