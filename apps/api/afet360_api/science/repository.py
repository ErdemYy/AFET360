from hashlib import sha256
import json
from uuid import UUID

from geoalchemy2.elements import WKBElement
from geoalchemy2.shape import from_shape
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from shapely.geometry import MultiPolygon, shape  # type: ignore[import-untyped]

from .common import UTC_TIME_ADAPTER, DataAvailability, UtcTime
from .forecasts import ForecastRun, OpenMeteoSnapshot, WeatherForecast
from .models import (
    Base,
    CellRow,
    CorrectionRow,
    CoverageRow,
    DatasetVersionRow,
    EventRow,
    ForecastRunRow,
    GridRow,
    ModelVersionRow,
    ObservationRow,
    OutcomeRow,
    PredictionRow,
    PredictionRunRow,
    ProvenanceRow,
    RegionRow,
    RevisionRow,
    SourceDatasetRow,
    SourceRow,
    WeatherRow,
)
from .observations import HazardEvent, Observation, ObservationCoverage
from .research import (
    DatasetVersion,
    EvaluationMode,
    ModelVersion,
    PredictionCorrection,
    PredictionOutcome,
    PredictionRun,
    ResearchPrediction,
)
from .sources import (
    STRICT_ORIGINS,
    VERIFIED_EVIDENCE,
    DataSource,
    ForecastAvailability,
    ProvenanceRecord,
    SourceDataset,
    SourceRevision,
    forecast_time_eligible,
)
from .spatial import (
    BoundingBox,
    GeoMultiPolygon,
    GeoPoint,
    GeoPolygon,
    GridDefinition,
    SpatialCell,
    SpatialRegion,
    grid_cell_id,
)


def spatial_value(geometry: GeoPoint | GeoPolygon | GeoMultiPolygon | None) -> WKBElement | None:
    if geometry is None:
        return None
    value = shape(geometry.model_dump(mode="json"))
    if isinstance(geometry, GeoPolygon):
        value = MultiPolygon([value])
    return from_shape(value, srid=4326)


def prediction_record_hash(
    prediction: ResearchPrediction, run: PredictionRunRow, model: ModelVersionRow
) -> str:
    payload = prediction.model_dump(mode="json")
    payload["input_revision_ids"] = sorted(payload["input_revision_ids"])
    payload["dataset_version_id"] = str(model.dataset_version_id)
    payload["model_version_id"] = str(model.id)
    payload["model_artifact_hash"] = model.artifact_hash
    payload["experiment_id"] = run.experiment_id
    payload["evaluation_mode"] = run.mode.value
    return sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
    ).encode("utf-8")).hexdigest()


