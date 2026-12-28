"""LS-2 Read-only Historical Landslide Inventory & Event API routes.

Endpoints:
- GET /api/v1/landslide/events
- GET /api/v1/landslide/events/statistics
- GET /api/v1/landslide/events/geojson
- GET /api/v1/landslide/events/{event_id}
- GET /api/v1/landslide/events/{event_id}/sources
- GET /api/v1/landslide/events/{event_id}/geometry
- GET /api/v1/landslide/inventory
- GET /api/v1/landslide/inventory/statistics
- GET /api/v1/landslide/inventory/{record_id}
- GET /api/v1/landslide/coverage
- GET /api/v1/landslide/data-quality

Strict scientific and security invariants:
- Event catalog (`/events*`) excludes undated inventory footprints (`HISTORICAL_LANDSLIDE_OBSERVATION` only).
- Synthetic fixtures (`data_origin = 'SYNTHETIC'`) are always excluded from production endpoints.
- Restricted sources (`redistribution_eligible = FALSE`) are never exposed via API.
- Database unavailable returns HTTP 503; empty database returns honest `CONNECTED_EMPTY` / `NOT_AVAILABLE`.
- Offline acquisition manifest metadata is never presented as live persisted PostGIS counts.
- `MODEL_NOT_TRAINED`, `forecast_active=False`, `official_warning=False`, `negative_label_count=0`.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..science.common import DataOrigin
from .capabilities import SCIENTIFIC_BOUNDARIES
from .contracts import CapabilityState, LandslideConceptClass, LandslideEnvelope
from .geography_routes import LandslideDatabase, _parse_bbox
from .provinces_ref import lookup_province

inv_router = APIRouter(tags=["landslide-historical-inventory"])

MAX_PAGE_LIMIT = 100
MAX_GEOJSON_FEATURES = 250

_EVENT_SORT_MAP: dict[str, str] = {
    "occurrence_date_desc": "e.occurrence_date_utc DESC NULLS LAST, e.event_id ASC",
    "occurrence_date_asc": "e.occurrence_date_utc ASC NULLS LAST, e.event_id ASC",
    "event_id_asc": "e.event_id ASC",
}

_INVENTORY_SORT_MAP: dict[str, str] = {
    "occurrence_date_desc": "r.occurrence_date_utc DESC NULLS LAST, r.record_id ASC",
    "occurrence_date_asc": "r.occurrence_date_utc ASC NULLS LAST, r.record_id ASC",
    "record_id_asc": "r.record_id ASC",
}

_PERMITTED_LICENSE_SQL = "('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')"

_EVENT_PERMITTED_SQL = (
    "e.concept_class = 'HISTORICAL_LANDSLIDE_OBSERVATION' "
    "AND e.data_origin <> 'SYNTHETIC' "
    "AND NOT EXISTS ("
    "SELECT 1 FROM landslide.landslide_event_source_records esr "
    "JOIN landslide.landslide_inventory_records r ON r.record_id = esr.record_id "
    "JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id "
    "WHERE esr.event_id = e.event_id AND ("
    "sr.redistribution_eligible = FALSE "
    "OR sr.production_ingestion_eligible = FALSE "
    "OR r.data_origin = 'SYNTHETIC' "
    f"OR r.license_status NOT IN {_PERMITTED_LICENSE_SQL}"
    "))"
)

_RECORD_PERMITTED_SQL = (
    "r.data_origin <> 'SYNTHETIC' "
    "AND sr.redistribution_eligible = TRUE "
    "AND sr.production_ingestion_eligible = TRUE "
    f"AND r.license_status IN {_PERMITTED_LICENSE_SQL}"
)

_GEOM_RECORD_PERMITTED_SQL = (
    "(g.record_id IS NULL OR EXISTS ("
    "SELECT 1 FROM landslide.landslide_inventory_records gr "
    "JOIN landslide.landslide_source_registry gsr ON gsr.dataset_id = gr.source_dataset_id "
    "WHERE gr.record_id = g.record_id "
    "AND gr.data_origin <> 'SYNTHETIC' "
    "AND gsr.redistribution_eligible = TRUE "
    "AND gsr.production_ingestion_eligible = TRUE "
    f"AND gr.license_status IN {_PERMITTED_LICENSE_SQL}"
    "))"
)


def _now() -> datetime:
    return datetime.now(UTC)


def _resolve_province_filter(province_id: str | None) -> str | None:
    if province_id is None:
        return None
    prov = lookup_province(province_id)
    if prov is None:
        raise HTTPException(status_code=404, detail="Province not found")
    return prov.province_id


@inv_router.get(
    "/events",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def list_landslide_events(
    conn: LandslideDatabase,
    province_id: Annotated[str | None, Query()] = None,
    trigger_type: Annotated[str | None, Query()] = None,
    rainfall_episode_id: Annotated[str | None, Query()] = None,
    bbox: Annotated[
        str | None, Query(description="minLon,minLat,maxLon,maxLat")
    ] = None,
    sort_by: Annotated[
        Literal["occurrence_date_desc", "occurrence_date_asc", "event_id_asc"],
        Query(),
    ] = "occurrence_date_desc",
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    resolved_pid = _resolve_province_filter(province_id)
    parsed_bbox = _parse_bbox(bbox)
    order_sql = _EVENT_SORT_MAP[sort_by]

    where_clauses = [_EVENT_PERMITTED_SQL]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if resolved_pid is not None:
        where_clauses.append("e.province_id = :pid")
        params["pid"] = resolved_pid
    if trigger_type is not None:
        where_clauses.append("e.trigger_type = :trigger_type")
        params["trigger_type"] = trigger_type.strip().upper()
    if rainfall_episode_id is not None:
        where_clauses.append("e.rainfall_episode_id = :episode_id")
        params["episode_id"] = rainfall_episode_id.strip()
    if parsed_bbox is not None:
        where_clauses.append(
            "EXISTS ("
            "SELECT 1 FROM landslide.landslide_geometries g "
            "WHERE g.event_id = e.event_id "
            "AND g.geometry_role <> 'MAPPING_COVERAGE' "
            "AND ST_Intersects(g.geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
            ")"
        )
        params.update(
            {
                "minx": parsed_bbox[0],
                "miny": parsed_bbox[1],
                "maxx": parsed_bbox[2],
                "maxy": parsed_bbox[3],
            }
        )

    where_sql = " AND ".join(where_clauses)
    try:
        total = (
            await conn.execute(
                text(
                    f"SELECT count(*)::int FROM landslide.landslide_events e WHERE {where_sql}"
                ),
                params,
            )
        ).scalar_one()
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            e.event_id,
                            e.concept_class,
                            e.data_origin,
                            e.rainfall_episode_id,
                            e.movement_type,
                            e.material_class,
                            e.activity_state,
                            e.trigger_type,
                            e.occurrence_date_utc,
                            e.occurrence_date_precision,
                            e.occurrence_window_start_utc,
                            e.occurrence_window_end_utc,
                            e.deduplication_method,
                            e.deduplication_verified,
                            e.confirmed_independent_event,
                            e.province_id
                        FROM landslide.landslide_events e
                        WHERE {where_sql}
                        ORDER BY {order_sql}
                        LIMIT :limit OFFSET :offset
                        """
                    ),
                    params,
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in rows]
    populated = int(total) > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED if populated else DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Historical dated landslide event catalog only; undated inventory footprints are served separately at /api/v1/landslide/inventory.",
            "Synthetic fixtures and license-restricted sources are excluded.",
            "Offline acquisition manifest counts are never substituted for live persisted PostGIS rows.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "total_matching": int(total),
            "limit": limit,
            "offset": offset,
            "sort_by": sort_by,
            "events": items,
        },
    )


