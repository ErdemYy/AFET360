"""AVALANCHE-4: Physically Informed PRA & Static Susceptibility Engine, Numerical Validation,
Migration av_0005 & 73-Route Read-Only API Tests.

All synthetic terrain/input arrays in this file are strictly unit-test fixtures and NEVER reported as
real observations or Turkiye avalanche accuracy.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr, ValidationError
import pytest
from rasterio.transform import from_origin
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.pra_engine import (
    PRA_LITERATURE_REGISTRY,
    PRA_METHOD_VERSION,
    PRA_SCENARIO_REGISTRY,
    SLOPE_PARAMETER_SETS,
    SlopeFuzzyParams,
    classify_static_susceptibility_score,
    combine_fuzzy_memberships,
    compute_curvature_fuzzy_membership,
    compute_forest_attenuation_membership,
    compute_relief_fuzzy_membership,
    compute_slope_binary_and_fuzzy,
    compute_snow_climate_envelope_membership,
    compute_terrain_openness,
    compute_vrm_3d_normals,
    compute_vrm_fuzzy_membership,
    compute_winstral_sx,
    evaluate_empirical_validation_readiness,
    extract_pra_candidate_polygons,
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


def test_av4_registries_and_immutable_statuses() -> None:
    assert PRA_METHOD_VERSION == "av4r.pra_susceptibility.v2"
    assert len(PRA_LITERATURE_REGISTRY) >= 7
    assert {s.scenario_code for s in PRA_SCENARIO_REGISTRY} == {"A", "B", "C", "D", "E"}
    assert set(SLOPE_PARAMETER_SETS.keys()) == {"BROAD", "STANDARD", "CORE"}
    assert IMMUTABLE_AVALANCHE_STATUS["pra_is_research_candidate_only"] is True
    assert IMMUTABLE_AVALANCHE_STATUS["static_susceptibility_is_not_event_probability"] is True
    assert IMMUTABLE_AVALANCHE_STATUS["is_calibrated_probability"] is False
    assert IMMUTABLE_AVALANCHE_STATUS["official_avalanche_warning"] is False


def test_av4_vrm_flat_smooth_rough_nodata_and_boundary_pixels() -> None:
    # 1. Flat terrain: slope=0, aspect=NaN -> interior VRM = 0.0, border = NaN (never zero-filled)
    sl_flat = np.zeros((7, 7), dtype=np.float64)
    asp_flat = np.full((7, 7), np.nan, dtype=np.float64)
    vrm_flat = compute_vrm_3d_normals(sl_flat, asp_flat, window_size=3)
    assert np.isnan(vrm_flat[0, 0])
    assert np.allclose(vrm_flat[1:-1, 1:-1], 0.0, atol=1e-12)

    # 2. Smooth uniform tilted plane: slope=35 deg, aspect=180 deg -> interior VRM = 0.0
    sl_plane = np.full((7, 7), 35.0, dtype=np.float64)
    asp_plane = np.full((7, 7), 180.0, dtype=np.float64)
    vrm_plane = compute_vrm_3d_normals(sl_plane, asp_plane, window_size=3)
    assert np.allclose(vrm_plane[1:-1, 1:-1], 0.0, atol=1e-12)

    # 3. Rough checkerboard aspects (45 deg slope alternating N/S/E/W) -> high VRM > 0.25
    sl_rough = np.full((7, 7), 45.0, dtype=np.float64)
    asp_rough = np.zeros((7, 7), dtype=np.float64)
    for r in range(7):
        for c in range(7):
            asp_rough[r, c] = ((r * 3 + c) % 4) * 90.0
    vrm_rough = compute_vrm_3d_normals(sl_rough, asp_rough, window_size=3)
    assert float(np.nanmean(vrm_rough[1:-1, 1:-1])) > 0.25

    # 4. Nodata gap propagates NaN to affected 3x3 neighborhood
    sl_gap = sl_plane.copy()
    sl_gap[3, 3] = np.nan
    vrm_gap = compute_vrm_3d_normals(sl_gap, asp_plane, window_size=3)
    assert np.all(np.isnan(vrm_gap[2:5, 2:5]))


def test_av4_openness_and_winstral_sx_convex_concave() -> None:
    # Synthetic bowl (concave) vs dome (convex) on 30m grid
    yy, xx = np.mgrid[-15:16, -15:16].astype(np.float64)
    r2 = (xx * 30.0) ** 2 + (yy * 30.0) ** 2
    dem_bowl = 2000.0 + 0.0005 * r2  # center is concave valley
    dem_dome = 2500.0 - 0.0005 * r2  # center is convex peak

    open_bowl = compute_terrain_openness(dem_bowl, 30.0, 30.0, radius_px=3)
    open_dome = compute_terrain_openness(dem_dome, 30.0, 30.0, radius_px=3)
    # Convex peak has higher positive openness (>90 deg) than concave bowl (<90 deg)
    assert float(open_dome[15, 15]) > 90.0
    assert float(open_bowl[15, 15]) < 90.0

    # Winstral Sx: sheltered valley center (bowl) has positive Sx; exposed peak (dome) has negative Sx
    sx_bowl = compute_winstral_sx(dem_bowl, 30.0, 30.0, wind_azimuth_deg=270.0, max_search_dist_m=150.0)
    sx_dome = compute_winstral_sx(dem_dome, 30.0, 30.0, wind_azimuth_deg=270.0, max_search_dist_m=150.0)
    assert sx_bowl["status"] == "STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY"
    assert sx_bowl["is_current_wind_loading"] is False
    assert float(sx_bowl["sx_deg"][15, 15]) > 0.0
    assert float(sx_dome["sx_deg"][15, 15]) < 0.0


def test_av4_slope_fuzzy_membership_and_invalid_parameters() -> None:
    sl = np.array([0.0, 25.0, 27.5, 35.0, 52.5, 60.0, 75.0, np.nan], dtype=np.float64)
    res = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["STANDARD"])
    assert res["binary_mask"].tolist() == [False, False, False, True, True, False, False, False]
    assert res["fuzzy_membership"][0] == pytest.approx(0.0)
    assert res["fuzzy_membership"][1] == pytest.approx(0.0)
    assert res["fuzzy_membership"][2] == pytest.approx(0.5)
    assert res["fuzzy_membership"][3] == pytest.approx(1.0)
    assert res["fuzzy_membership"][4] == pytest.approx(0.5)
    assert res["fuzzy_membership"][5] == pytest.approx(0.0)
    assert np.isnan(res["fuzzy_membership"][7])

    # Invalid fuzzy slope parameter ordering MUST raise ValidationError
    with pytest.raises(ValidationError, match="Invalid fuzzy slope parameters"):
        SlopeFuzzyParams(
            param_set_id="bad",
            label="STANDARD",
            binary_min_deg=28.0,
            binary_max_deg=55.0,
            fuzzy_low_zero_deg=35.0,
            fuzzy_low_full_deg=30.0,
            fuzzy_high_full_deg=45.0,
            fuzzy_high_zero_deg=60.0,
        )


def test_av4_missing_forest_and_missing_climate_no_silent_weight_redistribution() -> None:
    # Missing forest (valid_lc=0.0) and missing snow climate (NaN) MUST yield NaN in combined score!
    slope_mu = np.array([[1.0, 1.0], [1.0, 1.0]], dtype=np.float64)
    vrm_mu = compute_vrm_fuzzy_membership(np.full((2, 2), 0.002))
    curv_mu = compute_curvature_fuzzy_membership(np.zeros((2, 2)), np.zeros((2, 2)))
    rel_mu = compute_relief_fuzzy_membership(np.full((2, 2), 80.0))
    forest_mu = compute_forest_attenuation_membership(
        np.array([[0.0, 1.0], [0.0, 0.5]]),
        np.array([[1.0, 1.0], [0.0, 1.0]]),  # [1,0] has missing WorldCover!
        attenuation_alpha=0.60,
    )
    snow_mu = compute_snow_climate_envelope_membership(
        np.array([[50.0, 50.0], [50.0, np.nan]])  # [1,1] has missing snow climate!
    )

    assert forest_mu[0, 1] == pytest.approx(0.40)  # dense tree cover attenuated, NOT hard-masked to 0
    assert np.isnan(forest_mu[1, 0])
    assert np.isnan(snow_mu[1, 1])

    comb = combine_fuzzy_memberships(
        {
            "slope": slope_mu,
            "vrm": vrm_mu,
            "curvature": curv_mu,
            "relief": rel_mu,
            "forest": forest_mu,
            "snow_climate": snow_mu,
        },
        PRA_SCENARIO_REGISTRY[4].weights,
        rule="WEIGHTED_LINEAR_SUM",
    )
    assert np.isfinite(comb["score"][0, 0])
    assert np.isfinite(comb["score"][0, 1])
    assert np.isnan(comb["score"][1, 0])  # missing forest -> UNASSESSED, no weight redistribution!
    assert np.isnan(comb["score"][1, 1])  # missing climate -> UNASSESSED, no weight redistribution!

    # Missing required input key MUST raise ValueError
    with pytest.raises(ValueError, match="Missing required membership layers"):
        combine_fuzzy_memberships({"slope": slope_mu}, PRA_SCENARIO_REGISTRY[4].weights)

    cls = classify_static_susceptibility_score(comb["score"])
    assert cls["class_pixel_counts"]["UNASSESSED"] == 2
    assert cls["is_eaws_danger_scale"] is False
    assert cls["is_event_probability"] is False


def test_av4_polygonization_deterministic_cross_tile_and_surface_vs_planimetric() -> None:
    mask = np.zeros((10, 10), dtype=bool)
    mask[0:4, 0:4] = True  # 16 pixels touching boundary -> touches_tile_boundary=True
    mask[6:9, 6:9] = True  # 9 pixels interior -> touches_tile_boundary=False
    score = np.full((10, 10), 0.75, dtype=np.float64)
    slope = np.full((10, 10), 45.0, dtype=np.float64)  # cos(45)=0.7071 -> surface ~ 1.4142 * planimetric
    elev = np.full((10, 10), 2500.0, dtype=np.float64)
    tr = from_origin(42.0, 39.0, 0.0002777778, 0.0002777778)

    c1 = extract_pra_candidate_polygons(
        mask,
        score,
        slope,
        elev,
        transform=tr,
        pixel_area_m2=900.0,
        tile_id="N38E042",
        scenario_id="FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO",
        connectivity=8,
        min_patch_area_m2=5000.0,
    )
    c2 = extract_pra_candidate_polygons(
        mask,
        score,
        slope,
        elev,
        transform=tr,
        pixel_area_m2=900.0,
        tile_id="N38E042",
        scenario_id="FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO",
        connectivity=8,
        min_patch_area_m2=5000.0,
    )
    assert len(c1) == 2
    assert [x["candidate_id"] for x in c1] == [x["candidate_id"] for x in c2]
    assert c1[0]["touches_tile_boundary"] is True
    assert c1[1]["touches_tile_boundary"] is False
    assert c1[0]["surface_area_m2"] > c1[0]["planimetric_area_m2"] * 1.40
    assert c1[0]["record_type"] == "POTENTIAL_RELEASE_AREA_CANDIDATE"
    assert c1[0]["is_historical_release_polygon"] is False


def test_av4_empirical_validation_gate_suppresses_roc_auc_without_release_polygons() -> None:
    ev = [
        {"event_id": "e1", "geometry_type": "SETTLEMENT_CENTROID"},
        {"event_id": "e2", "geometry_type": "ADMIN_PROVINCE_ONLY"},
    ]
    res = evaluate_empirical_validation_readiness(ev)
    assert res["validation_status"] == "RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE"
    assert res["verified_release_polygon_count"] == 0
    assert res["roc_auc"] is None
    assert res["accuracy"] is None
    assert res["f1_score"] is None
    assert res["settlement_coordinates_used_as_release_labels"] is False


def test_av4_73_read_only_api_endpoints_and_migration_av0005_parity() -> None:
    settings = Settings(
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)
    schema = app.openapi()
    av_get_paths = sorted(
        p for p, ops in schema["paths"].items() if p.startswith("/api/v1/avalanche") and "get" in ops
    )
    assert len(av_get_paths) >= 73
    for p in av_get_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/avalanche/susceptibility/overview",
        "/api/v1/avalanche/susceptibility/methods",
        "/api/v1/avalanche/susceptibility/parameters",
        "/api/v1/avalanche/susceptibility/scenarios",
        "/api/v1/avalanche/susceptibility/coverage",
        "/api/v1/avalanche/susceptibility/provinces",
        "/api/v1/avalanche/susceptibility/domains",
        "/api/v1/avalanche/susceptibility/terrain-features",
        "/api/v1/avalanche/susceptibility/release-candidates",
        "/api/v1/avalanche/susceptibility/sensitivity",
        "/api/v1/avalanche/susceptibility/validation",
        "/api/v1/avalanche/susceptibility/artifacts",
        "/api/v1/avalanche/susceptibility/data-quality",
    ):
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    assert client.get("/api/v1/avalanche/susceptibility/release-candidates/nonexistent").status_code == 404
    assert client.get("/api/v1/avalanche/susceptibility/release-candidates/nonexistent/geometry").status_code == 404

    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/susceptibility/overview").status_code == 503

    # Migration av_0005 parity & security checks
    repo_root = Path(__file__).resolve().parents[2]
    mig_py = repo_root / "infrastructure/alembic/versions/av_0005_release_susceptibility.py"
    mig_sql = repo_root / "infrastructure/alembic/versions/av_0005_release_susceptibility.sql"
    assert mig_py.exists() and mig_sql.exists()
    py_text = mig_py.read_text(encoding="utf-8")
    sql_text = mig_sql.read_text(encoding="utf-8")
    assert 'revision = "av_0005_release_susceptibility"' in py_text
    assert 'down_revision = "av_0004_snow_observations"' in py_text
    assert AVALANCHE_PHASE in {"AVALANCHE-4", "AVALANCHE-5", "AVALANCHE-6", "AVALANCHE-7", "AVALANCHE-8"}
    assert len(AVALANCHE_SCHEMA_REVISION) <= 32
    sql_non_comment = "\n".join(
        line for line in sql_text.splitlines() if not line.strip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert "GRANT SELECT ON" in sql_text
    assert "TO afet360_app;" in sql_text
