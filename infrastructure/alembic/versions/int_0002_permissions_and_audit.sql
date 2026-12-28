-- INTEGRATION-01: Additive RBAC Permission Repair, Restricted Importer Role & Import Audit Journal
-- Fixes missing SELECT grants for afet360_app on 10 DROUGHT-5 satellite/vegetation tables,
-- introduces least-privilege NOLOGIN role afet360_importer, and adds isolated integration.* audit/quarantine tables.

-- 1. Fix missing SELECT grants for afet360_app on the 10 DROUGHT-5 satellite/vegetation tables
GRANT SELECT ON TABLE
    drought.drought_satellite_products,
    drought.drought_satellite_vi_observations,
    drought.drought_satellite_lst_observations,
    drought.drought_vegetation_climatology,
    drought.drought_vegetation_stress_indices,
    drought.drought_land_cover_fractions,
    drought.drought_evaporative_stress_exploratory,
    drought.drought_vegetation_stress_episodes,
    drought.drought_vegetation_spatial_summaries,
    drought.drought_vegetation_cross_indicator
TO afet360_app;

-- 2. Create isolated integration schema for cross-hazard import audit & quarantine
CREATE SCHEMA IF NOT EXISTS integration;

GRANT USAGE ON SCHEMA integration TO afet360_app;

-- 3. Create dedicated restricted importer role (no superuser, no createdb, no createrole, no login, no delete)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_importer') THEN
        CREATE ROLE afet360_importer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA
    public,
    science,
    operational,
    integration,
    flood,
    landslide,
    meteorology,
    drought,
    avalanche,
    tsunami
TO afet360_importer;

-- 4. Integration Import Audit Journal & Artifact Quarantine Tables
CREATE TABLE IF NOT EXISTS integration.import_audit_journal (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL,
    hazard_module TEXT NOT NULL CHECK (hazard_module IN (
        'earthquake', 'flood', 'landslide', 'meteorology', 'drought', 'avalanche', 'tsunami', 'shared_geography'
    )),
    dataset_id TEXT NOT NULL,
    revision_tag TEXT NOT NULL,
    artifact_path TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    license_id TEXT NOT NULL,
    license_status TEXT NOT NULL CHECK (license_status IN ('APPROVED_OPEN', 'RESEARCH_ONLY', 'BLOCKED', 'UNVERIFIED')),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    execution_mode TEXT NOT NULL CHECK (execution_mode IN ('DRY_RUN', 'IMPORT')),
    outcome_status TEXT NOT NULL CHECK (outcome_status IN (
        'DRY_RUN_READY', 'IMPORTED', 'IDEMPOTENT_NOOP', 'QUARANTINED', 'FAILED'
    )),
    rows_read INTEGER NOT NULL DEFAULT 0 CHECK (rows_read >= 0),
    rows_inserted INTEGER NOT NULL DEFAULT 0 CHECK (rows_inserted >= 0),
    rows_skipped_duplicate INTEGER NOT NULL DEFAULT 0 CHECK (rows_skipped_duplicate >= 0),
    started_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT uq_import_audit_run_artifact UNIQUE (run_id, hazard_module, dataset_id, artifact_sha256, execution_mode)
);

CREATE INDEX IF NOT EXISTS ix_import_audit_hazard_dataset
    ON integration.import_audit_journal (hazard_module, dataset_id, revision_tag);

CREATE TABLE IF NOT EXISTS integration.import_quarantine (
    id BIGSERIAL PRIMARY KEY,
    quarantine_key TEXT NOT NULL UNIQUE,
    hazard_module TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    revision_tag TEXT NOT NULL,
    artifact_path TEXT NOT NULL,
    expected_sha256 TEXT,
    actual_sha256 TEXT,
    reason_code TEXT NOT NULL CHECK (reason_code IN (
        'SHA256_MISMATCH', 'LICENSE_BLOCKED', 'SUPERSEDED_REVISION',
        'SYNTHETIC_REJECTED', 'SCHEMA_VALIDATION_FAILED', 'ARTIFACT_NOT_FOUND'
    )),
    reason_detail TEXT NOT NULL,
    quarantined_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON TABLE
    integration.import_audit_journal,
    integration.import_quarantine
TO afet360_app;

-- Least-privilege grants for afet360_importer: SELECT/INSERT/UPDATE only (never DELETE/TRUNCATE)
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA
    flood,
    landslide,
    meteorology,
    drought,
    avalanche,
    tsunami,
    integration
TO afet360_importer;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA
    flood,
    landslide,
    meteorology,
    drought,
    avalanche,
    tsunami,
    integration
TO afet360_importer;
