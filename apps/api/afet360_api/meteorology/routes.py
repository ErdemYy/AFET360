"""Read-only MET-0 + MET-1 Meteorology API endpoints (`/api/v1/meteorology/*`).

- Preserves all 9 MET-0 metadata/registry endpoints untouched.
- Adds 15 MET-1 national geography, grid, crosswalk, station, observation, quality,
  and map-layer endpoints backed by live PostgreSQL/PostGIS queries.
- Returns `CONNECTED_EMPTY` when live tables are empty (never hard-codes offline counts),
  and `503` when the database is unavailable.
- Preserves existing Phase 2B `/api/v1/weather/*` pilot endpoints untouched.
"""

from datetime import timedelta
import json
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from afet360_api.operational.routes import Database
from afet360_api.science.common import Contract, DataOrigin, UtcTime

from .capabilities import (
    ClimatologyDefinitionsResponse,
    ForecastStatusResponse,
    MeteorologyCapabilitiesResponse,
    ModelStatusResponse,
    get_climatology_definitions,
    get_forecast_status,
    get_geography_overview,
    get_meteorology_capabilities,
    get_model_status,
)
from .contracts import NationalGeographyOverview
from .scientific_readiness import (
    ScientificReadinessResponse,
    evaluate_meteorology_readiness,
)
from .source_registry import (
    METEOROLOGY_SOURCES,
    MeteorologySourceEntry,
    evaluate_source_ingestion_gate,
)
from .taxonomy import (
    CROSS_HAZARD_RELATIONS,
    METEOROLOGICAL_CONCEPTS,
    METEOROLOGICAL_TAXONOMY,
    CrossHazardRelationContract,
    HazardTaxonomyEntry,
    MeteorologicalConceptDefinition,
)
from .variable_registry import METEOROLOGY_VARIABLES, MeteorologicalVariableEntry

router = APIRouter(
    prefix="/api/v1/meteorology",
    tags=["Meteorology"],
    responses={503: {"description": "Database unavailable"}},
)

Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=50_000)]
DbStatus = Literal["CONNECTED_POPULATED", "CONNECTED_EMPTY", "FILTERED_EMPTY"]
MAX_GEOMETRY_RESPONSE_BYTES = 2 * 1024 * 1024


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    parts = bbox.split(",")
    if len(parts) != 4:
        raise HTTPException(
            status_code=422, detail="bbox must be min_lon,min_lat,max_lon,max_lat"
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p.strip()) for p in parts)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="bbox coordinates must be numeric"
        ) from exc
    if not (-180 <= min_lon < max_lon <= 180 and -90 <= min_lat < max_lat <= 90):
        raise HTTPException(status_code=422, detail="Invalid WGS84 bbox bounds")
    return (min_lon, min_lat, max_lon, max_lat)


async def _set_query_timeout(connection: Database) -> None:
    await connection.execute(text("SET LOCAL statement_timeout = '5000ms'"))


# ---------------------------------------------------------------------------
# MET-0 Read-Only Metadata & Registry Endpoints (9 endpoints preserved)
# ---------------------------------------------------------------------------


class TaxonomyResponse(Contract):
    taxonomy_version: Literal["met0.taxonomy.v1"] = "met0.taxonomy.v1"
    hazard_count: int
    concept_count: int
    cross_hazard_relation_count: int
    hazards: tuple[HazardTaxonomyEntry, ...]
    concepts: tuple[MeteorologicalConceptDefinition, ...]
    cross_hazard_relations: tuple[CrossHazardRelationContract, ...]


class SourceRegistryItemWithGate(Contract):
    source: MeteorologySourceEntry
    ingestion_gate: dict[str, object]


class SourcesResponse(Contract):
    registry_version: Literal["met0.sources.v1"] = "met0.sources.v1"
    fail_closed_policy: Literal[True] = True
    total_count: int
    eligible_count: int
    blocked_count: int
    items: tuple[SourceRegistryItemWithGate, ...]


class VariablesResponse(Contract):
    registry_version: Literal["met0.variables.v1"] = "met0.variables.v1"
    total_count: int
    items: tuple[MeteorologicalVariableEntry, ...]


@router.get("/capabilities", response_model=MeteorologyCapabilitiesResponse)
async def capabilities() -> MeteorologyCapabilitiesResponse:
    return get_meteorology_capabilities()


