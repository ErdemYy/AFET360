"""MET-7 Türkiye Winter Weather, Snow, Blizzard, Freezing Rain, Fog, Visibility,
Atmospheric Dust & Avalanche Handoff Tests.

Separates synthetic analytical tests from API contract & readiness tests.
"""

from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.atmospheric_dust import (
    CAMS_DUST_SOURCE_REGISTRY,
    MET7_DUST_VARIABLE_REGISTRY,
    MET7_MAX_PILOT_TRANSFER_BYTES,
    Met7TransferBudgetTracker,
    check_cams_ads_access_readonly,
    classify_dust_evidence,
    compute_dust_to_total_aod_ratio,
)
from afet360_api.meteorology.convective_environments import (
    RawPressureLevelPoint,
    compute_freezing_level_analysis,
    normalize_pressure_level_profile,
)
from afet360_api.meteorology.winter_hazards import (
    MET7_CONCEPT_REGISTRY,
    MET7_HEAVY_SNOWFALL_THRESHOLDS,
    AvalancheMeteorologicalFeatureHandoff,
    assign_winter_season,
    classify_fog_and_visibility,
    compute_snow_depth_changes,
    compute_stull_wet_bulb_c,
    evaluate_blizzard_evidence,
    evaluate_freezing_rain_profile,
    evaluate_irregular_fog_episode,
    evaluate_rain_on_snow_and_freeze_thaw,
    evaluate_winter_hazard_readiness,
    normalize_ghcn_snow_record,
    normalize_isd_visibility,
    parse_isd_present_weather_field,
)
from afet360_api.operational.routes import operational_connection


def test_met7_taxonomy_ghcn_snow_units_trace_missing_depth_change_and_winter_season() -> (
    None
):
    assert len(MET7_CONCEPT_REGISTRY) == 26
    assert len(MET7_HEAVY_SNOWFALL_THRESHOLDS) == 4
    assert all(not t.is_official_mgm_warning for t in MET7_HEAVY_SNOWFALL_THRESHOLDS)

    # Native GHCN SNOW/SNWD is mm -> normalized cm
    rec_meas = normalize_ghcn_snow_record(
        station_id="TUM00017099",
        observation_date=date(2016, 1, 25),
        element="SNWD",
        raw_value_str="1369",
        attributes_str=",,S",
    )
    assert rec_meas.record_status == "VALID_MEASURED"
    assert rec_meas.value_cm == 136.9
    assert rec_meas.is_swe_or_liquid_precip is False

    rec_zero = normalize_ghcn_snow_record(
        station_id="TUM00017099",
        observation_date=date(2024, 1, 10),
        element="SNOW",
        raw_value_str="0",
        attributes_str=",,S",
    )
    assert rec_zero.record_status == "VALID_ZERO"
    assert rec_zero.value_cm == 0.0

    rec_missing = normalize_ghcn_snow_record(
        station_id="TUM00017099",
        observation_date=date(2024, 1, 11),
        element="SNOW",
        raw_value_str="",
    )
    assert rec_missing.record_status == "MISSING"
    assert rec_missing.value_cm is None

    rec_trace = normalize_ghcn_snow_record(
        station_id="TUM00017099",
        observation_date=date(2024, 1, 12),
        element="SNOW",
        raw_value_str="0",
        attributes_str="T,,S",
    )
    assert rec_trace.record_status == "TRACE_OBSERVATION"

    rec_qflag = normalize_ghcn_snow_record(
        station_id="TUM00017099",
        observation_date=date(2024, 1, 13),
        element="SNWD",
        raw_value_str="500",
        attributes_str=",W,S",
    )
    assert rec_qflag.record_status == "REJECTED_QUALITY_FLAG"
    assert rec_qflag.value_cm is None

    # Snow depth change semantics: NEVER snowfall or SWE
    d1 = normalize_ghcn_snow_record(
        station_id="ST1",
        observation_date=date(2024, 1, 1),
        element="SNWD",
        raw_value_str="100",
    )
    d2 = normalize_ghcn_snow_record(
        station_id="ST1",
        observation_date=date(2024, 1, 2),
        element="SNWD",
        raw_value_str="250",
    )
    changes = compute_snow_depth_changes([d1, d2])
    assert len(changes) == 1
    assert changes[0].depth_change_cm == 15.0
    assert changes[0].implies_snowfall_or_swe is False
    assert changes[0].implies_pure_melt is False

    # Cross-year winter season: Dec 2023 belongs to DJF_2024; Jan 2021 is PARTIAL_BOUNDARY
    s_dec = assign_winter_season(
        date(2023, 12, 20), period_start_year=2021, period_end_year=2025
    )
    assert s_dec.season_label == "DJF_2024"
    assert s_dec.boundary_status == "COMPLETE_WINDOW"
    s_jan_start = assign_winter_season(
        date(2021, 1, 15), period_start_year=2021, period_end_year=2025
    )
    assert s_jan_start.boundary_status == "PARTIAL_BOUNDARY"


