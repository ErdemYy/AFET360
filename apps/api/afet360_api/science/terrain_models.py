from sqlalchemy import (
    BigInteger,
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

from .geospatial_models import grid_cell_metrics, grid_manifests
from .models import Base, UTC_COLUMN

metadata = Base.metadata

raster_datasets = Table(
    "raster_datasets",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "source_dataset_id",
        Uuid,
        ForeignKey("source_datasets.id"),
        nullable=False,
    ),
    Column(
        "source_revision_id",
        Uuid,
        ForeignKey("source_revisions.id"),
        nullable=False,
    ),
    Column("provenance_id", Uuid, nullable=False),
    Column("provider", String(32), nullable=False),
    Column("product_id", String(64), nullable=False),
    Column("product_version", String(48), nullable=False),
    Column("surface_type", String(16), nullable=False),
    Column("horizontal_crs", String(32), nullable=False),
    Column("vertical_datum", String(32), nullable=False),
    Column("vertical_crs", String(32), nullable=False),
    Column("nominal_resolution_m", Double, nullable=False),
    Column("elevation_unit", String(16), nullable=False),
    Column("acquisition_period", String(32), nullable=False),
    Column("license_ref", String(256), nullable=False),
    Column("attribution", Text, nullable=False),
    Column("details", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_raster_dataset_provenance",
    ),
    UniqueConstraint(
        "provider",
        "product_id",
        "product_version",
        name="uq_raster_dataset_identity",
    ),
    CheckConstraint(
        "surface_type IN ('DSM','DTM') AND nominal_resolution_m > 0",
        name="semantics",
    ),
)

raster_assets = Table(
    "raster_assets",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "raster_dataset_id",
        Uuid,
        ForeignKey(raster_datasets.c.id),
        nullable=False,
    ),
    Column(
        "region_id",
        Uuid,
        ForeignKey("spatial_regions.id"),
        nullable=False,
    ),
    Column(
        "source_revision_id",
        Uuid,
        ForeignKey("source_revisions.id"),
        nullable=False,
    ),
    Column("provenance_id", Uuid, nullable=False),
    Column("asset_role", String(24), nullable=False),
    Column("object_ref", String(256), nullable=False),
    Column("file_sha256", String(64), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("file_size_bytes", BigInteger, nullable=False),
    Column("driver", String(32), nullable=False),
    Column("is_cog", Boolean, nullable=False),
    Column("cog_valid", Boolean, nullable=False),
    Column("horizontal_crs", String(32), nullable=False),
    Column("vertical_datum", String(32), nullable=False),
    Column("width", Integer, nullable=False),
    Column("height", Integer, nullable=False),
    Column("band_count", Integer, nullable=False),
    Column("dtype", String(16), nullable=False),
    Column("pixel_size_x", Double, nullable=False),
    Column("pixel_size_y", Double, nullable=False),
    Column("nodata", Double),
    Column("unit", String(24), nullable=False),
    Column("bounds_wgs84", JSONB, nullable=False),
    Column("transform", JSONB, nullable=False),
    Column("algorithm", String(64), nullable=False),
    Column("algorithm_version", String(32), nullable=False),
    Column("resampling", String(32), nullable=False),
    Column("valid_pixel_count", BigInteger, nullable=False),
    Column("total_pixel_count", BigInteger, nullable=False),
    Column("valid_pixel_fraction", Double, nullable=False),
    Column("quality_status", String(24), nullable=False),
    Column("manifest", JSONB, nullable=False),
    Column("created_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_raster_asset_provenance",
    ),
    UniqueConstraint(
        "raster_dataset_id",
        "region_id",
        "asset_role",
        "algorithm_version",
        "object_ref",
        name="uq_raster_asset_identity",
    ),
    CheckConstraint(
        "asset_role IN ('RAW_TILE','MOSAIC','ELEVATION','SLOPE','ASPECT','HILLSHADE') "
        "AND quality_status IN ('READY','DEGRADED','INVALID') "
        "AND file_sha256 ~ '^[0-9a-f]{64}$' "
        "AND content_sha256 ~ '^[0-9a-f]{64}$' "
        "AND file_size_bytes > 0 AND width > 0 AND height > 0 AND band_count > 0 "
        "AND pixel_size_x > 0 AND pixel_size_y > 0 "
        "AND valid_pixel_count >= 0 AND total_pixel_count > 0 "
        "AND valid_pixel_count <= total_pixel_count "
        "AND valid_pixel_fraction >= 0 AND valid_pixel_fraction <= 1 "
        "AND object_ref ~ '^[a-zA-Z0-9][a-zA-Z0-9._/-]*$' "
        "AND position('..' in object_ref) = 0",
        name="integrity",
    ),
    Index("ix_raster_assets_dataset_role", "raster_dataset_id", "asset_role"),
)

