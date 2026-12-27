-- AVALANCHE-5: Dynamic Meteorological Trigger Research Engine Schema
-- Additive migration on top of av_0005_release_susceptibility (56 -> 68 avalanche tables).
-- Strictly 0 BYTEA columns; afet360_app receives USAGE and SELECT ONLY.

-- 1. Meteorological Source Revisions
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_source_revisions (
    source_revision_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL,
    source_class VARCHAR(64) NOT NULL,
    dataset_name VARCHAR(256) NOT NULL,
    doi VARCHAR(128),
    provider_request_id VARCHAR(128),
    acquisition_status VARCHAR(64) NOT NULL,
    downloaded_bytes BIGINT NOT NULL DEFAULT 0,
    artifact_sha256 VARCHAR(64),
    grid_fingerprint VARCHAR(64),
    temporal_start_utc TIMESTAMPTZ,
    temporal_end_utc TIMESTAMPTZ,
    retrieved_at_utc TIMESTAMPTZ,
    method_version VARCHAR(64) NOT NULL,
    scientific_limitations TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 2. Hourly Weather Observations (Pilot / Station Research Series)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_hourly_observations (
    observation_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    grid_cell_id VARCHAR(64) NOT NULL,
    t2m_c DOUBLE PRECISION,
    d2m_c DOUBLE PRECISION,
    u10_ms DOUBLE PRECISION,
    v10_ms DOUBLE PRECISION,
    tp_hourly_mm DOUBLE PRECISION,
    sf_we_hourly_mm DOUBLE PRECISION,
    swe_mm DOUBLE PRECISION,
    snow_depth_cm DOUBLE PRECISION,
    snow_density_kg_m3 DOUBLE PRECISION,
    smlt_hourly_mm DOUBLE PRECISION,
    snow_cover_pct DOUBLE PRECISION,
    surface_pressure_pa DOUBLE PRECISION,
    deaccumulation_status VARCHAR(64) NOT NULL,
    is_downscaling_model BOOLEAN NOT NULL DEFAULT FALSE,
    native_resolution_preserved BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 3. Snowfall Accumulation Windows (SF_WE_6/12/24/48/72H mm WE; strictly separate from HN cm)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_snowfall_windows (
    window_record_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    window_end_utc TIMESTAMPTZ NOT NULL,
    sf_we_6h_mm DOUBLE PRECISION,
    sf_we_12h_mm DOUBLE PRECISION,
    sf_we_24h_mm DOUBLE PRECISION,
    sf_we_48h_mm DOUBLE PRECISION,
    sf_we_72h_mm DOUBLE PRECISION,
    hn_24h_cm DOUBLE PRECISION,
    hn_readiness_status VARCHAR(96) NOT NULL,
    fixed_slr_used BOOLEAN NOT NULL DEFAULT FALSE,
    completeness_status VARCHAR(64) NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. Temperature Transitions, Rapid Warming & Freeze-Thaw Context
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_temperature_transitions (
    transition_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    t2m_min_c DOUBLE PRECISION,
    t2m_max_c DOUBLE PRECISION,
    max_dt_6h_c DOUBLE PRECISION,
    max_dt_12h_c DOUBLE PRECISION,
    max_dt_24h_c DOUBLE PRECISION,
    rapid_warming_24h_hours INTEGER NOT NULL DEFAULT 0,
    zero_c_crossing_count INTEGER NOT NULL DEFAULT 0,
    freeze_thaw_transition_count INTEGER NOT NULL DEFAULT 0,
    positive_degree_hours_c_h DOUBLE PRECISION,
    negative_degree_hours_c_h DOUBLE PRECISION,
    max_warm_spell_hours INTEGER NOT NULL DEFAULT 0,
    max_sustained_subzero_hours INTEGER NOT NULL DEFAULT 0,
    t2m_is_not_snow_surface_temp BOOLEAN NOT NULL DEFAULT TRUE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 5. Hourly Wind Observations Summary
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_wind_observations (
    wind_summary_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    valid_hour_count INTEGER NOT NULL DEFAULT 0,
    calm_hour_count INTEGER NOT NULL DEFAULT 0,
    mean_wind_speed_ms DOUBLE PRECISION,
    max_hourly_wind_speed_ms DOUBLE PRECISION,
    hours_ge_high_wind_threshold INTEGER NOT NULL DEFAULT 0,
    max_sustained_high_wind_hours INTEGER NOT NULL DEFAULT 0,
    circular_mean_wind_from_deg DOUBLE PRECISION,
    circular_direction_variability DOUBLE PRECISION,
    grid_wind_is_not_local_slope_wind BOOLEAN NOT NULL DEFAULT TRUE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 6. Wind-Snow Transport Environment Indicators
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_wind_snow_indicators (
    wind_snow_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    indicator_status VARCHAR(96) NOT NULL,
    indicator_score_0_1 DOUBLE PRECISION,
    matched_sx_azimuth_key VARCHAR(32),
    azimuth_mismatch_deg DOUBLE PRECISION,
    sx_mean_deg DOUBLE PRECISION,
    actual_wind_loading_status VARCHAR(64) NOT NULL DEFAULT 'ACTUAL_WIND_LOADING_NOT_VALIDATED',
    actual_wind_loading_validated BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 7. Rain-on-Snow Research Episodes
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_rain_on_snow_episodes (
    ros_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    ros_status VARCHAR(96) NOT NULL,
    ros_episode_hours INTEGER NOT NULL DEFAULT 0,
    max_hourly_rain_proxy_mm DOUBLE PRECISION,
    total_rain_proxy_mm DOUBLE PRECISION,
    pre_interval_swe_mm DOUBLE PRECISION,
    physical_inconsistency_count INTEGER NOT NULL DEFAULT 0,
    ros_is_not_avalanche_proof BOOLEAN NOT NULL DEFAULT TRUE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. Dynamic Trigger Research Indicators (6 Separate Components + Fail-Closed Compound)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_dynamic_indicators (
    indicator_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_revision_id VARCHAR(128) NOT NULL,
    new_snow_loading_score DOUBLE PRECISION,
    wind_snow_transport_score DOUBLE PRECISION,
    rapid_warming_score DOUBLE PRECISION,
    freeze_thaw_score DOUBLE PRECISION,
    rain_on_snow_score DOUBLE PRECISION,
    snowmelt_score DOUBLE PRECISION,
    compound_status VARCHAR(64) NOT NULL,
    compound_research_score_0_1 DOUBLE PRECISION,
    missing_components_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    silent_weight_redistribution BOOLEAN NOT NULL DEFAULT FALSE,
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_PARAMETER_SET_NOT_CALIBRATED',
    is_event_probability BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 9. PRA-Weather Spatial Crosswalk (AV-4R PRA Polygons <-> Native ERA5-Land Grid)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_pra_weather_crosswalk (
    crosswalk_id VARCHAR(128) PRIMARY KEY,
    pra_candidate_id VARCHAR(64) NOT NULL,
    pilot_id VARCHAR(64) NOT NULL,
    meteo_grid_id VARCHAR(64) NOT NULL,
    intersecting_area_m2 DOUBLE PRECISION NOT NULL,
    native_meteo_resolution_deg DOUBLE PRECISION NOT NULL DEFAULT 0.1,
    source_timestamp_utc TIMESTAMPTZ,
    static_pra_revision VARCHAR(64) NOT NULL,
    dynamic_trigger_revision VARCHAR(64) NOT NULL,
    is_downscaling_model BOOLEAN NOT NULL DEFAULT FALSE,
    native_resolution_preserved BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 10. Historical Event Matching (AV-2R 11 Canonical Events; Pre-Event Only)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_historical_matches (
    match_id VARCHAR(128) PRIMARY KEY,
    canonical_event_id VARCHAR(64) NOT NULL,
    event_name VARCHAR(256) NOT NULL,
    province_code VARCHAR(16),
    geometry_type VARCHAR(64) NOT NULL,
    temporal_precision VARCHAR(64) NOT NULL,
    event_time_start_utc TIMESTAMPTZ,
    matched_episode_id VARCHAR(64),
    pre_event_only_enforced BOOLEAN NOT NULL DEFAULT TRUE,
    post_event_leakage_used BOOLEAN NOT NULL DEFAULT FALSE,
    validation_support_status VARCHAR(64) NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    negative_label_count INTEGER NOT NULL DEFAULT 0,
    reason TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 11. Strict As-Of Temporal Provenance
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_temporal_provenance (
    provenance_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL,
    source_class VARCHAR(64) NOT NULL,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    valid_start_utc TIMESTAMPTZ NOT NULL,
    valid_end_utc TIMESTAMPTZ NOT NULL,
    publication_time_utc TIMESTAMPTZ,
    revision_available_time_utc TIMESTAMPTZ,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    information_cutoff_utc TIMESTAMPTZ NOT NULL,
    data_vintage_id VARCHAR(128) NOT NULL,
    temporal_leakage_detected BOOLEAN NOT NULL DEFAULT FALSE,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    eligibility_reason VARCHAR(128) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 12. Dynamic Data Quality & 81-Province Sufficiency
CREATE TABLE IF NOT EXISTS avalanche.avalanche_trigger_data_quality (
    quality_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    province_code VARCHAR(16),
    province_name VARCHAR(128),
    dem_coverage_pct DOUBLE PRECISION,
    pra_coverage_pct DOUBLE PRECISION,
    monthly_snow_context_available BOOLEAN NOT NULL DEFAULT FALSE,
    hourly_t2m_available BOOLEAN NOT NULL DEFAULT FALSE,
    hourly_sf_we_available BOOLEAN NOT NULL DEFAULT FALSE,
    hourly_wind_available BOOLEAN NOT NULL DEFAULT FALSE,
    rain_on_snow_support_available BOOLEAN NOT NULL DEFAULT FALSE,
    direct_high_elevation_obs_available BOOLEAN NOT NULL DEFAULT FALSE,
    snowpack_stratigraphy_available BOOLEAN NOT NULL DEFAULT FALSE,
    dynamic_trigger_eligibility VARCHAR(64) NOT NULL,
    qa_details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- Strictly USAGE + SELECT-only permissions for afet360_app on all 12 new AV-5 tables
GRANT USAGE ON SCHEMA avalanche TO afet360_app;
GRANT SELECT ON
    avalanche.avalanche_trigger_source_revisions,
    avalanche.avalanche_trigger_hourly_observations,
    avalanche.avalanche_trigger_snowfall_windows,
    avalanche.avalanche_trigger_temperature_transitions,
    avalanche.avalanche_trigger_wind_observations,
    avalanche.avalanche_trigger_wind_snow_indicators,
    avalanche.avalanche_trigger_rain_on_snow_episodes,
    avalanche.avalanche_trigger_dynamic_indicators,
    avalanche.avalanche_trigger_pra_weather_crosswalk,
    avalanche.avalanche_trigger_historical_matches,
    avalanche.avalanche_trigger_temporal_provenance,
    avalanche.avalanche_trigger_data_quality
TO afet360_app;