def test_met7_present_weather_code_separation_visibility_fog_and_blizzard() -> None:
    # CRITICAL: WMO 4677 MW 67 = FREEZING_RAIN vs WMO 4680 AW 67 = MIXED_RAIN_SNOW!
    mw67 = parse_isd_present_weather_field(
        station_id="17155099999",
        observation_time_utc="2023-03-13T02:00:00+00:00",
        raw_field_name="MW1",
        raw_value="67,1",
    )
    aw67 = parse_isd_present_weather_field(
        station_id="17020099999",
        observation_time_utc="2024-11-23T23:00:00+00:00",
        raw_field_name="AW1",
        raw_value="67,1",
    )
    assert mw67.code_system == "WMO_4677_MANUAL_MW"
    assert mw67.normalized_phenomenon == "FREEZING_RAIN"
    assert aw67.code_system == "WMO_4680_AUTOMATED_AW"
    assert aw67.normalized_phenomenon == "MIXED_RAIN_SNOW"

    # Unknown weather code NEVER interpreted as no weather
    unk = parse_isd_present_weather_field(
        station_id="17155099999",
        observation_time_utc="2024-01-01T00:00:00+00:00",
        raw_field_name="MW1",
        raw_value="99,1",
    )
    assert unk.is_unknown_code is True
    assert unk.normalized_phenomenon == "UNKNOWN_OR_UNMAPPED_WEATHER_CODE"

    # Visibility sentinel, sensor cap & low-vis thresholds
    v_miss = normalize_isd_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_vis="999999,9,9,9",
    )
    assert v_miss.status == "MISSING_SENTINEL"
    assert v_miss.visibility_m is None

    v_cap = normalize_isd_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T01:00:00Z",
        raw_vis="030000,1,9,9",
        known_sensor_cap_m=30000,
    )
    assert v_cap.status == "RIGHT_CENSORED_SENSOR_CAP"
    assert v_cap.cap_evidence == "PROVIDER_DOCUMENTED_CAP"

    v_low = normalize_isd_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T02:00:00Z",
        raw_vis="000150,1,9,9",
    )
    assert (
        v_low.below_1000m
        and v_low.below_500m
        and v_low.below_200m
        and not v_low.below_50m
    )
    assert v_low.cause_inferred_from_visibility is False

    # Fog observation vs thermodynamic environment vs non-fog low visibility
    f_env = classify_fog_and_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T03:00:00Z",
        visibility_m=8000,
        temp_2m_c=4.0,
        dewpoint_2m_c=3.0,
        present_weather_phenomenon=None,
    )
    assert f_env.classification == "THERMODYNAMIC_FOG_FAVORABLE_ENVIRONMENT"
    assert f_env.is_observed_fog_event is False

    f_snow_vis = classify_fog_and_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T04:00:00Z",
        visibility_m=400,
        temp_2m_c=-2.0,
        dewpoint_2m_c=-2.5,
        present_weather_phenomenon="SNOWFALL",
    )
    assert f_snow_vis.classification == "LOW_VISIBILITY_NON_FOG_CAUSE"
    assert f_snow_vis.is_observed_fog_event is False

    f_qc = classify_fog_and_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T05:00:00Z",
        visibility_m=5000,
        temp_2m_c=2.0,
        dewpoint_2m_c=4.5,
    )
    assert f_qc.classification == "PHYSICAL_QC_CONFLICT_TD_GT_T"

    # Irregular fog episode duration NOT claimed across 6-hour gap
    ep = evaluate_irregular_fog_episode(
        "S1",
        [
            datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 6, 0, tzinfo=timezone.utc),
        ],
    )
    assert ep.temporal_support_class == "IRREGULAR_FOG_OBSERVATION_SEQUENCE"
    assert ep.supported_continuous_duration_hours is None

    # Blizzard: strong wind + cold without snow -> NO_BLIZZARD_EVIDENCE
    b_nosnow = evaluate_blizzard_evidence(
        station_id="S1",
        observation_time_utc="2024-01-01T06:00:00Z",
        present_weather_phenomenon=None,
        wind_speed_ms=22.0,
        visibility_m=300,
        temp_2m_c=-10.0,
    )
    assert b_nosnow.evidence_class == "NO_BLIZZARD_EVIDENCE"

    b_cand = evaluate_blizzard_evidence(
        station_id="S1",
        observation_time_utc="2024-01-01T07:00:00Z",
        present_weather_phenomenon="BLOWING_SNOW",
        wind_speed_ms=18.0,
        visibility_m=300,
        temp_2m_c=-8.0,
    )
    assert b_cand.evidence_class == "BLIZZARD_CANDIDATE"
    assert b_cand.is_official_mgm_threshold is False