@inv_router.get(
    "/events/statistics",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_event_statistics(conn: LandslideDatabase) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            count(*)::int AS candidate_event_count,
                            count(*) FILTER (
                                WHERE deduplication_verified = TRUE
                                  AND confirmed_independent_event = TRUE
                            )::int AS confirmed_independent_count,
                            count(DISTINCT rainfall_episode_id)::int AS rainfall_episode_count,
                            count(DISTINCT province_id)::int AS provinces_with_events
                        FROM landslide.landslide_events e
                        WHERE {_EVENT_PERMITTED_SQL}
                        """
                    )
                )
            )
            .mappings()
            .one()
        )
        prec_rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT e.occurrence_date_precision, count(*)::int AS cnt
                        FROM landslide.landslide_events e
                        WHERE {_EVENT_PERMITTED_SQL}
                        GROUP BY e.occurrence_date_precision
                        ORDER BY e.occurrence_date_precision
                        """
                    )
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    candidate_count = int(row["candidate_event_count"])
    confirmed_raw = int(row["confirmed_independent_count"])
    confirmed_independent: int | None = confirmed_raw if confirmed_raw > 0 else None
    populated = candidate_count > 0

    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "confirmed_independent_event_count is NULL whenever cross-source deduplication has not been verified.",
            "Rainfall episode count and individual landslide event count are tracked separately.",
            "Negative label generation is prohibited in LS-2 (negative_label_count = 0).",
        ),
        record_count=candidate_count,
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "candidate_event_count": candidate_count,
            "confirmed_independent_event_count": confirmed_independent,
            "rainfall_episode_count": int(row["rainfall_episode_count"]),
            "provinces_with_events": int(row["provinces_with_events"]),
            "by_occurrence_date_precision": {
                str(r["occurrence_date_precision"]): int(r["cnt"]) for r in prec_rows
            },
            "negative_label_count": 0,
        },
    )


