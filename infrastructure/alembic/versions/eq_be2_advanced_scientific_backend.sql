-- EQ-BE2 Advanced Geospatial & Scientific Backend Migration
-- Adds 2 targeted composite indexes on canonical_earthquake_events for Atlas
-- server-side spatial/temporal queries and 3 immutable append-only scientific
-- persistence tables:
--   1. science.earthquake_temporal_completeness_windows
--   2. science.earthquake_sequence_members
--   3. science.earthquake_observed_aftershock_series

CREATE INDEX ix_eq_canonical_run_time_id
    ON science.canonical_earthquake_events (reconciliation_run_id, origin_time, canonical_event_id);

CREATE INDEX ix_eq_canonical_run_lat_lon
    ON science.canonical_earthquake_events (reconciliation_run_id, latitude, longitude);

CREATE TABLE science.earthquake_temporal_completeness_windows (
    id uuid PRIMARY KEY,
    analysis_run_id uuid NOT NULL REFERENCES science.earthquake_analysis_runs (id),
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    magnitude_type_group varchar(32) NOT NULL,
    window_start timestamptz NOT NULL,
    window_end timestamptz NOT NULL,
    window_convention varchar(48) NOT NULL,
    is_overlapping boolean NOT NULL,
    estimator varchar(32) NOT NULL,
    sample_count integer NOT NULL,
    estimated_mc double precision,
    uncertainty_mc double precision,
    validity_status varchar(48) NOT NULL,
    coverage_limitation text NOT NULL,
    window_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be2_temporal_mc_integrity CHECK (
        window_start < window_end
        AND sample_count >= 0
        AND estimator IN ('MAXC', 'GFT_90', 'GFT_95', 'MBS')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND output_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq_be2_temporal_mc_run_window
    ON science.earthquake_temporal_completeness_windows (analysis_run_id, window_start, window_end);
CREATE INDEX ix_eq_be2_temporal_mc_snapshot
    ON science.earthquake_temporal_completeness_windows (snapshot_label, estimator, window_start);

CREATE TABLE science.earthquake_sequence_members (
    id uuid PRIMARY KEY,
    sequence_id uuid NOT NULL REFERENCES science.earthquake_sequences (id),
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    canonical_event_id uuid NOT NULL,
    mainshock_event_id varchar(128) NOT NULL,
    origin_time timestamptz NOT NULL,
    elapsed_days double precision NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    depth_km double precision,
    depth_fixed boolean,
    magnitude double precision,
    magnitude_type varchar(32),
    magnitude_family varchar(32) NOT NULL,
    distance_from_mainshock_km double precision NOT NULL,
    eligibility_status varchar(32) NOT NULL,
    exclusion_reason varchar(128),
    source_rights varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be2_seq_members_integrity CHECK (
        elapsed_days > 0.0
        AND distance_from_mainshock_km >= 0.0
        AND latitude BETWEEN -90.0 AND 90.0
        AND longitude BETWEEN -180.0 AND 180.0
        AND eligibility_status IN ('ELIGIBLE', 'EXCLUDED_BELOW_MC', 'EXCLUDED_MISSING_MAGNITUDE')
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
    )
);
CREATE UNIQUE INDEX uq_eq_be2_seq_member_event
    ON science.earthquake_sequence_members (sequence_id, canonical_event_id);
CREATE INDEX ix_eq_be2_seq_members_lookup
    ON science.earthquake_sequence_members (sequence_id, eligibility_status, origin_time);

CREATE TABLE science.earthquake_observed_aftershock_series (
    id uuid PRIMARY KEY,
    sequence_id uuid NOT NULL REFERENCES science.earthquake_sequences (id),
    sequence_key varchar(96) NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    mainshock_origin_time timestamptz NOT NULL,
    magnitude_threshold double precision NOT NULL,
    bin_granularity varchar(32) NOT NULL,
    window_start_days double precision NOT NULL,
    window_end_days double precision NOT NULL,
    total_eligible_events integer NOT NULL,
    bins_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be2_obs_series_integrity CHECK (
        window_start_days >= 0.0
        AND window_end_days > window_start_days
        AND total_eligible_events >= 0
        AND bin_granularity IN ('DAILY_1D', 'SIX_HOUR_6H', 'THREE_DAY_3D')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND output_checksum ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
    )
);
CREATE UNIQUE INDEX uq_eq_be2_obs_series_seq_gran
    ON science.earthquake_observed_aftershock_series (sequence_id, bin_granularity);

-- Immutable append-only triggers (6 triggers: 2 per new table).
CREATE TRIGGER immutable_earthquake_temporal_completeness_windows_row
    BEFORE UPDATE OR DELETE ON science.earthquake_temporal_completeness_windows
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_temporal_completeness_windows_truncate
    BEFORE TRUNCATE ON science.earthquake_temporal_completeness_windows
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_sequence_members_row
    BEFORE UPDATE OR DELETE ON science.earthquake_sequence_members
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_sequence_members_truncate
    BEFORE TRUNCATE ON science.earthquake_sequence_members
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_observed_aftershock_series_row
    BEFORE UPDATE OR DELETE ON science.earthquake_observed_aftershock_series
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_observed_aftershock_series_truncate
    BEFORE TRUNCATE ON science.earthquake_observed_aftershock_series
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_temporal_completeness_windows,
    science.earthquake_sequence_members,
    science.earthquake_observed_aftershock_series TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_temporal_completeness_windows,
    science.earthquake_sequence_members,
    science.earthquake_observed_aftershock_series TO afet360_ops_worker;