@router.get("/taxonomy", response_model=TaxonomyResponse)
async def taxonomy() -> TaxonomyResponse:
    return TaxonomyResponse(
        hazard_count=len(METEOROLOGICAL_TAXONOMY),
        concept_count=len(METEOROLOGICAL_CONCEPTS),
        cross_hazard_relation_count=len(CROSS_HAZARD_RELATIONS),
        hazards=METEOROLOGICAL_TAXONOMY,
        concepts=METEOROLOGICAL_CONCEPTS,
        cross_hazard_relations=CROSS_HAZARD_RELATIONS,
    )


@router.get("/sources", response_model=SourcesResponse)
async def sources(
    origin: DataOrigin | None = Query(default=None),
    eligible_only: bool = Query(default=False),
) -> SourcesResponse:
    filtered = [
        entry
        for entry in METEOROLOGY_SOURCES
        if (origin is None or entry.data_origin == origin)
        and (not eligible_only or entry.production_ingestion_eligible)
    ]
    items = tuple(
        SourceRegistryItemWithGate(
            source=entry,
            ingestion_gate=evaluate_source_ingestion_gate(entry),
        )
        for entry in filtered
    )
    eligible_count = sum(
        1 for item in items if item.source.production_ingestion_eligible
    )
    return SourcesResponse(
        total_count=len(items),
        eligible_count=eligible_count,
        blocked_count=len(items) - eligible_count,
        items=items,
    )


@router.get("/variables", response_model=VariablesResponse)
async def variables(
    vertical_level: str | None = Query(default=None, max_length=64),
) -> VariablesResponse:
    filtered = [
        entry
        for entry in METEOROLOGY_VARIABLES
        if vertical_level is None
        or vertical_level.lower() in entry.vertical_level.lower()
    ]
    return VariablesResponse(
        total_count=len(filtered),
        items=tuple(filtered),
    )


@router.get("/scientific-readiness", response_model=ScientificReadinessResponse)
async def scientific_readiness() -> ScientificReadinessResponse:
    return evaluate_meteorology_readiness()


@router.get("/geography/overview", response_model=NationalGeographyOverview)
async def geography_overview() -> NationalGeographyOverview:
    return get_geography_overview()


@router.get("/climatology/definitions", response_model=ClimatologyDefinitionsResponse)
async def climatology_definitions() -> ClimatologyDefinitionsResponse:
    return get_climatology_definitions()


@router.get("/forecast-status", response_model=ForecastStatusResponse)
async def forecast_status() -> ForecastStatusResponse:
    return get_forecast_status()


@router.get("/model-status", response_model=ModelStatusResponse)
async def model_status() -> ModelStatusResponse:
    return get_model_status()


# ---------------------------------------------------------------------------
# MET-1 Live Database-Backed Read-Only Endpoints (15 endpoints)
# ---------------------------------------------------------------------------


class PaginatedDbResponse(Contract):
    database_status: DbStatus
    total_count: int
    limit: int
    offset: int
    next_offset: int | None
    items: list[dict[str, object]]


