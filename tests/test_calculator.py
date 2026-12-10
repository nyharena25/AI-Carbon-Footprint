"""
Test suite for AI Carbon Footprint Manager (2024–2025 international factors).
Run: pytest tests/ -v --cov=src --cov-report=term-missing
"""

import pytest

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
        assert abs(result.value_kgco2e - 44.0) < 0.1  # 1000 × 0.0440 (Ember/RTE 2024)

    def test_poland_high_intensity(self):
        result = calc.electricity_consumption(kwh=1000, country_code="PL")
        assert result.value_kgco2e > 600

    def test_world_average(self):
        result = calc.electricity_consumption(kwh=100, country_code="WORLD")
        assert abs(result.value_kgco2e - 44.5) < 0.1  # 100 × 0.4450

    def test_unknown_country_falls_back_to_world(self):
        result = calc.electricity_consumption(kwh=100, country_code="XX")
        assert abs(result.value_kgco2e - 44.5) < 0.1

    def test_market_based_renewable_discount(self):
        loc = calc.electricity_consumption(1000, "DE", method="location_based")
        mkt = calc.electricity_consumption(1000, "DE", method="market_based", renewable_pct=80.0)
        assert abs(mkt.value_kgco2e - loc.value_kgco2e * 0.2) < 0.01

    def test_metadata_contains_factor(self):
        result = calc.electricity_consumption(kwh=500, country_code="DE")
        assert result.metadata["grid_intensity_kgco2e_per_kwh"] == 0.3440


class TestFuelAndRefrigerants:
    def test_petrol_litre(self):
        result = calc.fuel_combustion(FuelType.PETROL, quantity=10.0)
        assert result.scope == 1
        assert abs(result.value_kgco2e - 23.144) < 0.01

    def test_diesel_litre(self):
        result = calc.fuel_combustion(FuelType.DIESEL, quantity=10.0)
        assert abs(result.value_kgco2e - 26.878) < 0.01

    def test_natural_gas_m3(self):
        result = calc.fuel_combustion(FuelType.NATURAL_GAS, quantity=100.0)
        assert abs(result.value_kgco2e - 202.27) < 0.05

    def test_scope_is_1_for_all_fuels(self):
        for ft in FuelType:
            assert calc.fuel_combustion(ft, 1.0).scope == 1

    def test_refrigerant_leakage_gwp100(self):
        r = calc.refrigerant_leakage("R-410A", kg_leaked=2.0)
        assert r.scope == 1
        assert abs(r.value_kgco2e - 4512.0) < 0.1
        with pytest.raises(ValueError, match="Unknown refrigerant"):
            calc.refrigerant_leakage("R-FAKE", 1.0)


class TestFlights:
    def test_domestic_haul_economy(self):
        result = calc.flight(distance_km=390, passengers=1, flight_class=FlightClass.ECONOMY)
        assert result.scope == 3
        assert abs(result.value_kgco2e - 390 * 0.2726) < 0.1

    def test_long_haul_business_more_than_economy(self):
        eco = calc.flight(10000, 1, FlightClass.ECONOMY)
        biz = calc.flight(10000, 1, FlightClass.BUSINESS)
        assert biz.value_kgco2e > eco.value_kgco2e

    def test_multiple_passengers_and_trips(self):
        one = calc.flight(1000, passengers=1, trips_per_year=1)
        multi = calc.flight(1000, passengers=2, trips_per_year=3)
        assert abs(multi.value_kgco2e - one.value_kgco2e * 6) < 0.01

    def test_haul_classification(self):
        assert "domestic" in calc.flight(300).category
        assert "short" in calc.flight(900).category
        assert "medium" in calc.flight(2500).category
        assert "long" in calc.flight(8000).category

    def test_radiative_forcing_included_by_default(self):
        with_rf = calc.flight(5000, include_radiative_forcing=True)
        without_rf = calc.flight(5000, include_radiative_forcing=False)
        assert with_rf.value_kgco2e > without_rf.value_kgco2e


