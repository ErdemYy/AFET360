-- AFET360 MET-3 Türkiye National Climatology & Extreme Indices (Additive Migration)
-- Down revision: met_0002_historical_inventory
-- Preserves all MET-1 and MET-2 tables; never embeds large NetCDF/GeoTIFF rasters in bytea;
-- enforces source revision integrity, baseline/evaluation separation, synthetic separation,
-- and read-only SELECT grants for afet360_app.

-- 1. Daily gridded meteorology asset metadata (NetCDF/Parquet chunk manifests; zero bytea blobs)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_daily_grid_assets (
    asset_id VARCHAR(128) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    grid_id VARCHAR(64) NOT NULL REFERENCES meteorology.meteorology_grid_definitions(grid_id),
    variable_id VARCHAR(128) NOT NULL,
    daily_statistic VARCHAR(32) NOT NULL,
    period_role VARCHAR(32) NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    expected_day_count INTEGER NOT NULL CHECK (expected_day_count > 0),
    actual_day_count INTEGER NOT NULL CHECK (actual_day_count >= 0),
    unit VARCHAR(32) NOT NULL,
    bbox_cell_count INTEGER NOT NULL CHECK (bbox_cell_count > 0),
    turkiye_intersecting_cells INTEGER NOT NULL CHECK (turkiye_intersecting_cells >= 0),
    file_format VARCHAR(32) NOT NULL,
    actual_bytes BIGINT NOT NULL CHECK (actual_bytes >= 0),
    sha256 VARCHAR(64) NOT NULL,
    relative_asset_key VARCHAR(256) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met3_daily_grid_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision),
    CONSTRAINT chk_met3_daily_period_order CHECK (period_end >= period_start),
    CONSTRAINT chk_met3_daily_period_role CHECK (
        period_role IN ('SMOKE_TEST', 'BASELINE_1991_2020', 'EVALUATION_2021_2025')
    )
);

-- 2. Climatology computation runs
CREATE TABLE IF NOT EXISTS meteorology.meteorology_climatology_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    product_class VARCHAR(64) NOT NULL,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    baseline_start DATE NOT NULL,
    baseline_end DATE NOT NULL,
    evaluation_start DATE,
    evaluation_end DATE,
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met3_clim_run_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision),
    CONSTRAINT chk_met3_clim_product_class CHECK (
        product_class IN ('ERA5_REANALYSIS_CLIMATOLOGY', 'STATION_OBSERVED_CLIMATOLOGY')
    ),
    CONSTRAINT chk_met3_clim_no_leakage CHECK (
        evaluation_start IS NULL OR evaluation_start > baseline_end
    )
);

