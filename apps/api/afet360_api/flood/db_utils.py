"""Shared async PostGIS connection, query, bbox, and GeoJSON helpers for Flood API routes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

MAX_GEOJSON_BYTES = 2_097_152  # 2 MiB hard guard


async def flood_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        )
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SET LOCAL statement_timeout = '3000ms'"))
            yield connection
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        ) from None


FloodDatabase = Annotated[AsyncConnection, Depends(flood_connection)]


def parse_bbox(
    bbox: str | None, *, max_lon_span: float = 30.0, max_lat_span: float = 20.0
) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    parts = bbox.split(",")
    if len(parts) != 4:
        raise HTTPException(
            status_code=422,
            detail="Invalid bbox format; expected minLon,minLat,maxLon,maxLat",
        )
    try:
        minx, miny, maxx, maxy = (float(p) for p in parts)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Non-numeric bbox values") from exc
    if not (-180.0 <= minx < maxx <= 180.0 and -90.0 <= miny < maxy <= 90.0):
        raise HTTPException(
            status_code=422, detail="Invalid bbox coordinates or ordering"
        )
    if (maxx - minx) > max_lon_span or (maxy - miny) > max_lat_span:
        raise HTTPException(
            status_code=422,
            detail="Requested bbox exceeds maximum allowed spatial extent",
        )
    return (minx, miny, maxx, maxy)


def geojson_response(payload: dict[str, Any]) -> JSONResponse:
    resp = JSONResponse(
        content=jsonable_encoder(payload),
        media_type="application/geo+json",
    )
    if len(resp.body) > MAX_GEOJSON_BYTES:
        raise HTTPException(
            status_code=413,
            detail="GeoJSON response exceeds size limit; reduce bbox or limit, or use MVT tiles.",
        )
    return resp


async def fetch_all(
    conn: AsyncConnection, sql: str, params: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    try:
        res = await conn.execute(text(sql), params or {})
        return [dict(row) for row in res.mappings().all()]
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        ) from None


async def fetch_scalar(
    conn: AsyncConnection, sql: str, params: dict[str, Any] | None = None
) -> Any:
    try:
        res = await conn.execute(text(sql), params or {})
        return res.scalar_one()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        ) from None
