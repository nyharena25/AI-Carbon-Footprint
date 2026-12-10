"""
Test suite for AI Carbon Footprint Manager
Run: pytest tests/ -v --cov=src --cov-report=term-missing
"""

import pytest

# ─── Unit Tests: CO2Calculator ────────────────────────────────────────────────

from src.models.co2_calculator import (
    CO2Calculator,
    CloudProvider,
    FlightClass,
    FuelType,
)

calc = CO2Calculator()


class TestElectricity:
    def test_france_low_intensity(self):
        result = calc.electricity_consumption(kwh=1000, country_code="FR")
        assert result.scope == 2
        assert abs(result.value_kgco2e - 57.1) < 0.1   # 1000 × 0.0571

    def test_poland_high_intensity(self):
        result = calc.electricity_consumption(kwh=1000, country_code="PL")
        assert result.value_kgco2e > 700                # coal-heavy grid

    def test_world_average(self):
        result = calc.electricity_consumption(kwh=100, country_code="WORLD")
        assert abs(result.value_kgco2e - 47.5) < 0.1   # 100 × 0.475

    def test_unknown_country_falls_back_to_world(self):
        result = calc.electricity_consumption(kwh=100, country_code="XX")
        assert abs(result.value_kgco2e - 47.5) < 0.1

    def test_metadata_contains_factor(self):
        result = calc.electricity_consumption(kwh=500, country_code="DE")
        assert "grid_intensity_kgco2e_per_kwh" in result.metadata
        assert result.metadata["grid_intensity_kgco2e_per_kwh"] == 0.3850


class TestFuelCombustion:
    def test_petrol_litre(self):
        result = calc.fuel_combustion(FuelType.PETROL, quantity=10.0)
        assert result.scope == 1
        assert abs(result.value_kgco2e - 23.161) < 0.001

    def test_diesel_litre(self):
        result = calc.fuel_combustion(FuelType.DIESEL, quantity=10.0)
        assert abs(result.value_kgco2e - 26.833) < 0.001

    def test_natural_gas_m3(self):
        result = calc.fuel_combustion(FuelType.NATURAL_GAS, quantity=100.0)
        assert abs(result.value_kgco2e - 204.2) < 0.01

    def test_scope_is_1(self):
        for ft in FuelType:
            r = calc.fuel_combustion(ft, 1.0)
            assert r.scope == 1


class TestFlights:
    def test_short_haul_economy(self):
        # Paris → Lyon ≈ 390 km
        result = calc.flight(distance_km=390, passengers=1,
                              flight_class=FlightClass.ECONOMY)
        assert result.scope == 3
        expected = 390 * 0.2550
        assert abs(result.value_kgco2e - expected) < 0.1

    def test_long_haul_business_more_than_economy(self):
        eco  = calc.flight(10000, 1, FlightClass.ECONOMY)
        biz  = calc.flight(10000, 1, FlightClass.BUSINESS)
        assert biz.value_kgco2e > eco.value_kgco2e

    def test_multiple_passengers(self):
        one   = calc.flight(1000, passengers=1)
        three = calc.flight(1000, passengers=3)
        assert abs(three.value_kgco2e - one.value_kgco2e * 3) < 0.01

    def test_haul_classification(self):
        short  = calc.flight(500)
        medium = calc.flight(2000)
        long   = calc.flight(8000)
        assert "short" in short.category
        assert "medium" in medium.category
        assert "long" in long.category

    def test_radiative_forcing_included_by_default(self):
        with_rf    = calc.flight(5000, include_radiative_forcing=True)
        without_rf = calc.flight(5000, include_radiative_forcing=False)
        assert with_rf.value_kgco2e > without_rf.value_kgco2e


class TestVehicleTransport:
    def test_car_petrol_medium(self):
        result = calc.vehicle_km("car_petrol_medium", km=100)
        assert result.scope == 1
        assert abs(result.value_kgco2e - 19.21) < 0.01

    def test_electric_car_lower_than_petrol(self):
        electric = calc.vehicle_km("car_electric", km=100)
        petrol   = calc.vehicle_km("car_petrol_medium", km=100)
        assert electric.value_kgco2e < petrol.value_kgco2e

    def test_occupancy_divides_emissions(self):
        solo      = calc.vehicle_km("car_petrol_medium", km=100, occupancy=1)
        carpooled = calc.vehicle_km("car_petrol_medium", km=100, occupancy=4)
        assert abs(solo.value_kgco2e - carpooled.value_kgco2e * 4) < 0.01

    def test_unknown_vehicle_raises(self):
        with pytest.raises(ValueError, match="Unknown vehicle type"):
            calc.vehicle_km("flying_carpet", km=100)

    def test_freight_and_commute(self):
        freight = calc.freight_transport("cargo_ship", tonne_km=1000)
        assert freight.scope == 3
        assert abs(freight.value_kgco2e - 10.7) < 0.01
        with pytest.raises(ValueError):
            calc.freight_transport("teleport", tonne_km=10)
        commute = calc.employee_commute("train_tgv", km_per_day=50, working_days=200, employees=2)
        assert commute.scope == 3
        assert abs(commute.value_kgco2e - 46.0) < 0.01


