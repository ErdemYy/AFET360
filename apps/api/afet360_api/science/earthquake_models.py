"""SQLAlchemy table definitions for EQ-1 earthquake source foundation (science schema)."""

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from .models import Base, UTC_COLUMN
from .terrain_models import metadata as _terrain_metadata  # noqa: F401

metadata = Base.metadata

earthquake_research_aois = Table(
    "earthquake_research_aois",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("key", String(64), nullable=False),
    Column("version", String(24), nullable=False),
    Column("name", String(120), nullable=False),
    Column("parent_aoi_key", String(64)),
    Column("crs", String(16), nullable=False),
    Column("distance_method", String(32), nullable=False),
    Column("west", Double, nullable=False),
    Column("south", Double, nullable=False),
    Column("east", Double, nullable=False),
    Column("north", Double, nullable=False),
    Column("geometry", Geometry("POLYGON", srid=4326), nullable=False),
    Column("valid_from", UTC_COLUMN, nullable=False),
    Column("valid_to", UTC_COLUMN),
    Column("research_purpose", Text, nullable=False),
    Column("disclaimer", Text, nullable=False),
    Column("provenance_ref", String(128), nullable=False),
    Column("details", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    UniqueConstraint("key", "version", name="uq_eq_research_aoi_key_version"),
    CheckConstraint(
        "crs = 'EPSG:4326' AND distance_method = 'WGS84_GEODESIC' "
        "AND west >= -180 AND east <= 180 AND west < east "
        "AND south >= -90 AND north <= 90 AND south < north "
        "AND (valid_to IS NULL OR valid_to > valid_from)",
        name="eq_aoi_bounds",
    ),
)

earthquake_acquisition_runs = Table(
    "earthquake_acquisition_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("provider", String(16), nullable=False),
    Column("product_id", String(64), nullable=False),
    Column("aoi_key", String(64)),
    Column("window_start", UTC_COLUMN, nullable=False),
    Column("window_end", UTC_COLUMN, nullable=False),
    Column("cutoff_at", UTC_COLUMN, nullable=False),
    Column("retrieved_at", UTC_COLUMN, nullable=False),
    Column("http_status", Integer, nullable=False),
    Column("downloaded_count", Integer, nullable=False),
    Column("valid_count", Integer, nullable=False),
    Column("invalid_count", Integer, nullable=False),
    Column("response_bytes", Integer, nullable=False),
    Column("raw_sha256", String(64), nullable=False),
    Column("normalized_sha256", String(64), nullable=False),
    Column("request_sha256", String(64), nullable=False),
    Column("license_ref", String(256), nullable=False),
    Column("attribution", String(256), nullable=False),
    Column("automatic_collection_enabled", Boolean, nullable=False),
    Column("details", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "provider IN ('usgs','emsc','isc') "
        "AND window_end > window_start "
        "AND http_status BETWEEN 200 AND 299 "
        "AND downloaded_count >= 0 AND valid_count >= 0 AND invalid_count >= 0 "
        "AND response_bytes >= 0 "
        "AND raw_sha256 ~ '^[0-9a-f]{64}$' "
        "AND normalized_sha256 ~ '^[0-9a-f]{64}$' "
        "AND request_sha256 ~ '^[0-9a-f]{64}$' "
        "AND automatic_collection_enabled = false",
        name="eq_acq_integrity",
    ),
    Index("ix_eq_acq_provider_retrieved", "provider", "retrieved_at"),
)

earthquake_provider_records = Table(
    "earthquake_provider_records",
    metadata,
    Column("provider_revision_id", Uuid, primary_key=True),
    Column(
        "source_revision_id",
        Uuid,
        ForeignKey("source_revisions.id"),
        nullable=False,
        unique=True,
    ),
    Column("provenance_id", Uuid, nullable=False),
    Column(
        "observation_id",
        Uuid,
        ForeignKey("observations.id"),
        nullable=False,
        unique=True,
    ),
    Column(
        "acquisition_run_id",
        Uuid,
        ForeignKey(earthquake_acquisition_runs.c.id),
        nullable=False,
    ),
    Column("provider", String(16), nullable=False),
    Column("product_id", String(64), nullable=False),
    Column("provider_event_id", String(100), nullable=False),
    Column("canonical_event_id", Uuid),
    Column("origin_time", UTC_COLUMN, nullable=False),
    Column("latitude", Double, nullable=False),
    Column("longitude", Double, nullable=False),
    Column("depth_km", Double),
    Column("depth_fixed", Boolean),
    Column("magnitude", Double),
    Column("magnitude_type", String(32)),
    Column("magnitude_uncertainty", Double),
    Column("horizontal_uncertainty_km", Double),
    Column("vertical_uncertainty_km", Double),
    Column("origin_time_uncertainty_s", Double),
    Column("event_type", String(48)),
    Column("review_status", String(24), nullable=False),
    Column("station_count", Integer),
    Column("azimuthal_gap_deg", Double),
    Column("rms_residual_s", Double),
    Column("source_agency", String(64)),
    Column("place", String(250)),
    Column("published_at", UTC_COLUMN),
    Column("updated_at", UTC_COLUMN),
    Column("retrieved_at", UTC_COLUMN, nullable=False),
    Column("license_ref", String(256), nullable=False),
    Column("attribution", String(256), nullable=False),
    Column("rights_status", String(40), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("alternative_origins_count", Integer),
    Column("alternative_magnitudes", JSONB, nullable=False),
    Column("raw_payload", JSONB, nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_eq_provider_record_provenance",
    ),
    CheckConstraint(
        "provider IN ('usgs','emsc','isc') "
        "AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180 "
        "AND review_status IN ('AUTOMATIC','REVIEWED','PRELIMINARY','FINAL','DELETED','UNKNOWN') "
        "AND (magnitude_uncertainty IS NULL OR magnitude_uncertainty >= 0) "
        "AND (horizontal_uncertainty_km IS NULL OR horizontal_uncertainty_km >= 0) "
        "AND (vertical_uncertainty_km IS NULL OR vertical_uncertainty_km >= 0) "
        "AND (origin_time_uncertainty_s IS NULL OR origin_time_uncertainty_s >= 0) "
        "AND (station_count IS NULL OR station_count >= 0) "
        "AND (azimuthal_gap_deg IS NULL OR (azimuthal_gap_deg >= 0 AND azimuthal_gap_deg <= 360)) "
        "AND (rms_residual_s IS NULL OR rms_residual_s >= 0) "
        "AND (updated_at IS NULL OR updated_at >= origin_time) "
        "AND (published_at IS NULL OR published_at >= origin_time) "
        "AND content_sha256 ~ '^[0-9a-f]{64}$' "
        "AND as_of_eligible = false "
        "AND jsonb_typeof(alternative_magnitudes) = 'array' "
        "AND jsonb_typeof(raw_payload) = 'object'",
        name="eq_provider_record_integrity",
    ),
    Index("ix_eq_provider_event_lookup", "provider", "provider_event_id", "updated_at"),
    Index("ix_eq_provider_origin_time", "provider", "origin_time"),
)

earthquake_reconciliation_runs = Table(
    "earthquake_reconciliation_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("algorithm_version", String(32), nullable=False),
    Column("source_preference_version", String(32), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("thresholds", JSONB, nullable=False),
    Column("input_record_count", Integer, nullable=False),
    Column("candidate_pair_count", Integer, nullable=False),
    Column("confirmed_match_pairs", Integer, nullable=False),
    Column("probable_match_pairs", Integer, nullable=False),
    Column("ambiguous_pair_count", Integer, nullable=False),
    Column("distinct_pair_count", Integer, nullable=False),
    Column("same_provider_revision_pairs", Integer, nullable=False),
    Column("canonical_event_count", Integer, nullable=False),
    Column("multi_source_canonical_count", Integer, nullable=False),
    Column("single_source_canonical_count", Integer, nullable=False),
    Column("matched_provider_records", Integer, nullable=False),
    Column("unmatched_provider_records", Integer, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("provenance_ref", String(128), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "input_record_count >= 0 AND candidate_pair_count >= 0 "
        "AND canonical_event_count >= 0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND jsonb_typeof(thresholds) = 'object'",
        name="eq_reconcile_run_integrity",
    ),
    Index("ix_eq_reconcile_runs_created", "created_at"),
)

canonical_earthquake_events = Table(
    "canonical_earthquake_events",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("canonical_event_id", Uuid, nullable=False),
    Column(
        "reconciliation_run_id",
        Uuid,
        ForeignKey(earthquake_reconciliation_runs.c.id),
        nullable=False,
    ),
    Column("canonical_revision_checksum", String(64), nullable=False),
    Column("preferred_provider", String(16), nullable=False),
    Column("preferred_provider_event_id", String(100), nullable=False),
    Column("preferred_record_checksum", String(64), nullable=False),
    Column("origin_time", UTC_COLUMN, nullable=False),
    Column("latitude", Double, nullable=False),
    Column("longitude", Double, nullable=False),
    Column("depth_km", Double),
    Column("depth_fixed", Boolean),
    Column("magnitude", Double),
    Column("magnitude_type", String(32)),
    Column("review_status", String(24), nullable=False),
    Column("source_preference_version", String(32), nullable=False),
    Column("reconciliation_algorithm_version", String(32), nullable=False),
    Column("provider_count", Integer, nullable=False),
    Column("providers_present", JSONB, nullable=False),
    Column("member_identities", JSONB, nullable=False),
    Column("magnitude_types_present", JSONB, nullable=False),
    Column("max_time_diff_s", Double, nullable=False),
    Column("max_distance_km", Double, nullable=False),
    Column("max_mag_diff", Double),
    Column("depth_range_km", Double),
    Column("reconciliation_status", String(32), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    UniqueConstraint(
        "reconciliation_run_id",
        "canonical_event_id",
        name="uq_canonical_event_per_run",
    ),
    CheckConstraint(
        "preferred_provider IN ('usgs','emsc','isc') "
        "AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180 "
        "AND provider_count >= 1 "
        "AND reconciliation_status IN ('SINGLE_SOURCE','CONFIRMED_MULTI_SOURCE') "
        "AND as_of_eligible = false AND official_warning = false "
        "AND official_early_warning = false "
        "AND canonical_revision_checksum ~ '^[0-9a-f]{64}$' "
        "AND preferred_record_checksum ~ '^[0-9a-f]{64}$' "
        "AND jsonb_typeof(providers_present) = 'array' "
        "AND jsonb_typeof(member_identities) = 'array' "
        "AND jsonb_typeof(magnitude_types_present) = 'array'",
        name="eq_canonical_integrity",
    ),
    Index("ix_eq_canonical_origin_time", "origin_time"),
    Index("ix_eq_canonical_event_id", "canonical_event_id"),
    Index(
        "ix_eq_canonical_run_time_id",
        "reconciliation_run_id",
        "origin_time",
        "canonical_event_id",
    ),
    Index(
        "ix_eq_canonical_run_lat_lon",
        "reconciliation_run_id",
        "latitude",
        "longitude",
    ),
)

earthquake_match_evidence = Table(
    "earthquake_match_evidence",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "reconciliation_run_id",
        Uuid,
        ForeignKey(earthquake_reconciliation_runs.c.id),
        nullable=False,
    ),
    Column("pair_id", Uuid, nullable=False),
    Column("record_a_provider", String(16), nullable=False),
    Column("record_a_event_id", String(100), nullable=False),
    Column("record_a_checksum", String(64), nullable=False),
    Column("record_b_provider", String(16), nullable=False),
    Column("record_b_event_id", String(100), nullable=False),
    Column("record_b_checksum", String(64), nullable=False),
    Column("time_diff_s", Double, nullable=False),
    Column("geodesic_distance_km", Double, nullable=False),
    Column("magnitude_diff", Double),
    Column("magnitude_compatibility", String(24), nullable=False),
    Column("depth_diff_km", Double),
    Column("missing_evidence", JSONB, nullable=False),
    Column("compatibility_score", Double, nullable=False),
    Column("compatibility_score_is_probability", Boolean, nullable=False),
    Column("decision", String(32), nullable=False),
    Column("reason", Text, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "time_diff_s >= 0 AND geodesic_distance_km >= 0 "
        "AND compatibility_score BETWEEN 0 AND 1 "
        "AND compatibility_score_is_probability = false "
        "AND decision IN ('SAME_PROVIDER_REVISION','CONFIRMED_MATCH','PROBABLE_MATCH',"
        "'AMBIGUOUS_REVIEW_REQUIRED','DISTINCT_EVENT','INSUFFICIENT_EVIDENCE') "
        "AND jsonb_typeof(missing_evidence) = 'array'",
        name="eq_match_evidence_integrity",
    ),
    Index("ix_eq_match_evidence_run_decision", "reconciliation_run_id", "decision"),
)

earthquake_ambiguous_reviews = Table(
    "earthquake_ambiguous_reviews",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "reconciliation_run_id",
        Uuid,
        ForeignKey(earthquake_reconciliation_runs.c.id),
        nullable=False,
    ),
    Column("review_id", Uuid, nullable=False),
    Column("pair_id", Uuid, nullable=False),
    Column("record_a_provider", String(16), nullable=False),
    Column("record_a_event_id", String(100), nullable=False),
    Column("record_b_provider", String(16), nullable=False),
    Column("record_b_event_id", String(100), nullable=False),
    Column("time_diff_s", Double, nullable=False),
    Column("geodesic_distance_km", Double, nullable=False),
    Column("magnitude_compatibility", String(24), nullable=False),
    Column("missing_evidence", JSONB, nullable=False),
    Column("conflict_reason", Text, nullable=False),
    Column("decision_status", String(32), nullable=False),
    Column("algorithm_version", String(32), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "time_diff_s >= 0 AND geodesic_distance_km >= 0 "
        "AND decision_status IN ('PENDING_REVIEW','ADJUDICATED_MATCH','ADJUDICATED_DISTINCT') "
        "AND jsonb_typeof(missing_evidence) = 'array'",
        name="eq_ambiguous_review_integrity",
    ),
    Index("ix_eq_ambiguous_run_status", "reconciliation_run_id", "decision_status"),
)

earthquake_fault_datasets = Table(
    "earthquake_fault_datasets",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("dataset_code", String(64), nullable=False),
    Column("source_code", String(32), nullable=False),
    Column("dataset_version", String(64), nullable=False),
    Column("pinned_commit_sha", String(64), nullable=False),
    Column("doi", String(128), nullable=False),
    Column("license_spdx", String(32), nullable=False),
    Column("license_verified", Boolean, nullable=False),
    Column("share_alike_required", Boolean, nullable=False),
    Column("attribution", Text, nullable=False),
    Column("raw_file_sha256", String(64), nullable=False),
    Column("raw_file_bytes", Integer, nullable=False),
    Column("total_global_features", Integer, nullable=False),
    Column("valid_buffered_segments", Integer, nullable=False),
    Column("aegean_aoi_segments", Integer, nullable=False),
    Column("mugla_offshore_segments", Integer, nullable=False),
    Column("invalid_features_rejected", Integer, nullable=False),
    Column("duplicate_features_flagged", Integer, nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("outer_buffer_policy_version", String(32), nullable=False),
    Column("outer_buffer_deg", Double, nullable=False),
    Column("outer_buffer_is_new_aoi", Boolean, nullable=False),
    Column("coverage_west", Double, nullable=False),
    Column("coverage_south", Double, nullable=False),
    Column("coverage_east", Double, nullable=False),
    Column("coverage_north", Double, nullable=False),
    Column("method_version", String(48), nullable=False),
    Column("retrieved_at", UTC_COLUMN, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "license_verified = true AND raw_file_bytes >= 0 "
        "AND total_global_features >= 0 AND valid_buffered_segments >= 0 "
        "AND invalid_features_rejected >= 0 AND duplicate_features_flagged >= 0 "
        "AND outer_buffer_deg >= 0 AND outer_buffer_is_new_aoi = false "
        "AND coverage_west < coverage_east AND coverage_south < coverage_north "
        "AND raw_file_sha256 ~ '^[0-9a-f]{64}$' "
        "AND as_of_eligible = false AND official_warning = false "
        "AND official_early_warning = false",
        name="eq_fault_dataset_integrity",
    ),
    Index("ix_eq_fault_datasets_code", "dataset_code", "retrieved_at"),
)

earthquake_fault_segments = Table(
    "earthquake_fault_segments",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "dataset_id",
        Uuid,
        ForeignKey(earthquake_fault_datasets.c.id),
        nullable=False,
    ),
    Column("catalog_id", String(96), nullable=False),
    Column("catalog_name", String(64)),
    Column("fault_name", String(200)),
    Column("slip_type", String(64)),
    Column("intersects_aegean_aoi", Boolean, nullable=False),
    Column("intersects_aegean_buffer", Boolean, nullable=False),
    Column("intersects_mugla_offshore", Boolean, nullable=False),
    Column("raw_geometry_sha256", String(64), nullable=False),
    Column("raw_geometry", Geometry("MULTILINESTRING", srid=4326), nullable=False),
    Column("derived_clipped_geometry", Geometry("MULTILINESTRING", srid=4326)),
    Column("geodesic_length_km", Double, nullable=False),
    Column("bbox_west", Double, nullable=False),
    Column("bbox_south", Double, nullable=False),
    Column("bbox_east", Double, nullable=False),
    Column("bbox_north", Double, nullable=False),
    Column("uncertainty", JSONB, nullable=False),
    Column("source_reference", JSONB, nullable=False),
    Column("was_repaired", Boolean, nullable=False),
    Column("repair_reason", Text),
    Column("validation_status", String(24), nullable=False),
    Column("is_duplicate_flagged", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "geodesic_length_km > 0 "
        "AND raw_geometry_sha256 ~ '^[0-9a-f]{64}$' "
        "AND validation_status IN ('VALID','REPAIRED_VALID') "
        "AND as_of_eligible = false AND official_warning = false "
        "AND official_early_warning = false "
        "AND jsonb_typeof(uncertainty) = 'object' "
        "AND jsonb_typeof(source_reference) = 'object'",
        name="eq_fault_segment_integrity",
    ),
    Index("ix_eq_fault_segments_dataset_catalog", "dataset_id", "catalog_id"),
    Index("ix_eq_fault_segments_slip_type", "slip_type"),
)

earthquake_fault_geometry_revisions = Table(
    "earthquake_fault_geometry_revisions",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "segment_id",
        Uuid,
        ForeignKey(earthquake_fault_segments.c.id),
        nullable=False,
    ),
    Column("geometry_role", String(32), nullable=False),
    Column("crs", String(16), nullable=False),
    Column("geometry_type", String(24), nullable=False),
    Column("vertex_count", Integer, nullable=False),
    Column("geodesic_length_km", Double, nullable=False),
    Column("was_repaired", Boolean, nullable=False),
    Column("repair_reason", Text),
    Column("aoi_code", String(64)),
    Column("outer_buffer_deg", Double),
    Column("geometry_sha256", String(64), nullable=False),
    Column("wkt", Text, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "geometry_role IN ('RAW_IMMUTABLE','DERIVED_AOI_CLIPPED') "
        "AND crs = 'EPSG:4326' "
        "AND geometry_type IN ('LineString','MultiLineString') "
        "AND vertex_count >= 2 AND geodesic_length_km >= 0 "
        "AND geometry_sha256 ~ '^[0-9a-f]{64}$'",
        name="eq_fault_geom_rev_integrity",
    ),
    Index("ix_eq_fault_geom_rev_segment", "segment_id", "geometry_role"),
)

earthquake_fault_proximity_results = Table(
    "earthquake_fault_proximity_results",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("event_id", String(128), nullable=False),
    Column(
        "dataset_id",
        Uuid,
        ForeignKey(earthquake_fault_datasets.c.id),
        nullable=False,
    ),
    Column("event_latitude", Double, nullable=False),
    Column("event_longitude", Double, nullable=False),
    Column("event_depth_km", Double),
    Column(
        "nearest_segment_id",
        Uuid,
        ForeignKey(earthquake_fault_segments.c.id),
    ),
    Column("nearest_catalog_id", String(96)),
    Column("nearest_slip_type", String(64)),
    Column("nearest_point_latitude", Double),
    Column("nearest_point_longitude", Double),
    Column("distance_m", Double),
    Column("distance_km", Double),
    Column("distance_metric", String(48), nullable=False),
    Column("is_3d_fault_plane_distance", Boolean, nullable=False),
    Column("distance_to_coverage_boundary_km", Double),
    Column("coverage_status", String(32), nullable=False),
    Column("boundary_warning", Text),
    Column("fault_association_confirmed", Boolean, nullable=False),
    Column("causal_attribution", String(32), nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("method_version", String(48), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "event_latitude BETWEEN -90 AND 90 AND event_longitude BETWEEN -180 AND 180 "
        "AND (distance_m IS NULL OR distance_m >= 0) "
        "AND (distance_km IS NULL OR distance_km >= 0) "
        "AND is_3d_fault_plane_distance = false "
        "AND coverage_status IN ('OK','BOUNDARY_LIMITED','INSUFFICIENT_FAULT_COVERAGE') "
        "AND fault_association_confirmed = false "
        "AND causal_attribution = 'NOT_ESTABLISHED' "
        "AND official_warning = false AND official_early_warning = false "
        "AND as_of_eligible = false",
        name="eq_fault_proximity_integrity",
    ),
    Index("ix_eq_fault_proximity_event", "event_id", "dataset_id"),
)

earthquake_analysis_runs = Table(
    "earthquake_analysis_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("cohort_id", Uuid, nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("start_time", UTC_COLUMN, nullable=False),
    Column("end_time", UTC_COLUMN, nullable=False),
    Column("observation_years", Double, nullable=False),
    Column("magnitude_type_group", String(64), nullable=False),
    Column("acquisition_magnitude_floor", Double, nullable=False),
    Column("reconciliation_policy", String(32), nullable=False),
    Column("depth_policy", String(32), nullable=False),
    Column("total_records", Integer, nullable=False),
    Column("eligible_records", Integer, nullable=False),
    Column("excluded_records", Integer, nullable=False),
    Column("cohort_payload", JSONB, nullable=False),
    Column("mfd_payload", JSONB, nullable=False),
    Column("depth_payload", JSONB, nullable=False),
    Column("rate_payload", JSONB, nullable=False),
    Column("inter_event_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "end_time > start_time AND observation_years > 0 "
        "AND total_records >= 0 AND eligible_records >= 0 AND excluded_records >= 0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND official_warning = false AND official_early_warning = false "
        "AND as_of_eligible = false",
        name="eq_analysis_run_integrity",
    ),
    Index(
        "ix_eq_analysis_runs_snapshot_aoi", "snapshot_label", "aoi_code", "created_at"
    ),
)

earthquake_completeness_estimates = Table(
    "earthquake_completeness_estimates",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "analysis_run_id",
        Uuid,
        ForeignKey(earthquake_analysis_runs.c.id),
        nullable=False,
    ),
    Column("method", String(16), nullable=False),
    Column("algorithm_version", String(48), nullable=False),
    Column("parameters", JSONB, nullable=False),
    Column("acquisition_magnitude_floor", Double, nullable=False),
    Column("estimated_mc", Double),
    Column("effective_analysis_threshold", Double),
    Column("censoring_status", String(32), nullable=False),
    Column("method_validity", String(32), nullable=False),
    Column("sample_count_above_mc", Integer, nullable=False),
    Column("uncertainty_mc", Double),
    Column("selection_reason", Text, nullable=False),
    Column("failure_reason", Text),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "method IN ('MAXC','GFT_90','GFT_95','MBS') "
        "AND censoring_status IN ('UNCENSORED','LEFT_CENSORED','LOWER_BOUND_LIMITED','INSUFFICIENT_SAMPLE') "
        "AND method_validity IN ('VALID','CENSORED_BOUND_ONLY','NO_CONVERGENCE','INSUFFICIENT_SAMPLE') "
        "AND sample_count_above_mc >= 0",
        name="eq_completeness_est_integrity",
    ),
    Index("ix_eq_completeness_run_method", "analysis_run_id", "method"),
)

earthquake_gr_estimates = Table(
    "earthquake_gr_estimates",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "analysis_run_id",
        Uuid,
        ForeignKey(earthquake_analysis_runs.c.id),
        nullable=False,
    ),
    Column("algorithm_version", String(48), nullable=False),
    Column("magnitude_type_group", String(64), nullable=False),
    Column("bin_width", Double, nullable=False),
    Column("acquisition_magnitude_floor", Double, nullable=False),
    Column("mc_used", Double),
    Column("censoring_status", String(32), nullable=False),
    Column("sample_count", Integer, nullable=False),
    Column("observation_years", Double, nullable=False),
    Column("b_value", Double),
    Column("a_value_cumulative", Double),
    Column("a_value_annualized", Double),
    Column("annual_rate_above_mc", Double),
    Column("uncertainty", JSONB),
    Column("scientific_status", String(32), nullable=False),
    Column("failure_reason", Text),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "bin_width > 0 AND sample_count >= 0 AND observation_years > 0 "
        "AND censoring_status IN ('UNCENSORED','LEFT_CENSORED','LOWER_BOUND_LIMITED','INSUFFICIENT_SAMPLE') "
        "AND scientific_status IN ('VALID','CENSORED_THRESHOLD_ONLY','INSUFFICIENT_SAMPLE','DEGENERATE_VARIANCE','INVALID_PERIOD') "
        "AND official_warning = false AND official_early_warning = false AND as_of_eligible = false",
        name="eq_gr_est_integrity",
    ),
    Index("ix_eq_gr_run", "analysis_run_id"),
)

