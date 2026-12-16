-- AFET360 MET-4 Türkiye Temperature Extremes, Heatwave, Cold-Wave, Frost & Compound Heat (Additive Migration)
-- Down revision: met_0003_climatology_extremes
-- Preserves all MET-1, MET-2, and MET-3 tables untouched; enforces source revision integrity,
-- temporal intervals, baseline version, threshold method, data origin, synthetic separation,
-- official_warning=FALSE guard, and read-only SELECT grants for afet360_app.

-- 1. Temperature episode research definitions
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_episode_definitions (
    definition_id VARCHAR(64) PRIMARY KEY,
    definition_version VARCHAR(64) NOT NULL,
    hazard_type VARCHAR(32) NOT NULL CHECK (
        hazard_type IN ('HEATWAVE', 'COLD_WAVE', 'COMPOUND_HEAT')
    ),
    concept_id VARCHAR(64) NOT NULL,
    threshold_type VARCHAR(32) NOT NULL CHECK (
        threshold_type IN (
            'CALENDAR_DAY_PERCENTILE',
            'ABSOLUTE_FIXED',
            'COMPOUND_PERCENTILE',
            'COMPOUND_MIXED'
        )
    ),
    min_duration_days INTEGER NOT NULL CHECK (min_duration_days >= 1 AND min_duration_days <= 30),
    percentile_value DOUBLE PRECISION,
    absolute_threshold_c DOUBLE PRECISION,
    inequality VARCHAR(8) NOT NULL CHECK (inequality IN ('GT', 'GE', 'LT', 'LE')),
    baseline_period VARCHAR(32) NOT NULL CHECK (baseline_period IN ('1991-2020', 'NONE_ABSOLUTE')),
    cross_year_policy VARCHAR(64) NOT NULL,
    quantile_method VARCHAR(32) NOT NULL,
    leap_day_method_version VARCHAR(64) NOT NULL,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    description_en TEXT NOT NULL,
    scientific_limitation TEXT NOT NULL
);

-- 2. Temperature episode computation runs
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_episode_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('STATION', 'ERA5_NATIVE_CELL')),
    baseline_version VARCHAR(64) NOT NULL,
    threshold_method VARCHAR(64) NOT NULL,
    evaluation_start DATE NOT NULL,
    evaluation_end DATE NOT NULL,
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met4_run_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision),
    CONSTRAINT chk_met4_run_eval_interval CHECK (evaluation_end >= evaluation_start)
);

-- 3. Detected heatwave, cold-wave, and compound day/night heat research episodes
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_episodes (
    episode_id VARCHAR(128) PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_temperature_episode_runs(run_id),
    definition_id VARCHAR(64) NOT NULL REFERENCES meteorology.meteorology_temperature_episode_definitions(definition_id),
    entity_id VARCHAR(128) NOT NULL,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('STATION', 'ERA5_NATIVE_CELL')),
    hazard_type VARCHAR(32) NOT NULL CHECK (
        hazard_type IN ('HEATWAVE', 'COLD_WAVE', 'COMPOUND_HEAT')
    ),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    assigned_year INTEGER NOT NULL CHECK (assigned_year BETWEEN 1900 AND 2100),
    duration_days INTEGER NOT NULL CHECK (duration_days >= 1),
    crosses_calendar_year BOOLEAN NOT NULL DEFAULT FALSE,
    peak_temperature_c DOUBLE PRECISION NOT NULL,
    mean_temperature_c DOUBLE PRECISION NOT NULL,
    max_threshold_exceedance_c DOUBLE PRECISION NOT NULL,
    cumulative_exceedance_c DOUBLE PRECISION NOT NULL,
    secondary_peak_tmin_c DOUBLE PRECISION,
    secondary_mean_tmin_c DOUBLE PRECISION,
    baseline_support_min_years INTEGER NOT NULL DEFAULT 0 CHECK (baseline_support_min_years BETWEEN 0 AND 30),
    missing_days_adjacent_before INTEGER NOT NULL DEFAULT 0 CHECK (missing_days_adjacent_before >= 0),
    missing_days_adjacent_after INTEGER NOT NULL DEFAULT 0 CHECK (missing_days_adjacent_after >= 0),
    continuity_unverified_by_missing_neighbor BOOLEAN NOT NULL DEFAULT FALSE,
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_warning = FALSE),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met4_episode_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_met4_episode_duration CHECK (duration_days = (end_date - start_date) + 1)
);

