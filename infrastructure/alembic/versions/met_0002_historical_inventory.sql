-- AFET360 MET-2 Türkiye Historical Severe Weather Inventory (Additive Migration)
-- Strict separation of source records, canonical events, aggregate institutional totals,
-- geographic precision, impact provenance, and synthetic fixtures.

-- 1. Source-level event records (distinct from canonical physical events)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_source_records (
    source_record_id VARCHAR(160) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    hazard_type VARCHAR(64) NOT NULL,
    concept_class VARCHAR(64) NOT NULL,
    is_aggregate_summary BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    occurrence_date_precision VARCHAR(32) NOT NULL CHECK (
        occurrence_date_precision IN ('EXACT_UTC', 'DAY', 'MONTH', 'YEAR', 'UNKNOWN')
    ),
    occurrence_start_utc TIMESTAMPTZ,
    occurrence_end_utc TIMESTAMPTZ,
    occurrence_date_text VARCHAR(32),
    report_date DATE,
    publication_date DATE,
    province_id VARCHAR(64) REFERENCES meteorology.meteorology_provinces(province_id),
    intensity_scale VARCHAR(32),
    intensity_rating VARCHAR(32),
    max_hail_diameter_cm DOUBLE PRECISION CHECK (max_hail_diameter_cm IS NULL OR max_hail_diameter_cm > 0),
    verification_evidence TEXT NOT NULL,
    quality_level VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met2_src_window CHECK (
        occurrence_end_utc IS NULL OR occurrence_start_utc IS NULL OR occurrence_end_utc >= occurrence_start_utc
    ),
    CONSTRAINT chk_met2_src_unknown_date CHECK (
        occurrence_date_precision <> 'UNKNOWN'
        OR (occurrence_start_utc IS NULL AND occurrence_end_utc IS NULL AND occurrence_date_text IS NULL)
    ),
    CONSTRAINT fk_met2_src_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- 2. Canonical physical extreme weather events (never generated from aggregate summaries)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_extreme_events (
    event_id VARCHAR(160) PRIMARY KEY,
    hazard_type VARCHAR(64) NOT NULL,
    concept_class VARCHAR(64) NOT NULL CHECK (
        concept_class IN (
            'OBSERVED_METEOROLOGICAL_EVENT',
            'DERIVED_METEOROLOGICAL_EPISODE',
            'CANDIDATE_CANONICAL_EVENT',
            'CONFIRMED_CANONICAL_EVENT'
        )
    ),
    occurrence_date_precision VARCHAR(32) NOT NULL CHECK (
        occurrence_date_precision IN ('EXACT_UTC', 'DAY', 'MONTH', 'YEAR', 'UNKNOWN')
    ),
    occurrence_window_start_utc TIMESTAMPTZ,
    occurrence_window_end_utc TIMESTAMPTZ,
    occurrence_date_text VARCHAR(32),
    is_within_turkiye_boundary BOOLEAN NOT NULL DEFAULT TRUE,
    observation_coverage VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    reporting_bias_note TEXT NOT NULL,
    verification_status VARCHAR(64) NOT NULL DEFAULT 'UNVERIFIED',
    reconciliation_evidence TEXT,
    independent_event_count INTEGER CHECK (independent_event_count IS NULL OR independent_event_count >= 1),
    is_official_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_official_warning = FALSE),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met2_ev_window CHECK (
        occurrence_window_end_utc IS NULL
        OR occurrence_window_start_utc IS NULL
        OR occurrence_window_end_utc >= occurrence_window_start_utc
    ),
    CONSTRAINT chk_met2_ev_indep_evidence CHECK (
        independent_event_count IS NULL OR reconciliation_evidence IS NOT NULL
    )
);

-- 3. Links from canonical events to non-aggregate source records
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_source_links (
    event_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_extreme_events(event_id),
    source_record_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_event_source_records(source_record_id),
    link_role VARCHAR(32) NOT NULL CHECK (link_role IN ('PRIMARY_SOURCE', 'SUPPORTING_SOURCE')),
    source_is_aggregate_summary BOOLEAN NOT NULL DEFAULT FALSE CHECK (source_is_aggregate_summary = FALSE),
    PRIMARY KEY (event_id, source_record_id)
);