earthquake_spatial_completeness_cells = Table(
    "earthquake_spatial_completeness_cells",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "analysis_run_id",
        Uuid,
        ForeignKey(earthquake_analysis_runs.c.id),
        nullable=False,
    ),
    Column("cell_id", String(96), nullable=False),
    Column("grid_version", String(48), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("west", Double, nullable=False),
    Column("south", Double, nullable=False),
    Column("east", Double, nullable=False),
    Column("north", Double, nullable=False),
    Column("geometry", Geometry("POLYGON", srid=4326), nullable=False),
    Column("sample_count", Integer, nullable=False),
    Column("analysis_method", String(48), nullable=False),
    Column("mc_estimate", Double),
    Column("mc_status", String(32), nullable=False),
    Column("censoring_status", String(32), nullable=False),
    Column("b_value", Double),
    Column("b_ci95_lower", Double),
    Column("b_ci95_upper", Double),
    Column("b_status", String(32), nullable=False),
    Column("boundary_effect", String(16), nullable=False),
    Column("land_offshore_class", String(48), nullable=False),
    Column("provenance_ref", String(128), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "west < east AND south < north AND sample_count >= 0 "
        "AND boundary_effect IN ('INTERIOR','AOI_EDGE')",
        name="eq_spatial_cell_integrity",
    ),
    Index("ix_eq_spatial_cells_run_aoi", "analysis_run_id", "aoi_code"),
)


