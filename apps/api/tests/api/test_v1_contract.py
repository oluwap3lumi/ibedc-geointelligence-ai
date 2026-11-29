"""Read-only Phase 1 OpenAPI and scope-guard tests."""

from collections.abc import Iterator
from typing import cast

from fastapi.testclient import TestClient
from scripts.make_demo_network import build_demo_network
from sqlalchemy.orm import Session

from app.api.v1.router import _safe_csv_value
from app.core.config import Settings
from app.db.dependencies import get_db_session
from app.main import create_app


def _unused_session() -> Iterator[Session]:
    yield cast(Session, object())


def test_v1_routes_are_get_only() -> None:
    application = create_app(Settings(app_env="test"))
    schema = application.openapi()
    expected = {
        "/api/v1/meta",
        "/api/v1/kpis",
        "/api/v1/dashboard/breakdowns",
        "/api/v1/assets",
        "/api/v1/assets/{asset_id}",
        "/api/v1/assets/rows/{row_id}",
        "/api/v1/assets/export.csv",
        "/api/v1/map/assets.geojson",
        "/api/v1/map/distance",
        "/api/v1/map/nearby",
        "/api/v1/map/demo-network.geojson",
        "/api/v1/data-quality/summary",
        "/api/v1/data-quality/issues",
        "/api/v1/filters/options",
    }
    assert expected <= set(schema["paths"])
    for path in expected:
        assert set(schema["paths"][path]) == {"get"}


def test_out_of_scope_state_is_rejected_before_query() -> None:
    application = create_app(Settings(app_env="test"))
    application.dependency_overrides[get_db_session] = _unused_session
    client = TestClient(application)

    response = client.get("/api/v1/kpis", params={"state": "OSUN"})

    assert response.status_code == 422
    assert response.json()["detail"] == "State is outside the configured V1 scope"


def test_filter_contract_supports_operational_cascade() -> None:
    application = create_app(Settings(app_env="test"))
    operation = application.openapi()["paths"]["/api/v1/filters/options"]["get"]

    parameters = {parameter["name"] for parameter in operation["parameters"]}
    assert {"state", "region", "business_hub_id"} <= parameters
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/FilterOptions"
    )


def test_csv_values_neutralize_spreadsheet_formulas() -> None:
    assert _safe_csv_value("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert _safe_csv_value("DSS-001") == "DSS-001"


def test_map_rejects_inverted_bounds_before_query() -> None:
    application = create_app(Settings(app_env="test"))
    application.dependency_overrides[get_db_session] = _unused_session
    client = TestClient(application)

    response = client.get(
        "/api/v1/map/assets.geojson",
        params={"xmin": 6, "ymin": 6, "xmax": 3, "ymax": 10},
    )

    assert response.status_code == 422
    assert "increasing coordinates" in response.json()["detail"]


def test_nearby_rejects_excessive_radius_and_out_of_scope_state() -> None:
    application = create_app(Settings(app_env="test"))
    application.dependency_overrides[get_db_session] = _unused_session
    client = TestClient(application)
    params = {"longitude": 4, "latitude": 7, "radius_metres": 100_001}
    assert client.get("/api/v1/map/nearby", params=params).status_code == 422
    response = client.get(
        "/api/v1/map/nearby", params={**params, "radius_metres": 5000, "state": "OSUN"}
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "State is outside the configured V1 scope"


def test_demo_overlay_is_reproducible_and_explicitly_labelled() -> None:
    client = TestClient(create_app(Settings(app_env="test")))
    response = client.get("/api/v1/map/demo-network.geojson")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/geo+json"
    payload = response.json()
    assert payload == build_demo_network()
    assert payload["is_demo"] is True
    assert {feature["properties"]["kind"] for feature in payload["features"]} == {
        "route",
        "connectivity",
    }
    for feature in payload["features"]:
        assert feature["properties"]["is_demo"] is True
        assert feature["geometry"]["type"] == "LineString"