class TestVehicleAndScope3:
    def test_car_petrol_medium_is_scope_1(self):
        result = calc.vehicle_km("car_petrol_medium", km=100)
        assert result.scope == 1
        assert abs(result.value_kgco2e - 18.18) < 0.01

    def test_public_transit_is_scope_3(self):
        bus = calc.vehicle_km("bus", km=100)
        metro = calc.vehicle_km("metro", km=100)
        assert bus.scope == 3
        assert metro.scope == 3

    def test_electric_car_lower_than_petrol(self):
        assert calc.vehicle_km("car_electric", 100).value_kgco2e < calc.vehicle_km("car_petrol_medium", 100).value_kgco2e

    def test_occupancy_divides_car_emissions(self):
        solo = calc.vehicle_km("car_petrol_medium", km=100, occupancy=1)
        carpooled = calc.vehicle_km("car_petrol_medium", km=100, occupancy=4)
        assert abs(solo.value_kgco2e - carpooled.value_kgco2e * 4) < 0.01

    def test_unknown_vehicle_raises(self):
        with pytest.raises(ValueError, match="Unknown vehicle type"):
            calc.vehicle_km("flying_carpet", km=100)

    def test_freight_and_commute(self):
        freight = calc.freight_transport("cargo_ship", tonne_km=1000)
        assert freight.scope == 3
        assert abs(freight.value_kgco2e - 16.1) < 0.05
        with pytest.raises(ValueError):
            calc.freight_transport("teleport", tonne_km=10)
        commute = calc.employee_commute("train_tgv", km_per_day=50, working_days=200, employees=2)
        assert commute.scope == 3
        assert abs(commute.value_kgco2e - 58.0) < 0.05

    def test_spend_diet_and_goods(self):
        spend = calc.purchased_goods_spend("it_hardware", 10_000.0)
        assert spend.scope == 3
        assert abs(spend.value_kgco2e - 4200.0) < 0.1
        assert calc.diet("vegan", 1.0).value_kgco2e < calc.diet("high_meat", 1.0).value_kgco2e
        assert calc.lifestyle_goods("minimalist", 1.0).value_kgco2e < calc.lifestyle_goods("frequent", 1.0).value_kgco2e


class TestCloudComputeAndWaste:
    def test_gcp_lower_than_generic(self):
        gcp = calc.cloud_compute(CloudProvider.GCP, cpu_hours=100)
        generic = calc.cloud_compute(CloudProvider.GENERIC, cpu_hours=100)
        assert gcp.value_kgco2e < generic.value_kgco2e

    def test_gpu_adds_emissions(self):
        cpu_only = calc.cloud_compute(CloudProvider.AWS, cpu_hours=10)
        with_gpu = calc.cloud_compute(CloudProvider.AWS, cpu_hours=10, gpu_type="a100", gpu_hours=10)
        assert with_gpu.value_kgco2e > cpu_only.value_kgco2e

    def test_mixed_and_ewaste(self):
        result = calc.waste(waste_kg=100, waste_type="mixed")
        assert result.scope == 3
        assert abs(result.value_kgco2e - 49.7) < 0.1
        assert calc.waste(1, "electronic").value_kgco2e > calc.waste(1, "glass").value_kgco2e


class TestFamilyAndCorporateBenchmarks:
    def test_family_age_weighted_budget(self):
        fam = CO2Calculator.family_adult_equivalents(adults=2, teens_13_17=1, children_6_12=1, toddlers_0_5=1)
        assert fam["headcount"] == 5
        assert abs(fam["adult_equivalents"] - 3.8) < 0.01  # 2*1.0 + 0.85 + 0.60 + 0.35
        assert abs(fam["paris_budget_kg"] - 9500.0) < 1.0
        assert abs(sum(fam["member_shares"].values()) - 1.0) < 0.01

    def test_corporate_risk_metrics(self):
        m = CO2Calculator.corporate_risk_metrics(
            total_kgco2e=500_000.0, employees=300, revenue_musd=60.0, sector="Manufacturing", country_code="FR"
        )
        assert m["csrd_applicable"] is True
        assert m["cbam_exposed"] is True
        assert m["ets_exposure_usd"] == 37_500
        assert m["shadow_2030_exposure_usd"] == 65_000