# ---------------------------------------------------------------------------
# EQ-5 Spatiotemporal Clustering, KDE, and Spatial Statistics Tables
# ---------------------------------------------------------------------------

earthquake_clustering_runs = Table(
    "earthquake_clustering_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("start_time", UTC_COLUMN, nullable=False),
    Column("end_time", UTC_COLUMN, nullable=False),
    Column("provider_cohort", String(64), nullable=False),
    Column("magnitude_threshold", Double, nullable=False),
    Column("mc_status", String(48), nullable=False),
    Column("magnitude_type_group", String(64), nullable=False),
    Column("reconciliation_policy", String(48), nullable=False),
    Column("algorithm", String(24), nullable=False),
    Column("algorithm_version", String(48), nullable=False),
    Column("configuration_payload", JSONB, nullable=False),
    Column("event_count", Integer, nullable=False),
    Column("cluster_count", Integer, nullable=False),
    Column("noise_count", Integer, nullable=False),
    Column("noise_ratio", Double, nullable=False),
    Column("runtime_seconds", Double, nullable=False),
    Column("peak_ram_mib", Double, nullable=False),
    Column("scientific_status", String(32), nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("causal_attribution", String(32), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "algorithm IN ('DBSCAN', 'HDBSCAN', 'ST_DBSCAN') "
        "AND event_count >= 0 AND cluster_count >= 0 AND noise_count >= 0 "
        "AND noise_ratio >= 0.0 AND noise_ratio <= 1.0 "
        "AND runtime_seconds >= 0.0 AND peak_ram_mib >= 0.0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND official_warning = false AND official_early_warning = false "
        "AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false",
        name="eq5_clustering_runs_integrity",
    ),
    Index(
        "ix_eq5_clustering_runs_snapshot_algo",
        "snapshot_label",
        "aoi_code",
        "algorithm",
        "created_at",
    ),
)

earthquake_clusters = Table(
    "earthquake_clusters",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "clustering_run_id",
        Uuid,
        ForeignKey(earthquake_clustering_runs.c.id),
        nullable=False,
    ),
    Column("cluster_label", Integer, nullable=False),
    Column("event_count", Integer, nullable=False),
    Column("core_count", Integer, nullable=False),
    Column("border_count", Integer, nullable=False),
    Column("temporal_start", UTC_COLUMN, nullable=False),
    Column("temporal_end", UTC_COLUMN, nullable=False),
    Column("duration_days", Double, nullable=False),
    Column("centroid_lat", Double, nullable=False),
    Column("centroid_lon", Double, nullable=False),
    Column("centroid_geom", Geometry("POINT", srid=4326), nullable=False),
    Column("spatial_radius_km", Double, nullable=False),
    Column("max_magnitude", Double),
    Column("mean_magnitude", Double),
    Column("mean_membership_strength", Double, nullable=False),
    Column("persistence", Double),
    Column("stability_status", String(24), nullable=False),
    Column("cluster_payload", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    UniqueConstraint(
        "clustering_run_id", "cluster_label", name="uq_eq5_cluster_run_label"
    ),
    CheckConstraint(
        "cluster_label >= 0 AND event_count >= 1 "
        "AND core_count >= 0 AND border_count >= 0 "
        "AND duration_days >= 0.0 AND spatial_radius_km >= 0.0 "
        "AND mean_membership_strength >= 0.0 AND mean_membership_strength <= 1.0",
        name="eq5_clusters_integrity",
    ),
    Index(
        "ix_eq5_clusters_run_temporal",
        "clustering_run_id",
        "temporal_start",
        "temporal_end",
    ),
)

earthquake_cluster_memberships = Table(
    "earthquake_cluster_memberships",
    metadata,
    Column(
        "clustering_run_id",
        Uuid,
        ForeignKey(earthquake_clustering_runs.c.id),
        primary_key=True,
    ),
    Column("event_id", String(128), primary_key=True),
    Column("cluster_id", Uuid, ForeignKey(earthquake_clusters.c.id)),
    Column("cluster_label", Integer, nullable=False),
    Column("is_noise", Boolean, nullable=False),
    Column("point_role", String(16), nullable=False),
    Column("membership_strength", Double, nullable=False),
    Column("core_distance_km", Double),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "point_role IN ('CORE', 'BORDER', 'NOISE') "
        "AND membership_strength >= 0.0 AND membership_strength <= 1.0 "
        "AND ((is_noise = true AND cluster_label = -1 AND cluster_id IS NULL) "
        "OR (is_noise = false AND cluster_label >= 0))",
        name="eq5_memberships_integrity",
    ),
    Index("ix_eq5_memberships_cluster_id", "cluster_id", "event_id"),
)