@inv_router.get(
    "/events/geojson",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_events_geojson(
    conn: LandslideDatabase,
    bbox: Annotated[
        str | None, Query(description="minLon,minLat,maxLon,maxLat")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_GEOJSON_FEATURES)] = 100,
) -> LandslideEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    where_clauses = [
        _EVENT_PERMITTED_SQL,
        _GEOM_RECORD_PERMITTED_SQL,
        "g.geometry_role <> 'MAPPING_COVERAGE'",
        "NOT ST_IsEmpty(g.geom)",
        "ST_IsValid(g.geom)",
    ]
    params: dict[str, Any] = {"limit": limit}
    if parsed_bbox is not None:
        where_clauses.append(
            "ST_Intersects(g.geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {
                "minx": parsed_bbox[0],
                "miny": parsed_bbox[1],
                "maxx": parsed_bbox[2],
                "maxy": parsed_bbox[3],
            }
        )
    where_sql = " AND ".join(where_clauses)
    try:
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            e.event_id,
                            e.trigger_type,
                            e.movement_type,
                            e.occurrence_date_precision,
                            e.occurrence_date_utc,
                            g.geometry_id,
                            g.geometry_role,
                            g.geometry_precision,
                            g.area_km2_geodesic,
                            ST_AsGeoJSON(g.geom, 6) AS geom_json
                        FROM landslide.landslide_events e
                        JOIN landslide.landslide_geometries g ON g.event_id = e.event_id
                        WHERE {where_sql}
                        ORDER BY e.event_id ASC
                        LIMIT :limit
                        """
                    ),
                    params,
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    features = [
        {
            "type": "Feature",
            "id": r["geometry_id"],
            "geometry": json.loads(r["geom_json"]),
            "properties": {
                "event_id": r["event_id"],
                "trigger_type": r["trigger_type"],
                "movement_type": r["movement_type"],
                "occurrence_date_precision": r["occurrence_date_precision"],
                "occurrence_date_utc": r["occurrence_date_utc"].isoformat()
                if r["occurrence_date_utc"] is not None
                else None,
                "geometry_role": r["geometry_role"],
                "geometry_precision": r["geometry_precision"],
                "area_km2_geodesic": r["area_km2_geodesic"],
            },
        }
        for r in rows
    ]
    populated = len(features) > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED if populated else DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Mapping coverage polygons are strictly excluded from event GeoJSON features.",
            "Payload capped at 250 features per request.",
        ),
        record_count=len(features),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "type": "FeatureCollection",
            "features": features,
        },
    )


@inv_router.get(
    "/events/{event_id}",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_event_detail(
    event_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            e.event_id,
                            e.concept_class,
                            e.data_origin,
                            e.rainfall_episode_id,
                            e.movement_type,
                            e.material_class,
                            e.activity_state,
                            e.trigger_type,
                            e.occurrence_date_utc,
                            e.occurrence_date_precision,
                            e.occurrence_window_start_utc,
                            e.occurrence_window_end_utc,
                            e.deduplication_method,
                            e.deduplication_verified,
                            e.confirmed_independent_event,
                            e.province_id
                        FROM landslide.landslide_events e
                        WHERE e.event_id = :eid
                          AND {_EVENT_PERMITTED_SQL}
                        """
                    ),
                    {"eid": event_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    if row is None:
        raise HTTPException(status_code=404, detail="Landslide event not found")

    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=1,
        data=dict(row),
    )


