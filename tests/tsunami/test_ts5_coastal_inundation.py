"""TSUNAMI-5: Coastal Inundation Readiness Gate, Hydraulic Connectivity Screening & 48-GET API Tests."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.inundation_engine import (
    INUNDATION_MODEL_BLOCKED_INPUTS,
    SCREENING_PRODUCT_CLASS,
    compute_hydraulically_connected_coastal_screening,
    evaluate_inundation_model_readiness,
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


def test_ts5_inundation_readiness_is_honestly_blocked_inputs() -> None:
    r = evaluate_inundation_model_readiness()
    assert r["inundation_model_status"] == INUNDATION_MODEL_BLOCKED_INPUTS
    assert r["seamless_topo_bathymetry_merged"] is False
    assert r["copernicus_dsm_treated_as_bare_earth_dtm"] is False
    assert r["validated_inundation_prediction"] is False
    assert r["official_tsunami_hazard_zone"] is False
    assert r["official_evacuation_zone"] is False


def test_ts5_connected_screening_excludes_disconnected_inland_depressions() -> None:
    # Col 0: sea (0m), Col 1: connected coastal lowland (1.5m), Col 2: ridge (15m), Col 3: disconnected inland depression (1.0m)
    dem = np.array(
        [
            [0.0, 1.5, 15.0, 1.0],
            [0.0, 1.5, 15.0, 1.0],
            [0.0, 1.5, 15.0, 1.0],
        ],
        dtype=np.float64,
    )
    res = compute_hydraulically_connected_coastal_screening(
        dem, threshold_m=2.0, cell_area_km2=0.001
    )
    assert res["product_class"] == SCREENING_PRODUCT_CLASS
    assert res["is_hydrodynamic_inundation_model"] is False
    assert res["connected_low_land_cells"] == 3
    assert res["excluded_disconnected_inland_low_cells"] == 3
    assert res["flow_velocity_m_s"] is None


def test_ts5_api_48_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/inundation/readiness",
        "/api/v1/tsunami/inundation/pilot-blocks",
        "/api/v1/tsunami/inundation/connected-screening",
        "/api/v1/tsunami/inundation/sensitivity-design",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["official_tsunami_hazard_zone"] is False
        assert body["official_evacuation_zone"] is False
        assert body["validated_inundation_prediction"] is False

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) >= 48
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}
