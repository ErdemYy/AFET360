-- AFET360 Module 03 (Flood) — Phase FL-2 National Historical Flood Event Catalog
-- Additive PostGIS schema under `flood` preserving all FL-1 geographic tables and constraints.

CREATE TABLE IF NOT EXISTS flood.flood_data_sources (
    source_id VARCHAR(64) PRIMARY KEY,
    organization VARCHAR(192) NOT NULL,
    dataset_name VARCHAR(256) NOT NULL,
    category VARCHAR(32) NOT NULL CHECK (
        category IN (
            'OFFICIAL_NATIONAL',
            'OFFICIAL_INTERNATIONAL',
            'SCIENTIFIC_RESEARCH',
            'SECONDARY_REFERENCE',
            'UNVERIFIED'
        )
    ),
    geographic_coverage TEXT NOT NULL,
    temporal_coverage TEXT NOT NULL,
    event_types TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    spatial_precision TEXT NOT NULL,
    temporal_precision TEXT NOT NULL,
    access_method TEXT NOT NULL,
    license TEXT NOT NULL,
    redistribution VARCHAR(96) NOT NULL,
    reliability TEXT NOT NULL,
    limitations JSONB NOT NULL DEFAULT '[]'::jsonb,
    ingestion_status VARCHAR(48) NOT NULL CHECK (
        ingestion_status IN (
            'NOT_ACQUIRED',
            'METADATA_VERIFIED_ONLY',
            'AUTH_REQUIRED',
            'RESTRICTED',
            'LICENSE_REVIEW_REQUIRED',
            'UNAVAILABLE',
            'READY_FOR_APPROVED_INGESTION'
        )
    ),
    reference_url TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS flood.flood_historical_events (
    id BIGSERIAL PRIMARY KEY,
    event_uid VARCHAR(96) NOT NULL UNIQUE,
    source_event_id VARCHAR(128) NOT NULL,
    event_name VARCHAR(256) NOT NULL,
    event_type VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN' CHECK (
        event_type IN (
            'RIVERINE_FLOOD',
            'FLASH_FLOOD',
            'PLUVIAL_FLOOD',
            'COASTAL_FLOOD',
            'DAM_OR_RESERVOIR_RELATED',
            'UNKNOWN'
        )
    ),
    event_subtype VARCHAR(96),
    event_status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE_RECORD' CHECK (
        event_status IN (
            'ACTIVE_RECORD',
            'MERGED_INTO_CANONICAL',
            'SUPERSEDED',
            'RETRACTED'
        )
    ),
    description TEXT,
    start_time TIMESTAMPTZ,
    end_time TIMESTAMPTZ,
    time_precision VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN' CHECK (
        time_precision IN (
            'EXACT_TIMESTAMP',
            'HOUR',
            'DAY',
            'MONTH',
            'YEAR',
            'DATE_RANGE',
            'UNKNOWN'
        )
    ),
    time_zone VARCHAR(32) NOT NULL DEFAULT 'UTC',
    time_confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    severity VARCHAR(48),
    severity_source VARCHAR(128),
    spatial_precision VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN' CHECK (
        spatial_precision IN (
            'EXACT_POLYGON',
            'EXACT_POINT',
            'ADMIN_AREA',
            'BASIN_AREA',
            'APPROXIMATE_POINT',
            'UNKNOWN'
        )
    ),
    geometry_source VARCHAR(128),
    geometry_confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    location_description TEXT,
    location_uncertainty_m DOUBLE PRECISION CHECK (
        location_uncertainty_m IS NULL OR location_uncertainty_m >= 0
    ),
    original_geometry geometry(Geometry, 4326) CHECK (
        original_geometry IS NULL OR ST_IsValid(original_geometry)
    ),
    normalized_geometry geometry(Geometry, 4326) CHECK (
        normalized_geometry IS NULL OR ST_IsValid(normalized_geometry)
    ),
    verification_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED' CHECK (
        verification_status IN (
            'UNVERIFIED',
            'SOURCE_VERIFIED',
            'CROSS_SOURCE_VERIFIED',
            'CONFLICTING',
            'REJECTED',
            'NEEDS_REVIEW'
        )
    ),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_production BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_flood_event_time_order CHECK (
        end_time IS NULL OR start_time IS NULL OR end_time >= start_time
    ),
    CONSTRAINT chk_flood_event_synthetic_not_prod CHECK (
        NOT (is_synthetic AND is_production)
    )
);

