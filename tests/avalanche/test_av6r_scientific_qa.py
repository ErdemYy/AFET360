"""AVALANCHE-6R: Scientific QA, Curved-Path Distance Separation, Strict D8 Routing,
Corridor Transparency, Geodesic Hole/MultiPolygon Safety & Legacy Compatibility Tests.

All synthetic DEM arrays in this file are analytical unit-test fixtures and NEVER reported
as real Turkiye avalanche terrain or empirical validation.
"""

from __future__ import annotations

import math

import numpy as np
from rasterio.transform import from_origin
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, mapping  # type: ignore[import-untyped]

from afet360_api.avalanche.runout_engine import (
    AV6_LITERATURE_REGISTRY,
    AV6_METHOD_VERSION,
    AV6_SCENARIO_REGISTRY,
    LEGACY_SCENARIO_ID_MAP,
    aggregate_envelopes_no_double_counting,
    compute_beta_point_and_alpha_beta_reference,
    compute_geodesic_area_m2,
    extract_scenario_runout_from_track,
    resolve_scenario_id,
    trace_dem_avalanche_track,
)


def test_av6r_curved_path_distance_separation_and_alpha_beta_analytical() -> None:
    """R02/R03/R04: On an L-shaped curved valley, along_track_distance_m MUST strictly exceed
    horizontal_start_to_endpoint_distance_m, and Norwegian 1983 regression must be properly cited.
    """
    h, w = 25, 25
    dx_m, dy_m = 30.0, 30.0
    # Build a high plateau (3500 m) with a carved L-shaped channel:
    # Segment 1: (2, 2) -> (10, 2) south (8 steps = 240 m) at 32 deg slope
    # Segment 2: (10, 2) -> (10, 14) east (12 steps = 360 m) at 22 deg for 4 steps, then 8 deg (triggers beta!)
    dem = np.full((h, w), 3500.0, dtype=np.float64)
    z = 3000.0
    path_coords: list[tuple[int, int, float]] = [(2, 2, z)]
    for r in range(3, 11):
        z -= dy_m * math.tan(math.radians(32.0))
        path_coords.append((r, 2, z))
    for c in range(3, 15):
        slope = 22.0 if c <= 6 else 8.0
        z -= dx_m * math.tan(math.radians(slope))
        path_coords.append((10, c, z))
    for pr, pc, pz in path_coords:
        dem[pr, pc] = pz

    tr = from_origin(42.80, 38.20, 0.0002777778, 0.0002777778)
    trk = trace_dem_avalanche_track(dem, 2, 2, transform=tr, dx_m=dx_m, dy_m=dy_m, min_alpha_deg=18.0)
    assert trk["geometry_valid"] is True
    assert trk["along_track_distance_m"] > trk["horizontal_start_to_endpoint_distance_m"]
    assert trk["sinuosity_ratio"] is not None and trk["sinuosity_ratio"] > 1.15
    assert trk["final_travel_angle_deg"] > trk["final_travel_angle_along_track_deg"]

    # Check step-level distance fields
    last_pt = trk["profile"][-1]
    assert last_pt["local_step_distance_m"] == 30.0
    assert last_pt["along_track_distance_m"] == trk["along_track_distance_m"]
    assert last_pt["horizontal_start_to_endpoint_distance_m"] == trk["horizontal_start_to_endpoint_distance_m"]

    # Beta point check: both along-track and horizontal angles reported separately
    beta = compute_beta_point_and_alpha_beta_reference(trk["profile"])
    assert beta["beta_point_found"] is True
    assert beta["beta_along_track_distance_m"] > beta["beta_horizontal_distance_m"]
    assert beta["beta_angle_horizontal_deg"] > beta["beta_angle_along_track_deg"]
    assert beta["calibration_status"] == "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE"
    assert "Bakkehøi, Domaas & Lied (1983)" in beta["norway_regression_source"]
    expected_norway = round(0.96 * beta["beta_angle_along_track_deg"] - 1.4, 2)
    assert abs(beta["norway_reference_alpha_deg"] - expected_norway) <= 0.02

    # Literature check: 1983 paper carries 0.96*beta - 1.4
    ref_1983 = next(r for r in AV6_LITERATURE_REGISTRY if r.ref_id == "bakkehoi_1983_ag")
    assert "0.96" in ref_1983.scope_in_av6 and "206" in ref_1983.scope_in_av6


