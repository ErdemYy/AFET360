-- EQ-2 additive earthquake reconciliation, canonical catalogue, match evidence,
-- and ambiguous review queue tables (science schema, immutable append-only).

CREATE TABLE science.earthquake_reconciliation_runs (
    id uuid PRIMARY KEY,
    algorithm_version varchar(32) NOT NULL,
    source_preference_version varchar(32) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    thresholds jsonb NOT NULL,
    input_record_count integer NOT NULL,
    candidate_pair_count integer NOT NULL,
    confirmed_match_pairs integer NOT NULL,
    probable_match_pairs integer NOT NULL,
    ambiguous_pair_count integer NOT NULL,
    distinct_pair_count integer NOT NULL,
    same_provider_revision_pairs integer NOT NULL,
    canonical_event_count integer NOT NULL,
    multi_source_canonical_count integer NOT NULL,
    single_source_canonical_count integer NOT NULL,
    matched_provider_records integer NOT NULL,
    unmatched_provider_records integer NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    provenance_ref varchar(128) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_reconciliation_runs_eq_reconcile_run_integrity CHECK (
        input_record_count >= 0 AND candidate_pair_count >= 0
        AND canonical_event_count >= 0
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND output_checksum ~ '^[0-9a-f]{64}$'
        AND jsonb_typeof(thresholds) = 'object'
    )
);
CREATE INDEX ix_eq_reconcile_runs_created
    ON science.earthquake_reconciliation_runs (created_at);

CREATE TABLE science.canonical_earthquake_events (
    id uuid PRIMARY KEY,
    canonical_event_id uuid NOT NULL,
    reconciliation_run_id uuid NOT NULL REFERENCES science.earthquake_reconciliation_runs(id),
    canonical_revision_checksum varchar(64) NOT NULL,
    preferred_provider varchar(16) NOT NULL,
    preferred_provider_event_id varchar(100) NOT NULL,
    preferred_record_checksum varchar(64) NOT NULL,
    origin_time timestamptz NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    depth_km double precision,
    depth_fixed boolean,
    magnitude double precision,
    magnitude_type varchar(32),
    review_status varchar(24) NOT NULL,
    source_preference_version varchar(32) NOT NULL,
    reconciliation_algorithm_version varchar(32) NOT NULL,
    provider_count integer NOT NULL,
    providers_present jsonb NOT NULL,
    member_identities jsonb NOT NULL,
    magnitude_types_present jsonb NOT NULL,
    max_time_diff_s double precision NOT NULL,
    max_distance_km double precision NOT NULL,
    max_mag_diff double precision,
    depth_range_km double precision,
    reconciliation_status varchar(32) NOT NULL,
    as_of_eligible boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_canonical_event_per_run UNIQUE (reconciliation_run_id, canonical_event_id),
    CONSTRAINT ck_canonical_earthquake_events_eq_canonical_integrity CHECK (
        preferred_provider IN ('usgs','emsc','isc')
        AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180
        AND provider_count >= 1
        AND reconciliation_status IN ('SINGLE_SOURCE','CONFIRMED_MULTI_SOURCE')
        AND as_of_eligible = false AND official_warning = false
        AND official_early_warning = false
        AND canonical_revision_checksum ~ '^[0-9a-f]{64}$'
        AND preferred_record_checksum ~ '^[0-9a-f]{64}$'
        AND jsonb_typeof(providers_present) = 'array'
        AND jsonb_typeof(member_identities) = 'array'
        AND jsonb_typeof(magnitude_types_present) = 'array'
    )
);
CREATE INDEX ix_eq_canonical_origin_time
    ON science.canonical_earthquake_events (origin_time);
CREATE INDEX ix_eq_canonical_event_id
    ON science.canonical_earthquake_events (canonical_event_id);