@inv_router.get(
    "/events/{event_id}/sources",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_event_sources(
    event_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        exists = (
            await conn.execute(
                text(
                    f"""
                    SELECT 1 FROM landslide.landslide_events e
                    WHERE e.event_id = :eid
                      AND {_EVENT_PERMITTED_SQL}
                    """
                ),
                {"eid": event_id},
            )
        ).first()
        if exists is None:
            raise HTTPException(status_code=404, detail="Landslide event not found")

        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            esr.link_role,
                            r.record_id,
                            r.source_dataset_id,
                            r.source_revision_id::text AS source_revision_id,
                            r.upstream_record_id,
                            r.license_status,
                            r.occurrence_date_precision,
                            r.geometry_precision,
                            sr.license_text
                        FROM landslide.landslide_event_source_records esr
                        JOIN landslide.landslide_inventory_records r ON r.record_id = esr.record_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        WHERE esr.event_id = :eid
                          AND {_RECORD_PERMITTED_SQL}
                        ORDER BY r.record_id ASC
                        """
                    ),
                    {"eid": event_id},
                )
            )
            .mappings()
            .all()
        )
    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    sources = [dict(r) for r in rows]
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED if sources else DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.AVAILABLE
        if sources
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Restricted source records (redistribution_eligible=FALSE) are excluded from API exposure.",
            "Multiple source records linked to one event do not imply multiple independent physical landslides.",
        ),
        record_count=len(sources),
        data={"event_id": event_id, "sources": sources},
    )


@inv_router.get(
    "/events/{event_id}/geometry",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_event_geometry(
    event_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        exists = (
            await conn.execute(
                text(
                    f"""
                    SELECT 1 FROM landslide.landslide_events e
                    WHERE e.event_id = :eid
                      AND {_EVENT_PERMITTED_SQL}
                    """
                ),
                {"eid": event_id},
            )
        ).first()
        if exists is None:
            raise HTTPException(status_code=404, detail="Landslide event not found")

        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            g.geometry_id,
                            g.geometry_role,
                            g.geometry_precision,
                            g.source_crs,
                            g.before_repair_sha256,
                            g.after_repair_sha256,
                            g.was_repaired,
                            g.repair_method,
                            g.area_km2_geodesic,
                            g.area_diff_km2,
                            ST_AsGeoJSON(g.geom, 6) AS geom_json
                        FROM landslide.landslide_geometries g
                        WHERE g.event_id = :eid
                          AND g.geometry_role <> 'MAPPING_COVERAGE'
                          AND NOT ST_IsEmpty(g.geom)
                          AND ST_IsValid(g.geom)
                          AND {_GEOM_RECORD_PERMITTED_SQL}
                        ORDER BY g.geometry_id ASC
                        """
                    ),
                    {"eid": event_id},
                )
            )
            .mappings()
            .all()
        )
    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    geoms = [
        {
            **{k: v for k, v in dict(r).items() if k != "geom_json"},
            "geometry": json.loads(r["geom_json"]),
        }
        for r in rows
    ]
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED if geoms else DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        capability_state=CapabilityState.AVAILABLE
        if geoms
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "EXACT_FOOTPRINT indicates upstream mapped polygon geometry, not absolute field-survey accuracy.",
            "MAPPING_COVERAGE polygons are never returned as event geometries.",
        ),
        record_count=len(geoms),
        data={"event_id": event_id, "geometries": geoms},
    )


