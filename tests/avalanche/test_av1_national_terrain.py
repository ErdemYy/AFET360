"""AVALANCHE-1: Analytical Numerical Validation, Terrain Engine, Acquisition Gate, Migration & 25-Route API Tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
)
from afet360_api.avalanche.acquisition import (
    AV1_DEM_BUDGET_BYTES,
    AV1_SMOKE_GATE_BUDGET_BYTES,
    AV1_TOTAL_BUDGET_BYTES,
    AV1_WORLDCOVER_BUDGET_BYTES,
    assert_source_allowed,
)
from afet360_api.avalanche.terrain_engine import (
    ESA_WORLDCOVER_CLASSES,
    PRIMARY_CANDIDATE_SLOPE_BAND_DEG,
    SENSITIVITY_SLOPE_BANDS_DEG,
    compute_terrain_derivatives_block,
    geodesic_pixel_spacings_m,
    run_analytical_numerical_validation,
)
from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_av1_analytical_numerical_validation_all_8_tests_pass() -> None:
    res = run_analytical_numerical_validation()
    assert res["is_synthetic_test_fixture_only"] is True
    assert res["all_passed"] is True
    assert len(res["tests"]) >= 8
    for name, payload in res["tests"].items():
        assert payload["passed"] is True, f"Analytical test failed: {name} -> {payload}"


def test_av1_geodesic_spacing_and_nodata_never_zero() -> None:
    lats = np.array([36.0, 39.0, 42.0])
    dx, dy = geodesic_pixel_spacings_m(lats, 1.0 / 3600.0, 1.0 / 3600.0)
    # At 36N..42N, dx decreases with latitude (~25.0m to ~23.0m) while dy ~30.8m
    assert dx[0] > dx[1] > dx[2]
    assert 22.0 < dx[2] < 26.0
    assert 30.5 < dy[1] < 31.2

    # Nodata -32768 must become NaN, never 0.0
    z = np.full((7, 7), 2000.0, dtype=np.float64)
    z[3, 3] = -32768.0
    out = compute_terrain_derivatives_block(z, 30.0, 30.0, nodata=-32768.0)
    assert np.isnan(out["elevation_m"][3, 3])
    assert out["validity_mask"][3, 3] == 0
    assert np.isnan(out["slope_deg"][3, 3])
    assert np.isnan(out["aspect_deg"][3, 3])


def test_av1_acquisition_budget_and_fail_closed_gate() -> None:
    assert AV1_DEM_BUDGET_BYTES == 450 * 1024 * 1024
    assert AV1_WORLDCOVER_BUDGET_BYTES == 250 * 1024 * 1024
    assert AV1_TOTAL_BUDGET_BYTES == 700 * 1024 * 1024
    assert AV1_SMOKE_GATE_BUDGET_BYTES == 20 * 1024 * 1024
    assert PRIMARY_CANDIDATE_SLOPE_BAND_DEG == (28.0, 55.0)
    assert set(SENSITIVITY_SLOPE_BANDS_DEG) == {
        "primary_28_55",
        "broad_25_60",
        "core_slab_30_50",
    }
    assert 10 in ESA_WORLDCOVER_CLASSES and ESA_WORLDCOVER_CLASSES[10] == "Tree cover"

    # Open verified sources allowed
    assert_source_allowed("copernicus_dem_glo30")
    assert_source_allowed("esa_worldcover_10m")

    # Blocked or unconfigured auth sources MUST fail closed
    for blocked in (
        "afad_tabb_avalanche_inventory",
        "mgm_snow_temp_wind_stations",
        "modis_snow_cover_mod10a1",
    ):
        with pytest.raises(PermissionError, match="Fail-closed"):
            assert_source_allowed(blocked)


def test_av1_25_read_only_api_endpoints_empty_bbox_and_503() -> None:
    settings = Settings(
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)

    async def _empty_dep():
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://127.0.0.1")

    expected_routes = [
        "/api/v1/avalanche/overview",
        "/api/v1/avalanche/capabilities",
        "/api/v1/avalanche/sources",
        "/api/v1/avalanche/methods",
        "/api/v1/avalanche/variables",
        "/api/v1/avalanche/geography",
        "/api/v1/avalanche/events/readiness",
        "/api/v1/avalanche/model-readiness",
        "/api/v1/avalanche/data-quality",
        "/api/v1/avalanche/limitations",
        "/api/v1/avalanche/cross-hazard-handoffs",
        "/api/v1/avalanche/geography/provinces",
        "/api/v1/avalanche/geography/provinces/{province_id}",
        "/api/v1/avalanche/geography/provinces/{province_id}/geometry",
        "/api/v1/avalanche/geography/mountain-domains",
        "/api/v1/avalanche/geography/coverage",
        "/api/v1/avalanche/terrain/tiles",
        "/api/v1/avalanche/terrain/coverage",
        "/api/v1/avalanche/terrain/derivatives",
        "/api/v1/avalanche/terrain/province-summaries",
        "/api/v1/avalanche/terrain/candidates",
        "/api/v1/avalanche/terrain/land-cover",
        "/api/v1/avalanche/terrain/artifacts",
        "/api/v1/avalanche/terrain/data-quality",
        "/api/v1/avalanche/map/layers",
    ]

    schema = app.openapi()
    av_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/avalanche") and "get" in ops
    ]
    assert len(av_get_paths) >= 25
    assert set(expected_routes).issubset(set(av_get_paths))
    for path in expected_routes:
        assert set(schema["paths"][path].keys()) == {"get"}

    # Empty DB honesty & zero fake raster URLs
    for path in expected_routes:
        concrete = path.replace("{province_id}", "tr_van")
        resp = client.get(concrete)
        assert resp.status_code == 200, f"{concrete} -> {resp.status_code}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"

    ml = client.get("/api/v1/avalanche/map/layers").json()
    assert ml["fake_raster_urls_emitted"] is False
    assert ml["official_avalanche_warning"] is False

    # Invalid bbox rejected with 422
    assert client.get("/api/v1/avalanche/terrain/tiles?bbox=bad").status_code == 422
    assert (
        client.get("/api/v1/avalanche/terrain/tiles?bbox=45,38,40,40").status_code
        == 422
    )

    # DB unavailable -> HTTP 503
    async def _broken_dep():
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    for path in expected_routes:
        concrete = path.replace("{province_id}", "tr_van")
        assert client.get(concrete).status_code == 503


def test_av1_migration_av0002_chain_and_sql_guardrails() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "av_0002_national_terrain.py"
    )
    mig_sql = mig_py.with_suffix(".sql")
    assert mig_py.exists() and mig_sql.exists()

    py_text = mig_py.read_text(encoding="utf-8")
    assert 'revision = "av_0002_national_terrain"' in py_text
    assert 'down_revision = "av_0001_foundation"' in py_text
    assert AVALANCHE_PHASE in {"AVALANCHE-1", "AVALANCHE-2", "AVALANCHE-3", "AVALANCHE-4", "AVALANCHE-5", "AVALANCHE-6", "AVALANCHE-7", "AVALANCHE-8"}
    assert len(AVALANCHE_SCHEMA_REVISION) <= 32

    sql_text = mig_sql.read_text(encoding="utf-8")
    non_comment_sql = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in sql_text
    assert "TO afet360_app;" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
    assert "chk_av_event_temporal_precision_parity" in sql_text
    assert "chk_av_event_polygon_support" in sql_text
    assert "chk_av_source_auth_terms_parity" in sql_text
    assert "TERRAIN_RESEARCH_CANDIDATE_ONLY" in sql_text