class TestCloudCompute:
    def test_gcp_lower_than_generic(self):
        gcp     = calc.cloud_compute(CloudProvider.GCP,     cpu_hours=100)
        generic = calc.cloud_compute(CloudProvider.GENERIC, cpu_hours=100)
        assert gcp.value_kgco2e < generic.value_kgco2e

    def test_gpu_adds_emissions(self):
        cpu_only   = calc.cloud_compute(CloudProvider.AWS, cpu_hours=10)
        with_gpu   = calc.cloud_compute(CloudProvider.AWS, cpu_hours=10,
                                        gpu_type="a100", gpu_hours=10)
        assert with_gpu.value_kgco2e > cpu_only.value_kgco2e

    def test_scope_is_2(self):
        result = calc.cloud_compute(CloudProvider.AWS, cpu_hours=1)
        assert result.scope == 2


class TestWaste:
    def test_mixed_waste(self):
        result = calc.waste(waste_kg=100, waste_type="mixed")
        assert result.scope == 3
        assert abs(result.value_kgco2e - 45.6) < 0.1

    def test_electronic_waste_highest(self):
        electronic = calc.waste(1, "electronic")
        glass      = calc.waste(1, "glass")
        assert electronic.value_kgco2e > glass.value_kgco2e


class TestEquivalents:
    def test_tree_equivalent(self):
        trees = CO2Calculator.tree_equivalent(21.0)
        assert trees == 1.0

    def test_car_km_equivalent(self):
        km = CO2Calculator.car_km_equivalent(192.0)
        assert abs(km - 1000.0) < 1


class TestReport:
    def test_report_totals(self):
        results = [
            calc.electricity_consumption(1000, "FR"),   # Scope 2: ~57 kg
            calc.fuel_combustion(FuelType.PETROL, 10),  # Scope 1: ~23 kg
            calc.flight(5000, 1),                        # Scope 3: ~975 kg
        ]
        report = calc.build_report(results, "TestCo", 2024)
        assert report.total_kgco2e > 0
        assert report.scope1_kgco2e > 0
        assert report.scope2_kgco2e > 0
        assert report.scope3_kgco2e > 0
        total = report.scope1_kgco2e + report.scope2_kgco2e + report.scope3_kgco2e
        assert abs(total - report.total_kgco2e) < 0.001

    def test_report_to_dict_structure(self):
        results = [calc.electricity_consumption(100, "DE")]
        report  = calc.build_report(results, "Acme", 2023)
        d = report.to_dict()
        required_keys = ["total_kgco2e", "total_tco2e", "scope1_kgco2e",
                         "scope2_kgco2e", "scope3_kgco2e", "emissions",
                         "scope1_pct", "scope2_pct", "scope3_pct"]
        for key in required_keys:
            assert key in d, f"Missing key: {key}"

    def test_pct_sums_to_100(self):
        results = [
            calc.fuel_combustion(FuelType.DIESEL, 50),
            calc.electricity_consumption(500, "GB"),
            calc.flight(2000, 2),
        ]
        report = calc.build_report(results)
        d = report.to_dict()
        total_pct = d["scope1_pct"] + d["scope2_pct"] + d["scope3_pct"]
        assert abs(total_pct - 100.0) < 0.2   # rounding to 1 decimal


# ─── Integration Tests: FastAPI ───────────────────────────────────────────────