@inv_router.get(
    "/inventory",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def list_landslide_inventory(
    conn: LandslideDatabase,
    source_dataset_id: Annotated[str | None, Query()] = None,
    province_id: Annotated[str | None, Query()] = None,
    rainfall_episode_id: Annotated[str | None, Query()] = None,
    sort_by: Annotated[
        Literal["occurrence_date_desc", "occurrence_date_asc", "record_id_asc"],
        Query(),
    ] = "record_id_asc",
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    resolved_pid = _resolve_province_filter(province_id)
    order_sql = _INVENTORY_SORT_MAP[sort_by]
    where_clauses = [_RECORD_PERMITTED_SQL]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if source_dataset_id is not None:
        where_clauses.append("r.source_dataset_id = :ds_id")
        params["ds_id"] = source_dataset_id.strip()
    if resolved_pid is not None:
        where_clauses.append("r.province_id = :pid")
        params["pid"] = resolved_pid
    if rainfall_episode_id is not None:
        where_clauses.append("r.rainfall_episode_id = :episode_id")
        params["episode_id"] = rainfall_episode_id.strip()

    where_sql = " AND ".join(where_clauses)
    try:
        total = (
            await conn.execute(
                text(
                    f"""
                    SELECT count(*)::int
                    FROM landslide.landslide_inventory_records r
                    JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                    WHERE {where_sql}
                    """
                ),
                params,
            )
        ).scalar_one()
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            r.record_id,
                            r.source_dataset_id,
                            r.source_revision_id::text AS source_revision_id,
                            r.upstream_record_id,
                            r.rainfall_episode_id,
                            r.data_origin,
                            r.license_status,
                            r.movement_type,
                            r.material_class,
                            r.activity_state,
                            r.trigger_type,
                            r.occurrence_date_utc,
                            r.occurrence_date_precision,
                            r.geometry_precision,
                            r.province_id
                        FROM landslide.landslide_inventory_records r
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        WHERE {where_sql}
                        ORDER BY {order_sql}
                        LIMIT :limit OFFSET :offset
                        """
                    ),
                    params,
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in rows]
    populated = int(total) > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED if populated else DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Inventory records include undated footprint polygons and raw source observations; they are NOT deduplicated canonical events.",
            "License-restricted sources (redistribution_eligible=FALSE) and synthetic fixtures are excluded.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "total_matching": int(total),
            "limit": limit,
            "offset": offset,
            "sort_by": sort_by,
            "records": items,
        },
    )


@inv_router.get(
    "/inventory/statistics",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_inventory_statistics(
    conn: LandslideDatabase,
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            count(*)::int AS total_records,
                            count(*) FILTER (WHERE r.occurrence_date_precision = 'UNKNOWN')::int AS undated_records,
                            count(DISTINCT r.rainfall_episode_id)::int AS rainfall_episodes,
                            count(DISTINCT r.source_dataset_id)::int AS source_datasets
                        FROM landslide.landslide_inventory_records r
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        WHERE {_RECORD_PERMITTED_SQL}
                        """
                    )
                )
            )
            .mappings()
            .one()
        )
        dup_rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT d.decision_status, count(*)::int AS cnt
                        FROM landslide.landslide_duplicate_relations d
                        JOIN landslide.landslide_inventory_records ra ON ra.record_id = d.record_id_a
                        JOIN landslide.landslide_source_registry sra ON sra.dataset_id = ra.source_dataset_id
                        JOIN landslide.landslide_inventory_records rb ON rb.record_id = d.record_id_b
                        JOIN landslide.landslide_source_registry srb ON srb.dataset_id = rb.source_dataset_id
                        WHERE ra.data_origin <> 'SYNTHETIC'
                          AND sra.redistribution_eligible = TRUE
                          AND sra.production_ingestion_eligible = TRUE
                          AND ra.license_status IN {_PERMITTED_LICENSE_SQL}
                          AND rb.data_origin <> 'SYNTHETIC'
                          AND srb.redistribution_eligible = TRUE
                          AND srb.production_ingestion_eligible = TRUE
                          AND rb.license_status IN {_PERMITTED_LICENSE_SQL}
                        GROUP BY d.decision_status
                        """
                    )
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    total = int(row["total_records"])
    populated = total > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Inventory record count is NOT equivalent to confirmed independent physical landslide event count.",
            "Zero unresolved duplicate rows does not prove cross-source independence.",
        ),
        record_count=total,
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "persisted_inventory_records": total,
            "undated_inventory_records": int(row["undated_records"]),
            "distinct_rainfall_episodes": int(row["rainfall_episodes"]),
            "distinct_source_datasets": int(row["source_datasets"]),
            "duplicate_relations_by_status": {
                str(r["decision_status"]): int(r["cnt"]) for r in dup_rows
            },
            "negative_label_count": 0,
        },
    )


@inv_router.get(
    "/inventory/{record_id}",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_inventory_record(
    record_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            r.record_id,
                            r.source_dataset_id,
                            r.source_revision_id::text AS source_revision_id,
                            r.upstream_record_id,
                            r.rainfall_episode_id,
                            r.data_origin,
                            r.license_status,
                            r.movement_type,
                            r.material_class,
                            r.activity_state,
                            r.trigger_type,
                            r.occurrence_date_utc,
                            r.occurrence_date_precision,
                            r.occurrence_window_start_utc,
                            r.occurrence_window_end_utc,
                            r.mapping_date_utc,
                            r.observation_date_utc,
                            r.geometry_precision,
                            r.province_id,
                            r.raw_attributes
                        FROM landslide.landslide_inventory_records r
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        WHERE r.record_id = :rid
                          AND {_RECORD_PERMITTED_SQL}
                        """
                    ),
                    {"rid": record_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    if row is None:
        raise HTTPException(
            status_code=404, detail="Landslide inventory record not found"
        )

    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.OBSERVED,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=1,
        data=dict(row),
    )


