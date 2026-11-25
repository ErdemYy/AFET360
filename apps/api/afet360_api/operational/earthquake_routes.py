"""Read-only projections of the authorized earthquake catalog."""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import text

from afet360_api.science.common import UtcTime

from .earthquake import BBOX, USGS_LICENSE
from .readiness import provider_readiness
from .routes import Database
from .wildfire_routes import _parse_bbox_query

router = APIRouter(prefix="/api/v1/earthquakes", tags=["Earthquake Catalog"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10000)]

SELECT = """
    SELECT e.event_id, e.revision_id, r.revision, o.provenance_id, o.quality,
           r.ingested_at AS retrieved_at, r.published_at, r.available_at,
           r.evidence AS availability_evidence, e.attributes
    FROM operational.earthquake_revisions e
    JOIN science.source_revisions r ON r.id=e.revision_id
    JOIN science.observations o ON o.id=e.observation_id AND o.source_revision_id=r.id
    WHERE e.provider='usgs' AND r.origin='OBSERVED' AND o.origin='OBSERVED'
"""


def view(row: Any) -> dict[str, Any]:
    values = dict(row)
    attributes = values.pop("attributes")
    return {
        **attributes,
        **values,
        "depth_unit": "km",
        "srid": 4326,
        "license_ref": USGS_LICENSE,
        "attribution": "U.S. Geological Survey",
        "as_of_eligible": False,
        "official_warning": False,
        "synthetic": False,
    }


@router.get("/sources")
async def sources(connection: Database, request: Request) -> list[dict[str, Any]]:
    return [
        {
            "readiness": await provider_readiness(
                connection,
                request.app.state.settings,
                source_id=provider,
            ),
            "rights": "USGS_AUTHORED_ONLY"
            if provider == "usgs"
            else "METADATA_PROBE_ONLY",
            "automatic_collection_enabled": False,
        }
        for provider in ("afad", "usgs")
    ]


@router.get("/status")
async def status(connection: Database) -> dict[str, Any]:
    summary = (
        (
            await connection.execute(
                text("""
        SELECT count(*) AS ingestions, max(retrieved_at) AS last_retrieved_at
        FROM operational.earthquake_ingestions
    """)
            )
        )
        .mappings()
        .one()
    )
    revisions = (
        (
            await connection.execute(
                text("""
        SELECT count(*) AS revisions, count(DISTINCT event_id) AS events
        FROM operational.earthquake_revisions
    """)
            )
        )
        .mappings()
        .one()
    )
    return {
        **summary,
        **revisions,
        "pilot_bbox_id": BBOX.bbox_id,
        "afad_record_access": "BLOCKED_RIGHTS_UNKNOWN",
        "automatic_collection_enabled": False,
        "as_of_eligible": False,
        "official_warning": False,
    }


@router.get("/events")
async def events(
    connection: Database,
    provider: Literal["afad", "usgs"] | None = None,
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    bbox: str | None = Query(None, max_length=90),
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    status: str | None = Query(None, max_length=32),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    if (start and end and start >= end) or (
        min_magnitude is not None
        and max_magnitude is not None
        and min_magnitude > max_magnitude
    ):
        raise HTTPException(422, "Invalid catalog range")
    clauses = []
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    for name, value, condition in (
        ("start", start, "o.observed_at >= :start"),
        ("end", end, "o.observed_at < :end"),
        ("minimum", min_magnitude, "e.magnitude >= :minimum"),
        ("maximum", max_magnitude, "e.magnitude <= :maximum"),
        ("mag_type", magnitude_type, "e.magnitude_type = :mag_type"),
        ("status", status, "e.event_status = :status"),
        ("provider", provider, "e.provider = :provider"),
    ):
        if value is not None:
            params[name] = value
            clauses.append(condition)
    if bbox is not None:
        west, south, east, north = _parse_bbox_query(bbox)
        params.update(west=west, south=south, east=east, north=north)
        clauses.append(
            "ST_Intersects(o.location, ST_MakeEnvelope(:west,:south,:east,:north,4326))"
        )
    clauses.append("""
        e.revision_id = (SELECT other.revision_id FROM operational.earthquake_revisions other
          JOIN science.source_revisions rr ON rr.id=other.revision_id
          WHERE other.event_id=e.event_id ORDER BY other.updated_at DESC NULLS LAST, rr.revision DESC LIMIT 1)
    """)
    sql = SELECT + " AND " + " AND ".join(clauses)
    rows = (
        (
            await connection.execute(
                text(
                    sql
                    + """
        ORDER BY o.observed_at DESC, e.event_id LIMIT :limit OFFSET :offset
    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        "items": [view(row) for row in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/events/{event_id}")
async def event_detail(event_id: UUID, connection: Database) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    SELECT
                    + """
        AND e.event_id=:id ORDER BY e.updated_at DESC NULLS LAST, r.revision DESC LIMIT 1
    """
                ),
                {"id": event_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Event not found")
    return view(row)


@router.get("/events/{event_id}/revisions")
async def revisions(
    event_id: UUID, connection: Database, limit: Limit = 50, offset: Offset = 0
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    SELECT
                    + """
        AND e.event_id=:id ORDER BY r.revision DESC LIMIT :limit OFFSET :offset
    """
                ),
                {"id": event_id, "limit": limit + 1, "offset": offset},
            )
        )
        .mappings()
        .all()
    )
    if not rows and offset == 0:
        raise HTTPException(404, "Event not found")
    return {
        "items": [view(row) for row in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }
