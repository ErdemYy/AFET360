"""AVALANCHE-4R: Scientific & Geometric QA Test Suite.

Verifies:
1. Mandatory physical slope gate (flat terrain, slope=0, missing slope, out-of-band slope,
   Broad/Standard/Core binary vs fuzzy separation, valid slope + missing forest/snow).
2. Fail-closed fuzzy parameter integrity & geospatial grid parity in combine_fuzzy_memberships().
3. Exact raster polygonization (ZERO convex_hull, interior holes preserved, concave shapes,
   geodesic vs pixel-mask area, inventory truncation accounting, pilot AOI vs DEM tile boundaries).
4. ERA5-Land strict out-of-domain masking (ZERO np.clip clamping).
5. WorldCover-DEM grid parity & exact separable conservative area-weighted class aggregation.

All synthetic arrays in this file are strictly unit-test fixtures and NEVER real Turkiye observations.
"""

from __future__ import annotations

import numpy as np
import pytest
from rasterio.transform import from_origin

from afet360_api.avalanche.pra_engine import (
    PRA_SCENARIO_REGISTRY,
    SLOPE_PARAMETER_SETS,
    aggregate_worldcover_conservative,
    check_worldcover_dem_grid_parity,
    combine_fuzzy_memberships,
    compute_slope_binary_and_fuzzy,
    evaluate_pra_candidate_gate,
    extract_pra_candidate_polygons_with_inventory,
    sample_era5_on_dem_grid_strict,
)


def test_av4r_physical_slope_gate_blocks_flat_zero_missing_and_out_of_band_slopes() -> None:
    # 1x7 test strip: flat (0), gentle (15), fuzzy-only ramp (26), valid (35), valid (50), steep (58), NaN
    slopes = np.array([[0.0, 15.0, 26.0, 35.0, 50.0, 58.0, np.nan]], dtype=np.float64)
    sl_std = compute_slope_binary_and_fuzzy(slopes, SLOPE_PARAMETER_SETS["STANDARD"])
    ones = np.ones((1, 7), dtype=np.float64)
    layers = {
        "slope": sl_std["fuzzy_membership"],
        "vrm": ones,
        "curvature": ones,
        "relief": ones,
        "forest": ones,
        "snow_climate": ones,
    }
    scen_e = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "E")

    # Under Scenario E weighted linear sum, non-slope weights sum to 0.60 >= 0.50!
    comb = combine_fuzzy_memberships(layers, scen_e.weights, rule="WEIGHTED_LINEAR_SUM")
    assert comb["product_category"] == "CONTINUOUS_TERRAIN_RESEARCH_SCORE"
    # Continuous score on flat terrain is 0.60 >= 0.50, proving why the gate is mandatory!
    assert comb["score"][0, 0] == pytest.approx(0.60)
    assert np.isnan(comb["score"][0, 6])

    gate = evaluate_pra_candidate_gate(
        slopes,
        SLOPE_PARAMETER_SETS["STANDARD"],
        comb["score"],
        comb["valid_mask"],
        pra_candidate_threshold=0.50,
    )
    assert gate["pra_candidate_product"] == "POTENTIAL_RELEASE_AREA_CANDIDATE"
    assert gate["slope_eligibility_product"] == "PHYSICAL_SLOPE_ELIGIBILITY"
    # Only 35 deg (idx 3) and 50 deg (idx 4) pass Standard [28, 55] binary physical slope gate!
    assert gate["pra_candidate_mask"][0].tolist() == [False, False, False, True, True, False, False]
    # Flat (0), gentle (15), ramp (26), and steep (58) had continuous score >= 0.50 -> suppressed!
    assert gate["suppressed_pixel_count"] == 4

    # Under BROAD [25, 60], 26 and 58 are also physically eligible; flat (0) & gentle (15) remain blocked!
    gate_broad = evaluate_pra_candidate_gate(
        slopes,
        SLOPE_PARAMETER_SETS["BROAD"],
        comb["score"],
        comb["valid_mask"],
        pra_candidate_threshold=0.50,
    )
    assert gate_broad["pra_candidate_mask"][0].tolist() == [False, False, True, True, True, True, False]

    # Valid slope (35 deg) with missing forest or snow context MUST remain False (UNASSESSED)
    layers_missing = {
        **layers,
        "forest": np.array([[1.0, 1.0, 1.0, np.nan, 1.0, 1.0, 1.0]]),
        "snow_climate": np.array([[1.0, 1.0, 1.0, 1.0, np.nan, 1.0, 1.0]]),
    }
    comb_m = combine_fuzzy_memberships(layers_missing, scen_e.weights, rule="WEIGHTED_LINEAR_SUM")
    gate_m = evaluate_pra_candidate_gate(
        slopes, SLOPE_PARAMETER_SETS["STANDARD"], comb_m["score"], comb_m["valid_mask"]
    )
    assert not gate_m["pra_candidate_mask"].any()

    # Different fuzzy rules (FUZZY_GAMMA and FUZZY_AND_MIN) still obey physical slope gate
    for rule in ("FUZZY_GAMMA", "FUZZY_AND_MIN"):
        c_r = combine_fuzzy_memberships(layers, scen_e.weights, rule=rule, gamma=0.80)
        g_r = evaluate_pra_candidate_gate(
            slopes, SLOPE_PARAMETER_SETS["STANDARD"], c_r["score"], c_r["valid_mask"]
        )
        assert g_r["pra_candidate_mask"][0, 0] is np.bool_(False)
        assert g_r["pra_candidate_mask"][0, 1] is np.bool_(False)
        assert g_r["pra_candidate_mask"][0, 3] is np.bool_(True)


