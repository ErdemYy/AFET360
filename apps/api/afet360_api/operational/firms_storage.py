"""Publish immutable NASA FIRMS VIIRS observations within the leased queue transaction."""

from datetime import timedelta
from uuid import uuid5

from geoalchemy2.elements import WKTElement
from sqlalchemy import Connection, func, insert, select
from sqlalchemy.orm import Session

from afet360_api.science.common import (
    DataOrigin,
    DataQualityAssessment,
    ValidationStatus,
)
from afet360_api.science.models import ObservationRow, RevisionRow
from afet360_api.science.observations import ActiveFireDetection, Observation
from afet360_api.science.repository import ScientificRepository, spatial_value
from afet360_api.science.sources import (
    ForecastAvailability,
    ProvenanceRecord,
    SourceRevision,
)

from .contracts import FirmsPayload, JobExecutionContext
from .firms_catalog import (
    DOCUMENTATION,
    DOCUMENTATION_REVIEWED,
    LICENSE,
    PARSER_VERSION,
    PILOT_BBOXES,
    PROVIDER,
    VIIRS_SOURCES,
)
from .models import firms_ingestions, firms_observation_attributes
from .nasa_firms import FirmsRetrieval
from .providers import ProviderMetadata


def publish_firms_batch(
    connection: Connection,
    payload: FirmsPayload,
    context: JobExecutionContext,
    fetched: FirmsRetrieval,
) -> ProviderMetadata:
    spec = VIIRS_SOURCES[payload.source_id]
    bbox = PILOT_BBOXES[payload.bbox_id]
    document, batch = fetched.document, fetched.batch

    identity = (
        f"{PARSER_VERSION}:{payload.source_id}:{fetched.request_signature}:"
        f"{batch.canonical_checksum}"
    )
    revision_id = uuid5(spec.dataset_id, identity)
    provenance_id = uuid5(revision_id, "normalized")

    # Serialize identical content across workers without locking unrelated sources.
    lock_key = int.from_bytes(revision_id.bytes[:8], byteorder="big", signed=True)
    connection.execute(select(func.pg_advisory_xact_lock(lock_key)))

    inserted_observations = 0
    with Session(bind=connection) as session:
        repo = ScientificRepository(session)
        if session.get(RevisionRow, revision_id) is None:
            repo.add_revision(
                SourceRevision(
                    id=revision_id,
                    dataset_id=spec.dataset_id,
                    external_id=identity,
                    revision=1,
                    origin=DataOrigin.OBSERVED,
                    checksum=document.checksum,
                    availability=ForecastAvailability(),
                    ingested_at=document.retrieved_at,
                )
            )
            repo.add_provenance(
                ProvenanceRecord(
                    id=provenance_id,
                    source_revision_id=revision_id,
                    processing_step="NASA_FIRMS_VIIRS_NORMALIZATION",
                    software_version=PARSER_VERSION,
                    config_hash=fetched.request_signature,
                    input_checksum=document.checksum,
                    created_at=document.retrieved_at,
                )
            )
            obs_rows = []
            attr_rows = []
            for item in batch.hotspots:
                obs_id = uuid5(revision_id, item.external_id)
                obs = Observation(
                    id=obs_id,
                    source_revision_id=revision_id,
                    provenance_id=provenance_id,
                    external_id=item.external_id,
                    origin=DataOrigin.OBSERVED,
                    observed_at=item.observed_at,
                    location=item.location,
                    kind="ACTIVE_FIRE",
                    quality=DataQualityAssessment(
                        version=PARSER_VERSION,
                        status=ValidationStatus.VALID,
                        limitations=("OBSERVATION_COVERAGE_UNKNOWN",),
                    ),
                    fire=ActiveFireDetection(
                        satellite=item.satellite,
                        sensor=item.instrument,
                        confidence_code=item.confidence_class,
                        confidence_scale=spec.confidence_scale,
                        fire_radiative_power_mw=item.frp_mw,
                        brightness_temperature_k=item.bright_ti4_k,
                    ),
                )
                obs_rows.append(
                    dict(
                        id=obs.id,
                        source_revision_id=obs.source_revision_id,
                        origin=obs.origin,
                        provenance_id=obs.provenance_id,
                        external_id=obs.external_id,
                        observed_at=obs.observed_at,
                        kind=obs.kind,
                        location=spatial_value(obs.location),
                        quality=obs.quality.model_dump(mode="json"),
                        fire=obs.fire.model_dump(mode="json") if obs.fire else None,
                    )
                )
                attr_rows.append(
                    dict(
                        observation_id=obs.id,
                        source_revision_id=revision_id,
                        ingestion_job_id=context.job_id,
                        source_id=payload.source_id,
                        product_family=spec.product_family,
                        satellite=item.satellite,
                        instrument=item.instrument,
                        product_version=item.product_version,
                        bright_ti4_k=item.bright_ti4_k,
                        bright_ti5_k=item.bright_ti5_k,
                        scan_km=item.scan_km,
                        track_km=item.track_km,
                        raw_confidence=item.raw_confidence,
                        confidence_class=item.confidence_class,
                        frp_mw=item.frp_mw,
                        daynight=item.daynight,
                        anomaly_type=item.anomaly_type,
                    )
                )
            if obs_rows:
                session.execute(insert(ObservationRow), obs_rows)
                session.execute(insert(firms_observation_attributes), attr_rows)
                inserted_observations = len(obs_rows)

    connection.execute(
        insert(firms_ingestions).values(
            job_id=context.job_id,
            source_revision_id=revision_id,
            provenance_id=provenance_id,
            source_id=payload.source_id,
            product_family=spec.product_family,
            satellite=spec.satellite,
            instrument=spec.instrument,
            bbox_id=payload.bbox_id,
            bbox_geometry=WKTElement(bbox.polygon_wkt(), srid=4326),
            day_range=payload.day_range,
            requested_date=payload.date.isoformat() if payload.date else None,
            retrieved_at=document.retrieved_at,
            request_url_redacted=fetched.redacted_url,
            request_signature=fetched.request_signature,
            http_status=200,
            response_format=document.media,
            http_attempts=document.attempts,
            response_bytes=len(document.body),
            response_sha256=document.checksum,
            canonical_sha256=batch.canonical_checksum,
            parser_version=PARSER_VERSION,
            documentation_url=DOCUMENTATION,
            documentation_reviewed=DOCUMENTATION_REVIEWED,
            accepted_row_count=batch.accepted_count,
            rejected_row_count=batch.rejected_count,
            duplicate_row_count=batch.duplicate_count,
            coverage_status="UNKNOWN",
            raw_body=document.body if payload.retain_raw else None,
        )
    )

    first_obs = batch.hotspots[0].observed_at if batch.hotspots else None
    last_obs = batch.hotspots[-1].observed_at if batch.hotspots else None
    valid_from = first_obs or (document.retrieved_at - timedelta(days=payload.day_range))
    valid_to = (
        last_obs + timedelta(minutes=1)
        if last_obs is not None
        else document.retrieved_at
    )
    return ProviderMetadata(
        provider_id=PROVIDER,
        adapter_version=PARSER_VERSION,
        schema_version="1",
        origin="OBSERVED",
        observed_at=last_obs,
        valid_from=valid_from,
        valid_to=valid_to,
        quality="UNVERIFIED",
        provenance_ref=f"{provenance_id}:inserted={inserted_observations}",
        license_ref=LICENSE,
        uncertainty="UNKNOWN",
    )
