-- DROUGHT-9: Seasonal Drought Forecast Verification & Calibration Readiness Schema
-- Strict rules: additive only, 15 tables, 0 BYTEA, afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS drought.seasonal_forecast_sources (
    source_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    model TEXT NOT NULL,
    system_version TEXT NOT NULL,
    forecast_edition TEXT NOT NULL,
    hindcast_period TEXT NOT NULL,
    ensemble_roster TEXT NOT NULL,
    native_resolution_deg DOUBLE PRECISION NOT NULL,
    data_license TEXT NOT NULL,
    acquisition_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.seasonal_forecast_runs (
    run_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_sources(source_id),
    data_class TEXT NOT NULL,
    forecast_reference_time TIMESTAMPTZ NOT NULL,
    publication_time TIMESTAMPTZ,
    acquisition_time TIMESTAMPTZ,
    model_system_version TEXT NOT NULL,
    lead_month INTEGER NOT NULL,
    valid_period_start DATE NOT NULL,
    valid_period_end DATE NOT NULL,
    forecast_revision TEXT NOT NULL,
    raw_file_sha256 TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.seasonal_forecast_members (
    member_record_id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_runs(run_id),
    member_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    value_converted DOUBLE PRECISION,
    unit TEXT NOT NULL,
    qc_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (run_id, member_id, variable_id, entity_id)
);

CREATE TABLE IF NOT EXISTS drought.seasonal_forecast_coverage (
    coverage_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_sources(source_id),
    data_class TEXT NOT NULL,
    init_months_count INTEGER NOT NULL,
    lead_months_json JSONB NOT NULL,
    expected_member_count INTEGER NOT NULL,
    completeness_fraction DOUBLE PRECISION NOT NULL,
    roster_scope TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.seasonal_forecast_grid_crosswalk (
    crosswalk_id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_sources(source_id),
    forecast_cell_id TEXT NOT NULL,
    target_entity_type TEXT NOT NULL,
    target_entity_id TEXT NOT NULL,
    intersection_area_km2 DOUBLE PRECISION NOT NULL,
    weight_fraction DOUBLE PRECISION NOT NULL,
    is_downscaling_model BOOLEAN NOT NULL DEFAULT FALSE,
    native_resolution_preserved BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS drought.seasonal_model_climatologies (
    clim_id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_sources(source_id),
    system_version TEXT NOT NULL,
    init_month INTEGER NOT NULL,
    lead_month INTEGER NOT NULL,
    valid_month INTEGER NOT NULL,
    entity_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    held_out_year INTEGER NOT NULL,
    training_year_count INTEGER NOT NULL,
    clim_mean DOUBLE PRECISION,
    clim_std DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_forecast_indicators (
    indicator_record_id BIGSERIAL PRIMARY KEY,
    run_id TEXT REFERENCES drought.seasonal_forecast_runs(run_id),
    data_class TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    target_ym TEXT NOT NULL,
    observed_data_cutoff TEXT NOT NULL,
    observation_month_count INTEGER NOT NULL,
    forecast_month_count INTEGER NOT NULL,
    fitted_baseline_id TEXT NOT NULL,
    ensemble_mean_value DOUBLE PRECISION,
    raw_exceedance_prob_m1 DOUBLE PRECISION,
    calibrated_probability DOUBLE PRECISION,
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_forecast_ensemble_statistics (
    stat_id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES drought.seasonal_forecast_runs(run_id),
    entity_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    expected_member_count INTEGER NOT NULL,
    qc_valid_member_count INTEGER NOT NULL,
    roster_scope TEXT NOT NULL,
    ensemble_mean DOUBLE PRECISION,
    ensemble_median DOUBLE PRECISION,
    ensemble_std DOUBLE PRECISION,
    raw_exceedance_fraction DOUBLE PRECISION,
    calibrated_probability DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_verification_pairs (
    pair_id BIGSERIAL PRIMARY KEY,
    data_class TEXT NOT NULL,
    baseline_or_model_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    lead_month INTEGER NOT NULL,
    entity_id TEXT NOT NULL,
    init_ym TEXT NOT NULL,
    valid_ym TEXT NOT NULL,
    split_role TEXT NOT NULL,
    forecast_value DOUBLE PRECISION,
    observed_value DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_reference_baselines (
    baseline_procedure_id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    verification_label TEXT NOT NULL DEFAULT 'RETROSPECTIVE_BASELINE_VERIFICATION',
    cutoff_enforced BOOLEAN NOT NULL DEFAULT TRUE,
    is_trained_ml_model BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_deterministic_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    baseline_or_model_id TEXT NOT NULL,
    data_class TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    lead_month INTEGER NOT NULL,
    split_role TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    sample_count INTEGER NOT NULL,
    unique_init_years INTEGER NOT NULL,
    mae DOUBLE PRECISION,
    rmse DOUBLE PRECISION,
    bias DOUBLE PRECISION,
    medae DOUBLE PRECISION,
    pearson_r DOUBLE PRECISION,
    spearman_rho DOUBLE PRECISION,
    msess DOUBLE PRECISION,
    mae_ci95_low DOUBLE PRECISION,
    mae_ci95_high DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_categorical_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    baseline_or_model_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    lead_month INTEGER NOT NULL,
    split_role TEXT NOT NULL,
    threshold DOUBLE PRECISION NOT NULL,
    hits INTEGER NOT NULL,
    misses INTEGER NOT NULL,
    false_alarms INTEGER NOT NULL,
    correct_negatives INTEGER NOT NULL,
    pod DOUBLE PRECISION,
    far DOUBLE PRECISION,
    csi DOUBLE PRECISION,
    frequency_bias DOUBLE PRECISION,
    ets DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_probabilistic_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    baseline_or_model_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    lead_month INTEGER NOT NULL,
    split_role TEXT NOT NULL,
    threshold DOUBLE PRECISION NOT NULL,
    member_count INTEGER NOT NULL,
    sample_count INTEGER NOT NULL,
    empirical_crps DOUBLE PRECISION,
    fair_crps DOUBLE PRECISION,
    brier_score DOUBLE PRECISION,
    brier_skill_score DOUBLE PRECISION,
    spread_skill_ratio DOUBLE PRECISION,
    rank_histogram_json JSONB,
    reliability_bins_json JSONB,
    calibrated_probability DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS drought.drought_calibration_readiness (
    method_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    requires_heldout_hindcast BOOLEAN NOT NULL DEFAULT TRUE,
    operational_calibration_active BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drought.drought_prospective_capture (
    snapshot_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    model_system_version TEXT NOT NULL,
    issue_time_utc TIMESTAMPTZ NOT NULL,
    publication_time_utc TIMESTAMPTZ,
    ingestion_time_utc TIMESTAMPTZ NOT NULL,
    raw_file_sha256 TEXT NOT NULL,
    provider_revision TEXT NOT NULL,
    forecast_cutoff_utc TIMESTAMPTZ NOT NULL,
    data_vintage_id TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.seasonal_forecast_sources,
            drought.seasonal_forecast_runs,
            drought.seasonal_forecast_members,
            drought.seasonal_forecast_coverage,
            drought.seasonal_forecast_grid_crosswalk,
            drought.seasonal_model_climatologies,
            drought.drought_forecast_indicators,
            drought.drought_forecast_ensemble_statistics,
            drought.drought_verification_pairs,
            drought.drought_reference_baselines,
            drought.drought_deterministic_metrics,
            drought.drought_categorical_metrics,
            drought.drought_probabilistic_metrics,
            drought.drought_calibration_readiness,
            drought.drought_prospective_capture
        TO afet360_app;
    END IF;
END $$;