def test_av4r_combine_fuzzy_memberships_fail_closed_validation_and_grid_parity() -> None:
    a = np.full((3, 3), 0.5, dtype=np.float64)
    b = np.full((3, 3), 0.8, dtype=np.float64)
    w = {"a": 0.5, "b": 0.5}

    # Out-of-range membership (>1 or <0 or inf) MUST raise ValueError
    with pytest.raises(ValueError, match="out-of-range"):
        combine_fuzzy_memberships({"a": np.array([[1.2]]), "b": np.array([[0.5]])}, w)
    with pytest.raises(ValueError, match="out-of-range"):
        combine_fuzzy_memberships({"a": np.array([[-0.1]]), "b": np.array([[0.5]])}, w)
    with pytest.raises(ValueError, match="non-finite"):
        combine_fuzzy_memberships({"a": np.array([[np.inf]]), "b": np.array([[0.5]])}, w)

    # Invalid weights (negative, NaN, inf, bad sum)
    with pytest.raises(ValueError, match="non-negative"):
        combine_fuzzy_memberships({"a": a, "b": b}, {"a": -0.2, "b": 1.2})
    with pytest.raises(ValueError, match="finite"):
        combine_fuzzy_memberships({"a": a, "b": b}, {"a": float("nan"), "b": 1.0})
    with pytest.raises(ValueError, match="sum to 1.0"):
        combine_fuzzy_memberships({"a": a, "b": b}, {"a": 0.4, "b": 0.4})

    # Invalid gamma and threshold
    with pytest.raises(ValueError, match="gamma"):
        combine_fuzzy_memberships({"a": a, "b": b}, w, rule="FUZZY_GAMMA", gamma=1.5)
    with pytest.raises(ValueError, match="pra_candidate_threshold"):
        combine_fuzzy_memberships({"a": a, "b": b}, w, pra_candidate_threshold=1.0)

    # Same shape but mismatched CRS or affine transform MUST raise ValueError!
    tr1 = (0.000277778, 0.0, 42.0, 0.0, -0.000277778, 39.0)
    tr2 = (0.000277778, 0.0, 43.0, 0.0, -0.000277778, 39.0)
    with pytest.raises(ValueError, match="CRS mismatch"):
        combine_fuzzy_memberships(
            {"a": a, "b": b},
            w,
            grid_metadata={
                "a": {"crs": "EPSG:4326", "transform": tr1, "shape": (3, 3)},
                "b": {"crs": "EPSG:32638", "transform": tr1, "shape": (3, 3)},
            },
        )
    with pytest.raises(ValueError, match="Affine transform mismatch"):
        combine_fuzzy_memberships(
            {"a": a, "b": b},
            w,
            grid_metadata={
                "a": {"crs": "EPSG:4326", "transform": tr1, "shape": (3, 3)},
                "b": {"crs": "EPSG:4326", "transform": tr2, "shape": (3, 3)},
            },
        )


