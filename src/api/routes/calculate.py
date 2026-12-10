"""
/api/v1/calculate — Core carbon footprint calculation endpoints
"""

import uuid
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from src.database.models import (
    CalculationResponse,
    CloudComputeInput,
    CompanyORM,
    ElectricityInput,
    EmissionEntryORM,
    FlightInput,
    FootprintReportORM,
    FuelInput,
    FullCalculationInput,
    get_db,
)
from src.models.co2_calculator import (
    CO2Calculator, FuelType, FlightClass, CloudProvider, EmissionResult
)

router = APIRouter()
calc = CO2Calculator()


def _process_full_input(data: FullCalculationInput) -> list[EmissionResult]:
    """Convert FullCalculationInput into EmissionResult list."""
    results: list[EmissionResult] = []

    # Electricity (Scope 2)
    for item in (data.electricity or []):
        results.append(calc.electricity_consumption(
            kwh=item.kwh,
            country_code=item.country_code,
            method=item.method,
            renewable_pct=item.renewable_pct,
        ))

    # Fuel (Scope 1)
    for item in (data.fuels or []):
        try:
            ft = FuelType(item.fuel_type)
        except ValueError:
            raise HTTPException(422, f"Unknown fuel_type: {item.fuel_type}")
        results.append(calc.fuel_combustion(ft, item.quantity))

    # Fugitive Refrigerants (Scope 1)
    for item in (data.refrigerants or []):
        try:
            results.append(calc.refrigerant_leakage(item.refrigerant, item.kg_leaked))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Flights (Scope 3)
    for item in (data.flights or []):
        try:
            fc = FlightClass(item.flight_class)
        except ValueError:
            raise HTTPException(422, f"Unknown flight_class: {item.flight_class}")
        results.append(calc.flight(
            distance_km=item.distance_km,
            passengers=item.passengers,
            flight_class=fc,
            include_radiative_forcing=item.include_radiative_forcing,
            trips_per_year=item.trips_per_year,
        ))

    # Ground transport (Scope 1 or 3)
    for item in (data.transport or []):
        try:
            results.append(calc.vehicle_km(
                vehicle_type=item.vehicle_type,
                km=item.km,
                occupancy=item.occupancy,
                scope=item.scope,
            ))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Freight logistics (Scope 3 Cat 4/9)
    for item in (data.freight or []):
        try:
            results.append(calc.freight_transport(item.mode, item.tonne_km))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Employee commuting (Scope 3 Cat 7)
    for item in (data.commute or []):
        results.append(calc.employee_commute(
            vehicle_type=item.vehicle_type,
            km_per_day=item.km_per_day,
            working_days=item.working_days,
            employees=item.employees,
        ))

    # Cloud compute (Scope 2)
    for item in (data.cloud_compute or []):
        try:
            provider = CloudProvider(item.provider)
        except ValueError:
            raise HTTPException(422, f"Unknown provider: {item.provider}")
        results.append(calc.cloud_compute(
            provider=provider,
            cpu_hours=item.cpu_hours,
            gpu_type=item.gpu_type,
            gpu_hours=item.gpu_hours,
            region_country=item.region_country,
        ))

    # Waste (Scope 3 Cat 5)
    for item in (data.waste or []):
        results.append(calc.waste(item.waste_kg, item.waste_type))

    # Purchased goods & services — EEIO spend-based (Scope 3 Cat 1)
    for item in (data.purchased_goods or []):
        try:
            results.append(calc.purchased_goods_spend(item.category, item.amount_usd))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Diet / food (Scope 3)
    for item in (data.diet or []):
        try:
            results.append(calc.diet(item.diet_type, item.adult_equivalents))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Lifestyle & consumer goods (Scope 3)
    for item in (data.lifestyle_goods or []):
        try:
            results.append(calc.lifestyle_goods(item.level, item.adult_equivalents))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # Pre-calculated / imported entries (CSV, Excel, PDF)
    for item in (data.custom_emissions or []):
        results.append(EmissionResult(
            value_kgco2e=item.value_kgco2e,
            scope=item.scope,
            category=item.category,
            unit=item.unit,
            metadata=item.metadata,
        ))

    return results


def _has_sources(data: FullCalculationInput) -> bool:
    return any([
        data.electricity,
        data.fuels,
        data.refrigerants,
        data.flights,
        data.transport,
        data.freight,
        data.commute,
        data.cloud_compute,
        data.waste,
        data.purchased_goods,
        data.diet,
        data.lifestyle_goods,
        data.custom_emissions,
    ])


@router.post("/", response_model=CalculationResponse, summary="Calculate full carbon footprint")
async def calculate_footprint(data: FullCalculationInput):
    """
    Calculate GHG Protocol compliant carbon footprint.

    Accepts Scope 1 (fuels, transport), Scope 2 (electricity, cloud),
    and Scope 3 (flights, freight, waste) inputs.
    Returns total kgCO2e broken down by scope with equivalents.
    """
    if not _has_sources(data):
        raise HTTPException(422, "At least one emission source is required.")

    results = _process_full_input(data)
    report  = calc.build_report(results, data.company_name, data.reporting_year)
    d       = report.to_dict()

    total = report.total_kgco2e
    return CalculationResponse(
        **d,
        equivalents={
            "trees_needed_per_year": CO2Calculator.tree_equivalent(total),
            "car_km_equivalent":     CO2Calculator.car_km_equivalent(total),
            "smartphone_charges":    CO2Calculator.smartphone_charges_equivalent(total),
        },
    )


