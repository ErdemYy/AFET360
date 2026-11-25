"""Read-only Wildfire Observation API backed by accepted local NASA FIRMS VIIRS records."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import text

from afet360_api.science.common import DataQualityAssessment, UtcTime
from afet360_api.science.spatial import GeoPoint

from .contracts import Contract
from .firms_catalog import (
    ATTRIBUTION,
    ATTRIBUTION_URL,
    ConfidenceClass,
    FirmsSourceId,
    LICENSE,
    PILOT_BBOXES,
    STALE_AFTER,
    VIIRS_SOURCES,
)
from .nasa_firms import validate_bbox
from .routes import Database

router = APIRouter(
    prefix="/api/v1/wildfire/observations",
    tags=["Wildfire Observations"],
    responses={503: {"description": "Database unavailable"}},
)
Limit = Annotated[int, Query(ge=1, le=100)]
MAX_OFFSET = 10_000
Offset = Annotated[int, Query(ge=0, le=MAX_OFFSET)]


class PilotBboxInfo(Contract):
    bbox_id: str
    label: str
    west: float
    south: float
    east: float
    north: float
    srid: Literal[4326] = 4326
    coordinate_order: Literal["west,south,east,north"] = "west,south,east,north"
    classification: Literal["PILOT_REQUEST_BBOX"] = "PILOT_REQUEST_BBOX"
    is_official_boundary: Literal[False] = False
    is_coverage_mask: Literal[False] = False


class FirmsSourceInfo(Contract):
    source_id: FirmsSourceId
    provider_id: str
    product_id: str
    satellite: str
    instrument: str
    product_family: Literal["NRT", "STANDARD"]
    nominal_resolution_m: int
    latency_note: str
    confidence_scale: str
    confidence_semantics: str
    license_ref: str
    attribution: str
    data_format: str
    supported_fields: tuple[str, ...]
    pilot_default: bool


class IngestionReceiptInfo(Contract):
    ingestion_run_id: UUID
    source_revision_id: UUID
    provenance_id: UUID
    source_id: FirmsSourceId
    product_family: Literal["NRT", "STANDARD"]
    satellite: str
    instrument: str
    bbox_id: str
    day_range: int
    requested_date: str | None
    retrieved_at: UtcTime
    request_url_redacted: str
    request_signature: str
    http_status: int
    http_attempts: int
    response_bytes: int
    response_format: str
    response_sha256: str
    canonical_sha256: str
    parser_version: str
    accepted_row_count: int
    rejected_row_count: int
    duplicate_row_count: int
    coverage_status: Literal["UNKNOWN"] = "UNKNOWN"
    is_empty_valid: bool


class SourceStatus(Contract):
    source_id: FirmsSourceId
    satellite: str
    product_family: Literal["NRT", "STANDARD"]
    state: Literal["AVAILABLE", "EMPTY_VALID", "INVALID_ROWS", "STALE", "MISSING"]
    freshness: Literal["FRESH", "STALE", "MISSING"]
    retrieval_age_seconds: int | None = None
    stored_observation_count: int
    latest_observed_at: UtcTime | None = None
    latest_ingestion: IngestionReceiptInfo | None = None
    coverage_status: Literal["UNKNOWN"] = "UNKNOWN"


class WildfireObservationStatus(Contract):
    provider: Literal["nasa_firms"] = "nasa_firms"
    credential_configured: bool
    provider_access_last_success_at: UtcTime | None
    provider_access_last_probe_state: str | None
    pilot_enabled: bool
    automatic_collection_enabled: bool
    pilot_bbox: PilotBboxInfo
    total_stored_observations: int
    historical_observation_count: int
    coverage_status: Literal["UNKNOWN"] = "UNKNOWN"
    negative_labels_generated: Literal[False] = False
    as_of_eligible: Literal[False] = False
    official_warning: Literal[False] = False
    synthetic: Literal[False] = False
    license_ref: str = LICENSE
    attribution: str = ATTRIBUTION
    attribution_url: str = ATTRIBUTION_URL
    sources: list[SourceStatus]


class HotspotObservationItem(Contract):
    observation_id: UUID
    source_revision_id: UUID
    provenance_id: UUID
    ingestion_job_id: UUID
    external_id: str
    origin: Literal["OBSERVED"] = "OBSERVED"
    source_id: FirmsSourceId
    product_family: Literal["NRT", "STANDARD"]
    satellite: str
    instrument: str
    product_version: str
    acquisition_mode: Literal["LIVE", "HISTORICAL"]
    observed_at: UtcTime
    retrieved_at: UtcTime
    published_at: UtcTime | None = None
    available_at: UtcTime | None = None
    availability_evidence: str
    quality: DataQualityAssessment
    as_of_eligible: Literal[False] = False
    coverage_status: Literal["UNKNOWN"] = "UNKNOWN"
    official_warning: Literal[False] = False
    location: GeoPoint
    srid: Literal[4326] = 4326
    bright_ti4_k: float
    bright_ti5_k: float
    scan_km: float
    track_km: float
    raw_confidence: str
    confidence_class: ConfidenceClass
    confidence_scale: str = "VIIRS_375M_LNH"
    frp_mw: float
    daynight: Literal["D", "N"]
    anomaly_type: int | None = None
    license_ref: str = LICENSE
    attribution: str = ATTRIBUTION


class HotspotObservationPage(Contract):
    items: list[HotspotObservationItem]
    total_returned: int
    next_offset: int | None
    coverage_status: Literal["UNKNOWN"] = "UNKNOWN"
    as_of_eligible: Literal[False] = False
    official_warning: Literal[False] = False


class HotspotObservationDetail(Contract):
    observation: HotspotObservationItem
    ingestion: IngestionReceiptInfo


def _pilot_bbox_info() -> PilotBboxInfo:
    b = PILOT_BBOXES["mugla-pilot-bbox"]
    return PilotBboxInfo(
        bbox_id=b.bbox_id,
        label=b.label,
        west=b.west,
        south=b.south,
        east=b.east,
        north=b.north,
    )


def _receipt_model(row: Any) -> IngestionReceiptInfo:
    data = dict(row)
    data["is_empty_valid"] = (
        data["accepted_row_count"] == 0 and data["rejected_row_count"] == 0
    )
    return IngestionReceiptInfo.model_validate(data)


def _obs_model(row: Any) -> HotspotObservationItem:
    data = dict(row)
    data["location"] = GeoPoint(
        type="Point", coordinates=(data.pop("lon"), data.pop("lat"))
    )
    return HotspotObservationItem.model_validate(data)


def _parse_bbox_query(raw: str) -> tuple[float, float, float, float]:
    parts = raw.split(",")
    if len(parts) != 4:
        raise HTTPException(status_code=422, detail="Invalid bbox parameter")
    try:
        west, south, east, north = (float(p.strip()) for p in parts)
        validate_bbox(west, south, east, north)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid bbox bounds") from None
    return west, south, east, north


@router.get("/sources")
async def sources() -> list[FirmsSourceInfo]:
    return [
        FirmsSourceInfo(
            source_id=spec.source_id,
            provider_id=spec.provider_id,
            product_id=spec.product_id,
            satellite=spec.satellite,
            instrument=spec.instrument,
            product_family=spec.product_family,
            nominal_resolution_m=spec.nominal_resolution_m,
            latency_note=spec.latency_note,
            confidence_scale=spec.confidence_scale,
            confidence_semantics=spec.confidence_semantics,
            license_ref=spec.license_ref,
            attribution=spec.attribution,
            data_format=spec.data_format,
            supported_fields=spec.supported_fields,
            pilot_default=spec.pilot_default,
        )
        for spec in VIIRS_SOURCES.values()
    ]


@router.get("/status")
async def status(request: Request, connection: Database) -> WildfireObservationStatus:
    access = (
        (
            await connection.execute(
                text("""
                SELECT last_access_success_at, readiness_probe->>'state' AS state
                FROM operational.provider_status WHERE id='nasa_firms'
                """)
            )
        )
        .mappings()
        .one()
    )
    latest_rows = (
        (
            await connection.execute(
                text("""
                SELECT DISTINCT ON (source_id)
                    job_id AS ingestion_run_id, source_revision_id, provenance_id, source_id,
                    product_family, satellite, instrument, bbox_id, day_range, requested_date,
                    retrieved_at, request_url_redacted, request_signature, http_status,
                    http_attempts, response_bytes, response_format, response_sha256,
                    canonical_sha256, parser_version, accepted_row_count, rejected_row_count,
                    duplicate_row_count, coverage_status
                FROM operational.firms_ingestions
                WHERE requested_date IS NULL
                ORDER BY source_id, retrieved_at DESC, job_id DESC
                """)
            )
        )
        .mappings()
        .all()
    )
    latest_by_source = {row["source_id"]: _receipt_model(row) for row in latest_rows}

    counts_rows = (
        (
            await connection.execute(
                text("""
                SELECT a.source_id, count(*) FILTER (WHERE i.requested_date IS NULL) AS cnt,
                    count(*) FILTER (WHERE i.requested_date IS NOT NULL) AS historical,
                    max(o.observed_at) FILTER (WHERE i.requested_date IS NULL) AS latest_obs
                FROM operational.firms_observation_attributes a
                JOIN science.observations o ON o.id = a.observation_id
                JOIN operational.firms_ingestions i ON i.job_id=a.ingestion_job_id
                WHERE o.origin = 'OBSERVED' AND o.kind = 'ACTIVE_FIRE'
                GROUP BY a.source_id
                """)
            )
        )
        .mappings()
        .all()
    )
    counts_by_source = {
        row["source_id"]: (int(row["cnt"]), row["latest_obs"]) for row in counts_rows
    }

    historical = sum(int(row["historical"]) for row in counts_rows)
    now = datetime.now(UTC)
    source_statuses: list[SourceStatus] = []
    total_obs = 0
    for sid, spec in VIIRS_SOURCES.items():
        cnt, latest_obs = counts_by_source.get(sid, (0, None))
        total_obs += cnt
        rec = latest_by_source.get(sid)
        if rec is None:
            source_statuses.append(
                SourceStatus(
                    source_id=sid,
                    satellite=spec.satellite,
                    product_family=spec.product_family,
                    state="MISSING",
                    freshness="MISSING",
                    stored_observation_count=cnt,
                    latest_observed_at=latest_obs,
                )
            )
            continue
        age = max(0, int((now - rec.retrieved_at).total_seconds()))
        freshness: Literal["FRESH", "STALE"] = (
            "STALE" if now - rec.retrieved_at >= STALE_AFTER else "FRESH"
        )
        state: Literal["AVAILABLE", "EMPTY_VALID", "INVALID_ROWS", "STALE", "MISSING"]
        if rec.accepted_row_count == 0 and rec.rejected_row_count:
            state = "INVALID_ROWS"
        elif freshness == "STALE":
            state = "STALE"
        elif rec.is_empty_valid:
            state = "EMPTY_VALID"
        else:
            state = "AVAILABLE"
        source_statuses.append(
            SourceStatus(
                source_id=sid,
                satellite=spec.satellite,
                product_family=spec.product_family,
                state=state,
                freshness=freshness,
                retrieval_age_seconds=age,
                stored_observation_count=cnt,
                latest_observed_at=latest_obs,
                latest_ingestion=rec,
            )
        )

    settings = request.app.state.settings
    pilot = settings.env == "development" and settings.nasa_firms_pilot_enabled
    return WildfireObservationStatus(
        credential_configured=settings.firms_map_key_configured(),
        provider_access_last_success_at=access["last_access_success_at"],
        provider_access_last_probe_state=access["state"],
        pilot_enabled=pilot,
        automatic_collection_enabled=pilot and settings.nasa_firms_schedule_enabled,
        pilot_bbox=_pilot_bbox_info(),
        total_stored_observations=total_obs + historical,
        historical_observation_count=historical,
        sources=source_statuses,
    )


OBS_SELECT = """
    SELECT o.id AS observation_id, o.source_revision_id, o.provenance_id,
           a.ingestion_job_id, o.external_id, a.source_id, a.product_family,
           a.satellite, a.instrument, a.product_version, o.observed_at,
           CASE WHEN i.requested_date IS NULL THEN 'LIVE' ELSE 'HISTORICAL' END AS acquisition_mode,
           r.ingested_at AS retrieved_at, r.published_at, r.available_at,
           r.evidence AS availability_evidence, o.quality,
           ST_X(o.location) AS lon, ST_Y(o.location) AS lat,
           a.bright_ti4_k, a.bright_ti5_k, a.scan_km, a.track_km,
           a.raw_confidence, a.confidence_class, a.frp_mw, a.daynight, a.anomaly_type
    FROM science.observations o
    JOIN operational.firms_observation_attributes a ON a.observation_id = o.id
    JOIN operational.firms_ingestions i ON i.job_id=a.ingestion_job_id
    JOIN science.source_revisions r ON r.id = o.source_revision_id
    WHERE o.origin = 'OBSERVED' AND o.kind = 'ACTIVE_FIRE'