def test_av4r_exact_raster_polygonization_preserves_holes_no_convex_hull_and_inventory() -> None:
    # Create a >400 px hollow square ring (30x30 outer = 900 px minus 14x14 inner hole = 196 px -> 704 px)
    # Plus 2 smaller interior components so max_polygons=2 tests truncation accounting!
    mask = np.zeros((45, 45), dtype=bool)
    mask[2:32, 2:32] = True
    mask[10:24, 10:24] = False  # 196-pixel interior non-candidate void!
    mask[35:39, 5:9] = True     # 16 px component
    mask[35:39, 20:24] = True   # 16 px component
    mask[0:4, 38:42] = True     # 16 px component touching pilot AOI top edge (row 0)

    score = np.full((45, 45), 0.78, dtype=np.float64)
    slope = np.full((45, 45), 36.0, dtype=np.float64)
    elev = np.full((45, 45), 2600.0, dtype=np.float64)
    tr = from_origin(42.0, 39.0, 0.0002777777778, 0.0002777777778)
    # Pixel area at 39 deg N ~ 24.02m * 30.87m ~ 741.5 m^2
    px_area_m2 = 741.5

    res = extract_pra_candidate_polygons_with_inventory(
        mask,
        score,
        slope,
        elev,
        transform=tr,
        pixel_area_m2=px_area_m2,
        tile_id="N38E042",
        scenario_id="FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO",
        connectivity=8,
        min_patch_area_m2=10_000.0,  # ~14 px
        max_polygons=2,
        window_col_off=100,
        window_row_off=100,
        dem_tile_width=3600,
        dem_tile_height=3600,
    )
    inv = res["inventory"]
    assert inv["total_component_count"] == 4
    assert inv["minimum_area_eligible_count"] == 4
    assert inv["persisted_component_count"] == 2
    assert inv["truncated_component_count"] == 2
    assert 0.0 < inv["retained_area_fraction"] < 1.0

    # Largest component is the 704-pixel ring: MUST NOT use convex_hull, MUST preserve interior hole!
    ring = res["candidates"][0]
    assert ring["pixel_count"] == 704
    assert ring["convex_hull_used"] is False
    assert ring["polygonization_method"] == "EXACT_RASTER_POLYGONIZATION_RASTERIO_SHAPES"
    assert ring["interior_hole_count"] == 1
    assert abs(ring["polygon_vs_pixel_area_diff_pct"]) < 1.5
    assert ring["touches_pilot_aoi_boundary"] is False
    assert ring["touches_dem_tile_boundary"] is False
    assert ring["geometry_is_spatially_truncated"] is False
    assert ring["cross_tile_reconciliation_status"] == "INTERNAL_COMPLETE_WITHIN_WINDOW"

    # Verify pilot AOI boundary vs DEM tile boundary separation when max_polygons=10
    res_all = extract_pra_candidate_polygons_with_inventory(
        mask,
        score,
        slope,
        elev,
        transform=tr,
        pixel_area_m2=px_area_m2,
        tile_id="N38E042",
        scenario_id="FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO",
        connectivity=8,
        min_patch_area_m2=10_000.0,
        max_polygons=10,
        window_col_off=100,
        window_row_off=100,
        dem_tile_width=3600,
        dem_tile_height=3600,
    )
    aoi_edge = [c for c in res_all["candidates"] if c["touches_pilot_aoi_boundary"]]
    assert len(aoi_edge) == 1
    assert aoi_edge[0]["touches_dem_tile_boundary"] is False
    assert aoi_edge[0]["geometry_is_spatially_truncated"] is True
    assert (
        aoi_edge[0]["cross_tile_reconciliation_status"]
        == "TRUNCATED_AT_PILOT_AOI_BOUNDARY_RECONCILIATION_PENDING"
    )


