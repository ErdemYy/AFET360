-- DROUGHT-7: National Compound Drought, Flash Drought & Multi-Indicator Research Schema
-- Strict rules: additive only, no BYTEA, afet360_app SELECT-only, explicit provenance & caveats.

CREATE TABLE IF NOT EXISTS drought.drought_compound_indicator_registry (
    indicator_id TEXT PRIMARY KEY,
    domain TEXT NOT NULL,
    source_phase TEXT NOT NULL,
    baseline_period TEXT NOT NULL,
    evaluation_period TEXT NOT NULL,
    sign_convention TEXT NOT NULL,
    drought_threshold DOUBLE PRECISION NOT NULL,
    spatial_coverage TEXT NOT NULL,
    shared_input_group TEXT NOT NULL,
    artifact_sha256 TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_state_series (
    record_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    ym TEXT NOT NULL,
    period_role TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    spi_value DOUBLE PRECISION,
    spei_value DOUBLE PRECISION,
    ssmi_value DOUBLE PRECISION,
    sri_value DOUBLE PRECISION,
    t2m_anomaly_c DOUBLE PRECISION,
    compound_state TEXT NOT NULL,
    completeness_status TEXT NOT NULL,
    active_domain_count INTEGER NOT NULL,
    hot_stress_flag BOOLEAN NOT NULL DEFAULT FALSE,
    spi_spei_disagreement BOOLEAN NOT NULL DEFAULT FALSE,
    exploratory_domain_balanced_stress_score DOUBLE PRECISION,
    silent_reweighting_applied BOOLEAN NOT NULL DEFAULT FALSE,
    is_official_drought_index BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (entity_type, entity_id, ym, window_months, source_revision)
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_sensitivity_runs (
    run_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    period_role TEXT NOT NULL,
    valid_samples INTEGER NOT NULL,
    mean_abs_diff_equal4_vs_domain3 DOUBLE PRECISION,
    max_abs_diff_equal4_vs_domain3 DOUBLE PRECISION,
    mean_abs_diff_no_spi_vs_no_spei DOUBLE PRECISION,
    corr_equal4_vs_domain3 DOUBLE PRECISION,
    corr_no_spi_vs_no_spei DOUBLE PRECISION,
    pct_ge_1_equal4 DOUBLE PRECISION,
    pct_ge_1_domain3 DOUBLE PRECISION,
    pct_ge_1_no_spi DOUBLE PRECISION,
    pct_ge_1_no_spei DOUBLE PRECISION,
    method_artifact_sha256 TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_flash_pentad_percentiles (
    record_id BIGSERIAL PRIMARY KEY,
    pilot_region_id TEXT NOT NULL,
    depth_method_id TEXT NOT NULL,
    year INTEGER NOT NULL,
    pentad INTEGER NOT NULL CHECK (pentad >= 1 AND pentad <= 73),
    period_role TEXT NOT NULL,
    soil_moisture_m3_m3 DOUBLE PRECISION,
    percentile DOUBLE PRECISION,
    day_count INTEGER NOT NULL,
    leap_year_policy TEXT NOT NULL,
    gap_interpolation_applied BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (pilot_region_id, depth_method_id, year, pentad, source_revision)
);

CREATE TABLE IF NOT EXISTS drought.drought_flash_drought_events (
    event_id TEXT PRIMARY KEY,
    pilot_region_id TEXT NOT NULL,
    depth_method_id TEXT NOT NULL,
    pre_onset_year INTEGER NOT NULL,
    pre_onset_pentad INTEGER NOT NULL,
    pre_onset_pct DOUBLE PRECISION NOT NULL,
    drought_onset_year INTEGER NOT NULL,
    drought_onset_pentad INTEGER NOT NULL,
    onset_speed_pentads INTEGER NOT NULL,
    end_year INTEGER NOT NULL,
    end_pentad INTEGER NOT NULL,
    sustained_pentads INTEGER NOT NULL,
    min_percentile DOUBLE PRECISION NOT NULL,
    censoring_status TEXT NOT NULL,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    is_official_flash_drought_warning BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_flash_eddi_sesr_readiness (
    indicator_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    status TEXT NOT NULL,
    reason TEXT NOT NULL,
    monthly_substitution_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_heat_drought_records (
    record_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    ym TEXT NOT NULL,
    period_role TEXT NOT NULL,
    t2m_anomaly_c DOUBLE PRECISION,
    spei_3 DOUBLE PRECISION,
    ssmi_1 DOUBLE PRECISION,
    hot_dry_compound_flag BOOLEAN NOT NULL DEFAULT FALSE,
    met4r_context_aligned BOOLEAN NOT NULL DEFAULT TRUE,
    attribution_claim BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_modis_overlap (
    record_id BIGSERIAL PRIMARY KEY,
    pilot_region_id TEXT NOT NULL,
    ym TEXT NOT NULL,
    modis_baseline_period TEXT NOT NULL DEFAULT '2001-2020',
    vhi_value DOUBLE PRECISION,
    spi_3 DOUBLE PRECISION,
    spei_3 DOUBLE PRECISION,
    ssmi_1 DOUBLE PRECISION,
    sri_3 DOUBLE PRECISION,
    temporal_support_label TEXT NOT NULL,
    is_national_wall_to_wall BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_episodes (
    episode_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    start_ym TEXT NOT NULL,
    end_ym TEXT NOT NULL,
    duration_months INTEGER NOT NULL,
    peak_active_domains INTEGER NOT NULL,
    peak_exploratory_stress DOUBLE PRECISION,
    censoring_status TEXT NOT NULL,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_spatial_summaries (
    summary_id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    entity_name TEXT NOT NULL,
    period_role TEXT NOT NULL,
    window_months INTEGER NOT NULL,
    valid_data_area_km2 DOUBLE PRECISION NOT NULL,
    triple_drought_month_pct DOUBLE PRECISION,
    dual_drought_month_pct DOUBLE PRECISION,
    hot_dry_month_pct DOUBLE PRECISION,
    spi_spei_disagreement_pct DOUBLE PRECISION,
    dec_2025_compound_state TEXT,
    source_revision TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (entity_type, entity_id, period_role, window_months, source_revision)
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_data_quality_audit (
    audit_id TEXT PRIMARY KEY,
    phase TEXT NOT NULL DEFAULT 'DROUGHT-7',
    check_name TEXT NOT NULL,
    status TEXT NOT NULL,
    measured_value TEXT,
    notes TEXT,
    method_artifact_sha256 TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_compound_cross_hazard_handoffs (
    contract_id TEXT PRIMARY KEY,
    target_module TEXT NOT NULL,
    handoff_status TEXT NOT NULL,
    shared_fields_json JSONB NOT NULL,
    prohibited_claims_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Grant SELECT-only to afet360_app role (never INSERT/UPDATE/DELETE)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.drought_compound_indicator_registry,
            drought.drought_compound_state_series,
            drought.drought_compound_sensitivity_runs,
            drought.drought_flash_pentad_percentiles,
            drought.drought_flash_drought_events,
            drought.drought_flash_eddi_sesr_readiness,
            drought.drought_compound_heat_drought_records,
            drought.drought_compound_modis_overlap,
            drought.drought_compound_episodes,
            drought.drought_compound_spatial_summaries,
            drought.drought_compound_data_quality_audit,
            drought.drought_compound_cross_hazard_handoffs
        TO afet360_app;
    END IF;
END $$;
