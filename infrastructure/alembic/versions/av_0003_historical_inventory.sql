-- AFET360 AVALANCHE-2: National Historical Avalanche Inventory & Reconciliation Schema
-- Revision: av_0003_historical_inventory (28 chars <= varchar(32))
-- Down revision: av_0002_national_terrain
-- Additive 10 tables in avalanche schema (total 32 avalanche tables);
-- Preserves existing avalanche.avalanche_historical_events without duplication;
-- Zero BYTEA columns; afet360_app strictly SELECT-only.

-- 0. AV-2R temporal precision & interval hardening on avalanche_historical_events
ALTER TABLE avalanche.avalanche_historical_events
    ADD COLUMN IF NOT EXISTS event_date_local VARCHAR(10),
    ADD COLUMN IF NOT EXISTS time_interval_start TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS time_interval_end TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS timezone_evidence TEXT,
    ADD COLUMN IF NOT EXISTS relative_event_order INTEGER CHECK (relative_event_order IS NULL OR relative_event_order >= 1),
    ADD COLUMN IF NOT EXISTS source_reported_time_text TEXT;

ALTER TABLE avalanche.avalanche_historical_events
    DROP CONSTRAINT IF EXISTS chk_av_event_temporal_precision_parity;
ALTER TABLE avalanche.avalanche_historical_events
    ADD CONSTRAINT chk_av_event_temporal_precision_parity CHECK (
        (
            (time_interval_start IS NULL AND time_interval_end IS NULL)
            OR (time_interval_start IS NOT NULL AND time_interval_end IS NOT NULL AND time_interval_start <= time_interval_end)
        )
        AND (
            (event_time_precision = 'EXACT_MINUTE' AND event_time_utc IS NOT NULL)
            OR (
                event_time_precision IN ('EXACT_HOUR', 'EXACT_DAY')
                AND (
                    event_time_utc IS NOT NULL
                    OR (time_interval_start IS NOT NULL AND time_interval_end IS NOT NULL)
                )
            )
            OR (event_time_precision = 'MONTH_ONLY' AND event_time_utc IS NULL AND event_year IS NOT NULL AND event_month BETWEEN 1 AND 12)
            OR (event_time_precision = 'YEAR_ONLY' AND event_time_utc IS NULL AND event_year IS NOT NULL AND event_month IS NULL)
            OR (event_time_precision = 'SEASON_ONLY' AND event_time_utc IS NULL AND event_season_label IS NOT NULL)
            OR (event_time_precision = 'UNKNOWN' AND event_time_utc IS NULL AND event_year IS NULL AND event_month IS NULL AND event_season_label IS NULL)
        )
    );

