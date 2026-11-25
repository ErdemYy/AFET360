"""Publish earthquake revisions within the leased job transaction."""

from datetime import timedelta
from uuid import uuid5

from sqlalchemy import Connection, func, select
from sqlalchemy.orm import Session

from afet360_api.science.common import (
    DataOrigin,
    DataQualityAssessment,
    ValidationStatus,
)
from afet360_api.science.models import RevisionRow
from afet360_api.science.observations import Observation
from afet360_api.science.repository import ScientificRepository
from afet360_api.science.sources import (
    ForecastAvailability,
    ProvenanceRecord,
    SourceRevision,
)

from .contracts import ErrorClass, JobError, JobExecutionContext
from .earthquake import (
    END,
    PARSER,
    START,
    USGS_DATASET,
    USGS_LICENSE,
    CatalogRetrieval,
    may_persist,
)
from .models import earthquake_ingestions, earthquake_revisions
from .providers import ProviderMetadata


def publish_earthquakes(
    connection: Connection,
    context: JobExecutionContext,
    fetched: CatalogRetrieval,
) -> ProviderMetadata:
    received = fetched.document.retrieved_at
    revisions = []
    with Session(bind=connection) as session:
        repository = ScientificRepository(session)
        for event in sorted(fetched.events, key=lambda event: event.external_id):
            if not may_persist(event):
                raise JobError(ErrorClass.CONFIGURATION_ERROR)
            event_id = uuid5(USGS_DATASET, event.external_id)
            revision_id = uuid5(event_id, f"{PARSER}:{event.checksum}")
            revisions.append(str(revision_id))
            lock = int.from_bytes(event_id.bytes[:8], byteorder="big", signed=True)
            session.execute(select(func.pg_advisory_xact_lock(lock)))
            if session.get(RevisionRow, revision_id) is not None:
                continue
            prior = session.scalar(
                select(func.max(RevisionRow.revision)).where(
                    RevisionRow.dataset_id == USGS_DATASET,
                    RevisionRow.external_id == event.external_id,
                )
            )
            revision = (prior or 0) + 1
            provenance = uuid5(revision_id, "normalized")
            repository.add_revision(
                SourceRevision(
                    id=revision_id,
                    dataset_id=USGS_DATASET,
                    external_id=event.external_id,
                    revision=revision,
                    origin=DataOrigin.OBSERVED,
                    checksum=event.checksum,
                    availability=ForecastAvailability(),
                    ingested_at=received,
                )
            )
            repository.add_provenance(
                ProvenanceRecord(
                    id=provenance,
                    source_revision_id=revision_id,
                    processing_step="USGS_CATALOG_NORMALIZATION",
                    software_version=PARSER,
                    config_hash=fetched.request_checksum,
                    input_checksum=fetched.document.checksum,
                    created_at=received,
                )
            )
            observation_id = uuid5(revision_id, "catalog-point")
            repository.add_observation(
                Observation(
                    id=observation_id,
                    source_revision_id=revision_id,
                    provenance_id=provenance,
                    external_id=event.external_id,
                    origin=DataOrigin.OBSERVED,
                    observed_at=event.occurred_at,
                    location=event.location,
                    kind="GENERIC",
                    quality=DataQualityAssessment(
                        version=PARSER,
                        status=ValidationStatus.VALID,
                        limitations=("AS_OF_UNKNOWN",),
                    ),
                )
            )
            session.execute(
                earthquake_revisions.insert().values(
                    revision_id=revision_id,
                    observation_id=observation_id,
                    event_id=event_id,
                    provider=event.provider,
                    updated_at=event.updated_at,
                    magnitude=event.magnitude,
                    magnitude_type=event.magnitude_type,
                    event_status=event.status,
                    attributes=event.model_dump(mode="json"),
                )
            )
    connection.execute(
        earthquake_ingestions.insert().values(
            job_id=context.job_id,
            retrieved_at=received,
            raw_sha256=fetched.document.checksum,
            request_sha256=fetched.request_checksum,
            revision_ids=revisions,
            record_count=len(revisions),
            response_bytes=len(fetched.document.body),
        )
    )
    return ProviderMetadata(
        provider_id="usgs",
        adapter_version=PARSER,
        schema_version="1",
        origin="OBSERVED",
        observed_at=max((event.occurred_at for event in fetched.events), default=None),
        valid_from=START,
        valid_to=END + timedelta(milliseconds=1),
        quality="UNVERIFIED",
        provenance_ref=str(context.job_id),
        license_ref=USGS_LICENSE,
        uncertainty="UNKNOWN",
    )