"""


@router.get("", description="Return a JSON page or a GeoJSON FeatureCollection with pagination metadata.")
async def list_observations(
    connection: Database,
    source: FirmsSourceId | None = None,
    satellite: str | None = Query(default=None, max_length=32),
    confidence: ConfidenceClass | None = None,
    acquisition_mode: Literal["LIVE", "HISTORICAL"] | None = None,
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    bbox: str | None = Query(default=None, max_length=64),
    format: Literal["json", "geojson"] = "json",
    limit: Limit = 50,
    offset: Offset = 0,
) -> HotspotObservationPage | dict[str, Any]:
    if (start is None) != (end is None):
        raise HTTPException(status_code=422, detail="Provide both start and end UTC times")
    if start is not None and end is not None:
        if not timedelta(0) < end - start <= timedelta(days=31):
            raise HTTPException(status_code=422, detail="Date range must be 0 < span <= 31 days")

    query = OBS_SELECT
    params: dict[str, object] = {"limit": limit + 1, "offset": offset}
    if source is not None:
        query += " AND a.source_id = :source"
        params["source"] = source
    if acquisition_mode is not None:
        query += " AND (i.requested_date IS NULL) = :live"
        params["live"] = acquisition_mode == "LIVE"
    if satellite is not None:
        query += " AND a.satellite = :satellite"
        params["satellite"] = satellite
    if confidence is not None:
        query += " AND a.confidence_class = :confidence"
        params["confidence"] = confidence
    if start is not None and end is not None:
        query += " AND o.observed_at >= :start AND o.observed_at < :end"
        params.update(start=start, end=end)
    if bbox is not None:
        west, south, east, north = _parse_bbox_query(bbox)
        query += (
            " AND ST_Intersects(o.location, "
            "ST_MakeEnvelope(:west, :south, :east, :north, 4326))"
        )
        params.update(west=west, south=south, east=east, north=north)

    rows = (
        (
            await connection.execute(
                text(query + " ORDER BY o.observed_at DESC, o.id DESC LIMIT :limit OFFSET :offset"),
                params,
            )
        )
        .mappings()
        .all()
    )
    items = [_obs_model(row) for row in rows[:limit]]
    next_offset = offset + limit if len(rows) > limit and offset + limit <= MAX_OFFSET else None

    if format == "geojson":
        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": str(item.observation_id),
                    "geometry": item.location.model_dump(mode="json"),
                    "properties": item.model_dump(mode="json", exclude={"location"}),
                }
                for item in items
            ],
            "metadata": {
                "total_returned": len(items),
                "next_offset": next_offset,
                "coverage_status": "UNKNOWN",
                "as_of_eligible": False,
                "official_warning": False,
                "license_ref": LICENSE,
                "attribution": ATTRIBUTION,
            },
        }

    return HotspotObservationPage(
        items=items,
        total_returned=len(items),
        next_offset=next_offset,
    )


@router.get("/{observation_id}")
async def observation_detail(
    observation_id: UUID, connection: Database
) -> HotspotObservationDetail:
    obs_row = (
        (
            await connection.execute(
                text(OBS_SELECT + " AND o.id = :oid"),
                {"oid": observation_id},
            )
        )
        .mappings()
        .first()
    )
    if obs_row is None:
        raise HTTPException(status_code=404, detail="Observation not found")
    obs = _obs_model(obs_row)
    rec_row = (
        (
            await connection.execute(
                text("""
                SELECT job_id AS ingestion_run_id, source_revision_id, provenance_id, source_id,
                       product_family, satellite, instrument, bbox_id, day_range, requested_date,
                       retrieved_at, request_url_redacted, request_signature, http_status,
                       http_attempts, response_bytes, response_format, response_sha256,
                       canonical_sha256, parser_version, accepted_row_count, rejected_row_count,
                       duplicate_row_count, coverage_status
                FROM operational.firms_ingestions
                WHERE job_id = :jid
                """),
                {"jid": obs.ingestion_job_id},
            )
        )
        .mappings()
        .one()
    )
    return HotspotObservationDetail(observation=obs, ingestion=_receipt_model(rec_row))