@router.post("/electricity", summary="Quick electricity calculation")
async def calculate_electricity(data: ElectricityInput):
    """Single electricity consumption calculation (location-based or market-based)."""
    result = calc.electricity_consumption(
        data.kwh, data.country_code, data.method, data.renewable_pct
    )
    return result.to_dict()


@router.post("/fuel", summary="Quick fuel combustion calculation")
async def calculate_fuel(data: FuelInput):
    """Single fuel combustion calculation (Scope 1)."""
    try:
        ft = FuelType(data.fuel_type)
    except ValueError:
        raise HTTPException(422, f"Unknown fuel_type: {data.fuel_type}")
    result = calc.fuel_combustion(ft, data.quantity)
    return result.to_dict()


@router.post("/flight", summary="Quick flight emission calculation")
async def calculate_flight(data: FlightInput):
    """Single flight emission calculation (Scope 3)."""
    try:
        fc = FlightClass(data.flight_class)
    except ValueError:
        raise HTTPException(422, f"Unknown flight_class: {data.flight_class}")
    result = calc.flight(
        data.distance_km,
        data.passengers,
        fc,
        data.include_radiative_forcing,
        data.trips_per_year,
    )
    return result.to_dict()


@router.post("/cloud", summary="Cloud computing carbon cost")
async def calculate_cloud(data: CloudComputeInput):
    """Estimate cloud computing carbon footprint (Scope 2)."""
    try:
        provider = CloudProvider(data.provider)
    except ValueError:
        raise HTTPException(422, f"Unknown provider: {data.provider}")
    result = calc.cloud_compute(
        provider=provider,
        cpu_hours=data.cpu_hours,
        gpu_type=data.gpu_type,
        gpu_hours=data.gpu_hours,
        region_country=data.region_country,
    )
    return result.to_dict()


@router.post("/save", summary="Calculate and persist to database")
async def calculate_and_save(
    data: FullCalculationInput,
    company_id: str,
    db: Session = Depends(get_db),
):
    """Calculate footprint and save to database for tracking."""
    if not _has_sources(data):
        raise HTTPException(422, "At least one emission source is required.")
    company = db.query(CompanyORM).filter(CompanyORM.id == company_id).first()
    if not company:
        raise HTTPException(404, "Company not found")

    results = _process_full_input(data)
    report  = calc.build_report(results, data.company_name, data.reporting_year)
    d       = report.to_dict()

    report_id = str(uuid.uuid4())
    db_report = FootprintReportORM(
        id             = report_id,
        company_id     = company_id,
        reporting_year = data.reporting_year,
        total_kgco2e   = d["total_kgco2e"],
        scope1_kgco2e  = d["scope1_kgco2e"],
        scope2_kgco2e  = d["scope2_kgco2e"],
        scope3_kgco2e  = d["scope3_kgco2e"],
        methodology    = "GHG Protocol",
    )
    db.add(db_report)

    for emission in d["emissions"]:
        db.add(EmissionEntryORM(
            id           = str(uuid.uuid4()),
            report_id    = report_id,
            scope        = emission["scope"],
            category     = emission["category"],
            value_kgco2e = emission["value_kgco2e"],
            unit         = emission["unit"],
            extra_metadata = emission.get("metadata"),
        ))

    db.commit()
    return {"report_id": report_id, "total_kgco2e": d["total_kgco2e"],
            "message": "Saved successfully"}


@router.get("/emission-factors", summary="Get all emission factors")
async def get_emission_factors():
    """Return all 2024–2025 international emission factors used for transparency."""
    from src.models.co2_calculator import (
        COUNTRY_PROFILES,
        DIET_FACTORS_KG_PER_YEAR,
        ELECTRICITY_FACTORS,
        FUEL_EMISSION_FACTORS,
        REFRIGERANT_GWP100,
        SPEND_EEIO_FACTORS,
        TRANSPORT_FACTORS,
        WASTE_FACTORS,
    )
    return {
        "source": "Ember/IEA 2024–2025, UK DESNZ/DEFRA 2024, ADEME Base Empreinte 2024, IPCC AR6 GWP100, USEEIO v2.0",
        "electricity_kgco2e_per_kwh": ELECTRICITY_FACTORS,
        "fuel_kgco2e_per_unit": {k.value: v for k, v in FUEL_EMISSION_FACTORS.items()},
        "refrigerant_gwp100": REFRIGERANT_GWP100,
        "transport_kgco2e_per_km": TRANSPORT_FACTORS,
        "waste_kgco2e_per_kg": WASTE_FACTORS,
        "spend_eeio_kgco2e_per_usd": SPEND_EEIO_FACTORS,
        "diet_kgco2e_per_adult_year": DIET_FACTORS_KG_PER_YEAR,
        "country_profiles": COUNTRY_PROFILES,
    }
