-- AVALANCHE-8: Model Verification, Data Adequacy, Uncertainty & Calibration Readiness Schema
-- 12 additive tables -> 104 total avalanche tables.
-- Strictly read-only for afet360_app; 0 BYTEA columns; real vs synthetic separation enforced.

CREATE TABLE IF NOT EXISTS avalanche.avalanche_verification_definitions (
    protocol_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL,
    verification_target TEXT NOT NULL,
    required_label_type TEXT NOT NULL,
    applicable_metrics_json JSONB NOT NULL,
    software_test_equals_scientific_validation BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_validation_datasets (
    dataset_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL,
    source_manifest_sha256 TEXT NOT NULL,
    strict_as_of_status TEXT NOT NULL,
    independent_sample_count INTEGER NOT NULL DEFAULT 0,
    verified_negative_count INTEGER NOT NULL DEFAULT 0,
    adequacy_status TEXT NOT NULL,
    metadata_json JSONB,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_eligible_event_labels (
    label_audit_id TEXT PRIMARY KEY,
    canonical_event_id TEXT NOT NULL,
    event_year INTEGER,
    province_code TEXT,
    geometry_type TEXT,
    event_time_precision TEXT,
    assigned_label_types_json JSONB NOT NULL,
    spatial_validation_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    temporal_validation_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    meteorological_matching_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    runout_validation_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    impact_validation_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_negative_label_evidence (
    negative_evidence_id TEXT PRIMARY KEY,
    spatial_support_id TEXT NOT NULL,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    verification_method TEXT NOT NULL,
    observation_provenance_verified BOOLEAN NOT NULL DEFAULT FALSE,
    adequacy_status TEXT NOT NULL,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_baseline_methods (
    baseline_id TEXT PRIMARY KEY,
    family TEXT NOT NULL,
    current_status TEXT NOT NULL,
    fit_permitted BOOLEAN NOT NULL DEFAULT FALSE,
    required_data_for_validation TEXT NOT NULL,
    av4r_score_is_event_probability BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_temporal_splits (
    temporal_split_id TEXT PRIMARY KEY,
    dataset_id TEXT REFERENCES avalanche.avalanche_validation_datasets(dataset_id),
    split_status TEXT NOT NULL,
    embargo_days INTEGER NOT NULL DEFAULT 14,
    train_seasons_json JSONB NOT NULL,
    val_seasons_json JSONB NOT NULL,
    test_seasons_json JSONB NOT NULL,
    event_group_leakage_detected BOOLEAN NOT NULL DEFAULT FALSE,
    rolling_window_overlap_detected BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_spatial_splits (
    spatial_split_id TEXT PRIMARY KEY,
    dataset_id TEXT REFERENCES avalanche.avalanche_validation_datasets(dataset_id),
    group_key TEXT NOT NULL,
    split_status TEXT NOT NULL,
    group_count INTEGER NOT NULL DEFAULT 0,
    folds_json JSONB NOT NULL,
    spatial_leakage_detected BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_verification_results (
    result_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL,
    metric_family TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    sample_count INTEGER NOT NULL DEFAULT 0,
    metrics_json JSONB NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_verification_uncertainty (
    uncertainty_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL,
    bootstrap_scheme TEXT NOT NULL,
    adequacy_status TEXT NOT NULL,
    independent_group_count INTEGER NOT NULL DEFAULT 0,
    point_estimate DOUBLE PRECISION,
    ci_95_lower DOUBLE PRECISION,
    ci_95_upper DOUBLE PRECISION,
    pixel_count_inflation_prohibited BOOLEAN NOT NULL DEFAULT TRUE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_calibration_readiness (
    calibration_method_id TEXT PRIMARY KEY,
    calibration_status TEXT NOT NULL,
    feasible_now BOOLEAN NOT NULL DEFAULT FALSE,
    requires_train_val_test_split BOOLEAN NOT NULL DEFAULT TRUE,
    blocker_reason TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_model_readiness_matrix (
    readiness_record_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL,
    phase_origin TEXT NOT NULL,
    dimensions_json JSONB NOT NULL,
    root_cause_of_inadequacy TEXT NOT NULL,
    required_future_data_json JSONB NOT NULL,
    composite_percentage_prohibited BOOLEAN NOT NULL DEFAULT TRUE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_prospective_capture_contracts (
    capture_contract_id TEXT PRIMARY KEY,
    source_category TEXT NOT NULL,
    cadence TEXT NOT NULL,
    publication_lag_minutes INTEGER NOT NULL,
    access_permission TEXT NOT NULL,
    revision_policy TEXT NOT NULL,
    license TEXT NOT NULL,
    qc_contract TEXT NOT NULL,
    freshness_sla_hours INTEGER NOT NULL,
    fallback_plan TEXT NOT NULL,
    live_downloader_active BOOLEAN NOT NULL DEFAULT FALSE,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    avalanche.avalanche_verification_definitions,
    avalanche.avalanche_validation_datasets,
    avalanche.avalanche_eligible_event_labels,
    avalanche.avalanche_negative_label_evidence,
    avalanche.avalanche_baseline_methods,
    avalanche.avalanche_temporal_splits,
    avalanche.avalanche_spatial_splits,
    avalanche.avalanche_verification_results,
    avalanche.avalanche_verification_uncertainty,
    avalanche.avalanche_calibration_readiness,
    avalanche.avalanche_model_readiness_matrix,
    avalanche.avalanche_prospective_capture_contracts
TO afet360_app;
