-- AFET360 TSUNAMI-0R: Scientific Contract Hardening (Additive Migration)
-- Revision: ts_0002_ts0r_hardening (22 chars <= varchar(32))
-- Down revision: ts_0001_foundation
-- Zero history rewrite; zero BYTEA; afet360_app SELECT-only preserved.

-- 1. Evidence-backed vertical datum transformation manifest table (14th tsunami table)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_vertical_datum_transformations (
    transformation_id VARCHAR(128) PRIMARY KEY,
    source_vertical_datum VARCHAR(64) NOT NULL,
    target_vertical_datum VARCHAR(64) NOT NULL,
    datum_realization VARCHAR(128) NOT NULL,
    reference_epoch VARCHAR(64) NOT NULL,
    geographical_applicability TEXT NOT NULL,
    transformation_method TEXT NOT NULL,
    transformation_authority VARCHAR(256) NOT NULL,
    transformation_grid_or_model_version VARCHAR(128) NOT NULL,
    transformation_artifact_sha256 CHAR(64) NOT NULL,
    estimated_transformation_uncertainty_m DOUBLE PRECISION NOT NULL,
    verification_status VARCHAR(32) NOT NULL,
    provenance TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_vdt_uncertainty_nonneg CHECK (estimated_transformation_uncertainty_m >= 0.0),
    CONSTRAINT chk_ts_vdt_verification_status CHECK (
        verification_status IN ('VERIFIED', 'UNVERIFIED', 'PROVISIONAL', 'REJECTED')
    ),
    CONSTRAINT chk_ts_vdt_no_unknown_datum CHECK (
        source_vertical_datum NOT IN ('UNKNOWN', 'UNVERIFIED', 'NOT_APPLICABLE_NON_VERTICAL')
        AND target_vertical_datum NOT IN ('UNKNOWN', 'UNVERIFIED', 'NOT_APPLICABLE_NON_VERTICAL')
    )
);

-- 2. Extend vertical_datum allowlist in variable_registry to support UNKNOWN and UNVERIFIED
ALTER TABLE tsunami.tsunami_variable_registry
    DROP CONSTRAINT IF EXISTS chk_ts_var_datum_valid;

ALTER TABLE tsunami.tsunami_variable_registry
    ADD CONSTRAINT chk_ts_var_datum_valid CHECK (
        vertical_datum IN (
            'MEAN_SEA_LEVEL_MSL',
            'EGM2008_ORTHOMETRIC',
            'WGS84_ELLIPSOIDAL',
            'CHART_DATUM_LAT',
            'LOCAL_TIDE_GAUGE_ZERO',
            'TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99',
            'RELATIVE_LOCAL_GROUND',
            'RELATIVE_STILL_WATER_LEVEL',
            'NOT_APPLICABLE_NON_VERTICAL',
            'UNKNOWN',
            'UNVERIFIED'
        )
    );

-- 3. Remove implicit MSL/EGM2008 assumptions where datum is unknown & track provisional coastal classification
ALTER TABLE tsunami.tsunami_coastal_units
    ALTER COLUMN vertical_datum SET DEFAULT 'UNKNOWN';

ALTER TABLE tsunami.tsunami_coastal_units
    ADD COLUMN IF NOT EXISTS classification_status VARCHAR(64) NOT NULL
        DEFAULT 'PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION';

-- 4. Track 10-state access status accounting on source_registry
ALTER TABLE tsunami.tsunami_source_registry
    ADD COLUMN IF NOT EXISTS access_statuses_json JSONB NOT NULL DEFAULT '[]'::jsonb;

-- 5. Harden historical events table: date parts, calendar system, structured verification evidence,
--    separate source & coastal observation locations, negative anomaly/drawdown preservation
ALTER TABLE tsunami.tsunami_historical_events
    ADD COLUMN IF NOT EXISTS event_month INTEGER,
    ADD COLUMN IF NOT EXISTS event_day INTEGER,
    ADD COLUMN IF NOT EXISTS calendar_system VARCHAR(32),
    ADD COLUMN IF NOT EXISTS year_numbering_system VARCHAR(32) NOT NULL DEFAULT 'HISTORICAL_BCE_CE_NO_ZERO',
    ADD COLUMN IF NOT EXISTS verification_evidence_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS source_latitude_deg DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS source_longitude_deg DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS observation_latitude_deg DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS observation_longitude_deg DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS sea_level_anomaly_m DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS drawdown_m DOUBLE PRECISION;

ALTER TABLE tsunami.tsunami_historical_events
    DROP CONSTRAINT IF EXISTS chk_ts_event_no_eq_only_verification;

ALTER TABLE tsunami.tsunami_historical_events
    ADD CONSTRAINT chk_ts_event_no_eq_only_verification CHECK (
        verification_status NOT IN (
            'VERIFIED_INSTRUMENTAL_TIDE_GAUGE',
            'VERIFIED_FIELD_RUNUP_SURVEY',
            'VERIFIED_HISTORICAL_CATALOG_DEFINITE'
        )
        OR jsonb_array_length(verification_evidence_json) >= 1
    );

ALTER TABLE tsunami.tsunami_historical_events
    ADD CONSTRAINT chk_ts_event_mag_pair CHECK (
        (earthquake_magnitude IS NULL AND magnitude_type IS NULL)
        OR (earthquake_magnitude IS NOT NULL AND magnitude_type IS NOT NULL)
    );

ALTER TABLE tsunami.tsunami_historical_events
    ADD CONSTRAINT chk_ts_event_ancient_calendar CHECK (
        event_year IS NULL
        OR event_year >= 1582
        OR calendar_system IS NOT NULL
    );

-- Read-only grant on new table for afet360_app
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON tsunami.tsunami_vertical_datum_transformations TO afet360_app;
    END IF;
END
$$;
