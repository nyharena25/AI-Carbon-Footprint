"""
tests/test_api.py — Additional API-level tests
Covers: auth, companies CRUD, decarbonization goals/progress, agent endpoint.
"""

import pytest


class TestAuth:
    def test_get_token_valid(self, client):
        r = client.post("/api/v1/auth/token", json={
            "username": "admin",
            "password": "carbon-admin-2024",
        })
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 50

    def test_get_token_wrong_password(self, client):
        r = client.post("/api/v1/auth/token", json={
            "username": "admin",
            "password": "wrong",
        })
        assert r.status_code == 401

    def test_jwt_structure(self, client):
        r = client.post("/api/v1/auth/token", json={
            "username": "admin",
            "password": "carbon-admin-2024",
        })
        token = r.json()["access_token"]
        parts = token.split(".")
        assert len(parts) == 3, "JWT must have header.payload.signature"


class TestJWTUtils:
    def test_create_and_verify_token(self):
        from src.api.middleware.auth import create_token, verify_token
        token   = create_token("test_user", expires_in=3600)
        payload = verify_token(token)
        assert payload["sub"] == "test_user"
        assert "exp" in payload
        assert "iat" in payload

    def test_tampered_token_rejected(self):
        from src.api.middleware.auth import create_token, verify_token
        token  = create_token("user")
        parts  = token.split(".")
        tampered = f"{parts[0]}.{parts[1]}TAMPERED.{parts[2]}"
        with pytest.raises(ValueError, match="Invalid signature"):
            verify_token(tampered)

    def test_expired_token_rejected(self):
        from src.api.middleware.auth import create_token, verify_token
        token = create_token("user", expires_in=-1)  # already expired
        with pytest.raises(ValueError, match="expired"):
            verify_token(token)

    def test_get_current_user_when_auth_enabled(self, monkeypatch):
        from fastapi import HTTPException
        from fastapi.security import HTTPAuthorizationCredentials
        from src.api.middleware.auth import create_token, get_current_user

        monkeypatch.setenv("AUTH_ENABLED", "true")
        monkeypatch.setenv("API_KEY", "secret-api-key")

        with pytest.raises(HTTPException) as exc:
            get_current_user(None)
        assert exc.value.status_code == 401

        assert get_current_user(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials="secret-api-key")
        )["auth"] == "api_key"

        token = create_token("alice")
        assert get_current_user(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        )["sub"] == "alice"

        with pytest.raises(HTTPException) as bad:
            get_current_user(
                HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad.token.here")
            )
        assert bad.value.status_code == 401


class TestCompaniesFullCRUD:
    def test_create_read_delete_cycle(self, client):
        # Create
        r = client.post("/api/v1/companies/", json={
            "name":      "CRUD Test Corp",
            "sector":    "manufacturing",
            "country":   "DE",
            "employees": 500,
        })
        assert r.status_code == 201
        company_id = r.json()["id"]

        # Read
        r2 = client.get(f"/api/v1/companies/{company_id}")
        assert r2.status_code == 200
        assert r2.json()["name"] == "CRUD Test Corp"

        # List — must contain our company
        r3 = client.get("/api/v1/companies/")
        assert any(c["id"] == company_id for c in r3.json())

        # Delete
        r4 = client.delete(f"/api/v1/companies/{company_id}")
        assert r4.status_code == 204

        # Confirm gone
        r5 = client.get(f"/api/v1/companies/{company_id}")
        assert r5.status_code == 404

    def test_duplicate_company_name_409(self, client):
        client.post("/api/v1/companies/", json={"name": "UniqueNameXYZ_test"})
        r = client.post("/api/v1/companies/", json={"name": "UniqueNameXYZ_test"})
        assert r.status_code == 409

    def test_pagination(self, client):
        r = client.get("/api/v1/companies/?skip=0&limit=2")
        assert r.status_code == 200
        assert isinstance(r.json(), list)
        assert len(r.json()) <= 2


class TestDecarbonizationRoutes:
    def test_list_frameworks(self, client):
        r = client.get("/api/v1/decarbonization/frameworks")
        assert r.status_code == 200
        data = r.json()
        assert "frameworks" in data
        assert len(data["frameworks"]) >= 3
        names = [f["id"] for f in data["frameworks"]]
        assert "SBTi" in names
        assert "Net Zero 2050" in names

    def test_create_goal(self, client, sample_company):
        r = client.post("/api/v1/decarbonization/goals", json={
            "company_id":     sample_company["id"],
            "target_year":    2040,
            "baseline_year":  2023,
            "baseline_tco2e": 1000.0,
            "reduction_pct":  50.0,
            "framework":      "SBTi",
        })
        assert r.status_code == 201
        data = r.json()
        assert data["reduction_pct"] == 50.0
        # Target should be 50% of 1000 = 500
        assert abs(data["target_tco2e"] - 500.0) < 0.01

    def test_progress_no_reports_404(self, client, sample_company):
        # Set goal
        client.post("/api/v1/decarbonization/goals", json={
            "company_id":     sample_company["id"],
            "target_year":    2040,
            "baseline_year":  2023,
            "baseline_tco2e": 500.0,
            "reduction_pct":  40.0,
            "framework":      "Custom",
        })
        # No reports yet → 404
        r = client.get(f"/api/v1/decarbonization/progress/{sample_company['id']}")
        assert r.status_code == 404

    def test_sbti_note_in_goal_response(self, client, sample_company):
        r = client.post("/api/v1/decarbonization/goals", json={
            "company_id":     sample_company["id"],
            "target_year":    2050,
            "baseline_year":  2024,
            "baseline_tco2e": 800.0,
            "reduction_pct":  45.0,
            "framework":      "SBTi",
        })
        assert "sbti_note" in r.json()


