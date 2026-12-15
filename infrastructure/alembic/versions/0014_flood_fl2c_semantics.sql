-- AFET360 Module 03 (Flood) — Phase FL-2C Scientific Data Semantics Correction
-- Additive, non-destructive PostGIS schema enhancement preserving all FL-1 and FL-2 tables.

ALTER TABLE flood.flood_historical_events
    ADD COLUMN IF NOT EXISTS activation_time TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS source_last_updated_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS geometry_role VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    ADD COLUMN IF NOT EXISTS trigger_cause_raw TEXT,
    ADD COLUMN IF NOT EXISTS classification_basis VARCHAR(64) NOT NULL DEFAULT 'UNCLASSIFIED',
    ADD COLUMN IF NOT EXISTS classification_confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN';

DO $$
DECLARE
    c_name TEXT;
BEGIN
    FOR c_name IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'flood.flood_historical_events'::regclass
          AND contype = 'c'
          AND position('spatial_precision' in pg_get_constraintdef(oid)) > 0
    LOOP
        EXECUTE 'ALTER TABLE flood.flood_historical_events DROP CONSTRAINT ' || quote_ident(c_name);
    END LOOP;
END $$;

ALTER TABLE flood.flood_historical_events
    ADD CONSTRAINT chk_flood_event_spatial_precision CHECK (
        spatial_precision IN (
            'EXACT_POLYGON',
            'EXACT_POINT',
            'ADMIN_AREA',
            'BASIN_AREA',
            'COARSE_REGION',
            'APPROXIMATE_POINT',
            'UNKNOWN'
        )
    );

ALTER TABLE flood.flood_historical_events
    DROP CONSTRAINT IF EXISTS chk_flood_event_geometry_role;

ALTER TABLE flood.flood_historical_events
    ADD CONSTRAINT chk_flood_event_geometry_role CHECK (
        geometry_role IN (
            'VERIFIED_FLOOD_FOOTPRINT',
            'PRODUCT_DELINEATION',
            'ACTIVATION_EXTENT',
            'ACTIVATION_AOI',
            'ACTIVATION_CENTROID',
            'COARSE_REGION_POLYGON',
            'ADMIN_BOUNDARY',
            'POINT_ESTIMATE',
            'UNKNOWN'
        )
    );

CREATE INDEX IF NOT EXISTS idx_flood_hist_events_spatial_prec
    ON flood.flood_historical_events (spatial_precision);
CREATE INDEX IF NOT EXISTS idx_flood_hist_events_geom_role
    ON flood.flood_historical_events (geometry_role);

ALTER TABLE flood.flood_event_provinces
    ADD COLUMN IF NOT EXISTS confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    ADD COLUMN IF NOT EXISTS evidence_note TEXT;

ALTER TABLE flood.flood_event_basins
    ADD COLUMN IF NOT EXISTS confidence VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    ADD COLUMN IF NOT EXISTS evidence_note TEXT;

GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;
