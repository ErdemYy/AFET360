"""Publish historical evidence and its lineage in the leased transaction."""

from datetime import datetime
from typing import Literal, cast
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import Connection, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from afet360_api.science.common import DataOrigin
from afet360_api.science.models import RevisionRow
from afet360_api.science.repository import ScientificRepository
from afet360_api.science.sources import (
    ForecastAvailability,
    ProvenanceRecord,
    SourceRevision,
)

from .contracts import HistoricalPlan, JobExecutionContext
from .firms_catalog import (
    ATTRIBUTION as FIRMS_ATTRIBUTION,
    PARSER_VERSION as FIRMS_PARSER,
    VIIRS_MANDATORY_FIELDS,
)
from .firms_storage import publish_firms_batch
from .contracts import FirmsPayload
from .historical import (
    FORECAST_DATASET,
    PARSER,
    PLANS,
    REANALYSIS_DATASET,
    UNITS,
    DataManifest,
    HistoricalRetrieval,
    canonical_json,
    firms_spatial_scope,
)
from .models import firms_ingestions, historical_acquisitions
from .providers import ProviderMetadata
from .weather_catalog import LOCATIONS


def weather_lineage(
    connection: Connection,
    plan_id: HistoricalPlan,
    checksum: str,
    fetched: HistoricalRetrieval,
) -> tuple[UUID, UUID]:
    plan = PLANS[plan_id]
    dataset = (
        FORECAST_DATASET if plan.origin == DataOrigin.FORECAST else REANALYSIS_DATASET
    )
    external_id = f"{plan_id}:{plan.day.isoformat()}:{checksum}"
    revision_id = uuid5(dataset, f"{PARSER}:{external_id}")
    provenance_id = uuid5(revision_id, "archive-normalization")
    connection.execute(
        select(
            func.pg_advisory_xact_lock(
                int.from_bytes(revision_id.bytes[:8], byteorder="big", signed=True),
            )
        )
    )
    with Session(bind=connection) as session:
        if session.get(RevisionRow, revision_id) is None:
            repo = ScientificRepository(session)
            repo.add_revision(
                SourceRevision(
                    id=revision_id,
                    dataset_id=dataset,
                    external_id=external_id,
                    revision=1,
                    origin=plan.origin,
                    checksum=checksum,
                    availability=ForecastAvailability(),
                    ingested_at=fetched.document.retrieved_at,
                )
            )
            repo.add_provenance(
                ProvenanceRecord(
                    id=provenance_id,
                    source_revision_id=revision_id,
                    processing_step="HISTORICAL_ARCHIVE_VALIDATION",
                    software_version=PARSER,
                    config_hash=fetched.request_checksum,
                    input_checksum=fetched.document.checksum,
                    created_at=fetched.document.retrieved_at,
                )
            )
    return revision_id, provenance_id


def manifest_identity(manifest: DataManifest) -> UUID:
    scientific = manifest.model_dump(
        mode="json", exclude={"retrieved_at", "raw_checksum", "response_bytes"}
    )
    if manifest.canonical_checksum is None:
        scientific["unparsed_checksum"] = manifest.raw_checksum
    return uuid5(NAMESPACE_URL, f"urn:afet360:historical:{canonical_json(scientific)}")


