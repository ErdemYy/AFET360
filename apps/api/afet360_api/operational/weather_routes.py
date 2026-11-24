"""Read-only pilot meteorology backed by accepted local snapshots."""

from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import RowMapping, text

from afet360_api.science.common import UtcTime
from afet360_api.science.spatial import GeoPoint

from .contracts import Contract, LocationId
from .open_meteo import hour_floor
from .routes import Database
from .weather_catalog import (
    ATTRIBUTION,
    HOUR,
    LICENSE,
    LOCATIONS,
    MODEL,
    PILOT_VARIABLES,
    PROVIDER,
    STALE_AFTER,
    VARIABLES,
)


router = APIRouter(
    prefix="/api/v1/weather",
    tags=["Weather"],
    responses={503: {"description": "Database unavailable"}},
)
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10_000)]
Quality = Literal["VALID", "PARTIAL"]
VariableName = Literal[
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
]

RECEIPT_SELECT = """
    SELECT i.job_id AS ingestion_run_id, i.forecast_run_id, i.source_revision_id, i.provenance_id,
           i.location_id, i.retrieved_at, i.first_valid_at, i.last_valid_at, i.request_url, i.request_signature,
           i.http_status, i.http_attempts, i.response_bytes, i.response_format, i.response_sha256,
           i.parser_version, i.documentation_url, i.documentation_reviewed, i.record_count, i.missing_value_count,
           f.model AS requested_model, f.forecast_initialized_at, f.forecast_issued_at,
           r.published_at, r.available_at, r.evidence AS availability_evidence, r.checksum AS source_revision_sha256,
           ST_X(i.requested_location) AS requested_lon, ST_Y(i.requested_location) AS requested_lat,
           ST_X(i.returned_location) AS returned_lon, ST_Y(i.returned_location) AS returned_lat
    FROM operational.weather_ingestions i
    JOIN science.forecast_runs f ON f.id = i.forecast_run_id
    JOIN science.source_revisions r ON r.id = i.source_revision_id
    WHERE f.provider = 'open_meteo' AND f.origin = 'FORECAST' AND i.location_id = :location
"""

# The validity window for an hourly sum or maximum ends at its provider timestamp.
VALID_TIME = (
    "CASE WHEN variable IN ('precipitation','wind_gusts_10m') "
    "THEN valid_to ELSE valid_from END"
)


class PilotPoint(Contract):
    location_id: LocationId
    label: str
    point: GeoPoint
    srid: Literal[4326] = 4326
    classification: Literal["PILOT_SAMPLE_POINT"] = "PILOT_SAMPLE_POINT"


class VariableInfo(Contract):
    canonical_name: str
    provider_name: str
    source_unit: str
    unit: str
    semantics: str
    description: str
    use: str
    minimum: float | None
    maximum: float | None
    availability: str
    requested_model: str = MODEL
    missing_behavior: Literal["PRESERVE_ABSENCE"] = "PRESERVE_ABSENCE"


class ForecastInfo(Contract):
    ingestion_run_id: UUID
    forecast_run_id: UUID
    source_revision_id: UUID
    provenance_id: UUID
    location_id: LocationId
    provider: Literal["open_meteo"] = PROVIDER
    origin: Literal["FORECAST"] = "FORECAST"
    product: Literal["LIVE_FORECAST"] = "LIVE_FORECAST"
    official_warning: Literal[False] = False
    synthetic: Literal[False] = False
    requested_location: GeoPoint
    returned_location: GeoPoint
    srid: Literal[4326] = 4326
    requested_model: str
    reported_model: None = None
    forecast_initialized_at: UtcTime | None
    forecast_issued_at: UtcTime | None
    published_at: UtcTime | None
    available_at: UtcTime | None
    availability_evidence: str
    as_of_eligible: Literal[False] = False
    uncertainty: Literal["UNKNOWN"] = "UNKNOWN"
    run_time_status: Literal["UNKNOWN_RUN_TIME"] = "UNKNOWN_RUN_TIME"
    retrieved_at: UtcTime
    first_valid_at: UtcTime
    last_valid_at: UtcTime
    request_url: str
    request_signature: str
    http_status: int
    http_attempts: int
    response_bytes: int
    response_format: str
    response_sha256: str
    source_revision_sha256: str
    parser_version: str
    documentation_url: str
    documentation_reviewed: str
    record_count: int
    missing_value_count: int
    quality: Quality
    license_ref: str = LICENSE
    attribution: str = ATTRIBUTION
    attribution_url: str = "https://open-meteo.com/"


