"""TSUNAMI-4: 2D LSWE Numerical Benchmarks, Water-Only Travel Time & 44-GET API Tests."""

from __future__ import annotations

import math
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.propagation_engine import (
    compute_bathymetry_travel_time_grid,
    run_ts4_numerical_benchmarks,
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


def test_ts4_numerical_benchmarks_pass_and_disclose_wet_dry_limit() -> None:
    bms = run_ts4_numerical_benchmarks()
    assert len(bms) == 8
    by_id = {b["benchmark_id"]: b for b in bms}
    for bid in (
        "constant_depth_propagation",
        "variable_depth_shoaling",
        "conservation_of_mass",
        "lake_at_rest",
        "courant_cfl_stability",
        "boundary_reflection_sponge_damping",
        "grid_convergence",
    ):
        assert by_id[bid]["status"] == "PASS", by_id[bid]
    assert by_id["wet_dry_and_nthmp_readiness"]["operational_turkey_validation"] is False


def test_ts4_travel_time_blocks_land_and_never_sets_disconnected_to_zero() -> None:
    # Two water basins separated by a land wall at col 5
    H = np.full((10, 12), 1000.0, dtype=np.float64)
    H[:, 5] = 0.0  # Land barrier
    res = compute_bathymetry_travel_time_grid(H, 5, 2, dx_m=1000.0, dy_m=1000.0)
    assert res["is_hydrodynamic_simulation"] is False
    assert res["is_validated_physical_arrival_time"] is False
    assert res["disconnected_water_cells"] == 60
    tt = res["travel_time_min_grid"]
    # Disconnected right basin MUST be NaN (never 0.0!)
    assert math.isnan(float(tt[5, 8]))
    # Land barrier MUST be NaN
    assert math.isnan(float(tt[5, 5]))
    # Reachable left basin cell > 0
    assert float(tt[5, 0]) > 0.0


def test_ts4_api_44_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/propagation/solvers",
        "/api/v1/tsunami/propagation/benchmarks",
        "/api/v1/tsunami/propagation/travel-times",
        "/api/v1/tsunami/propagation/runs",
        "/api/v1/tsunami/propagation/virtual-gauges",
        "/api/v1/tsunami/propagation/domain-coverage",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["official_tsunami_warning"] is False
        assert body["validated_wave_propagation"] is False
        assert body["validated_arrival_time_prediction"] is False

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) == 44
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}