class TestEquivalentsAndReport:
    def test_equivalents(self):
        assert CO2Calculator.tree_equivalent(21.0) == 1.0
        assert abs(CO2Calculator.car_km_equivalent(181.8) - 1000.0) < 1

    def test_report_totals_and_pct(self):
        results = [
            calc.fuel_combustion(FuelType.DIESEL, 50),
            calc.electricity_consumption(500, "GB"),
            calc.flight(2000, 2),
        ]
        report = calc.build_report(results, "TestCo", 2025)
        d = report.to_dict()
        assert abs((d["scope1_pct"] + d["scope2_pct"] + d["scope3_pct"]) - 100.0) < 0.2
        assert abs((report.scope1_kgco2e + report.scope2_kgco2e + report.scope3_kgco2e) - report.total_kgco2e) < 0.001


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
            "kwh": 1000, "country_code": "FR", "method": "market_based", "renewable_pct": 50.0
        })
        assert r.status_code == 200
        assert abs(r.json()["value_kgco2e"] - 22.0) < 0.1

    def test_fuel_endpoint(self, client):
        r = client.post("/api/v1/calculate/fuel", json={"fuel_type": "diesel", "quantity": 100})
        assert r.status_code == 200
        assert r.json()["value_kgco2e"] > 0

    def test_flight_endpoint(self, client):
        r = client.post("/api/v1/calculate/flight", json={
            "distance_km": 8000, "passengers": 2, "flight_class": "economy"
        })
        assert r.status_code == 200
        assert r.json()["scope"] == 3

    def test_cloud_endpoint(self, client):
        r = client.post("/api/v1/calculate/cloud", json={"provider": "gcp", "cpu_hours": 100})
        assert r.status_code == 200

    def test_full_calculation_all_categories(self, client):
        r = client.post("/api/v1/calculate/", json={
            "company_name": "TestCorp",
            "reporting_year": 2025,
            "electricity": [{"kwh": 50000, "country_code": "DE", "method": "market_based", "renewable_pct": 40}],
            "fuels": [{"fuel_type": "natural_gas", "quantity": 500}],
            "refrigerants": [{"refrigerant": "R-32", "kg_leaked": 1.0}],
            "flights": [{"distance_km": 1200, "passengers": 2, "trips_per_year": 4}],
            "freight": [{"mode": "cargo_truck_full", "tonne_km": 10000}],
            "commute": [{"vehicle_type": "metro", "km_per_day": 15, "employees": 20}],
            "purchased_goods": [{"category": "software_saas", "amount_usd": 50000}],
        })
        assert r.status_code == 200
        data = r.json()
        assert data["total_kgco2e"] > 0
        assert data["scope1_kgco2e"] > 0
        assert data["scope2_kgco2e"] > 0
        assert data["scope3_kgco2e"] > 0

    def test_empty_request_422(self, client):
        r = client.post("/api/v1/calculate/", json={"company_name": "Empty", "reporting_year": 2025})
        assert r.status_code == 422

    def test_invalid_fuel_type_422(self, client):
        r = client.post("/api/v1/calculate/fuel", json={"fuel_type": "unicorn_gas", "quantity": 10})
        assert r.status_code == 422

    def test_emission_factors_endpoint(self, client):
        r = client.get("/api/v1/calculate/emission-factors")
        assert r.status_code == 200
        data = r.json()
        assert "FR" in data["electricity_kgco2e_per_kwh"]
        assert "R-410A" in data["refrigerant_gwp100"]
        assert "it_hardware" in data["spend_eeio_kgco2e_per_usd"]


class TestCompaniesAndIntegrationsAPI:
    def test_create_list_missing_company(self, client):
        r = client.post("/api/v1/companies/", json={"name": "TestCompany_unique_123", "sector": "Technology", "country": "FR"})
        assert r.status_code == 201
        assert isinstance(client.get("/api/v1/companies/").json(), list)
        assert client.get("/api/v1/companies/nonexistent-id-xyz").status_code == 404

    def test_integrations_status_and_503(self, client, monkeypatch):
        monkeypatch.delenv("CARBON_INTERFACE_API_KEY", raising=False)
        assert client.get("/api/v1/integrations/status").status_code == 200
        r = client.post("/api/v1/integrations/carboninterface/electricity", json={"kwh": 100, "country_code": "FR"})
        assert r.status_code == 503


class TestGHGProtocolBenchmarks:
    def test_paris_nyc_flight_reasonable(self):
        result = calc.flight(distance_km=5840, passengers=1, flight_class=FlightClass.ECONOMY)
        assert 750 < result.value_kgco2e < 1200

    def test_france_electricity_2024_benchmark(self):
        result = calc.electricity_consumption(1000, "FR")
        assert 35 < result.value_kgco2e < 55

    def test_natural_gas_heating(self):
        result = calc.fuel_combustion(FuelType.NATURAL_GAS, 1.0)
        assert abs(result.value_kgco2e - 2.0227) < 0.01
