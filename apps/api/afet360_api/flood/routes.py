"""PostGIS-backed read-only FastAPI routes for AFET360 Flood Module (/api/v1/flood/*).

PostGIS (`flood.*` schema) is the single runtime source of truth for all administrative,
hydrological, crosswalk, coverage, GeoJSON, MVT vector tile, and terrain asset queries.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from .contracts import (
    AuthorityStatus,
    CapabilityState,
    DataOrigin,
    FloodCapabilityItem,
    FloodEnvelope,
    OutputClass,
)
from .ingestion import DSM_HAND_TWI_DISCLAIMER, NATIONAL_BOUNDARY_ID

router = APIRouter(
    prefix="/api/v1/flood",
    tags=["flood"],
    responses={503: {"description": "Flood geospatial database unavailable"}},
)

MAX_GEOJSON_BYTES = 2_097_152  # 2 MiB hard guard
MAX_MVT_BYTES = 524_288  # 512 KiB hard guard
MAX_MVT_ZOOM = 14

LayerName = Literal["provinces", "hydrobasins_l6", "hydrobasins_l8", "hydrorivers"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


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


def _parse_bbox(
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


def _geojson_response(payload: dict[str, Any]) -> JSONResponse:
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


def _validate_zxy(z: int, x: int, y: int) -> None:
    if z < 0 or z > MAX_MVT_ZOOM:
        raise HTTPException(
            status_code=422, detail=f"Zoom z must be between 0 and {MAX_MVT_ZOOM}"
        )
    max_coord = (1 << z) - 1
    if x < 0 or x > max_coord or y < 0 or y > max_coord:
        raise HTTPException(
            status_code=422,
            detail=f"Tile coordinates x,y must be within [0, {max_coord}] for z={z}",
        )


def _strahler_floor_for_zoom(z: int) -> int:
    if z <= 6:
        return 5
    if z == 7:
        return 4
    if z <= 10:
        return 3
    return 1


async def _fetch_all(
    conn: AsyncConnection, sql: str, params: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    try:
        res = await conn.execute(text(sql), params or {})
        return [dict(row) for row in res.mappings().all()]
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        ) from None


async def _fetch_scalar(
    conn: AsyncConnection, sql: str, params: dict[str, Any] | None = None
) -> Any:
    try:
        res = await conn.execute(text(sql), params or {})
        return res.scalar_one()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Flood geospatial database unavailable"
        ) from None


# ---------------------------------------------------------------------------
# Capabilities, Overview & Spatial Coverage
# ---------------------------------------------------------------------------


@router.get("/capabilities", response_model=FloodEnvelope)
async def get_flood_capabilities(conn: FloodDatabase) -> FloodEnvelope:
    counts = (
        await _fetch_all(
            conn,
            """
            SELECT
                (SELECT count(*) FROM flood.flood_provinces) AS provinces,
                (SELECT count(*) FROM flood.flood_basin_registry) AS official_basins,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 6) AS hybas_l6,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 8) AS hybas_l8,
                (SELECT count(*) FROM flood.flood_river_reaches) AS rivers,
                (SELECT count(*) FROM flood.flood_terrain_assets) AS terrain_assets
            """,
        )
    )[0]
    has_provinces = int(counts["provinces"]) == 81
    has_official = int(counts["official_basins"]) == 25
    has_hydro = int(counts["hybas_l6"]) > 0 and int(counts["rivers"]) > 0
    has_terrain = int(counts["terrain_assets"]) > 0

    items = [
        FloodCapabilityItem(
            capability="national_provinces_81",
            state=CapabilityState.AVAILABLE
            if has_provinces
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.NON_AUTHORITATIVE_OPEN,
            native_resolution="Vector (geoBoundaries TUR ADM1, PostGIS SRID 4326)",
            effective_scientific_resolution="Administrative reporting & filtering only",
            limitations=[
                "Non-authoritative open boundary (CC BY-SA 2.0); not HGM official digital cadastre"
            ],
        ),
        FloodCapabilityItem(
            capability="official_25_basin_metadata",
            state=CapabilityState.AVAILABLE
            if has_official
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.OFFICIAL_METADATA_ONLY,
            limitations=[
                "Official SYGM 25-basin digital polygons are NOT_AVAILABLE; metadata registry only"
            ],
        ),
        FloodCapabilityItem(
            capability="hydrobasins_hydrorivers_network",
            state=CapabilityState.AVAILABLE
            if has_hydro
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
            native_resolution="15 arc-second (~500 m, HydroSHEDS v1c/v10, PostGIS SRID 4326)",
            effective_scientific_resolution="Alternative regional/transboundary basin topology & river network",
            limitations=[
                "HydroSHEDS academic/research license; non-commercial redistribution constraints apply",
                "Does not replace official SYGM 25-basin polygons; regional bbox and Turkey-interior counts are separated",
            ],
        ),
        FloodCapabilityItem(
            capability="postgis_geojson_mvt_vector_service",
            state=CapabilityState.AVAILABLE
            if (has_provinces and has_hydro)
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
            native_resolution="PostGIS ST_AsGeoJSON & ST_AsMVT (EPSG:4326 -> EPSG:3857)",
            effective_scientific_resolution="Bounded GeoJSON & zoom-filtered MVT tiles",
            limitations=[
                "Bbox and response size caps enforced; unbounded national GeoJSON disabled"
            ],
        ),
        FloodCapabilityItem(
            capability="pilot_terrain_hand_twi",
            state=CapabilityState.PARTIAL
            if has_terrain
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
            native_resolution="30 m (Copernicus DEM GLO-30 DSM)",
            effective_scientific_resolution="Pilot catchment terrain metadata (live raster tile server NOT_AVAILABLE in FL-1)",
            limitations=[
                "GLO-30 is a Digital Surface Model (DSM), not bare-earth DTM/bathymetry",
                "HAND and TWI are terrain indicators, not validated flood probabilities or inundation depths",
                "Raster tile server is not provisioned in FL-1 (metadata & checksum registry only)",
            ],
        ),
        FloodCapabilityItem(
            capability="historical_flood_catalog",
            state=CapabilityState.NOT_AVAILABLE,
            limitations=["Scheduled for Phase FL-2"],
        ),
        FloodCapabilityItem(
            capability="flood_susceptibility_model",
            state=CapabilityState.NOT_AVAILABLE,
            limitations=["Scheduled for Phase FL-5; no model trained in FL-1"],
        ),
        FloodCapabilityItem(
            capability="hydrological_discharge_forecast",
            state=CapabilityState.NOT_AVAILABLE,
            limitations=["Scheduled for Phase FL-6; not an official warning service"],
        ),
        FloodCapabilityItem(
            capability="hydraulic_2d_inundation_scenarios",
            state=CapabilityState.NOT_AVAILABLE,
            limitations=["Pilot-only research scenarios deferred beyond FL-1"],
        ),
    ]
    return FloodEnvelope(
        capability_state=CapabilityState.PARTIAL
        if has_provinces
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if has_provinces else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "phase": "FL-1",
            "data_source": "POSTGIS",
            "registry_version": "2.0.0",
        },
        limitations=[
            "AFET360 is a scientific research platform and does not replace AFAD, MGM, or DSI official warnings.",
            "Forecasting, susceptibility, and inundation depth capabilities remain NOT_AVAILABLE in FL-1.",
        ],
        data={"capabilities": [i.model_dump() for i in items]},
    )


@router.get("/geography/overview", response_model=FloodEnvelope)
async def get_geography_overview(conn: FloodDatabase) -> FloodEnvelope:
    counts = (
        await _fetch_all(
            conn,
            """
            SELECT
                (SELECT count(*) FROM flood.flood_provinces) AS province_count,
                (SELECT count(*) FROM flood.flood_basin_registry) AS official_basin_metadata_count,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 6) AS hydrobasins_l6_bbox_count,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 6 AND intersects_turkey) AS hydrobasins_l6_intersects_turkey,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 6 AND within_turkey) AS hydrobasins_l6_within_turkey,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 8) AS hydrobasins_l8_bbox_count,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 8 AND intersects_turkey) AS hydrobasins_l8_intersects_turkey,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 8 AND within_turkey) AS hydrobasins_l8_within_turkey,
                (SELECT count(*) FROM flood.flood_river_reaches) AS hydrorivers_bbox_count,
                (SELECT count(*) FROM flood.flood_river_reaches WHERE intersects_turkey) AS hydrorivers_intersects_turkey,
                (SELECT count(*) FROM flood.flood_river_reaches WHERE within_turkey) AS hydrorivers_within_turkey,
                (SELECT count(*) FROM flood.flood_geographic_crosswalk) AS crosswalk_links,
                (SELECT count(*) FROM flood.flood_pilot_areas) AS pilot_area_count,
                (SELECT count(*) FROM flood.flood_terrain_assets) AS pilot_terrain_asset_count
            """,
        )
    )[0]
    metrics = await _fetch_all(
        conn,
        """
        SELECT dataset_key, source_name, dataset_version, coverage_scope_label,
               total_features_in_source, bbox_context_count, intersects_turkey_count,
               within_turkey_count, clipped_to_turkey_count, major_river_features,
               unresolved_features, details
        FROM flood.flood_coverage_metrics
        ORDER BY dataset_key
        """,
    )
    has_data = int(counts["province_count"]) > 0
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if has_data
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if has_data else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={"phase": "FL-1", "data_source": "POSTGIS"},
        limitations=[
            "Official 25-basin geometries are NOT_AVAILABLE (metadata-only); alternative HydroBASINS polygons are separated.",
            "Regional bbox context counts are reported separately from Turkey-interior spatial intersection counts.",
        ],
        data={
            **{k: int(v) for k, v in counts.items()},
            "official_basin_geometry_count": 0,
            "coverage_metrics": metrics,
        },
    )


@router.get("/geography/coverage", response_model=FloodEnvelope)
async def get_coverage_metrics(conn: FloodDatabase) -> FloodEnvelope:
    boundary = await _fetch_all(
        conn,
        """
        SELECT boundary_id, derivation_method, authority_status, source,
               source_version, license, province_count, area_km2_geodesic, bbox_wgs84
        FROM flood.flood_national_boundary
        WHERE boundary_id = :bid
        """,
        {"bid": NATIONAL_BOUNDARY_ID},
    )
    metrics = await _fetch_all(
        conn,
        """
        SELECT dataset_key, source_name, dataset_version, coverage_scope_label,
               total_features_in_source, bbox_context_count, intersects_turkey_count,
               within_turkey_count, clipped_to_turkey_count, major_river_features,
               unresolved_features, computed_at, details
        FROM flood.flood_coverage_metrics
        ORDER BY dataset_key
        """,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if metrics
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if metrics else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={"phase": "FL-1", "data_source": "POSTGIS"},
        limitations=[
            "National boundary is derived from union of 81 non-authoritative open ADM1 province polygons.",
            "HydroBASINS and HydroRIVERS bbox context counts include transboundary / neighboring features.",
        ],
        data={
            "national_boundary": boundary[0] if boundary else None,
            "datasets": metrics,
        },
    )


# ---------------------------------------------------------------------------
# Provinces (81 verified provinces in PostGIS)
# ---------------------------------------------------------------------------


@router.get("/geography/provinces", response_model=FloodEnvelope)
async def list_provinces(
    conn: FloodDatabase,
    limit: int = Query(default=81, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    bbox: str | None = Query(default=None),
) -> FloodEnvelope:
    parsed = _parse_bbox(bbox)
    where = ""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if parsed:
        where = "WHERE ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )

    total = int(
        await _fetch_scalar(
            conn, f"SELECT count(*) FROM flood.flood_provinces {where}", params
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT province_id, province_code, province_name_tr, province_name_en,
               source, source_feature_id, source_version, authority_status,
               bbox_wgs84 AS bounding_box, area_km2_geodesic, area_km2_laea,
               geometry_quality_status, name_verification_status, repair_notes,
               license, checksum, provenance_id
        FROM flood.flood_provinces
        {where}
        ORDER BY province_code
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if total > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_provinces",
            "source": "geoBoundaries gbOpen TUR ADM1",
            "license": "Creative Commons Attribution-ShareAlike 2.0",
        },
        limitations=[
            "Non-authoritative open administrative boundaries (geoBoundaries TUR ADM1)."
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@router.get("/geography/provinces/{province_id}", response_model=FloodEnvelope)
async def get_province(conn: FloodDatabase, province_id: str) -> FloodEnvelope:
    rows = await _fetch_all(
        conn,
        """
        SELECT province_id, province_code, province_name_tr, province_name_en,
               source, source_feature_id, source_version, authority_status,
               bbox_wgs84 AS bounding_box, area_km2_geodesic, area_km2_laea,
               geometry_quality_status, name_verification_status, repair_notes,
               license, checksum, provenance_id
        FROM flood.flood_provinces
        WHERE province_id = :pid OR province_code = :pid
        LIMIT 1
        """,
        {"pid": province_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Province not found")
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_provinces",
            "source": rows[0]["source"],
            "license": rows[0]["license"],
        },
        data=rows[0],
    )


@router.get("/geography/provinces/{province_id}/geometry")
async def get_province_geometry(
    conn: FloodDatabase,
    province_id: str,
    simplify: float = Query(default=0.0, ge=0.0, le=0.2),
) -> JSONResponse:
    geom_expr = "ST_SimplifyPreserveTopology(geom, :tol)" if simplify > 0.0 else "geom"
    rows = await _fetch_all(
        conn,
        f"""
        SELECT province_id, province_code, province_name_tr, province_name_en,
               source, source_version, authority_status, license,
               area_km2_geodesic, area_km2_laea, geometry_quality_status,
               name_verification_status, ST_SRID(geom) AS srid,
               ST_AsGeoJSON({geom_expr}, 6)::jsonb AS geometry
        FROM flood.flood_provinces
        WHERE province_id = :pid OR province_code = :pid
        LIMIT 1
        """,
        {"pid": province_id, "tol": simplify},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Province not found")
    row = rows[0]
    geom = row.pop("geometry")
    return _geojson_response(
        {
            "type": "Feature",
            "id": row["province_id"],
            "geometry": geom,
            "properties": {**row, "data_source": "POSTGIS"},
        }
    )


# ---------------------------------------------------------------------------
# Official 25 Basins (Metadata ONLY — geometry_status = NOT_AVAILABLE)
# ---------------------------------------------------------------------------


@router.get("/geography/basins", response_model=FloodEnvelope)
async def list_official_basins(
    conn: FloodDatabase,
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    total = int(
        await _fetch_scalar(conn, "SELECT count(*) FROM flood.flood_basin_registry")
    )
    rows = await _fetch_all(
        conn,
        """
        SELECT basin_id, official_basin_code, basin_name_tr, basin_name_en,
               authority_status, geometry_status, transboundary_status,
               regulated_basin, upstream_dependencies, downstream_dependencies,
               source, source_version, provenance_id
        FROM flood.flood_basin_registry
        ORDER BY official_basin_code
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_basin_registry",
            "source": "SYGM 25-Basin Classification",
            "authority_status": AuthorityStatus.OFFICIAL_METADATA_ONLY,
            "geometry_status": "NOT_AVAILABLE",
        },
        limitations=[
            "Official 25-basin digital polygons are NOT_AVAILABLE; HydroBASINS polygons are kept in a separate endpoint."
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@router.get("/geography/basins/{basin_id}", response_model=FloodEnvelope)
async def get_official_basin(conn: FloodDatabase, basin_id: str) -> FloodEnvelope:
    rows = await _fetch_all(
        conn,
        """
        SELECT basin_id, official_basin_code, basin_name_tr, basin_name_en,
               authority_status, geometry_status, transboundary_status,
               regulated_basin, upstream_dependencies, downstream_dependencies,
               source, source_version, provenance_id
        FROM flood.flood_basin_registry
        WHERE basin_id = :bid OR official_basin_code = :bid
        LIMIT 1
        """,
        {"bid": basin_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Basin not found")
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_basin_registry",
            "authority_status": rows[0]["authority_status"],
            "geometry_status": rows[0]["geometry_status"],
        },
        limitations=[
            "Official basin polygon geometry is NOT_AVAILABLE; do not substitute HydroBASINS as official SYGM boundaries."
        ],
        data=rows[0],
    )


# ---------------------------------------------------------------------------
# HydroBASINS L6 / L8 (Alternative Regional Hydrological Polygons)
# ---------------------------------------------------------------------------


@router.get("/geography/subbasins", response_model=FloodEnvelope)
async def list_subbasins(
    conn: FloodDatabase,
    level: int = Query(default=6, ge=6, le=8),
    official_basin_code: str | None = Query(default=None),
    turkey_only: bool = Query(default=False),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    if level not in (6, 8):
        raise HTTPException(
            status_code=422, detail="Only HydroBASINS levels 6 and 8 are available"
        )
    parsed = _parse_bbox(bbox)
    clauses = ["basin_level = :lvl"]
    params: dict[str, Any] = {"lvl": level, "limit": limit, "offset": offset}
    if official_basin_code:
        clauses.append("official_basin_code = :obc")
        params["obc"] = official_basin_code
    if turkey_only:
        clauses.append("intersects_turkey = TRUE")
    if parsed:
        clauses.append(
            "ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )
    where = "WHERE " + " AND ".join(clauses)

    total = int(
        await _fetch_scalar(
            conn, f"SELECT count(*) FROM flood.flood_basins {where}", params
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT hybas_id, pfaf_id, main_bas, next_down, basin_level,
               official_basin_code AS approx_official_basin_code,
               authority_status, sub_area_km2, up_area_km2, endo, coast,
               is_transboundary, coverage_scope, intersects_turkey, within_turkey,
               bbox_wgs84 AS bounding_box, geometry_quality_status,
               source, source_version, license
        FROM flood.flood_basins
        {where}
        ORDER BY hybas_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if total > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_basins",
            "source": f"HydroSHEDS HydroBASINS v1c (Level {level})",
            "authority_status": AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
        },
        limitations=[
            "Alternative regional/transboundary hydrology; does not replace official SYGM 25 basins.",
            "Set turkey_only=true to restrict to polygons spatially intersecting Türkiye.",
        ],
        data={
            "total": total,
            "turkey_only": turkey_only,
            "limit": limit,
            "offset": offset,
            "items": rows,
        },
    )


@router.get("/geography/subbasins/{hybas_id}/geometry")
async def get_subbasin_geometry(
    conn: FloodDatabase,
    hybas_id: int,
    simplify: float = Query(default=0.0, ge=0.0, le=0.2),
) -> JSONResponse:
    geom_expr = "ST_SimplifyPreserveTopology(geom, :tol)" if simplify > 0.0 else "geom"
    rows = await _fetch_all(
        conn,
        f"""
        SELECT hybas_id, pfaf_id, main_bas, next_down, basin_level,
               official_basin_code AS approx_official_basin_code,
               authority_status, sub_area_km2, up_area_km2,
               coverage_scope, intersects_turkey, within_turkey,
               geometry_quality_status, source, source_version, license,
               ST_SRID(geom) AS srid,
               ST_AsGeoJSON({geom_expr}, 6)::jsonb AS geometry
        FROM flood.flood_basins
        WHERE hybas_id = :hid
        LIMIT 1
        """,
        {"hid": hybas_id, "tol": simplify},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="HydroBASINS feature not found")
    row = rows[0]
    geom = row.pop("geometry")
    return _geojson_response(
        {
            "type": "Feature",
            "id": str(row["hybas_id"]),
            "geometry": geom,
            "properties": {**row, "data_source": "POSTGIS"},
        }
    )


@router.get("/geography/catchments", response_model=FloodEnvelope)
async def list_catchments(
    conn: FloodDatabase,
    official_basin_code: str | None = Query(default=None),
    turkey_only: bool = Query(default=False),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    return await list_subbasins(
        conn=conn,
        level=8,
        official_basin_code=official_basin_code,
        turkey_only=turkey_only,
        bbox=bbox,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# HydroRIVERS v10 (PostGIS Line Geometries)
# ---------------------------------------------------------------------------


@router.get("/geography/river-reaches", response_model=FloodEnvelope)
async def list_river_reaches(
    conn: FloodDatabase,
    min_strahler: int = Query(default=3, ge=1, le=10),
    turkey_only: bool = Query(default=False),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    parsed = _parse_bbox(bbox)
    clauses = ["strahler_order >= :ms"]
    params: dict[str, Any] = {"ms": min_strahler, "limit": limit, "offset": offset}
    if turkey_only:
        clauses.append("intersects_turkey = TRUE")
    if parsed:
        clauses.append(
            "ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )
    where = "WHERE " + " AND ".join(clauses)

    total = int(
        await _fetch_scalar(
            conn, f"SELECT count(*) FROM flood.flood_river_reaches {where}", params
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT hyriv_id, next_down, main_riv, hybas_id, strahler_order,
               length_km, up_area_km2, dis_av_cms, coverage_scope,
               intersects_turkey, within_turkey, bbox_wgs84 AS bounding_box,
               geometry_quality_status, source, source_version, license
        FROM flood.flood_river_reaches
        {where}
        ORDER BY strahler_order DESC, hyriv_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED if total > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_river_reaches",
            "source": "HydroSHEDS HydroRIVERS v10",
            "resolution": "15 arc-second (~500 m)",
        },
        limitations=[
            "Set turkey_only=true to exclude neighboring bbox context reaches.",
            "Use /map/tiles/hydrorivers/{z}/{x}/{y}.mvt or bounded /map/geojson/hydrorivers for geometry rendering.",
        ],
        data={
            "total": total,
            "turkey_only": turkey_only,
            "limit": limit,
            "offset": offset,
            "items": rows,
        },
    )


@router.get("/geography/river-reaches/{hyriv_id}/geometry")
async def get_river_reach_geometry(conn: FloodDatabase, hyriv_id: int) -> JSONResponse:
    rows = await _fetch_all(
        conn,
        """
        SELECT hyriv_id, next_down, main_riv, hybas_id, strahler_order,
               length_km, up_area_km2, dis_av_cms, coverage_scope,
               intersects_turkey, within_turkey, source, source_version, license,
               ST_SRID(geom) AS srid,
               ST_AsGeoJSON(geom, 6)::jsonb AS geometry
        FROM flood.flood_river_reaches
        WHERE hyriv_id = :rid
        LIMIT 1
        """,
        {"rid": hyriv_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="River reach not found")
    row = rows[0]
    geom = row.pop("geometry")
    return _geojson_response(
        {
            "type": "Feature",
            "id": str(row["hyriv_id"]),
            "geometry": geom,
            "properties": {**row, "data_source": "POSTGIS"},
        }
    )


# ---------------------------------------------------------------------------
# Crosswalk, Pilot Areas & Terrain Assets (PostGIS)
# ---------------------------------------------------------------------------


@router.get("/geography/crosswalk", response_model=FloodEnvelope)
async def list_crosswalk(
    conn: FloodDatabase,
    province_code: str | None = Query(default=None),
    hybas_id: str | None = Query(default=None),
    exclude_slivers: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if province_code:
        clauses.append("source_feature_id = :pc")
        params["pc"] = province_code
    if hybas_id:
        clauses.append("target_feature_id = :hid")
        params["hid"] = hybas_id
    if exclude_slivers:
        clauses.append("sliver_flag = FALSE")
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    total = int(
        await _fetch_scalar(
            conn,
            f"SELECT count(*) FROM flood.flood_geographic_crosswalk {where}",
            params,
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT source_layer, source_feature_id, target_layer, target_feature_id,
               intersection_area_km2, source_area_fraction, target_area_fraction,
               sliver_flag, crosswalk_method, crosswalk_quality, authority_status,
               provenance_id
        FROM flood.flood_geographic_crosswalk
        {where}
        ORDER BY source_feature_id, intersection_area_km2 DESC, target_feature_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.DERIVED_TERRAIN
        if total > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_geographic_crosswalk",
            "method": "EPSG:3035_EQUAL_AREA_INTERSECTION",
            "authority_status": AuthorityStatus.APPROXIMATE_CROSSWALK,
            "sliver_threshold_km2": 0.25,
        },
        limitations=[
            "Many-to-many equal-area intersection; fractions are not artificially normalized to 100%.",
            "Sliver links (<0.25 km²) are flagged rather than silently deleted.",
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@router.get("/geography/pilot-areas", response_model=FloodEnvelope)
async def list_pilot_areas(conn: FloodDatabase) -> FloodEnvelope:
    rows = await _fetch_all(
        conn,
        """
        SELECT pilot_id, name_tr, name_en, official_basin_codes, provinces_tr,
               research_role, flood_regime, utm_epsg, holdout_protected,
               bbox_wgs84, selection_rationale, capability_state
        FROM flood.flood_pilot_areas
        ORDER BY pilot_id
        """,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if rows
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_pilot_areas",
            "phase": "FL-1",
            "selection_frozen_before_training": True,
        },
        limitations=[
            "Pilot 4 (Lower Seyhan) is holdout_protected=true to prevent accidental training leakage."
        ],
        data={"total": len(rows), "items": rows},
    )


@router.get("/terrain/assets", response_model=FloodEnvelope)
async def list_terrain_assets(
    conn: FloodDatabase,
    pilot_id: str | None = Query(default=None),
    asset_role: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    if asset_role:
        clauses.append("asset_role = :role")
        params["role"] = asset_role
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    total = int(
        await _fetch_scalar(
            conn, f"SELECT count(*) FROM flood.flood_terrain_assets {where}", params
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT asset_id, pilot_id, asset_role, product_name, product_version,
               surface_type, horizontal_crs, vertical_datum,
               native_resolution_m, effective_resolution_m, nodata_value,
               object_ref, original_checksum, processed_checksum,
               processed_size_bytes, algorithm_version, license,
               quality_status, diagnostics, provenance_id, bbox_wgs84,
               scientific_disclaimer, created_at
        FROM flood.flood_terrain_assets
        {where}
        ORDER BY pilot_id, asset_role
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        capability_state=CapabilityState.PARTIAL
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.HYDROLOGICAL_TERRAIN_INDICATOR,
        data_origin=DataOrigin.DERIVED_TERRAIN
        if total > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_terrain_assets",
            "product": "Copernicus DEM GLO-30",
            "vertical_datum": "EGM2008",
            "surface_type": "DSM",
            "raster_tile_service": "NOT_AVAILABLE",
        },
        limitations=[
            DSM_HAND_TWI_DISCLAIMER,
            "Raster tile streaming is not provisioned in FL-1; metadata and SHA-256 checksums only.",
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@router.get("/terrain/assets/{asset_id}", response_model=FloodEnvelope)
async def get_terrain_asset(conn: FloodDatabase, asset_id: str) -> FloodEnvelope:
    rows = await _fetch_all(
        conn,
        """
        SELECT asset_id, pilot_id, asset_role, product_name, product_version,
               surface_type, horizontal_crs, vertical_datum,
               native_resolution_m, effective_resolution_m, nodata_value,
               object_ref, original_checksum, processed_checksum,
               processed_size_bytes, algorithm_version, license,
               quality_status, diagnostics, provenance_id, bbox_wgs84,
               scientific_disclaimer, created_at
        FROM flood.flood_terrain_assets
        WHERE asset_id = :aid
        LIMIT 1
        """,
        {"aid": asset_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Terrain asset not found")
    return FloodEnvelope(
        capability_state=CapabilityState.PARTIAL,
        output_class=OutputClass.HYDROLOGICAL_TERRAIN_INDICATOR,
        data_origin=DataOrigin.DERIVED_TERRAIN,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_terrain_assets",
            "algorithm_version": rows[0]["algorithm_version"],
            "raster_tile_service": "NOT_AVAILABLE",
        },
        limitations=[DSM_HAND_TWI_DISCLAIMER],
        data=rows[0],
    )


# ---------------------------------------------------------------------------
# Map Layer Contract, Real PostGIS GeoJSON & Real PostGIS MVT Vector Tiles
# ---------------------------------------------------------------------------


@router.get("/map/layers", response_model=FloodEnvelope)
async def get_map_layer_contract(conn: FloodDatabase) -> FloodEnvelope:
    counts = (
        await _fetch_all(
            conn,
            """
            SELECT
                (SELECT count(*) FROM flood.flood_provinces) AS provinces,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 6) AS hybas_l6,
                (SELECT count(*) FROM flood.flood_basins WHERE basin_level = 8) AS hybas_l8,
                (SELECT count(*) FROM flood.flood_river_reaches) AS rivers,
                (SELECT count(*) FROM flood.flood_terrain_assets) AS terrain
            """,
        )
    )[0]
    layers = [
        {
            "layer_id": "flood-provinces-81",
            "layer_slug": "provinces",
            "geometry_type": "MultiPolygon",
            "delivery_mode": "PostGIS GeoJSON & MVT",
            "geojson_endpoint": "/api/v1/flood/map/geojson/provinces",
            "mvt_endpoint": "/api/v1/flood/map/tiles/provinces/{z}/{x}/{y}.mvt",
            "supported_zooms": [4, 14],
            "feature_count_db": int(counts["provinces"]),
            "bounds_wgs84": [25.6654, 35.8077, 44.8177, 42.1048],
            "source_attribution": "geoBoundaries (CC BY-SA 2.0)",
            "license": "Creative Commons Attribution-ShareAlike 2.0",
            "capability_state": CapabilityState.AVAILABLE
            if int(counts["provinces"]) == 81
            else CapabilityState.NOT_AVAILABLE,
            "limitations": ["Non-authoritative open administrative geometry"],
        },
        {
            "layer_id": "flood-hydrobasins-l6",
            "layer_slug": "hydrobasins_l6",
            "geometry_type": "MultiPolygon",
            "delivery_mode": "PostGIS GeoJSON (bounded) & MVT",
            "geojson_endpoint": "/api/v1/flood/map/geojson/hydrobasins_l6",
            "mvt_endpoint": "/api/v1/flood/map/tiles/hydrobasins_l6/{z}/{x}/{y}.mvt",
            "supported_zooms": [4, 14],
            "feature_count_db": int(counts["hybas_l6"]),
            "bounds_wgs84": [23.0, 34.0, 48.0, 44.0],
            "source_attribution": "WWF HydroSHEDS HydroBASINS v1c",
            "license": "HydroSHEDS Academic/Research Licence",
            "capability_state": CapabilityState.AVAILABLE
            if int(counts["hybas_l6"]) > 0
            else CapabilityState.NOT_AVAILABLE,
            "limitations": [
                "Includes transboundary regional bbox context; does not replace official SYGM 25 basins"
            ],
        },
        {
            "layer_id": "flood-hydrobasins-l8",
            "layer_slug": "hydrobasins_l8",
            "geometry_type": "MultiPolygon",
            "delivery_mode": "PostGIS MVT & bbox-bounded GeoJSON",
            "geojson_endpoint": "/api/v1/flood/map/geojson/hydrobasins_l8",
            "mvt_endpoint": "/api/v1/flood/map/tiles/hydrobasins_l8/{z}/{x}/{y}.mvt",
            "supported_zooms": [6, 14],
            "feature_count_db": int(counts["hybas_l8"]),
            "bounds_wgs84": [23.0, 34.0, 48.0, 44.0],
            "source_attribution": "WWF HydroSHEDS HydroBASINS v1c",
            "license": "HydroSHEDS Academic/Research Licence",
            "capability_state": CapabilityState.AVAILABLE
            if int(counts["hybas_l8"]) > 0
            else CapabilityState.NOT_AVAILABLE,
            "limitations": [
                "Bbox mandatory for GeoJSON; use MVT for multi-basin views"
            ],
        },
        {
            "layer_id": "flood-hydrorivers-v10",
            "layer_slug": "hydrorivers",
            "geometry_type": "MultiLineString",
            "delivery_mode": "PostGIS MVT (zoom-filtered by Strahler) & bbox-bounded GeoJSON",
            "geojson_endpoint": "/api/v1/flood/map/geojson/hydrorivers",
            "mvt_endpoint": "/api/v1/flood/map/tiles/hydrorivers/{z}/{x}/{y}.mvt",
            "supported_zooms": [5, 14],
            "feature_count_db": int(counts["rivers"]),
            "bounds_wgs84": [25.5, 35.7, 44.9, 42.2],
            "source_attribution": "WWF HydroSHEDS HydroRIVERS v10",
            "license": "HydroSHEDS Academic/Research Licence",
            "capability_state": CapabilityState.AVAILABLE
            if int(counts["rivers"]) > 0
            else CapabilityState.NOT_AVAILABLE,
            "limitations": ["Never transmitted as an unbounded national GeoJSON"],
        },
        {
            "layer_id": "flood-pilot-terrain-hand",
            "layer_slug": "pilot_terrain_metadata",
            "geometry_type": "Raster (GeoTIFF Metadata Only)",
            "delivery_mode": "Metadata API only (raster tile server NOT_AVAILABLE in FL-1)",
            "metadata_endpoint": "/api/v1/flood/terrain/assets",
            "supported_zooms": [8, 15],
            "asset_count_db": int(counts["terrain"]),
            "bounds_wgs84": [26.38, 36.75, 35.50, 42.02],
            "source_attribution": "Copernicus DEM GLO-30 (EGM2008, DSM)",
            "license": "Copernicus DEM Licence",
            "capability_state": CapabilityState.PARTIAL
            if int(counts["terrain"]) > 0
            else CapabilityState.NOT_AVAILABLE,
            "limitations": [
                DSM_HAND_TWI_DISCLAIMER,
                "Live raster tile rendering is not provisioned in FL-1.",
            ],
        },
    ]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if int(counts["provinces"]) == 81
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={"phase": "FL-1", "data_source": "POSTGIS"},
        limitations=[
            "Vector layers are served live from PostGIS via GeoJSON and MVT; pilot raster tile server is NOT_AVAILABLE in FL-1."
        ],
        data={"layers": layers},
    )


@router.get("/map/geojson/{layer}")
async def get_map_geojson(
    conn: FloodDatabase,
    layer: LayerName,
    bbox: str | None = Query(default=None),
    turkey_only: bool = Query(default=False),
    min_strahler: int = Query(default=3, ge=1, le=10),
    simplify: float = Query(default=0.005, ge=0.0, le=0.2),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> JSONResponse:
    if layer in ("hydrobasins_l8", "hydrorivers") and bbox is None:
        raise HTTPException(
            status_code=422,
            detail=f"bbox parameter is required for layer '{layer}' to prevent unbounded GeoJSON responses",
        )
    max_span = (
        (6.0, 5.0) if layer in ("hydrobasins_l8", "hydrorivers") else (30.0, 20.0)
    )
    parsed = _parse_bbox(bbox, max_lon_span=max_span[0], max_lat_span=max_span[1])
    geom_expr = "ST_SimplifyPreserveTopology(geom, :tol)" if simplify > 0.0 else "geom"
    params: dict[str, Any] = {"tol": simplify, "limit": limit, "offset": offset}
    bbox_clause = ""
    if parsed:
        bbox_clause = (
            "ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )

    if layer == "provinces":
        where = f"WHERE {bbox_clause}" if bbox_clause else ""
        total = int(
            await _fetch_scalar(
                conn, f"SELECT count(*) FROM flood.flood_provinces {where}", params
            )
        )
        rows = await _fetch_all(
            conn,
            f"""
            SELECT province_id AS id, province_code, province_name_tr, province_name_en,
                   area_km2_geodesic, authority_status, geometry_quality_status,
                   ST_AsGeoJSON({geom_expr}, 5)::jsonb AS geometry
            FROM flood.flood_provinces
            {where}
            ORDER BY province_code
            LIMIT :limit OFFSET :offset
            """,
            params,
        )
        meta = {
            "layer": layer,
            "data_source": "POSTGIS",
            "table": "flood.flood_provinces",
            "source": "geoBoundaries gbOpen TUR ADM1",
            "dataset_version": "gbOpen-current",
            "license": "Creative Commons Attribution-ShareAlike 2.0",
            "srid": 4326,
            "simplify_tolerance_deg": simplify,
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    elif layer in ("hydrobasins_l6", "hydrobasins_l8"):
        lvl = 6 if layer == "hydrobasins_l6" else 8
        clauses = ["basin_level = :lvl"]
        params["lvl"] = lvl
        if turkey_only:
            clauses.append("intersects_turkey = TRUE")
        if bbox_clause:
            clauses.append(bbox_clause)
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            await _fetch_scalar(
                conn, f"SELECT count(*) FROM flood.flood_basins {where}", params
            )
        )
        rows = await _fetch_all(
            conn,
            f"""
            SELECT hybas_id::text AS id, hybas_id, pfaf_id, basin_level,
                   official_basin_code AS approx_official_basin_code,
                   sub_area_km2, up_area_km2, coverage_scope,
                   intersects_turkey, within_turkey,
                   ST_AsGeoJSON({geom_expr}, 5)::jsonb AS geometry
            FROM flood.flood_basins
            {where}
            ORDER BY hybas_id
            LIMIT :limit OFFSET :offset
            """,
            params,
        )
        meta = {
            "layer": layer,
            "data_source": "POSTGIS",
            "table": "flood.flood_basins",
            "source": f"WWF HydroSHEDS HydroBASINS v1c (Level {lvl})",
            "dataset_version": "v1c",
            "license": "HydroSHEDS Academic/Research Licence",
            "srid": 4326,
            "turkey_only": turkey_only,
            "simplify_tolerance_deg": simplify,
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    else:  # hydrorivers
        clauses = ["strahler_order >= :ms"]
        params["ms"] = min_strahler
        if turkey_only:
            clauses.append("intersects_turkey = TRUE")
        if bbox_clause:
            clauses.append(bbox_clause)
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            await _fetch_scalar(
                conn, f"SELECT count(*) FROM flood.flood_river_reaches {where}", params
            )
        )
        rows = await _fetch_all(
            conn,
            f"""
            SELECT hyriv_id::text AS id, hyriv_id, next_down, main_riv,
                   strahler_order, length_km, up_area_km2, dis_av_cms,
                   coverage_scope, intersects_turkey, within_turkey,
                   ST_AsGeoJSON({geom_expr}, 5)::jsonb AS geometry
            FROM flood.flood_river_reaches
            {where}
            ORDER BY strahler_order DESC, hyriv_id
            LIMIT :limit OFFSET :offset
            """,
            params,
        )
        meta = {
            "layer": layer,
            "data_source": "POSTGIS",
            "table": "flood.flood_river_reaches",
            "source": "WWF HydroSHEDS HydroRIVERS v10",
            "dataset_version": "v10",
            "license": "HydroSHEDS Academic/Research Licence",
            "srid": 4326,
            "turkey_only": turkey_only,
            "min_strahler": min_strahler,
            "simplify_tolerance_deg": simplify,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    features = [
        {
            "type": "Feature",
            "id": r["id"],
            "geometry": r["geometry"],
            "properties": {k: v for k, v in r.items() if k not in ("id", "geometry")},
        }
        for r in rows
    ]
    return _geojson_response(
        {
            "type": "FeatureCollection",
            "features": features,
            "metadata": meta,
        }
    )


@router.get("/map/tiles/{layer}/{z}/{x}/{y}.mvt")
async def get_map_mvt_tile(
    conn: FloodDatabase,
    layer: LayerName,
    z: int,
    x: int,
    y: int,
    turkey_only: bool = Query(default=False),
) -> Response:
    _validate_zxy(z, x, y)
    params: dict[str, Any] = {"z": z, "x": x, "y": y, "layer_name": layer}

    if layer == "provinces":
        sql = """
        WITH bounds AS (
            SELECT ST_TileEnvelope(:z, :x, :y) AS env_3857,
                   ST_Transform(ST_TileEnvelope(:z, :x, :y), 4326) AS env_4326
        ),
        mvtgeom AS (
            SELECT
                p.province_code,
                p.province_name_tr,
                p.province_name_en,
                p.area_km2_geodesic,
                ST_AsMVTGeom(
                    ST_Transform(p.geom, 3857),
                    bounds.env_3857,
                    4096,
                    64,
                    true
                ) AS geom
            FROM flood.flood_provinces p, bounds
            WHERE ST_Intersects(p.geom, bounds.env_4326)
            LIMIT 200
        )
        SELECT ST_AsMVT(mvtgeom.*, :layer_name, 4096, 'geom')
        FROM mvtgeom
        WHERE geom IS NOT NULL
        """
    elif layer in ("hydrobasins_l6", "hydrobasins_l8"):
        params["lvl"] = 6 if layer == "hydrobasins_l6" else 8
        tr_clause = "AND b.intersects_turkey = TRUE" if turkey_only else ""
        sql = f"""
        WITH bounds AS (
            SELECT ST_TileEnvelope(:z, :x, :y) AS env_3857,
                   ST_Transform(ST_TileEnvelope(:z, :x, :y), 4326) AS env_4326
        ),
        mvtgeom AS (
            SELECT
                b.hybas_id,
                b.basin_level,
                b.official_basin_code,
                b.sub_area_km2,
                b.intersects_turkey,
                b.coverage_scope,
                ST_AsMVTGeom(
                    ST_Transform(b.geom, 3857),
                    bounds.env_3857,
                    4096,
                    64,
                    true
                ) AS geom
            FROM flood.flood_basins b, bounds
            WHERE b.basin_level = :lvl
              {tr_clause}
              AND ST_Intersects(b.geom, bounds.env_4326)
            LIMIT 2000
        )
        SELECT ST_AsMVT(mvtgeom.*, :layer_name, 4096, 'geom')
        FROM mvtgeom
        WHERE geom IS NOT NULL
        """
    else:  # hydrorivers
        params["min_strahler"] = _strahler_floor_for_zoom(z)
        tr_clause = "AND r.intersects_turkey = TRUE" if turkey_only else ""
        sql = f"""
        WITH bounds AS (
            SELECT ST_TileEnvelope(:z, :x, :y) AS env_3857,
                   ST_Transform(ST_TileEnvelope(:z, :x, :y), 4326) AS env_4326
        ),
        mvtgeom AS (
            SELECT
                r.hyriv_id,
                r.strahler_order,
                r.length_km,
                r.intersects_turkey,
                ST_AsMVTGeom(
                    ST_Transform(r.geom, 3857),
                    bounds.env_3857,
                    4096,
                    64,
                    true
                ) AS geom
            FROM flood.flood_river_reaches r, bounds
            WHERE r.strahler_order >= :min_strahler
              {tr_clause}
              AND ST_Intersects(r.geom, bounds.env_4326)
            LIMIT 5000
        )
        SELECT ST_AsMVT(mvtgeom.*, :layer_name, 4096, 'geom')
        FROM mvtgeom
        WHERE geom IS NOT NULL
        """

    tile_bytes = await _fetch_scalar(conn, sql, params)
    raw = bytes(tile_bytes) if tile_bytes else b""
    if not raw:
        return Response(
            status_code=204,
            media_type="application/vnd.mapbox-vector-tile",
            headers={"X-AFET360-Source": "PostGIS"},
        )
    if len(raw) > MAX_MVT_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Vector tile exceeds size guard; zoom in for finer detail.",
        )
    return Response(
        content=raw,
        status_code=200,
        media_type="application/vnd.mapbox-vector-tile",
        headers={
            "Cache-Control": "public, max-age=3600",
            "X-AFET360-Source": "PostGIS",
        },
    )


# Mount FL-2 Historical Flood Event Catalog & FL-3 Analysis routes under /api/v1/flood/*
from .analysis_routes import analysis_router as _fl3_analysis_router  # noqa: E402
from .event_routes import event_router as _fl2_event_router  # noqa: E402

router.include_router(_fl2_event_router)
router.include_router(_fl3_analysis_router)