earthquake_cluster_stability_results = Table(
    "earthquake_cluster_stability_results",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "base_run_id",
        Uuid,
        ForeignKey(earthquake_clustering_runs.c.id),
        nullable=False,
    ),
    Column("algorithm", String(24), nullable=False),
    Column("perturbation_type", String(48), nullable=False),
    Column("perturbation_detail", String(256), nullable=False),
    Column("shared_event_count", Integer, nullable=False),
    Column("adjusted_rand_index", Double, nullable=False),
    Column("adjusted_mutual_info", Double, nullable=False),
    Column("base_cluster_count", Integer, nullable=False),
    Column("perturbed_cluster_count", Integer, nullable=False),
    Column("stability_status", String(24), nullable=False),
    Column("random_seed", Integer, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("causal_attribution", String(32), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "shared_event_count >= 0 AND base_cluster_count >= 0 AND perturbed_cluster_count >= 0 "
        "AND official_warning = false AND official_early_warning = false "
        "AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false",
        name="eq5_stability_integrity",
    ),
    Index("ix_eq5_stability_base_run", "base_run_id", "perturbation_type"),
)

earthquake_density_runs = Table(
    "earthquake_density_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("magnitude_cohort", String(64), nullable=False),
    Column("magnitude_threshold", Double, nullable=False),
    Column("observation_years", Double, nullable=False),
    Column("event_count", Integer, nullable=False),
    Column("kernel_type", String(32), nullable=False),
    Column("bandwidth_km", Double, nullable=False),
    Column("spatial_resolution_deg", Double, nullable=False),
    Column("max_density", Double, nullable=False),
    Column("mean_density", Double, nullable=False),
    Column("density_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("causal_attribution", String(32), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "observation_years > 0.0 AND bandwidth_km > 0.0 AND spatial_resolution_deg > 0.0 "
        "AND event_count >= 0 AND max_density >= 0.0 AND mean_density >= 0.0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND official_warning = false AND official_early_warning = false "
        "AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false",
        name="eq5_density_runs_integrity",
    ),
    Index(
        "ix_eq5_density_runs_snapshot_aoi", "snapshot_label", "aoi_code", "created_at"
    ),
)

