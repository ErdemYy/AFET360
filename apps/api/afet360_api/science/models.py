from datetime import datetime
from typing import Any, Final
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.elements import WKBElement
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Double,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import Uuid

from .common import DataAvailability, DataOrigin, HazardType, VerificationStatus
from .observations import CoverageStatus, ObservationLabel
from .research import CalibrationStatus, EvaluationMode, PredictionStatus, ScoreKind
from .sources import AvailabilityEvidence

SCHEMA: Final = "science"
UTC_COLUMN = DateTime(timezone=True)


class Base(DeclarativeBase):
    metadata = MetaData(
        schema=SCHEMA,
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        },
    )


class Identified:
    id: Mapped[UUID] = mapped_column(primary_key=True)


class ValidWindow:
    valid_from: Mapped[datetime] = mapped_column(UTC_COLUMN)
    valid_to: Mapped[datetime] = mapped_column(UTC_COLUMN)


def geography_bounds(column: str) -> str:
    return (
        f"NOT ST_IsEmpty({column}) AND ST_IsValid({column}) AND ST_NPoints({column}) <= 20000 "
        f"AND ST_XMin({column}) >= -180 AND ST_XMax({column}) <= 180 "
        f"AND ST_YMin({column}) >= -90 AND ST_YMax({column}) <= 90"
    )


class SourceRow(Identified, Base):
    __tablename__ = "data_sources"
    key: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    provider: Mapped[str]
    documentation_url: Mapped[str]
    retrieval_method: Mapped[str]
    status: Mapped[DataAvailability] = mapped_column(
        Enum(DataAvailability, native_enum=False, create_constraint=True, validate_strings=True)
    )
    verification: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)


class SourceDatasetRow(Identified, Base):
    __tablename__ = "source_datasets"
    __table_args__ = (
        UniqueConstraint("source_id", "identifier", "version", name="uq_dataset_source_version"),
        CheckConstraint(
            "((native_spatial_resolution IS NULL AND spatial_unit IS NULL) OR "
            "(native_spatial_resolution > 0 AND native_spatial_resolution < 'Infinity'::float8 "
            "AND spatial_unit IS NOT NULL AND native_spatial_resolution IS NOT NULL))"
            " AND (native_temporal_seconds IS NULL OR native_temporal_seconds > 0)",
            name="resolution",
        ),
    )
    source_id: Mapped[UUID] = mapped_column(ForeignKey("data_sources.id"))
    identifier: Mapped[str]
    version: Mapped[str]
    product_type: Mapped[str]
    license_ref: Mapped[str | None]
    attribution: Mapped[str | None]
    native_spatial_resolution: Mapped[float | None] = mapped_column(Double)
    spatial_unit: Mapped[str | None]
    native_temporal_seconds: Mapped[int | None]


class RevisionRow(Identified, Base):
    __tablename__ = "source_revisions"
    __table_args__ = (
        UniqueConstraint("dataset_id", "external_id", "revision", name="uq_source_natural_revision"),
        UniqueConstraint("id", "origin", name="uq_revision_origin"),
        CheckConstraint("revision >= 1 AND checksum ~ '^[0-9a-f]{64}$'", name="revision_digest"),
        CheckConstraint(
            "evidence NOT IN ('VERIFIED_SOURCE_METADATA','VERIFIED_ARCHIVE_METADATA') OR "
            "(available_at IS NOT NULL AND evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0)",
            name="verified_availability_proof",
        ),
        Index("ix_revision_asof", "dataset_id", "external_id", "available_at"),
    )
    dataset_id: Mapped[UUID] = mapped_column(ForeignKey("source_datasets.id"))
    external_id: Mapped[str]
    revision: Mapped[int]
    origin: Mapped[DataOrigin] = mapped_column(
        Enum(DataOrigin, native_enum=False, create_constraint=True, validate_strings=True)
    )
    checksum: Mapped[str]
    artifact_ref: Mapped[str | None]
    published_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    available_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    ingested_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    availability: Mapped[DataAvailability] = mapped_column(
        Enum(DataAvailability, native_enum=False, create_constraint=True, validate_strings=True)
    )
    evidence: Mapped[AvailabilityEvidence] = mapped_column(
        Enum(AvailabilityEvidence, native_enum=False, create_constraint=True, validate_strings=True)
    )
    evidence_ref: Mapped[str | None]


