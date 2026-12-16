-- AFET360 MET-5 Türkiye Extreme Precipitation & Wind Research (Additive Migration)
-- Down revision: met_0004_temperature_extremes
-- Preserves all MET-1..MET-4 tables; enforces source revision integrity, units,
-- measurement duration, temporal interval, official_warning=FALSE, synthetic separation,
-- and read-only SELECT grants for afet360_app.

-- 1. Precipitation threshold & episode definitions
CREATE TABLE IF NOT EXISTS meteorology.meteorology_precipitation_definitions (
    definition_id VARCHAR(64) PRIMARY KEY,
    definition_version VARCHAR(64) NOT NULL,
    threshold_mm DOUBLE PRECISION NOT NULL CHECK (threshold_mm >= 0.0),
    comparison_operator VARCHAR(8) NOT NULL CHECK (comparison_operator IN ('GE', 'GT')),
    unit VARCHAR(16) NOT NULL DEFAULT 'mm',
    accumulation_duration_hours INTEGER NOT NULL CHECK (accumulation_duration_hours BETWEEN 1 AND 120),
    source_basis TEXT NOT NULL,
    research_purpose TEXT NOT NULL,
    official_warning_threshold BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning_threshold = FALSE),
    scientific_limitation TEXT NOT NULL
);

-- 2. Precipitation computation runs
CREATE TABLE IF NOT EXISTS meteorology.meteorology_precipitation_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    license_status VARCHAR(64) NOT NULL DEFAULT 'PERMITTED',
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met5_prcp_run_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision),
    CONSTRAINT chk_met5_prcp_run_interval CHECK (period_end >= period_start)
);

-- 3. Multi-duration non-overlapping precipitation windows (1h, 3h, 6h, 12h, 24h, 48h, 72h)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_precipitation_windows (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_precipitation_runs(run_id),
    entity_id VARCHAR(128) NOT NULL,
    duration_hours INTEGER NOT NULL CHECK (duration_hours IN (1, 3, 6, 12, 24, 48, 72)),
    window_start_utc TIMESTAMPTZ,
    window_end_utc TIMESTAMPTZ,
    expected_duration_hours DOUBLE PRECISION NOT NULL CHECK (expected_duration_hours > 0),
    covered_duration_hours DOUBLE PRECISION NOT NULL CHECK (covered_duration_hours >= 0),
    missing_interval_hours DOUBLE PRECISION NOT NULL CHECK (missing_interval_hours >= 0),
    overlap_conflicts_count INTEGER NOT NULL DEFAULT 0 CHECK (overlap_conflicts_count >= 0),
    observed_accumulation_mm DOUBLE PRECISION,
    strict_complete_max_mm DOUBLE PRECISION,
    window_completeness VARCHAR(32) NOT NULL CHECK (
        window_completeness IN ('COMPLETE', 'PARTIAL', 'CONFLICTING_OVERLAP', 'NOT_AVAILABLE')
    ),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met5_win_order CHECK (window_end_utc IS NULL OR window_start_utc IS NULL OR window_end_utc > window_start_utc)
);

-- 4. Daily rainfall research episodes
CREATE TABLE IF NOT EXISTS meteorology.meteorology_precipitation_episodes (
    episode_id VARCHAR(128) PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_precipitation_runs(run_id),
    definition_id VARCHAR(64) NOT NULL,
    definition_version VARCHAR(64) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    duration_days INTEGER NOT NULL CHECK (duration_days >= 1),
    total_precipitation_mm DOUBLE PRECISION NOT NULL CHECK (total_precipitation_mm >= 0.0),
    peak_daily_accumulation_mm DOUBLE PRECISION NOT NULL CHECK (peak_daily_accumulation_mm >= 0.0),
    mean_daily_intensity_mm_per_day DOUBLE PRECISION NOT NULL CHECK (mean_daily_intensity_mm_per_day >= 0.0),
    start_boundary_status VARCHAR(64) NOT NULL,
    end_boundary_status VARCHAR(64) NOT NULL,
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    verified_storm BOOLEAN NOT NULL DEFAULT FALSE CHECK (verified_storm = FALSE),
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met5_rain_ep_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_met5_rain_ep_dur CHECK (duration_days = (end_date - start_date) + 1)
);

-- 5. Wind & gust threshold research definitions
CREATE TABLE IF NOT EXISTS meteorology.meteorology_wind_definitions (
    definition_id VARCHAR(64) PRIMARY KEY,
    definition_version VARCHAR(64) NOT NULL,
    variable_kind VARCHAR(32) NOT NULL CHECK (variable_kind IN ('SUSTAINED_WIND', 'WIND_GUST')),
    threshold_ms DOUBLE PRECISION NOT NULL CHECK (threshold_ms > 0.0),
    threshold_kmh DOUBLE PRECISION NOT NULL CHECK (threshold_kmh > 0.0),
    comparison_operator VARCHAR(8) NOT NULL CHECK (comparison_operator IN ('GE', 'GT')),
    source_basis TEXT NOT NULL,
    official_warning_threshold BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning_threshold = FALSE),
    beaufort_equated_to_gust BOOLEAN NOT NULL DEFAULT FALSE CHECK (beaufort_equated_to_gust = FALSE),
    scientific_limitation TEXT NOT NULL
);

-- 6. Wind & gust analysis runs
CREATE TABLE IF NOT EXISTS meteorology.meteorology_wind_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    license_status VARCHAR(64) NOT NULL DEFAULT 'PERMITTED',
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met5_wind_run_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision),
    CONSTRAINT chk_met5_wind_run_interval CHECK (period_end >= period_start)
);

-- 7. Wind & gust exceedances + circular direction summaries
CREATE TABLE IF NOT EXISTS meteorology.meteorology_wind_exceedances (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_wind_runs(run_id),
    entity_id VARCHAR(128) NOT NULL,
    variable_kind VARCHAR(32) NOT NULL CHECK (variable_kind IN ('SUSTAINED_WIND', 'WIND_GUST')),
    valid_observations INTEGER NOT NULL CHECK (valid_observations >= 0),
    max_observed_ms DOUBLE PRECISION,
    max_observed_kmh DOUBLE PRECISION,
    exceedance_ge_15ms INTEGER NOT NULL DEFAULT 0 CHECK (exceedance_ge_15ms >= 0),
    exceedance_ge_20ms INTEGER NOT NULL DEFAULT 0 CHECK (exceedance_ge_20ms >= 0),
    exceedance_ge_25ms INTEGER NOT NULL DEFAULT 0 CHECK (exceedance_ge_25ms >= 0),
    exceedance_ge_30ms INTEGER NOT NULL DEFAULT 0 CHECK (exceedance_ge_30ms >= 0),
    gust_lt_sustained_conflicts INTEGER NOT NULL DEFAULT 0 CHECK (gust_lt_sustained_conflicts >= 0),
    unit_circular_mean_deg DOUBLE PRECISION,
    resultant_vector_length_r DOUBLE PRECISION,
    vector_mean_speed_ms DOUBLE PRECISION,
    scalar_mean_speed_ms DOUBLE PRECISION,
    calm_count INTEGER NOT NULL DEFAULT 0 CHECK (calm_count >= 0),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Compound wind-rainfall observation candidates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_compound_weather_candidates (
    candidate_id VARCHAR(128) PRIMARY KEY,
    entity_id VARCHAR(128) NOT NULL,
    overlap_start_utc TIMESTAMPTZ NOT NULL,
    overlap_end_utc TIMESTAMPTZ NOT NULL,
    overlap_hours DOUBLE PRECISION NOT NULL CHECK (overlap_hours > 0.0),
    precipitation_mm DOUBLE PRECISION NOT NULL CHECK (precipitation_mm >= 0.0),
    precipitation_interval_hours DOUBLE PRECISION NOT NULL CHECK (precipitation_interval_hours > 0.0),
    max_overlapping_wind_ms DOUBLE PRECISION,
    max_overlapping_gust_ms DOUBLE PRECISION,
    temporal_alignment_class VARCHAR(64) NOT NULL CHECK (
        temporal_alignment_class IN ('TRUE_SUBDAILY_INTERVAL_OVERLAP', 'DAILY_COOCCURRENCE_ONLY')
    ),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    verified_storm BOOLEAN NOT NULL DEFAULT FALSE CHECK (verified_storm = FALSE),
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met5_comp_interval CHECK (overlap_end_utc > overlap_start_utc)
);

-- 9. Extreme Value Theory (GEV/GPD) adequacy readiness gates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_extreme_value_readiness (
    id BIGSERIAL PRIMARY KEY,
    entity_id VARCHAR(128) NOT NULL,
    variable_id VARCHAR(64) NOT NULL,
    method VARCHAR(32) NOT NULL CHECK (method IN ('GEV_BLOCK_MAXIMA', 'GPD_PEAKS_OVER_THRESHOLD')),
    complete_eligible_years INTEGER NOT NULL CHECK (complete_eligible_years >= 0),
    min_years_required INTEGER NOT NULL CHECK (min_years_required >= 1),
    declustered_exceedance_count INTEGER NOT NULL DEFAULT 0 CHECK (declustered_exceedance_count >= 0),
    homogenization_applied BOOLEAN NOT NULL DEFAULT FALSE,
    readiness_status VARCHAR(32) NOT NULL CHECK (
        readiness_status IN ('ADEQUATE_SYNTHETIC_ONLY', 'INSUFFICIENT_DATA', 'NOT_VALIDATED')
    ),
    return_levels_computed BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic_fixture BOOLEAN NOT NULL DEFAULT FALSE,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. MET-5 precipitation & wind quality audit gates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_precipitation_wind_quality (
    id BIGSERIAL PRIMARY KEY,
    dimension VARCHAR(64) NOT NULL,
    scope VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    detail TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_met5_prcp_win_lookup
    ON meteorology.meteorology_precipitation_windows(entity_id, duration_hours, window_completeness);
CREATE INDEX IF NOT EXISTS idx_met5_prcp_ep_lookup
    ON meteorology.meteorology_precipitation_episodes(entity_id, start_date);
CREATE INDEX IF NOT EXISTS idx_met5_wind_exc_lookup
    ON meteorology.meteorology_wind_exceedances(entity_id, variable_kind);
CREATE INDEX IF NOT EXISTS idx_met5_comp_lookup
    ON meteorology.meteorology_compound_weather_candidates(entity_id, overlap_start_utc);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA meteorology TO afet360_app;
        GRANT SELECT ON
            meteorology.meteorology_precipitation_definitions,
            meteorology.meteorology_precipitation_runs,
            meteorology.meteorology_precipitation_windows,
            meteorology.meteorology_precipitation_episodes,
            meteorology.meteorology_wind_definitions,
            meteorology.meteorology_wind_runs,
            meteorology.meteorology_wind_exceedances,
            meteorology.meteorology_compound_weather_candidates,
            meteorology.meteorology_extreme_value_readiness,
            meteorology.meteorology_precipitation_wind_quality
        TO afet360_app;
    END IF;
END
$$;