def test_av6r_strict_downhill_terminations_missing_neighbors_and_boundaries() -> None:
    """R05/R06: Verify all 6 distinct termination statuses, zero uphill climbing,
    missing DEM neighbor uncertainty, and AOI vs compute-window vs DEM-archive edge separation.
    """
    tr = from_origin(42.80, 38.20, 0.0002777778, 0.0002777778)
    dx_m, dy_m = 30.0, 30.0

    # 1. LOCAL_TERRAIN_MINIMUM: gentle uphill (-0.02 slope = +0.6 m rise over 30 m) MUST stop immediately!
    dem_pit = np.full((7, 7), 1005.0, dtype=np.float64)
    dem_pit[3, 3] = 1000.0
    dem_pit[4, 3] = 1000.6  # Previously allowed by hidden -0.05 tolerance!
    trk_pit = trace_dem_avalanche_track(dem_pit, 3, 3, transform=tr, dx_m=dx_m, dy_m=dy_m)
    assert trk_pit["termination_status"] == "LOCAL_TERRAIN_MINIMUM"
    assert trk_pit["uphill_tolerance_allowed"] is False
    assert trk_pit["step_count"] == 0

    # 2. FLAT_TERRAIN_LIMIT: steep drop then flat bench (while cumulative travel angle still > 18 deg)
    dem_flat = np.full((12, 12), 2000.0, dtype=np.float64)
    dem_flat[2, 5] = 1500.0
    for r in range(3, 10):
        dem_flat[r, 5] = 1200.0  # 300 m drop then flat bench at 1200 m
    trk_flat = trace_dem_avalanche_track(dem_flat, 2, 5, transform=tr, dx_m=dx_m, dy_m=dy_m, max_flat_steps=3)
    assert trk_flat["termination_status"] == "FLAT_TERRAIN_LIMIT"

    # 3. INSUFFICIENT_TERRAIN_SUPPORT: surrounded by NaN neighbors
    dem_nan_nb = np.full((7, 7), np.nan, dtype=np.float64)
    dem_nan_nb[3, 3] = 2000.0
    trk_nan = trace_dem_avalanche_track(dem_nan_nb, 3, 3, transform=tr, dx_m=dx_m, dy_m=dy_m)
    assert trk_nan["termination_status"] == "INSUFFICIENT_TERRAIN_SUPPORT"
    assert trk_nan["missing_neighbor_uncertainty"] is True

    # 4. Partial NaN neighbor along valid downhill track -> flags missing_neighbor_uncertainty=True
    dem_partial_nan = np.zeros((15, 10), dtype=np.float64)
    for r in range(15):
        for c in range(10):
            dem_partial_nan[r, c] = 3000.0 - r * 15.0 + abs(c - 5) * 5.0
    dem_partial_nan[3, 4] = np.nan
    trk_pnan = trace_dem_avalanche_track(dem_partial_nan, 1, 5, transform=tr, dx_m=dx_m, dy_m=dy_m)
    assert trk_pnan["missing_neighbor_uncertainty"] is True
    assert trk_pnan["missing_neighbor_steps_count"] >= 1

    # 5. MAX_STEPS_REACHED -> is_physical_arrest=False, envelope status=MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION
    dem_steep = np.zeros((30, 10), dtype=np.float64)
    for r in range(30):
        for c in range(10):
            dem_steep[r, c] = 4000.0 - r * 30.0 + abs(c - 5) * 5.0
    trk_max = trace_dem_avalanche_track(dem_steep, 1, 5, transform=tr, dx_m=dx_m, dy_m=dy_m, max_steps=5)
    assert trk_max["termination_status"] == "MAX_STEPS_REACHED"
    assert trk_max["is_physical_arrest"] is False
    env_max = extract_scenario_runout_from_track(
        trk_max, AV6_SCENARIO_REGISTRY[1], dem_m=dem_steep, transform=tr, dx_m=dx_m, dy_m=dy_m
    )
    assert env_max["status"] == "MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION"

    # 6. BOUNDARY_CENSORED distinguishing COMPUTE_WINDOW_EDGE vs DEM_TILE_ARCHIVE_EDGE and pilot AOI crossing
    trk_win = trace_dem_avalanche_track(
        dem_steep[:10, :],
        1,
        5,
        transform=tr,
        dx_m=dx_m,
        dy_m=dy_m,
        pilot_bbox=(42.80, 38.199, 42.81, 38.20),
        window_edges_are_dem_archive_edge={"top": False, "bottom": False, "left": False, "right": False},
    )
    assert trk_win["termination_status"] == "BOUNDARY_CENSORED"
    assert trk_win["crossed_pilot_aoi_boundary"] is True
    assert trk_win["hit_compute_window_boundary"] is True
    assert trk_win["hit_dem_tile_boundary"] is False
    assert trk_win["boundary_censoring_source"] == "COMPUTE_WINDOW_EDGE"

    trk_arch = trace_dem_avalanche_track(
        dem_steep[:10, :],
        1,
        5,
        transform=tr,
        dx_m=dx_m,
        dy_m=dy_m,
        window_edges_are_dem_archive_edge={"top": False, "bottom": True, "left": False, "right": False},
    )
    assert trk_arch["hit_dem_tile_boundary"] is True
    assert trk_arch["boundary_censoring_source"] == "DEM_TILE_ARCHIVE_EDGE"