def test_av4r_era5_strict_out_of_domain_no_clip_clamping() -> None:
    lats = np.array([39.0, 38.9, 38.8], dtype=np.float64)
    lons = np.array([42.0, 42.1, 42.2], dtype=np.float64)
    vals = np.full((3, 3), 50.0, dtype=np.float64)
    dom = np.ones((3, 3), dtype=bool)
    dom[2, 2] = False  # Masked out (e.g., outside Turkiye or sea)

    # DEM extends from lon 41.8..42.4 and lat 39.2..38.6 -> outer pixels MUST be NaN, NOT clamped to 50.0!
    tr = from_origin(41.8, 39.2, 0.1, 0.1)
    samp = sample_era5_on_dem_grid_strict(vals, lats, lons, tr, (6, 6), era5_valid_domain_mask=dom)
    assert samp["clamping_used"] is False
    assert samp["out_of_bounds_pixel_count"] > 0
    assert np.isnan(samp["values"][0, 0])  # Out of bounds -> NaN
    assert np.isnan(samp["values"][5, 5])  # Out of bounds -> NaN
    assert np.isfinite(samp["values"][2, 2]) and samp["values"][2, 2] == pytest.approx(50.0)


def test_av4r_worldcover_grid_parity_and_conservative_aggregation() -> None:
    # Exact Copernicus DEM (1/3600 deg, half-pixel shifted) vs WorldCover (1/12000 deg, integer origin)
    wc_tr = from_origin(42.0, 39.0, 1.0 / 12000.0, 1.0 / 12000.0)
    dem_tr = from_origin(42.0 - 0.5 / 3600.0, 39.0 + 0.5 / 3600.0, 1.0 / 3600.0, 1.0 / 3600.0)
    parity = check_worldcover_dem_grid_parity("EPSG:4326", wc_tr, "EPSG:4326", dem_tr)
    assert parity["exact_3x3_parity"] is False
    assert parity["resolution_ratio_x"] == pytest.approx(10.0 / 3.0, abs=1e-5)
    assert parity["recommended_method"] == "CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION"

    # Synthetic 10x10 WorldCover with left half tree (10) and right half grass (30)
    wc_arr = np.full((10, 10), 30, dtype=np.uint8)
    wc_arr[:, :5] = 10
    # 3x3 DEM covering exact same extent -> middle DEM column straddles the 50/50 boundary (exact 0.5 tree, 0.5 grass!)
    wc_tr_s = from_origin(42.0, 39.0, 0.1, 0.1)
    dem_tr_s = from_origin(42.0, 39.0, 1.0 / 3.0, 1.0 / 3.0)
    agg = aggregate_worldcover_conservative(wc_arr, wc_tr_s, dem_tr_s, (3, 3))
    assert agg["aggregation_method"] == "CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION"
    assert agg["tree_frac"][1, 0] == pytest.approx(1.0, abs=1e-5)
    assert agg["tree_frac"][1, 1] == pytest.approx(0.5, abs=1e-5)
    assert agg["grass_frac"][1, 1] == pytest.approx(0.5, abs=1e-5)
    assert agg["tree_frac"][1, 2] == pytest.approx(0.0, abs=1e-5)
    # Exact area conservation: mean tree_frac over 3x3 DEM == 0.500000
    assert float(np.mean(agg["tree_frac"])) == pytest.approx(0.5, abs=1e-5)