class TestAgentEndpoint:
    def test_examples_endpoint(self, client):
        r = client.get("/api/v1/agent/examples")
        assert r.status_code == 200
        assert "examples" in r.json()
        assert len(r.json()["examples"]) >= 3

    def test_query_no_api_key_returns_error(self, client, monkeypatch):
        """Without OpenAI/OpenRouter key, agent returns error dict (not 500)."""
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("OPENROUTER_API_KEY", "")
        import src.utils.carbon_agent as ca
        ca._agent = None

        r = client.post("/api/v1/agent/query", json={
            "query": "How much CO2 does 1000 kWh produce in France?"
        })
        assert r.status_code == 200
        data = r.json()
        assert "error" in data


class TestCalculateSaveAndRetrieve:
    def test_full_save_and_retrieve_cycle(self, client, sample_company):
        """End-to-end: calculate → save → retrieve report."""
        # Save calculation
        r = client.post(
            f"/api/v1/calculate/save?company_id={sample_company['id']}",
            json={
                "company_name":   "Fixture Corp",
                "reporting_year": 2024,
                "electricity":    [{"kwh": 10000, "country_code": "FR"}],
                "flights":        [{"distance_km": 8000, "passengers": 2}],
            },
        )
        assert r.status_code == 200
        report_id = r.json()["report_id"]
        assert r.json()["total_kgco2e"] > 0

        # Retrieve report
        r2 = client.get(f"/api/v1/reports/{report_id}")
        assert r2.status_code == 200
        assert r2.json()["id"] == report_id

        # List by company
        r3 = client.get(f"/api/v1/reports/company/{sample_company['id']}")
        assert r3.status_code == 200
        assert any(rep["id"] == report_id for rep in r3.json())

    def test_report_status_update(self, client, sample_company):
        r = client.post(
            f"/api/v1/calculate/save?company_id={sample_company['id']}",
            json={
                "company_name": "Fixture Corp",
                "reporting_year": 2023,
                "electricity": [{"kwh": 5000, "country_code": "DE"}],
            },
        )
        report_id = r.json()["report_id"]

        r2 = client.patch(f"/api/v1/reports/{report_id}/status?status=submitted")
        assert r2.status_code == 200
        assert r2.json()["status"] == "submitted"

    def test_invalid_status_422(self, client, sample_company):
        r = client.post(
            f"/api/v1/calculate/save?company_id={sample_company['id']}",
            json={
                "company_name": "Fixture Corp",
                "reporting_year": 2022,
                "electricity": [{"kwh": 1000, "country_code": "GB"}],
            },
        )
        report_id = r.json()["report_id"]
        r2 = client.patch(f"/api/v1/reports/{report_id}/status?status=hacked")
        assert r2.status_code == 422

    def test_save_unknown_company_404(self, client):
        r = client.post(
            "/api/v1/calculate/save?company_id=does-not-exist",
            json={
                "company_name": "Ghost Corp",
                "reporting_year": 2024,
                "electricity": [{"kwh": 1000, "country_code": "FR"}],
            },
        )
        assert r.status_code == 404

    def test_progress_returns_real_company_name(self, client, sample_company):
        client.post("/api/v1/decarbonization/goals", json={
            "company_id": sample_company["id"],
            "target_year": 2040,
            "baseline_year": 2023,
            "baseline_tco2e": 100.0,
            "reduction_pct": 50.0,
            "framework": "SBTi",
        })
        client.post(
            f"/api/v1/calculate/save?company_id={sample_company['id']}",
            json={
                "company_name": sample_company["name"],
                "reporting_year": 2024,
                "electricity": [{"kwh": 10000, "country_code": "FR"}],
            },
        )
        r = client.get(f"/api/v1/decarbonization/progress/{sample_company['id']}")
        assert r.status_code == 200
        assert r.json()["company_name"] == sample_company["name"]

    def test_compare_two_companies(self, client, sample_company):
        other = client.post("/api/v1/companies/", json={"name": "Compare Peer Corp", "country": "DE"}).json()
        client.post(
            f"/api/v1/calculate/save?company_id={sample_company['id']}",
            json={"company_name": sample_company["name"], "reporting_year": 2024, "electricity": [{"kwh": 5000, "country_code": "FR"}]},
        )
        client.post(
            f"/api/v1/calculate/save?company_id={other['id']}",
            json={"company_name": other["name"], "reporting_year": 2024, "electricity": [{"kwh": 5000, "country_code": "DE"}]},
        )
        r = client.get(f"/api/v1/decarbonization/compare/{sample_company['id']}/{other['id']}")
        assert r.status_code == 200
        data = r.json()
        assert data["lower_footprint_id"] == sample_company["id"]
        assert data["delta_tco2e"] > 0


