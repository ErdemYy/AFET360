-- EQ-BE4 Advanced Scientific Extensions Migration
-- Adds 1 immutable append-only scientific table:
--   science.earthquake_aftershock_uncertainty_studies
-- Stores full STAI diagnostics, Omori-Utsu joint NHPP bootstrap uncertainty bands,
-- and pre-defined aftershock sensitivity grids without altering existing primary cohorts.

CREATE TABLE science.earthquake_aftershock_uncertainty_studies (
    id uuid PRIMARY KEY,
    study_type varchar(48) NOT NULL,
    sequence_id uuid NOT NULL REFERENCES science.earthquake_sequences (id),
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    method_version varchar(64) NOT NULL,
    random_seed integer,
    validity_status varchar(48) NOT NULL,
    parameters jsonb NOT NULL,
    result_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    source_rights varchar(96) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be4_aftershock_studies_integrity CHECK (
        study_type IN ('STAI_DIAGNOSTIC', 'OMORI_JOINT_UNCERTAINTY', 'AFTERSHOCK_SENSITIVITY_GRID')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND output_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE UNIQUE INDEX uq_eq_be4_aftershock_study_identity
    ON science.earthquake_aftershock_uncertainty_studies (sequence_id, study_type, method_version);
CREATE INDEX ix_eq_be4_aftershock_study_lookup
    ON science.earthquake_aftershock_uncertainty_studies (study_type, snapshot_label, sequence_key);

-- Immutable append-only triggers (2 triggers).
CREATE TRIGGER immutable_earthquake_aftershock_uncertainty_studies_row
    BEFORE UPDATE OR DELETE ON science.earthquake_aftershock_uncertainty_studies
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_aftershock_uncertainty_studies_truncate
    BEFORE TRUNCATE ON science.earthquake_aftershock_uncertainty_studies
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_aftershock_uncertainty_studies TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_aftershock_uncertainty_studies TO afet360_ops_worker;
