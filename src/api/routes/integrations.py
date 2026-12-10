"""
External API Integrations
- CarbonInterface  : https://www.carboninterface.com/docs
- Climatiq         : https://www.climatiq.io/docs
- ElectricityMaps  : https://api.electricitymaps.com/
All calls are async. Failures fallback to local GHG Protocol factors.
"""

from __future__ import annotations
import os
import httpx
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

def _carbon_interface_key() -> str:
    return os.getenv("CARBON_INTERFACE_API_KEY", "")


def _climatiq_key() -> str:
    return os.getenv("CLIMATIQ_API_KEY", "")


def _electricity_maps_key() -> str:
    return os.getenv("ELECTRICITY_MAPS_API_KEY", "")


TIMEOUT = httpx.Timeout(15.0)

router = APIRouter()


# ─── CarbonInterface ─────────────────────────────────────────────────────────

class CarbonInterfaceClient:
    BASE = "https://www.carboninterface.com/api/v1"

    def __init__(self, api_key: Optional[str] = None):
        api_key = _carbon_interface_key() if api_key is None else api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    async def electricity(self, kwh: float, country: str = "us") -> dict:
        """Estimate electricity emission via CarbonInterface."""
        payload = {
            "type": "electricity",
            "electricity_unit": "kwh",
            "electricity_value": kwh,
            "country": country.lower(),
        }
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{self.BASE}/estimates",
                json=payload,
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()["data"]["attributes"]
        return {
            "provider": "carboninterface",
            "carbon_kg": data["carbon_kg"],
            "carbon_mt": data["carbon_mt"],
            "electricity_value": kwh,
            "country": country,
        }

    async def flight(
        self,
        passengers: int,
        legs: list[dict],   # [{"departure_airport": "CDG", "destination_airport": "JFK"}]
        cabin_class: str = "economy",
    ) -> dict:
        """Estimate flight emissions via CarbonInterface."""
        payload = {
            "type": "flight",
            "passengers": passengers,
            "legs": legs,
            "cabin_class": cabin_class,
        }
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{self.BASE}/estimates",
                json=payload,
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()["data"]["attributes"]
        return {
            "provider": "carboninterface",
            "carbon_kg": data["carbon_kg"],
            "passengers": passengers,
            "distance_km": data.get("distance_value"),
        }

    async def fuel_combustion(self, fuel_type: str, quantity: float, unit: str) -> dict:
        """Estimate fuel combustion via CarbonInterface."""
        fuel_map = {
            "natural_gas": "natural_gas",
            "diesel":      "diesel",
            "petrol":      "motor_gasoline",
            "coal":        "anthracite_coal",
        }
        payload = {
            "type": "fuel_combustion",
            "fuel_source_type": fuel_map.get(fuel_type, "natural_gas"),
            "fuel_source_unit": unit,
            "fuel_source_value": quantity,
        }
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{self.BASE}/estimates",
                json=payload,
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()["data"]["attributes"]
        return {"provider": "carboninterface", "carbon_kg": data["carbon_kg"]}


# ─── Climatiq ─────────────────────────────────────────────────────────────────

class ClimatiqClient:
    BASE = "https://beta3.api.climatiq.io"

    def __init__(self, api_key: Optional[str] = None):
        api_key = _climatiq_key() if api_key is None else api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    async def estimate(
        self,
        activity_id: str,
        parameters: dict,
    ) -> dict:
        """
        Generic Climatiq estimate.
        activity_id examples:
          electricity-supply_grid-source_residual_mix (electricity)
          transport-type_plane-fuel_source_jet_fuel   (flights)
        """
        payload = {
            "emission_factor": {"activity_id": activity_id},
            "parameters": parameters,
        }
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{self.BASE}/estimate",
                json=payload,
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()
        return {
            "provider": "climatiq",
            "co2e": data["co2e"],
            "co2e_unit": data["co2e_unit"],
            "co2e_calculation_method": data["co2e_calculation_method"],
            "emission_factor": data.get("emission_factor", {}),
        }

    async def electricity(self, kwh: float, region: str = "FR") -> dict:
        """Electricity consumption estimate via Climatiq."""
        return await self.estimate(
            activity_id="electricity-supply_grid-source_residual_mix",
            parameters={"energy": kwh, "energy_unit": "kWh", "region": region},
        )

    async def search_factors(self, query: str, category: Optional[str] = None) -> dict:
        """Search Climatiq emission factor database."""
        params = {"query": query, "results_per_page": 10}
        if category:
            params["category"] = category
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.get(
                f"{self.BASE}/search",
                params=params,
                headers=self.headers,
            )
        resp.raise_for_status()
        return resp.json()


