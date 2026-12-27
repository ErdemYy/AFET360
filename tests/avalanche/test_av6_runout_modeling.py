"""AVALANCHE-6: Runout Modeling, Topographic Routing, Alpha-Beta, Migration av_0007 & 107-Route API Tests.

All synthetic DEM arrays in this file are strictly analytical unit-test fixtures and NEVER reported
as real Turkiye avalanche terrain or empirical validation.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
from rasterio.transform import from_origin
from shapely.geometry import box as shp_box, mapping  # type: ignore[import-untyped]
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.runout_engine import (
    AV6_LITERATURE_REGISTRY,
    AV6_METHOD_REGISTRY,
    AV6_METHOD_VERSION,
    AV6_SCENARIO_REGISTRY,
    IMMUTABLE_AV6_STATUS,
    aggregate_envelopes_no_double_counting,
    build_dynamic_solver_feasibility_assessment,
    compute_beta_point_and_alpha_beta_reference,
    evaluate_runout_validation_readiness,
    extract_scenario_runout_from_track,
    trace_dem_avalanche_track,
    validate_pra_starting_zone,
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


def test_av6_registries_and_immutable_statuses() -> None:
    assert AVALANCHE_PHASE == "AVALANCHE-6"
    assert AVALANCHE_SCHEMA_REVISION == "av_0007_runout_modeling"
    assert AVALANCHE_DOWN_REVISION == "av_0006_dynamic_triggers"
    assert AV6_METHOD_VERSION == "av6r.runout_modeling.v2"
    assert len(AV6_LITERATURE_REGISTRY) >= 8
    assert len(AV6_METHOD_REGISTRY) == 4
    assert len(AV6_SCENARIO_REGISTRY) == 4
    for key in (
        "forecast_active",
        "official_avalanche_warning",
        "operational_avalanche_forecast",
        "official_avalanche_hazard_zone",
        "validated_runout_prediction",
        "attribution_claim",
    ):
        assert IMMUTABLE_AV6_STATUS[key] is False
        assert IMMUTABLE_AVALANCHE_STATUS[key] is False


def test_av6_starting_zone_integrity_and_boundary_separation() -> None:
    poly = mapping(shp_box(42.80, 38.10, 42.81, 38.11))
    val_int = validate_pra_starting_zone(
        {"candidate_id": "c1", "tile_id": "N38E042", "geometry_geojson": poly, "touches_pilot_aoi_boundary": False}
    )
    assert val_int["starting_zone_eligibility"] == "COMPLETE_INTERIOR_PRA_ELIGIBLE"
    assert val_int["geometry_valid"] is True
    assert val_int["geodesic_area_m2"] > 0.0

    val_bnd = validate_pra_starting_zone(
        {"candidate_id": "c2", "tile_id": "N38E042", "geometry_geojson": poly, "touches_pilot_aoi_boundary": True}
    )
    assert val_bnd["starting_zone_eligibility"] == "BOUNDARY_CENSORED_SENSITIVITY_ONLY"


def test_av6_synthetic_topographic_profile_beta_point_scenarios_and_censoring() -> None:
    # Synthetic concave mountain slope: rows 0..10 drop at 35 deg, rows 10..29 drop at 6 deg (below 10 deg -> beta-point!)
    h, w = 35, 15
    dy_m = 30.0
    dx_m = 25.0
    dem = np.zeros((h, w), dtype=np.float64)
    z = 3000.0
    for r in range(h):
        if r > 0:
            dz = dy_m * math.tan(math.radians(35.0 if r <= 10 else 6.0))
            z -= dz
        # Slight channel toward center column 7 so flow stays centered
        for c in range(w):
            dem[r, c] = z + abs(c - 7) * 5.0

    tr = from_origin(42.80, 38.20, 0.0002777778, 0.0002777778)
    trk = trace_dem_avalanche_track(dem, 1, 7, transform=tr, dx_m=dx_m, dy_m=dy_m, min_alpha_deg=18.0)
    assert trk["geometry_valid"] is True
    assert trk["termination_status"] == "TRAVEL_ANGLE_THRESHOLD_REACHED"
    assert trk["boundary_censored"] is False
    assert trk["track_length_m"] > 300.0

    # Beta point MUST be found near the 35 deg -> 6 deg transition (row ~11)
    beta = compute_beta_point_and_alpha_beta_reference(trk["profile"])
    assert beta["beta_point_found"] is True
    assert beta["calibration_status"] == "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE"
    assert beta["beta_angle_deg"] is not None and 25.0 < beta["beta_angle_deg"] < 36.0

    # 4 scenarios must produce monotonic runout length (alpha 28 <= 24 <= 20 <= 18)
    lengths = []
    for scen in AV6_SCENARIO_REGISTRY:
        env = extract_scenario_runout_from_track(trk, scen, dem_m=dem, transform=tr, dx_m=dx_m, dy_m=dy_m)
        assert env["geometry_valid"] is True
        assert env["calibration_status"] == "UNCALIBRATED_RESEARCH_SCENARIO"
        lengths.append(env["runout_length_m"])
    assert lengths[0] <= lengths[1] <= lengths[2] <= lengths[3]

    # Missing DEM at start -> INSUFFICIENT_TERRAIN_SUPPORT
    dem_nan = dem.copy()
    dem_nan[1, 7] = np.nan
    trk_nan = trace_dem_avalanche_track(dem_nan, 1, 7, transform=tr, dx_m=dx_m, dy_m=dy_m)
    assert trk_nan["termination_status"] == "INSUFFICIENT_TERRAIN_SUPPORT"

    # Steep ramp hitting bottom edge -> BOUNDARY_CENSORED
    dem_steep = np.zeros((10, 10), dtype=np.float64)
    for r in range(10):
        for c in range(10):
            dem_steep[r, c] = 3000.0 - r * 30.0 + abs(c - 5) * 5.0
    trk_edge = trace_dem_avalanche_track(dem_steep, 1, 5, transform=tr, dx_m=dx_m, dy_m=dy_m, min_alpha_deg=18.0)
    assert trk_edge["termination_status"] == "BOUNDARY_CENSORED"
    assert trk_edge["boundary_censored"] is True


def test_av6_no_double_counting_dynamic_solver_and_validation_honesty() -> None:
    g1 = mapping(shp_box(42.80, 38.10, 42.82, 38.12))
    g2 = mapping(shp_box(42.81, 38.10, 42.83, 38.12))  # 50% overlap!
    agg = aggregate_envelopes_no_double_counting([g1, g2])
    assert agg["double_counting_prevented"] is True
    assert agg["dissolved_union_area_km2"] < agg["raw_sum_area_km2"]
    assert agg["overlap_removed_area_km2"] > 0.0

    dyn = build_dynamic_solver_feasibility_assessment()
    assert dyn["solver_status"] == "DYNAMIC_SOLVER_NOT_RUN"
    assert dyn["production_dependencies_modified"] is False
    assert all(v is None for v in dyn["fabricated_dynamic_outputs"].values())

    val = evaluate_runout_validation_readiness([{"canonical_event_id": "e1", "geometry_type": "SETTLEMENT_CENTROID"}])
    assert val["validation_status"] == "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS"
    assert val["iou_computed"] is False
    assert val["model_calibrated"] is False
    assert val["historical_hindcast_claimed"] is False


def test_av6_107_read_only_api_endpoints_and_migration_av0007_parity() -> None:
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
    assert len(av_get_paths) == 107
    for p in av_get_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/avalanche/runout/overview",
        "/api/v1/avalanche/runout/methods",
        "/api/v1/avalanche/runout/scenarios",
        "/api/v1/avalanche/runout/tracks",
        "/api/v1/avalanche/runout/envelopes",
        "/api/v1/avalanche/runout/terrain-profiles",
        "/api/v1/avalanche/runout/pilot-summaries",
        "/api/v1/avalanche/runout/provincial-summaries",
        "/api/v1/avalanche/runout/boundary-censoring",
        "/api/v1/avalanche/runout/dynamic-solver-readiness",
        "/api/v1/avalanche/runout/validation-readiness",
        "/api/v1/avalanche/runout/data-quality",
        "/api/v1/avalanche/runout/map-layers",
        "/api/v1/avalanche/runout/artifacts",
    ):
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    # Bounded bbox validation -> 422 on oversized bbox
    assert client.get("/api/v1/avalanche/runout/tracks?bbox=0,0,50,50").status_code == 422

    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/runout/overview").status_code == 503

    # Verify av_0007 SQL has 0 BYTEA and grants SELECT-only to afet360_app
    sql_path = Path(__file__).resolve().parents[2] / "infrastructure" / "alembic" / "versions" / "av_0007_runout_modeling.sql"
    sql_txt = sql_path.read_text(encoding="utf-8")
    sql_non_comment = "\n".join(
        line for line in sql_txt.splitlines() if not line.strip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert "GRANT SELECT ON" in sql_txt
    assert "TO afet360_app;" in sql_txt
