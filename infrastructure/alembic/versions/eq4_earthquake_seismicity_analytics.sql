-- EQ-4 additive immutable catalogue completeness, Gutenberg-Richter, and spatial analytics tables.

CREATE TABLE science.earthquake_analysis_runs (
    id uuid PRIMARY KEY,
    cohort_id uuid NOT NULL,
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    start_time timestamptz NOT NULL,
    end_time timestamptz NOT NULL,
    observation_years double precision NOT NULL,
    magnitude_type_group varchar(64) NOT NULL,
    acquisition_magnitude_floor double precision NOT NULL,
    reconciliation_policy varchar(32) NOT NULL,
    depth_policy varchar(32) NOT NULL,
    total_records integer NOT NULL,
    eligible_records integer NOT NULL,
    excluded_records integer NOT NULL,
    cohort_payload jsonb NOT NULL,
    mfd_payload jsonb NOT NULL,
    depth_payload jsonb NOT NULL,
    rate_payload jsonb NOT NULL,
    inter_event_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_analysis_runs_eq_analysis_run_integrity CHECK (
        end_time > start_time AND observation_years > 0
        AND total_records >= 0 AND eligible_records >= 0 AND excluded_records >= 0
        AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$'
        AND official_warning = false AND official_early_warning = false
        AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq_analysis_runs_snapshot_aoi
    ON science.earthquake_analysis_runs (snapshot_label, aoi_code, created_at);

CREATE TABLE science.earthquake_completeness_estimates (
    id uuid PRIMARY KEY,
    analysis_run_id uuid NOT NULL REFERENCES science.earthquake_analysis_runs(id),
    method varchar(16) NOT NULL,
    algorithm_version varchar(48) NOT NULL,
    parameters jsonb NOT NULL,
    acquisition_magnitude_floor double precision NOT NULL,
    estimated_mc double precision,
    effective_analysis_threshold double precision,
    censoring_status varchar(32) NOT NULL,
    method_validity varchar(32) NOT NULL,
    sample_count_above_mc integer NOT NULL,
    uncertainty_mc double precision,
    selection_reason text NOT NULL,
    failure_reason text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_completeness_estimates_eq_completeness_est_integrity CHECK (
        method IN ('MAXC','GFT_90','GFT_95','MBS')
        AND censoring_status IN ('UNCENSORED','LEFT_CENSORED','LOWER_BOUND_LIMITED','INSUFFICIENT_SAMPLE')
        AND method_validity IN ('VALID','CENSORED_BOUND_ONLY','NO_CONVERGENCE','INSUFFICIENT_SAMPLE')
        AND sample_count_above_mc >= 0
    )
);
CREATE INDEX ix_eq_completeness_run_method
    ON science.earthquake_completeness_estimates (analysis_run_id, method);

CREATE TABLE science.earthquake_gr_estimates (
    id uuid PRIMARY KEY,
    analysis_run_id uuid NOT NULL REFERENCES science.earthquake_analysis_runs(id),
    algorithm_version varchar(48) NOT NULL,
    magnitude_type_group varchar(64) NOT NULL,
    bin_width double precision NOT NULL,
    acquisition_magnitude_floor double precision NOT NULL,
    mc_used double precision,
    censoring_status varchar(32) NOT NULL,
    sample_count integer NOT NULL,
    observation_years double precision NOT NULL,
    b_value double precision,
    a_value_cumulative double precision,
    a_value_annualized double precision,
    annual_rate_above_mc double precision,
    uncertainty jsonb,
    scientific_status varchar(32) NOT NULL,
    failure_reason text,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_gr_estimates_eq_gr_est_integrity CHECK (
        bin_width > 0 AND sample_count >= 0 AND observation_years > 0
        AND censoring_status IN ('UNCENSORED','LEFT_CENSORED','LOWER_BOUND_LIMITED','INSUFFICIENT_SAMPLE')
        AND scientific_status IN ('VALID','CENSORED_THRESHOLD_ONLY','INSUFFICIENT_SAMPLE','DEGENERATE_VARIANCE','INVALID_PERIOD')
        AND official_warning = false AND official_early_warning = false AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq_gr_run
    ON science.earthquake_gr_estimates (analysis_run_id);

CREATE TABLE science.earthquake_spatial_completeness_cells (
    id uuid PRIMARY KEY,
    analysis_run_id uuid NOT NULL REFERENCES science.earthquake_analysis_runs(id),
    cell_id varchar(96) NOT NULL,
    grid_version varchar(48) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    west double precision NOT NULL,
    south double precision NOT NULL,
    east double precision NOT NULL,
    north double precision NOT NULL,
    geometry geometry(POLYGON, 4326) NOT NULL,
    sample_count integer NOT NULL,
    analysis_method varchar(48) NOT NULL,
    mc_estimate double precision,
    mc_status varchar(32) NOT NULL,
    censoring_status varchar(32) NOT NULL,
    b_value double precision,
    b_ci95_lower double precision,
    b_ci95_upper double precision,
    b_status varchar(32) NOT NULL,
    boundary_effect varchar(16) NOT NULL,
    land_offshore_class varchar(48) NOT NULL,
    provenance_ref varchar(128) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_spatial_completeness_cells_eq_spatial_cell_integrity CHECK (
        west < east AND south < north AND sample_count >= 0
        AND boundary_effect IN ('INTERIOR','AOI_EDGE')
    )
);
CREATE INDEX idx_earthquake_spatial_completeness_cells_geometry
    ON science.earthquake_spatial_completeness_cells USING gist (geometry);
CREATE INDEX ix_eq_spatial_cells_run_aoi
    ON science.earthquake_spatial_completeness_cells (analysis_run_id, aoi_code);

-- Immutable append-only guards (8 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_analysis_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_analysis_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_analysis_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_analysis_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_completeness_estimates_row
    BEFORE UPDATE OR DELETE ON science.earthquake_completeness_estimates
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_completeness_estimates_truncate
    BEFORE TRUNCATE ON science.earthquake_completeness_estimates
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_gr_estimates_row
    BEFORE UPDATE OR DELETE ON science.earthquake_gr_estimates
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_gr_estimates_truncate
    BEFORE TRUNCATE ON science.earthquake_gr_estimates
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_spatial_completeness_cells_row
    BEFORE UPDATE OR DELETE ON science.earthquake_spatial_completeness_cells
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_spatial_completeness_cells_truncate
    BEFORE TRUNCATE ON science.earthquake_spatial_completeness_cells
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_analysis_runs,
    science.earthquake_completeness_estimates,
    science.earthquake_gr_estimates,
    science.earthquake_spatial_completeness_cells TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_analysis_runs,
    science.earthquake_completeness_estimates,
    science.earthquake_gr_estimates,
    science.earthquake_spatial_completeness_cells TO afet360_ops_worker;