earthquake_spatial_statistics_studies = Table(
    "earthquake_spatial_statistics_studies",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("study_type", String(48), nullable=False),
    Column("clustering_run_id", Uuid, ForeignKey(earthquake_clustering_runs.c.id)),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("scientific_status", String(48), nullable=False),
    Column("study_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("causal_attribution", String(32), nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "study_type IN ('MORANS_I', 'NEAREST_NEIGHBOR_FEASIBILITY', 'FAULT_CLUSTER_ASSOCIATION') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND official_warning = false AND official_early_warning = false "
        "AND causal_attribution = 'NOT_ESTABLISHED' AND as_of_eligible = false",
        name="eq5_spatial_studies_integrity",
    ),
    Index(
        "ix_eq5_spatial_studies_type_aoi", "study_type", "snapshot_label", "aoi_code"
    ),
)


# ---------------------------------------------------------------------------
# EQ-6 Aftershock Modelling, Declustering, Evaluation, and Hazard Tables
# ---------------------------------------------------------------------------

earthquake_sequences = Table(
    "earthquake_sequences",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("mainshock_event_id", String(128), nullable=False),
    Column("mainshock_provider", String(32), nullable=False),
    Column("mainshock_origin_time", UTC_COLUMN, nullable=False),
    Column("mainshock_latitude", Double, nullable=False),
    Column("mainshock_longitude", Double, nullable=False),
    Column("mainshock_geom", Geometry("POINT", srid=4326), nullable=False),
    Column("mainshock_magnitude", Double, nullable=False),
    Column("mainshock_magnitude_type", String(32), nullable=False),
    Column("spatial_radius_km", Double, nullable=False),
    Column("temporal_window_days", Double, nullable=False),
    Column("mc_threshold", Double, nullable=False),
    Column("candidate_aftershock_count", Integer, nullable=False),
    Column("eligible_aftershock_count", Integer, nullable=False),
    Column("sequence_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "spatial_radius_km > 0.0 AND temporal_window_days > 0.0 "
        "AND candidate_aftershock_count >= 0 AND eligible_aftershock_count >= 0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq6_sequences_integrity",
    ),
    Index("ix_eq6_sequences_key_snapshot", "sequence_key", "snapshot_label"),
)