class TestUIBackendBridge:
    def test_short_haul_multiple_trips_keeps_short_haul_factor(self, client):
        from ui.utils.backend_api import build_payload_from_sources

        sources = [{
            "category": "Air travel (short haul, business) ×10 trips/yr",
            "scope": 3,
            "value_kgco2e": 1394.5,
            "unit": "passenger-km",
            "metadata": {
                "distance_km": 500,
                "passengers": 1,
                "class": "business",
                "trips_per_year": 10,
                "radiative_forcing_included": True,
            },
        }]
        payload, unmapped = build_payload_from_sources(sources, "TestCo", 2025)
        assert unmapped == []
        assert payload["flights"][0]["distance_km"] == 500
        assert payload["flights"][0]["trips_per_year"] == 10

        r = client.post("/api/v1/calculate/", json=payload)
        assert r.status_code == 200
        # 500 km short-haul business (0.2789, DESNZ 2024) * 10 trips = 1394.5 kgCO2e (not long-haul 2144.5)
        assert abs(r.json()["total_kgco2e"] - 1394.5) < 0.1

    def test_imported_csv_entries_map_to_custom_emissions(self, client):
        from ui.utils.backend_api import build_payload_from_sources

        sources = [{
            "category": "Supplier freight",
            "scope": 3,
            "value_kgco2e": 420.5,
            "unit": "kgCO2e",
            "metadata": {"source": "csv", "column": "co2e_kg"},
        }]
        payload, unmapped = build_payload_from_sources(sources, "TestCo", 2025)
        assert unmapped == []
        assert len(payload["custom_emissions"]) == 1

        r = client.post("/api/v1/calculate/", json=payload)
        assert r.status_code == 200
        assert abs(r.json()["scope3_kgco2e"] - 420.5) < 0.01

    def test_multilingual_vectorized_csv_parser(self):
        from ui.utils.validators import parse_csv

        # French headers with semicolon separator & European decimal format
        csv_bytes = "Site;Électricité (kWh)\nParis;1 250,50\nLyon;749,50\n".encode("utf-8")
        res = parse_csv(csv_bytes, "conso.csv", country_code="FR")
        assert res["error"] is None
        assert len(res["entries"]) == 2
        # 2000 kWh * 0.044 = 88 kgCO2e
        assert abs(res["stats"]["total_kgco2e"] - 88.0) < 0.2

        # Distance column must NOT be treated as electricity kWh!
        dist_csv = b"Trip,distance_km\nSales visit,100\n"
        res2 = parse_csv(dist_csv, "trips.csv", country_code="FR")
        assert res2["error"] is None
        assert res2["entries"][0]["scope"] == 1
        assert abs(res2["entries"][0]["value_kgco2e"] - 18.18) < 0.1

    def test_deterministic_advisory_all_profiles(self):
        from ui.utils.ai_prompt import build_deterministic_advisory

        sample_report = {
            "company_name": "Demo",
            "reporting_year": 2025,
            "total_kgco2e": 8500.0,
            "total_tco2e": 8.5,
            "scope1_kgco2e": 2500.0,
            "scope2_kgco2e": 1500.0,
            "scope3_kgco2e": 4500.0,
            "scope1_pct": 29.4,
            "scope2_pct": 17.6,
            "scope3_pct": 52.9,
            "emissions": [
                {"category": "Food & diet", "scope": 3, "value_kgco2e": 4500.0},
                {"category": "Home heating", "scope": 1, "value_kgco2e": 2500.0},
            ],
        }
        for utype, expected_word in [
            ("company", "CSRD"),
            ("individual", "What's In It For You"),
            ("family", "What Your Family Gains Together"),
        ]:
            txt = build_deterministic_advisory(
                sample_report,
                {"user_type": utype, "country_code": "FR", "country_name": "France", "adults": 2, "children_6_12": 1},
            )
            assert expected_word in txt

    def test_mobile_ua_detection_and_svg_ring(self):
        from ui.mobile.app_mobile import _svg_ring
        from ui.utils.viewport import _MOBILE_UA_RE

        assert _MOBILE_UA_RE.search("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148")
        assert _MOBILE_UA_RE.search("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Mobile")
        assert not _MOBILE_UA_RE.search("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0")
        svg = _svg_ring(65.0, "4.2t")
        assert "<svg" in svg and "4.2t" in svg
