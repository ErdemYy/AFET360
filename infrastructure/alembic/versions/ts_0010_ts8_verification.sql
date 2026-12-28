-- TSUNAMI-8: Scientific Verification, Uncertainty & ML Readiness (4 additive tables)
-- Total tsunami tables: 52 + 4 = 56. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_verification_classes (
    class_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    is_scientific_model_validation BOOLEAN NOT NULL DEFAULT FALSE,
    evidence TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_observation_match_metrics (
    metric_domain TEXT PRIMARY KEY,
    compatible_pair_count INTEGER NOT NULL CHECK (compatible_pair_count >= 0),
    status TEXT NOT NULL,
    bias DOUBLE PRECISION,
    mae DOUBLE PRECISION,
    rmse DOUBLE PRECISION,
    iou DOUBLE PRECISION,
    is_operational_validation BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_operational_validation = FALSE),
    detail_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_uncertainty_decomposition (
    axis_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    detail TEXT NOT NULL,
    scenarios_counted_as_probabilities BOOLEAN NOT NULL DEFAULT FALSE CHECK (scenarios_counted_as_probabilities = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_ml_readiness_matrix (
    dimension TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    value_summary TEXT NOT NULL,
    model_status TEXT NOT NULL DEFAULT 'MODEL_NOT_TRAINED' CHECK (model_status = 'MODEL_NOT_TRAINED'),
    calibration_status TEXT NOT NULL DEFAULT 'NOT_CALIBRATED' CHECK (calibration_status = 'NOT_CALIBRATED'),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_verification_classes,
    tsunami.tsunami_observation_match_metrics,
    tsunami.tsunami_uncertainty_decomposition,
    tsunami.tsunami_ml_readiness_matrix
TO afet360_app;