@router.get("/geography/provinces", response_model=PaginatedDbResponse)
async def list_provinces(
    connection: Database,
    region: str | None = Query(default=None, max_length=64),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = ""
        if region:
            where = "WHERE region_en = :region OR region_tr = :region"
            params["region"] = region
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_provinces {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT province_id, shape_iso, name_tr, name_en, region_tr, region_en,
                           geometry_sha256, bbox_min_lon, bbox_min_lat, bbox_max_lon, bbox_max_lat,
                           representative_lon, representative_lat, geodesic_area_km2,
                           elevation_context_available, source_dataset_id, source_revision, attribution
                    FROM meteorology.meteorology_provinces
                    {where}
                    ORDER BY province_id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/geography/provinces/{province_id}")
async def get_province(province_id: str, connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT province_id, shape_iso, name_tr, name_en, region_tr, region_en,
                           geometry_sha256, bbox_min_lon, bbox_min_lat, bbox_max_lon, bbox_max_lat,
                           representative_lon, representative_lat, geodesic_area_km2,
                           elevation_context_available, source_dataset_id, source_revision, attribution
                    FROM meteorology.meteorology_provinces
                    WHERE province_id = :pid
                    """
                    ),
                    {"pid": province_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Province not found")
    return dict(row)


@router.get("/geography/provinces/{province_id}/geometry")
async def get_province_geometry(
    province_id: str, connection: Database
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT province_id, name_tr, geometry_sha256, source_revision,
                           ST_AsGeoJSON(geom) AS geojson
                    FROM meteorology.meteorology_provinces
                    WHERE province_id = :pid
                    """
                    ),
                    {"pid": province_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Province geometry not found")
    raw_geojson = str(row["geojson"] or "")
    if not raw_geojson:
        raise HTTPException(status_code=422, detail="Empty province geometry")
    if len(raw_geojson.encode("utf-8")) > MAX_GEOMETRY_RESPONSE_BYTES:
        raise HTTPException(
            status_code=413, detail="Geometry payload exceeds 2 MiB limit"
        )
    geom_obj = json.loads(raw_geojson)
    if not geom_obj.get("coordinates"):
        raise HTTPException(
            status_code=422, detail="Invalid empty geometry coordinates"
        )
    return {
        "type": "Feature",
        "id": row["province_id"],
        "properties": {
            "province_id": row["province_id"],
            "name_tr": row["name_tr"],
            "geometry_sha256": row["geometry_sha256"],
            "source_revision": row["source_revision"],
        },
        "geometry": geom_obj,
    }


@router.get("/geography/coverage")
async def get_geography_coverage(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        prov_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_provinces")
                )
            ).scalar_one()
        )
        grid_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_grid_definitions"
                    )
                )
            ).scalar_one()
        )
        cell_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_grid_cells")
                )
            ).scalar_one()
        )
        cw_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_grid_crosswalk")
                )
            ).scalar_one()
        )
        st_prov_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(DISTINCT province_id) FROM meteorology.meteorology_stations "
                        "WHERE province_id IS NOT NULL"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if prov_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_provinces": prov_cnt,
        "persisted_grid_definitions": grid_cnt,
        "persisted_grid_cells": cell_cnt,
        "persisted_crosswalk_links": cw_cnt,
        "provinces_with_persisted_station_metadata": st_prov_cnt,
        "administrative_reference_distinct_from_observation_coverage": True,
        "model_status": "MODEL_NOT_TRAINED",
    }


@router.get("/grids", response_model=PaginatedDbResponse)
async def list_grids(
    connection: Database, limit: Limit = 50, offset: Offset = 0
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_grid_definitions"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT grid_id, grid_version, crs, origin_lon_or_x, origin_lat_or_y,
                           resolution_label, cell_count, provisional, is_native_meteorological_grid,
                           source_support, mapping_method, scientific_note
                    FROM meteorology.meteorology_grid_definitions
                    ORDER BY grid_id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {"limit": limit + 1, "offset": offset},
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/grids/{grid_id}/cells", response_model=PaginatedDbResponse)
async def list_grid_cells(
    grid_id: str,
    connection: Database,
    bbox: str | None = Query(default=None),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    parsed_bbox = _parse_bbox(bbox)
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {
            "grid_id": grid_id,
            "limit": limit + 1,
            "offset": offset,
        }
        where = "WHERE grid_id = :grid_id"
        if parsed_bbox is not None:
            where += " AND ST_Intersects(geom, ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326))"
            params.update(
                min_lon=parsed_bbox[0],
                min_lat=parsed_bbox[1],
                max_lon=parsed_bbox[2],
                max_lat=parsed_bbox[3],
            )
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_grid_cells {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT grid_id, cell_id, crs, center_lon, center_lat, cell_area_km2,
                           turkiye_intersection_fraction, land_fraction, boundary_status,
                           source_support, mapping_method
                    FROM meteorology.meteorology_grid_cells
                    {where}
                    ORDER BY cell_id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/grids/crosswalk", response_model=PaginatedDbResponse)
async def list_grid_crosswalk(
    connection: Database,
    source_grid_id: str | None = Query(default=None, max_length=128),
    target_type: Literal["PROVINCE", "RESEARCH_GRID_10KM"] | None = Query(default=None),
    target_id: str | None = Query(default=None, max_length=128),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if source_grid_id:
            clauses.append("source_grid_id = :source_grid_id")
            params["source_grid_id"] = source_grid_id
        if target_type:
            clauses.append("target_type = :target_type")
            params["target_type"] = target_type
        if target_id:
            clauses.append("target_id = :target_id")
            params["target_id"] = target_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_grid_crosswalk {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, source_grid_id, source_cell_id, target_type, target_id,
                           intersection_area_km2, area_fraction_of_target, mapping_algorithm,
                           spatial_support, source_resolution, is_downscaling_model, uncertainty_note
                    FROM meteorology.meteorology_grid_crosswalk
                    {where}
                    ORDER BY id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/stations/statistics")
async def get_station_statistics(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        total_stations = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_stations")
                )
            ).scalar_one()
        )
        by_ds_rows = (
            await connection.execute(
                text(
                    "SELECT source_dataset_id, COUNT(*) AS cnt "
                    "FROM meteorology.meteorology_stations GROUP BY source_dataset_id ORDER BY 1"
                )
            )
        ).mappings()
        alias_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_station_aliases")
                )
            ).scalar_one()
        )
        prov_cov = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(DISTINCT province_id) FROM meteorology.meteorology_stations "
                        "WHERE province_id IS NOT NULL"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if total_stations > 0
        else "CONNECTED_EMPTY",
        "station_record_count": total_stations,
        "by_source_dataset": {
            str(r["source_dataset_id"]): int(r["cnt"]) for r in by_ds_rows
        },
        "candidate_alias_links": alias_cnt,
        "confirmed_independent_physical_station_count": None,
        "provinces_with_station_metadata": prov_cov,
        "reconciliation_note": (
            "Station record count is NOT equal to confirmed independent physical stations; "
            "GHCN and ISD aliases are tracked without blind auto-merging."
        ),
    }