class TestAPIHealth:
    def test_root(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert r.json()["status"] == "running"

    def test_health(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"


class TestCalculateAPI:
    def test_electricity_endpoint(self, client):
        r = client.post("/api/v1/calculate/electricity", json={
            "kwh": 1000, "country_code": "FR"
        })
        assert r.status_code == 200
        data = r.json()
        assert "value_kgco2e" in data
        assert abs(data["value_kgco2e"] - 57.1) < 0.1

    def test_fuel_endpoint(self, client):
        r = client.post("/api/v1/calculate/fuel", json={
            "fuel_type": "diesel", "quantity": 100
        })
        assert r.status_code == 200
        assert r.json()["value_kgco2e"] > 0

    def test_flight_endpoint(self, client):
        r = client.post("/api/v1/calculate/flight", json={
            "distance_km": 8000, "passengers": 2, "flight_class": "economy"
        })
        assert r.status_code == 200
        assert r.json()["scope"] == 3

    def test_cloud_endpoint(self, client):
        r = client.post("/api/v1/calculate/cloud", json={
            "provider": "gcp", "cpu_hours": 100
        })
        assert r.status_code == 200

    def test_full_calculation(self, client):
        r = client.post("/api/v1/calculate/", json={
            "company_name": "TestCorp",
            "reporting_year": 2024,
            "electricity": [{"kwh": 50000, "country_code": "DE"}],
            "fuels": [{"fuel_type": "natural_gas", "quantity": 500}],
            "flights": [{"distance_km": 15000, "passengers": 5}],
        })
        assert r.status_code == 200
        data = r.json()
        assert data["total_kgco2e"] > 0
        assert "equivalents" in data
        assert "trees_needed_per_year" in data["equivalents"]

    def test_empty_request_422(self, client):
        r = client.post("/api/v1/calculate/", json={
            "company_name": "Empty", "reporting_year": 2024
        })
        assert r.status_code == 422

    def test_invalid_fuel_type_422(self, client):
        r = client.post("/api/v1/calculate/fuel", json={
            "fuel_type": "unicorn_gas", "quantity": 10
        })
        assert r.status_code == 422

    def test_emission_factors_endpoint(self, client):
        r = client.get("/api/v1/calculate/emission-factors")
        assert r.status_code == 200
        data = r.json()
        assert "electricity_kgco2e_per_kwh" in data
        assert "FR" in data["electricity_kgco2e_per_kwh"]


class TestCompaniesAPI:
    def test_create_company(self, client):
        r = client.post("/api/v1/companies/", json={
            "name": "TestCompany_unique_123",
            "sector": "technology",
            "country": "FR",
        })
        assert r.status_code == 201
        data = r.json()
        assert "id" in data
        assert data["name"] == "TestCompany_unique_123"

    def test_list_companies(self, client):
        r = client.get("/api/v1/companies/")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_get_nonexistent_company(self, client):
        r = client.get("/api/v1/companies/nonexistent-id-xyz")
        assert r.status_code == 404


class TestIntegrationsAPI:
    def test_status_endpoint(self, client):
        r = client.get("/api/v1/integrations/status")
        assert r.status_code == 200
        data = r.json()
        assert "carboninterface" in data
        assert "climatiq" in data
        assert "electricitymaps" in data

    def test_carboninterface_no_key_503(self, client, monkeypatch):
        """Without API key, should return 503."""
        monkeypatch.delenv("CARBON_INTERFACE_API_KEY", raising=False)
        r = client.post("/api/v1/integrations/carboninterface/electricity", json={
            "kwh": 100, "country_code": "FR"
        })
        assert r.status_code == 503


# ─── Validation: GHG Protocol benchmarks ─────────────────────────────────────

class TestGHGProtocolBenchmarks:
    """
    Validate against known GHG Protocol reference values.
    Sources: GHG Protocol Corporate Standard, IPCC AR6.
    """

    def test_paris_nyc_flight_reasonable(self):
        """CDG→JFK ≈ 5840 km. Economy: ~267 kgCO2e per ICAO calculator."""
        result = calc.flight(distance_km=5840, passengers=1,
                              flight_class=FlightClass.ECONOMY)
        # Expect 900–1500 kgCO2e (including RF multiplier)
        assert 900 < result.value_kgco2e < 1500, \
            f"CDG-JFK flight = {result.value_kgco2e} kgCO2e, out of expected range"

    def test_france_electricity_meets_rea_benchmark(self):
        """France RTE 2023: ~57 gCO2/kWh = 0.057 kgCO2/kWh."""
        result = calc.electricity_consumption(1000, "FR")
        assert 50 < result.value_kgco2e < 65, \
            f"France 1000 kWh = {result.value_kgco2e} kgCO2e"

    def test_natural_gas_heating(self):
        """ADEME: natural gas ~2.04 kgCO2e/m³."""
        result = calc.fuel_combustion(FuelType.NATURAL_GAS, 1.0)
        assert abs(result.value_kgco2e - 2.042) < 0.01
