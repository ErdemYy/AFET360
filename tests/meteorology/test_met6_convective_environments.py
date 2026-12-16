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
    assert sh01.status == "INSUFFICIENT_VERTICAL_RESOLUTION"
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
    assert comp.cape_x_shear_status == "COMPUTED_RESEARCH_PROXY"
    assert comp.scp_status == "COMPUTED_RESEARCH_ONLY"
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