class ProvenanceRow(Identified, Base):
    __tablename__ = "provenance_records"
    __table_args__ = (
        UniqueConstraint("id", "source_revision_id", name="uq_provenance_revision"),
        CheckConstraint(
            "config_hash ~ '^[0-9a-f]{64}$' AND input_checksum ~ '^[0-9a-f]{64}$' "
            "AND cardinality(parent_ids) <= 32",
            name="provenance_manifest",
        ),
        Index("ix_provenance_source_revision", "source_revision_id"),
    )
    source_revision_id: Mapped[UUID] = mapped_column(ForeignKey("source_revisions.id"))
    processing_step: Mapped[str]
    software_version: Mapped[str]
    config_hash: Mapped[str]
    input_checksum: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(UTC_COLUMN)
    parent_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))


class RegionRow(Identified, Base):
    __tablename__ = "spatial_regions"
    __table_args__ = (
        UniqueConstraint("key", "version", name="uq_region_version"),
        CheckConstraint(geography_bounds("geometry"), name="geometry"),
        Index("ix_region_geometry", "geometry", postgresql_using="gist"),
    )
    key: Mapped[str]
    version: Mapped[str]
    name: Mapped[str]
    boundary_revision_id: Mapped[UUID] = mapped_column(ForeignKey("source_revisions.id"))
    geometry: Mapped[WKBElement] = mapped_column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=False))


class GridRow(Identified, Base):
    __tablename__ = "grid_definitions"
    __table_args__ = (
        UniqueConstraint("region_id", "version", "cell_size_m", name="uq_region_grid_version_size"),
        CheckConstraint("projected_srid = 32635 AND cell_size_m IN (5000,10000)", name="grid_resolution"),
        CheckConstraint(
            "origin_x_m > '-Infinity'::float8 AND origin_x_m < 'Infinity'::float8 AND "
            "origin_y_m > '-Infinity'::float8 AND origin_y_m < 'Infinity'::float8",
            name="grid_finite_origin",
        ),
        CheckConstraint(
            "clipping IN ('FULL_CELL','CLIP_TO_REGION') AND algorithm = 'PROJECTED_SQUARE_V1'",
            name="grid_policy",
        ),
    )
    region_id: Mapped[UUID] = mapped_column(ForeignKey("spatial_regions.id"))
    version: Mapped[str]
    projected_srid: Mapped[int]
    cell_size_m: Mapped[int]
    origin_x_m: Mapped[float] = mapped_column(Double)
    origin_y_m: Mapped[float] = mapped_column(Double)
    clipping: Mapped[str]
    algorithm: Mapped[str]


class CellRow(Identified, Base):
    __tablename__ = "spatial_cells"
    __table_args__ = (
        UniqueConstraint("grid_id", "row", "column", name="uq_cell_coordinates"),
        UniqueConstraint("grid_id", "id", name="uq_cell_grid_id"),
        CheckConstraint(geography_bounds("geometry"), name="geometry"),
        Index("ix_cell_geometry", "geometry", postgresql_using="gist"),
    )
    grid_id: Mapped[UUID] = mapped_column(ForeignKey("grid_definitions.id"))
    row: Mapped[int]
    column: Mapped[int]
    geometry: Mapped[WKBElement] = mapped_column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=False))


class ObservationRow(Identified, Base):
    __tablename__ = "observations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["source_revision_id", "origin"], ["source_revisions.id", "source_revisions.origin"],
            name="fk_observation_revision_origin",
        ),
        ForeignKeyConstraint(
            ["provenance_id", "source_revision_id"],
            ["provenance_records.id", "provenance_records.source_revision_id"],
            name="fk_observation_provenance_revision",
        ),
        UniqueConstraint("source_revision_id", "external_id", name="uq_observation_external"),
        CheckConstraint("origin IN ('OBSERVED','SYNTHETIC')", name="observation_origin"),
        CheckConstraint(
            "(kind = 'ACTIVE_FIRE' AND fire IS NOT NULL AND jsonb_typeof(fire) = 'object') "
            "OR (kind = 'GENERIC' AND fire IS NULL)", name="fire_metadata",
        ),
        CheckConstraint(geography_bounds("location"), name="location"),
        Index("ix_observation_time", "observed_at"),
        Index("ix_observation_location", "location", postgresql_using="gist"),
    )
    source_revision_id: Mapped[UUID]
    origin: Mapped[DataOrigin] = mapped_column(
        Enum(DataOrigin, native_enum=False, create_constraint=True, validate_strings=True)
    )
    provenance_id: Mapped[UUID]
    external_id: Mapped[str]
    observed_at: Mapped[datetime] = mapped_column(UTC_COLUMN)
    kind: Mapped[str]
    location: Mapped[WKBElement] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False))
    quality: Mapped[dict[str, Any]] = mapped_column(JSONB)
    fire: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))


