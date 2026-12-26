-- DROUGHT-8: National Historical Drought Inventory, Agricultural Impacts & Economic Schema
-- Strict rules: additive only, 14 tables, 0 BYTEA, afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS drought.drought_source_documents (
    document_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    title TEXT NOT NULL,
    data_license TEXT NOT NULL,
    access_terms TEXT NOT NULL,
    acquisition_permission TEXT NOT NULL,
    redistribution_permission TEXT NOT NULL,
    expected_coverage TEXT NOT NULL,
    actual_coverage TEXT NOT NULL,
    acquisition_status TEXT NOT NULL,
    source_url TEXT NOT NULL,
    retrieval_timestamp TIMESTAMPTZ,
    sha256 TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_historical_source_records (
    source_record_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES drought.drought_source_documents(document_id),
    reported_period_label TEXT NOT NULL,
    start_year INTEGER,
    end_year INTEGER,
    date_precision TEXT NOT NULL,
    spatial_scope TEXT NOT NULL,
    evidence_tier TEXT NOT NULL,
    summary_text TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_canonical_events (
    canonical_event_id TEXT PRIMARY KEY,
    canonical_episode_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    start_year INTEGER NOT NULL,
    end_year INTEGER NOT NULL,
    date_precision TEXT NOT NULL,
    spatial_scope TEXT NOT NULL,
    status TEXT NOT NULL,
    source_record_count INTEGER NOT NULL,
    highest_evidence_tier TEXT NOT NULL,
    is_official_declaration BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_event_reconciliations (
    reconciliation_id BIGSERIAL PRIMARY KEY,
    canonical_event_id TEXT NOT NULL REFERENCES drought.drought_canonical_events(canonical_event_id),
    source_record_id TEXT NOT NULL REFERENCES drought.drought_historical_source_records(source_record_id),
    reconciliation_status TEXT NOT NULL,
    reconciliation_evidence TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (canonical_event_id, source_record_id)
);

CREATE TABLE IF NOT EXISTS drought.drought_impact_observations (
    observation_id TEXT PRIMARY KEY,
    canonical_event_id TEXT REFERENCES drought.drought_canonical_events(canonical_event_id),
    document_id TEXT NOT NULL REFERENCES drought.drought_source_documents(document_id),
    impact_domain TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    observation_year INTEGER,
    date_precision TEXT NOT NULL,
    evidence_tier TEXT NOT NULL,
    causal_attribution_verified BOOLEAN NOT NULL DEFAULT FALSE,
    summary TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_crop_registry (
    crop_id TEXT PRIMARY KEY,
    name_tr TEXT NOT NULL,
    season_type TEXT NOT NULL,
    tuik_group TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_crop_calendars (
    calendar_id BIGSERIAL PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES drought.drought_crop_registry(crop_id),
    agroclimatic_region TEXT NOT NULL,
    season_type TEXT NOT NULL,
    sowing_months_json JSONB NOT NULL,
    flowering_months_json JSONB NOT NULL,
    harvest_months_json JSONB NOT NULL,
    critical_drought_windows_json JSONB NOT NULL,
    irrigation_context TEXT NOT NULL,
    UNIQUE (crop_id, agroclimatic_region)
);

CREATE TABLE IF NOT EXISTS drought.drought_agricultural_statistics (
    stat_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    crop_id TEXT NOT NULL,
    observation_year INTEGER NOT NULL,
    production_tonnes DOUBLE PRECISION,
    planted_area_hectares DOUBLE PRECISION,
    harvested_area_hectares DOUBLE PRECISION,
    yield_kg_per_hectare DOUBLE PRECISION,
    original_unit TEXT NOT NULL,
    record_status TEXT NOT NULL,
    identity_qa_status TEXT NOT NULL,
    source_revision TEXT NOT NULL,
    publication_time TIMESTAMPTZ,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (entity_type, entity_id, crop_id, observation_year, source_revision)
);

CREATE TABLE IF NOT EXISTS drought.drought_yield_anomaly_records (
    anomaly_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    crop_id TEXT NOT NULL,
    observation_year INTEGER NOT NULL,
    period_role TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    yield_kg_per_hectare DOUBLE PRECISION,
    pct_anom_vs_ref_mean DOUBLE PRECISION,
    pct_anom_vs_ref_median DOUBLE PRECISION,
    standardized_yield_anom DOUBLE PRECISION,
    detrended_pct_anom DOUBLE PRECISION,
    detrended_z_score DOUBLE PRECISION,
    is_yield_forecast BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (entity_type, entity_id, crop_id, observation_year, baseline_id)
);

CREATE TABLE IF NOT EXISTS drought.drought_water_resource_impacts (
    water_impact_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES drought.drought_source_documents(document_id),
    impact_category TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    observation_year INTEGER,
    date_precision TEXT NOT NULL,
    quantitative_value DOUBLE PRECISION,
    unit TEXT,
    evidence_tier TEXT NOT NULL,
    drought_causation_documented BOOLEAN NOT NULL DEFAULT FALSE,
    summary TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_economic_impact_records (
    economic_record_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES drought.drought_source_documents(document_id),
    economic_class TEXT NOT NULL,
    original_amount DOUBLE PRECISION,
    currency TEXT,
    price_year INTEGER,
    nominal_or_real TEXT NOT NULL,
    real_deflated_amount DOUBLE PRECISION,
    deflator_formula TEXT,
    economic_sector TEXT NOT NULL,
    spatial_scope_level TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    estimate_or_observed TEXT NOT NULL,
    uncertainty_status TEXT NOT NULL,
    evidence_tier TEXT NOT NULL,
    economic_loss_prediction_active BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_impact_indicator_links (
    link_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    crop_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    period_role TEXT NOT NULL,
    sample_count INTEGER NOT NULL,
    pearson_r DOUBLE PRECISION,
    spearman_rho DOUBLE PRECISION,
    bootstrap_ci95_low DOUBLE PRECISION,
    bootstrap_ci95_high DOUBLE PRECISION,
    irrigation_status TEXT NOT NULL,
    correlation_is_not_causation BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_impact_coverage (
    coverage_id TEXT PRIMARY KEY,
    domain TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    target_entities_count INTEGER NOT NULL,
    observed_entities_count INTEGER NOT NULL,
    coverage_status TEXT NOT NULL,
    notes TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_label_readiness (
    label_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    event_year INTEGER NOT NULL,
    label_domain TEXT NOT NULL,
    label_state TEXT NOT NULL,
    publication_year INTEGER,
    is_negative_example BOOLEAN NOT NULL DEFAULT FALSE,
    as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    reason TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.drought_source_documents,
            drought.drought_historical_source_records,
            drought.drought_canonical_events,
            drought.drought_event_reconciliations,
            drought.drought_impact_observations,
            drought.drought_crop_registry,
            drought.drought_crop_calendars,
            drought.drought_agricultural_statistics,
            drought.drought_yield_anomaly_records,
            drought.drought_water_resource_impacts,
            drought.drought_economic_impact_records,
            drought.drought_impact_indicator_links,
            drought.drought_impact_coverage,
            drought.drought_label_readiness
        TO afet360_app;
    END IF;
END $$;
