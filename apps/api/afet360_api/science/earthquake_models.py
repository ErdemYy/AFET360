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