-- 3. Climatology derived asset metadata (no local absolute paths exposed via API)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_climatology_assets (
    asset_id VARCHAR(128) PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_climatology_runs(run_id),
    variable_id VARCHAR(128) NOT NULL,
    statistic_kind VARCHAR(64) NOT NULL,
    crs VARCHAR(64) NOT NULL,
    native_resolution_deg DOUBLE PRECISION,
    unit VARCHAR(32) NOT NULL,
    completeness_fraction DOUBLE PRECISION NOT NULL CHECK (completeness_fraction BETWEEN 0.0 AND 1.0),
    sha256 VARCHAR(64) NOT NULL,
    relative_asset_key VARCHAR(256) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. ETCCDI / WMO extreme index definitions
CREATE TABLE IF NOT EXISTS meteorology.meteorology_extreme_index_definitions (
    index_id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(256) NOT NULL,
    category VARCHAR(32) NOT NULL CHECK (category IN ('TEMPERATURE', 'PRECIPITATION')),
    mathematical_definition TEXT NOT NULL,
    input_variable VARCHAR(128) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    baseline_period VARCHAR(32) NOT NULL,
    parity_status VARCHAR(64) NOT NULL CHECK (
        parity_status IN ('ETCCDI_EXACT', 'ETCCDI_BOOTSTRAP_PARITY', 'AFET360_RESEARCH_VARIANT')
    ),
    scientific_limitation TEXT NOT NULL
);

-- 5. Extreme index computation runs
CREATE TABLE IF NOT EXISTS meteorology.meteorology_extreme_index_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    climatology_run_id VARCHAR(128) REFERENCES meteorology.meteorology_climatology_runs(run_id),
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    period_role VARCHAR(32) NOT NULL CHECK (
        period_role IN ('BASELINE_1991_2020', 'EVALUATION_2021_2025')
    ),
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    in_base_bootstrap_applied BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met3_ext_run_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- 6. Extreme index derived assets
CREATE TABLE IF NOT EXISTS meteorology.meteorology_extreme_index_assets (
    asset_id VARCHAR(128) PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_extreme_index_runs(run_id),
    index_id VARCHAR(32) NOT NULL REFERENCES meteorology.meteorology_extreme_index_definitions(index_id),
    aggregation_period VARCHAR(32) NOT NULL CHECK (aggregation_period IN ('ANNUAL', 'SEASONAL', 'MONTHLY')),
    period_year INTEGER NOT NULL CHECK (period_year BETWEEN 1940 AND 2030),
    season_code VARCHAR(16),
    unit VARCHAR(32) NOT NULL,
    completeness_fraction DOUBLE PRECISION NOT NULL CHECK (completeness_fraction BETWEEN 0.0 AND 1.0),
    sha256 VARCHAR(64) NOT NULL,
    relative_asset_key VARCHAR(256) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Area-weighted province & provisional 10 km research grid summaries
CREATE TABLE IF NOT EXISTS meteorology.meteorology_regional_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    run_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_extreme_index_runs(run_id),
    index_id VARCHAR(32) NOT NULL REFERENCES meteorology.meteorology_extreme_index_definitions(index_id),
    target_type VARCHAR(32) NOT NULL CHECK (
        target_type IN ('PROVINCE_ADM1', 'PROVISIONAL_10KM_GRID')
    ),
    target_id VARCHAR(64) NOT NULL,
    period_year INTEGER NOT NULL,
    season_code VARCHAR(16),
    valid_contributing_cells INTEGER NOT NULL CHECK (valid_contributing_cells >= 0),
    total_intersecting_cells INTEGER NOT NULL CHECK (total_intersecting_cells > 0),
    coverage_fraction DOUBLE PRECISION NOT NULL CHECK (coverage_fraction BETWEEN 0.0 AND 1.0),
    area_weighted_mean DOUBLE PRECISION,
    cell_max DOUBLE PRECISION,
    cell_min DOUBLE PRECISION,
    unit VARCHAR(32) NOT NULL,
    generates_new_physical_resolution BOOLEAN NOT NULL DEFAULT FALSE CHECK (NOT generates_new_physical_resolution),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Station climatology & WMO-No.1203 vs AFET360 readiness
CREATE TABLE IF NOT EXISTS meteorology.meteorology_station_climatology (
    station_clim_id VARCHAR(128) PRIMARY KEY,
    station_uid VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    variable_id VARCHAR(64) NOT NULL,
    baseline_period VARCHAR(32) NOT NULL DEFAULT '1991-2020',
    valid_day_count INTEGER NOT NULL CHECK (valid_day_count >= 0),
    complete_months_count INTEGER NOT NULL CHECK (complete_months_count BETWEEN 0 AND 360),
    complete_years_afet360_count INTEGER NOT NULL CHECK (complete_years_afet360_count BETWEEN 0 AND 30),
    longest_consecutive_missing_days INTEGER NOT NULL CHECK (longest_consecutive_missing_days >= 0),
    wmo_no1203_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    afet360_conservative_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    homogenization_applied BOOLEAN NOT NULL DEFAULT FALSE CHECK (NOT homogenization_applied),
    baseline_mean DOUBLE PRECISION,
    unit VARCHAR(32),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Climatology & extreme index quality gates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_climatology_quality (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(128) REFERENCES meteorology.meteorology_climatology_runs(run_id),
    dimension VARCHAR(64) NOT NULL,
    scope VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    detail TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_met3_daily_assets_period
    ON meteorology.meteorology_daily_grid_assets(variable_id, period_role, period_start);
CREATE INDEX IF NOT EXISTS idx_met3_regional_lookup
    ON meteorology.meteorology_regional_summaries(target_type, target_id, index_id, period_year);
CREATE INDEX IF NOT EXISTS idx_met3_station_clim_lookup
    ON meteorology.meteorology_station_climatology(station_uid, variable_id);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA meteorology TO afet360_app;
        GRANT SELECT ON
            meteorology.meteorology_daily_grid_assets,
            meteorology.meteorology_climatology_runs,
            meteorology.meteorology_climatology_assets,
            meteorology.meteorology_extreme_index_definitions,
            meteorology.meteorology_extreme_index_runs,
            meteorology.meteorology_extreme_index_assets,
            meteorology.meteorology_regional_summaries,
            meteorology.meteorology_station_climatology,
            meteorology.meteorology_climatology_quality
        TO afet360_app;
    END IF;
END
$$;