earthquake_declustering_runs = Table(
    "earthquake_declustering_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("method", String(48), nullable=False),
    Column("algorithm_version", String(48), nullable=False),
    Column("event_count", Integer, nullable=False),
    Column("background_count", Integer, nullable=False),
    Column("clustered_count", Integer, nullable=False),
    Column("clustered_fraction", Double, nullable=False),
    Column("scientific_status", String(32), nullable=False),
    Column("run_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "method IN ('GARDNER_KNOPOFF_1974', 'ZALIAPIN_BEN_ZION_2013', 'REASENBERG_1985') "
        "AND event_count >= 0 AND background_count >= 0 AND clustered_count >= 0 "
        "AND clustered_fraction >= 0.0 AND clustered_fraction <= 1.0 "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq6_declustering_integrity",
    ),
    Index(
        "ix_eq6_declustering_snapshot_method", "snapshot_label", "method", "created_at"
    ),
)

earthquake_aftershock_model_runs = Table(
    "earthquake_aftershock_model_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("model_type", String(32), nullable=False),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("algorithm_version", String(48), nullable=False),
    Column("scientific_status", String(48), nullable=False),
    Column("model_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "model_type IN ('OMORI_UTSU', 'BATH_LAW', 'POISSON_BASELINE', 'TEMPORAL_ETAS') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq6_model_runs_integrity",
    ),
    Index("ix_eq6_model_runs_type_seq", "model_type", "sequence_key", "snapshot_label"),
)

earthquake_model_evaluations = Table(
    "earthquake_model_evaluations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("algorithm_version", String(48), nullable=False),
    Column("train_event_count", Integer, nullable=False),
    Column("eval_event_count", Integer, nullable=False),
    Column("best_model_by_ll", String(32), nullable=False),
    Column("evaluation_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "train_event_count >= 0 AND eval_event_count >= 0 "
        "AND best_model_by_ll IN ('POISSON', 'OMORI_UTSU', 'TEMPORAL_ETAS', 'INCONCLUSIVE') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq6_evaluations_integrity",
    ),
    Index(
        "ix_eq6_evaluations_seq_snapshot",
        "sequence_key",
        "snapshot_label",
        "created_at",
    ),
)

earthquake_hazard_research_records = Table(
    "earthquake_hazard_research_records",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("record_type", String(32), nullable=False),
    Column("record_key", String(96), nullable=False),
    Column("scientific_status", String(48), nullable=False),
    Column("record_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "record_type IN ('HAZARD_DATASET', 'HAZARD_CURVE_METADATA', 'GROUND_MOTION_SCENARIO') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq6_hazard_records_integrity",
    ),
    Index("ix_eq6_hazard_records_type_key", "record_type", "record_key"),
)

# ---------------------------------------------------------------------------
# EQ-BE2 Advanced Scientific Persistence Tables
# ---------------------------------------------------------------------------

