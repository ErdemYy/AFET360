-- MET-9: Historical Meteorological Forecast Verification, Ensemble Skill & Calibration Readiness
-- Revision: met_0009_verification (21 chars <= varchar(32))
-- Down revision: met_0008_nwp_ensemble
-- No BYTEA binary storage; afet360_app receives SELECT-only privileges.

CREATE TABLE IF NOT EXISTS meteorology.meteorology_verification_studies (
    study_id TEXT PRIMARY KEY,
    study_name TEXT NOT NULL,
    model_id TEXT NOT NULL,
    observation_source_id TEXT NOT NULL,
    verification_scope TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    evaluation_start_utc TIMESTAMPTZ NOT NULL,
    evaluation_end_utc TIMESTAMPTZ NOT NULL,
    planned_init_days INTEGER NOT NULL DEFAULT 0,
    matched_init_days INTEGER NOT NULL DEFAULT 0,
    unique_stations INTEGER NOT NULL DEFAULT 0,
    transfer_bytes BIGINT NOT NULL DEFAULT 0,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_verification_packages (
    package_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    forecast_run_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    lead_hours INTEGER NOT NULL,
    member_scope TEXT NOT NULL,
    expected_bytes BIGINT NOT NULL DEFAULT 0,
    actual_bytes BIGINT NOT NULL DEFAULT 0,
    artifact_sha256 TEXT,
    acquisition_status TEXT NOT NULL,
    decode_status TEXT NOT NULL,
    matching_status TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_forecast_observation_pairs (
    match_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    station_id TEXT NOT NULL,
    observation_source_id TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    forecast_run_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    unit TEXT NOT NULL,
    forecast_lead_hours INTEGER NOT NULL,
    initialization_time_utc TIMESTAMPTZ NOT NULL,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    temporal_diff_seconds DOUBLE PRECISION NOT NULL,
    spatial_sampling_method TEXT NOT NULL,
    native_grid_id TEXT NOT NULL,
    forecast_value DOUBLE PRECISION NOT NULL,
    observation_value DOUBLE PRECISION NOT NULL,
    station_elevation_m DOUBLE PRECISION,
    model_orography_m DOUBLE PRECISION,
    source_asset_hash TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    match_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_met9_pairs_study_var_lead
    ON meteorology.meteorology_forecast_observation_pairs (study_id, variable_id, forecast_lead_hours);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_deterministic_verification (
    det_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    unit TEXT NOT NULL,
    lead_hours INTEGER,
    station_scope TEXT NOT NULL,
    verification_scope TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    eligible_sample_count INTEGER NOT NULL,
    rejected_sample_count INTEGER NOT NULL DEFAULT 0,
    bias DOUBLE PRECISION,
    mae DOUBLE PRECISION,
    rmse DOUBLE PRECISION,
    medae DOUBLE PRECISION,
    error_std DOUBLE PRECISION,
    pearson_r DOUBLE PRECISION,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_categorical_verification (
    cat_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    variable_id TEXT NOT NULL,
    unit TEXT NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    operator TEXT NOT NULL,
    threshold_definition_version TEXT NOT NULL,
    total_pairs INTEGER NOT NULL,
    hits INTEGER NOT NULL,
    misses INTEGER NOT NULL,
    false_alarms INTEGER NOT NULL,
    correct_negatives INTEGER NOT NULL,
    base_rate DOUBLE PRECISION,
    pod DOUBLE PRECISION,
    far DOUBLE PRECISION,
    csi DOUBLE PRECISION,
    frequency_bias DOUBLE PRECISION,
    specificity DOUBLE PRECISION,
    domain_negative_label_count INTEGER NOT NULL DEFAULT 0,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_ensemble_verification (
    ens_verif_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    unit TEXT NOT NULL,
    lead_hours INTEGER NOT NULL,
    expected_member_count INTEGER NOT NULL,
    actual_member_count INTEGER,
    roster_scope TEXT NOT NULL,
    sample_count INTEGER NOT NULL,
    mean_empirical_crps DOUBLE PRECISION,
    mean_fair_crps DOUBLE PRECISION,
    rmse_of_ensemble_mean DOUBLE PRECISION,
    rms_ensemble_spread DOUBLE PRECISION,
    spread_skill_ratio DOUBLE PRECISION,
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED',
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_brier_scores (
    brier_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    variable_id TEXT NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    operator TEXT NOT NULL,
    paired_sample_count INTEGER NOT NULL,
    member_denominator INTEGER NOT NULL,
    brier_score DOUBLE PRECISION,
    reference_probability DOUBLE PRECISION,
    reference_brier_score DOUBLE PRECISION,
    brier_skill_score DOUBLE PRECISION,
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED',
    reference_source_note TEXT NOT NULL,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_reliability_bins (
    rel_bin_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    brier_id TEXT REFERENCES meteorology.meteorology_brier_scores(brier_id) ON DELETE CASCADE,
    bin_index INTEGER NOT NULL,
    bin_lower DOUBLE PRECISION NOT NULL,
    bin_upper DOUBLE PRECISION NOT NULL,
    sample_count INTEGER NOT NULL,
    mean_forecast_prob DOUBLE PRECISION,
    observed_frequency DOUBLE PRECISION,
    base_rate DOUBLE PRECISION,
    is_empty BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_rank_histograms (
    rank_hist_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    variable_id TEXT NOT NULL,
    lead_hours INTEGER NOT NULL,
    member_count INTEGER NOT NULL,
    num_rank_bins INTEGER NOT NULL,
    sample_count INTEGER NOT NULL,
    bin_counts_json JSONB NOT NULL,
    edge_bin_fraction DOUBLE PRECISION,
    tie_handling_method TEXT NOT NULL,
    diagnostic_note TEXT NOT NULL,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_spread_skill (
    spread_skill_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    variable_id TEXT NOT NULL,
    lead_hours INTEGER NOT NULL,
    sample_count INTEGER NOT NULL,
    member_count INTEGER,
    rmse_of_ensemble_mean DOUBLE PRECISION,
    rms_ensemble_spread DOUBLE PRECISION,
    spread_skill_ratio DOUBLE PRECISION,
    scientific_note TEXT NOT NULL,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_baseline_comparisons (
    baseline_id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE CASCADE,
    baseline_type TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    lead_hours INTEGER,
    matched_sample_count INTEGER NOT NULL,
    model_rmse DOUBLE PRECISION,
    baseline_rmse DOUBLE PRECISION,
    mse_skill_score DOUBLE PRECISION,
    mae_skill_score DOUBLE PRECISION,
    baseline_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    limitation_note TEXT NOT NULL,
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_calibration_readiness (
    readiness_id TEXT PRIMARY KEY,
    study_id TEXT REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE SET NULL,
    model_status TEXT NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    readiness_status TEXT NOT NULL DEFAULT 'NOT_MODEL_READY',
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED',
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    forecast_active BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE,
    negative_label_count INTEGER NOT NULL DEFAULT 0,
    matched_deterministic_days INTEGER NOT NULL DEFAULT 0,
    matched_full_ensemble_days INTEGER NOT NULL DEFAULT 0,
    strict_as_of_verified_days INTEGER NOT NULL DEFAULT 0,
    blockers_json JSONB NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    method_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meteorology.meteorology_verification_quality (
    quality_id TEXT PRIMARY KEY,
    study_id TEXT REFERENCES meteorology.meteorology_verification_studies(study_id) ON DELETE SET NULL,
    planned_cases INTEGER NOT NULL DEFAULT 0,
    acquired_cases INTEGER NOT NULL DEFAULT 0,
    decoded_cases INTEGER NOT NULL DEFAULT 0,
    strictly_comparable_matches INTEGER NOT NULL DEFAULT 0,
    rejected_matches INTEGER NOT NULL DEFAULT 0,
    strict_as_of_eligible_cases INTEGER NOT NULL DEFAULT 0,
    transfer_bytes BIGINT NOT NULL DEFAULT 0,
    quality_status TEXT NOT NULL,
    scientific_note TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            meteorology.meteorology_verification_studies,
            meteorology.meteorology_verification_packages,
            meteorology.meteorology_forecast_observation_pairs,
            meteorology.meteorology_deterministic_verification,
            meteorology.meteorology_categorical_verification,
            meteorology.meteorology_ensemble_verification,
            meteorology.meteorology_brier_scores,
            meteorology.meteorology_reliability_bins,
            meteorology.meteorology_rank_histograms,
            meteorology.meteorology_spread_skill,
            meteorology.meteorology_baseline_comparisons,
            meteorology.meteorology_calibration_readiness,
            meteorology.meteorology_verification_quality
        TO afet360_app;
    END IF;
END
$$;