def publish_historical(
    connection: Connection,
    context: JobExecutionContext,
    plan_id: HistoricalPlan,
    fetched: HistoricalRetrieval,
) -> ProviderMetadata:
    plan = PLANS[plan_id]
    start, end = plan.window
    accepted = rejected = duplicates = 0
    missing: dict[str, int] = {}
    actual: tuple[str, ...] = ()
    versions: tuple[str, ...] = ()
    quarantine: tuple[str, ...] = ()
    revision_id: UUID | None = None
    provenance_id: UUID | None = None
    checksum: str | None = None
    latest: datetime | None = None
    expected: dict[str, str] = {}
    quality: Literal["ACCEPTED", "PARTIAL", "EMPTY_VALID", "QUARANTINED"] = (
        "QUARANTINED"
    )
    raw_archive = None
    if plan.provider == "nasa_firms":
        spatial = firms_spatial_scope()
        attribution = FIRMS_ATTRIBUTION
        parser = FIRMS_PARSER
        expected = {
            "latitude": "degrees_north",
            "longitude": "degrees_east",
            "bright_ti4": "K",
            "bright_ti5": "K",
            "scan": "km",
            "track": "km",
            "frp": "MW",
        }
        if fetched.firms is not None:
            batch = fetched.firms.batch
            accepted, rejected, duplicates = (
                batch.accepted_count,
                batch.rejected_count,
                batch.duplicate_count,
            )
            checksum = batch.canonical_checksum
            actual = tuple(
                sorted(set(batch.header) & (set(VIIRS_MANDATORY_FIELDS) | {"type"}))
            )
            versions = tuple(sorted({row.product_version for row in batch.hotspots}))
            if rejected:
                quarantine = ("FIRMS_ROW_VALIDATION",)
            if accepted or not rejected:
                quality = (
                    "PARTIAL" if rejected else "ACCEPTED" if accepted else "EMPTY_VALID"
                )
                metadata = publish_firms_batch(
                    connection,
                    FirmsPayload(
                        source_id="VIIRS_NOAA20_SP", date=plan.day, retain_raw=True
                    ),
                    context,
                    fetched.firms,
                )
                latest = metadata.observed_at
                revision_id, provenance_id = connection.execute(
                    select(
                        firms_ingestions.c.source_revision_id,
                        firms_ingestions.c.provenance_id,
                    ).where(firms_ingestions.c.job_id == context.job_id)
                ).one()
    else:
        place = LOCATIONS["mugla-central"]
        spatial = {
            "type": "REQUEST_POINT",
            "id": "mugla-central",
            "srid": 4326,
            "coordinates": [place.point.coordinates[0], place.point.coordinates[1]],
        }
        attribution = "Open-Meteo"
        parser = PARSER
        expected = dict(UNITS)
        if fetched.weather is not None:
            weather = fetched.weather
            checksum, accepted, missing = (
                weather.checksum,
                weather.number_of_values,
                weather.missing,
            )
            actual = weather.present_variables
            spatial["returned_coordinates"] = list(weather.returned_location)
            quality = "PARTIAL" if any(missing.values()) else "ACCEPTED"
            if not accepted:
                quality = "QUARANTINED"
                quarantine = ("ARCHIVE_ALL_VALUES_MISSING",)
            else:
                revision_id, provenance_id = weather_lineage(
                    connection, plan_id, checksum, fetched
                )
                raw_archive = fetched.document.body
    if fetched.quarantine is not None:
        quarantine = (fetched.quarantine,)
    manifest = DataManifest(
        plan_id=plan_id,
        provider=plan.provider,
        product=plan.product,
        requested_product_version=plan.version,
        actual_product_versions=versions,
        origin=plan.origin,
        retrieved_at=fetched.document.retrieved_at,
        valid_from=start,
        valid_to=end,
        spatial_scope=spatial,
        byte_budget=plan.max_bytes,
        response_bytes=len(fetched.document.body),
        license_ref=plan.license_ref,
        attribution=attribution,
        parser_version=parser,
        raw_checksum=fetched.document.checksum,
        canonical_checksum=checksum,
        revision_id=revision_id,
        provenance_id=provenance_id,
        accepted_count=accepted,
        rejected_count=rejected,
        duplicate_count=duplicates,
        missing_by_variable=missing,
        expected_units=expected,
        actual_variables=actual,
        quality_status=quality,
        quarantine=quarantine,
    )
    manifest_id = manifest_identity(manifest)
    connection.execute(
        insert(historical_acquisitions)
        .values(
            id=manifest_id,
            job_id=context.job_id,
            plan_id=plan_id,
            provider=plan.provider,
            retrieved_at=manifest.retrieved_at,
            source_revision_id=revision_id,
            provenance_id=provenance_id,
            quality_status=quality,
            manifest=manifest.model_dump(mode="json"),
            raw_body=raw_archive,
        )
        .on_conflict_do_nothing(index_elements=[historical_acquisitions.c.id])
    )
    return ProviderMetadata(
        provider_id=plan.provider,
        adapter_version=PARSER,
        schema_version="1",
        origin=cast(Literal["OBSERVED", "FORECAST", "REANALYSIS"], plan.origin.value),
        observed_at=latest,
        valid_from=start,
        valid_to=end,
        quality="UNVERIFIED",
        provenance_ref=str(manifest_id),
        license_ref=plan.license_ref,
        uncertainty="UNKNOWN",
    )
