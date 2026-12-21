-- DROUGHT-2: Meteorological Drought (SPI-1/3/6/9/12/24, Frozen Baseline Artifact,
-- Gamma Fit Parameters, Distribution QC, Anomalies, Episodes, Spatial Summaries,
-- and Multi-Source Comparisons) Additive PostGIS Migration.
-- No BYTEA raster storage; afet360_app remains SELECT-only.

-- 1. Methodology revisions
CREATE TABLE IF NOT EXISTS drought.drought_methodology_revisions (
    method_version VARCHAR(128) PRIMARY KEY,
    indicator_family VARCHAR(64) NOT NULL,
    distribution_family VARCHAR(64) NOT NULL,
    zero_precip_convention VARCHAR(128) NOT NULL,
    tail_clip_eps DOUBLE PRECISION NOT NULL CHECK (tail_clip_eps > 0.0 AND tail_clip_eps < 0.01),
    notes TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Scientific baseline artifacts (product-specific; never conflated with MET-3)
CREATE TABLE IF NOT EXISTS drought.drought_scientific_baselines (
    baseline_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    grid_fingerprint VARCHAR(64) NOT NULL CHECK (grid_fingerprint ~ '^[0-9a-f]{64}$'),
    parameter_artifact_sha256 VARCHAR(64) NOT NULL CHECK (parameter_artifact_sha256 ~ '^[0-9a-f]{64}$'),
    warmup_start_date DATE NOT NULL,
    warmup_end_date DATE NOT NULL,
    reference_start_date DATE NOT NULL,
    reference_end_date DATE NOT NULL,
    evaluation_start_date DATE NOT NULL,
    evaluation_end_date DATE NOT NULL,
    eligible_cells_count INTEGER NOT NULL CHECK (eligible_cells_count > 0),
    excluded_cells_count INTEGER NOT NULL CHECK (excluded_cells_count >= 0),
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    global_system_baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE CHECK (NOT global_system_baseline_frozen),
    met3_daily_era5_merged BOOLEAN NOT NULL DEFAULT FALSE CHECK (NOT met3_daily_era5_merged),
    freeze_timestamp_utc TIMESTAMPTZ,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_dr2_baseline_date_order CHECK (
        warmup_start_date <= warmup_end_date
        AND warmup_end_date < reference_start_date
        AND reference_start_date <= reference_end_date
        AND reference_end_date < evaluation_start_date
        AND evaluation_start_date <= evaluation_end_date
    )
);

-- 3. SPI fit parameter metadata (Gamma MLE + mixed zero probability q)
CREATE TABLE IF NOT EXISTS drought.drought_spi_fit_parameters (
    fit_param_id VARCHAR(160) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    method_version VARCHAR(128) NOT NULL REFERENCES drought.drought_methodology_revisions(method_version) ON DELETE RESTRICT,
    entity_id VARCHAR(128) NOT NULL,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    calendar_month INTEGER NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
    n_total INTEGER NOT NULL CHECK (n_total >= 0),
    n_zero INTEGER NOT NULL CHECK (n_zero >= 0 AND n_zero <= n_total),
    n_positive INTEGER NOT NULL CHECK (n_positive >= 0 AND n_positive <= n_total),
    zero_probability_q DOUBLE PRECISION CHECK (zero_probability_q IS NULL OR (zero_probability_q >= 0.0 AND zero_probability_q <= 1.0)),
    shape_alpha DOUBLE PRECISION CHECK (shape_alpha IS NULL OR shape_alpha > 0.0),
    scale_beta DOUBLE PRECISION CHECK (scale_beta IS NULL OR scale_beta > 0.0),
    fit_status VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_dr2_valid_fit_requires_params CHECK (
        fit_status <> 'CONVERGED' OR (shape_alpha IS NOT NULL AND scale_beta IS NOT NULL AND zero_probability_q IS NOT NULL)
    )
);

-- 4. Distribution QC diagnostics
CREATE TABLE IF NOT EXISTS drought.drought_spi_distribution_qc (
    qc_id VARCHAR(160) PRIMARY KEY,
    fit_param_id VARCHAR(160) NOT NULL REFERENCES drought.drought_spi_fit_parameters(fit_param_id) ON DELETE CASCADE,
    qa_status VARCHAR(64) NOT NULL,
    ks_max_deviation DOUBLE PRECISION CHECK (ks_max_deviation IS NULL OR (ks_max_deviation >= 0.0 AND ks_max_deviation <= 1.0)),
    cdf_rmse DOUBLE PRECISION CHECK (cdf_rmse IS NULL OR cdf_rmse >= 0.0),
    lower_tail_max_deviation DOUBLE PRECISION CHECK (lower_tail_max_deviation IS NULL OR (lower_tail_max_deviation >= 0.0 AND lower_tail_max_deviation <= 1.0)),
    parameter_estimation_affects_ks_pvalue BOOLEAN NOT NULL DEFAULT TRUE,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. SPI chunked scientific array asset metadata (NO BYTEA)
CREATE TABLE IF NOT EXISTS drought.drought_spi_grid_assets (
    asset_id VARCHAR(128) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    method_version VARCHAR(128) NOT NULL REFERENCES drought.drought_methodology_revisions(method_version) ON DELETE RESTRICT,
    storage_uri TEXT NOT NULL,
    sha256_hex VARCHAR(64) NOT NULL CHECK (sha256_hex ~ '^[0-9a-f]{64}$'),
    file_bytes BIGINT NOT NULL CHECK (file_bytes >= 0),
    format_name VARCHAR(32) NOT NULL,
    windows_covered_csv VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Indicator availability summary per window
CREATE TABLE IF NOT EXISTS drought.drought_indicator_availability (
    availability_id VARCHAR(128) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    candidate_cells INTEGER NOT NULL CHECK (candidate_cells >= 0),
    eligible_cells INTEGER NOT NULL CHECK (eligible_cells >= 0 AND eligible_cells <= candidate_cells),
    excluded_cells INTEGER NOT NULL CHECK (excluded_cells >= 0),
    successful_fits INTEGER NOT NULL CHECK (successful_fits >= 0),
    failed_fits INTEGER NOT NULL CHECK (failed_fits >= 0),
    valid_reference_values INTEGER NOT NULL CHECK (valid_reference_values >= 0),
    valid_evaluation_values INTEGER NOT NULL CHECK (valid_evaluation_values >= 0),
    clipped_probabilities INTEGER NOT NULL CHECK (clipped_probabilities >= 0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 7. Precipitation anomalies & deficits
CREATE TABLE IF NOT EXISTS drought.drought_precipitation_anomalies (
    anomaly_id VARCHAR(160) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    entity_type VARCHAR(32) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    observed_mm DOUBLE PRECISION CHECK (observed_mm IS NULL OR observed_mm >= 0.0),
    reference_mean_mm DOUBLE PRECISION CHECK (reference_mean_mm IS NULL OR reference_mean_mm >= 0.0),
    reference_median_mm DOUBLE PRECISION CHECK (reference_median_mm IS NULL OR reference_median_mm >= 0.0),
    absolute_anomaly_mm DOUBLE PRECISION,
    percent_of_normal DOUBLE PRECISION CHECK (percent_of_normal IS NULL OR reference_mean_mm > 0.0),
    deficit_mm DOUBLE PRECISION CHECK (deficit_mm IS NULL OR deficit_mm >= 0.0),
    cumulative_deficit_mm DOUBLE PRECISION CHECK (cumulative_deficit_mm IS NULL OR cumulative_deficit_mm >= 0.0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. Spatial aggregate summaries (separating CELL_SPI_AREA_WEIGHTED_SUMMARY vs AGGREGATED_PRECIPITATION_SPI)
CREATE TABLE IF NOT EXISTS drought.drought_spatial_aggregate_summaries (
    summary_id VARCHAR(160) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('NATIONAL', 'PROVINCE', 'HYDROBASIN_L6')),
    entity_id VARCHAR(128) NOT NULL,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    aggregation_approach VARCHAR(64) NOT NULL CHECK (aggregation_approach IN ('CELL_SPI_AREA_WEIGHTED_SUMMARY', 'AGGREGATED_PRECIPITATION_SPI')),
    total_target_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_target_area_km2 > 0.0),
    valid_data_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_data_area_km2 >= 0.0),
    spi_value DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 9. National / regional severity area summaries (dual denominators)
CREATE TABLE IF NOT EXISTS drought.drought_severity_area_summaries (
    sev_summary_id VARCHAR(160) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    ym VARCHAR(7) NOT NULL CHECK (ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    severity_class VARCHAR(64) NOT NULL,
    area_km2 DOUBLE PRECISION NOT NULL CHECK (area_km2 >= 0.0),
    pct_of_total_target_area DOUBLE PRECISION NOT NULL CHECK (pct_of_total_target_area >= 0.0 AND pct_of_total_target_area <= 100.0),
    pct_of_valid_data_area DOUBLE PRECISION CHECK (pct_of_valid_data_area IS NULL OR (pct_of_valid_data_area >= 0.0 AND pct_of_valid_data_area <= 100.0)),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 10. Versioned meteorological drought episodes (RESEARCH_INDICATOR_EPISODE)
CREATE TABLE IF NOT EXISTS drought.drought_meteorological_episodes (
    episode_id VARCHAR(160) PRIMARY KEY,
    baseline_id VARCHAR(128) NOT NULL REFERENCES drought.drought_scientific_baselines(baseline_id) ON DELETE RESTRICT,
    method_version VARCHAR(128) NOT NULL REFERENCES drought.drought_methodology_revisions(method_version) ON DELETE RESTRICT,
    episode_category VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_INDICATOR_EPISODE' CHECK (episode_category = 'RESEARCH_INDICATOR_EPISODE'),
    entity_type VARCHAR(32) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    window_months INTEGER NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    start_ym VARCHAR(7) NOT NULL CHECK (start_ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    end_ym VARCHAR(7) NOT NULL CHECK (end_ym ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    duration_months INTEGER NOT NULL CHECK (duration_months >= 1),
    min_spi DOUBLE PRECISION NOT NULL CHECK (min_spi <= -1.0),
    peak_severity VARCHAR(64) NOT NULL,
    cumulative_magnitude DOUBLE PRECISION NOT NULL CHECK (cumulative_magnitude > 0.0),
    left_censored BOOLEAN NOT NULL DEFAULT FALSE,
    right_censored BOOLEAN NOT NULL DEFAULT FALSE,
    missing_data_interrupted BOOLEAN NOT NULL DEFAULT FALSE,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_dr2_episode_ym_order CHECK (start_ym <= end_ym)
);

-- 11. Multi-source cross-check comparisons (ERA5-Land, CHIRPS, GPCC, GHCN)
CREATE TABLE IF NOT EXISTS drought.drought_cross_source_comparisons (
    comparison_id VARCHAR(160) PRIMARY KEY,
    primary_source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    comparison_source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    basin_context VARCHAR(128) NOT NULL,
    common_matched_months INTEGER NOT NULL CHECK (common_matched_months >= 0),
    bias_mm DOUBLE PRECISION,
    mae_mm DOUBLE PRECISION CHECK (mae_mm IS NULL OR mae_mm >= 0.0),
    rmse_mm DOUBLE PRECISION CHECK (rmse_mm IS NULL OR rmse_mm >= 0.0),
    pearson_r DOUBLE PRECISION CHECK (pearson_r IS NULL OR (pearson_r >= -1.0 AND pearson_r <= 1.0)),
    spearman_r DOUBLE PRECISION CHECK (spearman_r IS NULL OR (spearman_r >= -1.0 AND spearman_r <= 1.0)),
    comparison_status VARCHAR(64) NOT NULL,
    common_station_input_limitation TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- Read-only application role grants (SELECT only)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.drought_methodology_revisions,
            drought.drought_scientific_baselines,
            drought.drought_spi_fit_parameters,
            drought.drought_spi_distribution_qc,
            drought.drought_spi_grid_assets,
            drought.drought_indicator_availability,
            drought.drought_precipitation_anomalies,
            drought.drought_spatial_aggregate_summaries,
            drought.drought_severity_area_summaries,
            drought.drought_meteorological_episodes,
            drought.drought_cross_source_comparisons
        TO afet360_app;
    END IF;
END $$;