-- 4. Event geometries with explicit precision class & Türkiye boundary flag
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_geometries (
    geometry_id VARCHAR(160) PRIMARY KEY,
    event_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_extreme_events(event_id),
    precision_class VARCHAR(64) NOT NULL CHECK (
        precision_class IN (
            'EXACT_REPORTED_POINT',
            'APPROXIMATE_POINT',
            'OBSERVED_TRACK',
            'REPORTED_PATH',
            'ADMINISTRATIVE_AREA',
            'AFFECTED_REGION',
            'OBSERVATION_COVERAGE',
            'UNKNOWN'
        )
    ),
    geometry_role VARCHAR(32) NOT NULL CHECK (
        geometry_role IN ('REPORTED_LOCATION', 'TRACK', 'ADMIN_BOUNDARY', 'BUFFER_ESTIMATE', 'UNKNOWN')
    ),
    is_district_centroid_fallback BOOLEAN NOT NULL DEFAULT FALSE,
    is_buffer_footprint BOOLEAN NOT NULL DEFAULT FALSE,
    is_within_turkiye_boundary BOOLEAN NOT NULL DEFAULT TRUE,
    spatial_uncertainty_km DOUBLE PRECISION CHECK (spatial_uncertainty_km IS NULL OR spatial_uncertainty_km >= 0),
    location_description TEXT,
    geom geometry(Geometry, 4326),
    CONSTRAINT chk_met2_geom_centroid CHECK (
        NOT (is_district_centroid_fallback AND precision_class = 'EXACT_REPORTED_POINT')
    ),
    CONSTRAINT chk_met2_geom_buffer CHECK (
        NOT is_buffer_footprint OR geometry_role = 'BUFFER_ESTIMATE'
    )
);
CREATE INDEX IF NOT EXISTS idx_met2_event_geom
    ON meteorology.meteorology_event_geometries USING GIST (geom);

-- 5. Event verification evidence
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_verification (
    verification_id VARCHAR(160) PRIMARY KEY,
    event_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_extreme_events(event_id),
    verification_level VARCHAR(32) NOT NULL,
    verifier_source VARCHAR(128) NOT NULL,
    evidence_summary TEXT NOT NULL,
    verified_at TIMESTAMPTZ
);

-- 6. Duplicate relations (no blind auto-merge)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_duplicate_relations (
    relation_id VARCHAR(160) PRIMARY KEY,
    primary_record_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_event_source_records(source_record_id),
    secondary_record_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_event_source_records(source_record_id),
    relation_status VARCHAR(32) NOT NULL CHECK (
        relation_status IN ('DISTINCT', 'POSSIBLE_DUPLICATE', 'MANUAL_REVIEW', 'CONFIRMED_DUPLICATE', 'NOT_ASSESSED')
    ),
    reconciliation_factors JSONB NOT NULL DEFAULT '[]'::jsonb,
    auto_merged BOOLEAN NOT NULL DEFAULT FALSE CHECK (auto_merged = FALSE),
    notes TEXT NOT NULL,
    CONSTRAINT chk_met2_dup_distinct CHECK (primary_record_id <> secondary_record_id)
);