grid_terrain_summaries = Table(
    "grid_terrain_summaries",
    metadata,
    Column("grid_id", Uuid, ForeignKey(grid_manifests.c.grid_id), primary_key=True),
    Column("cell_id", Uuid, ForeignKey(grid_cell_metrics.c.cell_id), primary_key=True),
    Column(
        "raster_dataset_id",
        Uuid,
        ForeignKey(raster_datasets.c.id),
        primary_key=True,
    ),
    Column("algorithm_version", String(32), primary_key=True),
    Column("elevation_asset_id", Uuid, ForeignKey(raster_assets.c.id), nullable=False),
    Column("slope_asset_id", Uuid, ForeignKey(raster_assets.c.id), nullable=False),
    Column("aspect_asset_id", Uuid, ForeignKey(raster_assets.c.id), nullable=False),
    Column("source_revision_id", Uuid, nullable=False),
    Column("provenance_id", Uuid, nullable=False),
    Column("expected_pixel_count", Integer, nullable=False),
    Column("valid_elevation_pixels", Integer, nullable=False),
    Column("nodata_elevation_pixels", Integer, nullable=False),
    Column("valid_elevation_fraction", Double, nullable=False),
    Column("valid_slope_pixels", Integer, nullable=False),
    Column("valid_slope_fraction", Double, nullable=False),
    Column("valid_aspect_pixels", Integer, nullable=False),
    Column("flat_pixel_count", Integer, nullable=False),
    Column("undefined_aspect_pixels", Integer, nullable=False),
    Column("valid_aspect_fraction", Double, nullable=False),
    Column("elev_min_m", Double),
    Column("elev_max_m", Double),
    Column("elev_mean_m", Double),
    Column("elev_median_m", Double),
    Column("elev_std_m", Double),
    Column("elev_range_m", Double),
    Column("elev_p10_m", Double),
    Column("elev_p90_m", Double),
    Column("slope_min_deg", Double),
    Column("slope_max_deg", Double),
    Column("slope_mean_deg", Double),
    Column("slope_median_deg", Double),
    Column("slope_std_deg", Double),
    Column("slope_p90_deg", Double),
    Column("flat_pixel_fraction", Double),
    Column("aspect_circular_mean_deg", Double),
    Column("aspect_mean_resultant_length", Double),
    Column("aspect_mean_sin", Double),
    Column("aspect_mean_cos", Double),
    Column("aspect_dominant_sector", String(8)),
    Column("quality_status", String(24), nullable=False),
    Column("inclusion_policy", String(32), nullable=False),
    Column("details", JSONB, nullable=False),
    Column("computed_at", UTC_COLUMN, nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["grid_id", "cell_id"],
        ["spatial_cells.grid_id", "spatial_cells.id"],
        name="fk_terrain_summary_grid_cell",
    ),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"],
        ["provenance_records.id", "provenance_records.source_revision_id"],
        name="fk_terrain_summary_provenance",
    ),
    CheckConstraint(
        "quality_status IN ('AVAILABLE','PARTIAL','NO_VALID_PIXELS') "
        "AND expected_pixel_count >= 0 "
        "AND valid_elevation_pixels >= 0 AND nodata_elevation_pixels >= 0 "
        "AND valid_elevation_fraction >= 0 AND valid_elevation_fraction <= 1 "
        "AND valid_slope_pixels >= 0 "
        "AND valid_slope_fraction >= 0 AND valid_slope_fraction <= 1 "
        "AND valid_aspect_pixels >= 0 AND flat_pixel_count >= 0 "
        "AND undefined_aspect_pixels >= 0 "
        "AND valid_aspect_fraction >= 0 AND valid_aspect_fraction <= 1 "
        "AND (elev_std_m IS NULL OR elev_std_m >= 0) "
        "AND (elev_range_m IS NULL OR elev_range_m >= 0) "
        "AND (slope_min_deg IS NULL OR (slope_min_deg >= 0 AND slope_min_deg <= 90)) "
        "AND (slope_max_deg IS NULL OR (slope_max_deg >= 0 AND slope_max_deg <= 90)) "
        "AND (slope_mean_deg IS NULL OR (slope_mean_deg >= 0 AND slope_mean_deg <= 90)) "
        "AND (slope_median_deg IS NULL OR (slope_median_deg >= 0 AND slope_median_deg <= 90)) "
        "AND (slope_std_deg IS NULL OR slope_std_deg >= 0) "
        "AND (slope_p90_deg IS NULL OR (slope_p90_deg >= 0 AND slope_p90_deg <= 90)) "
        "AND (flat_pixel_fraction IS NULL OR (flat_pixel_fraction >= 0 AND flat_pixel_fraction <= 1)) "
        "AND (aspect_circular_mean_deg IS NULL OR (aspect_circular_mean_deg >= 0 AND aspect_circular_mean_deg < 360)) "
        "AND (aspect_mean_resultant_length IS NULL OR (aspect_mean_resultant_length >= 0 AND aspect_mean_resultant_length <= 1)) "
        "AND (aspect_mean_sin IS NULL OR (aspect_mean_sin >= -1 AND aspect_mean_sin <= 1)) "
        "AND (aspect_mean_cos IS NULL OR (aspect_mean_cos >= -1 AND aspect_mean_cos <= 1)) "
        "AND (aspect_dominant_sector IS NULL OR aspect_dominant_sector IN ('N','NE','E','SE','S','SW','W','NW'))",
        name="stats",
    ),
    Index("ix_grid_terrain_summaries_grid_quality", "grid_id", "quality_status"),
    Index("ix_grid_terrain_summaries_cell", "cell_id"),
)