def test_met7_freezing_rain_warm_nose_wet_bulb_dust_avalanche_and_budget() -> None:
    # Warm nose profile: surface -2 C, elevated +3 C at 1000 m, -5 C at 2500 m
    prof = normalize_pressure_level_profile(
        source_dataset_id="syn",
        source_revision="v1",
        entity_id="syn:WARMNOSE",
        latitude=39.4,
        longitude=30.0,
        valid_time_utc="2024-11-26T06:00:00+00:00",
        terrain_elevation_m=0.0,
        surface_2m_temp_c=-2.0,
        raw_levels=[
            RawPressureLevelPoint(
                pressure_hpa=950.0, geopotential_height_m=500.0, temperature_c=-1.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=900.0, geopotential_height_m=1000.0, temperature_c=3.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=850.0, geopotential_height_m=1500.0, temperature_c=1.0
            ),
            RawPressureLevelPoint(
                pressure_hpa=750.0, geopotential_height_m=2500.0, temperature_c=-5.0
            ),
        ],
        is_synthetic=True,
    )
    fz = compute_freezing_level_analysis(prof)
    fr = evaluate_freezing_rain_profile(
        fz, surface_temp_c=-2.0, precipitation_evidence=True
    )
    assert fr.classification == "FREEZING_RAIN_FAVORABLE_THERMAL_PROFILE"
    assert fr.has_elevated_warm_nose is True
    assert fr.is_verified_ground_freezing_rain is False

    # Stull wet-bulb vs out-of-range
    wb_ok = compute_stull_wet_bulb_c(5.0, 80.0)
    assert wb_ok.status == "COMPUTED_EMPIRICAL_APPROXIMATION"
    assert wb_ok.wet_bulb_c is not None and wb_ok.wet_bulb_c < 5.0
    assert wb_ok.is_dry_bulb_zero_equivalent is False

    wb_oob = compute_stull_wet_bulb_c(-30.0, 80.0)
    assert wb_oob.status == "NOT_VALIDATED_OUT_OF_RANGE"
    assert wb_oob.wet_bulb_c is None

    # Dust AOD ratio guards & CAMS registry
    assert len(CAMS_DUST_SOURCE_REGISTRY) >= 6
    assert len(MET7_DUST_VARIABLE_REGISTRY) == 11
    r_zero = compute_dust_to_total_aod_ratio(
        dust_model_id="eac4",
        total_model_id="eac4",
        dust_valid_time_utc="2024-04-30T09:00:00Z",
        total_valid_time_utc="2024-04-30T09:00:00Z",
        dust_grid_id="0.75deg",
        total_grid_id="0.75deg",
        dust_aod_550nm=0.0,
        total_aod_550nm=0.0,
    )
    assert r_zero.status == "UNDEFINED_ZERO_TOTAL_AOD"

    r_bad = compute_dust_to_total_aod_ratio(
        dust_model_id="eac4",
        total_model_id="eac4",
        dust_valid_time_utc="2024-04-30T09:00:00Z",
        total_valid_time_utc="2024-04-30T09:00:00Z",
        dust_grid_id="0.75deg",
        total_grid_id="0.75deg",
        dust_aod_550nm=0.8,
        total_aod_550nm=0.5,
    )
    assert r_bad.status == "PHYSICAL_CONFLICT_DUST_GT_TOTAL"

    de = classify_dust_evidence(
        entity_id="isd:17098199999",
        valid_time_utc="2024-04-30T09:50:00Z",
        observed_dust_weather_code=True,
        modeled_dust_aod_elevated=False,
        satellite_aod_elevated=False,
    )
    assert de.evidence_class == "OBSERVED_DUST_WEATHER_REPORT"
    assert de.source_region_attributed is False

    ads_status = check_cams_ads_access_readonly()
    assert ads_status.pm10_substituted_as_dust is False

    # Rain-on-snow & freeze-thaw + Avalanche handoff
    ros = evaluate_rain_on_snow_and_freeze_thaw(
        entity_id="TUM00017099",
        observation_date=date(2024, 3, 10),
        snowpack_depth_cm=40.0,
        precipitation_mm=12.0,
        precipitation_phase_is_liquid=None,
        tmax_c=4.0,
        tmin_c=-3.0,
    )
    assert ros.rain_on_snow_status == "PRECIP_ON_SNOW_PHASE_UNKNOWN"
    assert ros.freeze_thaw_favorable_day is True
    assert ros.actual_freeze_thaw_cycle_count is None

    handoff = AvalancheMeteorologicalFeatureHandoff(
        entity_id="TUM00017099",
        valid_date=date(2024, 3, 10),
        snow_depth_cm=40.0,
    )
    assert handoff.snow_water_equivalent_mm is None
    assert handoff.avalanche_susceptibility_score is None
    assert handoff.snowpack_stability_verified is False

    # MET-7 50 MiB budget cap enforcement
    tracker = Met7TransferBudgetTracker()
    assert tracker.separate_from_met3_era5_ledger is True
    with pytest.raises(ValueError, match="budget exceeded"):
        tracker.record_transfer(MET7_MAX_PILOT_TRANSFER_BYTES + 1)

    readiness = evaluate_winter_hazard_readiness()
    assert len(readiness) == 6
    assert all(
        r.model_status == "MODEL_NOT_TRAINED" and r.negative_label_count == 0
        for r in readiness
    )