earthquake_temporal_completeness_windows = Table(
    "earthquake_temporal_completeness_windows",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "analysis_run_id",
        Uuid,
        ForeignKey(earthquake_analysis_runs.c.id),
        nullable=False,
    ),
    Column("snapshot_label", String(96), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("magnitude_type_group", String(32), nullable=False),
    Column("window_start", UTC_COLUMN, nullable=False),
    Column("window_end", UTC_COLUMN, nullable=False),
    Column("window_convention", String(48), nullable=False),
    Column("is_overlapping", Boolean, nullable=False),
    Column("estimator", String(32), nullable=False),
    Column("sample_count", Integer, nullable=False),
    Column("estimated_mc", Double),
    Column("uncertainty_mc", Double),
    Column("validity_status", String(48), nullable=False),
    Column("coverage_limitation", Text, nullable=False),
    Column("window_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "window_start < window_end AND sample_count >= 0 "
        "AND estimator IN ('MAXC', 'GFT_90', 'GFT_95', 'MBS') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false",
        name="eq_be2_temporal_mc_integrity",
    ),
    Index(
        "ix_eq_be2_temporal_mc_run_window",
        "analysis_run_id",
        "window_start",
        "window_end",
    ),
    Index(
        "ix_eq_be2_temporal_mc_snapshot",
        "snapshot_label",
        "estimator",
        "window_start",
    ),
)

earthquake_sequence_members = Table(
    "earthquake_sequence_members",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "sequence_id",
        Uuid,
        ForeignKey(earthquake_sequences.c.id),
        nullable=False,
    ),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("canonical_event_id", Uuid, nullable=False),
    Column("mainshock_event_id", String(128), nullable=False),
    Column("origin_time", UTC_COLUMN, nullable=False),
    Column("elapsed_days", Double, nullable=False),
    Column("latitude", Double, nullable=False),
    Column("longitude", Double, nullable=False),
    Column("depth_km", Double),
    Column("depth_fixed", Boolean),
    Column("magnitude", Double),
    Column("magnitude_type", String(32)),
    Column("magnitude_family", String(32), nullable=False),
    Column("distance_from_mainshock_km", Double, nullable=False),
    Column("eligibility_status", String(32), nullable=False),
    Column("exclusion_reason", String(128)),
    Column("source_rights", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "elapsed_days > 0.0 AND distance_from_mainshock_km >= 0.0 "
        "AND latitude BETWEEN -90.0 AND 90.0 AND longitude BETWEEN -180.0 AND 180.0 "
        "AND eligibility_status IN ('ELIGIBLE', 'EXCLUDED_BELOW_MC', 'EXCLUDED_MISSING_MAGNITUDE') "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false",
        name="eq_be2_seq_members_integrity",
    ),
    Index(
        "uq_eq_be2_seq_member_event",
        "sequence_id",
        "canonical_event_id",
        unique=True,
    ),
    Index(
        "ix_eq_be2_seq_members_lookup",
        "sequence_id",
        "eligibility_status",
        "origin_time",
    ),
)

earthquake_observed_aftershock_series = Table(
    "earthquake_observed_aftershock_series",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "sequence_id",
        Uuid,
        ForeignKey(earthquake_sequences.c.id),
        nullable=False,
    ),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("mainshock_origin_time", UTC_COLUMN, nullable=False),
    Column("magnitude_threshold", Double, nullable=False),
    Column("bin_granularity", String(32), nullable=False),
    Column("window_start_days", Double, nullable=False),
    Column("window_end_days", Double, nullable=False),
    Column("total_eligible_events", Integer, nullable=False),
    Column("bins_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "window_start_days >= 0.0 AND window_end_days > window_start_days "
        "AND total_eligible_events >= 0 "
        "AND bin_granularity IN ('DAILY_1D', 'SIX_HOUR_6H', 'THREE_DAY_3D') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false",
        name="eq_be2_obs_series_integrity",
    ),
    Index(
        "uq_eq_be2_obs_series_seq_gran",
        "sequence_id",
        "bin_granularity",
        unique=True,
    ),
)

# ---------------------------------------------------------------------------
# EQ-BE3 ESHM20 Numerical Seismic Hazard Persistence Tables
# ---------------------------------------------------------------------------

