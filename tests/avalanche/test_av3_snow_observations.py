"""AVALANCHE-3: Scientific Snow Engine, Dual-Denominator Area Accounting, MODIS/Sentinel-2/Sentinel-1,
SWE/Density Consistency, Snowline, Historical Matching, Migration av_0004 & 58-Route API Tests.

All synthetic arrays in this file are strictly unit-test fixtures and NEVER reported as real observations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.snow_engine import (
    SNOW_CONCEPT_REGISTRY,
    SnowAreaAccountingContract,
    build_area_accounting_from_pixel_counts,
    classify_modis_ndsi_snow_cover,
    compute_cross_source_snow_comparison,
    compute_sentinel2_ndsi,
    estimate_snowline_elevation,
    evaluate_historical_event_snow_match,
    evaluate_sentinel1_wet_snow_feasibility,
    validate_swe_depth_density_consistency,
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


def test_av3_18_snow_concepts_and_immutable_statuses() -> None:
    assert len(SNOW_CONCEPT_REGISTRY) == 18
    ids = {c.concept_id for c in SNOW_CONCEPT_REGISTRY}
    assert {
        "SNOW_COVERED_AREA",
        "FRACTIONAL_SNOW_COVER",
        "NDSI",
        "SNOW_DEPTH",
        "SNOW_WATER_EQUIVALENT",
        "SNOW_DENSITY",
        "SNOWFALL",
        "SNOWMELT",
        "SNOW_PERSISTENCE",
        "SNOWLINE_ELEVATION",
        "WET_SNOW_OBSERVATION_CANDIDATE",
        "SNOW_FREE_OBSERVATION",
        "CLOUD_OBSCURED_OBSERVATION",
        "UNKNOWN_SNOW_STATE",
        "SNOWPACK_STRATIGRAPHY",
        "SNOWPACK_STABILITY",
        "WEAK_LAYER_OBSERVATION",
        "AVALANCHE_DEBRIS_DETECTION_CANDIDATE",
    } == ids
    assert IMMUTABLE_AVALANCHE_STATUS["snowpack_stability_validated"] is False
    assert IMMUTABLE_AVALANCHE_STATUS["weak_layer_observed"] is False
    assert IMMUTABLE_AVALANCHE_STATUS["observed_snow_cover_is_avalanche_probability"] is False


def test_av3_sentinel2_ndsi_analytical_zero_denom_scale_offset_cloud_water_nodata() -> None:
    # Fixture: baseline >= 04.00 (scale=1e-4, offset=-0.1)
    # DN=9000 -> refl=0.80, DN=2000 -> refl=0.10 => NDSI = (0.8-0.1)/(0.8+0.1) = 7/9 = 0.7778 (snow)
    # DN=2000 -> refl=0.10, DN=4000 -> refl=0.30 => NDSI = (0.1-0.3)/0.4 = -0.50 (snow-free)
    # DN=1000 -> refl=0.00, DN=1000 -> refl=0.00 => denom=0 (zero denominator -> NaN, excluded)
    # DN=0 -> nodata (excluded)
    green = np.array([[9000, 2000, 1000], [0, 9000, 9000]], dtype=np.int32)
    swir = np.array([[2000, 4000, 1000], [2000, 2000, 2000]], dtype=np.int32)
    # SCL: 11=snow, 4=veg, 5=bare, 5=bare(nodata), 9=cloud_high, 6=water
    scl = np.array([[11, 4, 5], [5, 9, 6]], dtype=np.uint8)

    res = compute_sentinel2_ndsi(
        green, swir, scl, scale_factor=1e-4, additive_offset=-0.1, processing_baseline="05.10"
    )
    assert res["valid_land_pixels"] == 2
    assert res["snow_pixels"] == 1
    assert res["snow_free_pixels"] == 1
    assert res["cloud_pixels"] == 1
    assert res["water_pixels"] == 1
    assert res["zero_or_invalid_denom_pixels"] == 1
    assert np.isclose(res["ndsi_array"][0, 0], 7.0 / 9.0, atol=1e-6)
    assert np.isclose(res["ndsi_array"][0, 1], -0.5, atol=1e-6)
    assert np.isnan(res["ndsi_array"][0, 2])
    assert res["swir_20m_claimed_as_10m_independent"] is False
    assert set(res["sensitivity_by_threshold"].keys()) == {
        "ndsi_ge_0.20",
        "ndsi_ge_0.30",
        "ndsi_ge_0.40",
        "ndsi_ge_0.50",
    }

    # Non-integer SCL MUST be rejected (categorical QA guard)
    with pytest.raises(ValueError, match="integer categorical"):
        compute_sentinel2_ndsi(green, swir, scl.astype(np.float32))

    # Grid shape mismatch MUST be rejected
    with pytest.raises(ValueError, match="grid mismatch"):
        compute_sentinel2_ndsi(green, swir[:, :2], scl)


def test_av3_modis_native_categorical_qa_cloud_water_invalid_codes() -> None:
    ndsi = np.array(
        [[80, 0, 250], [237, 211, 150], [255, 50, 200]], dtype=np.uint8
    )
    qa = np.array([[0, 1, 0], [0, 211, 0], [255, 3, 255]], dtype=np.uint8)
    # 80 (QA 0) -> snow; 0 (QA 1) -> snow-free; 250 -> cloud; 237 -> water;
    # 211 -> night; 150 -> unknown invalid code; 255 -> fill; 50 (QA 3 > max 2) -> qa_rejected; 200 -> missing
    res = classify_modis_ndsi_snow_cover(ndsi, qa, ndsi_snow_threshold=10, max_acceptable_qa=2)
    assert res["snow_pixels"] == 1
    assert res["snow_free_pixels"] == 1
    assert res["valid_land_pixels"] == 2
    assert res["cloud_pixels"] == 1
    assert res["water_pixels"] == 1
    assert res["night_pixels"] == 1
    assert res["unknown_code_pixels"] == 1
    assert res["qa_rejected_pixels"] == 1
    assert res["ndsi_equals_fractional_snow_cover"] is False
    assert res["categorical_interpolation_used"] is False

    # Interpolated float array MUST be rejected
    with pytest.raises(ValueError, match="integer categorical"):
        classify_modis_ndsi_snow_cover(ndsi.astype(np.float32), qa)


def test_av3_snow_area_conservation_and_zero_valid_coverage_null_guard() -> None:
    # Zero valid coverage MUST yield NULL fractions
    zero_valid = build_area_accounting_from_pixel_counts(
        total_target_area_km2=100.0,
        pixel_area_km2=0.25,
        total_target_pixels=400,
        footprint_pixels=400,
        snow_pixels=0,
        snow_free_pixels=0,
        cloud_pixels=400,
        water_pixels=0,
        invalid_pixels=0,
    )
    assert zero_valid.valid_observation_area_km2 == 0.0
    assert zero_valid.snow_fraction_of_valid_observed_area is None
    assert zero_valid.snow_fraction_of_target_area is None

    # Non-null fraction under zero valid area MUST fail validation
    with pytest.raises(ValidationError, match="MUST be NULL"):
        SnowAreaAccountingContract(
            total_target_area_km2=100.0,
            source_footprint_area_km2=100.0,
            valid_observation_area_km2=0.0,
            classified_area_km2=100.0,
            snow_covered_area_km2=0.0,
            snow_free_area_km2=0.0,
            cloud_obscured_area_km2=100.0,
            invalid_area_km2=0.0,
            unobserved_area_km2=0.0,
            snow_fraction_of_valid_observed_area=0.0,
        )

    # Conservation check: 100 snow + 100 snow_free = 200 valid (50 km2 out of 100 km2)
    ok = build_area_accounting_from_pixel_counts(
        total_target_area_km2=100.0,
        pixel_area_km2=0.25,
        total_target_pixels=400,
        footprint_pixels=400,
        snow_pixels=100,
        snow_free_pixels=100,
        cloud_pixels=200,
        water_pixels=0,
        invalid_pixels=0,
    )
    assert ok.snow_fraction_of_valid_observed_area == pytest.approx(0.5, abs=1e-6)
    assert ok.snow_fraction_of_target_area == pytest.approx(0.25, abs=1e-6)


def test_av3_swe_unit_conversion_and_unknown_density_guard() -> None:
    # 0.15 m w.e. = 150 mm; 0.50 m * 300 kg/m3 = 150 mm -> exact physical consistency
    ok = validate_swe_depth_density_consistency(0.15, 0.50, 300.0)
    assert ok["swe_mm"] == 150.0
    assert ok["implied_swe_from_depth_density_mm"] == 150.0
    assert ok["status"] == "PHYSICALLY_CONSISTENT"
    assert ok["constant_density_assumed"] is False

    # Unknown density MUST NOT fabricate depth
    unk = validate_swe_depth_density_consistency(0.15, None, None)
    assert unk["status"] == "UNKNOWN_DENSITY_OR_DEPTH_NOT_FABRICATED"
    assert unk["physical_depth_m"] is None
    assert unk["constant_density_assumed"] is False

    # Missing SWE
    miss = validate_swe_depth_density_consistency(None, None, None)
    assert miss["status"] == "MISSING_SWE"


def test_av3_snowline_insufficient_support_and_sentinel1_missing_reference() -> None:
    # All snow-covered domain (no transition below 50%) -> SNOWLINE_INSUFFICIENT_SUPPORT
    elev = np.linspace(1500.0, 2500.0, 400).reshape(20, 20)
    snow = np.ones((20, 20), dtype=bool)
    valid = np.ones((20, 20), dtype=bool)
    sl_insuf = estimate_snowline_elevation(elev, snow, valid)
    assert sl_insuf["status"] == "SNOWLINE_INSUFFICIENT_SUPPORT"
    assert sl_insuf["snowline_elevation_m"] is None
    assert sl_insuf["lowest_snow_pixel_is_snowline"] is False

    # Clean transition at 2000 m
    snow_tr = elev >= 2000.0
    sl_ok = estimate_snowline_elevation(elev, snow_tr, valid)
    assert sl_ok["status"] == "SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE"
    assert 1900.0 <= float(sl_ok["snowline_elevation_m"]) <= 2100.0

    # Sentinel-1 missing reference -> WET_SNOW_PROCESSING_NOT_READY
    s1 = evaluate_sentinel1_wet_snow_feasibility(
        pilot_id="van_bahcesaray",
        winter_scene_id="S1A_IW_GRDH_20240220",
        reference_scene_id=None,
        winter_orbit_state="DESCENDING",
        reference_orbit_state=None,
        winter_relative_orbit=6,
        reference_relative_orbit=None,
        winter_polarizations=("VV", "VH"),
        reference_polarizations=(),
        snap_or_rtc_pipeline_available=False,
    )
    assert s1.feasibility_status == "WET_SNOW_PROCESSING_NOT_READY"
    assert "MISSING_COMPATIBLE_SNOW_FREE_REFERENCE_ACQUISITION" in s1.missing_requirements
    assert s1.wet_snow_map_generated is False
    assert s1.sar_proves_avalanche_debris is False


def test_av3_cross_source_time_mismatch_and_historical_availability() -> None:
    a = np.ones((4, 4), dtype=np.float64)
    v = np.ones((4, 4), dtype=bool)
    with pytest.raises(ValueError, match="Time mismatch"):
        compute_cross_source_snow_comparison(
            a,
            a,
            v,
            v,
            snow_mask_a=v,
            snow_mask_b=v,
            date_a_iso="2024-02-20",
            date_b_iso="2024-02-25",
            physical_equivalence_note="test",
        )

    # 1993 event predates MODIS & Sentinel -> PRE_SATELLITE_ERA_NOT_AVAILABLE
    hm_1993 = evaluate_historical_event_snow_match(
        event_id="av2ev_uzengili_1993",
        event_date_local="1993-01-18",
        event_year=1993,
        event_time_precision="EXACT_MINUTE",
        geometry_type="SETTLEMENT_CENTROID",
        dem_tile_id="N40E040",
    )
    assert hm_1993["modis_terra_archive_era"] is False
    assert hm_1993["sentinel2_archive_era"] is False
    assert hm_1993["snow_match_status"] == "PRE_SATELLITE_ERA_CONFIRMED"
    assert hm_1993["settlement_context_is_release_snow"] is False

    # 2009 event is in MODIS era, pre-Sentinel-2, without acquired pre-event scene
    hm_2009 = evaluate_historical_event_snow_match(
        event_id="av2ev_zigana_2009",
        event_date_local="2009-01-25",
        event_year=2009,
        event_time_precision="EXACT_DAY",
        geometry_type="ADMIN_PROVINCE_ONLY",
        dem_tile_id=None,
    )
    assert hm_2009["modis_terra_archive_era"] is True
    assert hm_2009["sentinel2_archive_era"] is False
    assert hm_2009["snow_match_status"] == "ARCHIVE_NOT_ACQUIRED"


def test_av3_58_read_only_api_endpoints_empty_and_503() -> None:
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

    av3_snow_routes = [
        "/api/v1/avalanche/snow/overview",
        "/api/v1/avalanche/snow/sources",
        "/api/v1/avalanche/snow/products",
        "/api/v1/avalanche/snow/scenes",
        "/api/v1/avalanche/snow/coverage",
        "/api/v1/avalanche/snow/observations",
        "/api/v1/avalanche/snow/cover",
        "/api/v1/avalanche/snow/climatology",
        "/api/v1/avalanche/snow/depth",
        "/api/v1/avalanche/snow/swe",
        "/api/v1/avalanche/snow/density",
        "/api/v1/avalanche/snow/anomalies",
        "/api/v1/avalanche/snow/elevation-bands",
        "/api/v1/avalanche/snow/snowline",
        "/api/v1/avalanche/snow/wet-snow",
        "/api/v1/avalanche/snow/source-comparisons",
        "/api/v1/avalanche/snow/historical-matches",
        "/api/v1/avalanche/snow/artifacts",
        "/api/v1/avalanche/snow/data-quality",
    ]

    schema = app.openapi()
    av_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/avalanche") and "get" in ops
    ]
    assert len(av_get_paths) >= 58
    for path in av3_snow_routes:
        assert path in av_get_paths
        assert set(schema["paths"][path].keys()) == {"get"}
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} -> {resp.status_code}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    async def _broken_dep():
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    for path in av3_snow_routes:
        assert client.get(path).status_code == 503


def test_av3_migration_av0004_chain_and_sql_guardrails() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "av_0004_snow_observations.py"
    )
    mig_sql = mig_py.with_suffix(".sql")
    assert mig_py.exists() and mig_sql.exists()

    py_text = mig_py.read_text(encoding="utf-8")
    assert 'revision = "av_0004_snow_observations"' in py_text
    assert 'down_revision = "av_0003_historical_inventory"' in py_text
    assert AVALANCHE_PHASE in {"AVALANCHE-3", "AVALANCHE-4", "AVALANCHE-5", "AVALANCHE-6", "AVALANCHE-7", "AVALANCHE-8"}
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
    assert "chk_av3_cov_null_when_zero_valid" in sql_text
    assert "chk_av3_swe_guards" in sql_text
    assert "chk_av3_sl_no_lowest_pixel_claim" in sql_text
    assert "chk_av3_s1_no_fake_debris" in sql_text
    assert "chk_av3_cmp_not_ground_truth" in sql_text
    assert "chk_av3_hm_settlement_not_release" in sql_text
