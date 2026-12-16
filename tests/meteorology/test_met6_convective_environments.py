"""MET-6 Severe Convective Storms, Tornado, Hail, Lightning & Atmospheric Environment Tests.

Separates synthetic analytical vertical-profile tests from API contract & readiness tests.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.convective_environments import (
    MET6_CONCEPT_REGISTRY,
    MET6_CONVECTIVE_VARIABLE_REGISTRY,
    MET6_REMOTE_SENSING_REGISTRY,
    FreezingLevelStatus,
    RawPressureLevelPoint,
    compute_agl_bulk_shear,
    compute_freezing_level_analysis,
    compute_pressure_level_shear_proxy_10m_500hpa,
    compute_srh_analysis,
    evaluate_convective_composites,
    evaluate_convective_hazard_readiness,
    geopotential_to_height_m,
    normalize_cape_cin_record,
    normalize_pressure_level_profile,
    wind_speed_dir_to_uv,
)
from afet360_api.operational.routes import operational_connection


def test_met6_taxonomy_registry_geopotential_and_mountain_exclusion() -> None:
    assert len(MET6_CONCEPT_REGISTRY) == 15
    assert len(MET6_CONVECTIVE_VARIABLE_REGISTRY) >= 16
    assert abs(geopotential_to_height_m(9806.65) - 1000.0) < 1e-3

    # Wind direction conversion: 270 deg (West wind blowing East) -> U = +10, V = 0
    u_w, v_w = wind_speed_dir_to_uv(10.0, 270.0)
    assert abs(u_w - 10.0) < 1e-3
    assert abs(v_w) < 1e-3

    # Mountainous terrain (terrain=1000 m MSL, p_sfc=895 hPa): 1000 & 950 hPa MUST be excluded!
    raw_mountain = [
        RawPressureLevelPoint(
            pressure_hpa=1000.0,
            geopotential_height_m=120.0,
            temperature_c=22.0,
            u_wind_ms=1.0,
            v_wind_ms=0.0,
        ),
        RawPressureLevelPoint(
            pressure_hpa=950.0,
            geopotential_height_m=560.0,
            temperature_c=19.0,
            u_wind_ms=2.0,
            v_wind_ms=0.0,
        ),
        RawPressureLevelPoint(
            pressure_hpa=850.0,
            geopotential_height_m=1500.0,
            temperature_c=12.0,
            u_wind_ms=5.0,
            v_wind_ms=2.0,
        ),
        RawPressureLevelPoint(
            pressure_hpa=700.0,
            geopotential_height_m=3100.0,
            temperature_c=2.0,
            u_wind_ms=12.0,
            v_wind_ms=4.0,
        ),
        RawPressureLevelPoint(
            pressure_hpa=500.0,
            geopotential_height_m=5700.0,
            temperature_c=-14.0,
            u_wind_ms=22.0,
            v_wind_ms=6.0,
        ),
    ]
    prof = normalize_pressure_level_profile(
        source_dataset_id="synthetic_fixture",
        source_revision="syn-v1",
        entity_id="syn:HIGHLAND",
        latitude=39.9,
        longitude=32.8,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=1000.0,
        surface_pressure_hpa=895.0,
        surface_10m_u_ms=2.0,
        surface_10m_v_ms=1.0,
        surface_2m_temp_c=16.0,
        raw_levels=raw_mountain,
        is_synthetic=True,
    )
    assert prof.below_ground_excluded_count == 2
    assert len(prof.above_ground_levels) == 3
    assert all(lvl.height_agl_m >= 0.0 for lvl in prof.above_ground_levels)
    # 500 hPa is only 4700 m AGL over 1000 m highland -> true 0-6 km AGL shear NOT supported,
    # whereas 10m-500hPa proxy IS computed and explicitly marked is_true_agl_shear=False!
    sh06 = compute_agl_bulk_shear(prof, layer="0_6KM")
    assert sh06.status == "INSUFFICIENT_VERTICAL_RESOLUTION"
    assert sh06.is_true_agl_shear is True

    prx = compute_pressure_level_shear_proxy_10m_500hpa(prof)
    assert prx.status == "COMPUTED"
    assert prx.is_true_agl_shear is False
    assert prx.metric_id == "bulk_shear_10m_500hpa_proxy"

    # Sparse 3-level profile MUST refuse SRH & 0-1 km shear!
    sh01 = compute_agl_bulk_shear(prof, layer="0_1KM")
    assert sh01.status in ("INSUFFICIENT_VERTICAL_RESOLUTION", "EXCESSIVE_VERTICAL_GAP")
    assert sh01.shear_magnitude_ms is None
    srh03 = compute_srh_analysis(prof, depth="0_3KM_AGL")
    assert srh03.status == "INSUFFICIENT_VERTICAL_RESOLUTION"
    assert srh03.srh_m2_s2 is None

    # Duplicate pressure level rejected
    with pytest.raises(ValueError, match="Duplicate pressure level"):
        normalize_pressure_level_profile(
            source_dataset_id="syn",
            source_revision="v1",
            entity_id="syn:DUP",
            latitude=40.0,
            longitude=32.0,
            valid_time_utc="2024-06-15T12:00:00+00:00",
            terrain_elevation_m=0.0,
            raw_levels=[
                RawPressureLevelPoint(pressure_hpa=500.0, geopotential_height_m=5600.0),
                RawPressureLevelPoint(pressure_hpa=500.0, geopotential_height_m=5650.0),
            ],
            is_synthetic=True,
        )


def test_met6_analytical_dense_profile_shear_srh_freezing_and_composites() -> None:
    # Dense 14-level synthetic turning hodograph (veering wind with height -> positive SRH!)
    heights = [
        200,
        500,
        800,
        1000,
        1500,
        2000,
        2500,
        3000,
        3500,
        4000,
        4500,
        5000,
        5500,
        6200,
    ]
    pressures = [990, 960, 930, 900, 850, 800, 750, 700, 650, 600, 550, 500, 460, 420]
    raw_dense: list[RawPressureLevelPoint] = []
    for z, p in zip(heights, pressures, strict=True):
        # Smooth clockwise-turning hodograph: southerlies near surface -> westerlies aloft
        frac = z / 6000.0
        u = 2.0 + 22.0 * frac
        v = 10.0 * (1.0 - abs(frac - 0.3))
        # Warm nose inversion creating MULTIPLE 0 degC crossings: +5 at 200m -> -1 at 1000m -> +2 at 2000m -> -15 at 6200m
        if z < 1000:
            t_c = 5.0 - 6.0 * (z / 1000.0)
        elif z <= 2000:
            t_c = -1.0 + 3.0 * ((z - 1000.0) / 1000.0)
        else:
            t_c = 2.0 - 17.0 * ((z - 2000.0) / 4200.0)
        raw_dense.append(
            RawPressureLevelPoint(
                pressure_hpa=float(p),
                geopotential_height_m=float(z),
                temperature_c=round(t_c, 2),
                u_wind_ms=round(u, 3),
                v_wind_ms=round(v, 3),
            )
        )

    prof = normalize_pressure_level_profile(
        source_dataset_id="synthetic_analytical",
        source_revision="syn-analytical-v1",
        entity_id="syn:HODOGRAPH",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-06-20T15:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_pressure_hpa=1010.0,
        surface_10m_u_ms=0.0,
        surface_10m_v_ms=8.0,
        surface_2m_temp_c=8.0,
        raw_levels=raw_dense,
        is_synthetic=True,
    )
    assert prof.vertical_support_0_6km_agl is True
    assert prof.vertical_support_0_1km_agl is True
    assert prof.vertical_support_srh is True

    sh06 = compute_agl_bulk_shear(prof, layer="0_6KM")
    sh01 = compute_agl_bulk_shear(prof, layer="0_1KM")
    assert (
        sh06.status == "COMPUTED"
        and sh06.shear_magnitude_ms is not None
        and sh06.shear_magnitude_ms > 20.0
    )
    assert (
        sh01.status == "COMPUTED"
        and sh01.shear_magnitude_ms is not None
        and sh01.shear_magnitude_ms > 4.0
    )

    fz = compute_freezing_level_analysis(prof)
    assert fz.status == FreezingLevelStatus.MULTIPLE_CROSSINGS
    assert len(fz.crossing_heights_agl_m) == 3
    assert fz.is_wet_bulb_zero is False
    assert fz.is_hail_size_predictor is False

    srh03 = compute_srh_analysis(prof, depth="0_3KM_AGL")
    srh01 = compute_srh_analysis(prof, depth="0_1KM_AGL")
    assert srh03.status == "COMPUTED_WITH_BUNKERS_ESTIMATE"
    assert srh03.srh_m2_s2 is not None and srh03.srh_m2_s2 > 0.0
    assert srh01.status == "COMPUTED_WITH_BUNKERS_ESTIMATE"
    assert srh03.storm_motion_verified_observed is False

    cape_rec = normalize_cape_cin_record(
        prof.profile_id,
        cape_j_kg=1800.0,
        cin_raw_j_kg=35.0,
        parcel_definition="MIXED_LAYER",
        cin_source_convention="POSITIVE_MAGNITUDE_J_PER_KG",
    )
    assert cape_rec.cin_signed_j_kg == -35.0
    assert cape_rec.cin_magnitude_j_kg == 35.0

    # Composites: LCL missing -> STP MUST be NOT_AVAILABLE (never invent default LCL!)
    comp = evaluate_convective_composites(
        prof.profile_id,
        cape_j_kg=cape_rec.cape_j_kg,
        cin_magnitude_j_kg=cape_rec.cin_magnitude_j_kg,
        shear_0_6km_ms=sh06.shear_magnitude_ms,
        srh_0_3km_m2_s2=srh03.srh_m2_s2,
        srh_0_1km_m2_s2=srh01.srh_m2_s2,
        lcl_height_agl_m=None,
    )
    assert comp.cape_x_shear_status == "AFET360_EXPLORATORY_PROXY"
    assert comp.scp_status == "AFET360_EXPLORATORY_PROXY"
    assert comp.stp_status == "NOT_AVAILABLE"
    assert comp.stp_value is None
    assert comp.calibrated_for_turkiye is False
    assert comp.tornado_probability is None
    assert comp.hail_size_cm is None


def test_met6_remote_sensing_coverage_and_hazard_readiness() -> None:
    rs = {r.source_id: r for r in MET6_REMOTE_SENSING_REGISTRY}
    assert rs["nasa_trmm_lis"].turkiye_coverage == "PARTIAL_SOUTHERN_TURKIYE_ONLY"
    assert rs["noaa_goes_glm"].turkiye_coverage == "OUT_OF_COVERAGE_AMERICAS"
    assert (
        rs["mgm_national_radar_and_lightning"].access_status == "BLOCKED_ACCESS_LICENSE"
    )

    readiness = {r.hazard: r for r in evaluate_convective_hazard_readiness()}
    assert set(readiness.keys()) == {
        "TORNADO",
        "HAIL",
        "LIGHTNING",
        "SEVERE_CONVECTIVE_STORM",
    }
    for rec in readiness.values():
        assert rec.model_status == "MODEL_NOT_TRAINED"
        assert rec.ml_readiness == "NOT_MODEL_READY"
        assert rec.negative_label_count == 0
        assert rec.official_warning is False


def test_met6_15_readonly_api_endpoints_and_empty_db_honesty() -> None:
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db():
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")

    defs = client.get("/api/v1/meteorology/convection/definitions")
    assert defs.status_code == 200
    assert defs.json()["concept_count"] == 15
    assert defs.json()["official_warning"] is False

    db_paths = (
        "/api/v1/meteorology/convection/overview",
        "/api/v1/meteorology/convection/cases",
        "/api/v1/meteorology/convection/cases/met6_case_01",
        "/api/v1/meteorology/convection/profiles",
        "/api/v1/meteorology/convection/profiles/prof_test",
        "/api/v1/meteorology/convection/instability",
        "/api/v1/meteorology/convection/wind-shear",
        "/api/v1/meteorology/convection/freezing-level",
        "/api/v1/meteorology/convection/helicity",
        "/api/v1/meteorology/convection/tornado-readiness",
        "/api/v1/meteorology/convection/hail-readiness",
        "/api/v1/meteorology/convection/lightning",
        "/api/v1/meteorology/convection/coverage",
        "/api/v1/meteorology/convection/quality",
    )
    for path in db_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )

    async def _empty_db():
        mock_conn = AsyncMock()
        scalar_res = MagicMock()
        scalar_res.scalar_one.return_value = 0
        mock_conn.execute.return_value = scalar_res
        yield mock_conn

    app.dependency_overrides[operational_connection] = _empty_db
    ov = client.get("/api/v1/meteorology/convection/overview")
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["database_status"] == "CONNECTED_EMPTY"
    assert ov_data["persisted_cases"] == 0
    assert ov_data["model_status"] == "MODEL_NOT_TRAINED"
    assert ov_data["negative_label_count"] == 0
    assert ov_data["calibrated_tornado_probability"] is None
    assert ov_data["predicted_hail_size_cm"] is None

    lt = client.get("/api/v1/meteorology/convection/lightning")
    assert lt.status_code == 200
    assert lt.json()["observed_flash_count"] is None
    assert lt.json()["availability_status"] == "METADATA_ONLY"


def test_met6r_provenance_elevation_integrity_and_cin_sign_conflict() -> None:
    from afet360_api.meteorology.convective_environments import (
        build_open_meteo_historical_forecast_provenance,
        run_elevation_sensitivity_analysis,
    )

    prov = build_open_meteo_historical_forecast_provenance(
        requested_latitude=40.9167,
        requested_longitude=38.3833,
        returned_latitude=40.9069,
        returned_longitude=38.4425,
        returned_elevation_m=1.0,
        valid_time_utc="2023-09-03T12:00:00+00:00",
        retrieved_at_utc="2026-12-16T00:00:00+00:00",
        source_revision="open-meteo-hist-fcst-2026-12-16",
    )
    assert prov.strict_as_of_eligible is False
    assert prov.independent_forecast_validation is False
    assert prov.actual_model_identity == "UNKNOWN_SEAMLESS_MULTI_MODEL_BEST_MATCH"
    assert prov.native_model_orography_m is None
    assert prov.forecast_initialized_at_utc is None

    # Geopotential vs geopotential_height conflict MUST raise ValueError
    with pytest.raises(ValueError, match="Geopotential/height inconsistency"):
        normalize_pressure_level_profile(
            source_dataset_id="syn",
            source_revision="v2",
            entity_id="syn:CONFLICT",
            latitude=40.0,
            longitude=32.0,
            valid_time_utc="2024-06-15T12:00:00+00:00",
            terrain_elevation_m=500.0,
            raw_levels=[
                RawPressureLevelPoint(
                    pressure_hpa=850.0,
                    geopotential_m2_s2=14709.98,  # 1500.0 m
                    geopotential_height_m=1600.0,  # 100 m mismatch!
                )
            ],
            is_synthetic=True,
        )

    # Naive timestamp rejected
    with pytest.raises(ValueError, match="timezone-aware"):
        normalize_pressure_level_profile(
            source_dataset_id="syn",
            source_revision="v2",
            entity_id="syn:NAIVE",
            latitude=40.0,
            longitude=32.0,
            valid_time_utc="2024-06-15T12:00:00",
            terrain_elevation_m=0.0,
            raw_levels=[
                RawPressureLevelPoint(pressure_hpa=850.0, geopotential_height_m=1500.0)
            ],
            is_synthetic=True,
        )

    # Non-monotonic height order flagged as QUALITY_CONFLICT and blocks shear
    prof_bad_h = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:NONMONO",
        latitude=40.0,
        longitude=32.0,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_10m_u_ms=1.0,
        surface_10m_v_ms=1.0,
        raw_levels=[
            RawPressureLevelPoint(
                pressure_hpa=900.0,
                geopotential_height_m=1000.0,
                u_wind_ms=5.0,
                v_wind_ms=0.0,
            ),
            RawPressureLevelPoint(
                pressure_hpa=850.0,
                geopotential_height_m=950.0,
                u_wind_ms=8.0,
                v_wind_ms=0.0,
            ),
        ],
        is_synthetic=True,
    )
    assert prof_bad_h.profile_integrity_status == "QUALITY_CONFLICT"
    assert any("NON_MONOTONIC_HEIGHT_ORDER" in c for c in prof_bad_h.quality_conflicts)
    assert (
        compute_agl_bulk_shear(prof_bad_h, layer="0_1KM").status == "QUALITY_CONFLICT"
    )

    # CIN sign conflict: positive value under NEGATIVE_J_PER_KG MUST NOT be coerced to 0!
    cin_conflict = normalize_cape_cin_record(
        "prof_cin_test",
        cape_j_kg=1200.0,
        cin_raw_j_kg=45.0,
        parcel_definition="MIXED_LAYER",
        cin_source_convention="NEGATIVE_J_PER_KG",
    )
    assert cin_conflict.cin_quality_status == "SOURCE_CONVENTION_CONFLICT"
    assert cin_conflict.availability_status == "SOURCE_CONVENTION_CONFLICT"
    assert cin_conflict.cin_signed_j_kg is None
    assert cin_conflict.cin_magnitude_j_kg is None

    # CIN=0 vs missing CIN strictly distinguished
    cin_zero = normalize_cape_cin_record(
        "prof_cin_zero",
        cape_j_kg=500.0,
        cin_raw_j_kg=0.0,
        parcel_definition="SURFACE_BASED",
        cin_source_convention="NEGATIVE_J_PER_KG",
    )
    assert cin_zero.cin_quality_status == "VALID_ZERO"
    cin_missing = normalize_cape_cin_record(
        "prof_cin_missing",
        cape_j_kg=500.0,
        cin_raw_j_kg=None,
        parcel_definition="PROVIDER_UNSPECIFIED",
    )
    assert cin_missing.cin_quality_status == "UNKNOWN_MISSING"
    assert cin_missing.composite_parcel_eligible is False

    # Elevation sensitivity analysis
    sens = run_elevation_sensitivity_analysis(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:SENS",
        latitude=39.4,
        longitude=30.0,
        valid_time_utc="2024-11-26T12:00:00+00:00",
        reference_elevation_m=974.0,
        offsets_m=(-100.0, 0.0, 100.0),
        raw_levels=[
            RawPressureLevelPoint(
                pressure_hpa=900.0, geopotential_height_m=1020.0, temperature_c=1.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=850.0, geopotential_height_m=1480.0, temperature_c=-2.0
            ),
        ],
        surface_2m_temp_c=1.5,
        is_synthetic=True,
    )
    assert len(sens) == 3
    assert sens[2].below_ground_excluded_count > sens[0].below_ground_excluded_count


def test_met6r_shear_lower_bound_gap_bunkers_degeneracy_analytical_srh_and_freezing() -> (
    None
):
    import math

    # 1. Missing 10m wind with lowest level at 500m AGL -> MUST refuse 0-6 km AGL shear!
    raw_no_sfc = [
        RawPressureLevelPoint(
            pressure_hpa=p,
            geopotential_height_m=float(z),
            u_wind_ms=10.0,
            v_wind_ms=5.0,
        )
        for p, z in [
            (950, 500),
            (850, 1500),
            (750, 2500),
            (650, 3500),
            (550, 4800),
            (450, 6200),
        ]
    ]
    prof_no_sfc = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:NO10M",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        raw_levels=raw_no_sfc,
        is_synthetic=True,
    )
    sh_no_sfc = compute_agl_bulk_shear(prof_no_sfc, layer="0_6KM")
    assert sh_no_sfc.status == "INSUFFICIENT_NEAR_SURFACE_SUPPORT"
    assert sh_no_sfc.shear_magnitude_ms is None
    assert sh_no_sfc.actual_lower_height_m == 500.0

    # 2. Excessive vertical gap (>1500m) -> EXCESSIVE_VERTICAL_GAP
    raw_gappy = [
        RawPressureLevelPoint(
            pressure_hpa=p, geopotential_height_m=float(z), u_wind_ms=5.0, v_wind_ms=2.0
        )
        for p, z in [(980, 200), (925, 700), (850, 1500), (500, 5500), (400, 7200)]
    ]
    prof_gappy = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:GAPPY",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_10m_u_ms=1.0,
        surface_10m_v_ms=1.0,
        raw_levels=raw_gappy,
        is_synthetic=True,
    )
    sh_gappy = compute_agl_bulk_shear(prof_gappy, layer="0_6KM")
    assert sh_gappy.status == "EXCESSIVE_VERTICAL_GAP"
    assert sh_gappy.shear_magnitude_ms is None

    # 3. Bunkers degeneracy (near-zero 0-6 km shear) -> BUNKERS_DEGENERATE_LOW_SHEAR (NO silent fallback!)
    heights = [
        200,
        500,
        800,
        1000,
        1500,
        2000,
        2500,
        3000,
        3500,
        4000,
        4500,
        5000,
        5500,
        6200,
    ]
    pressures = [990, 960, 930, 900, 850, 800, 750, 700, 650, 600, 550, 500, 460, 420]
    raw_flat = [
        RawPressureLevelPoint(
            pressure_hpa=float(p),
            geopotential_height_m=float(z),
            u_wind_ms=5.0,
            v_wind_ms=5.0,
        )
        for z, p in zip(heights, pressures, strict=True)
    ]
    prof_flat = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:DEGEN",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_10m_u_ms=5.0,
        surface_10m_v_ms=5.0,
        raw_levels=raw_flat,
        is_synthetic=True,
    )
    srh_degen = compute_srh_analysis(prof_flat, depth="0_3KM_AGL")
    assert srh_degen.status == "BUNKERS_DEGENERATE_LOW_SHEAR"
    assert (
        srh_degen.bunkers_motion_method == "UNDEFINED_NEAR_ZERO_SHEAR_FALLBACK_DISABLED"
    )
    assert srh_degen.srh_m2_s2 is None
    assert srh_degen.bunkers_rm_u_ms is None

    # 4. Analytical clockwise quarter-circle hodograph SRH sign verification (veering -> positive SRH!)
    raw_veer = []
    for z, p in zip(heights, pressures, strict=True):
        theta = (math.pi / 2.0) * min(1.0, z / 3000.0)
        raw_veer.append(
            RawPressureLevelPoint(
                pressure_hpa=float(p),
                geopotential_height_m=float(z),
                u_wind_ms=round(10.0 * math.sin(theta) + (0.002 * max(0, z - 3000)), 4),
                v_wind_ms=round(10.0 * math.cos(theta), 4),
            )
        )
    prof_veer = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:VEER",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-06-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_10m_u_ms=0.0,
        surface_10m_v_ms=10.0,
        raw_levels=raw_veer,
        is_synthetic=True,
    )
    srh_veer = compute_srh_analysis(prof_veer, depth="0_3KM_AGL")
    assert srh_veer.status == "COMPUTED_WITH_BUNKERS_ESTIMATE"
    assert srh_veer.srh_m2_s2 is not None and srh_veer.srh_m2_s2 > 100.0
    assert srh_veer.bunkers_mean_u_height_weighted_ms is not None
    assert srh_veer.bunkers_mean_u_arithmetic_ms is not None

    # 5. Freezing level: consecutive 0 degC levels -> ZERO_TEMPERATURE_LAYER (not double-counted!)
    prof_iso = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:ISOZERO",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-01-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_2m_temp_c=2.0,
        raw_levels=[
            RawPressureLevelPoint(
                pressure_hpa=950.0, geopotential_height_m=500.0, temperature_c=0.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=900.0, geopotential_height_m=1000.0, temperature_c=0.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=850.0, geopotential_height_m=1500.0, temperature_c=-3.0
            ),
        ],
        is_synthetic=True,
    )
    fz_iso = compute_freezing_level_analysis(prof_iso)
    assert fz_iso.status == FreezingLevelStatus.ZERO_TEMPERATURE_LAYER
    assert len(fz_iso.zero_temperature_layers) == 1
    assert fz_iso.zero_temperature_layers[0].thickness_m == 500.0
    assert len(fz_iso.crossings) == 0

    # 6. Missing surface temperature + all sampled levels < 0 -> SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN
    prof_nosfc_t = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v2",
        entity_id="syn:NOSFCT",
        latitude=40.0,
        longitude=30.0,
        valid_time_utc="2024-01-15T12:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_2m_temp_c=None,
        raw_levels=[
            RawPressureLevelPoint(
                pressure_hpa=850.0, geopotential_height_m=1500.0, temperature_c=-2.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=700.0, geopotential_height_m=3000.0, temperature_c=-10.0
            ),
        ],
        is_synthetic=True,
    )
    fz_nosfc = compute_freezing_level_analysis(prof_nosfc_t)
    assert (
        fz_nosfc.status
        == FreezingLevelStatus.SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN
    )
    assert fz_nosfc.surface_temperature_available is False

    # 7. Composite index: PROVIDER_UNSPECIFIED parcel -> NOT_ELIGIBLE_UNSPECIFIED_PARCEL
    comp_unspec = evaluate_convective_composites(
        "prof_unspec",
        cape_j_kg=1500.0,
        cin_magnitude_j_kg=20.0,
        shear_0_6km_ms=25.0,
        srh_0_3km_m2_s2=250.0,
        srh_0_1km_m2_s2=150.0,
        lcl_height_agl_m=800.0,
        parcel_definition="PROVIDER_UNSPECIFIED",
    )
    assert comp_unspec.scp_status == "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    assert comp_unspec.stp_status == "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    assert comp_unspec.ehi_status == "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    assert comp_unspec.scp_value is None
    assert comp_unspec.stp_value is None
