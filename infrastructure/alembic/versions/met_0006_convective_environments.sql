-- MET-6 Severe Convective Storms, Tornado, Hail & Lightning Research Schema
-- Additive migration on top of met_0005_precipitation_wind.
-- No BYTEA raster storage; afet360_app remains strictly SELECT-only.

CREATE TABLE meteorology.meteorology_convective_case_studies (
    case_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL,
    case_classification TEXT NOT NULL CHECK (
        case_classification IN (
            'VERIFIED_EVENT_CASE',
            'REPORTED_EVENT_CASE',
            'METEOROLOGICAL_EXTREME_CASE',
            'ENVIRONMENT_ONLY_CASE'
        )
    ),
    window_start_utc TIMESTAMPTZ NOT NULL,
    window_end_utc TIMESTAMPTZ NOT NULL CHECK (window_end_utc >= window_start_utc),
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude BETWEEN -90.0 AND 90.0),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude BETWEEN -180.0 AND 180.0),
    anchor_source_dataset TEXT NOT NULL,
    anchor_source_revision TEXT NOT NULL,
    license_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    verified_tornado BOOLEAN NOT NULL DEFAULT FALSE,
    verified_hail BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    scientific_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_atmospheric_profile_assets (
    asset_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES meteorology.meteorology_convective_case_studies(case_id),
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    official_source_url TEXT NOT NULL,
    native_grid_identity TEXT NOT NULL,
    vertical_coordinate TEXT NOT NULL,
    bbox_north DOUBLE PRECISION NOT NULL,
    bbox_west DOUBLE PRECISION NOT NULL,
    bbox_south DOUBLE PRECISION NOT NULL,
    bbox_east DOUBLE PRECISION NOT NULL,
    valid_start_utc TIMESTAMPTZ NOT NULL,
    valid_end_utc TIMESTAMPTZ NOT NULL CHECK (valid_end_utc >= valid_start_utc),
    actual_transfer_bytes BIGINT NOT NULL CHECK (actual_transfer_bytes >= 0),
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    storage_uri TEXT NOT NULL,
    license_note TEXT NOT NULL,
    acquisition_status TEXT NOT NULL CHECK (
        acquisition_status IN ('VERIFIED_COMPLETE', 'PARTIAL', 'BLOCKED', 'METADATA_ONLY')
    ),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    retrieved_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_atmospheric_profile_levels (
    profile_level_id BIGSERIAL PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES meteorology.meteorology_atmospheric_profile_assets(asset_id),
    profile_id TEXT NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    pressure_hpa DOUBLE PRECISION NOT NULL CHECK (pressure_hpa > 0.0 AND pressure_hpa <= 1100.0),
    geopotential_height_msl_m DOUBLE PRECISION NOT NULL,
    terrain_elevation_m DOUBLE PRECISION NOT NULL,
    height_agl_m DOUBLE PRECISION NOT NULL CHECK (height_agl_m >= 0.0),
    temperature_c DOUBLE PRECISION,
    relative_humidity_pct DOUBLE PRECISION CHECK (relative_humidity_pct IS NULL OR (relative_humidity_pct >= 0.0 AND relative_humidity_pct <= 105.0)),
    specific_humidity_kg_kg DOUBLE PRECISION CHECK (specific_humidity_kg_kg IS NULL OR specific_humidity_kg_kg >= 0.0),
    u_wind_ms DOUBLE PRECISION,
    v_wind_ms DOUBLE PRECISION,
    vertical_velocity_pa_s DOUBLE PRECISION,
    below_ground_excluded BOOLEAN NOT NULL DEFAULT FALSE CHECK (below_ground_excluded = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE meteorology.meteorology_convective_environment_definitions (
    definition_id TEXT PRIMARY KEY,
    definition_version TEXT NOT NULL,
    concept_category TEXT NOT NULL,
    metric_id TEXT NOT NULL,
    units TEXT NOT NULL,
    vertical_coordinate TEXT NOT NULL,
    is_proxy BOOLEAN NOT NULL DEFAULT FALSE,
    calibrated_for_turkiye BOOLEAN NOT NULL DEFAULT FALSE CHECK (calibrated_for_turkiye = FALSE),
    official_warning_threshold BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning_threshold = FALSE),
    scientific_limitation TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_convective_environment_runs (
    run_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES meteorology.meteorology_convective_case_studies(case_id),
    engine_version TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    profile_count INTEGER NOT NULL CHECK (profile_count >= 0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    model_trained BOOLEAN NOT NULL DEFAULT FALSE CHECK (model_trained = FALSE),
    executed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_convective_environment_metrics (
    metric_row_id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES meteorology.meteorology_convective_environment_runs(run_id),
    profile_id TEXT NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    parcel_definition TEXT NOT NULL,
    cape_j_kg DOUBLE PRECISION CHECK (cape_j_kg IS NULL OR cape_j_kg >= 0.0),
    cin_magnitude_j_kg DOUBLE PRECISION CHECK (cin_magnitude_j_kg IS NULL OR cin_magnitude_j_kg >= 0.0),
    shear_0_6km_agl_ms DOUBLE PRECISION CHECK (shear_0_6km_agl_ms IS NULL OR shear_0_6km_agl_ms >= 0.0),
    shear_0_1km_agl_ms DOUBLE PRECISION CHECK (shear_0_1km_agl_ms IS NULL OR shear_0_1km_agl_ms >= 0.0),
    proxy_10m_500hpa_ms DOUBLE PRECISION CHECK (proxy_10m_500hpa_ms IS NULL OR proxy_10m_500hpa_ms >= 0.0),
    freezing_level_status TEXT NOT NULL,
    freezing_level_lowest_agl_m DOUBLE PRECISION,
    srh_0_1km_m2_s2 DOUBLE PRECISION,
    srh_0_3km_m2_s2 DOUBLE PRECISION,
    srh_status TEXT NOT NULL,
    cape_x_shear_m3_s3 DOUBLE PRECISION,
    scp_research_value DOUBLE PRECISION,
    stp_research_value DOUBLE PRECISION,
    ehi_0_1km_value DOUBLE PRECISION,
    calibrated_probability DOUBLE PRECISION CHECK (calibrated_probability IS NULL),
    predicted_hail_size_cm DOUBLE PRECISION CHECK (predicted_hail_size_cm IS NULL),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE meteorology.meteorology_convective_observation_evidence (
    evidence_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES meteorology.meteorology_convective_case_studies(case_id),
    station_entity_id TEXT NOT NULL,
    source_dataset_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    observed_at_utc TIMESTAMPTZ NOT NULL,
    variable_id TEXT NOT NULL,
    observed_value DOUBLE PRECISION,
    unit TEXT NOT NULL,
    spatial_support_caveat TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE meteorology.meteorology_lightning_observation_assets (
    lightning_asset_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    turkiye_coverage TEXT NOT NULL,
    access_status TEXT NOT NULL,
    flash_count INTEGER CHECK (flash_count IS NULL OR flash_count >= 0),
    flash_density_km2_yr DOUBLE PRECISION CHECK (flash_density_km2_yr IS NULL OR flash_density_km2_yr >= 0.0),
    license_note TEXT NOT NULL,
    scientific_caveat TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_convective_readiness (
    readiness_id TEXT PRIMARY KEY,
    hazard TEXT NOT NULL CHECK (hazard IN ('TORNADO', 'HAIL', 'LIGHTNING', 'SEVERE_CONVECTIVE_STORM')),
    readiness_status TEXT NOT NULL,
    model_status TEXT NOT NULL DEFAULT 'MODEL_NOT_TRAINED' CHECK (model_status = 'MODEL_NOT_TRAINED'),
    ml_readiness TEXT NOT NULL DEFAULT 'NOT_MODEL_READY' CHECK (ml_readiness = 'NOT_MODEL_READY'),
    negative_label_count INTEGER NOT NULL DEFAULT 0 CHECK (negative_label_count = 0),
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    scientific_limitation TEXT NOT NULL,
    assessed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_convective_quality (
    quality_id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES meteorology.meteorology_convective_environment_runs(run_id),
    below_ground_levels_excluded INTEGER NOT NULL CHECK (below_ground_levels_excluded >= 0),
    sparse_srh_refusals INTEGER NOT NULL CHECK (sparse_srh_refusals >= 0),
    missing_cape_hours INTEGER NOT NULL CHECK (missing_cape_hours >= 0),
    quality_status TEXT NOT NULL,
    scientific_note TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_met6_profile_levels_asset_time
    ON meteorology.meteorology_atmospheric_profile_levels (asset_id, valid_time_utc);
CREATE INDEX idx_met6_env_metrics_run_time
    ON meteorology.meteorology_convective_environment_metrics (run_id, valid_time_utc);
CREATE INDEX idx_met6_obs_evidence_case_time
    ON meteorology.meteorology_convective_observation_evidence (case_id, observed_at_utc);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            meteorology.meteorology_convective_case_studies,
            meteorology.meteorology_atmospheric_profile_assets,
            meteorology.meteorology_atmospheric_profile_levels,
            meteorology.meteorology_convective_environment_definitions,
            meteorology.meteorology_convective_environment_runs,
            meteorology.meteorology_convective_environment_metrics,
            meteorology.meteorology_convective_observation_evidence,
            meteorology.meteorology_lightning_observation_assets,
            meteorology.meteorology_convective_readiness,
            meteorology.meteorology_convective_quality
        TO afet360_app;
    END IF;
END
$$;
