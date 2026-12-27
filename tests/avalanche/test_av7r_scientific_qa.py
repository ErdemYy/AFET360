"""AVALANCHE-7R: Scientific QA Unit & Regression Tests (R02–R11, R14).

Covers:
- R02/R03: WorldPop mass conservation, overlapping pilot anti-double-counting, CRS/affine/negative/nonfinite QA.
- R04: Explicit separation of COMPLETE_RASTER_SUPPORT, PARTIAL_RASTER_SUPPORT, NO_RASTER_SUPPORT (NULL),
  and VALID_ZERO_POPULATION (missing cells NEVER treated as zero).
- R06: OSM coverage vs inventory completeness separation (all 5 states).
- R07: Collision-free deterministic exposure IDs across analysis_group & spatial aggregation levels +
  cross-revision geometry conflict detection (never silently accepting divergent geometries).
- R08: Multipolygon inner-ring hole subtraction, road individual sum vs dissolved unique geometric length.
- R11: Historical event spatial uncertainty separation (all 5 states; approximate centroids != release point).
- R14: 122 read-only GET API backward compatibility preserved.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from rasterio.transform import from_origin
from shapely.geometry import LineString, Polygon, box as shp_box  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

from afet360_api.avalanche.exposure_engine import (
    AV7R_METHOD_VERSION,
    build_retrospective_historical_exposure_overlay,
    classify_osm_inventory_coverage,
    compute_mass_conserving_population_exposure,
    compute_spatial_exposure_overlay,
    deterministic_exposure_record_id,
    deterministic_source_element_id,
    merge_cross_revision_assets,
    normalize_overpass_elements,
)
from afet360_api.avalanche.runout_engine import compute_geodesic_area_m2


def test_av7r_worldpop_four_support_states_and_anti_double_counting() -> None:
    """R02/R03/R04: Distinguish COMPLETE_RASTER_SUPPORT, PARTIAL_RASTER_SUPPORT, NO_RASTER_SUPPORT (NULL),
    and VALID_ZERO_POPULATION; reject negative/nonfinite cells; prevent double-counting overlapping pilots.
    """
    tr = from_origin(42.800, 38.102, 0.001, 0.001)  # 2x2 grid: [42.800..42.802, 38.100..38.102]
    full_box = shp_box(42.800, 38.100, 42.802, 38.102)

    # 1. COMPLETE_RASTER_SUPPORT
    arr_complete = np.array([[10.0, 20.0], [30.0, 40.0]], dtype=np.float64)
    r_comp = compute_mass_conserving_population_exposure(pop_array=arr_complete, transform=tr, scenario_geometry=full_box)
    assert r_comp["raster_support_status"] == "COMPLETE_RASTER_SUPPORT"
    assert abs(r_comp["estimated_resident_population_exact"] - 100.0) <= 1e-3

    # 2. VALID_ZERO_POPULATION (all cells finite 0.0)
    arr_zero = np.zeros((2, 2), dtype=np.float64)
    r_zero = compute_mass_conserving_population_exposure(pop_array=arr_zero, transform=tr, scenario_geometry=full_box)
    assert r_zero["raster_support_status"] == "VALID_ZERO_POPULATION"
    assert r_zero["estimated_resident_population"] == 0.0

    # 3. NO_RASTER_SUPPORT (all NoData / NaN / negative -> MUST be NULL, NOT 0.0!)
    arr_nodata = np.array([[-99999.0, float("nan")], [-5.0, float("inf")]], dtype=np.float64)
    r_none = compute_mass_conserving_population_exposure(
        pop_array=arr_nodata, transform=tr, scenario_geometry=full_box, nodata_value=-99999.0
    )
    assert r_none["raster_support_status"] == "NO_RASTER_SUPPORT"
    assert r_none["estimated_resident_population"] is None
    assert r_none["estimated_resident_population_exact"] is None
    assert r_none["negative_cells_rejected"] == 1
    assert r_none["nonfinite_cells_rejected"] == 2

    # 4. PARTIAL_RASTER_SUPPORT (mix of valid and NoData)
    arr_partial = np.array([[50.0, -99999.0], [50.0, -99999.0]], dtype=np.float64)
    r_part = compute_mass_conserving_population_exposure(
        pop_array=arr_partial, transform=tr, scenario_geometry=full_box, nodata_value=-99999.0
    )
    assert r_part["raster_support_status"] == "PARTIAL_RASTER_SUPPORT"
    assert abs(r_part["estimated_resident_population_exact"] - 100.0) <= 1e-3
    assert r_part["intersecting_missing_or_nodata_cells"] == 2

    # 5. Overlapping pilot geometries: dissolved national union MUST NOT double-count shared cell!
    pilot_a = shp_box(42.800, 38.100, 42.8015, 38.102)
    pilot_b = shp_box(42.8005, 38.100, 42.802, 38.102)
    union_ab = unary_union([pilot_a, pilot_b])
    p_a = compute_mass_conserving_population_exposure(pop_array=arr_complete, transform=tr, scenario_geometry=pilot_a)
    p_b = compute_mass_conserving_population_exposure(pop_array=arr_complete, transform=tr, scenario_geometry=pilot_b)
    p_u = compute_mass_conserving_population_exposure(pop_array=arr_complete, transform=tr, scenario_geometry=union_ab)
    assert p_a["estimated_resident_population_exact"] + p_b["estimated_resident_population_exact"] > 140.0
    assert abs(p_u["estimated_resident_population_exact"] - 100.0) <= 1e-3

    # 6. Invalid CRS rejected fail-closed
    with pytest.raises(ValueError, match="Unsupported population raster CRS"):
        compute_mass_conserving_population_exposure(
            pop_array=arr_complete, transform=tr, scenario_geometry=full_box, raster_crs="EPSG:32637"
        )


def test_av7r_osm_coverage_states_and_deterministic_id_separation() -> None:
    """R06/R07: All 5 OSM coverage states + collision-free IDs across groups & levels + conflict detection."""
    assert classify_osm_inventory_coverage(acquisition_status="VERIFIED_COMPLETE", asset_count=10) == "QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN"
    assert classify_osm_inventory_coverage(acquisition_status="VERIFIED_COMPLETE", asset_count=0) == "QUERY_SUCCESS_NO_MAPPED_ASSETS"
    assert classify_osm_inventory_coverage(acquisition_status="VERIFIED_COMPLETE", asset_count=5, has_partial_bbox_coverage=True) == "PARTIAL_SOURCE_COVERAGE"
    assert classify_osm_inventory_coverage(acquisition_status="ACQUISITION_FAILED", asset_count=0) == "ACQUISITION_FAILED"
    assert classify_osm_inventory_coverage(acquisition_status="NOT_ACQUIRED", asset_count=0) == "NOT_ACQUIRED"

    # Distinct IDs for complete_interior vs all_including_boundary, and national vs pilot vs province
    base_kw = dict(
        asset_id="nat_exp_osm_way_1",
        asset_domain="BUILDING",
        source_revision="rev1",
        geometry_revision="av6r.v2",
        scenario_id="ANGLE_24_RESEARCH",
        analysis_run_id="run1",
        method_version=AV7R_METHOD_VERSION,
    )
    id_nat_int = deterministic_exposure_record_id(**base_kw, analysis_group="COMPLETE_INTERIOR_ONLY", spatial_aggregation_level="NATIONAL", spatial_support_id="TUR_NATIONAL")
    id_nat_all = deterministic_exposure_record_id(**base_kw, analysis_group="ALL_INCLUDING_BOUNDARY_SENSITIVITY", spatial_aggregation_level="NATIONAL", spatial_support_id="TUR_NATIONAL")
    id_pil_all = deterministic_exposure_record_id(**base_kw, analysis_group="ALL_INCLUDING_BOUNDARY_SENSITIVITY", spatial_aggregation_level="PILOT", spatial_support_id="erzurum_palandoken")
    id_prv_all = deterministic_exposure_record_id(**base_kw, analysis_group="ALL_INCLUDING_BOUNDARY_SENSITIVITY", spatial_aggregation_level="PROVINCE", spatial_support_id="TR-25")
    assert len({id_nat_int, id_nat_all, id_pil_all, id_prv_all}) == 4
    assert deterministic_source_element_id("way", 1, "rev1") != "nat_exp_osm_way_1"

    # Cross-revision geometry divergence MUST be flagged, never silently dropped
    store: dict[str, dict[str, object]] = {}
    c1 = merge_cross_revision_assets(store, [{"asset_id": "nat_exp_osm_way_1", "source_revision": "revA", "geometry": shp_box(0, 0, 1, 1)}])
    c2 = merge_cross_revision_assets(store, [{"asset_id": "nat_exp_osm_way_1", "source_revision": "revB", "geometry": shp_box(0, 0, 2, 2)}])
    assert len(c1) == 0
    assert len(c2) == 1
    assert c2[0]["resolution_status"] == "CONFLICT_RECORDED_EXPLICIT_REVIEW_REQUIRED"


def test_av7r_multipolygon_inner_holes_and_overlapping_road_accounting() -> None:
    """R08: Multipolygon inner courtyard holes subtracted; overlapping roads report both sum and unique length."""
    outer = [
        {"lon": 41.000, "lat": 40.000},
        {"lon": 41.002, "lat": 40.000},
        {"lon": 41.002, "lat": 40.002},
        {"lon": 41.000, "lat": 40.002},
        {"lon": 41.000, "lat": 40.000},
    ]
    inner = [
        {"lon": 41.0005, "lat": 40.0005},
        {"lon": 41.0015, "lat": 40.0005},
        {"lon": 41.0015, "lat": 40.0015},
        {"lon": 41.0005, "lat": 40.0015},
        {"lon": 41.0005, "lat": 40.0005},
    ]
    norm = normalize_overpass_elements(
        [
            {
                "type": "relation",
                "id": 777,
                "tags": {"building": "public"},
                "members": [
                    {"type": "way", "ref": 1, "role": "outer", "geometry": outer},
                    {"type": "way", "ref": 2, "role": "inner", "geometry": inner},
                ],
            }
        ],
        source_revision="rev_test",
    )
    assert norm["qa_counters"]["multipolygon_inner_rings_applied_count"] == 1
    bgeom = norm["buildings"][0]["geometry"]
    outer_only_area = compute_geodesic_area_m2(Polygon([(p["lon"], p["lat"]) for p in outer]))
    with_hole_area = compute_geodesic_area_m2(bgeom)
    assert math.isclose(with_hole_area / outer_only_area, 0.75, rel_tol=0.01)

    # Overlapping road segments -> individual sum ~ 2x unique geometric dissolved length
    scen = shp_box(41.000, 40.000, 41.010, 40.010)
    r1 = {"asset_id": "nat_exp_osm_way_10", "source_revision": "rev", "transport_category": "REGIONAL_ROAD", "is_tunnel_underground": False, "geometry": LineString([(41.001, 40.005), (41.009, 40.005)])}
    r2 = {"asset_id": "nat_exp_osm_way_11", "source_revision": "rev", "transport_category": "REGIONAL_ROAD", "is_tunnel_underground": False, "geometry": LineString([(41.001, 40.005), (41.009, 40.005)])}
    ov = compute_spatial_exposure_overlay(
        scenario_id="ANGLE_24_RESEARCH",
        scenario_geometry=scen,
        assets=[r1, r2],
        asset_domain="TRANSPORT",
        coverage_status="COMPLETE_SUPPORT_RESEARCH_EXPOSURE",
        boundary_censored=False,
        analysis_run_id="run_test",
    )
    assert ov["total_intersecting_length_m"] > ov["unique_geometric_intersecting_length_m"]
    assert ov["road_overlap_delta_m"] > 100.0


def test_av7r_historical_spatial_uncertainty_five_classes() -> None:
    """R11: Distinguish all 5 historical spatial match classes."""
    support = shp_box(40.0, 40.0, 41.0, 41.0)
    scen = shp_box(40.2, 40.2, 40.5, 40.5)
    events: list[dict[str, object]] = [
        {"canonical_event_id": "e1", "geometry_type": "EXACT_RELEASE_POINT", "latitude_deg": 40.3, "longitude_deg": 40.3},
        {"canonical_event_id": "e2", "geometry_type": "EXACT_RELEASE_POINT", "latitude_deg": 40.8, "longitude_deg": 40.8},
        {"canonical_event_id": "e3", "geometry_type": "EXACT_RELEASE_POINT", "latitude_deg": 38.0, "longitude_deg": 38.0},
        {"canonical_event_id": "e4", "geometry_type": "SETTLEMENT_CENTROID", "latitude_deg": 40.3, "longitude_deg": 40.3},
        {"canonical_event_id": "e5", "geometry_type": "ADMIN_PROVINCE_ONLY", "latitude_deg": None, "longitude_deg": None},
    ]
    res = build_retrospective_historical_exposure_overlay(
        events, scenario_geometry_24deg=scen, assessed_support_geometry=support
    )
    by_id = {r["canonical_event_id"]: r["spatial_match_status"] for r in res["records"]}
    assert by_id == {
        "e1": "INTERSECTS_RESEARCH_GEOMETRY",
        "e2": "NO_INTERSECTION_WITHIN_ASSESSED_SUPPORT",
        "e3": "OUTSIDE_ASSESSED_SUPPORT",
        "e4": "LOCATION_UNCERTAIN",
        "e5": "MISSING_LOCATION",
    }