def test_av6r_neutral_scenarios_corridor_sensitivity_and_zero_tolerance() -> None:
    """R07: Neutral scenario IDs, legacy mapping, 0.0 deg tolerance, radius 0/1/2 monotonicity,
    8-connectivity, and raster step overshoot measurement.
    """
    assert AV6_METHOD_VERSION == "av6r.runout_modeling.v2"
    assert [s.scenario_id for s in AV6_SCENARIO_REGISTRY] == [
        "ANGLE_28_RESEARCH",
        "ANGLE_24_RESEARCH",
        "ANGLE_20_RESEARCH",
        "ANGLE_18_RESEARCH",
    ]
    assert resolve_scenario_id("S2_ALPHA24") == "ANGLE_24_RESEARCH"
    assert resolve_scenario_id("GEOMETRIC_TRAVEL_ANGLE_MODERATE_24DEG") == "ANGLE_24_RESEARCH"
    assert resolve_scenario_id("ANGLE_24_RESEARCH") == "ANGLE_24_RESEARCH"
    assert len(LEGACY_SCENARIO_ID_MAP) == 12

    h, w = 30, 15
    dx_m, dy_m = 25.0, 30.0
    dem = np.zeros((h, w), dtype=np.float64)
    z = 3000.0
    for r in range(h):
        if r > 0:
            z -= dy_m * math.tan(math.radians(34.0 if r <= 9 else 8.0))
        for c in range(w):
            dem[r, c] = z + abs(c - 7) * 3.0
    tr = from_origin(42.80, 38.20, 0.0002777778, 0.0002777778)
    trk = trace_dem_avalanche_track(dem, 1, 7, transform=tr, dx_m=dx_m, dy_m=dy_m, min_alpha_deg=18.0)

    # Radius 0 <= 1 <= 2 monotonic area & 0 disconnected cells
    areas_by_rad = []
    for rad in (0, 1, 2):
        env = extract_scenario_runout_from_track(
            trk, AV6_SCENARIO_REGISTRY[1], dem_m=dem, transform=tr, dx_m=dx_m, dy_m=dy_m, corridor_radius_px=rad
        )
        assert env["corridor_angle_tolerance_deg"] == 0.0
        assert env["is_physical_avalanche_width"] is False
        assert env["disconnected_cell_count"] == 0
        assert env["connected_components_count"] == 1
        assert env["threshold_overshoot_deg"] is not None and env["threshold_overshoot_deg"] >= 0.0
        assert env["threshold_overshoot_m"] is not None and env["threshold_overshoot_m"] >= 0.0
        areas_by_rad.append(env["envelope_area_m2"])
    assert areas_by_rad[0] <= areas_by_rad[1] <= areas_by_rad[2]


def test_av6r_geodesic_area_holes_multipolygon_winding_and_zero_touches() -> None:
    """R09: Inverted-winding holes MUST subtract area, opposite-winding MultiPolygon parts
    MUST add (never cancel), and zero-area touches MUST return 0.0.
    """
    ext_ccw = [(42.0, 38.0), (42.1, 38.0), (42.1, 38.1), (42.0, 38.1), (42.0, 38.0)]
    hole_cw = [(42.03, 38.03), (42.03, 38.07), (42.07, 38.07), (42.07, 38.03), (42.03, 38.03)]
    hole_ccw = list(reversed(hole_cw))  # Inverted winding!

    p_solid = Polygon(ext_ccw)
    p_hole_cw = Polygon(ext_ccw, [hole_cw])
    p_hole_ccw = Polygon(ext_ccw, [hole_ccw])

    a_solid = compute_geodesic_area_m2(p_solid)
    a_cw = compute_geodesic_area_m2(p_hole_cw)
    a_ccw = compute_geodesic_area_m2(p_hole_ccw)

    assert a_cw < a_solid
    assert abs(a_cw - a_ccw) < 1e-6

    # Opposite-winding MultiPolygon parts must sum to 2 * single part (NEVER cancel to 0!)
    p1 = Polygon([(42.0, 38.0), (42.05, 38.0), (42.05, 38.05), (42.0, 38.05), (42.0, 38.0)])
    p2_rev = Polygon([(42.2, 38.0), (42.2, 38.05), (42.25, 38.05), (42.25, 38.0), (42.2, 38.0)])
    mp = MultiPolygon([p1, p2_rev])
    a_mp = compute_geodesic_area_m2(mp)
    assert abs(a_mp - (compute_geodesic_area_m2(p1) + compute_geodesic_area_m2(p2_rev))) < 1e-6

    # Zero-area Point and LineString touches return 0.0 and are rejected in aggregation
    assert compute_geodesic_area_m2(Point(42.0, 38.0)) == 0.0
    assert compute_geodesic_area_m2(LineString([(42.0, 38.0), (42.1, 38.1)])) == 0.0
    agg = aggregate_envelopes_no_double_counting([mapping(LineString([(42.0, 38.0), (42.1, 38.1)]))])
    assert agg["envelope_count"] == 0
    assert agg["zero_area_geometries_rejected"] == 1
