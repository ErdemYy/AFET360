-- MET-8 Türkiye Numerical Weather Prediction (NWP) & Ensemble Research Schema.
-- Additive migration on top of met_0007_winter_atmosphere.
-- No BYTEA GRIB2/NetCDF storage; afet360_app remains strictly SELECT-only.

CREATE TABLE meteorology.meteorology_nwp_model_registry (
    source_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    model_name TEXT NOT NULL,
    product_class TEXT NOT NULL,
    native_model_resolution TEXT NOT NULL,
    disseminated_grid_resolution TEXT NOT NULL,
    cycles_utc TEXT NOT NULL,
    forecast_horizon_hours INTEGER NOT NULL CHECK (forecast_horizon_hours > 0),
    ensemble_structure TEXT NOT NULL,
    data_license TEXT NOT NULL,
    turkiye_coverage TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    registered_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_grid_definitions (
    grid_id TEXT PRIMARY KEY,
    model_or_product TEXT NOT NULL,
    crs TEXT NOT NULL DEFAULT 'EPSG:4326',
    resolution_deg DOUBLE PRECISION NOT NULL CHECK (resolution_deg > 0.0),
    longitude_convention TEXT NOT NULL CHECK (longitude_convention IN ('0_TO_360', '-180_TO_180')),
    latitude_ordering TEXT NOT NULL CHECK (latitude_ordering IN ('NORTH_TO_SOUTH', 'SOUTH_TO_NORTH')),
    global_width INTEGER NOT NULL CHECK (global_width > 0),
    global_height INTEGER NOT NULL CHECK (global_height > 0),
    geometry_hash TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_runs (
    forecast_run_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES meteorology.meteorology_nwp_model_registry(source_id),
    model_version TEXT NOT NULL DEFAULT 'UNKNOWN',
    initialization_time_utc TIMESTAMPTZ NOT NULL,
    issue_time_utc TIMESTAMPTZ,
    cycle_utc TEXT NOT NULL,
    is_ensemble BOOLEAN NOT NULL DEFAULT FALSE,
    expected_member_count INTEGER NOT NULL CHECK (expected_member_count >= 1),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    forecast_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (forecast_active = FALSE),
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_assets (
    asset_id TEXT PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    grid_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_grid_definitions(grid_id),
    ensemble_member_id TEXT NOT NULL,
    variable_short_name TEXT NOT NULL,
    level_desc TEXT NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    lead_hours DOUBLE PRECISION NOT NULL CHECK (lead_hours >= 0.0),
    accumulation_mode TEXT NOT NULL,
    official_url TEXT NOT NULL,
    http_status INTEGER NOT NULL,
    requested_byte_range TEXT,
    actual_bytes BIGINT NOT NULL CHECK (actual_bytes >= 0),
    local_sha256 TEXT NOT NULL CHECK (length(local_sha256) = 64),
    upstream_etag TEXT,
    upstream_last_modified TEXT,
    storage_uri TEXT NOT NULL,
    license_status TEXT NOT NULL,
    decoder_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    retrieved_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_availability_evidence (
    evidence_id BIGSERIAL PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_assets(asset_id),
    publication_time_utc TIMESTAMPTZ,
    publication_evidence_type TEXT NOT NULL CHECK (
        publication_evidence_type IN (
            'VERIFIED_PROVIDER_FIRST_PUBLICATION',
            'OBSERVED_AVAILABLE_AT',
            'OBJECT_REVISION_LAST_MODIFIED',
            'PROVIDER_PUBLICATION_SCHEDULE',
            'ESTIMATED_PUBLICATION_TIME',
            'RETRIEVED_AT_ONLY',
            'UNKNOWN_PUBLICATION_EVIDENCE'
        )
    ),
    publication_evidence_source TEXT NOT NULL,
    decision_cutoff_utc TIMESTAMPTZ,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    availability_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_ensemble_members (
    member_row_id BIGSERIAL PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    member_id TEXT NOT NULL,
    member_role TEXT NOT NULL CHECK (member_role IN ('CONTROL', 'PERTURBED')),
    variable_id TEXT NOT NULL,
    lead_hours DOUBLE PRECISION NOT NULL CHECK (lead_hours >= 0.0),
    turkiye_mean_value DOUBLE PRECISION,
    turkiye_min_value DOUBLE PRECISION,
    turkiye_max_value DOUBLE PRECISION,
    units TEXT NOT NULL,
    decoded_ok BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (forecast_run_id, member_id, variable_id, lead_hours)
);

CREATE TABLE meteorology.meteorology_ensemble_summaries (
    summary_id TEXT PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    variable_id TEXT NOT NULL,
    units TEXT NOT NULL,
    lead_hours DOUBLE PRECISION NOT NULL CHECK (lead_hours >= 0.0),
    expected_member_count INTEGER NOT NULL CHECK (expected_member_count >= 1),
    valid_member_count INTEGER NOT NULL CHECK (valid_member_count >= 0),
    completeness_status TEXT NOT NULL CHECK (completeness_status IN ('FULL_ENSEMBLE', 'PARTIAL_SUBSET_EXPLORATORY', 'INCOMPLETE_DEGRADED')),
    ensemble_mean DOUBLE PRECISION,
    ensemble_median DOUBLE PRECISION,
    ensemble_std DOUBLE PRECISION CHECK (ensemble_std IS NULL OR ensemble_std >= 0.0),
    p10 DOUBLE PRECISION,
    p25 DOUBLE PRECISION,
    p50 DOUBLE PRECISION,
    p75 DOUBLE PRECISION,
    p90 DOUBLE PRECISION,
    quantile_estimator TEXT NOT NULL,
    std_convention TEXT NOT NULL,
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED' CHECK (calibration_status = 'NOT_CALIBRATED'),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    computed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_exceedance_research (
    exceedance_id BIGSERIAL PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    variable_id TEXT NOT NULL,
    units TEXT NOT NULL,
    accumulation_duration_hours DOUBLE PRECISION CHECK (accumulation_duration_hours IS NULL OR accumulation_duration_hours > 0.0),
    threshold_operator TEXT NOT NULL CHECK (threshold_operator IN ('>=', '>', '<=', '<')),
    threshold_value DOUBLE PRECISION NOT NULL,
    exceeding_member_count INTEGER NOT NULL CHECK (exceeding_member_count >= 0),
    valid_member_denominator INTEGER NOT NULL CHECK (valid_member_denominator >= 0),
    raw_exceedance_fraction DOUBLE PRECISION CHECK (raw_exceedance_fraction IS NULL OR (raw_exceedance_fraction >= 0.0 AND raw_exceedance_fraction <= 1.0)),
    is_calibrated_probability BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_calibrated_probability = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    computed_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_forecast_station_matches (
    match_id BIGSERIAL PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    station_id TEXT NOT NULL,
    grid_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_grid_definitions(grid_id),
    valid_time_utc TIMESTAMPTZ NOT NULL,
    observation_time_utc TIMESTAMPTZ,
    lead_hours DOUBLE PRECISION NOT NULL CHECK (lead_hours >= 0.0),
    match_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE meteorology.meteorology_nwp_quality (
    quality_id BIGSERIAL PRIMARY KEY,
    forecast_run_id TEXT NOT NULL REFERENCES meteorology.meteorology_forecast_runs(forecast_run_id),
    total_assets INTEGER NOT NULL CHECK (total_assets >= 0),
    decoded_assets INTEGER NOT NULL CHECK (decoded_assets >= 0),
    strict_as_of_eligible_assets INTEGER NOT NULL DEFAULT 0 CHECK (strict_as_of_eligible_assets >= 0),
    transfer_bytes BIGINT NOT NULL DEFAULT 0 CHECK (transfer_bytes >= 0),
    quality_status TEXT NOT NULL,
    model_status TEXT NOT NULL DEFAULT 'MODEL_NOT_TRAINED' CHECK (model_status = 'MODEL_NOT_TRAINED'),
    ml_readiness TEXT NOT NULL DEFAULT 'NOT_MODEL_READY' CHECK (ml_readiness = 'NOT_MODEL_READY'),
    negative_label_count INTEGER NOT NULL DEFAULT 0 CHECK (negative_label_count = 0),
    scientific_note TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_met8_assets_run_valid
    ON meteorology.meteorology_forecast_assets (forecast_run_id, valid_time_utc);
CREATE INDEX idx_met8_availability_asset
    ON meteorology.meteorology_forecast_availability_evidence (asset_id, strict_as_of_eligible);
CREATE INDEX idx_met8_ensemble_summaries_run
    ON meteorology.meteorology_ensemble_summaries (forecast_run_id, variable_id, lead_hours);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            meteorology.meteorology_nwp_model_registry,
            meteorology.meteorology_forecast_grid_definitions,
            meteorology.meteorology_forecast_runs,
            meteorology.meteorology_forecast_assets,
            meteorology.meteorology_forecast_availability_evidence,
            meteorology.meteorology_ensemble_members,
            meteorology.meteorology_ensemble_summaries,
            meteorology.meteorology_forecast_exceedance_research,
            meteorology.meteorology_forecast_station_matches,
            meteorology.meteorology_nwp_quality
        TO afet360_app;
    END IF;
END
$$;
