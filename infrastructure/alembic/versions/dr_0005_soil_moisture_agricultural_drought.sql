-- DROUGHT-4: National Soil Moisture (L1-L4, Root-Zone 0-100 cm), Climatology,
-- Percentiles, Empirical SSMI-1/3/6/12 & Agricultural Drought Readiness
-- Additive migration on dr_0004_evapotranspiration_spei.
-- Zero binary raster columns; afet360_app granted SELECT-only.

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_layers (
    layer_id TEXT PRIMARY KEY,
    cds_variable TEXT NOT NULL,
    depth_top_cm INTEGER NOT NULL CHECK (depth_top_cm >= 0),
    depth_bottom_cm INTEGER NOT NULL CHECK (depth_bottom_cm > depth_top_cm),
    thickness_mm DOUBLE PRECISION NOT NULL CHECK (thickness_mm > 0),
    native_unit TEXT NOT NULL DEFAULT 'm3/m3',
    variable_nature TEXT NOT NULL,
    included_in_root_zone BOOLEAN NOT NULL DEFAULT FALSE,
    root_zone_weight DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (root_zone_weight >= 0.0 AND root_zone_weight <= 1.0),
    is_in_situ_observation BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_in_situ_observation = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_monthly (
    sm_monthly_id TEXT PRIMARY KEY,
    layer_id TEXT NOT NULL REFERENCES drought.drought_soil_moisture_layers(layer_id),
    source_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    ym TEXT NOT NULL CHECK (ym ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    volumetric_m3_m3 DOUBLE PRECISION CHECK (volumetric_m3_m3 IS NULL OR (volumetric_m3_m3 >= 0.0 AND volumetric_m3_m3 <= 1.0)),
    qc_status TEXT NOT NULL,
    frozen_soil_context BOOLEAN NOT NULL DEFAULT FALSE,
    snow_cover_context BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_root_zone_moisture (
    rz_id TEXT PRIMARY KEY,
    method_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    ym TEXT NOT NULL CHECK (ym ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    root_zone_m3_m3 DOUBLE PRECISION CHECK (root_zone_m3_m3 IS NULL OR (root_zone_m3_m3 >= 0.0 AND root_zone_m3_m3 <= 1.0)),
    total_water_depth_mm DOUBLE PRECISION CHECK (total_water_depth_mm IS NULL OR total_water_depth_mm >= 0.0),
    is_plant_available_water BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_plant_available_water = FALSE),
    l4_excluded BOOLEAN NOT NULL DEFAULT TRUE CHECK (l4_excluded = TRUE),
    missing_layer_renormalized BOOLEAN NOT NULL DEFAULT FALSE CHECK (missing_layer_renormalized = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_climatology (
    clim_id TEXT PRIMARY KEY,
    layer_id TEXT NOT NULL REFERENCES drought.drought_soil_moisture_layers(layer_id),
    reference_period TEXT NOT NULL DEFAULT '1991-2020',
    calendar_month INTEGER NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    mean_m3_m3 DOUBLE PRECISION,
    median_m3_m3 DOUBLE PRECISION,
    std_m3_m3 DOUBLE PRECISION,
    p10_m3_m3 DOUBLE PRECISION,
    p20_m3_m3 DOUBLE PRECISION,
    p50_m3_m3 DOUBLE PRECISION,
    p90_m3_m3 DOUBLE PRECISION,
    sample_count INTEGER NOT NULL CHECK (sample_count >= 0),
    missingness DOUBLE PRECISION NOT NULL CHECK (missingness >= 0.0 AND missingness <= 1.0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_ssmi_baselines (
    ssmi_baseline_id TEXT PRIMARY KEY,
    layer_id TEXT NOT NULL REFERENCES drought.drought_soil_moisture_layers(layer_id),
    method_id TEXT NOT NULL,
    grid_fingerprint TEXT NOT NULL CHECK (grid_fingerprint ~ '^[0-9a-f]{64}$'),
    reference_input_manifest_sha256 TEXT NOT NULL CHECK (reference_input_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    method_artifact_sha256 TEXT NOT NULL CHECK (method_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    fitted_parameter_artifact_sha256 TEXT NOT NULL CHECK (fitted_parameter_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    evaluation_input_manifest_sha256 TEXT NOT NULL CHECK (evaluation_input_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    evaluation_result_artifact_sha256 TEXT NOT NULL CHECK (evaluation_result_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    eligible_cells_count INTEGER NOT NULL CHECK (eligible_cells_count >= 0),
    excluded_cells_count INTEGER NOT NULL CHECK (excluded_cells_count >= 0),
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    global_system_baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE CHECK (global_system_baseline_frozen = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_ssmi_results (
    ssmi_result_id TEXT PRIMARY KEY,
    ssmi_baseline_id TEXT NOT NULL REFERENCES drought.drought_ssmi_baselines(ssmi_baseline_id),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 12)),
    eligible_cells INTEGER NOT NULL CHECK (eligible_cells >= 0),
    excluded_cells INTEGER NOT NULL CHECK (excluded_cells >= 0),
    successful_fits INTEGER NOT NULL CHECK (successful_fits >= 0),
    failed_fits INTEGER NOT NULL CHECK (failed_fits >= 0),
    valid_reference_values INTEGER NOT NULL CHECK (valid_reference_values >= 0),
    valid_evaluation_values INTEGER NOT NULL CHECK (valid_evaluation_values >= 0),
    below_ref_min_eval_count INTEGER NOT NULL DEFAULT 0 CHECK (below_ref_min_eval_count >= 0),
    above_ref_max_eval_count INTEGER NOT NULL DEFAULT 0 CHECK (above_ref_max_eval_count >= 0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_spatial_summaries (
    summary_id TEXT PRIMARY KEY,
    ssmi_baseline_id TEXT NOT NULL REFERENCES drought.drought_ssmi_baselines(ssmi_baseline_id),
    layer_id TEXT NOT NULL REFERENCES drought.drought_soil_moisture_layers(layer_id),
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    ym TEXT NOT NULL CHECK (ym ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 12)),
    aggregation_approach TEXT NOT NULL CHECK (aggregation_approach IN ('CELL_INDEX_AREA_WEIGHTED_SUMMARY', 'AGGREGATED_SOIL_MOISTURE_INDEX')),
    total_target_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_target_area_km2 > 0),
    valid_data_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_data_area_km2 >= 0),
    ssmi_value DOUBLE PRECISION,
    percentile_value DOUBLE PRECISION CHECK (percentile_value IS NULL OR (percentile_value >= 0.0 AND percentile_value <= 100.0)),
    anomaly_m3_m3 DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_episodes (
    episode_id TEXT PRIMARY KEY,
    ssmi_baseline_id TEXT NOT NULL REFERENCES drought.drought_ssmi_baselines(ssmi_baseline_id),
    layer_id TEXT NOT NULL REFERENCES drought.drought_soil_moisture_layers(layer_id),
    episode_category TEXT NOT NULL DEFAULT 'RESEARCH_INDICATOR_EPISODE' CHECK (episode_category = 'RESEARCH_INDICATOR_EPISODE'),
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 12)),
    start_ym TEXT NOT NULL CHECK (start_ym ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    end_ym TEXT NOT NULL CHECK (end_ym ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    duration_months INTEGER NOT NULL CHECK (duration_months >= 1),
    min_ssmi DOUBLE PRECISION,
    peak_severity TEXT NOT NULL,
    cumulative_magnitude DOUBLE PRECISION NOT NULL CHECK (cumulative_magnitude >= 0),
    left_censored BOOLEAN NOT NULL DEFAULT FALSE,
    right_censored BOOLEAN NOT NULL DEFAULT FALSE,
    missing_data_interrupted BOOLEAN NOT NULL DEFAULT FALSE,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    official_agricultural_drought_declaration BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_agricultural_drought_declaration = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_land_cover_readiness (
    land_cover_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    reference_year INTEGER,
    cropland_mask_status TEXT NOT NULL,
    irrigation_mask_status TEXT NOT NULL,
    total_cropland_area_km2 DOUBLE PRECISION,
    valid_cropland_data_area_km2 DOUBLE PRECISION,
    notes TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_soil_moisture_cross_source (
    comparison_id TEXT PRIMARY KEY,
    primary_source_id TEXT NOT NULL,
    comparison_source_id TEXT NOT NULL,
    comparison_scope TEXT NOT NULL,
    acquisition_status TEXT NOT NULL,
    common_samples INTEGER NOT NULL DEFAULT 0 CHECK (common_samples >= 0),
    bias_m3_m3 DOUBLE PRECISION,
    rmse_m3_m3 DOUBLE PRECISION,
    ubrmse_m3_m3 DOUBLE PRECISION,
    pearson_r DOUBLE PRECISION,
    spearman_r DOUBLE PRECISION,
    shared_forcing_or_rescaling_limitation TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_agricultural_readiness (
    readiness_id TEXT PRIMARY KEY,
    component TEXT NOT NULL,
    readiness_status TEXT NOT NULL,
    crop_yield_prediction_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (crop_yield_prediction_active = FALSE),
    crop_loss_estimation_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (crop_loss_estimation_active = FALSE),
    official_agricultural_drought_declaration BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_agricultural_drought_declaration = FALSE),
    limitation TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA drought TO afet360_app;
        GRANT SELECT ON
            drought.drought_soil_moisture_layers,
            drought.drought_soil_moisture_monthly,
            drought.drought_root_zone_moisture,
            drought.drought_soil_moisture_climatology,
            drought.drought_ssmi_baselines,
            drought.drought_ssmi_results,
            drought.drought_soil_moisture_spatial_summaries,
            drought.drought_soil_moisture_episodes,
            drought.drought_land_cover_readiness,
            drought.drought_soil_moisture_cross_source,
            drought.drought_agricultural_readiness
        TO afet360_app;
    END IF;
END
$$;