CREATE INDEX IF NOT EXISTS idx_flood_hist_events_start_time
    ON flood.flood_historical_events (start_time DESC);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_type
    ON flood.flood_historical_events (event_type);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_verification
    ON flood.flood_historical_events (verification_status);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_prod_synth
    ON flood.flood_historical_events (is_production, is_synthetic);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_orig_geom
    ON flood.flood_historical_events USING GIST (original_geometry);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_norm_geom
    ON flood.flood_historical_events USING GIST (normalized_geometry);

CREATE TABLE IF NOT EXISTS flood.flood_event_sources (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    source_id VARCHAR(64) NOT NULL REFERENCES flood.flood_data_sources (source_id),
    source_event_id VARCHAR(128) NOT NULL,
    source_url_or_ref TEXT,
    published_at TIMESTAMPTZ,
    accessed_at TIMESTAMPTZ,
    source_version VARCHAR(64) NOT NULL DEFAULT 'unversioned',
    license TEXT NOT NULL,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_flood_event_source_pair UNIQUE (event_id, source_id, source_event_id)
);
CREATE INDEX IF NOT EXISTS idx_flood_event_sources_event
    ON flood.flood_event_sources (event_id);
CREATE INDEX IF NOT EXISTS idx_flood_event_sources_source
    ON flood.flood_event_sources (source_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_source_records (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    source_id VARCHAR(64) NOT NULL REFERENCES flood.flood_data_sources (source_id),
    source_event_id VARCHAR(128) NOT NULL,
    record_checksum VARCHAR(64) NOT NULL,
    original_summary TEXT,
    raw_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    transformation_history JSONB NOT NULL DEFAULT '[]'::jsonb,
    copyright_safe_metadata_only BOOLEAN NOT NULL DEFAULT TRUE,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_flood_event_source_record UNIQUE (source_id, source_event_id, record_checksum)
);

CREATE TABLE IF NOT EXISTS flood.flood_event_evidence (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    source_id VARCHAR(64) REFERENCES flood.flood_data_sources (source_id),
    evidence_type VARCHAR(48) NOT NULL,
    evidence_ref TEXT NOT NULL,
    summary TEXT,
    confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_flood_event_evidence_event
    ON flood.flood_event_evidence (event_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_provinces (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    province_id VARCHAR(32) NOT NULL REFERENCES flood.flood_provinces (province_id),
    relation_method VARCHAR(48) NOT NULL,
    spatial_precision VARCHAR(32) NOT NULL,
    overlap_area_km2 DOUBLE PRECISION CHECK (overlap_area_km2 IS NULL OR overlap_area_km2 >= 0),
    CONSTRAINT uq_flood_event_province UNIQUE (event_id, province_id)
);
CREATE INDEX IF NOT EXISTS idx_flood_event_provinces_prov
    ON flood.flood_event_provinces (province_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_basins (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    official_basin_code VARCHAR(8) REFERENCES flood.flood_basin_registry (official_basin_code),
    hybas_id BIGINT REFERENCES flood.flood_basins (hybas_id),
    authority_status VARCHAR(48) NOT NULL,
    relation_method VARCHAR(48) NOT NULL,
    overlap_area_km2 DOUBLE PRECISION CHECK (overlap_area_km2 IS NULL OR overlap_area_km2 >= 0),
    CONSTRAINT chk_flood_event_basin_ref CHECK (
        official_basin_code IS NOT NULL OR hybas_id IS NOT NULL
    )
);
CREATE INDEX IF NOT EXISTS idx_flood_event_basins_event
    ON flood.flood_event_basins (event_id);
CREATE INDEX IF NOT EXISTS idx_flood_event_basins_official
    ON flood.flood_event_basins (official_basin_code);
CREATE INDEX IF NOT EXISTS idx_flood_event_basins_hybas
    ON flood.flood_event_basins (hybas_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_rivers (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    hyriv_id BIGINT NOT NULL REFERENCES flood.flood_river_reaches (hyriv_id),
    relation_method VARCHAR(48) NOT NULL,
    distance_m DOUBLE PRECISION CHECK (distance_m IS NULL OR distance_m >= 0),
    CONSTRAINT uq_flood_event_river UNIQUE (event_id, hyriv_id)
);
CREATE INDEX IF NOT EXISTS idx_flood_event_rivers_river
    ON flood.flood_event_rivers (hyriv_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_impacts (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    source_id VARCHAR(64) NOT NULL REFERENCES flood.flood_data_sources (source_id),
    metric_type VARCHAR(48) NOT NULL CHECK (
        metric_type IN (
            'AFFECTED_PEOPLE',
            'FATALITIES',
            'INJURIES',
            'EVACUATED_PEOPLE',
            'AFFECTED_BUILDINGS',
            'AFFECTED_INFRASTRUCTURE',
            'ECONOMIC_LOSS',
            'AFFECTED_AREA_KM2',
            'WATER_LEVEL_M',
            'PRECIPITATION_MM',
            'OTHER'
        )
    ),
    metric_value DOUBLE PRECISION CHECK (metric_value IS NULL OR metric_value >= 0),
    explicit_zero_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    unit VARCHAR(48) NOT NULL,
    reported_period VARCHAR(96),
    verification_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    uncertainty_note TEXT,
    estimation_method VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_flood_impact_zero_semantics CHECK (
        metric_value IS NULL OR metric_value > 0 OR explicit_zero_confirmed = TRUE
    ),
    CONSTRAINT uq_flood_event_impact_src_metric UNIQUE (event_id, source_id, metric_type, unit)
);
CREATE INDEX IF NOT EXISTS idx_flood_event_impacts_event
    ON flood.flood_event_impacts (event_id);

CREATE TABLE IF NOT EXISTS flood.flood_event_duplicates (
    id BIGSERIAL PRIMARY KEY,
    event_id_a BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    event_id_b BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    decision VARCHAR(32) NOT NULL CHECK (
        decision IN (
            'CONFIRMED_DUPLICATE',
            'POSSIBLE_DUPLICATE',
            'DISTINCT_EVENT',
            'MANUAL_REVIEW'
        )
    ),
    match_score DOUBLE PRECISION NOT NULL CHECK (match_score >= 0 AND match_score <= 1),
    evidence_factors JSONB NOT NULL DEFAULT '{}'::jsonb,
    reviewed_by VARCHAR(64),
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_flood_dup_distinct_ids CHECK (event_id_a < event_id_b),
    CONSTRAINT uq_flood_dup_pair UNIQUE (event_id_a, event_id_b)
);

CREATE TABLE IF NOT EXISTS flood.flood_event_quality_checks (
    id BIGSERIAL PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES flood.flood_historical_events (id) ON DELETE CASCADE,
    rule_code VARCHAR(48) NOT NULL,
    passed BOOLEAN NOT NULL,
    severity VARCHAR(16) NOT NULL CHECK (severity IN ('INFO', 'WARNING', 'ERROR')),
    message TEXT NOT NULL,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_flood_event_qa_rule UNIQUE (event_id, rule_code)
);
CREATE INDEX IF NOT EXISTS idx_flood_event_qa_event
    ON flood.flood_event_quality_checks (event_id);

GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;