class ScientificRepository:
    """Internal writes flush to the caller's transaction. The caller owns commit/rollback."""

    def __init__(self, session: Session):
        self.session = session

    def _insert(self, row: Base) -> None:
        self.session.add(row)
        self.session.flush()

    def add_source(self, source: DataSource) -> None:
        self._insert(SourceRow(**source.model_dump(exclude={"documentation_url"}),
                               documentation_url=str(source.documentation_url)))

    def get_source(self, source_id: UUID) -> DataSource | None:
        row = self.session.get(SourceRow, source_id)
        return None if row is None else DataSource.model_validate(row, from_attributes=True)

    def add_source_dataset(self, dataset: SourceDataset) -> None:
        self._insert(SourceDatasetRow(**dataset.model_dump()))

    def add_revision(self, revision: SourceRevision) -> None:
        self._insert(RevisionRow(
            **revision.model_dump(exclude={"availability"}), **revision.availability.model_dump()
        ))

    def add_provenance(self, provenance: ProvenanceRecord) -> None:
        self._insert(ProvenanceRow(**provenance.model_dump()))

    def provenance_chain(self, provenance_id: UUID) -> tuple[UUID, ...]:
        chain = select(ProvenanceRow.id, ProvenanceRow.parent_ids).where(
            ProvenanceRow.id == provenance_id
        ).cte(recursive=True)
        parent = select(ProvenanceRow.id, ProvenanceRow.parent_ids).join(
            chain, ProvenanceRow.id == func.any(chain.c.parent_ids)
        )
        chain = chain.union(parent)
        return tuple(self.session.scalars(select(chain.c.id).order_by(chain.c.id)))

    def revision_as_of(
        self, dataset_id: UUID, external_id: str, issue: UtcTime
    ) -> RevisionRow | None:
        issue = UTC_TIME_ADAPTER.validate_python(issue)
        return self.session.scalar(select(RevisionRow).where(
            RevisionRow.dataset_id == dataset_id,
            RevisionRow.external_id == external_id,
            RevisionRow.origin.in_(STRICT_ORIGINS),
            RevisionRow.availability == DataAvailability.AVAILABLE,
            RevisionRow.evidence.in_(VERIFIED_EVIDENCE),
            RevisionRow.available_at <= issue,
            or_(RevisionRow.published_at.is_(None), RevisionRow.published_at <= issue),
        ).order_by(RevisionRow.revision.desc()).limit(1))

    def add_region(self, region: SpatialRegion) -> None:
        self._insert(RegionRow(**region.model_dump(exclude={"geometry"}),
                               geometry=spatial_value(region.geometry)))

    def add_grid(self, grid: GridDefinition) -> None:
        self._insert(GridRow(**grid.model_dump()))

    def create_cell(self, grid_id: UUID, row: int, column: int) -> SpatialCell:
        grid = self.session.get(GridRow, grid_id)
        if grid is None:
            raise ValueError("Unknown grid")
        x = grid.origin_x_m + column * grid.cell_size_m
        y = grid.origin_y_m + row * grid.cell_size_m
        full = func.ST_Transform(func.ST_MakeEnvelope(
            x, y, x + grid.cell_size_m, y + grid.cell_size_m, grid.projected_srid
        ), 4326)
        clipped = func.ST_CollectionExtract(func.ST_Intersection(RegionRow.geometry, full), 3)
        geometry = clipped if grid.clipping == "CLIP_TO_REGION" else full
        encoded = self.session.scalar(select(func.ST_AsGeoJSON(func.ST_Multi(geometry), 15, 0)).where(
            RegionRow.id == grid.region_id, ~func.ST_IsEmpty(clipped),
        ))
        if encoded is None:
            raise ValueError("Grid cell does not overlap the region")
        cell = SpatialCell(
            id=grid_cell_id(grid_id, row, column), grid_id=grid_id, row=row, column=column,
            geometry=GeoMultiPolygon.model_validate_json(encoded),
        )
        self._insert(CellRow(**cell.model_dump(exclude={"geometry"}),
                             geometry=spatial_value(cell.geometry)))
        return cell

    def cells_intersecting(self, grid_id: UUID, bbox: BoundingBox) -> tuple[UUID, ...]:
        envelope = func.ST_MakeEnvelope(bbox.west, bbox.south, bbox.east, bbox.north, 4326)
        return tuple(self.session.scalars(select(CellRow.id).where(
            CellRow.grid_id == grid_id, func.ST_Intersects(CellRow.geometry, envelope)
        ).order_by(CellRow.id)))

    def add_observation(self, observation: Observation) -> None:
        self._insert(ObservationRow(
            **observation.model_dump(exclude={"location", "quality", "fire"}),
            location=spatial_value(observation.location),
            quality=observation.quality.model_dump(mode="json"),
            fire=observation.fire.model_dump(mode="json") if observation.fire else None,
        ))

    def add_event(self, event: HazardEvent) -> None:
        self._insert(EventRow(**event.model_dump(exclude={"footprint"}),
                             footprint=spatial_value(event.footprint)))

    def add_coverage(self, coverage: ObservationCoverage) -> None:
        self._insert(CoverageRow(**coverage.model_dump(exclude={"geometry"}),
                                geometry=spatial_value(coverage.geometry)))

    def add_forecast_run(self, run: ForecastRun | OpenMeteoSnapshot) -> None:
        self._insert(ForecastRunRow(**run.model_dump()))

    def add_weather(self, value: WeatherForecast) -> None:
        self._insert(WeatherRow(
            **value.model_dump(exclude={"variable", "location"}),
            variable=value.variable.name, unit=value.variable.unit, location=spatial_value(value.location),
        ))

    def add_dataset_version(self, dataset: DatasetVersion) -> None:
        self._insert(DatasetVersionRow(**dataset.model_dump()))

    def add_model_version(self, model: ModelVersion) -> None:
        artifact = model.artifact
        self._insert(ModelVersionRow(
            **model.model_dump(exclude={"artifact"}),
            artifact_hash=artifact.checksum if artifact else None,
            artifact_format=artifact.format if artifact else None,
            artifact_ref=artifact.reference if artifact else None,
        ))

    def add_prediction_run(self, run: PredictionRun) -> None:
        self._insert(PredictionRunRow(**run.model_dump()))

    def append_prediction(self, prediction: ResearchPrediction) -> str:
        run = self.session.get(PredictionRunRow, prediction.prediction_run_id)
        if run is None:
            raise ValueError("Unknown prediction run")
        model = self.session.get(ModelVersionRow, run.model_version_id)
        if model is None:
            raise ValueError("Unknown model version")
        if run.mode == EvaluationMode.FORECAST_TIME:
            revisions = self.session.scalars(select(RevisionRow).where(
                RevisionRow.id.in_(prediction.input_revision_ids)
            )).all()
            if len(revisions) != len(prediction.input_revision_ids) or any(
                not forecast_time_eligible(
                    ForecastAvailability.model_validate(revision, from_attributes=True),
                    revision.origin, prediction.prediction_issued_at,
                ) for revision in revisions
            ):
                raise ValueError("Prediction inputs fail strict forecast-time eligibility")
        checksum = prediction_record_hash(prediction, run, model)
        self._insert(PredictionRow(
            **prediction.model_dump(exclude={"quality", "uncertainty", "evidence", "input_revision_ids"}),
            quality=prediction.quality.model_dump(mode="json"),
            uncertainty=prediction.uncertainty.model_dump(mode="json") if prediction.uncertainty else None,
            input_revision_ids=sorted(prediction.input_revision_ids),
            record_hash=checksum,
        ))
        return checksum

    def prediction_input_lineage(self, prediction_id: UUID) -> tuple[RevisionRow, ...]:
        prediction = self.session.get(PredictionRow, prediction_id)
        if prediction is None:
            return ()
        return tuple(self.session.scalars(select(RevisionRow).where(
            RevisionRow.id.in_(prediction.input_revision_ids)
        ).order_by(RevisionRow.id)))

    def append_outcome(self, outcome: PredictionOutcome) -> None:
        self._insert(OutcomeRow(**outcome.model_dump()))

    def append_correction(self, correction: PredictionCorrection) -> None:
        self._insert(CorrectionRow(**correction.model_dump()))
