-- MET-7 Türkiye Winter Weather, Snow, Blizzard, Freezing Rain, Fog, Visibility,
-- Atmospheric Dust & Avalanche Cross-Hazard Handoff Schema.
-- Additive migration on top of met_0006_convective_environments.
-- No BYTEA raster/NetCDF storage; afet360_app remains strictly SELECT-only.

CREATE TABLE meteorology.meteorology_snow_observation_summaries (
    summary_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL,
    element TEXT NOT NULL CHECK (element IN ('SNOW', 'SNWD')),
    period_label TEXT NOT NULL CHECK (period_label IN ('BASELINE_1991_2020', 'EVALUATION_2021_2025', 'FULL_1991_2025')),
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    units TEXT NOT NULL DEFAULT 'cm' CHECK (units = 'cm'),
    valid_observation_count INTEGER NOT NULL CHECK (valid_observation_count >= 0),
    missing_day_count INTEGER NOT NULL CHECK (missing_day_count >= 0),
    trace_observation_count INTEGER NOT NULL DEFAULT 0 CHECK (trace_observation_count >= 0),
    rejected_qc_count INTEGER NOT NULL DEFAULT 0 CHECK (rejected_qc_count >= 0),
    max_observed_cm DOUBLE PRECISION CHECK (max_observed_cm IS NULL OR max_observed_cm >= 0.0),
    median_observed_cm DOUBLE PRECISION CHECK (median_observed_cm IS NULL OR median_observed_cm >= 0.0),
    snow_cover_days INTEGER CHECK (snow_cover_days IS NULL OR snow_cover_days >= 0),
    availability_status TEXT NOT NULL CHECK (availability_status IN ('AVAILABLE', 'PARTIAL', 'NOT_AVAILABLE')),
    license_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    computed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_snow_research_episodes (
    episode_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL,
    episode_kind TEXT NOT NULL CHECK (episode_kind IN ('HEAVY_SNOWFALL_CANDIDATE', 'PERSISTENT_SNOW_COVER', 'SNOW_DEPTH_INCREASE')),
    season_scheme TEXT NOT NULL CHECK (season_scheme IN ('METEOROLOGICAL_DJF', 'EXTENDED_COLD_NDJFM', 'HYDROLOGICAL_OCT_MAY')),
    season_label TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL CHECK (end_date >= start_date),
    duration_days INTEGER NOT NULL CHECK (duration_days >= 1),
    peak_value_cm DOUBLE PRECISION NOT NULL CHECK (peak_value_cm >= 0.0),
    threshold_id TEXT,
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    is_official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_official_warning = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_present_weather_records (
    pw_record_id BIGSERIAL PRIMARY KEY,
    station_id TEXT NOT NULL,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    raw_field_name TEXT NOT NULL CHECK (raw_field_name IN ('MW1', 'MW2', 'MW3', 'MW4', 'AW1', 'AW2', 'AW3', 'AW4', 'AU1', 'AU2')),
    raw_weather_code TEXT NOT NULL,
    code_system TEXT NOT NULL CHECK (code_system IN ('WMO_4677_MANUAL_MW', 'WMO_4680_AUTOMATED_AW', 'NOAA_ISD_AU')),
    source_report_type TEXT NOT NULL,
    provider_qc_flag TEXT,
    normalized_phenomenon TEXT NOT NULL,
    is_unknown_code BOOLEAN NOT NULL DEFAULT FALSE,
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE meteorology.meteorology_visibility_research_runs (
    run_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL,
    window_start_utc TIMESTAMPTZ NOT NULL,
    window_end_utc TIMESTAMPTZ NOT NULL CHECK (window_end_utc >= window_start_utc),
    valid_measured_count INTEGER NOT NULL CHECK (valid_measured_count >= 0),
    right_censored_count INTEGER NOT NULL DEFAULT 0 CHECK (right_censored_count >= 0),
    missing_sentinel_count INTEGER NOT NULL DEFAULT 0 CHECK (missing_sentinel_count >= 0),
    below_1000m_count INTEGER NOT NULL DEFAULT 0 CHECK (below_1000m_count >= 0),
    below_500m_count INTEGER NOT NULL DEFAULT 0 CHECK (below_500m_count >= 0),
    below_200m_count INTEGER NOT NULL DEFAULT 0 CHECK (below_200m_count >= 0),
    below_50m_count INTEGER NOT NULL DEFAULT 0 CHECK (below_50m_count >= 0),
    observed_fog_count INTEGER NOT NULL DEFAULT 0 CHECK (observed_fog_count >= 0),
    observed_freezing_fog_count INTEGER NOT NULL DEFAULT 0 CHECK (observed_freezing_fog_count >= 0),
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    executed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_winter_weather_candidates (
    candidate_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL,
    hazard_kind TEXT NOT NULL CHECK (hazard_kind IN ('BLIZZARD', 'BLOWING_SNOW', 'FREEZING_RAIN', 'FOG', 'FREEZING_FOG')),
    evidence_class TEXT NOT NULL,
    observed_at_utc TIMESTAMPTZ NOT NULL,
    temporal_support_class TEXT NOT NULL,
    supported_duration_hours DOUBLE PRECISION CHECK (supported_duration_hours IS NULL OR supported_duration_hours >= 0.0),
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    is_official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_official_warning = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    scientific_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_precipitation_phase_profiles (
    phase_profile_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    classification TEXT NOT NULL,
    surface_temp_c DOUBLE PRECISION,
    surface_wet_bulb_c DOUBLE PRECISION,
    has_elevated_warm_nose BOOLEAN NOT NULL DEFAULT FALSE,
    warm_nose_depth_m DOUBLE PRECISION CHECK (warm_nose_depth_m IS NULL OR warm_nose_depth_m >= 0.0),
    near_surface_cold_depth_m DOUBLE PRECISION CHECK (near_surface_cold_depth_m IS NULL OR near_surface_cold_depth_m >= 0.0),
    is_verified_ground_freezing_rain BOOLEAN NOT NULL DEFAULT FALSE,
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_dust_case_studies (
    dust_case_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL,
    evidence_class TEXT NOT NULL CHECK (
        evidence_class IN (
            'OBSERVED_DUST_WEATHER_REPORT',
            'MODELED_DUST_ENHANCEMENT',
            'SATELLITE_AEROSOL_EVIDENCE',
            'MULTISOURCE_DUST_CANDIDATE',
            'LOW_VISIBILITY_UNKNOWN_CAUSE'
        )
    ),
    window_start_utc TIMESTAMPTZ NOT NULL,
    window_end_utc TIMESTAMPTZ NOT NULL CHECK (window_end_utc >= window_start_utc),
    source_region_attributed BOOLEAN NOT NULL DEFAULT FALSE,
    source_region_label TEXT NOT NULL DEFAULT 'UNATTRIBUTED_NO_TRAJECTORY_PROOF',
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    license_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    scientific_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_atmospheric_dust_assets (
    dust_asset_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    product_kind TEXT NOT NULL CHECK (product_kind IN ('REANALYSIS', 'FORECAST', 'SATELLITE_OBSERVATION', 'STATION_OBSERVATION')),
    access_status TEXT NOT NULL CHECK (access_status IN ('VERIFIED_COMPLETE', 'LOCAL_VERIFIED_ARCHIVE', 'AUTH_REQUIRED', 'LICENSE_REVIEW_REQUIRED', 'METADATA_ONLY')),
    actual_transfer_bytes BIGINT NOT NULL DEFAULT 0 CHECK (actual_transfer_bytes >= 0),
    sha256 TEXT CHECK (sha256 IS NULL OR length(sha256) = 64),
    storage_uri TEXT,
    license_name TEXT NOT NULL,
    redistribution_rights TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_avalanche_feature_handoffs (
    handoff_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL,
    valid_date DATE NOT NULL,
    handoff_version TEXT NOT NULL,
    new_snowfall_depth_cm DOUBLE PRECISION CHECK (new_snowfall_depth_cm IS NULL OR new_snowfall_depth_cm >= 0.0),
    snow_depth_cm DOUBLE PRECISION CHECK (snow_depth_cm IS NULL OR snow_depth_cm >= 0.0),
    snow_water_equivalent_mm DOUBLE PRECISION CHECK (snow_water_equivalent_mm IS NULL OR snow_water_equivalent_mm >= 0.0),
    snow_density_kg_m3 DOUBLE PRECISION CHECK (snow_density_kg_m3 IS NULL OR snow_density_kg_m3 > 0.0),
    freeze_thaw_favorable_day BOOLEAN,
    rain_on_snow_status TEXT NOT NULL,
    source_spatial_support TEXT NOT NULL CHECK (source_spatial_support IN ('POINT_STATION', 'GRID_CELL_MODEL')),
    avalanche_susceptibility_score DOUBLE PRECISION CHECK (avalanche_susceptibility_score IS NULL),
    snowpack_stability_verified BOOLEAN NOT NULL DEFAULT FALSE CHECK (snowpack_stability_verified = FALSE),
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_winter_atmosphere_quality (
    quality_id BIGSERIAL PRIMARY KEY,
    hazard_scope TEXT NOT NULL,
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    total_records INTEGER NOT NULL CHECK (total_records >= 0),
    rejected_or_flagged_records INTEGER NOT NULL DEFAULT 0 CHECK (rejected_or_flagged_records >= 0),
    missing_or_unavailable_variables INTEGER NOT NULL DEFAULT 0 CHECK (missing_or_unavailable_variables >= 0),
    quality_status TEXT NOT NULL,
    model_status TEXT NOT NULL DEFAULT 'MODEL_NOT_TRAINED' CHECK (model_status = 'MODEL_NOT_TRAINED'),
    ml_readiness TEXT NOT NULL DEFAULT 'NOT_MODEL_READY' CHECK (ml_readiness = 'NOT_MODEL_READY'),
    negative_label_count INTEGER NOT NULL DEFAULT 0 CHECK (negative_label_count = 0),
    scientific_note TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_met7_pw_station_time
    ON meteorology.meteorology_present_weather_records (station_id, observation_time_utc);
CREATE INDEX idx_met7_winter_candidates_hazard_time
    ON meteorology.meteorology_winter_weather_candidates (hazard_kind, observed_at_utc);
CREATE INDEX idx_met7_avalanche_handoff_entity_date
    ON meteorology.meteorology_avalanche_feature_handoffs (entity_id, valid_date);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            meteorology.meteorology_snow_observation_summaries,
            meteorology.meteorology_snow_research_episodes,
            meteorology.meteorology_present_weather_records,
            meteorology.meteorology_visibility_research_runs,
            meteorology.meteorology_winter_weather_candidates,
            meteorology.meteorology_precipitation_phase_profiles,
            meteorology.meteorology_dust_case_studies,
            meteorology.meteorology_atmospheric_dust_assets,
            meteorology.meteorology_avalanche_feature_handoffs,
            meteorology.meteorology_winter_atmosphere_quality
        TO afet360_app;
    END IF;
END
$$;
