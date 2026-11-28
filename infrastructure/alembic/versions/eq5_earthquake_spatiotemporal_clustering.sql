-- EQ-5 additive immutable spatiotemporal clustering, stability, KDE density, and spatial statistics tables.
-- Extends the shared EventCluster concept with seismology-specific PostGIS centroid geometry,
-- core/border/noise membership provenance, HDBSCAN persistence, stability, and strict scientific boundaries.

CREATE TABLE science.earthquake_clustering_runs (
    id uuid PRIMARY KEY,
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    start_time timestamptz NOT NULL,
    end_time timestamptz NOT NULL,
    provider_cohort varchar(64) NOT NULL,
    magnitude_threshold double precision NOT NULL,
    mc_status varchar(48) NOT NULL,
    magnitude_type_group varchar(64) NOT NULL,
    reconciliation_policy varchar(48) NOT NULL,
    algorithm varchar(24) NOT NULL,
    algorithm_version varchar(48) NOT NULL,
    configuration_payload jsonb NOT NULL,
    event_count integer NOT NULL,
    cluster_count integer NOT NULL,
    noise_count integer NOT NULL,
    noise_ratio double precision NOT NULL,
    runtime_seconds double precision NOT NULL,
    peak_ram_mib double precision NOT NULL,
    scientific_status varchar(32) NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    causal_attribution varchar(32) NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq5_clustering_runs_integrity CHECK (
        algorithm IN ('DBSCAN', 'HDBSCAN', 'ST_DBSCAN')
        AND event_count >= 0 AND cluster_count >= 0 AND noise_count >= 0
        AND noise_ratio >= 0.0 AND noise_ratio <= 1.0
        AND runtime_seconds >= 0.0 AND peak_ram_mib >= 0.0
        AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$'
        AND official_warning = false AND official_early_warning = false
        AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq5_clustering_runs_snapshot_algo
    ON science.earthquake_clustering_runs (snapshot_label, aoi_code, algorithm, created_at);

CREATE TABLE science.earthquake_clusters (
    id uuid PRIMARY KEY,
    clustering_run_id uuid NOT NULL REFERENCES science.earthquake_clustering_runs(id),
    cluster_label integer NOT NULL,
    event_count integer NOT NULL,
    core_count integer NOT NULL,
    border_count integer NOT NULL,
    temporal_start timestamptz NOT NULL,
    temporal_end timestamptz NOT NULL,
    duration_days double precision NOT NULL,
    centroid_lat double precision NOT NULL,
    centroid_lon double precision NOT NULL,
    centroid_geom geometry(Point, 4326) NOT NULL,
    spatial_radius_km double precision NOT NULL,
    max_magnitude double precision,
    mean_magnitude double precision,
    mean_membership_strength double precision NOT NULL,
    persistence double precision,
    stability_status varchar(24) NOT NULL,
    cluster_payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_eq5_cluster_run_label UNIQUE (clustering_run_id, cluster_label),
    CONSTRAINT ck_eq5_clusters_integrity CHECK (
        cluster_label >= 0 AND event_count >= 1
        AND core_count >= 0 AND border_count >= 0
        AND duration_days >= 0.0 AND spatial_radius_km >= 0.0
        AND mean_membership_strength >= 0.0 AND mean_membership_strength <= 1.0
    )
);
CREATE INDEX idx_earthquake_clusters_centroid_geom
    ON science.earthquake_clusters USING gist (centroid_geom);
CREATE INDEX ix_eq5_clusters_run_temporal
    ON science.earthquake_clusters (clustering_run_id, temporal_start, temporal_end);

CREATE TABLE science.earthquake_cluster_memberships (
    clustering_run_id uuid NOT NULL REFERENCES science.earthquake_clustering_runs(id),
    event_id varchar(128) NOT NULL,
    cluster_id uuid REFERENCES science.earthquake_clusters(id),
    cluster_label integer NOT NULL,
    is_noise boolean NOT NULL,
    point_role varchar(16) NOT NULL,
    membership_strength double precision NOT NULL,
    core_distance_km double precision,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (clustering_run_id, event_id),
    CONSTRAINT ck_eq5_memberships_integrity CHECK (
        point_role IN ('CORE', 'BORDER', 'NOISE')
        AND membership_strength >= 0.0 AND membership_strength <= 1.0
        AND ((is_noise = true AND cluster_label = -1 AND cluster_id IS NULL)
             OR (is_noise = false AND cluster_label >= 0))
    )
);
CREATE INDEX ix_eq5_memberships_cluster_id
    ON science.earthquake_cluster_memberships (cluster_id, event_id);

CREATE TABLE science.earthquake_cluster_stability_results (
    id uuid PRIMARY KEY,
    base_run_id uuid NOT NULL REFERENCES science.earthquake_clustering_runs(id),
    algorithm varchar(24) NOT NULL,
    perturbation_type varchar(48) NOT NULL,
    perturbation_detail varchar(256) NOT NULL,
    shared_event_count integer NOT NULL,
    adjusted_rand_index double precision NOT NULL,
    adjusted_mutual_info double precision NOT NULL,
    base_cluster_count integer NOT NULL,
    perturbed_cluster_count integer NOT NULL,
    stability_status varchar(24) NOT NULL,
    random_seed integer NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    causal_attribution varchar(32) NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq5_stability_integrity CHECK (
        shared_event_count >= 0 AND base_cluster_count >= 0 AND perturbed_cluster_count >= 0
        AND official_warning = false AND official_early_warning = false
        AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq5_stability_base_run
    ON science.earthquake_cluster_stability_results (base_run_id, perturbation_type);

CREATE TABLE science.earthquake_density_runs (
    id uuid PRIMARY KEY,
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    magnitude_cohort varchar(64) NOT NULL,
    magnitude_threshold double precision NOT NULL,
    observation_years double precision NOT NULL,
    event_count integer NOT NULL,
    kernel_type varchar(32) NOT NULL,
    bandwidth_km double precision NOT NULL,
    spatial_resolution_deg double precision NOT NULL,
    max_density double precision NOT NULL,
    mean_density double precision NOT NULL,
    density_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    output_checksum varchar(64) NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    causal_attribution varchar(32) NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq5_density_runs_integrity CHECK (
        observation_years > 0.0 AND bandwidth_km > 0.0 AND spatial_resolution_deg > 0.0
        AND event_count >= 0 AND max_density >= 0.0 AND mean_density >= 0.0
        AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$'
        AND official_warning = false AND official_early_warning = false
        AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq5_density_runs_snapshot_aoi
    ON science.earthquake_density_runs (snapshot_label, aoi_code, created_at);

CREATE TABLE science.earthquake_spatial_statistics_studies (
    id uuid PRIMARY KEY,
    study_type varchar(48) NOT NULL,
    clustering_run_id uuid REFERENCES science.earthquake_clustering_runs(id),
    snapshot_label varchar(96) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    scientific_status varchar(48) NOT NULL,
    study_payload jsonb NOT NULL,
    input_checksum varchar(64) NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    causal_attribution varchar(32) NOT NULL,
    as_of_eligible boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq5_spatial_studies_integrity CHECK (
        study_type IN ('MORANS_I', 'NEAREST_NEIGHBOR_FEASIBILITY', 'FAULT_CLUSTER_ASSOCIATION')
        AND input_checksum ~ '^[0-9a-f]{64}$'
        AND official_warning = false AND official_early_warning = false
        AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq5_spatial_studies_type_aoi
    ON science.earthquake_spatial_statistics_studies (study_type, snapshot_label, aoi_code);

-- Immutable append-only guards (12 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_clustering_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_clustering_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_clustering_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_clustering_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_clusters_row
    BEFORE UPDATE OR DELETE ON science.earthquake_clusters
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_clusters_truncate
    BEFORE TRUNCATE ON science.earthquake_clusters
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_cluster_memberships_row
    BEFORE UPDATE OR DELETE ON science.earthquake_cluster_memberships
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_cluster_memberships_truncate
    BEFORE TRUNCATE ON science.earthquake_cluster_memberships
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_cluster_stability_results_row
    BEFORE UPDATE OR DELETE ON science.earthquake_cluster_stability_results
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_cluster_stability_results_truncate
    BEFORE TRUNCATE ON science.earthquake_cluster_stability_results
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_density_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_density_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_density_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_density_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_spatial_statistics_studies_row
    BEFORE UPDATE OR DELETE ON science.earthquake_spatial_statistics_studies
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_spatial_statistics_studies_truncate
    BEFORE TRUNCATE ON science.earthquake_spatial_statistics_studies
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_clustering_runs,
    science.earthquake_clusters,
    science.earthquake_cluster_memberships,
    science.earthquake_cluster_stability_results,
    science.earthquake_density_runs,
    science.earthquake_spatial_statistics_studies TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_clustering_runs,
    science.earthquake_clusters,
    science.earthquake_cluster_memberships,
    science.earthquake_cluster_stability_results,
    science.earthquake_density_runs,
    science.earthquake_spatial_statistics_studies TO afet360_ops_worker;