-- 7. Impact reports (unknown = NULL, never 0; currency & price_year required for economic loss)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_impact_reports (
    impact_id VARCHAR(160) PRIMARY KEY,
    event_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_extreme_events(event_id),
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    fatalities INTEGER CHECK (fatalities IS NULL OR fatalities >= 0),
    injuries INTEGER CHECK (injuries IS NULL OR injuries >= 0),
    agricultural_damage_note TEXT,
    infrastructure_damage_note TEXT,
    building_damage_note TEXT,
    transportation_disruption_note TEXT,
    economic_loss_amount DOUBLE PRECISION CHECK (economic_loss_amount IS NULL OR economic_loss_amount >= 0),
    economic_loss_currency VARCHAR(16),
    economic_loss_price_year INTEGER CHECK (
        economic_loss_price_year IS NULL OR (economic_loss_price_year >= 1900 AND economic_loss_price_year <= 2100)
    ),
    affected_population INTEGER CHECK (affected_population IS NULL OR affected_population >= 0),
    conflict_evidence TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_met2_econ_meta CHECK (
        economic_loss_amount IS NULL
        OR (economic_loss_currency IS NOT NULL AND economic_loss_price_year IS NOT NULL)
    ),
    CONSTRAINT fk_met2_impact_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- 8. Institutional aggregate statistics (strictly separated from canonical events)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_aggregate_statistics (
    stat_id VARCHAR(160) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    publication_year INTEGER NOT NULL,
    reporting_period VARCHAR(64) NOT NULL,
    hazard_category VARCHAR(128) NOT NULL,
    national_total INTEGER NOT NULL CHECK (national_total >= 0),
    province_totals_available BOOLEAN NOT NULL DEFAULT FALSE,
    reporting_definition TEXT NOT NULL,
    source_reference TEXT NOT NULL,
    methodology_change_limitation TEXT NOT NULL,
    is_aggregate_summary BOOLEAN NOT NULL DEFAULT TRUE CHECK (is_aggregate_summary = TRUE),
    can_generate_event_level_records BOOLEAN NOT NULL DEFAULT FALSE CHECK (can_generate_event_level_records = FALSE),
    CONSTRAINT fk_met2_agg_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- 9. Event observation coverage & reporting bias register
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_observation_coverage (
    scope_id VARCHAR(128) PRIMARY KEY,
    geographic_scope VARCHAR(64) NOT NULL DEFAULT 'TUR_81_PROVINCES',
    population_reporting_bias TEXT NOT NULL,
    media_reporting_bias TEXT NOT NULL,
    urban_rural_bias TEXT NOT NULL,
    radar_and_station_coverage_note TEXT NOT NULL,
    reporting_practice_change_note TEXT NOT NULL,
    negative_labels_generated BOOLEAN NOT NULL DEFAULT FALSE CHECK (negative_labels_generated = FALSE),
    absence_of_record_means_zero_events BOOLEAN NOT NULL DEFAULT FALSE CHECK (absence_of_record_means_zero_events = FALSE)
);

-- 10. Event data quality gates
CREATE TABLE IF NOT EXISTS meteorology.meteorology_event_quality (
    id BIGSERIAL PRIMARY KEY,
    dimension VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL CHECK (
        status IN ('PASS', 'FAIL', 'PARTIAL', 'NOT_ASSESSED', 'NOT_APPLICABLE', 'CONFLICTS_FOUND')
    ),
    detail TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Station-event collocation links (non-causal, not historical forecast features)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_station_event_links (
    collocation_id VARCHAR(160) PRIMARY KEY,
    event_id VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_extreme_events(event_id),
    station_uid VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    spatial_distance_km DOUBLE PRECISION NOT NULL CHECK (spatial_distance_km >= 0),
    temporal_overlap_hours DOUBLE PRECISION NOT NULL CHECK (temporal_overlap_hours >= 0),
    event_precision VARCHAR(32) NOT NULL,
    station_temporal_coverage TEXT NOT NULL,
    available_variables JSONB NOT NULL DEFAULT '[]'::jsonb,
    observation_qc_summary TEXT NOT NULL,
    spatial_support TEXT NOT NULL,
    association_status VARCHAR(32) NOT NULL,
    proves_tornado_or_event BOOLEAN NOT NULL DEFAULT FALSE CHECK (proves_tornado_or_event = FALSE),
    usable_as_historical_forecast_feature BOOLEAN NOT NULL DEFAULT FALSE CHECK (usable_as_historical_forecast_feature = FALSE)
);

-- Read-only SELECT grants for application role (afet360_app)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON ALL TABLES IN SCHEMA meteorology TO afet360_app;
    END IF;
END
$$;
