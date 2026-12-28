"""TSUNAMI-3: Okada (1985), Tanioka-Satake (1996), Kajiura (1963), Seismic Moment Budget,
Non-Seismic Data Gap Matrix & 38-GET API Tests.
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.source_engine import (
    NONSEISMIC_SOURCE_GAP_MATRIX,
    empirical_fault_dimensions_and_slip,
    moment_from_mw,
    mw_from_moment,
    run_okada_analytical_benchmarks,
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


def test_ts3_okada_tanioka_kajiura_analytical_benchmarks_all_pass() -> None:
    benchmarks = run_okada_analytical_benchmarks()
    assert len(benchmarks) == 5
    assert all(b["status"] == "PASS" for b in benchmarks), benchmarks


def test_ts3_moment_magnitude_roundtrip_and_empirical_scaling() -> None:
    m0 = moment_from_mw(7.0)
    assert abs(mw_from_moment(m0) - 7.0) < 1e-12
    sc = empirical_fault_dimensions_and_slip(6.6)
    assert sc["slip_is_empirical_uniform_not_measured"] is True
    assert sc["moment_budget_relative_error"] < 1e-12
    assert sc["fault_length_km"] > sc["fault_width_km"] > 0.0


def test_ts3_nonseismic_gaps_never_fabricate_magnitude() -> None:
    classes = {g["mechanism_class"] for g in NONSEISMIC_SOURCE_GAP_MATRIX}
    assert {"SUBMARINE_LANDSLIDE", "VOLCANIC_TSUNAMI", "METEOTSUNAMI"} == classes
    assert all(g["physical_source_magnitude_fabricated"] is False for g in NONSEISMIC_SOURCE_GAP_MATRIX)


def test_ts3_api_38_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/source-mechanisms/seismic",
        "/api/v1/tsunami/source-mechanisms/fault-scenarios",
        "/api/v1/tsunami/source-mechanisms/deformation-runs",
        "/api/v1/tsunami/source-mechanisms/sensitivity",
        "/api/v1/tsunami/source-mechanisms/nonseismic-gaps",
        "/api/v1/tsunami/source-mechanisms/benchmarks",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["official_tsunami_warning"] is False
        assert body["model_status"] == "MODEL_NOT_TRAINED"

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) >= 38
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}, f"Non-GET method on {p}: {ops.keys()}"