class EventRow(Identified, Base):
    __tablename__ = "hazard_events"
    __table_args__ = (
        CheckConstraint("footprint IS NULL OR (" + geography_bounds("footprint") + ")", name="footprint"),
        Index("ix_event_occurrence", "hazard_type", "occurred_at"),
    )
    hazard_type: Mapped[HazardType] = mapped_column(
        Enum(HazardType, native_enum=False, create_constraint=True, validate_strings=True)
    )
    source_revision_id: Mapped[UUID] = mapped_column(ForeignKey("source_revisions.id"))
    verification: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    observation_id: Mapped[UUID | None] = mapped_column(ForeignKey("observations.id"))
    occurred_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    first_observed_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    footprint: Mapped[WKBElement | None] = mapped_column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=False), nullable=True)


class CoverageRow(Identified, ValidWindow, Base):
    __tablename__ = "observation_coverage"
    __table_args__ = (
        ForeignKeyConstraint(
            ["provenance_id", "source_revision_id"],
            ["provenance_records.id", "provenance_records.source_revision_id"],
            name="fk_coverage_provenance_revision",
        ),
        CheckConstraint("valid_from < valid_to", name="ordered_window"),
        CheckConstraint(
            "(valid_fraction IS NULL OR valid_fraction BETWEEN 0 AND 1) AND "
            "(cloud_fraction IS NULL OR cloud_fraction BETWEEN 0 AND 1) AND "
            "(detection_count IS NULL OR detection_count >= 0)",
            name="coverage_values",
        ),
        CheckConstraint(
            "(status NOT IN ('UNKNOWN','NO_OPPORTUNITY') OR "
            "(valid_fraction IS NULL AND detection_count IS NULL)) AND "
            "(status <> 'SUFFICIENT' OR (evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0)) AND "
            "(label <> 'OBSERVED_NEGATIVE' OR (status = 'SUFFICIENT' AND valid_fraction > 0 AND "
            "valid_fraction IS NOT NULL AND detection_count = 0 AND detection_count IS NOT NULL)) AND "
            "(label <> 'POSITIVE' OR (evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0 "
            "AND detection_count > 0 AND detection_count IS NOT NULL)) AND "
            "(label <> 'EXCLUDED_NON_WILDFIRE_SOURCE' OR "
            "(evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0))",
            name="coverage_label",
        ),
        CheckConstraint("geometry IS NULL OR (" + geography_bounds("geometry") + ")", name="geometry"),
        Index("ix_coverage_cell_time", "spatial_cell_id", "valid_from"),
    )
    source_revision_id: Mapped[UUID]
    provenance_id: Mapped[UUID]
    spatial_cell_id: Mapped[UUID] = mapped_column(ForeignKey("spatial_cells.id"))
    status: Mapped[CoverageStatus] = mapped_column(
        Enum(CoverageStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    label: Mapped[ObservationLabel] = mapped_column(
        Enum(ObservationLabel, native_enum=False, create_constraint=True, validate_strings=True)
    )
    labeling_protocol_version: Mapped[str]
    evidence_ref: Mapped[str | None]
    valid_fraction: Mapped[float | None] = mapped_column(Double)
    cloud_fraction: Mapped[float | None] = mapped_column(Double)
    detection_count: Mapped[int | None]
    satellite: Mapped[str | None]
    sensor: Mapped[str | None]
    geometry: Mapped[WKBElement | None] = mapped_column(Geometry("MULTIPOLYGON", srid=4326, spatial_index=False), nullable=True)


class ForecastRunRow(Identified, ValidWindow, Base):
    __tablename__ = "forecast_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["source_revision_id", "origin"], ["source_revisions.id", "source_revisions.origin"],
            name="fk_forecast_revision_origin",
        ),
        UniqueConstraint("source_revision_id", "model", "forecast_initialized_at", name="uq_forecast_run"),
        UniqueConstraint("id", "source_revision_id", name="uq_forecast_id_revision"),
        CheckConstraint(
            "origin IN ('FORECAST','REANALYSIS','SYNTHETIC') AND valid_from < valid_to AND "
            "(forecast_issued_at IS NULL OR forecast_issued_at >= forecast_initialized_at)",
            name="forecast_times_origin",
        ),
        CheckConstraint(
            "forecast_initialized_at IS NOT NULL OR "
            "(provider = 'open_meteo' AND origin = 'FORECAST' AND forecast_issued_at IS NULL)",
            name="unknown_run_time",
        ),
        CheckConstraint(
            "spatial_resolution > 0 AND spatial_resolution < 'Infinity'::float8 AND "
            "temporal_resolution_seconds > 0", name="resolution",
        ),
        Index("ix_forecast_model_init", "model", "forecast_initialized_at"),
    )
    source_revision_id: Mapped[UUID]
    origin: Mapped[DataOrigin] = mapped_column(
        Enum(DataOrigin, native_enum=False, create_constraint=True, validate_strings=True)
    )
    provider: Mapped[str]
    model: Mapped[str]
    forecast_initialized_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    forecast_issued_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    spatial_resolution: Mapped[float] = mapped_column(Double)
    spatial_unit: Mapped[str]
    temporal_resolution_seconds: Mapped[int]


