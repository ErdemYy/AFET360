"""TSUNAMI-6: Mass-Conserving WorldPop Sum, Geodesic OSM Exposure, Disclosures & 52-GET API Tests."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.exposure_engine import (
    EXPOSURE_DISCLOSURES,
    EXPOSURE_PRODUCT_CLASS,
    compute_mass_conserving_worldpop_sum,
    summarize_osm_elements_geodesic,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> _EmptyResult:
        return self

    def all(self) -> list[dict[str, Any]]:
        return []


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def _make_client(conn_override: Any) -> TestClient:
    settings = Settings.model_validate(
        {
            "env": "development",
            "database_url": SecretStr(
                "postgresql+psycopg://afet360_app:test_pass@127.0.0.1:5432/afet360"
            ),
            "cors_origins": ["http://127.0.0.1:3000"],
        }
    )
    app = create_app(settings)

    async def _dep() -> Any:
        yield conn_override

    app.dependency_overrides[operational_connection] = _dep
    return TestClient(app, base_url="http://127.0.0.1")


def test_ts6_worldpop_mass_conserving_and_osm_geodesic_unique_ids() -> None:
    arr = np.array([[10.5, -99999.0], [25.0, float("nan")]], dtype=np.float64)
    wp = compute_mass_conserving_worldpop_sum(arr, nodata=-99999.0)
    assert wp["population_research_overlay"] == 35.5
    assert wp["valid_worldpop_pixels"] == 2
    assert wp["casualty_prediction_active"] is False

    # Duplicate OSM IDs must NOT be double-counted
    b_geom = [
        {"lon": 26.78, "lat": 38.19},
        {"lon": 26.781, "lat": 38.19},
        {"lon": 26.781, "lat": 38.191},
        {"lon": 26.78, "lat": 38.191},
        {"lon": 26.78, "lat": 38.19},
    ]
    elements = [
        {"type": "way", "id": 101, "tags": {"building": "yes"}, "geometry": b_geom},
        {"type": "way", "id": 101, "tags": {"building": "yes"}, "geometry": b_geom},
        {
            "type": "way",
            "id": 202,
            "tags": {"highway": "primary"},
            "geometry": [{"lon": 26.78, "lat": 38.19}, {"lon": 26.79, "lat": 38.19}],
        },
        {"type": "node", "id": 303, "tags": {"amenity": "hospital"}},
    ]
    osm = summarize_osm_elements_geodesic(elements)
    assert osm["building_count"] == 1
    assert osm["building_footprint_area_m2"] > 5000.0
    assert 800.0 < osm["road_intersection_length_m"] < 950.0
    assert osm["public_infrastructure_count"] == 1
    assert osm["building_damage_prediction_active"] is False
    assert EXPOSURE_DISCLOSURES["product_class"] == EXPOSURE_PRODUCT_CLASS
    assert EXPOSURE_DISCLOSURES["casualty_prediction_active"] is False
    assert EXPOSURE_DISCLOSURES["economic_loss_prediction_active"] is False


def test_ts6_api_52_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/exposure/pilots",
        "/api/v1/tsunami/exposure/coastal-buffers",
        "/api/v1/tsunami/exposure/infrastructure",
        "/api/v1/tsunami/exposure/disclosures",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["casualty_prediction_active"] is False
        assert body["building_damage_prediction_active"] is False
        assert body["economic_loss_prediction_active"] is False

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) == 52
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}
