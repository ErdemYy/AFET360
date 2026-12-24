-- DROUGHT-3: Evapotranspiration (ET0/PET/PEV), Climatic Water Balance (D = P - ET0),
-- and 3-Parameter Log-Logistic Unbiased-PWM SPEI-1/3/6/9/12/24 Additive PostGIS Migration.
-- Zero binary raster storage; afet360_app remains SELECT-only.

-- 1. Evapotranspiration method registry
CREATE TABLE IF NOT EXISTS drought.drought_et_method_registry (
    method_id VARCHAR(128) PRIMARY KEY,
    method_name VARCHAR(256) NOT NULL,
    time_step VARCHAR(32) NOT NULL CHECK (time_step IN ('DAILY', 'MONTHLY', 'MONTHLY_APPROX')),
    national_readiness VARCHAR(32) NOT NULL CHECK (
        national_readiness IN ('READY_RESEARCH', 'INSUFFICIENT_INPUTS', 'APPROXIMATE_METHOD', 'NOT_AVAILABLE', 'FAILED_QC')
    ),
    is_fao56_reference_et0 BOOLEAN NOT NULL DEFAULT FALSE,
    limitation_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. ET0 input readiness per variable/method
CREATE TABLE IF NOT EXISTS drought.drought_et_input_readiness (
    readiness_id VARCHAR(160) PRIMARY KEY,
    method_id VARCHAR(128) NOT NULL REFERENCES drought.drought_et_method_registry(method_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    valid_months_count INTEGER NOT NULL CHECK (valid_months_count >= 0),
    valid_cells_count INTEGER NOT NULL CHECK (valid_cells_count >= 0),
    readiness_status VARCHAR(32) NOT NULL,
    units VARCHAR(32) NOT NULL,
    sign_convention VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 3. Evapotranspiration monthly aggregate results
CREATE TABLE IF NOT EXISTS drought.drought_evapotranspiration_results (
    et_result_id VARCHAR(160) PRIMARY KEY,
    method_id VARCHAR(128) NOT NULL REFERENCES drought.drought_et_method_registry(method_id) ON DELETE RESTRICT,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('NATIONAL', 'PROVINCE', 'HYDROBASIN_L6', 'CELL')),
    entity_id VARCHAR(128) NOT NULL,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    et_mm_month DOUBLE PRECISION,
    vpd_kpa DOUBLE PRECISION CHECK (vpd_kpa IS NULL OR vpd_kpa >= 0.0),
    units VARCHAR(32) NOT NULL DEFAULT 'mm/month',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. Monthly climatic water balance D = P - ET0 (negative values physically valid!)
CREATE TABLE IF NOT EXISTS drought.drought_climatic_water_balance (
    wb_id VARCHAR(160) PRIMARY KEY,
    et_method_id VARCHAR(128) NOT NULL REFERENCES drought.drought_et_method_registry(method_id) ON DELETE RESTRICT,
    precip_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('NATIONAL', 'PROVINCE', 'HYDROBASIN_L6', 'CELL')),
    entity_id VARCHAR(128) NOT NULL,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    precip_mm DOUBLE PRECISION CHECK (precip_mm IS NULL OR precip_mm >= 0.0),
    et_mm DOUBLE PRECISION,
    water_balance_d_mm DOUBLE PRECISION,
    reference_mean_d_mm DOUBLE PRECISION,
    anomaly_d_mm DOUBLE PRECISION,
    cumulative_deficit_d_mm DOUBLE PRECISION CHECK (cumulative_deficit_d_mm IS NULL OR cumulative_deficit_d_mm >= 0.0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 5. SPEI baseline versions (separate from SPI baselines; global frozen always FALSE)
CREATE TABLE IF NOT EXISTS drought.drought_spei_baselines (
    spei_baseline_id VARCHAR(128) PRIMARY KEY,
    et_method_id VARCHAR(128) NOT NULL REFERENCES drought.drought_et_method_registry(method_id) ON DELETE RESTRICT,
    precip_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    distribution_family VARCHAR(64) NOT NULL DEFAULT 'LOG_LOGISTIC_3PARAM_UNBIASED_PWM',
    grid_fingerprint VARCHAR(64) NOT NULL CHECK (grid_fingerprint ~ '^[0-9a-f]{64}$'),
    reference_input_manifest_sha256 VARCHAR(64) NOT NULL CHECK (reference_input_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    fitted_parameter_artifact_sha256 VARCHAR(64) NOT NULL CHECK (fitted_parameter_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    evaluation_input_manifest_sha256 VARCHAR(64) NOT NULL CHECK (evaluation_input_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    evaluation_result_artifact_sha256 VARCHAR(64) NOT NULL CHECK (evaluation_result_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    eligible_cells_count INTEGER NOT NULL CHECK (eligible_cells_count > 0),
    excluded_cells_count INTEGER NOT NULL CHECK (excluded_cells_count >= 0),
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    global_system_baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE CHECK (NOT global_system_baseline_frozen),
    is_exploratory BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. SPEI fitted parameter artifact registry (file-based .npz metadata)
CREATE TABLE IF NOT EXISTS drought.drought_spei_parameter_artifacts (
    artifact_id VARCHAR(128) PRIMARY KEY,
    spei_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_spei_baselines(spei_baseline_id) ON DELETE RESTRICT,
    storage_uri TEXT NOT NULL,
    sha256_hex VARCHAR(64) NOT NULL CHECK (sha256_hex ~ '^[0-9a-f]{64}$'),
    file_bytes BIGINT NOT NULL CHECK (file_bytes >= 0),
    windows_covered_csv VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. SPEI window availability & results summary
CREATE TABLE IF NOT EXISTS drought.drought_spei_results (
    spei_result_id VARCHAR(160) PRIMARY KEY,
    spei_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_spei_baselines(spei_baseline_id) ON DELETE RESTRICT,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    eligible_cells INTEGER NOT NULL CHECK (eligible_cells >= 0),
    excluded_cells INTEGER NOT NULL CHECK (excluded_cells >= 0),
    successful_fits INTEGER NOT NULL CHECK (successful_fits >= 0),
    failed_fits INTEGER NOT NULL CHECK (failed_fits >= 0),
    valid_reference_values INTEGER NOT NULL CHECK (valid_reference_values >= 0),
    valid_evaluation_values INTEGER NOT NULL CHECK (valid_evaluation_values >= 0),
    lower_tail_clipped INTEGER NOT NULL CHECK (lower_tail_clipped >= 0),
    upper_tail_clipped INTEGER NOT NULL CHECK (upper_tail_clipped >= 0),
    out_of_support_count INTEGER NOT NULL CHECK (out_of_support_count >= 0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. SPEI drought episodes (separate indicator_id from SPI)
CREATE TABLE IF NOT EXISTS drought.drought_spei_episodes (
    episode_id VARCHAR(160) PRIMARY KEY,
    spei_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_spei_baselines(spei_baseline_id) ON DELETE RESTRICT,
    episode_category VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_INDICATOR_EPISODE' CHECK (episode_category = 'RESEARCH_INDICATOR_EPISODE'),
    entity_type VARCHAR(32) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    start_ym VARCHAR(7) NOT NULL CHECK (start_ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    end_ym VARCHAR(7) NOT NULL CHECK (end_ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    duration_months INTEGER NOT NULL CHECK (duration_months >= 1),
    min_spei DOUBLE PRECISION NOT NULL CHECK (min_spei <= -1.0),
    peak_severity VARCHAR(64) NOT NULL,
    cumulative_magnitude DOUBLE PRECISION NOT NULL CHECK (cumulative_magnitude > 0.0),
    left_censored BOOLEAN NOT NULL DEFAULT FALSE,
    right_censored BOOLEAN NOT NULL DEFAULT FALSE,
    missing_data_interrupted BOOLEAN NOT NULL DEFAULT FALSE,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_dr3_spei_ep_order CHECK (start_ym <= end_ym)
);

-- 9. SPEI spatial summaries (dual denominators & separated aggregation approaches)
CREATE TABLE IF NOT EXISTS drought.drought_spei_spatial_summaries (
    summary_id VARCHAR(160) PRIMARY KEY,
    spei_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_spei_baselines(spei_baseline_id) ON DELETE RESTRICT,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('NATIONAL', 'PROVINCE', 'HYDROBASIN_L6')),
    entity_id VARCHAR(128) NOT NULL,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    aggregation_approach VARCHAR(64) NOT NULL CHECK (
        aggregation_approach IN ('CELL_SPEI_AREA_WEIGHTED_SUMMARY', 'AGGREGATED_WATER_BALANCE_SPEI')
    ),
    total_target_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_target_area_km2 > 0.0),
    valid_data_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_data_area_km2 >= 0.0),
    spei_value DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 10. SPI vs SPEI comparison summaries
CREATE TABLE IF NOT EXISTS drought.drought_spi_spei_comparisons (
    comparison_id VARCHAR(160) PRIMARY KEY,
    spi_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    spei_baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_spei_baselines(spei_baseline_id) ON DELETE RESTRICT,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    period_tag VARCHAR(32) NOT NULL CHECK (period_tag IN ('IN_SAMPLE_CLIMATOLOGY', 'OUT_OF_REFERENCE_APPLICATION', 'FULL_1991_2025')),
    common_samples INTEGER NOT NULL CHECK (common_samples >= 0),
    pearson_r DOUBLE PRECISION CHECK (pearson_r IS NULL OR (pearson_r >= -1.0 AND pearson_r <= 1.0)),
    spearman_r DOUBLE PRECISION CHECK (spearman_r IS NULL OR (spearman_r >= -1.0 AND spearman_r <= 1.0)),
    mean_spei_minus_spi DOUBLE PRECISION,
    dry_threshold_agreement_fraction DOUBLE PRECISION CHECK (
        dry_threshold_agreement_fraction IS NULL OR (dry_threshold_agreement_fraction >= 0.0 AND dry_threshold_agreement_fraction <= 1.0)
    ),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 11. External numerical & worked-example validation records
CREATE TABLE IF NOT EXISTS drought.drought_spei_validation_results (
    validation_id VARCHAR(160) PRIMARY KEY,
    validation_scope VARCHAR(64) NOT NULL,
    reference_software VARCHAR(128) NOT NULL,
    max_abs_diff DOUBLE PRECISION CHECK (max_abs_diff IS NULL OR max_abs_diff >= 0.0),
    verdict VARCHAR(32) NOT NULL CHECK (verdict IN ('PASS', 'REVIEW_REQUIRED', 'NOT_RUN', 'FAIL')),
    notes TEXT NOT NULL,
    validated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (SELECT only)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.drought_et_method_registry,
            drought.drought_et_input_readiness,
            drought.drought_evapotranspiration_results,
            drought.drought_climatic_water_balance,
            drought.drought_spei_baselines,
            drought.drought_spei_parameter_artifacts,
            drought.drought_spei_results,
            drought.drought_spei_episodes,
            drought.drought_spei_spatial_summaries,
            drought.drought_spi_spei_comparisons,
            drought.drought_spei_validation_results
        TO afet360_app;
    END IF;
END $$;