class WeatherRow(Identified, ValidWindow, Base):
    __tablename__ = "weather_forecasts"
    __table_args__ = (
        CheckConstraint("valid_from < valid_to", name="ordered_window"),
        CheckConstraint("(location IS NULL) <> (spatial_cell_id IS NULL)", name="one_support"),
        CheckConstraint("location IS NULL OR (" + geography_bounds("location") + ")", name="location"),
        CheckConstraint("value > '-Infinity'::float8 AND value < 'Infinity'::float8", name="finite_value"),
        Index("ix_weather_run_variable_time", "forecast_run_id", "variable", "valid_from"),
    )
    forecast_run_id: Mapped[UUID] = mapped_column(ForeignKey("forecast_runs.id"))
    variable: Mapped[str]
    unit: Mapped[str]
    spatial_cell_id: Mapped[UUID | None] = mapped_column(ForeignKey("spatial_cells.id"))
    location: Mapped[WKBElement | None] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=True)
    value: Mapped[float] = mapped_column(Double)


class DatasetVersionRow(Identified, ValidWindow, Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (
        UniqueConstraint("dataset_key", "version", name="uq_research_dataset_version"),
        CheckConstraint(
            "valid_from < valid_to AND cardinality(source_revision_ids) BETWEEN 1 AND 512 "
            "AND checksum ~ '^[0-9a-f]{64}$'", name="dataset_manifest",
        ),
    )
    dataset_key: Mapped[str]
    version: Mapped[str]
    target: Mapped[str]
    grid_id: Mapped[UUID] = mapped_column(ForeignKey("grid_definitions.id"))
    feature_registry_version: Mapped[str]
    labeling_protocol_version: Mapped[str]
    split_manifest_ref: Mapped[str]
    source_revision_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    checksum: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(UTC_COLUMN)


class ModelVersionRow(Identified, Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint("model_key", "version", name="uq_research_model_version"),
        CheckConstraint(
            "(artifact_hash IS NULL AND artifact_format IS NULL AND artifact_ref IS NULL "
            "OR artifact_hash IS NOT NULL AND artifact_hash ~ '^[0-9a-f]{64}$' "
            "AND artifact_format IS NOT NULL AND artifact_format IN ('ONNX','XGBOOST_JSON','XGBOOST_UBJ','OTHER') "
            "AND artifact_ref IS NOT NULL AND trained_at IS NOT NULL AND training_environment IS NOT NULL) "
            "AND training_config_hash ~ '^[0-9a-f]{64}$' "
            "AND evaluation_status IN ('NOT_EVALUATED','EVALUATED','REJECTED') "
            "AND (evaluation_status <> 'EVALUATED' OR artifact_hash IS NOT NULL)",
            name="model_artifact_training",
        ),
    )
    model_key: Mapped[str]
    version: Mapped[str]
    dataset_version_id: Mapped[UUID] = mapped_column(ForeignKey("dataset_versions.id"))
    algorithm: Mapped[str]
    artifact_hash: Mapped[str | None]
    artifact_format: Mapped[str | None]
    artifact_ref: Mapped[str | None]
    training_config_hash: Mapped[str]
    feature_schema_version: Mapped[str]
    target: Mapped[str]
    training_environment: Mapped[str | None]
    trained_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)
    evaluation_status: Mapped[str]
    calibration_status: Mapped[CalibrationStatus] = mapped_column(
        Enum(CalibrationStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    compatibility: Mapped[dict[str, Any]] = mapped_column(JSONB)


class PredictionRunRow(Identified, Base):
    __tablename__ = "prediction_runs"
    model_version_id: Mapped[UUID] = mapped_column(ForeignKey("model_versions.id"))
    experiment_id: Mapped[str]
    mode: Mapped[EvaluationMode] = mapped_column(
        Enum(EvaluationMode, native_enum=False, create_constraint=True, validate_strings=True)
    )
    prediction_issued_at: Mapped[datetime] = mapped_column(UTC_COLUMN)
    inferred_at: Mapped[datetime | None] = mapped_column(UTC_COLUMN)


class PredictionRow(Identified, ValidWindow, Base):
    __tablename__ = "research_predictions"
    __table_args__ = (
        UniqueConstraint("prediction_run_id", "spatial_cell_id", "horizon", "target", name="uq_prediction_run_cell"),
        CheckConstraint(
            "horizon IN (24,48,72) AND valid_from = prediction_issued_at "
            "AND valid_to = valid_from + make_interval(hours => horizon)",
            name="prediction_window",
        ),
        CheckConstraint(
            "cardinality(input_revision_ids) <= 512 AND record_hash ~ '^[0-9a-f]{64}$'",
            name="prediction_digest",
        ),
        CheckConstraint(
            "(status = 'PRODUCED' AND predicted_value IS NOT NULL AND reason IS NULL AND "
            "cardinality(input_revision_ids) > 0 AND "
            "((score_kind = 'EVENT_PROBABILITY' AND predicted_value BETWEEN 0 AND 1 "
            "AND calibration_status = 'CALIBRATED' AND uncertainty IS NOT NULL "
            "AND jsonb_typeof(uncertainty) = 'object' "
            "AND COALESCE(length(trim(uncertainty->>'calibration_ref')),0) > 0) OR "
            "(score_kind = 'RISK_INDEX' AND predicted_value BETWEEN 0 AND 100))) OR "
            "(status <> 'PRODUCED' AND predicted_value IS NULL AND uncertainty IS NULL "
            "AND reason IS NOT NULL AND length(trim(reason)) > 0)",
            name="prediction_value",
        ),
        Index("ix_prediction_cell_issue", "spatial_cell_id", "prediction_issued_at"),
    )
    prediction_run_id: Mapped[UUID] = mapped_column(ForeignKey("prediction_runs.id"))
    spatial_cell_id: Mapped[UUID] = mapped_column(ForeignKey("spatial_cells.id"))
    prediction_issued_at: Mapped[datetime] = mapped_column(UTC_COLUMN)
    horizon: Mapped[int]
    target: Mapped[str]
    score_kind: Mapped[ScoreKind] = mapped_column(
        Enum(ScoreKind, native_enum=False, create_constraint=True, validate_strings=True)
    )
    predicted_value: Mapped[float | None] = mapped_column(Double)
    uncertainty: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    calibration_status: Mapped[CalibrationStatus] = mapped_column(
        Enum(CalibrationStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    status: Mapped[PredictionStatus] = mapped_column(
        Enum(PredictionStatus, native_enum=False, create_constraint=True, validate_strings=True)
    )
    quality: Mapped[dict[str, Any]] = mapped_column(JSONB)
    reason: Mapped[str | None]
    input_revision_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    record_hash: Mapped[str]


class OutcomeRow(Identified, Base):
    __tablename__ = "prediction_outcomes"
    __table_args__ = (
        UniqueConstraint("prediction_id", "coverage_id", name="uq_outcome_coverage"),
        CheckConstraint("(label = 'POSITIVE') = (observation_id IS NOT NULL)", name="outcome_observation"),
    )
    prediction_id: Mapped[UUID] = mapped_column(ForeignKey("research_predictions.id"))
    coverage_id: Mapped[UUID] = mapped_column(ForeignKey("observation_coverage.id"))
    observation_id: Mapped[UUID | None] = mapped_column(ForeignKey("observations.id"))
    label: Mapped[ObservationLabel] = mapped_column(
        Enum(ObservationLabel, native_enum=False, create_constraint=True, validate_strings=True)
    )
    evaluated_at: Mapped[datetime] = mapped_column(UTC_COLUMN)


class CorrectionRow(Identified, Base):
    __tablename__ = "prediction_corrections"
    __table_args__ = (
        CheckConstraint("prediction_id <> replacement_id", name="not_self_replacement"),
        Index("ix_correction_prediction", "prediction_id"),
    )
    prediction_id: Mapped[UUID] = mapped_column(ForeignKey("research_predictions.id"))
    replacement_id: Mapped[UUID | None] = mapped_column(ForeignKey("research_predictions.id"), nullable=True)
    reason: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(UTC_COLUMN)