class Coverage(Contract):
    horizon_hours: Literal[24, 48, 72]
    state: Literal["AVAILABLE", "PARTIAL", "MISSING"]
    complete_hours: int
    missing_hours: tuple[UtcTime, ...]


class LatestForecast(Contract):
    forecast: ForecastInfo
    freshness: Literal["FRESH", "STALE"]
    retrieval_age_seconds: int
    coverage_anchor: UtcTime
    usable_horizon_hours: int
    coverage: list[Coverage]


class PointStatus(Contract):
    location: PilotPoint
    state: Literal["AVAILABLE", "PARTIAL", "STALE", "MISSING"]
    latest: LatestForecast | None = None


class WeatherStatus(Contract):
    provider: Literal["open_meteo"] = PROVIDER
    provider_access_last_success_at: UtcTime | None
    provider_access_last_probe_state: str | None
    pilot_enabled: bool
    automatic_collection_enabled: bool
    points: list[PointStatus]


class HourlyValue(Contract):
    variable: str
    unit: str
    value: float
    valid_at: UtcTime
    valid_from: UtcTime
    valid_to: UtcTime
    quality: Literal["VALID"] = "VALID"


class ForecastPage(Contract):
    items: list[ForecastInfo]
    next_offset: int | None


class HourlyPage(Contract):
    forecast: ForecastInfo
    items: list[HourlyValue]
    next_offset: int | None


def pilot_point(location: LocationId) -> PilotPoint:
    entry = LOCATIONS[location]
    return PilotPoint(location_id=location, label=entry.label, point=entry.point)


def forecast_info(row: RowMapping) -> ForecastInfo:
    fields = dict(row)
    for support in ("requested", "returned"):
        fields[f"{support}_location"] = GeoPoint(
            type="Point",
            coordinates=(fields.pop(f"{support}_lon"), fields.pop(f"{support}_lat")),
        )
    fields["quality"] = (
        "PARTIAL"
        if fields["missing_value_count"]
        or fields["last_valid_at"] - fields["first_valid_at"] < 72 * HOUR
        else "VALID"
    )
    return ForecastInfo.model_validate(fields)


async def receipt(
    connection: Database, location: LocationId, run: UUID | None = None
) -> ForecastInfo | None:
    query = RECEIPT_SELECT
    params: dict[str, object] = {"location": location}
    if run is not None:
        query += " AND i.forecast_run_id = :run"
        params["run"] = run
    row = (
        (
            await connection.execute(
                text(query + " ORDER BY i.retrieved_at DESC, i.job_id DESC LIMIT 1"),
                params,
            )
        )
        .mappings()
        .first()
    )
    return forecast_info(row) if row is not None else None


def evaluate_coverage(
    anchor: datetime,
    complete: set[datetime],
    now: datetime,
    forecast: ForecastInfo,
) -> LatestForecast:
    coverage = []
    horizon: Literal[24, 48, 72]
    for horizon in (24, 48, 72):
        missing = tuple(
            stamp
            for index in range(horizon)
            if (stamp := anchor + HOUR * index) not in complete
        )
        state: Literal["AVAILABLE", "PARTIAL", "MISSING"]
        state = (
            "AVAILABLE"
            if not missing
            else "PARTIAL"
            if len(missing) < horizon
            else "MISSING"
        )
        coverage.append(
            Coverage(
                horizon_hours=horizon,
                state=state,
                complete_hours=horizon - len(missing),
                missing_hours=missing,
            )
        )
    usable = next(
        (index for index in range(72) if anchor + HOUR * index not in complete), 72
    )
    age = max(0, int((now - forecast.retrieved_at).total_seconds()))
    return LatestForecast(
        forecast=forecast,
        coverage=coverage,
        coverage_anchor=anchor,
        usable_horizon_hours=usable,
        retrieval_age_seconds=age,
        freshness="STALE" if now - forecast.retrieved_at >= STALE_AFTER else "FRESH",
    )


async def latest_coverage(
    connection: Database, forecast: ForecastInfo, now: datetime
) -> LatestForecast:
    anchor = hour_floor(now) + HOUR
    rows = await connection.execute(
        text(f"""
        SELECT {VALID_TIME} AS valid_at FROM science.weather_forecasts
        WHERE forecast_run_id = :run AND ({VALID_TIME}) >= :start AND ({VALID_TIME}) < :stop
        GROUP BY valid_at HAVING count(DISTINCT variable) = :required
    """),
        {
            "run": forecast.forecast_run_id,
            "start": anchor,
            "stop": anchor + 72 * HOUR,
            "required": len(PILOT_VARIABLES),
        },
    )
    return evaluate_coverage(anchor, set(rows.scalars()), now, forecast)