def test_met7_16_readonly_api_endpoints_and_empty_db_honesty() -> None:
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db() -> object:
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")

    defs = client.get("/api/v1/meteorology/winter/definitions")
    assert defs.status_code == 200
    assert defs.json()["concept_count"] == 26
    assert defs.json()["official_warning"] is False

    db_paths = (
        "/api/v1/meteorology/winter/overview",
        "/api/v1/meteorology/winter/snowfall",
        "/api/v1/meteorology/winter/snow-depth",
        "/api/v1/meteorology/winter/snow-episodes",
        "/api/v1/meteorology/winter/blizzard",
        "/api/v1/meteorology/winter/freezing-rain",
        "/api/v1/meteorology/winter/precipitation-phase",
        "/api/v1/meteorology/atmosphere/visibility",
        "/api/v1/meteorology/atmosphere/fog",
        "/api/v1/meteorology/atmosphere/present-weather",
        "/api/v1/meteorology/atmosphere/dust",
        "/api/v1/meteorology/atmosphere/dust/cases",
        "/api/v1/meteorology/winter/avalanche-readiness",
        "/api/v1/meteorology/winter/coverage",
        "/api/v1/meteorology/winter/quality",
    )
    for path in db_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )

    async def _empty_db() -> object:
        mock_conn = AsyncMock()
        scalar_res = MagicMock()
        scalar_res.scalar_one.return_value = 0
        mock_conn.execute.return_value = scalar_res
        yield mock_conn

    app.dependency_overrides[operational_connection] = _empty_db
    ov = client.get("/api/v1/meteorology/winter/overview")
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["database_status"] == "CONNECTED_EMPTY"
    assert ov_data["persisted_snow_summaries"] == 0
    assert ov_data["model_status"] == "MODEL_NOT_TRAINED"
    assert ov_data["negative_label_count"] == 0
    assert ov_data["avalanche_susceptibility_score"] is None

    dust = client.get("/api/v1/meteorology/atmosphere/dust")
    assert dust.status_code == 200
    assert dust.json()["availability_status"] == "METADATA_ONLY"
    assert dust.json()["persisted_dust_assets"] == 0

    av = client.get("/api/v1/meteorology/winter/avalanche-readiness")
    assert av.status_code == 200
    assert av.json()["avalanche_susceptibility_score"] is None
    assert av.json()["snowpack_stability_verified"] is False


