"""AVALANCHE-3R: Scientific, Spatial, Temporal & Numerical QA Regression Tests.

All synthetic arrays in this module are strictly unit-test fixtures and NEVER reported as real observations.
"""

from __future__ import annotations

import numpy as np
from pydantic import ValidationError
import pytest

from afet360_api.avalanche.snow_engine import (
    MODIS_TERRA_LAUNCH_DATE,
    MODIS_TERRA_START_DATE,
    SNOW_METHOD_VERSION,
    BandGridSpec,
    SnowAreaAccountingContract,
    build_area_accounting_from_areas,
    build_area_accounting_from_pixel_counts,
    compute_cross_source_snow_comparison,
    compute_sentinel2_ndsi,
    compute_swe_depth_density_population_qa,
    evaluate_historical_event_snow_match,
    verify_sentinel2_band_alignment,
)


def test_av3r_area_accounting_forbids_overflow_and_silent_clipping() -> None:
    assert SNOW_METHOD_VERSION == "av3r.snow_observations.v2"

    # footprint_pixels > total_target_pixels MUST raise ValueError (no silent min/max clipping)
    with pytest.raises(ValueError, match="silent clipping is forbidden"):
        build_area_accounting_from_pixel_counts(
            total_target_area_km2=100.0,
            pixel_area_km2=0.25,
            total_target_pixels=400,
            footprint_pixels=500,
            snow_pixels=250,
            snow_free_pixels=250,
            cloud_pixels=0,
            water_pixels=0,
            invalid_pixels=0,
        )

    # Valid observation area exceeding target area MUST fail contract validation
    with pytest.raises(ValidationError, match="Area conservation violated"):
        SnowAreaAccountingContract(
            total_target_area_km2=100.0,
            source_footprint_area_km2=100.0,
            valid_observation_area_km2=120.0,
            classified_area_km2=120.0,
            snow_covered_area_km2=60.0,
            snow_free_area_km2=60.0,
            cloud_obscured_area_km2=0.0,
            water_excluded_area_km2=0.0,
            invalid_area_km2=0.0,
            unobserved_area_km2=0.0,
            snow_fraction_of_target_area=0.6,
            snow_fraction_of_valid_observed_area=0.5,
        )

    # Exact conservative intersection area accounting passes all conservation checks
    ok = build_area_accounting_from_areas(
        total_target_area_km2=116.800603,
        snow_area_km2=50.0,
        snow_free_area_km2=30.0,
        cloud_area_km2=20.0,
        water_area_km2=5.0,
        invalid_area_km2=1.800603,
        unobserved_area_km2=10.0,
        area_method="CONSERVATIVE_PIXEL_AOI_INTERSECTION",
    )
    assert ok.valid_observation_area_km2 == pytest.approx(80.0, abs=1e-6)
    assert ok.source_footprint_area_km2 == pytest.approx(106.800603, abs=1e-6)
    assert ok.source_footprint_area_km2 + ok.unobserved_area_km2 == pytest.approx(
        ok.total_target_area_km2, abs=1e-5
    )


def test_av3r_sentinel2_affine_alignment_and_double_offset_guard() -> None:
    b03 = BandGridSpec(
        band_name="B03",
        crs="EPSG:32637",
        shape=(100, 100),
        transform=(10.0, 0.0, 500000.0, 0.0, -10.0, 4400000.0),
        pixel_origin=(500000.0, 4400000.0),
        bounds=(500000.0, 4399000.0, 501000.0, 4400000.0),
        resolution=(10.0, 10.0),
        nodata=0.0,
        valid_pixel_count=10000,
        asset_sha256="a" * 64,
    )
    b11 = BandGridSpec(
        band_name="B11",
        crs="EPSG:32637",
        shape=(50, 50),
        transform=(20.0, 0.0, 500000.0, 0.0, -20.0, 4400000.0),
        pixel_origin=(500000.0, 4400000.0),
        bounds=(500000.0, 4399000.0, 501000.0, 4400000.0),
        resolution=(20.0, 20.0),
        nodata=0.0,
        valid_pixel_count=2500,
        asset_sha256="b" * 64,
    )
    # Same shape as B11, but shifted affine origin by +20m -> MUST trigger categorical reprojection!
    scl_shifted = BandGridSpec(
        band_name="SCL",
        crs="EPSG:32637",
        shape=(50, 50),
        transform=(20.0, 0.0, 500020.0, 0.0, -20.0, 4400000.0),
        pixel_origin=(500020.0, 4400000.0),
        bounds=(500020.0, 4399000.0, 501020.0, 4400000.0),
        resolution=(20.0, 20.0),
        nodata=0.0,
        valid_pixel_count=2500,
        asset_sha256="c" * 64,
    )
    qa = verify_sentinel2_band_alignment(b03, b11, scl_shifted)
    assert qa["scl_shape_matches_b11"] is True
    assert qa["scl_transform_matches_b11"] is False
    assert qa["scl_requires_categorical_reprojection"] is True

    # Double-offset guard: harmonized product with non-zero additive offset MUST raise ValueError
    g = np.full((4, 4), 5000, dtype=np.int32)
    s = np.full((4, 4), 1500, dtype=np.int32)
    with pytest.raises(ValueError, match="Double-offset guard"):
        compute_sentinel2_ndsi(g, s, is_harmonized_product=True, additive_offset=-0.1)


