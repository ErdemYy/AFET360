"""Publish immutable forecast records within the leased queue completion transaction."""

from datetime import datetime
from uuid import UUID, uuid5

from sqlalchemy import Connection, func, insert, select
from sqlalchemy.orm import Session

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import (
    ForecastVariable,
    OpenMeteoSnapshot,
    WeatherForecast,
)
from afet360_api.science.models import ForecastRunRow, WeatherRow
from afet360_api.science.repository import ScientificRepository, spatial_value
from afet360_api.science.sources import (
    ForecastAvailability,
    ProvenanceRecord,
    SourceRevision,
)

from .contracts import JobExecutionContext, WeatherPayload
from .models import weather_ingestions
from .open_meteo import ForecastRetrieval
from .providers import ProviderMetadata
from .weather_catalog import (
    DOCUMENTATION,
    DOCUMENTATION_REVIEWED,
    HOUR,
    LICENSE,
    LOCATIONS,
    MODEL,
    MODEL_RESOLUTION_KM,
    PARSER_VERSION,
    PILOT_VARIABLES,
    PROVIDER,
    VARIABLES,
)


DATASET_ID = UUID("85c3b246-84ba-59f1-ac5c-462dac6af00a")


def weather_bounds(name: str, stamp: datetime) -> tuple[datetime, datetime]:
    return (
        (stamp, stamp + HOUR)
        if VARIABLES[name].semantics == "instant"
        else (stamp - HOUR, stamp)
    )


def publish_forecast(
    connection: Connection,
    payload: WeatherPayload,
    context: JobExecutionContext,
    fetched: ForecastRetrieval,
) -> ProviderMetadata:
    document, forecast = fetched.document, fetched.forecast
    identity = (
        f"{PARSER_VERSION}:{fetched.request_signature}:{forecast.content_checksum}"
    )
    revision_id = uuid5(DATASET_ID, identity)
    run_id = uuid5(revision_id, "snapshot")
    provenance_id = uuid5(revision_id, "normalized")
    start, end = forecast.timestamps[0], forecast.timestamps[-1]

    # Serialize identical content across workers without locking unrelated locations.
    lock_key = int.from_bytes(run_id.bytes[:8], byteorder="big", signed=True)
    connection.execute(select(func.pg_advisory_xact_lock(lock_key)))
    with Session(bind=connection) as session:
        repo = ScientificRepository(session)
        if session.get(ForecastRunRow, run_id) is None:
            repo.add_revision(
                SourceRevision(
                    id=revision_id,
                    dataset_id=DATASET_ID,
                    external_id=identity,
                    revision=1,
                    origin=DataOrigin.FORECAST,
                    checksum=document.checksum,
                    availability=ForecastAvailability(),
                    ingested_at=document.retrieved_at,
                )
            )
            repo.add_provenance(
                ProvenanceRecord(
                    id=provenance_id,
                    source_revision_id=revision_id,
                    processing_step="OPEN_METEO_NORMALIZATION",
                    software_version=PARSER_VERSION,
                    config_hash=fetched.request_signature,
                    input_checksum=document.checksum,
                    created_at=document.retrieved_at,
                )
            )
            repo.add_forecast_run(
                OpenMeteoSnapshot(
                    id=run_id,
                    source_revision_id=revision_id,
                    model=MODEL,
                    valid_from=start - HOUR,
                    valid_to=end + HOUR,
                    spatial_resolution=MODEL_RESOLUTION_KM,
                    spatial_unit="km",
                    temporal_resolution_seconds=3600,
                )
            )
            returned = spatial_value(forecast.returned_point)
            rows = []
            for name, series in forecast.values.items():
                variable = ForecastVariable(name=name, unit=VARIABLES[name].unit)
                for stamp, value in zip(forecast.timestamps, series, strict=True):
                    if value is None:
                        continue
                    valid_from, valid_to = weather_bounds(name, stamp)
                    item = WeatherForecast(
                        id=uuid5(run_id, f"{name}:{stamp.isoformat()}"),
                        forecast_run_id=run_id,
                        variable=variable,
                        value=value,
                        location=forecast.returned_point,
                        valid_from=valid_from,
                        valid_to=valid_to,
                    )
                    rows.append(
                        dict(
                            id=item.id,
                            forecast_run_id=item.forecast_run_id,
                            variable=variable.name,
                            unit=variable.unit,
                            value=item.value,
                            location=returned,
                            valid_from=item.valid_from,
                            valid_to=item.valid_to,
                        )
                    )
            # Flush the forecast parent first and batch the hourly rows under the same transaction.
            session.execute(insert(WeatherRow), rows)

    missing = len(PILOT_VARIABLES) * len(forecast.timestamps) - forecast.record_count
    connection.execute(
        insert(weather_ingestions).values(
            job_id=context.job_id,
            forecast_run_id=run_id,
            source_revision_id=revision_id,
            provenance_id=provenance_id,
            location_id=payload.location_id,
            requested_location=spatial_value(LOCATIONS[payload.location_id].point),
            returned_location=spatial_value(forecast.returned_point),
            retrieved_at=document.retrieved_at,
            first_valid_at=start,
            last_valid_at=end,
            request_url=fetched.url,
            request_signature=fetched.request_signature,
            http_status=200,
            response_format=document.media,
            http_attempts=document.attempts,
            response_bytes=len(document.body),
            response_sha256=document.checksum,
            parser_version=PARSER_VERSION,
            documentation_url=DOCUMENTATION,
            documentation_reviewed=DOCUMENTATION_REVIEWED,
            record_count=forecast.record_count,
            missing_value_count=missing,
            raw_body=document.body if payload.retain_raw else None,
        )
    )
    return ProviderMetadata(
        provider_id=PROVIDER,
        adapter_version=PARSER_VERSION,
        schema_version="1",
        origin="FORECAST",
        valid_from=start - HOUR,
        valid_to=end + HOUR,
        quality="UNVERIFIED",
        provenance_ref=str(provenance_id),
        license_ref=LICENSE,
        uncertainty="UNKNOWN",
    )