@router.get("/locations")
async def locations() -> list[PilotPoint]:
    return [pilot_point(location) for location in LOCATIONS]


@router.get("/variables")
async def variables() -> list[VariableInfo]:
    return [
        VariableInfo(canonical_name=name, provider_name=name, **asdict(item))
        for name, item in VARIABLES.items()
    ]


@router.get("/status")
async def status(request: Request, connection: Database) -> WeatherStatus:
    access = (
        (
            await connection.execute(
                text("""
        SELECT last_access_success_at, readiness_probe->>'state' AS state
        FROM operational.provider_status WHERE id='open_meteo'
    """)
            )
        )
        .mappings()
        .one()
    )
    now = datetime.now(UTC)
    points = []
    for location in LOCATIONS:
        info = await receipt(connection, location)
        if info is None:
            points.append(PointStatus(location=pilot_point(location), state="MISSING"))
            continue
        latest = await latest_coverage(connection, info, now)
        state: Literal["AVAILABLE", "PARTIAL", "STALE", "MISSING"]
        if latest.freshness == "STALE":
            state = "STALE"
        else:
            state = latest.coverage[-1].state
        points.append(
            PointStatus(location=pilot_point(location), state=state, latest=latest)
        )
    settings = request.app.state.settings
    pilot = settings.env == "development" and settings.open_meteo_pilot_enabled
    return WeatherStatus(
        provider_access_last_success_at=access["last_access_success_at"],
        provider_access_last_probe_state=access["state"],
        pilot_enabled=pilot,
        automatic_collection_enabled=pilot and settings.open_meteo_schedule_enabled,
        points=points,
    )


@router.get("/forecasts/latest")
async def latest_forecast(location: LocationId, connection: Database) -> LatestForecast:
    info = await receipt(connection, location)
    if info is None:
        raise HTTPException(status_code=404, detail="Forecast not found")
    return await latest_coverage(connection, info, datetime.now(UTC))


@router.get("/forecasts")
async def forecasts(
    location: LocationId,
    connection: Database,
    before: UtcTime | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> ForecastPage:
    end = before or datetime.now(UTC)
    if end < datetime(1970, 2, 1, tzinfo=UTC):
        raise HTTPException(status_code=422, detail="Invalid forecast history date")
    # Deduplicate retrieval receipts within a bounded history window.
    rows = await connection.execute(
        text(f"""
        SELECT * FROM (
            SELECT DISTINCT ON (forecast_run_id) accepted.*
            FROM ({RECEIPT_SELECT} AND i.retrieved_at < :end AND i.retrieved_at >= :start) accepted
            ORDER BY forecast_run_id, retrieved_at DESC, ingestion_run_id DESC
        ) history ORDER BY retrieved_at DESC, ingestion_run_id DESC LIMIT :limit OFFSET :offset
    """),
        {
            "location": location,
            "end": end,
            "start": end - timedelta(days=30),
            "limit": limit + 1,
            "offset": offset,
        },
    )
    items = [forecast_info(row) for row in rows.mappings()]
    return ForecastPage(
        items=items[:limit], next_offset=offset + limit if len(items) > limit else None
    )


@router.get("/forecasts/{run_id}/hourly")
async def hourly(
    run_id: UUID,
    location: LocationId,
    connection: Database,
    variable: VariableName | None = None,
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> HourlyPage:
    if (start is None) != (end is None) or (
        start is not None
        and end is not None
        and not timedelta(0) < end - start <= 73 * HOUR
    ):
        raise HTTPException(status_code=422, detail="Invalid forecast date range")
    info = await receipt(connection, location, run_id)
    if info is None:
        raise HTTPException(status_code=404, detail="Forecast not found")
    params: dict[str, object] = {"run": run_id, "limit": limit + 1, "offset": offset}
    query = f"""
        SELECT variable, unit, value, valid_from, valid_to, {VALID_TIME} AS valid_at
        FROM science.weather_forecasts WHERE forecast_run_id = :run
    """
    if variable is not None:
        query += " AND variable = :variable"
        params["variable"] = variable
    if start is not None:
        query += f" AND ({VALID_TIME}) >= :start AND ({VALID_TIME}) < :end"
        params.update(start=start, end=end)
    rows = await connection.execute(
        text(query + " ORDER BY valid_at, variable, id LIMIT :limit OFFSET :offset"),
        params,
    )
    items = [HourlyValue.model_validate(row) for row in rows.mappings()]
    return HourlyPage(
        forecast=info,
        items=items[:limit],
        next_offset=offset + limit if len(items) > limit else None,
    )
