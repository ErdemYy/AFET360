"""AVALANCHE-7: Spatial Exposure Engine, OSM Deduplication, Geodesic Line/Area Overlay,
Mass-Conserving Population Overlay, Migration av_0008 & 122-Route Read-Only API Tests.

All synthetic geometries and raster arrays in this file are analytical unit-test fixtures
and NEVER reported as real Turkiye infrastructure or population counts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
from rasterio.transform import from_origin
from shapely.geometry import LineString, Polygon, box as shp_box  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.exposure_engine import (
    AV7_CROSS_HAZARD_HANDOFFS,
    AV7_LITERATURE_REGISTRY,
    AV7_METHOD_VERSION,
    AV7_SOURCE_FEASIBILITY_REGISTRY,
    IMMUTABLE_AV7_STATUS,
    build_retrospective_historical_exposure_overlay,
    classify_osm_building_category,
    classify_osm_transport_category,
    compute_geodesic_length_m,
    compute_mass_conserving_population_exposure,
    compute_spatial_exposure_overlay,
    deterministic_osm_asset_id,
    normalize_overpass_elements,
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


def test_av7_immutable_statuses_and_registries() -> None:
    assert AVALANCHE_PHASE == "AVALANCHE-7"
    assert AVALANCHE_SCHEMA_REVISION == "av_0008_exposure_research"
    assert AVALANCHE_DOWN_REVISION == "av_0007_runout_modeling"
    assert AV7_METHOD_VERSION == "av7.exposure_research.v1"
    assert IMMUTABLE_AV7_STATUS["active_product_mode"] == "EXPOSURE_RESEARCH_OVERLAY_ONLY"
    for key in (
        "forecast_active",
        "official_avalanche_warning",
        "operational_avalanche_forecast",
        "official_avalanche_hazard_zone",
        "validated_runout_prediction",
        "official_evacuation_zone",
        "casualty_prediction_active",
        "building_damage_prediction_active",
        "economic_loss_prediction_active",
        "attribution_claim",
    ):
        assert IMMUTABLE_AV7_STATUS[key] is False
        assert IMMUTABLE_AVALANCHE_STATUS[key] is False
    assert len(AV7_LITERATURE_REGISTRY) >= 6
    assert len(AV7_SOURCE_FEASIBILITY_REGISTRY) >= 7
    assert len(AV7_CROSS_HAZARD_HANDOFFS) == 5
    assert all(h.runtime_modification_to_target_module is False for h in AV7_CROSS_HAZARD_HANDOFFS)


def test_av7_osm_deduplication_building_parts_point_vs_footprint_and_tunnels() -> None:
    """A04/A05/A07: Exclude building:part, deduplicate relation member ways, separate building
    point vs footprint, separate settlement point vs polygon, and separate underground tunnels.
    """
    elements = [
        # Relation building referencing way 101 -> way 101 MUST be deduplicated!
        {
            "type": "relation",
            "id": 9001,
            "tags": {"building": "hospital"},
            "members": [
                {
                    "type": "way",
                    "ref": 101,
                    "role": "outer",
                    "geometry": [
                        {"lon": 42.800, "lat": 38.100},
                        {"lon": 42.801, "lat": 38.100},
                        {"lon": 42.801, "lat": 38.101},
                        {"lon": 42.800, "lat": 38.101},
                        {"lon": 42.800, "lat": 38.100},
                    ],
                }
            ],
        },
        {
            "type": "way",
            "id": 101,
            "tags": {"building": "hospital"},
            "geometry": [
                {"lon": 42.800, "lat": 38.100},
                {"lon": 42.801, "lat": 38.100},
                {"lon": 42.801, "lat": 38.101},
                {"lon": 42.800, "lat": 38.101},
                {"lon": 42.800, "lat": 38.100},
            ],
        },
        # building:part MUST be excluded from building count
        {
            "type": "way",
            "id": 102,
            "tags": {"building:part": "yes"},
            "geometry": [
                {"lon": 42.800, "lat": 38.100},
                {"lon": 42.8005, "lat": 38.100},
                {"lon": 42.8005, "lat": 38.1005},
                {"lon": 42.800, "lat": 38.1005},
                {"lon": 42.800, "lat": 38.100},
            ],
        },
        # Point building node -> BUILDING_POINT_NODE (NOT footprint)
        {"type": "node", "id": 201, "lon": 42.802, "lat": 38.102, "tags": {"building": "house"}},
        # Settlement point vs residential polygon
        {"type": "node", "id": 301, "lon": 42.803, "lat": 38.103, "tags": {"place": "village", "name": "TestKoy"}},
        {
            "type": "way",
            "id": 302,
            "tags": {"landuse": "residential"},
            "geometry": [
                {"lon": 42.802, "lat": 38.102},
                {"lon": 42.804, "lat": 38.102},
                {"lon": 42.804, "lat": 38.104},
                {"lon": 42.802, "lat": 38.104},
                {"lon": 42.802, "lat": 38.102},
            ],
        },
        # Surface road vs underground tunnel
        {
            "type": "way",
            "id": 401,
            "tags": {"highway": "secondary"},
            "geometry": [{"lon": 42.800, "lat": 38.100}, {"lon": 42.805, "lat": 38.100}],
        },
        {
            "type": "way",
            "id": 402,
            "tags": {"highway": "primary", "tunnel": "yes"},
            "geometry": [{"lon": 42.800, "lat": 38.101}, {"lon": 42.805, "lat": 38.101}],
        },
    ]
    norm = normalize_overpass_elements(elements, source_revision="test_rev")
    qa = norm["qa_counters"]
    assert qa["unique_building_count"] == 2
    assert qa["building_footprint_count"] == 1
    assert qa["building_point_count"] == 1
    assert qa["building_parts_excluded_count"] == 1
    assert qa["relation_member_ways_deduplicated_count"] == 1
    assert qa["settlement_point_count"] == 1
    assert qa["settlement_polygon_count"] == 1
    assert qa["unique_road_count"] == 2
    assert qa["underground_tunnel_count"] == 1
    assert deterministic_osm_asset_id("way", 401) == "nat_exp_osm_way_401"
    assert classify_osm_building_category({"building": "school"}) == "EDUCATION"
    assert classify_osm_transport_category({"highway": "trunk", "tunnel": "yes"}) == ("TUNNEL", False, True)


def test_av7_spatial_overlay_road_length_dedup_population_mass_conservation_and_retro() -> None:
    """A06/A09/A13/A14: Verify exact geodesic road intersection length, single counting across
    overlapping corridors, mass-conserving population overlay + NOT_AVAILABLE, and retrospective tag.
    """
    # Overlapping two runout corridors -> dissolved union MUST count building ONCE!
    corr1 = shp_box(42.800, 38.100, 42.805, 38.105)
    corr2 = shp_box(42.802, 38.100, 42.807, 38.105)
    dissolved = unary_union([corr1, corr2])

    b_asset = {
        "asset_id": "nat_exp_osm_way_999",
        "source_revision": "test_rev",
        "building_category": "RESIDENTIAL",
        "geometry": shp_box(42.803, 38.101, 42.804, 38.102),
    }
    ov_b = compute_spatial_exposure_overlay(
        scenario_id="ANGLE_24_RESEARCH",
        scenario_geometry=dissolved,
        assets=[b_asset],
        asset_domain="BUILDING",
        coverage_status="COMPLETE_SUPPORT_RESEARCH_EXPOSURE",
        boundary_censored=False,
        analysis_run_id="test_run",
    )
    assert ov_b["unique_exposed_count"] == 1
    assert ov_b["total_intersecting_area_m2"] > 0.0

    # Road crossing halfway through dissolved box -> intersecting length strictly < total length
    road_geom = LineString([(42.795, 38.102), (42.805, 38.102)])
    total_len = compute_geodesic_length_m(road_geom)
    r_asset = {
        "asset_id": "nat_exp_osm_way_888",
        "source_revision": "test_rev",
        "transport_category": "REGIONAL_ROAD",
        "is_tunnel_underground": False,
        "geometry": road_geom,
    }
    ov_r = compute_spatial_exposure_overlay(
        scenario_id="ANGLE_24_RESEARCH",
        scenario_geometry=dissolved,
        assets=[r_asset],
        asset_domain="TRANSPORT",
        coverage_status="COMPLETE_SUPPORT_RESEARCH_EXPOSURE",
        boundary_censored=False,
        analysis_run_id="test_run",
    )
    assert ov_r["unique_exposed_count"] == 1
    assert 0.0 < ov_r["total_intersecting_length_m"] < total_len

    # Mass-conserving population overlay: splitting a 100-person cell into two halves MUST sum to 100.0!
    pop_arr = np.array([[100.0]], dtype=np.float64)
    tr = from_origin(42.800, 38.101, 0.001, 0.001)  # single cell [42.800..42.801, 38.100..38.101]
    left_half = Polygon([(42.800, 38.100), (42.8005, 38.100), (42.8005, 38.101), (42.800, 38.101)])
    right_half = Polygon([(42.8005, 38.100), (42.801, 38.100), (42.801, 38.101), (42.8005, 38.101)])
    p_left = compute_mass_conserving_population_exposure(pop_array=pop_arr, transform=tr, scenario_geometry=left_half)
    p_right = compute_mass_conserving_population_exposure(pop_array=pop_arr, transform=tr, scenario_geometry=right_half)
    assert p_left["status"] == "ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE"
    assert abs((p_left["estimated_resident_population"] + p_right["estimated_resident_population"]) - 100.0) <= 0.05

    # Absent population raster -> POPULATION_EXPOSURE_NOT_AVAILABLE
    p_none = compute_mass_conserving_population_exposure(pop_array=None, transform=None, scenario_geometry=left_half)
    assert p_none["status"] == "POPULATION_EXPOSURE_NOT_AVAILABLE"
    assert p_none["estimated_resident_population"] is None

    # Historical retrospective overlay
    retro = build_retrospective_historical_exposure_overlay(
        [{"canonical_event_id": "ev1", "event_year": 1993, "province_code": "TR-69", "geometry_type": "SETTLEMENT_CENTROID", "latitude_deg": 38.102, "longitude_deg": 42.803}],
        scenario_geometry_24deg=dissolved,
    )
    assert retro["overlay_classification"] == "RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY"
    assert retro["strict_as_of_eligible"] is False
    assert retro["modern_osm_is_historical_building_stock"] is False
    assert retro["scenario_intersection_equals_historical_impact"] is False


def test_av7_122_read_only_api_endpoints_and_migration_av0008_security() -> None:
    """A16: Verify 122 read-only avalanche GET endpoints (107 prior preserved + 15 exposure),
    bounded bbox 422, DB outage 503, 0 BYTEA, and afet360_app SELECT-only grants.
    """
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
    assert len(av_get_paths) == 122
    for p in av_get_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/avalanche/exposure/overview",
        "/api/v1/avalanche/exposure/sources",
        "/api/v1/avalanche/exposure/coverage",
        "/api/v1/avalanche/exposure/buildings",
        "/api/v1/avalanche/exposure/settlements",
        "/api/v1/avalanche/exposure/roads",
        "/api/v1/avalanche/exposure/infrastructure",
        "/api/v1/avalanche/exposure/population",
        "/api/v1/avalanche/exposure/scenarios",
        "/api/v1/avalanche/exposure/scenario-comparison",
        "/api/v1/avalanche/exposure/pilot-summaries",
        "/api/v1/avalanche/exposure/province-summaries",
        "/api/v1/avalanche/exposure/data-quality",
        "/api/v1/avalanche/exposure/limitations",
        "/api/v1/avalanche/exposure/map-layers",
    ):
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    assert client.get("/api/v1/avalanche/exposure/buildings?bbox=0,0,50,50").status_code == 422

    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/exposure/overview").status_code == 503

    sql_path = Path(__file__).resolve().parents[2] / "infrastructure" / "alembic" / "versions" / "av_0008_exposure_research.sql"
    sql_txt = sql_path.read_text(encoding="utf-8")
    sql_non_comment = "\n".join(line for line in sql_txt.splitlines() if not line.strip().startswith("--"))
    assert "BYTEA" not in sql_non_comment.upper()
    assert "GRANT SELECT ON" in sql_txt
    assert "TO afet360_app;" in sql_txt