@router.get("/stations", response_model=PaginatedDbResponse)
async def list_stations(
    connection: Database,
    province_id: str | None = Query(default=None, max_length=64),
    source_dataset_id: str | None = Query(default=None, max_length=128),
    bbox: str | None = Query(default=None),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    parsed_bbox = _parse_bbox(bbox)
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if province_id:
            clauses.append("province_id = :province_id")
            params["province_id"] = province_id
        if source_dataset_id:
            clauses.append("source_dataset_id = :source_dataset_id")
            params["source_dataset_id"] = source_dataset_id
        if parsed_bbox is not None:
            clauses.append(
                "ST_Intersects(geom, ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326))"
            )
            params.update(
                min_lon=parsed_bbox[0],
                min_lat=parsed_bbox[1],
                max_lon=parsed_bbox[2],
                max_lat=parsed_bbox[3],
            )
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_stations {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT station_uid, provider_station_id, source_dataset_id, source_revision,
                           station_name, country_code, latitude, longitude, elevation_m,
                           province_id, wmo_id, icao_id, usaf_wban, record_start, record_end,
                           observation_type, license, attribution
                    FROM meteorology.meteorology_stations
                    {where}
                    ORDER BY station_uid
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/stations/{station_id}")
async def get_station(station_id: str, connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT station_uid, provider_station_id, source_dataset_id, source_revision,
                           station_name, country_code, latitude, longitude, elevation_m,
                           province_id, wmo_id, icao_id, usaf_wban, record_start, record_end,
                           observation_type, location_uncertainty_note, station_history,
                           license, attribution
                    FROM meteorology.meteorology_stations
                    WHERE station_uid = :sid OR provider_station_id = :sid
                    LIMIT 1
                    """
                    ),
                    {"sid": station_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Station not found")
    return dict(row)


@router.get("/stations/{station_id}/coverage")
async def get_station_coverage(
    station_id: str, connection: Database
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT c.station_uid, c.variable_id, c.first_year, c.last_year,
                           c.available_years_1991_2020, c.complete_years_1991_2020,
                           c.daily_completeness_1991_2020, c.longest_gap_days,
                           c.met3_candidate_eligible
                    FROM meteorology.meteorology_station_variable_coverage c
                    JOIN meteorology.meteorology_stations s ON s.station_uid = c.station_uid
                    WHERE s.station_uid = :sid OR s.provider_station_id = :sid
                    ORDER BY c.variable_id
                    """
                ),
                {"sid": station_id},
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "station_id": station_id,
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "baseline_period_candidate": "1991-2020",
        "baseline_frozen": False,
        "variables": items,
    }


@router.get("/stations/{station_id}/observations", response_model=PaginatedDbResponse)
async def get_station_observations(
    station_id: str,
    connection: Database,
    variable_id: str | None = Query(default=None, max_length=64),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    if (start is None) != (end is None):
        raise HTTPException(
            status_code=422, detail="Supply both start and end UTC timestamps"
        )
    if start is not None and end is not None:
        if end <= start or (end - start) > timedelta(days=366):
            raise HTTPException(
                status_code=422,
                detail="Observation query range must be > 0 and <= 366 days",
            )
    try:
        await _set_query_timeout(connection)
        clauses = ["(s.station_uid = :sid OR s.provider_station_id = :sid)"]
        params: dict[str, object] = {
            "sid": station_id,
            "limit": limit + 1,
            "offset": offset,
        }
        if not include_synthetic:
            clauses.append("o.is_synthetic = FALSE")
        if variable_id:
            clauses.append("o.variable_id = :variable_id")
            params["variable_id"] = variable_id
        if start is not None and end is not None:
            clauses.append(
                "o.observation_time_utc >= :start AND o.observation_time_utc < :end"
            )
            params.update(start=start, end=end)
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"""
                        SELECT COUNT(*)
                        FROM meteorology.meteorology_observations o
                        JOIN meteorology.meteorology_stations s ON s.station_uid = o.station_uid
                        {where}
                        """
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT o.station_uid, o.source_dataset_id, o.variable_id,
                           o.observation_time_utc, o.observation_date, o.interval_hours,
                           o.value, o.unit, o.is_trace, o.is_multi_day_accumulation,
                           o.measurement_flag, o.quality_flag, o.source_flag, o.report_type,
                           o.quality_status, o.scientific_eligible, o.is_synthetic, o.quality_note
                    FROM meteorology.meteorology_observations o
                    JOIN meteorology.meteorology_stations s ON s.station_uid = o.station_uid
                    {where}
                    ORDER BY o.observation_time_utc, o.variable_id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return PaginatedDbResponse(
        database_status="CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/observations/coverage")
async def get_observations_coverage(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT source_dataset_id, variable_id, is_synthetic,
                           COUNT(*) AS record_count,
                           COUNT(*) FILTER (WHERE scientific_eligible) AS eligible_count,
                           MIN(observation_date) AS min_date,
                           MAX(observation_date) AS max_date
                    FROM meteorology.meteorology_observations
                    GROUP BY source_dataset_id, variable_id, is_synthetic
                    ORDER BY 1, 2, 3
                    """
                )
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "real_vs_synthetic_separated": True,
        "homogenization_applied": False,
        "items": items,
    }


@router.get("/data-quality")
async def get_data_quality(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT id, source_dataset_id, source_revision, scope_label,
                           total_records, valid_count, suspect_count, rejected_count,
                           unassessed_count, missingness_fraction, homogenization_applied,
                           notes, evaluated_at
                    FROM meteorology.meteorology_data_quality
                    ORDER BY evaluated_at DESC, id DESC
                    LIMIT 100
                    """
                )
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "extreme_outliers_auto_deleted": False,
        "items": items,
    }


@router.get("/map/layers")
async def get_map_layers(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        prov_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_provinces")
                )
            ).scalar_one()
        )
        grid_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_grid_cells")
                )
            ).scalar_one()
        )
        st_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_stations")
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": (
            "CONNECTED_POPULATED"
            if (prov_cnt + grid_cnt + st_cnt) > 0
            else "CONNECTED_EMPTY"
        ),
        "model_status": "MODEL_NOT_TRAINED",
        "official_warning_layer_active": False,
        "layers": [
            {
                "layer_slug": "turkiye_provinces_adm1",
                "title": "Türkiye 81 İl İdari Referansı (geoBoundaries ADM1)",
                "geometry_type": "MultiPolygon",
                "persisted_count": prov_cnt,
                "endpoint": "/api/v1/meteorology/geography/provinces",
            },
            {
                "layer_slug": "era5_native_025deg_grid",
                "title": "Native ERA5 0.25° Meteorolojik Grid",
                "geometry_type": "Polygon",
                "persisted_count": grid_cnt,
                "endpoint": "/api/v1/meteorology/grids/era5_native_025deg_v1/cells",
            },
            {
                "layer_slug": "meteorology_stations_national",
                "title": "Ulusal Meteoroloji İstasyon Sicili (NOAA GHCN-Daily / ISD)",
                "geometry_type": "Point",
                "persisted_count": st_cnt,
                "endpoint": "/api/v1/meteorology/stations",
            },
        ],
    }