-- 1. Raw attributed source records (Level 1: SOURCE_RECORD)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_source_records (
    source_record_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_key VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    doi_or_url TEXT NOT NULL,
    source_sha256 VARCHAR(64) NOT NULL,
    citation_chain TEXT NOT NULL,
    province_code VARCHAR(16) NOT NULL,
    province_name VARCHAR(128) NOT NULL,
    district_name VARCHAR(128),
    locality_name VARCHAR(256),
    reported_date_text VARCHAR(128) NOT NULL,
    event_time_precision VARCHAR(32) NOT NULL,
    reported_time_local_text VARCHAR(64),
    reported_timezone_known BOOLEAN NOT NULL DEFAULT FALSE,
    event_series_class VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    geometry_type VARCHAR(64) NOT NULL,
    latitude_deg DOUBLE PRECISION,
    longitude_deg DOUBLE PRECISION,
    coordinate_source_note TEXT NOT NULL,
    observed_measurements_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    model_derived_estimates_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    documented_impact_scope VARCHAR(64) NOT NULL DEFAULT 'UNREPORTED_NULL',
    documented_impacts_raw_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    evidence_status VARCHAR(64) NOT NULL,
    full_text_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av2_src_coords_pair CHECK (
        (latitude_deg IS NULL AND longitude_deg IS NULL)
        OR (latitude_deg IS NOT NULL AND longitude_deg IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_av2_src_prov_prec
    ON avalanche.avalanche_event_source_records (province_code, event_time_precision);

-- 2. Historical evidence links (canonical event <-> source records & provenance)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_evidence (
    evidence_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    source_record_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_event_source_records(source_record_id) ON DELETE RESTRICT,
    evidence_role VARCHAR(64) NOT NULL DEFAULT 'PRIMARY_SUPPORT',
    license_status VARCHAR(64) NOT NULL,
    source_sha256 VARCHAR(64) NOT NULL,
    extraction_notes TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (event_id, source_record_id)
);

-- 3. Duplicate & event-series reconciliation audit (Level 2: RECONCILIATION_CANDIDATE)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_reconciliation (
    reconciliation_id VARCHAR(128) PRIMARY KEY,
    source_record_id_a VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_event_source_records(source_record_id) ON DELETE RESTRICT,
    source_record_id_b VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_event_source_records(source_record_id) ON DELETE RESTRICT,
    decision VARCHAR(64) NOT NULL,
    auto_merged BOOLEAN NOT NULL DEFAULT FALSE,
    canonical_event_id_resulting VARCHAR(128) REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    reconciliation_evidence TEXT NOT NULL,
    reviewer_required BOOLEAN NOT NULL DEFAULT TRUE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av2_recon_no_ambiguous_automerge CHECK (
        NOT (decision = 'AMBIGUOUS_MANUAL_REVIEW_REQUIRED' AND auto_merged = TRUE)
    ),
    CONSTRAINT chk_av2_recon_no_separate_automerge CHECK (
        NOT (
            decision IN ('KEPT_SEPARATE_SEQUENTIAL_PAIR', 'KEPT_SEPARATE_DISTINCT_DATES')
            AND auto_merged = TRUE
        )
    )
);

-- 4. Canonical event revisions (append-only version tracking)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_revisions (
    revision_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    revision_number INTEGER NOT NULL DEFAULT 1,
    event_series_class VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    district_name VARCHAR(128),
    locality_name VARCHAR(256),
    observed_measurements_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    model_derived_estimates_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    revision_summary TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (event_id, revision_number)
);

-- 5. Temporal & spatial uncertainty details per canonical event
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_uncertainty (
    uncertainty_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) NOT NULL UNIQUE REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    event_time_precision VARCHAR(32) NOT NULL,
    event_time_local_note VARCHAR(128),
    timezone_verified BOOLEAN NOT NULL DEFAULT FALSE,
    event_interval_start_utc TIMESTAMPTZ,
    event_interval_end_utc TIMESTAMPTZ,
    geometry_type VARCHAR(64) NOT NULL,
    location_uncertainty_m DOUBLE PRECISION,
    location_uncertainty_band VARCHAR(32) NOT NULL,
    geocoding_provenance TEXT NOT NULL,
    coordinates_fabricated BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av2_unc_no_fabricated_coords CHECK (coordinates_fabricated = FALSE)
);

-- 6. Read-only terrain match records against AV-1R DEM & WorldCover
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_terrain_matches (
    match_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) NOT NULL UNIQUE REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    coverage_status VARCHAR(64) NOT NULL,
    dem_tile_id VARCHAR(16),
    release_terrain_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    site_elevation_m DOUBLE PRECISION,
    release_slope_deg DOUBLE PRECISION,
    release_aspect_deg DOUBLE PRECISION,
    release_tri_m DOUBLE PRECISION,
    release_profile_curvature_m_inv DOUBLE PRECISION,
    release_plan_curvature_m_inv DOUBLE PRECISION,
    site_local_slope_deg DOUBLE PRECISION,
    site_local_tri_m DOUBLE PRECISION,
    land_cover_class_code INTEGER,
    land_cover_class_name VARCHAR(64),
    spatial_support_note TEXT NOT NULL,
    method_version VARCHAR(128) NOT NULL,
    matched_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av2_tm_release_guard CHECK (
        release_terrain_eligible = TRUE
        OR (
            release_slope_deg IS NULL
            AND release_aspect_deg IS NULL
            AND release_tri_m IS NULL
        )
    )
);

-- 7. Documented single-event and multi-event impacts (unreported = NULL, NEVER 0)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_impacts (
    impact_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    impact_scope VARCHAR(64) NOT NULL,
    fatalities_count INTEGER CHECK (fatalities_count IS NULL OR fatalities_count >= 0),
    injuries_count INTEGER CHECK (injuries_count IS NULL OR injuries_count >= 0),
    buried_count INTEGER CHECK (buried_count IS NULL OR buried_count >= 0),
    rescued_count INTEGER CHECK (rescued_count IS NULL OR rescued_count >= 0),
    damaged_buildings_count INTEGER CHECK (damaged_buildings_count IS NULL OR damaged_buildings_count >= 0),
    destroyed_buildings_count INTEGER CHECK (destroyed_buildings_count IS NULL OR destroyed_buildings_count >= 0),
    road_closure_hours DOUBLE PRECISION CHECK (road_closure_hours IS NULL OR road_closure_hours >= 0),
    affected_infrastructure_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    economic_loss_documented_currency VARCHAR(16),
    economic_loss_documented_amount DOUBLE PRECISION,
    impact_verified BOOLEAN NOT NULL DEFAULT FALSE,
    impact_notes TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. Separate aggregate historical statistics (e.g. GDDA 1951-2006 national totals; NEVER summed with single events)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_aggregate_statistics (
    aggregate_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    scope_label VARCHAR(128) NOT NULL,
    period_start_year INTEGER NOT NULL,
    period_end_year INTEGER NOT NULL,
    recorded_event_count INTEGER NOT NULL CHECK (recorded_event_count >= 0),
    total_fatalities INTEGER CHECK (total_fatalities IS NULL OR total_fatalities >= 0),
    total_injuries INTEGER CHECK (total_injuries IS NULL OR total_injuries >= 0),
    breakdown_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    completeness_warning TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Historical inventory coverage summaries
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_coverage_summaries (
    coverage_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    source_record_count INTEGER NOT NULL DEFAULT 0,
    canonical_event_count INTEGER NOT NULL DEFAULT 0,
    provinces_with_events_count INTEGER NOT NULL DEFAULT 0,
    earliest_year INTEGER,
    latest_year INTEGER,
    dem_matched_event_count INTEGER NOT NULL DEFAULT 0,
    outside_dem_coverage_count INTEGER NOT NULL DEFAULT 0,
    inventory_is_complete_frequency BOOLEAN NOT NULL DEFAULT FALSE,
    reporting_density_is_climate_trend BOOLEAN NOT NULL DEFAULT FALSE,
    limitations_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av2_cov_no_complete_claim CHECK (
        inventory_is_complete_frequency = FALSE
        AND reporting_density_is_climate_trend = FALSE
    )
);

-- 10. Target-specific label readiness assessments (negative_label_count = 0)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_event_label_readiness (
    readiness_id VARCHAR(128) PRIMARY KEY,
    target_problem VARCHAR(64) NOT NULL,
    total_canonical_events INTEGER NOT NULL DEFAULT 0,
    eligible_positive_candidate_count INTEGER NOT NULL DEFAULT 0,
    excluded_event_count INTEGER NOT NULL DEFAULT 0,
    negative_label_count INTEGER NOT NULL DEFAULT 0,
    absence_of_record_is_negative BOOLEAN NOT NULL DEFAULT FALSE,
    model_training_started BOOLEAN NOT NULL DEFAULT FALSE,
    exclusion_reasons_summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av2_lr_no_fake_negatives CHECK (
        absence_of_record_is_negative = FALSE
        AND model_training_started = FALSE
    )
);

-- Strictly SELECT-only permissions for afet360_app on all 10 new AV-2 tables
GRANT SELECT ON
    avalanche.avalanche_event_source_records,
    avalanche.avalanche_event_evidence,
    avalanche.avalanche_event_reconciliation,
    avalanche.avalanche_event_revisions,
    avalanche.avalanche_event_uncertainty,
    avalanche.avalanche_event_terrain_matches,
    avalanche.avalanche_event_impacts,
    avalanche.avalanche_event_aggregate_statistics,
    avalanche.avalanche_event_coverage_summaries,
    avalanche.avalanche_event_label_readiness
TO afet360_app;