# ─── ElectricityMaps ─────────────────────────────────────────────────────────

class ElectricityMapsClient:
    BASE = "https://api.electricitymap.org/v3"

    def __init__(self, api_key: Optional[str] = None):
        api_key = _electricity_maps_key() if api_key is None else api_key
        self.headers = {"auth-token": api_key}

    async def carbon_intensity(self, zone: str) -> dict:
        """
        Get real-time carbon intensity for a zone.
        zone examples: FR, DE, US-CAL-CISO, GB
        """
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.get(
                f"{self.BASE}/carbon-intensity/latest",
                params={"zone": zone},
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()
        return {
            "provider": "electricitymaps",
            "zone": zone,
            "carbon_intensity_gco2eq_per_kwh": data["carbonIntensity"],
            "datetime": data["datetime"],
            "is_estimated": data.get("isEstimated", False),
            "carbon_intensity_kgco2eq_per_kwh": data["carbonIntensity"] / 1000,
        }

    async def power_breakdown(self, zone: str) -> dict:
        """Get real-time power production breakdown by source."""
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.get(
                f"{self.BASE}/power-breakdown/latest",
                params={"zone": zone},
                headers=self.headers,
            )
        resp.raise_for_status()
        data = resp.json()
        return {
            "zone": zone,
            "renewable_percentage": data.get("renewablePercentage"),
            "fossil_free_percentage": data.get("fossilFreePercentage"),
            "power_production_breakdown": data.get("powerProductionBreakdown", {}),
        }


# ─── API Routes ───────────────────────────────────────────────────────────────

class ElectricityAPIRequest(BaseModel):
    kwh: float
    country_code: str = "FR"


class FlightAPIRequest(BaseModel):
    passengers: int = 1
    departure_iata: str
    destination_iata: str
    cabin_class: str = "economy"


@router.post("/carboninterface/electricity")
async def carboninterface_electricity(req: ElectricityAPIRequest):
    """Real-time electricity emission from CarbonInterface API."""
    if not _carbon_interface_key():
        raise HTTPException(503, "CARBON_INTERFACE_API_KEY not configured")
    client = CarbonInterfaceClient()
    try:
        return await client.electricity(req.kwh, req.country_code)
    except httpx.HTTPStatusError as e:
        raise HTTPException(e.response.status_code, f"CarbonInterface error: {e.response.text}")


@router.post("/carboninterface/flight")
async def carboninterface_flight(req: FlightAPIRequest):
    """Flight emission from CarbonInterface API."""
    if not _carbon_interface_key():
        raise HTTPException(503, "CARBON_INTERFACE_API_KEY not configured")
    client = CarbonInterfaceClient()
    legs = [{"departure_airport": req.departure_iata,
              "destination_airport": req.destination_iata}]
    try:
        return await client.flight(req.passengers, legs, req.cabin_class)
    except httpx.HTTPStatusError as e:
        raise HTTPException(e.response.status_code, str(e))


@router.post("/climatiq/electricity")
async def climatiq_electricity(req: ElectricityAPIRequest):
    """Electricity emission from Climatiq API."""
    if not _climatiq_key():
        raise HTTPException(503, "CLIMATIQ_API_KEY not configured")
    client = ClimatiqClient()
    try:
        return await client.electricity(req.kwh, req.country_code)
    except httpx.HTTPStatusError as e:
        raise HTTPException(e.response.status_code, str(e))


@router.get("/electricitymaps/intensity/{zone}")
async def electricity_maps_intensity(zone: str):
    """Real-time carbon intensity from ElectricityMaps."""
    if not _electricity_maps_key():
        raise HTTPException(503, "ELECTRICITY_MAPS_API_KEY not configured")
    client = ElectricityMapsClient()
    try:
        return await client.carbon_intensity(zone.upper())
    except httpx.HTTPStatusError as e:
        raise HTTPException(e.response.status_code, str(e))


@router.get("/electricitymaps/breakdown/{zone}")
async def electricity_maps_breakdown(zone: str):
    """Power production breakdown from ElectricityMaps."""
    if not _electricity_maps_key():
        raise HTTPException(503, "ELECTRICITY_MAPS_API_KEY not configured")
    client = ElectricityMapsClient()
    try:
        return await client.power_breakdown(zone.upper())
    except httpx.HTTPStatusError as e:
        raise HTTPException(e.response.status_code, str(e))


@router.get("/status")
async def integration_status():
    """Check which external APIs are configured."""
    return {
        "carboninterface": bool(_carbon_interface_key()),
        "climatiq":        bool(_climatiq_key()),
        "electricitymaps": bool(_electricity_maps_key()),
        "note": "Set API keys in .env to enable external integrations",
    }
