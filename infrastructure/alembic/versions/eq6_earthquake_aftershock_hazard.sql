-- EQ-6 additive immutable aftershock modelling, declustering, evaluation, and seismic hazard research tables.

CREATE TABLE science.earthquake_sequences (
    id uuid PRIMARY KEY,
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    mainshock_event_id varchar(128) NOT NULL,
    mainshock_provider varchar(32) NOT NULL,
    mainshock_origin_time timestamptz NOT NULL,
    mainshock_latitude double precision NOT NULL,
    mainshock_longitude double precision NOT NULL,
    mainshock_geom geometry(Point, 4326) NOT NULL,
    mainshock_magnitude double precision NOT NULL,
    mainshock_magnitude_type varchar(32) NOT NULL,
    spatial_radius_km double precision NOT NULL,
    temporal_window_days double precision NOT NULL,
    mc_threshold double precision NOT NULL,
    candidate_aftershock_count integer NOT NULL,
    eligible_aftershock_count integer NOT NULL,
    sequence_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq6_sequences_integrity CHECK (
        spatial_radius_km > 0.0 AND temporal_window_days > 0.0
        AND candidate_aftershock_count >= 0 AND eligible_aftershock_count >= 0
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE INDEX idx_earthquake_sequences_mainshock_geom
    ON science.earthquake_sequences USING gist (mainshock_geom);
CREATE INDEX ix_eq6_sequences_key_snapshot
    ON science.earthquake_sequences (sequence_key, snapshot_label);

CREATE TABLE science.earthquake_declustering_runs (
    id uuid PRIMARY KEY,
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    method varchar(48) NOT NULL,
    algorithm_version varchar(48) NOT NULL,
    event_count integer NOT NULL,
    background_count integer NOT NULL,
    clustered_count integer NOT NULL,
    clustered_fraction double precision NOT NULL,
    scientific_status varchar(32) NOT NULL,
    run_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq6_declustering_integrity CHECK (
        method IN ('GARDNER_KNOPOFF_1974', 'ZALIAPIN_BEN_ZION_2013', 'REASENBERG_1985')
        AND event_count >= 0 AND background_count >= 0 AND clustered_count >= 0
        AND clustered_fraction >= 0.0 AND clustered_fraction <= 1.0
        AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE INDEX ix_eq6_declustering_snapshot_method
    ON science.earthquake_declustering_runs (snapshot_label, method, created_at);

CREATE TABLE science.earthquake_aftershock_model_runs (
    id uuid PRIMARY KEY,
    model_type varchar(32) NOT NULL,
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    algorithm_version varchar(48) NOT NULL,
    scientific_status varchar(48) NOT NULL,
    model_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq6_model_runs_integrity CHECK (
        model_type IN ('OMORI_UTSU', 'BATH_LAW', 'POISSON_BASELINE', 'TEMPORAL_ETAS')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE INDEX ix_eq6_model_runs_type_seq
    ON science.earthquake_aftershock_model_runs (model_type, sequence_key, snapshot_label);

CREATE TABLE science.earthquake_model_evaluations (
    id uuid PRIMARY KEY,
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    algorithm_version varchar(48) NOT NULL,
    train_event_count integer NOT NULL,
    eval_event_count integer NOT NULL,
    best_model_by_ll varchar(32) NOT NULL,
    evaluation_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq6_evaluations_integrity CHECK (
        train_event_count >= 0 AND eval_event_count >= 0
        AND best_model_by_ll IN ('POISSON', 'OMORI_UTSU', 'TEMPORAL_ETAS', 'INCONCLUSIVE')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE INDEX ix_eq6_evaluations_seq_snapshot
    ON science.earthquake_model_evaluations (sequence_key, snapshot_label, created_at);

CREATE TABLE science.earthquake_hazard_research_records (
    id uuid PRIMARY KEY,
    record_type varchar(32) NOT NULL,
    record_key varchar(96) NOT NULL,
    scientific_status varchar(48) NOT NULL,
    record_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq6_hazard_records_integrity CHECK (
        record_type IN ('HAZARD_DATASET', 'HAZARD_CURVE_METADATA', 'GROUND_MOTION_SCENARIO')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE INDEX ix_eq6_hazard_records_type_key
    ON science.earthquake_hazard_research_records (record_type, record_key);

-- Immutable append-only guards (10 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_sequences_row
    BEFORE UPDATE OR DELETE ON science.earthquake_sequences
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_sequences_truncate
    BEFORE TRUNCATE ON science.earthquake_sequences
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_declustering_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_declustering_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_declustering_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_declustering_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_aftershock_model_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_aftershock_model_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_aftershock_model_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_aftershock_model_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_model_evaluations_row
    BEFORE UPDATE OR DELETE ON science.earthquake_model_evaluations
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_model_evaluations_truncate
    BEFORE TRUNCATE ON science.earthquake_model_evaluations
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_hazard_research_records_row
    BEFORE UPDATE OR DELETE ON science.earthquake_hazard_research_records
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_hazard_research_records_truncate
    BEFORE TRUNCATE ON science.earthquake_hazard_research_records
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_sequences,
    science.earthquake_declustering_runs,
    science.earthquake_aftershock_model_runs,
    science.earthquake_model_evaluations,
    science.earthquake_hazard_research_records TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_sequences,
    science.earthquake_declustering_runs,
    science.earthquake_aftershock_model_runs,
    science.earthquake_model_evaluations,
    science.earthquake_hazard_research_records TO afet360_ops_worker;