@inv_router.get(
    "/coverage",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_mapping_coverage(
    conn: LandslideDatabase,
) -> LandslideEnvelope:
    try:
        rows = (
            (
                await conn.execute(
                    text(
                        """
                        SELECT
                            c.coverage_id,
                            c.source_dataset_id,
                            c.source_revision_id::text AS source_revision_id,
                            c.coverage_scope,
                            c.mapping_method,
                            c.period_start_utc,
                            c.period_end_utc,
                            c.negative_label_eligible,
                            c.bias_notes,
                            (c.geom IS NOT NULL) AS has_coverage_geometry
                        FROM landslide.landslide_mapping_coverage c
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = c.source_dataset_id
                        WHERE sr.redistribution_eligible = TRUE
                          AND sr.production_ingestion_eligible = TRUE
                        ORDER BY c.coverage_id ASC
                        """
                    )
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in rows]
    populated = len(items) > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Absence of inventory records in a province or slope unit NEVER implies absence of landslides or negative labels.",
            "negative_label_eligible is strictly FALSE across LS-2; positive-unlabeled readiness only.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "negative_label_generation_allowed": False,
            "positive_unlabeled_readiness": "RESEARCH_ONLY_UNLABELED_BACKGROUND",
            "coverage_records": items,
        },
    )


@inv_router.get(
    "/data-quality",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_data_quality(
    conn: LandslideDatabase,
    source_dataset_id: Annotated[str | None, Query()] = None,
) -> LandslideEnvelope:
    where_clauses = [
        "sr.redistribution_eligible = TRUE",
        "sr.production_ingestion_eligible = TRUE",
    ]
    params: dict[str, Any] = {}
    if source_dataset_id is not None:
        where_clauses.append("dq.source_dataset_id = :ds_id")
        params["ds_id"] = source_dataset_id.strip()
    where_sql = "WHERE " + " AND ".join(where_clauses)

    try:
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            dq.quality_id,
                            dq.source_dataset_id,
                            dq.source_revision_id::text AS source_revision_id,
                            dq.check_name,
                            dq.status,
                            dq.acquired_count,
                            dq.parsed_count,
                            dq.accepted_count,
                            dq.rejected_count,
                            dq.excluded_count,
                            dq.unresolved_count,
                            dq.directly_valid_count,
                            dq.repair_completed_count,
                            dq.repair_pending_count,
                            dq.quarantine_reasons,
                            dq.assessed_at
                        FROM landslide.landslide_data_quality dq
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = dq.source_dataset_id
                        {where_sql}
                        ORDER BY dq.assessed_at DESC, dq.quality_id ASC
                        """
                    ),
                    params,
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    checks = [dict(r) for r in rows]
    populated = len(checks) > 0
    return LandslideEnvelope(
        phase="LS-2",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Data quality statuses distinguish PASS, CONFLICTS_FOUND, FAIL, NOT_ASSESSED, and NOT_APPLICABLE.",
            "Software quality checks do not constitute scientific model validation.",
        ),
        record_count=len(checks),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "quality_checks": checks,
        },
    )