-- 4. Annual station/cell temperature metrics (frost, ice, tropical nights, compound counts)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_episode_metrics (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_temperature_episode_runs(run_id),
    entity_id VARCHAR(128) NOT NULL,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('STATION', 'ERA5_NATIVE_CELL')),
    metric_year INTEGER NOT NULL CHECK (metric_year BETWEEN 1900 AND 2100),
    valid_tmax_days INTEGER NOT NULL CHECK (valid_tmax_days BETWEEN 0 AND 366),
    valid_tmin_days INTEGER NOT NULL CHECK (valid_tmin_days BETWEEN 0 AND 366),
    frost_days_fd INTEGER,
    ice_days_id INTEGER,
    tropical_nights_tr INTEGER,
    last_spring_frost_date DATE,
    first_autumn_frost_date DATE,
    frost_free_span_days INTEGER,
    compound_tx90p_tn90p_days INTEGER,
    compound_tx90p_tr20_days INTEGER,
    completeness_status VARCHAR(32) NOT NULL CHECK (
        completeness_status IN ('COMPLETE', 'PARTIAL', 'NOT_AVAILABLE')
    ),
    data_origin VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Per-station / per-cell MET-4 eligibility and readiness
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_readiness (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_temperature_episode_runs(run_id),
    entity_id VARCHAR(128) NOT NULL,
    entity_type VARCHAR(32) NOT NULL CHECK (entity_type IN ('STATION', 'ERA5_NATIVE_CELL')),
    province_id VARCHAR(32),
    tx90_eligible_doys INTEGER NOT NULL CHECK (tx90_eligible_doys BETWEEN 0 AND 365),
    tn10_eligible_doys INTEGER NOT NULL CHECK (tn10_eligible_doys BETWEEN 0 AND 365),
    tn90_eligible_doys INTEGER NOT NULL CHECK (tn90_eligible_doys BETWEEN 0 AND 365),
    eval_tx_days INTEGER NOT NULL CHECK (eval_tx_days >= 0),
    eval_tn_days INTEGER NOT NULL CHECK (eval_tn_days >= 0),
    heatwave_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    cold_wave_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    compound_heat_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    readiness_status VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. MET-4 data quality & scientific boundary audit gates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_temperature_quality (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) REFERENCES meteorology.meteorology_temperature_episode_runs(run_id),
    dimension VARCHAR(64) NOT NULL,
    scope VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    detail TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_met4_episodes_lookup
    ON meteorology.meteorology_temperature_episodes(hazard_type, definition_id, entity_id, assigned_year);
CREATE INDEX IF NOT EXISTS idx_met4_metrics_lookup
    ON meteorology.meteorology_temperature_episode_metrics(entity_id, metric_year);
CREATE INDEX IF NOT EXISTS idx_met4_readiness_lookup
    ON meteorology.meteorology_temperature_readiness(entity_id, readiness_status);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA meteorology TO afet360_app;
        GRANT SELECT ON
            meteorology.meteorology_temperature_episode_definitions,
            meteorology.meteorology_temperature_episode_runs,
            meteorology.meteorology_temperature_episodes,
            meteorology.meteorology_temperature_episode_metrics,
            meteorology.meteorology_temperature_readiness,
            meteorology.meteorology_temperature_quality
        TO afet360_app;
    END IF;
END
$$;