earthquake_numerical_hazard_curves = Table(
    "earthquake_numerical_hazard_curves",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("dataset_key", String(64), nullable=False),
    Column("source_model_id", Integer, nullable=False),
    Column("source_revision", String(64), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("location_label", String(64), nullable=False),
    Column("requested_latitude", Double, nullable=False),
    Column("requested_longitude", Double, nullable=False),
    Column("grid_node_latitude", Double, nullable=False),
    Column("grid_node_longitude", Double, nullable=False),
    Column("node_offset_km", Double, nullable=False),
    Column("intensity_measure_type", String(24), nullable=False),
    Column("oscillator_period_s", Double),
    Column("unit", String(16), nullable=False),
    Column("exceedance_quantity", String(64), nullable=False),
    Column("time_horizon_years", Integer, nullable=False),
    Column("reference_site_condition", String(64), nullable=False),
    Column("reference_vs30_m_s", Double, nullable=False),
    Column("aggregation_type", String(32), nullable=False),
    Column("aggregation_level", Double, nullable=False),
    Column("point_count", Integer, nullable=False),
    Column("curve_points", JSONB, nullable=False),
    Column("derived_poisson_points", JSONB, nullable=False),
    Column("poisson_derivation_metadata", JSONB, nullable=False),
    Column("monotonicity_verified", Boolean, nullable=False),
    Column("validation_status", String(32), nullable=False),
    Column("source_url", Text, nullable=False),
    Column("source_license", String(64), nullable=False),
    Column("attribution", Text, nullable=False),
    Column("rights_status", String(48), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("acquired_at", UTC_COLUMN, nullable=False),
    Column("limitations", Text, nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "source_model_id > 0 "
        "AND requested_latitude BETWEEN -90.0 AND 90.0 "
        "AND requested_longitude BETWEEN -180.0 AND 180.0 "
        "AND grid_node_latitude BETWEEN -90.0 AND 90.0 "
        "AND grid_node_longitude BETWEEN -180.0 AND 180.0 "
        "AND node_offset_km >= 0.0 "
        "AND intensity_measure_type IN ('PGA', 'SA_0_2S', 'SA_1_0S') "
        "AND unit = 'g' "
        "AND time_horizon_years > 0 "
        "AND reference_vs30_m_s > 0.0 "
        "AND point_count >= 2 "
        "AND monotonicity_verified = true "
        "AND validation_status = 'VERIFIED_MONOTONIC' "
        "AND source_sha256 ~ '^[0-9a-f]{64}$' "
        "AND content_sha256 ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq_be3_num_curves_integrity",
    ),
    Index(
        "uq_eq_be3_num_curve_identity",
        "dataset_key",
        "location_label",
        "grid_node_latitude",
        "grid_node_longitude",
        "intensity_measure_type",
        "aggregation_type",
        "aggregation_level",
        unique=True,
    ),
    Index(
        "ix_eq_be3_num_curve_lookup",
        "aoi_code",
        "intensity_measure_type",
        "aggregation_type",
    ),
)

earthquake_numerical_hazard_rasters = Table(
    "earthquake_numerical_hazard_rasters",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("dataset_key", String(64), nullable=False),
    Column("source_model_id", Integer, nullable=False),
    Column("source_revision", String(64), nullable=False),
    Column("aoi_code", String(64), nullable=False),
    Column("product_key", String(96), nullable=False),
    Column("intensity_measure_type", String(24), nullable=False),
    Column("oscillator_period_s", Double),
    Column("unit", String(16), nullable=False),
    Column("return_period_years_nominal", Integer, nullable=False),
    Column("return_period_years_exact", Double, nullable=False),
    Column("annual_exceedance_probability", Double, nullable=False),
    Column("exceedance_probability_50yr", Double, nullable=False),
    Column("reference_site_condition", String(64), nullable=False),
    Column("reference_vs30_m_s", Double, nullable=False),
    Column("aggregation_type", String(32), nullable=False),
    Column("aggregation_level", Double, nullable=False),
    Column("crs", String(32), nullable=False),
    Column("native_resolution_deg", Double, nullable=False),
    Column("width", Integer, nullable=False),
    Column("height", Integer, nullable=False),
    Column("nodata_value", Double, nullable=False),
    Column("valid_cell_count", Integer, nullable=False),
    Column("total_cell_count", Integer, nullable=False),
    Column("min_value", Double, nullable=False),
    Column("max_value", Double, nullable=False),
    Column("mean_value", Double, nullable=False),
    Column("bounds_wgs84", JSONB, nullable=False),
    Column("legend_metadata", JSONB, nullable=False),
    Column("object_ref", String(256), nullable=False),
    Column("raw_sha256", String(64), nullable=False),
    Column("cog_sha256", String(64), nullable=False),
    Column("file_size_bytes", Integer, nullable=False),
    Column("is_cog", Boolean, nullable=False),
    Column("cog_valid", Boolean, nullable=False),
    Column("resampling_method", String(64), nullable=False),
    Column("source_url", Text, nullable=False),
    Column("source_license", String(64), nullable=False),
    Column("attribution", Text, nullable=False),
    Column("rights_status", String(48), nullable=False),
    Column("availability_status", String(32), nullable=False),
    Column("acquired_at", UTC_COLUMN, nullable=False),
    Column("limitations", Text, nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "source_model_id > 0 "
        "AND intensity_measure_type IN ('PGA', 'SA_0_2S', 'SA_1_0S') "
        "AND unit = 'g' "
        "AND return_period_years_nominal > 0 "
        "AND return_period_years_exact > 0.0 "
        "AND annual_exceedance_probability > 0.0 AND annual_exceedance_probability <= 1.0 "
        "AND exceedance_probability_50yr > 0.0 AND exceedance_probability_50yr <= 1.0 "
        "AND reference_vs30_m_s > 0.0 "
        "AND native_resolution_deg > 0.0 "
        "AND width > 0 AND height > 0 "
        "AND valid_cell_count > 0 AND total_cell_count >= valid_cell_count "
        "AND min_value >= 0.0 AND max_value >= min_value "
        "AND file_size_bytes > 0 "
        "AND raw_sha256 ~ '^[0-9a-f]{64}$' "
        "AND cog_sha256 ~ '^[0-9a-f]{64}$' "
        "AND availability_status IN ('VERIFIED_AVAILABLE', 'NOT_AVAILABLE', 'METADATA_ONLY', 'BLOCKED', 'LICENSE_RESTRICTED') "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq_be3_num_rasters_integrity",
    ),
    Index(
        "uq_eq_be3_num_raster_product",
        "dataset_key",
        "product_key",
        unique=True,
    ),
    Index(
        "ix_eq_be3_num_raster_lookup",
        "aoi_code",
        "intensity_measure_type",
        "return_period_years_nominal",
    ),
)

# ---------------------------------------------------------------------------
# EQ-BE4 Advanced Aftershock Uncertainty, STAI & Sensitivity Studies Table
# ---------------------------------------------------------------------------

earthquake_aftershock_uncertainty_studies = Table(
    "earthquake_aftershock_uncertainty_studies",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("study_type", String(48), nullable=False),
    Column(
        "sequence_id",
        Uuid,
        ForeignKey(earthquake_sequences.c.id),
        nullable=False,
    ),
    Column("sequence_key", String(96), nullable=False),
    Column("snapshot_label", String(96), nullable=False),
    Column("method_version", String(64), nullable=False),
    Column("random_seed", Integer),
    Column("validity_status", String(48), nullable=False),
    Column("parameters", JSONB, nullable=False),
    Column("result_payload", JSONB, nullable=False),
    Column("input_checksum", String(64), nullable=False),
    Column("output_checksum", String(64), nullable=False),
    Column("source_rights", String(96), nullable=False),
    Column("research_only", Boolean, nullable=False),
    Column("official_warning", Boolean, nullable=False),
    Column("official_early_warning", Boolean, nullable=False),
    Column("as_of_eligible", Boolean, nullable=False),
    Column("deterministic_earthquake_prediction", Boolean, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint(
        "study_type IN ('STAI_DIAGNOSTIC', 'OMORI_JOINT_UNCERTAINTY', 'AFTERSHOCK_SENSITIVITY_GRID') "
        "AND input_checksum ~ '^[0-9a-f]{64}$' "
        "AND output_checksum ~ '^[0-9a-f]{64}$' "
        "AND research_only = true AND official_warning = false "
        "AND official_early_warning = false AND as_of_eligible = false "
        "AND deterministic_earthquake_prediction = false",
        name="eq_be4_aftershock_studies_integrity",
    ),
    Index(
        "uq_eq_be4_aftershock_study_identity",
        "sequence_id",
        "study_type",
        "method_version",
        unique=True,
    ),
    Index(
        "ix_eq_be4_aftershock_study_lookup",
        "study_type",
        "snapshot_label",
        "sequence_key",
    ),
)
