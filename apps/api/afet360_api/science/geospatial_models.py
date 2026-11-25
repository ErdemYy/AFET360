from sqlalchemy import (
    CheckConstraint,
    Column,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Table,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from geoalchemy2 import Geometry

from .models import Base, UTC_COLUMN, geography_bounds

metadata = Base.metadata

reference_boundaries = Table(
    "reference_boundaries",
    metadata,
    Column("revision_id", Uuid, ForeignKey("source_revisions.id"), primary_key=True),
    Column(
        "geometry",
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=False,
    ),
    Column("details", JSONB, nullable=False),
    CheckConstraint(geography_bounds("geometry"), name="geometry"),
)

aoi_manifests = Table(
    "aoi_manifests",
    metadata,
    Column("region_id", Uuid, ForeignKey("spatial_regions.id"), primary_key=True),
    Column(
        "boundary_revision_id",
        Uuid,
        ForeignKey(reference_boundaries.c.revision_id),
        nullable=False,
    ),
    Column("provenance_id", Uuid, nullable=False),
    Column("details", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["provenance_id", "boundary_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_aoi_provenance",
    ),
)

grid_manifests = Table(
    "grid_manifests",
    metadata,
    Column("grid_id", Uuid, ForeignKey("grid_definitions.id"), primary_key=True),
    Column("parent_grid_id", Uuid, ForeignKey("grid_manifests.grid_id")),
    Column("details", JSONB, nullable=False),
    Column("checksum", String(64), nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    CheckConstraint("checksum ~ '^[0-9a-f]{64}$'", name="checksum"),
)

grid_cell_metrics = Table(
    "grid_cell_metrics",
    metadata,
    Column("cell_id", Uuid, ForeignKey("spatial_cells.id"), primary_key=True),
    Column("parent_cell_id", Uuid, ForeignKey("grid_cell_metrics.cell_id")),
    Column(
        "clipped",
        Geometry("MULTIPOLYGON", srid=32635, spatial_index=False),
        nullable=False,
    ),
    Column("clipped_area_m2", Double, nullable=False),
    Column("fraction", Double, nullable=False),
    CheckConstraint(
        "NOT ST_IsEmpty(clipped) AND ST_IsValid(clipped) AND clipped_area_m2 > 0 "
        "AND fraction > 0 AND fraction <= 1",
        name="metrics",
    ),
)

spatial_associations = Table(
    "spatial_associations",
    metadata,
    Column("grid_id", Uuid, ForeignKey(grid_manifests.c.grid_id), primary_key=True),
    Column("record_type", String(20), primary_key=True),
    Column("record_id", Uuid, primary_key=True),
    Column("algorithm_version", Integer, primary_key=True),
    Column("source_revision_id", Uuid, nullable=False),
    Column("provenance_id", Uuid, nullable=False),
    Column("cell_id", Uuid, ForeignKey(grid_cell_metrics.c.cell_id)),
    Column("provider", String(16), nullable=False),
    Column("mode", String(10), nullable=False),
    Column("status", String(18), nullable=False),
    Column("coordinate_evidence", String(18), nullable=False),
    Column(
        "location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False
    ),
    Column("requested_location", Geometry("POINT", srid=4326, spatial_index=False)),
    Column("distance_m", Double),
    Column("valid_from", UTC_COLUMN, nullable=False),
    Column("valid_to", UTC_COLUMN, nullable=False),
    Column("details", JSONB, nullable=False),
    Column("computed_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_association_provenance",
    ),
    CheckConstraint(
        "((status='ASSIGNED') = (cell_id IS NOT NULL)) "
        "AND status IN ('ASSIGNED','OUTSIDE_AOI','BOUNDARY_TIE') "
        "AND mode IN ('LIVE','HISTORICAL') AND algorithm_version > 0 AND valid_to >= valid_from",
        name="state",
    ),
    CheckConstraint(
        "(record_type IN ('WEATHER','WEATHER_ARCHIVE') AND provider='open_meteo' "
        "AND coordinate_evidence='PROVIDER_RETURNED' AND requested_location IS NOT NULL "
        "AND distance_m IS NOT NULL AND distance_m >= 0 AND distance_m < 'Infinity'::float8) OR "
        "(requested_location IS NULL AND distance_m IS NULL AND coordinate_evidence='ORIGINAL_POINT' "
        "AND ((record_type='FIRMS' AND provider='nasa_firms') OR "
        "(record_type='EARTHQUAKE' AND provider='usgs')))",
        name="source_semantics",
    ),
    CheckConstraint(geography_bounds("location"), name="location"),
    CheckConstraint(
        "requested_location IS NULL OR ("
        + geography_bounds("requested_location")
        + ")",
        name="requested_location",
    ),
    ForeignKeyConstraint(
        ["grid_id", "cell_id"],
        ["spatial_cells.grid_id", "spatial_cells.id"],
        name="fk_association_grid_cell",
    ),
)
Index(
    "ix_spatial_association_location",
    spatial_associations.c.location,
    postgresql_using="gist",
)
Index(
    "ix_spatial_association_cell",
    spatial_associations.c.cell_id,
    spatial_associations.c.record_type,
)
Index(
    "ix_spatial_association_query",
    spatial_associations.c.grid_id,
    spatial_associations.c.provider,
    spatial_associations.c.mode,
    spatial_associations.c.valid_from,
)

GEOSPATIAL_TABLES = (
    reference_boundaries,
    aoi_manifests,
    grid_manifests,
    grid_cell_metrics,
    spatial_associations,
)