def test_av3r_swe_population_qa_separates_mean_product_from_product_of_means() -> None:
    # Cell 1: sde=0.2 m, rsn=200 kg/m3 -> sde*rsn=40 mm
    # Cell 2: sde=0.8 m, rsn=400 kg/m3 -> sde*rsn=320 mm
    # E[sde*rsn] = 180 mm, while E[sde]*E[rsn] = 0.5 * 300 = 150 mm (Jensen covariance gap = +30 mm)
    # Cell 3: missing rsn -> MUST be excluded from common support (never filled with 100 or 300!)
    sd = np.array([0.04, 0.32, 0.10], dtype=np.float64)
    sde = np.array([0.20, 0.80, 0.50], dtype=np.float64)
    rsn = np.array([200.0, 400.0, np.nan], dtype=np.float64)

    res = compute_swe_depth_density_population_qa(sd, sde, rsn)
    assert res["common_valid_cell_count"] == 2
    assert res["mean_swe_mm"] == pytest.approx(180.0, abs=1e-4)
    assert res["mean_of_depth_times_density_mm"] == pytest.approx(180.0, abs=1e-4)
    assert res["product_of_mean_depth_and_mean_density_mm"] == pytest.approx(150.0, abs=1e-4)
    assert res["jensen_covariance_gap_mm"] == pytest.approx(30.0, abs=1e-4)
    assert res["constant_density_assumed"] is False
    assert res["monthly_product_equals_daily_snow_mass"] is False


def test_av3r_cross_source_suppresses_bias_mae_for_non_equivalent_variables() -> None:
    a = np.array([[0.7, 0.8], [0.0, 0.0]], dtype=np.float64)
    b = np.array([[0.9, 1.0], [0.0, 0.1]], dtype=np.float64)
    v = np.ones((2, 2), dtype=bool)
    sa = a >= 0.1
    sb = b >= 0.5
    res = compute_cross_source_snow_comparison(
        a,
        b,
        v,
        v,
        snow_mask_a=sa,
        snow_mask_b=sb,
        date_a_iso="2024-02-20",
        date_b_iso="2024-02-20",
        comparison_class="NON_EQUIVALENT_EXPLORATORY_COMPARISON",
        acquisition_time_a_utc="2024-02-20T07:30:00Z",
        acquisition_time_b_utc="2024-02-20T08:10:00Z",
        physical_equivalence_note="MODIS NDSI vs S2 binary snow fraction",
    )
    assert res["comparison_class"] == "NON_EQUIVALENT_EXPLORATORY_COMPARISON"
    assert res["bias"] is None
    assert res["mae"] is None
    assert res["categorical_agreement"] == 1.0
    assert res["cohen_kappa"] == 1.0
    assert res["same_day_equals_same_time"] is False
    assert res["time_offset_minutes"] == -40.0
    assert res["is_ground_truth_accuracy"] is False


def test_av3r_historical_match_launch_vs_archive_and_same_day_guard() -> None:
    assert MODIS_TERRA_LAUNCH_DATE < MODIS_TERRA_START_DATE

    # Event between Terra launch (1999-12-18) and MOD10A1 archive start (2000-02-24) -> PRE_SATELLITE_ERA_CONFIRMED
    between = evaluate_historical_event_snow_match(
        event_id="ev_jan2000",
        event_date_local="2000-01-15",
        event_year=2000,
        event_time_precision="EXACT_DAY",
        geometry_type="ADMIN_PROVINCE_ONLY",
        dem_tile_id=None,
    )
    assert between["modis_terra_mission_launch_era"] is True
    assert between["modis_terra_archive_era"] is False
    assert between["snow_match_status"] == "PRE_SATELLITE_ERA_CONFIRMED"

    # Same-day observation WITHOUT timestamp proof -> MUST NOT be PRE_EVENT_OBSERVATION_AVAILABLE
    same_day_unproven = evaluate_historical_event_snow_match(
        event_id="ev_2009",
        event_date_local="2009-01-25",
        event_year=2009,
        event_time_precision="EXACT_DAY",
        geometry_type="ADMIN_PROVINCE_ONLY",
        dem_tile_id=None,
        event_interval_start_utc="2009-01-24T22:00:00Z",
        satellite_observation_date_iso="2009-01-25",
        satellite_observation_time_utc=None,
    )
    assert same_day_unproven["snow_match_status"] == "SAME_DAY_ORDERING_UNPROVEN_NOT_PRE_EVENT"

    # Unknown event time -> UNKNOWN_EVENT_TIME (never fabricated date)
    unk = evaluate_historical_event_snow_match(
        event_id="ev_unk",
        event_date_local=None,
        event_year=None,
        event_time_precision="UNKNOWN",
        geometry_type="ADMIN_PROVINCE_ONLY",
        dem_tile_id=None,
    )
    assert unk["snow_match_status"] == "UNKNOWN_EVENT_TIME"
