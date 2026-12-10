"""
CO2 Calculator — GHG Protocol Scopes 1, 2, 3 (2024–2025 International Data).
Sources: Ember / IEA 2024–2025, UK DESNZ/DEFRA 2024, ADEME Base Empreinte 2024,
IPCC AR6 GWP100, USEEIO v2.0, Global Carbon Project 2024.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.data.emission_factors import (
    AGE_BRACKET_WEIGHTS,
    CLOUD_FACTORS,
    COUNTRY_PROFILES,
    DIET_FACTORS_KG_PER_YEAR,
    ELECTRICITY_FACTORS,
    EU_ETS_CARBON_PRICE_USD_PER_T,
    FLIGHT_FACTORS,
    FUEL_EMISSION_FACTORS,
    LIFESTYLE_GOODS_KG_PER_YEAR,
    PARIS_15C_PER_PERSON_KG,
    PUBLIC_TRANSIT_MODES,
    REFRIGERANT_GWP100,
    SBTI_ANNUAL_REDUCTION_PCT,
    SECTOR_BENCHMARKS_TCO2E_PER_EMP,
    SERVER_TDP_WATTS,
    SHADOW_CARBON_PRICE_2030_USD,
    SPEND_EEIO_FACTORS,
    TRANSPORT_FACTORS,
    WASTE_FACTORS,
    CloudProvider,
    FlightClass,
    FlightHaul,
    FuelType,
)

__all__ = [
    "AGE_BRACKET_WEIGHTS",
    "CLOUD_FACTORS",
    "CO2Calculator",
    "COUNTRY_PROFILES",
    "CarbonFootprintReport",
    "CloudProvider",
    "DIET_FACTORS_KG_PER_YEAR",
    "ELECTRICITY_FACTORS",
    "EU_ETS_CARBON_PRICE_USD_PER_T",
    "EmissionResult",
    "FLIGHT_FACTORS",
    "FUEL_EMISSION_FACTORS",
    "FlightClass",
    "FlightHaul",
    "FuelType",
    "LIFESTYLE_GOODS_KG_PER_YEAR",
    "PARIS_15C_PER_PERSON_KG",
    "REFRIGERANT_GWP100",
    "SBTI_ANNUAL_REDUCTION_PCT",
    "SECTOR_BENCHMARKS_TCO2E_PER_EMP",
    "SERVER_TDP_WATTS",
    "SHADOW_CARBON_PRICE_2030_USD",
    "SPEND_EEIO_FACTORS",
    "TRANSPORT_FACTORS",
    "WASTE_FACTORS",
]


@dataclass
class EmissionResult:
    value_kgco2e: float
    scope: int  # 1, 2, or 3
    category: str
    unit: str
    metadata: dict = field(default_factory=dict)

    @property
    def value_tco2e(self) -> float:
        return round(self.value_kgco2e / 1000, 6)

    def to_dict(self) -> dict:
        return {
            "value_kgco2e": round(self.value_kgco2e, 4),
            "value_tco2e": self.value_tco2e,
            "scope": self.scope,
            "category": self.category,
            "unit": self.unit,
            "metadata": self.metadata,
        }


@dataclass
class CarbonFootprintReport:
    results: list[EmissionResult] = field(default_factory=list)
    company_name: str = ""
    reporting_year: int = 2025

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
        denom = max(self.total_kgco2e, 1e-9)
        return {
            "company_name": self.company_name,
            "reporting_year": self.reporting_year,
            "total_kgco2e": round(self.total_kgco2e, 4),
            "total_tco2e": self.total_tco2e,
            "scope1_kgco2e": round(self.scope1_kgco2e, 4),
            "scope2_kgco2e": round(self.scope2_kgco2e, 4),
            "scope3_kgco2e": round(self.scope3_kgco2e, 4),
            "scope1_pct": round(self.scope1_kgco2e / denom * 100, 1),
            "scope2_pct": round(self.scope2_kgco2e / denom * 100, 1),
            "scope3_pct": round(self.scope3_kgco2e / denom * 100, 1),
            "emissions": [r.to_dict() for r in self.results],
        }


class CO2Calculator:
    """
    GHG Protocol Corporate & Household Standard compliant calculator.
    All results in kgCO2e (IPCC AR6 GWP100, 2024–2025 international factors).
    """

    # ── Scope 1 ──────────────────────────────────────────────────────────────

    def fuel_combustion(
        self,
        fuel_type: FuelType,
        quantity: float,
    ) -> EmissionResult:
        """Scope 1 — Direct stationary or mobile fuel combustion."""
        ef = FUEL_EMISSION_FACTORS[fuel_type]
        value = quantity * ef["kgco2e"]
        return EmissionResult(
            value_kgco2e=value,
            scope=1,
            category=f"Fuel combustion ({fuel_type.value})",
            unit=ef["unit"],
            metadata={
                "fuel_type": fuel_type.value,
                "quantity": quantity,
                "emission_factor": ef["kgco2e"],
            },
        )

    def refrigerant_leakage(
        self,
        refrigerant: str,
        kg_leaked: float,
    ) -> EmissionResult:
        """Scope 1 — Fugitive HVAC / cooling refrigerant leakage (IPCC AR6 GWP100)."""
        if refrigerant not in REFRIGERANT_GWP100:
            raise ValueError(
                f"Unknown refrigerant '{refrigerant}'. Valid: {list(REFRIGERANT_GWP100.keys())}"
            )
        gwp = REFRIGERANT_GWP100[refrigerant]
        value = kg_leaked * gwp
        return EmissionResult(
            value_kgco2e=value,
            scope=1,
            category=f"Fugitive refrigerants ({refrigerant})",
            unit="kg",
            metadata={
                "refrigerant": refrigerant,
                "kg_leaked": kg_leaked,
                "gwp100": gwp,
            },
        )

    def vehicle_km(
        self,
        vehicle_type: str,
        km: float,
        occupancy: int = 1,
        scope: Optional[int] = None,
    ) -> EmissionResult:
        """
        Ground transport.
        Owned cars/vans/motorcycles default to Scope 1; public transit (bus, metro,
        train, ferry, e-bike) defaults to Scope 3 unless explicitly overridden.
        """
        if vehicle_type not in TRANSPORT_FACTORS:
            raise ValueError(
                f"Unknown vehicle type '{vehicle_type}'. Valid: {list(TRANSPORT_FACTORS.keys())}"
            )
        factor = TRANSPORT_FACTORS[vehicle_type]
        is_transit = vehicle_type in PUBLIC_TRANSIT_MODES
        resolved_scope = scope if scope in (1, 3) else (3 if is_transit else 1)
        # Public transit factors are already per passenger-km; private vehicles divide by occupancy
        value = km * factor if is_transit else (km * factor) / max(occupancy, 1)
        return EmissionResult(
            value_kgco2e=value,
            scope=resolved_scope,
            category=f"Vehicle transport ({vehicle_type})",
            unit="km",
            metadata={
                "vehicle_type": vehicle_type,
                "km": km,
                "occupancy": occupancy,
                "factor_kgco2e_per_km": factor,
            },
        )

    # ── Scope 2 ──────────────────────────────────────────────────────────────

    def electricity_consumption(
        self,
        kwh: float,
        country_code: str = "WORLD",
        method: str = "location_based",
        renewable_pct: float = 0.0,
    ) -> EmissionResult:
        """
        Scope 2 — Purchased electricity.
        location_based uses national grid intensity (Ember/IEA 2024–2025).
        market_based discounts certified renewable share (PPA/GO/REC, 0–100%).
        """
        code = country_code.upper()
        grid_factor = ELECTRICITY_FACTORS.get(code, ELECTRICITY_FACTORS["WORLD"])
        clamped_ren = max(0.0, min(100.0, float(renewable_pct)))
        effective_factor = (
            grid_factor * (1.0 - clamped_ren / 100.0)
            if method == "market_based"
            else grid_factor
        )
        value = kwh * effective_factor
        return EmissionResult(
            value_kgco2e=value,
            scope=2,
            category="Electricity consumption",
            unit="kWh",
            metadata={
                "kwh": kwh,
                "country": code,
                "grid_intensity_kgco2e_per_kwh": grid_factor,
                "effective_intensity_kgco2e_per_kwh": round(effective_factor, 5),
                "renewable_pct": clamped_ren,
                "method": method,
            },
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
        Scope 2 — Cloud & AI compute emissions.
        Formula: IT_Energy(kWh) × PUE × GridIntensity × (1 - provider_renewable_pct)
        """
        cfg = CLOUD_FACTORS[provider]
        cpu_energy_kwh = (cpu_hours * SERVER_TDP_WATTS["cpu_only"]) / 1000.0

        gpu_energy_kwh = 0.0
        if gpu_type and gpu_hours > 0:
            gpu_tdp_w = SERVER_TDP_WATTS.get(f"gpu_{gpu_type}", 250.0)
            gpu_energy_kwh = (gpu_hours * gpu_tdp_w) / 1000.0

        total_energy_with_pue = (cpu_energy_kwh + gpu_energy_kwh) * cfg["pue"]

        base_grid = (
            cfg["grid_intensity"]
            if region_country.upper() == "WORLD"
            else ELECTRICITY_FACTORS.get(region_country.upper(), cfg["grid_intensity"])
        )
        intensity = base_grid * (1.0 - cfg["renewable_pct"])

        value = total_energy_with_pue * intensity
        return EmissionResult(
            value_kgco2e=value,
            scope=2,
            category=f"Cloud compute ({provider.value})",
            unit="compute-hours",
            metadata={
                "provider": provider.value,
                "cpu_hours": cpu_hours,
                "gpu_type": gpu_type,
                "gpu_hours": gpu_hours,
                "region_country": region_country.upper(),
                "total_energy_kwh": round(total_energy_with_pue, 4),
                "pue": cfg["pue"],
                "effective_intensity": round(intensity, 4),
            },
        )

    # ── Scope 3 ──────────────────────────────────────────────────────────────

    def flight(
        self,
        distance_km: float,
        passengers: int = 1,
        flight_class: FlightClass = FlightClass.ECONOMY,
        include_radiative_forcing: bool = True,
        trips_per_year: int = 1,
    ) -> EmissionResult:
        """
        Scope 3 Cat 6 — Air travel (UK DESNZ 2024, incl. RF ×1.9).
        Haul classification is always computed on single-trip distance.
        """
        if distance_km < 500:
            haul = FlightHaul.DOMESTIC
        elif distance_km < 1500:
            haul = FlightHaul.SHORT
        elif distance_km < 3700:
            haul = FlightHaul.MEDIUM
        else:
            haul = FlightHaul.LONG

        factor = FLIGHT_FACTORS[haul][flight_class]
        trips = max(int(trips_per_year), 1)
        value = distance_km * factor * passengers * trips
        if not include_radiative_forcing:
            value = value / 1.9

        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Air travel ({haul.value} haul, {flight_class.value})",
            unit="passenger-km",
            metadata={
                "distance_km": distance_km,
                "passengers": passengers,
                "class": flight_class.value,
                "haul": haul.value,
                "trips_per_year": trips,
                "factor": factor,
                "radiative_forcing_included": include_radiative_forcing,
            },
        )

    def freight_transport(
        self,
        mode: str,
        tonne_km: float,
    ) -> EmissionResult:
        """Scope 3 Cat 4/9 — Upstream and downstream freight logistics."""
        valid_modes = ["cargo_truck_full", "cargo_rail", "cargo_ship", "cargo_air"]
        if mode not in valid_modes:
            raise ValueError(f"mode must be one of {valid_modes}")
        factor = TRANSPORT_FACTORS[mode]
        value = tonne_km * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Freight transport ({mode})",
            unit="tonne-km",
            metadata={
                "mode": mode,
                "tonne_km": tonne_km,
                "factor_kgco2e_per_tonne_km": factor,
            },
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
            metadata={
                "vehicle": vehicle_type,
                "km_per_day": km_per_day,
                "working_days": working_days,
                "employees": employees,
                "annual_km": annual_km,
            },
        )

    def waste(
        self,
        waste_kg: float,
        waste_type: str = "mixed",
    ) -> EmissionResult:
        """Scope 3 Cat 5 — Waste generated in operations or household."""
        factor = WASTE_FACTORS.get(waste_type, WASTE_FACTORS["mixed"])
        value = waste_kg * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Waste ({waste_type})",
            unit="kg",
            metadata={"waste_kg": waste_kg, "waste_type": waste_type, "factor": factor},
        )

    def purchased_goods_spend(
        self,
        category: str,
        amount_usd: float,
    ) -> EmissionResult:
        """Scope 3 Cat 1 — Spend-based EEIO estimate for purchased goods & services."""
        if category not in SPEND_EEIO_FACTORS:
            raise ValueError(
                f"Unknown spend category '{category}'. Valid: {list(SPEND_EEIO_FACTORS.keys())}"
            )
        meta = SPEND_EEIO_FACTORS[category]
        factor = meta["kgco2e_per_usd"]
        value = amount_usd * factor
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Purchased goods ({meta['label']})",
            unit="USD",
            metadata={
                "spend_category": category,
                "amount_usd": amount_usd,
                "factor_kgco2e_per_usd": factor,
            },
        )

    def diet(
        self,
        diet_type: str,
        adult_equivalents: float = 1.0,
    ) -> EmissionResult:
        """Scope 3 (Food) — Annual dietary emissions scaled by adult equivalents."""
        if diet_type not in DIET_FACTORS_KG_PER_YEAR:
            raise ValueError(
                f"Unknown diet_type '{diet_type}'. Valid: {list(DIET_FACTORS_KG_PER_YEAR.keys())}"
            )
        meta = DIET_FACTORS_KG_PER_YEAR[diet_type]
        value = meta["kgco2e"] * max(adult_equivalents, 0.1)
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Food & diet ({meta['label']})",
            unit="yr",
            metadata={
                "diet_type": diet_type,
                "adult_equivalents": round(adult_equivalents, 2),
                "base_kgco2e_per_adult": meta["kgco2e"],
            },
        )

    def lifestyle_goods(
        self,
        level: str,
        adult_equivalents: float = 1.0,
    ) -> EmissionResult:
        """Scope 3 (Goods) — Annual consumer goods, clothing & digital baseline."""
        if level not in LIFESTYLE_GOODS_KG_PER_YEAR:
            raise ValueError(
                f"Unknown lifestyle level '{level}'. Valid: {list(LIFESTYLE_GOODS_KG_PER_YEAR.keys())}"
            )
        meta = LIFESTYLE_GOODS_KG_PER_YEAR[level]
        value = meta["kgco2e"] * max(adult_equivalents, 0.1)
        return EmissionResult(
            value_kgco2e=value,
            scope=3,
            category=f"Goods & lifestyle ({meta['label']})",
            unit="yr",
            metadata={
                "lifestyle_level": level,
                "adult_equivalents": round(adult_equivalents, 2),
                "base_kgco2e_per_adult": meta["kgco2e"],
            },
        )

    # ── Report & Benchmark Helpers ────────────────────────────────────────────

    def build_report(
        self,
        emissions: list[EmissionResult],
        company_name: str = "",
        reporting_year: int = 2025,
    ) -> CarbonFootprintReport:
        return CarbonFootprintReport(
            results=emissions,
            company_name=company_name,
            reporting_year=reporting_year,
        )

    @staticmethod
    def family_adult_equivalents(
        adults: int = 2,
        teens_13_17: int = 0,
        children_6_12: int = 0,
        toddlers_0_5: int = 0,
    ) -> dict:
        """
        Compute total headcount, OECD/ADEME age-weighted adult equivalents,
        and per-group share weights for accurate family budgeting & breakdown.
        """
        counts = {
            "adult": max(int(adults), 1),
            "teen_13_17": max(int(teens_13_17), 0),
            "child_6_12": max(int(children_6_12), 0),
            "toddler_0_5": max(int(toddlers_0_5), 0),
        }
        headcount = sum(counts.values())
        adult_eq = sum(counts[k] * AGE_BRACKET_WEIGHTS[k]["weight"] for k in counts)
        food_eq = sum(counts[k] * AGE_BRACKET_WEIGHTS[k]["food_w"] for k in counts)
        shares = {
            k: round((counts[k] * AGE_BRACKET_WEIGHTS[k]["weight"]) / max(adult_eq, 1e-9), 4)
            for k in counts
            if counts[k] > 0
        }
        return {
            "headcount": headcount,
            "adult_equivalents": round(adult_eq, 2),
            "food_equivalents": round(food_eq, 2),
            "paris_budget_kg": round(adult_eq * PARIS_15C_PER_PERSON_KG, 1),
            "counts": counts,
            "member_shares": shares,
        }

    @staticmethod
    def corporate_risk_metrics(
        total_kgco2e: float,
        employees: int = 50,
        revenue_musd: float = 5.0,
        sector: str = "Services",
        country_code: str = "FR",
    ) -> dict:
        """Compute GHG intensity, peer benchmark, financial carbon risk, and compliance flags."""
        total_t = total_kgco2e / 1000.0
        emp = max(int(employees), 1)
        rev = max(float(revenue_musd), 0.01)
        t_per_emp = total_t / emp
        t_per_musd = total_t / rev
        sector_bench = SECTOR_BENCHMARKS_TCO2E_PER_EMP.get(sector, 10.0)
        cprofile = COUNTRY_PROFILES.get(country_code.upper(), COUNTRY_PROFILES["WORLD"])
        region = cprofile["region"]

        # Financial carbon pricing exposure
        ets_exposure_usd = round(total_t * EU_ETS_CARBON_PRICE_USD_PER_T, 0)
        shadow_2030_usd = round(total_t * SHADOW_CARBON_PRICE_2030_USD, 0)

        # Regulatory applicability signals
        in_eu = region in ("EU", "EEA")
        csrd_likely = in_eu and (emp >= 250 or rev >= 50.0)
        cbam_sector = sector in ("Manufacturing", "Energy", "Construction")
        sec_relevant = region == "US" and rev >= 75.0

        return {
            "total_tco2e": round(total_t, 2),
            "tco2e_per_employee": round(t_per_emp, 2),
            "tco2e_per_musd": round(t_per_musd, 2),
            "sector_benchmark_t_per_emp": sector_bench,
            "vs_sector_pct": round((t_per_emp / max(sector_bench, 0.1)) * 100, 1),
            "ets_exposure_usd": ets_exposure_usd,
            "shadow_2030_exposure_usd": shadow_2030_usd,
            "sbti_next_year_tco2e": round(total_t * (1 - SBTI_ANNUAL_REDUCTION_PCT / 100), 2),
            "sbti_2030_tco2e": round(total_t * ((1 - SBTI_ANNUAL_REDUCTION_PCT / 100) ** 5), 2),
            "csrd_applicable": csrd_likely,
            "cbam_exposed": in_eu and cbam_sector,
            "sec_relevant": sec_relevant,
            "region": region,
        }

    @staticmethod
    def tree_equivalent(kgco2e: float) -> float:
        """1 mature tree absorbs ~21 kg CO2/year (FAO estimate)."""
        return round(kgco2e / 21.0, 2)

    @staticmethod
    def car_km_equivalent(kgco2e: float) -> float:
        """Equivalent km driven in an average petrol car (0.1818 kgCO2e/km, DESNZ 2024)."""
        return round(kgco2e / 0.1818, 1)

    @staticmethod
    def smartphone_charges_equivalent(kgco2e: float) -> float:
        """1 smartphone charge ≈ 0.005 kgCO2e."""
        return round(kgco2e / 0.005, 0)