CREATE TABLE science.earthquake_match_evidence (
    id uuid PRIMARY KEY,
    reconciliation_run_id uuid NOT NULL REFERENCES science.earthquake_reconciliation_runs(id),
    pair_id uuid NOT NULL,
    record_a_provider varchar(16) NOT NULL,
    record_a_event_id varchar(100) NOT NULL,
    record_a_checksum varchar(64) NOT NULL,
    record_b_provider varchar(16) NOT NULL,
    record_b_event_id varchar(100) NOT NULL,
    record_b_checksum varchar(64) NOT NULL,
    time_diff_s double precision NOT NULL,
    geodesic_distance_km double precision NOT NULL,
    magnitude_diff double precision,
    magnitude_compatibility varchar(24) NOT NULL,
    depth_diff_km double precision,
    missing_evidence jsonb NOT NULL,
    compatibility_score double precision NOT NULL,
    compatibility_score_is_probability boolean NOT NULL,
    decision varchar(32) NOT NULL,
    reason text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_match_evidence_eq_match_evidence_integrity CHECK (
        time_diff_s >= 0 AND geodesic_distance_km >= 0
        AND compatibility_score BETWEEN 0 AND 1
        AND compatibility_score_is_probability = false
        AND decision IN ('SAME_PROVIDER_REVISION','CONFIRMED_MATCH','PROBABLE_MATCH',
            'AMBIGUOUS_REVIEW_REQUIRED','DISTINCT_EVENT','INSUFFICIENT_EVIDENCE')
        AND jsonb_typeof(missing_evidence) = 'array'
    )
);
CREATE INDEX ix_eq_match_evidence_run_decision
    ON science.earthquake_match_evidence (reconciliation_run_id, decision);

CREATE TABLE science.earthquake_ambiguous_reviews (
    id uuid PRIMARY KEY,
    reconciliation_run_id uuid NOT NULL REFERENCES science.earthquake_reconciliation_runs(id),
    review_id uuid NOT NULL,
    pair_id uuid NOT NULL,
    record_a_provider varchar(16) NOT NULL,
    record_a_event_id varchar(100) NOT NULL,
    record_b_provider varchar(16) NOT NULL,
    record_b_event_id varchar(100) NOT NULL,
    time_diff_s double precision NOT NULL,
    geodesic_distance_km double precision NOT NULL,
    magnitude_compatibility varchar(24) NOT NULL,
    missing_evidence jsonb NOT NULL,
    conflict_reason text NOT NULL,
    decision_status varchar(32) NOT NULL,
    algorithm_version varchar(32) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_ambiguous_reviews_eq_ambiguous_review_integrity CHECK (
        time_diff_s >= 0 AND geodesic_distance_km >= 0
        AND decision_status IN ('PENDING_REVIEW','ADJUDICATED_MATCH','ADJUDICATED_DISTINCT')
        AND jsonb_typeof(missing_evidence) = 'array'
    )
);
CREATE INDEX ix_eq_ambiguous_run_status
    ON science.earthquake_ambiguous_reviews (reconciliation_run_id, decision_status);

-- Immutable append-only guards (8 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_reconciliation_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_reconciliation_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_reconciliation_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_reconciliation_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_canonical_earthquake_events_row
    BEFORE UPDATE OR DELETE ON science.canonical_earthquake_events
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_canonical_earthquake_events_truncate
    BEFORE TRUNCATE ON science.canonical_earthquake_events
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_match_evidence_row
    BEFORE UPDATE OR DELETE ON science.earthquake_match_evidence
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_match_evidence_truncate
    BEFORE TRUNCATE ON science.earthquake_match_evidence
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_ambiguous_reviews_row
    BEFORE UPDATE OR DELETE ON science.earthquake_ambiguous_reviews
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_ambiguous_reviews_truncate
    BEFORE TRUNCATE ON science.earthquake_ambiguous_reviews
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_reconciliation_runs,
    science.canonical_earthquake_events,
    science.earthquake_match_evidence,
    science.earthquake_ambiguous_reviews TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_reconciliation_runs,
    science.canonical_earthquake_events,
    science.earthquake_match_evidence,
    science.earthquake_ambiguous_reviews TO afet360_ops_worker;