def test_met7r_scientific_qa_hardening_continuity_bias_qc_and_censoring() -> None:
    from afet360_api.meteorology.winter_hazards import (
        deduplicate_observation_phenomena,
        evaluate_snow_reporting_bias,
    )

    # 1. Fog continuity: 1h gap between point SYNOP reports without verified continuous support -> FOG_CONTINUITY_UNKNOWN!
    ep_unknown = evaluate_irregular_fog_episode(
        "17050099999",
        [
            datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc),
            datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc),  # duplicate
        ],
    )
    assert ep_unknown.temporal_support_class == "FOG_CONTINUITY_UNKNOWN"
    assert ep_unknown.supported_continuous_duration_hours is None
    assert ep_unknown.duplicate_timestamp_count == 1
    assert ep_unknown.report_span_hours == 1.0

    # Naive timestamp rejected
    with pytest.raises(ValueError, match="timezone-aware"):
        evaluate_irregular_fog_episode("17050099999", [datetime(2024, 1, 1, 0, 0)])

    # 2. Snow depth changes: mixed station_id rejected, conflicting duplicate excluded
    r_a = normalize_ghcn_snow_record(
        station_id="ST_A",
        observation_date=date(2024, 1, 1),
        element="SNWD",
        raw_value_str="100",
    )
    r_b = normalize_ghcn_snow_record(
        station_id="ST_B",
        observation_date=date(2024, 1, 2),
        element="SNWD",
        raw_value_str="200",
    )
    with pytest.raises(ValueError, match="single station_id"):
        compute_snow_depth_changes([r_a, r_b])

    r_dup1 = normalize_ghcn_snow_record(
        station_id="ST_A",
        observation_date=date(2024, 1, 2),
        element="SNWD",
        raw_value_str="200",
    )
    r_dup2 = normalize_ghcn_snow_record(
        station_id="ST_A",
        observation_date=date(2024, 1, 2),
        element="SNWD",
        raw_value_str="250",
    )
    assert compute_snow_depth_changes([r_a, r_dup1, r_dup2]) == ()

    # 3. Malformed numeric & NaN/Inf separated from INVALID_NEGATIVE
    assert (
        normalize_ghcn_snow_record(
            station_id="ST_A",
            observation_date=date(2024, 1, 3),
            element="SNOW",
            raw_value_str="ABC",
        ).record_status
        == "MALFORMED_NUMERIC"
    )
    assert (
        normalize_ghcn_snow_record(
            station_id="ST_A",
            observation_date=date(2024, 1, 4),
            element="SNOW",
            raw_value_str="NaN",
        ).record_status
        == "INVALID_NON_FINITE"
    )

    # 4. Snow reporting bias: 0 measured zeros with missing days -> EVENT_ONLY_REPORTING_BIAS_SUSPECTED
    bias = evaluate_snow_reporting_bias(
        period_label="BASELINE_1991_2020",
        expected_station_days=100000,
        unique_valid_station_days=18644,
        measured_zero_days=0,
        positive_snow_depth_days=18644,
        trace_records=0,
        rejected_records=200,
        duplicate_records=0,
    )
    assert bias.reporting_bias_status == "EVENT_ONLY_REPORTING_BIAS_SUSPECTED"
    assert bias.full_period_snow_cover_fraction_eligible is False

    # 5. Present-weather QC, AU compound structure, FOG_DISTANCE & deduplication
    au_rec = parse_isd_present_weather_field(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_field_name="AU1",
        raw_value="0,0,02,0,0,1",
    )
    assert au_rec.scientific_eligibility == "UNSUPPORTED_FIELD_STRUCTURE"

    bad_qc = parse_isd_present_weather_field(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_field_name="MW1",
        raw_value="45,3",
    )
    assert bad_qc.scientific_eligibility == "REJECTED_QUALITY_FLAG"

    fog_dist = classify_fog_and_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        visibility_m=5000,
        temp_2m_c=2.0,
        dewpoint_2m_c=1.0,
        present_weather_phenomenon="FOG_DISTANCE",
    )
    assert fog_dist.classification == "OBSERVED_FOG_IN_DISTANCE"
    assert fog_dist.is_observed_fog_event is False

    p1 = parse_isd_present_weather_field(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_field_name="MW1",
        raw_value="45,1",
    )
    p2 = parse_isd_present_weather_field(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_field_name="MW2",
        raw_value="45,1",
    )
    assert len(deduplicate_observation_phenomena([p1, p2])) == 1

    # 6. Visibility without documented cap NOT hardcoded as censored; QC 9 -> UNASSESSED_QC
    v_nocap = normalize_isd_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_vis="030000,1,9,9",
    )
    assert v_nocap.status == "VALID_MEASURED"
    assert v_nocap.cap_evidence == "UNVERIFIED_NO_CAP_METADATA"
    v_qc9 = normalize_isd_visibility(
        station_id="S1",
        observation_time_utc="2024-01-01T00:00:00Z",
        raw_vis="005000,9,9,9",
    )
    assert v_qc9.scientific_eligibility == "UNASSESSED_QC"

    # 7. Blizzard: duration >= 3h WITHOUT continuous_coincident_support_verified stays BLIZZARD_CANDIDATE
    b_unver = evaluate_blizzard_evidence(
        station_id="S1",
        observation_time_utc="2024-01-01T07:00:00Z",
        present_weather_phenomenon="BLOWING_SNOW",
        wind_speed_ms=18.0,
        visibility_m=300,
        continuous_duration_hours=4.0,
        continuous_coincident_support_verified=False,
    )
    assert b_unver.evidence_class == "BLIZZARD_CANDIDATE"

    # 8. Dust AOD: wavelength mismatch rejected
    r_wl = compute_dust_to_total_aod_ratio(
        dust_model_id="eac4",
        total_model_id="eac4",
        dust_valid_time_utc="2024-04-30T09:00:00Z",
        total_valid_time_utc="2024-04-30T09:00:00Z",
        dust_grid_id="0.75deg",
        total_grid_id="0.75deg",
        dust_aod_550nm=0.2,
        total_aod_550nm=0.4,
        dust_wavelength_nm=550.0,
        total_wavelength_nm=670.0,
    )
    assert r_wl.status == "INCOMPATIBLE_METADATA"
