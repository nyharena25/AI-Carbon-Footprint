"""
CO2 Calculator — GHG Protocol Scopes 1, 2, 3
Emission factors sourced from:
  - IPCC AR6 (2021)
  - IEA Electricity Emission Factors 2023
  - ADEME Base Carbone 2023
  - UK DESNZ Conversion Factors 2023
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import math


# ─── Emission Factor Tables ──────────────────────────────────────────────────

class FuelType(str, Enum):
    PETROL       = "petrol"
    DIESEL       = "diesel"
    NATURAL_GAS  = "natural_gas"
    LPG          = "lpg"
    COAL         = "coal"
    HEATING_OIL  = "heating_oil"


class FlightClass(str, Enum):
    ECONOMY      = "economy"
    BUSINESS     = "business"
    FIRST        = "first"


class FlightHaul(str, Enum):
    SHORT = "short"   # < 1500 km
    MEDIUM = "medium" # 1500–3500 km
    LONG   = "long"   # > 3500 km


class CloudProvider(str, Enum):
    AWS      = "aws"
    GCP      = "gcp"
    AZURE    = "azure"
    GENERIC  = "generic"


# kgCO2e per unit
FUEL_EMISSION_FACTORS: dict[FuelType, dict] = {
    FuelType.PETROL:      {"unit": "litre",  "kgco2e": 2.3161},
    FuelType.DIESEL:      {"unit": "litre",  "kgco2e": 2.6833},
    FuelType.NATURAL_GAS: {"unit": "m3",     "kgco2e": 2.0420},
    FuelType.LPG:         {"unit": "litre",  "kgco2e": 1.5554},
    FuelType.COAL:        {"unit": "kg",     "kgco2e": 2.3730},
    FuelType.HEATING_OIL: {"unit": "litre",  "kgco2e": 2.5203},
}

# kgCO2e per kWh — IEA 2023 country grid intensities
ELECTRICITY_FACTORS: dict[str, float] = {
    "FR": 0.0571,   # France (nuclear-heavy)
    "NO": 0.0110,   # Norway (hydro)
    "SE": 0.0130,   # Sweden
    "CH": 0.0230,   # Switzerland
    "AT": 0.1580,   # Austria
    "DE": 0.3850,   # Germany
    "GB": 0.2390,   # UK
    "IT": 0.3720,   # Italy
    "ES": 0.1910,   # Spain
    "PL": 0.7730,   # Poland (coal-heavy)
    "US": 0.3860,   # USA (avg)
    "CN": 0.5810,   # China
    "IN": 0.7160,   # India
    "AU": 0.5340,   # Australia
    "BR": 0.0860,   # Brazil (hydro)
    "ZA": 0.9280,   # South Africa (coal)
    "JP": 0.4360,   # Japan
    "CA": 0.1300,   # Canada
    "WORLD": 0.4750, # World average
}

# kgCO2e per passenger-km (including radiative forcing for aviation)
FLIGHT_FACTORS: dict[FlightHaul, dict[FlightClass, float]] = {
    FlightHaul.SHORT:  {FlightClass.ECONOMY: 0.2550, FlightClass.BUSINESS: 0.3825, FlightClass.FIRST: 0.5100},
    FlightHaul.MEDIUM: {FlightClass.ECONOMY: 0.2160, FlightClass.BUSINESS: 0.3240, FlightClass.FIRST: 0.4320},
    FlightHaul.LONG:   {FlightClass.ECONOMY: 0.1950, FlightClass.BUSINESS: 0.5200, FlightClass.FIRST: 0.8775},
}

# kgCO2e per km per person
TRANSPORT_FACTORS: dict[str, float] = {
    "car_petrol_small":    0.1490,
    "car_petrol_medium":   0.1921,
    "car_petrol_large":    0.2803,
    "car_diesel_small":    0.1300,
    "car_diesel_medium":   0.1712,
    "car_diesel_large":    0.2095,
    "car_electric":        0.0530,  # EU avg grid
    "motorcycle":          0.1140,
    "bus":                 0.0270,
    "train_intercity":     0.0350,
    "train_tgv":           0.0023,  # French TGV
    "metro":               0.0060,
    "ferry":               0.1870,
    "cargo_truck_full":    0.1021,  # per tonne-km
    "cargo_ship":          0.0107,  # per tonne-km
    "cargo_air":           0.6020,  # per tonne-km
}

# kgCO2e per kWh compute — SPECpower research + cloud provider disclosures 2023
CLOUD_FACTORS: dict[CloudProvider, dict] = {
    CloudProvider.AWS:     {"pue": 1.20, "grid_intensity": 0.320, "renewable_pct": 0.85},
    CloudProvider.GCP:     {"pue": 1.10, "grid_intensity": 0.210, "renewable_pct": 0.96},
    CloudProvider.AZURE:   {"pue": 1.185,"grid_intensity": 0.290, "renewable_pct": 0.82},
    CloudProvider.GENERIC: {"pue": 1.58, "grid_intensity": 0.475, "renewable_pct": 0.30},
}

# Average server TDP in Watts (Thermal Design Power)
SERVER_TDP_WATTS = {
    "cpu_only":    150.0,
    "gpu_t4":      70.0,
    "gpu_v100":   250.0,
    "gpu_a100":   400.0,
    "gpu_h100":   700.0,
}


# ─── Result Dataclasses ───────────────────────────────────────────────────────

@dataclass
class EmissionResult:
    value_kgco2e: float
    scope: int                        # 1, 2, or 3
    category: str
    unit: str
    metadata: dict = field(default_factory=dict)

    @property
    def value_tco2e(self) -> float:
        return round(self.value_kgco2e / 1000, 6)

    def to_dict(self) -> dict:
        return {
            "value_kgco2e": round(self.value_kgco2e, 4),
            "value_tco2e":  self.value_tco2e,
            "scope":        self.scope,
            "category":     self.category,
            "unit":         self.unit,
            "metadata":     self.metadata,
        }


@dataclass
class CarbonFootprintReport:
    results: list[EmissionResult] = field(default_factory=list)
    company_name: str = ""
    reporting_year: int = 2024

    @property
    def total_kgco2e(self) -> float:
        return sum(r.value_kgco2e for r in self.results)

    @property
    def total_tco2e(self) -> float:
        return round(self.total_kgco2e / 1000, 4)

    @property
    def scope1_kgco2e(self) -> float:
        return sum(r.value_kgco2e for r in self.results if r.scope == 1)

    @property
    def scope2_kgco2e(self) -> float:
        return sum(r.value_kgco2e for r in self.results if r.scope == 2)

    @property
    def scope3_kgco2e(self) -> float:
        return sum(r.value_kgco2e for r in self.results if r.scope == 3)

    def to_dict(self) -> dict:
        return {
            "company_name":    self.company_name,
            "reporting_year":  self.reporting_year,
            "total_kgco2e":    round(self.total_kgco2e, 4),
            "total_tco2e":     self.total_tco2e,
            "scope1_kgco2e":   round(self.scope1_kgco2e, 4),
            "scope2_kgco2e":   round(self.scope2_kgco2e, 4),
            "scope3_kgco2e":   round(self.scope3_kgco2e, 4),
            "scope1_pct":      round(self.scope1_kgco2e / max(self.total_kgco2e, 1e-9) * 100, 1),
            "scope2_pct":      round(self.scope2_kgco2e / max(self.total_kgco2e, 1e-9) * 100, 1),
            "scope3_pct":      round(self.scope3_kgco2e / max(self.total_kgco2e, 1e-9) * 100, 1),
            "emissions":       [r.to_dict() for r in self.results],
        }


# ─── Calculator ───────────────────────────────────────────────────────────────

class CO2Calculator:
    """
    GHG Protocol compliant calculator.
    All results in kgCO2e (CO2 equivalent, including CH4, N2O via GWP100 AR6).
    """

    # ── Scope 1 ──────────────────────────────────────────────────────────────

    def fuel_combustion(
        self,
        fuel_type: FuelType,
        quantity: float,
    ) -> EmissionResult:
        """Scope 1 — Direct fuel combustion (vehicles, boilers, generators)."""
        ef = FUEL_EMISSION_FACTORS[fuel_type]
        value = quantity * ef["kgco2e"]
        return EmissionResult(
            value_kgco2e=value,
            scope=1,
            category=f"Fuel combustion ({fuel_type.value})",
            unit=ef["unit"],
            metadata={"fuel_type": fuel_type.value, "quantity": quantity,
                      "emission_factor": ef["kgco2e"]},
        )

    def vehicle_km(
        self,
        vehicle_type: str,
        km: float,
        occupancy: int = 1,
    ) -> EmissionResult:
        """Scope 1 (owned fleet) or Scope 3 (employee commute)."""
        if vehicle_type not in TRANSPORT_FACTORS:
            raise ValueError(f"Unknown vehicle type '{vehicle_type}'. "
                             f"Valid: {list(TRANSPORT_FACTORS.keys())}")
        factor = TRANSPORT_FACTORS[vehicle_type]
        value = (km * factor) / max(occupancy, 1)
        return EmissionResult(
            value_kgco2e=value,
            scope=1,
            category=f"Vehicle transport ({vehicle_type})",
            unit="km",
            metadata={"vehicle_type": vehicle_type, "km": km,
                      "occupancy": occupancy, "factor_kgco2e_per_km": factor},
        )

    # ── Scope 2 ──────────────────────────────────────────────────────────────

    def electricity_consumption(
        self,
        kwh: float,
        country_code: str = "WORLD",
        method: str = "location_based",
    ) -> EmissionResult:
        """
        Scope 2 — Purchased electricity.
        method: 'location_based' | 'market_based'
        """
        code = country_code.upper()
        factor = ELECTRICITY_FACTORS.get(code, ELECTRICITY_FACTORS["WORLD"])
        value = kwh * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=2,
            category="Electricity consumption",
            unit="kWh",
            metadata={"kwh": kwh, "country": code,
                      "grid_intensity_kgco2e_per_kwh": factor,
                      "method": method},
        )

    def cloud_compute(
        self,
        provider: CloudProvider,
        cpu_hours: float,
        gpu_type: Optional[str] = None,
        gpu_hours: float = 0.0,
        region_country: str = "WORLD",
    ) -> EmissionResult:
        """
        Scope 2/3 — Cloud computing carbon cost.
        Formula: Energy(kWh) × PUE × GridIntensity × (1 - renewable_pct)
        """
        cfg = CLOUD_FACTORS[provider]
        cpu_tdp_w = SERVER_TDP_WATTS["cpu_only"]
        cpu_energy_kwh = (cpu_hours * cpu_tdp_w) / 1000.0

        gpu_energy_kwh = 0.0
        if gpu_type and gpu_hours > 0:
            gpu_tdp_w = SERVER_TDP_WATTS.get(f"gpu_{gpu_type}", 250.0)
            gpu_energy_kwh = (gpu_hours * gpu_tdp_w) / 1000.0

        total_it_energy = cpu_energy_kwh + gpu_energy_kwh
        total_energy_with_pue = total_it_energy * cfg["pue"]

        # Use provider-specific grid intensity if region not overridden
        if region_country == "WORLD":
            intensity = cfg["grid_intensity"] * (1 - cfg["renewable_pct"])
        else:
            intensity = ELECTRICITY_FACTORS.get(region_country.upper(),
                                                cfg["grid_intensity"])

        value = total_energy_with_pue * intensity
        return EmissionResult(
            value_kgco2e=value,
            scope=2,
            category=f"Cloud compute ({provider.value})",
            unit="compute-hours",
            metadata={"provider": provider.value, "cpu_hours": cpu_hours,
                      "gpu_type": gpu_type, "gpu_hours": gpu_hours,
                      "total_energy_kwh": round(total_energy_with_pue, 4),
                      "pue": cfg["pue"], "effective_intensity": round(intensity, 4)},
        )

    # ── Scope 3 ──────────────────────────────────────────────────────────────

    def flight(
        self,
        distance_km: float,
        passengers: int = 1,
        flight_class: FlightClass = FlightClass.ECONOMY,
        include_radiative_forcing: bool = True,
    ) -> EmissionResult:
        """
        Scope 3 — Business travel flights.
        Radiative forcing multiplier (RF) = 1.9 per IPCC AR6.
        """
        if distance_km < 1500:
            haul = FlightHaul.SHORT
        elif distance_km < 3500:
            haul = FlightHaul.MEDIUM
        else:
            haul = FlightHaul.LONG

        factor = FLIGHT_FACTORS[haul][flight_class]
        value = distance_km * factor * passengers
        if not include_radiative_forcing:
            # Strip RF factor (already included in ICAO factors above)
            value = value / 1.9

        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Air travel ({haul.value} haul, {flight_class.value})",
            unit="passenger-km",
            metadata={"distance_km": distance_km, "passengers": passengers,
                      "class": flight_class.value, "haul": haul.value,
                      "factor": factor,
                      "radiative_forcing_included": include_radiative_forcing},
        )

    def freight_transport(
        self,
        mode: str,
        tonne_km: float,
    ) -> EmissionResult:
        """Scope 3 — Upstream/downstream freight."""
        valid_modes = ["cargo_truck_full", "cargo_ship", "cargo_air"]
        if mode not in valid_modes:
            raise ValueError(f"mode must be one of {valid_modes}")
        factor = TRANSPORT_FACTORS[mode]
        value = tonne_km * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Freight transport ({mode})",
            unit="tonne-km",
            metadata={"mode": mode, "tonne_km": tonne_km,
                      "factor_kgco2e_per_tonne_km": factor},
        )

    def employee_commute(
        self,
        vehicle_type: str,
        km_per_day: float,
        working_days: int = 220,
        employees: int = 1,
    ) -> EmissionResult:
        """Scope 3 Cat 7 — Employee commuting."""
        factor = TRANSPORT_FACTORS.get(vehicle_type, TRANSPORT_FACTORS["car_petrol_medium"])
        annual_km = km_per_day * working_days * employees
        value = annual_km * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Employee commute ({vehicle_type})",
            unit="km/year",
            metadata={"vehicle": vehicle_type, "km_per_day": km_per_day,
                      "working_days": working_days, "employees": employees,
                      "annual_km": annual_km},
        )

    def waste(
        self,
        waste_kg: float,
        waste_type: str = "mixed",
    ) -> EmissionResult:
        """Scope 3 Cat 5 — Waste generated in operations."""
        waste_factors = {
            "mixed":        0.4560,  # kgCO2e/kg
            "paper":        1.2900,
            "food":         0.5080,
            "plastic":      1.6800,
            "electronic":   7.0000,
            "glass":        0.0130,
            "metal":        0.0420,
        }
        factor = waste_factors.get(waste_type, waste_factors["mixed"])
        value = waste_kg * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Waste ({waste_type})",
            unit="kg",
            metadata={"waste_kg": waste_kg, "waste_type": waste_type,
                      "factor": factor},
        )

    # ── Report Builder ────────────────────────────────────────────────────────

    def build_report(
        self,
        emissions: list[EmissionResult],
        company_name: str = "",
        reporting_year: int = 2024,
    ) -> CarbonFootprintReport:
        report = CarbonFootprintReport(
            results=emissions,
            company_name=company_name,
            reporting_year=reporting_year,
        )
        return report

    @staticmethod
    def tree_equivalent(kgco2e: float) -> float:
        """1 tree absorbs ~21 kg CO2/year (FAO estimate)."""
        return round(kgco2e / 21.0, 2)

    @staticmethod
    def car_km_equivalent(kgco2e: float) -> float:
        """Equivalent km driven in an average petrol car (0.192 kgCO2e/km)."""
        return round(kgco2e / 0.192, 1)

    @staticmethod
    def smartphone_charges_equivalent(kgco2e: float) -> float:
        """1 smartphone charge ≈ 0.005 kgCO2e."""
        return round(kgco2e / 0.005, 0)
