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
from .climatology_engine import (
    BASELINE_TARGET_DAYS,
    EVALUATION_TARGET_DAYS,
    MET3_CROSS_HAZARD_HANDOFFS,
    MET3_ETCCDI_INDEX_REGISTRY,
    TOTAL_TARGET_DAYS,
)
from .contracts import NationalGeographyOverview
from .precipitation_wind import (
    MET5_CONCEPT_REGISTRY,
    MET5_CROSS_HAZARD_HANDOFFS,
    MET5_PRECIPITATION_DEFINITIONS,
    MET5_WIND_DEFINITIONS,
    SUPPORTED_ACCUMULATION_DURATIONS_HOURS,
)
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
from .temperature_extremes import (
    MET4_CONCEPT_REGISTRY,
    MET4_EPISODE_DEFINITIONS,
    evaluate_ehf_and_heat_stress_feasibility,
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


# ---------------------------------------------------------------------------
# MET-2 Live Database-Backed Historical Severe Weather Inventory (13 endpoints)
# Static routes declared strictly BEFORE dynamic `/events/{event_id}` routes!
# ---------------------------------------------------------------------------


@router.get("/events/statistics")
async def get_events_statistics(
    connection: Database, include_synthetic: bool = Query(default=False)
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        total_events = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_extreme_events {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        by_hazard_rows = (
            await connection.execute(
                text(
                    f"SELECT hazard_type, COUNT(*) AS cnt FROM meteorology.meteorology_extreme_events "
                    f"{syn_clause} GROUP BY hazard_type ORDER BY 1"
                )
            )
        ).mappings()
        src_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_event_source_records {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        agg_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_aggregate_statistics"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if total_events > 0
        else "CONNECTED_EMPTY",
        "canonical_event_records": total_events,
        "source_event_records": src_cnt,
        "aggregate_summary_records": agg_cnt,
        "confirmed_independent_physical_events": None,
        "aggregate_mixed_with_event_records": False,
        "by_hazard_type": {
            str(r["hazard_type"]): int(r["cnt"]) for r in by_hazard_rows
        },
    }


@router.get("/events/geojson")
async def get_events_geojson(
    connection: Database,
    bbox: str | None = Query(default=None),
    hazard_type: str | None = Query(default=None, max_length=64),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    try:
        await _set_query_timeout(connection)
        clauses = ["g.geom IS NOT NULL", "e.is_within_turkiye_boundary = TRUE"]
        params: dict[str, object] = {"limit": limit}
        if not include_synthetic:
            clauses.append("e.is_synthetic = FALSE")
        if hazard_type:
            clauses.append("e.hazard_type = :hazard_type")
            params["hazard_type"] = hazard_type
        if parsed_bbox is not None:
            clauses.append(
                "ST_Intersects(g.geom, ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326))"
            )
            params.update(
                min_lon=parsed_bbox[0],
                min_lat=parsed_bbox[1],
                max_lon=parsed_bbox[2],
                max_lat=parsed_bbox[3],
            )
        where = "WHERE " + " AND ".join(clauses)
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT e.event_id, e.hazard_type, e.occurrence_date_precision,
                           e.occurrence_date_text, g.precision_class, g.geometry_role,
                           g.is_district_centroid_fallback, ST_AsGeoJSON(g.geom) AS geojson
                    FROM meteorology.meteorology_extreme_events e
                    JOIN meteorology.meteorology_event_geometries g ON g.event_id = e.event_id
                    {where}
                    ORDER BY e.event_id
                    LIMIT :limit
                    """
                ),
                params,
            )
        ).mappings()
        features = []
        total_bytes = 0
        for r in rows:
            raw_g = str(r["geojson"] or "")
            total_bytes += len(raw_g.encode("utf-8"))
            if total_bytes > MAX_GEOMETRY_RESPONSE_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="GeoJSON response exceeds 2 MiB payload limit",
                )
            features.append(
                {
                    "type": "Feature",
                    "id": r["event_id"],
                    "properties": {
                        "event_id": r["event_id"],
                        "hazard_type": r["hazard_type"],
                        "occurrence_date_precision": r["occurrence_date_precision"],
                        "occurrence_date_text": r["occurrence_date_text"],
                        "precision_class": r["precision_class"],
                        "geometry_role": r["geometry_role"],
                        "is_district_centroid_fallback": r[
                            "is_district_centroid_fallback"
                        ],
                    },
                    "geometry": json.loads(raw_g),
                }
            )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "type": "FeatureCollection",
        "database_status": "CONNECTED_POPULATED" if features else "CONNECTED_EMPTY",
        "features": features,
    }


@router.get("/events/coverage")
async def get_events_coverage(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT scope_id, geographic_scope, population_reporting_bias,
                           media_reporting_bias, urban_rural_bias,
                           radar_and_station_coverage_note, reporting_practice_change_note,
                           negative_labels_generated, absence_of_record_means_zero_events
                    FROM meteorology.meteorology_event_observation_coverage
                    ORDER BY scope_id
                    """
                )
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "negative_labels_generated": False,
        "absence_of_record_means_zero_events": False,
        "items": items,
    }


@router.get("/events/quality")
async def get_events_quality(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT id, dimension, status, detail, evaluated_at
                    FROM meteorology.meteorology_event_quality
                    ORDER BY id DESC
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
        "items": items,
    }


@router.get("/events", response_model=PaginatedDbResponse)
async def list_events(
    connection: Database,
    hazard_type: str | None = Query(default=None, max_length=64),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        unfiltered_total = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_extreme_events")
                )
            ).scalar_one()
        )
        clauses = ["is_within_turkiye_boundary = TRUE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if hazard_type:
            clauses.append("hazard_type = :hazard_type")
            params["hazard_type"] = hazard_type
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_extreme_events {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT event_id, hazard_type, concept_class, occurrence_date_precision,
                           occurrence_window_start_utc, occurrence_window_end_utc,
                           occurrence_date_text, observation_coverage, reporting_bias_note,
                           verification_status, independent_event_count, is_official_warning,
                           is_synthetic
                    FROM meteorology.meteorology_extreme_events
                    {where}
                    ORDER BY event_id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    db_status: DbStatus = (
        "CONNECTED_POPULATED"
        if total > 0
        else ("FILTERED_EMPTY" if unfiltered_total > 0 else "CONNECTED_EMPTY")
    )
    return PaginatedDbResponse(
        database_status=db_status,
        total_count=total,
        limit=limit,
        offset=offset,
        next_offset=offset + limit if len(items) > limit else None,
        items=items[:limit],
    )


@router.get("/events/{event_id}")
async def get_event_detail(event_id: str, connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT event_id, hazard_type, concept_class, occurrence_date_precision,
                           occurrence_window_start_utc, occurrence_window_end_utc,
                           occurrence_date_text, is_within_turkiye_boundary,
                           observation_coverage, reporting_bias_note, verification_status,
                           reconciliation_evidence, independent_event_count,
                           is_official_warning, is_synthetic
                    FROM meteorology.meteorology_extreme_events
                    WHERE event_id = :eid
                    """
                    ),
                    {"eid": event_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return dict(row)


@router.get("/events/{event_id}/sources")
async def get_event_sources(
    event_id: str,
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "AND r.is_synthetic = FALSE"
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT r.source_record_id, r.source_dataset_id, r.source_revision,
                           sr.license_status, sr.production_ingestion_eligible,
                           r.hazard_type, r.occurrence_date_precision, r.occurrence_date_text,
                           r.report_date, r.publication_date, r.verification_evidence,
                           r.quality_level, l.link_role
                    FROM meteorology.meteorology_event_source_links l
                    JOIN meteorology.meteorology_event_source_records r
                      ON r.source_record_id = l.source_record_id
                    JOIN meteorology.meteorology_source_registry sr
                      ON sr.dataset_id = r.source_dataset_id
                    WHERE l.event_id = :eid
                      AND sr.license_status IN ('OPEN_VERIFIED', 'NON_COMMERCIAL_FREE_VERIFIED', 'AUTH_AND_TERMS_REQUIRED')
                      {syn_clause}
                    ORDER BY r.source_record_id
                    """
                ),
                {"eid": event_id},
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "event_id": event_id,
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "license_filtered": True,
        "items": items,
    }


@router.get("/events/{event_id}/geometry")
async def get_event_geometry(event_id: str, connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT geometry_id, precision_class, geometry_role,
                           is_district_centroid_fallback, is_buffer_footprint,
                           is_within_turkiye_boundary, spatial_uncertainty_km,
                           location_description, ST_AsGeoJSON(geom) AS geojson
                    FROM meteorology.meteorology_event_geometries
                    WHERE event_id = :eid
                    ORDER BY geometry_id
                    """
                ),
                {"eid": event_id},
            )
        ).mappings()
        items = []
        for r in rows:
            raw_g = r["geojson"]
            items.append(
                {
                    "geometry_id": r["geometry_id"],
                    "precision_class": r["precision_class"],
                    "geometry_role": r["geometry_role"],
                    "is_district_centroid_fallback": r["is_district_centroid_fallback"],
                    "is_buffer_footprint": r["is_buffer_footprint"],
                    "is_within_turkiye_boundary": r["is_within_turkiye_boundary"],
                    "spatial_uncertainty_km": r["spatial_uncertainty_km"],
                    "location_description": r["location_description"],
                    "geometry": json.loads(str(raw_g)) if raw_g else None,
                }
            )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "event_id": event_id,
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "items": items,
    }


@router.get("/events/{event_id}/impacts")
async def get_event_impacts(
    event_id: str,
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "AND i.is_synthetic = FALSE"
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT i.impact_id, i.source_dataset_id, i.source_revision,
                           sr.license_status, sr.production_ingestion_eligible,
                           i.fatalities, i.injuries,
                           i.agricultural_damage_note, i.infrastructure_damage_note,
                           i.building_damage_note, i.transportation_disruption_note,
                           i.economic_loss_amount, i.economic_loss_currency, i.economic_loss_price_year,
                           i.affected_population, i.conflict_evidence, i.is_synthetic
                    FROM meteorology.meteorology_impact_reports i
                    JOIN meteorology.meteorology_source_registry sr
                      ON sr.dataset_id = i.source_dataset_id
                    WHERE i.event_id = :eid
                      AND sr.license_status IN ('OPEN_VERIFIED', 'NON_COMMERCIAL_FREE_VERIFIED', 'AUTH_AND_TERMS_REQUIRED')
                      {syn_clause}
                    ORDER BY i.impact_id
                    """
                ),
                {"eid": event_id},
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "event_id": event_id,
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "license_filtered": True,
        "unknown_impact_coerced_to_zero": False,
        "items": items,
    }


@router.get("/events/{event_id}/verification")
async def get_event_verification(
    event_id: str, connection: Database
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT verification_id, verification_level, verifier_source,
                           evidence_summary, verified_at
                    FROM meteorology.meteorology_event_verification
                    WHERE event_id = :eid
                    ORDER BY verification_id
                    """
                ),
                {"eid": event_id},
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "event_id": event_id,
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "items": items,
    }


@router.get("/inventory", response_model=PaginatedDbResponse)
async def list_inventory(
    connection: Database,
    source_dataset_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if source_dataset_id:
            clauses.append("source_dataset_id = :source_dataset_id")
            params["source_dataset_id"] = source_dataset_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_event_source_records {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT source_record_id, source_dataset_id, source_revision, hazard_type,
                           concept_class, is_aggregate_summary, occurrence_date_precision,
                           occurrence_date_text, report_date, publication_date, province_id,
                           intensity_scale, intensity_rating, max_hail_diameter_cm,
                           verification_evidence, quality_level, is_synthetic
                    FROM meteorology.meteorology_event_source_records
                    {where}
                    ORDER BY source_record_id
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


@router.get("/inventory/statistics")
async def get_inventory_statistics(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        src_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_event_source_records"
                    )
                )
            ).scalar_one()
        )
        ev_cnt = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_extreme_events")
                )
            ).scalar_one()
        )
        dup_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_duplicate_relations"
                    )
                )
            ).scalar_one()
        )
        agg_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_aggregate_statistics"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": (
            "CONNECTED_POPULATED"
            if (src_cnt + ev_cnt + agg_cnt) > 0
            else "CONNECTED_EMPTY"
        ),
        "source_record_count": src_cnt,
        "candidate_canonical_event_count": ev_cnt,
        "duplicate_relation_count": dup_cnt,
        "aggregate_summary_count": agg_cnt,
        "confirmed_independent_physical_events": None,
        "aggregate_mixed_with_event_records": False,
    }


@router.get("/aggregate-statistics", response_model=PaginatedDbResponse)
async def list_aggregate_statistics(
    connection: Database,
    publication_year: int | None = Query(default=None, ge=1900, le=2100),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = ""
        if publication_year is not None:
            where = "WHERE publication_year = :pub_year"
            params["pub_year"] = publication_year
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_aggregate_statistics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT stat_id, source_dataset_id, source_revision, publication_year,
                           reporting_period, hazard_category, national_total,
                           province_totals_available, reporting_definition, source_reference,
                           methodology_change_limitation, is_aggregate_summary,
                           can_generate_event_level_records
                    FROM meteorology.meteorology_aggregate_statistics
                    {where}
                    ORDER BY publication_year DESC, stat_id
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


# ---------------------------------------------------------------------------
# MET-3 Read-Only National Climatology & Extreme Indices API (13 endpoints)
# Preserves all 37 MET-0/MET-1/MET-2 endpoints = 50 total endpoints.
# Never exposes local absolute filesystem paths; never hard-codes offline counts.
# ---------------------------------------------------------------------------


@router.get("/climatology/overview")
async def get_climatology_overview(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        run_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_climatology_runs WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        asset_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_climatology_assets WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        st_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_station_climatology WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": (
            "CONNECTED_POPULATED"
            if (run_cnt + asset_cnt + st_cnt) > 0
            else "CONNECTED_EMPTY"
        ),
        "baseline_period": "1991-01-01/2020-12-31",
        "baseline_target_days": BASELINE_TARGET_DAYS,
        "evaluation_period": "2021-01-01/2025-12-31",
        "evaluation_target_days": EVALUATION_TARGET_DAYS,
        "total_target_days": TOTAL_TARGET_DAYS,
        "baseline_frozen": False,
        "research_grid_provisional": True,
        "model_status": "MODEL_NOT_TRAINED",
        "persisted_climatology_runs": run_cnt,
        "persisted_climatology_assets": asset_cnt,
        "persisted_station_climatologies": st_cnt,
        "cross_hazard_handoffs": [h.model_dump() for h in MET3_CROSS_HAZARD_HANDOFFS],
    }


@router.get("/climatology/baselines", response_model=PaginatedDbResponse)
async def list_climatology_baselines(
    connection: Database,
    product_class: str | None = Query(default=None, max_length=64),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if product_class:
            clauses.append("product_class = :product_class")
            params["product_class"] = product_class
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_climatology_runs {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT run_id, product_class, source_dataset_id, source_revision,
                           baseline_start, baseline_end, evaluation_start, evaluation_end,
                           baseline_frozen, method_version, status, is_synthetic, created_at
                    FROM meteorology.meteorology_climatology_runs
                    {where}
                    ORDER BY created_at DESC, run_id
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


@router.get("/climatology/assets", response_model=PaginatedDbResponse)
async def list_climatology_assets(
    connection: Database,
    variable_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if variable_id:
            clauses.append("variable_id = :variable_id")
            params["variable_id"] = variable_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_climatology_assets {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, run_id, variable_id, statistic_kind, crs,
                           native_resolution_deg, unit, completeness_fraction,
                           sha256, relative_asset_key, is_synthetic, created_at
                    FROM meteorology.meteorology_climatology_assets
                    {where}
                    ORDER BY created_at DESC, asset_id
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


@router.get("/climatology/assets/{asset_id}")
async def get_climatology_asset_detail(
    asset_id: str, connection: Database
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                        SELECT asset_id, run_id, variable_id, statistic_kind, crs,
                               native_resolution_deg, unit, completeness_fraction,
                               sha256, relative_asset_key, is_synthetic, created_at
                        FROM meteorology.meteorology_climatology_assets
                        WHERE asset_id = :aid
                        """
                    ),
                    {"aid": asset_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Climatology asset not found")
    return dict(row)


@router.get("/climatology/stations", response_model=PaginatedDbResponse)
async def list_climatology_stations(
    connection: Database,
    variable_id: str | None = Query(default=None, max_length=64),
    wmo_eligible_only: bool = Query(default=False),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if variable_id:
            clauses.append("variable_id = :variable_id")
            params["variable_id"] = variable_id
        if wmo_eligible_only:
            clauses.append("wmo_no1203_eligible = TRUE")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_station_climatology {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT station_clim_id, station_uid, variable_id, baseline_period,
                           valid_day_count, complete_months_count, complete_years_afet360_count,
                           longest_consecutive_missing_days, wmo_no1203_eligible,
                           afet360_conservative_eligible, homogenization_applied,
                           baseline_mean, unit, is_synthetic
                    FROM meteorology.meteorology_station_climatology
                    {where}
                    ORDER BY station_uid, variable_id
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


@router.get("/climatology/coverage")
async def get_climatology_coverage(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT variable_id, period_role,
                           COUNT(*) AS chunk_count,
                           COALESCE(SUM(actual_day_count), 0) AS total_days,
                           COALESCE(SUM(expected_day_count), 0) AS expected_days,
                           COALESCE(SUM(actual_bytes), 0) AS total_bytes
                    FROM meteorology.meteorology_daily_grid_assets
                    WHERE is_synthetic = FALSE
                    GROUP BY variable_id, period_role
                    ORDER BY 1, 2
                    """
                )
            )
        ).mappings()
        items = [dict(r) for r in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "baseline_frozen": False,
        "items": items,
    }


@router.get("/climatology/quality")
async def get_climatology_quality(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT id, run_id, dimension, scope, status, detail, evaluated_at
                    FROM meteorology.meteorology_climatology_quality
                    ORDER BY id DESC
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
        "items": items,
    }


@router.get("/extremes/indices")
async def list_extreme_indices() -> dict[str, object]:
    return {
        "metadata_only": True,
        "baseline_period": "1991-2020",
        "baseline_frozen": False,
        "count": len(MET3_ETCCDI_INDEX_REGISTRY),
        "indices": [idx.model_dump() for idx in MET3_ETCCDI_INDEX_REGISTRY],
    }


@router.get("/extremes/indices/{index_id}")
async def get_extreme_index_detail(index_id: str) -> dict[str, object]:
    for idx in MET3_ETCCDI_INDEX_REGISTRY:
        if idx.index_id.lower() == index_id.lower():
            return {
                "metadata_only": True,
                "baseline_frozen": False,
                "index": idx.model_dump(),
            }
    raise HTTPException(status_code=404, detail="Extreme index definition not found")


@router.get("/extremes/annual", response_model=PaginatedDbResponse)
async def list_annual_extremes(
    connection: Database,
    index_id: str | None = Query(default=None, max_length=32),
    period_year: int | None = Query(default=None, ge=1940, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["aggregation_period = 'ANNUAL'"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if index_id:
            clauses.append("index_id = :index_id")
            params["index_id"] = index_id
        if period_year is not None:
            clauses.append("period_year = :period_year")
            params["period_year"] = period_year
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_extreme_index_assets {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, run_id, index_id, aggregation_period, period_year,
                           unit, completeness_fraction, sha256, relative_asset_key, is_synthetic
                    FROM meteorology.meteorology_extreme_index_assets
                    {where}
                    ORDER BY period_year DESC, index_id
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


@router.get("/extremes/seasonal", response_model=PaginatedDbResponse)
async def list_seasonal_extremes(
    connection: Database,
    index_id: str | None = Query(default=None, max_length=32),
    season_code: str | None = Query(default=None, max_length=16),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["aggregation_period = 'SEASONAL'"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if index_id:
            clauses.append("index_id = :index_id")
            params["index_id"] = index_id
        if season_code:
            clauses.append("season_code = :season_code")
            params["season_code"] = season_code
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_extreme_index_assets {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, run_id, index_id, aggregation_period, period_year,
                           season_code, unit, completeness_fraction, sha256,
                           relative_asset_key, is_synthetic
                    FROM meteorology.meteorology_extreme_index_assets
                    {where}
                    ORDER BY period_year DESC, season_code, index_id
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


@router.get("/extremes/provinces", response_model=PaginatedDbResponse)
async def list_province_extreme_summaries(
    connection: Database,
    province_id: str | None = Query(default=None, max_length=64),
    index_id: str | None = Query(default=None, max_length=32),
    period_year: int | None = Query(default=None, ge=1940, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["target_type = 'PROVINCE_ADM1'"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if province_id:
            clauses.append("target_id = :province_id")
            params["province_id"] = province_id
        if index_id:
            clauses.append("index_id = :index_id")
            params["index_id"] = index_id
        if period_year is not None:
            clauses.append("period_year = :period_year")
            params["period_year"] = period_year
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_regional_summaries {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT summary_id, run_id, index_id, target_type, target_id,
                           period_year, season_code, valid_contributing_cells,
                           total_intersecting_cells, coverage_fraction,
                           area_weighted_mean, cell_max, cell_min, unit,
                           generates_new_physical_resolution, is_synthetic
                    FROM meteorology.meteorology_regional_summaries
                    {where}
                    ORDER BY period_year DESC, target_id, index_id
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


@router.get("/extremes/evaluation", response_model=PaginatedDbResponse)
async def list_evaluation_period_extremes(
    connection: Database,
    index_id: str | None = Query(default=None, max_length=32),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["r.period_role = 'EVALUATION_2021_2025'"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("a.is_synthetic = FALSE")
        if index_id:
            clauses.append("a.index_id = :index_id")
            params["index_id"] = index_id
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"""
                        SELECT COUNT(*)
                        FROM meteorology.meteorology_extreme_index_assets a
                        JOIN meteorology.meteorology_extreme_index_runs r ON r.run_id = a.run_id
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
                    SELECT a.asset_id, a.run_id, a.index_id, a.aggregation_period,
                           a.period_year, a.season_code, a.unit, a.completeness_fraction,
                           a.sha256, a.relative_asset_key, r.period_role, a.is_synthetic
                    FROM meteorology.meteorology_extreme_index_assets a
                    JOIN meteorology.meteorology_extreme_index_runs r ON r.run_id = a.run_id
                    {where}
                    ORDER BY a.period_year DESC, a.index_id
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


# ---------------------------------------------------------------------------
# MET-4 Read-Only Temperature Extremes Research Endpoints (11 endpoints)
# ---------------------------------------------------------------------------


@router.get("/temperature/overview")
async def get_temperature_overview(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    """Live DB overview for MET-4 temperature extremes (never conflates offline research with live DB rows)."""
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_episode_runs {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        ep_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_episodes {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        met_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_episode_metrics {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        ready_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness {syn_clause}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    populated = (runs_cnt + ep_cnt + met_cnt + ready_cnt) > 0
    return {
        "database_status": "CONNECTED_POPULATED" if populated else "CONNECTED_EMPTY",
        "persisted_runs": runs_cnt,
        "persisted_episodes": ep_cnt,
        "persisted_annual_metrics": met_cnt,
        "persisted_readiness_records": ready_cnt,
        "registered_episode_definitions": len(MET4_EPISODE_DEFINITIONS),
        "era5_acquisition_status": "PARTIAL_PENDING_CDS_QUEUE",
        "offline_station_research_separate_from_live_db": True,
        "baseline_period_candidate": "1991-2020",
        "baseline_frozen": False,
        "forecast_active": False,
        "official_warning": False,
        "model_status": "MODEL_NOT_TRAINED",
    }


@router.get("/temperature/definitions")
async def get_temperature_definitions() -> dict[str, object]:
    """Metadata-only registry of MET-4 temperature hazard concepts, episode definitions, and EHF/heat-stress feasibility."""
    return {
        "registry_version": "met4.temperature_definitions.v1",
        "concept_count": len(MET4_CONCEPT_REGISTRY),
        "definition_count": len(MET4_EPISODE_DEFINITIONS),
        "official_warning": False,
        "health_risk_model_active": False,
        "concepts": [c.model_dump(mode="json") for c in MET4_CONCEPT_REGISTRY],
        "definitions": [d.model_dump(mode="json") for d in MET4_EPISODE_DEFINITIONS],
        "heat_stress_feasibility": [
            f.model_dump(mode="json")
            for f in evaluate_ehf_and_heat_stress_feasibility()
        ],
    }


async def _query_temperature_episodes(
    connection: Database,
    *,
    hazard_type: Literal["HEATWAVE", "COLD_WAVE", "COMPOUND_HEAT"],
    definition_id: str | None,
    entity_id: str | None,
    year: int | None,
    include_synthetic: bool,
    limit: int,
    offset: int,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["hazard_type = :hazard_type"]
        params: dict[str, object] = {
            "hazard_type": hazard_type,
            "limit": limit + 1,
            "offset": offset,
        }
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if definition_id:
            clauses.append("definition_id = :definition_id")
            params["definition_id"] = definition_id
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        if year is not None:
            clauses.append("assigned_year = :year")
            params["year"] = year
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_episodes {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT episode_id, run_id, definition_id, entity_id, entity_type,
                           hazard_type, start_date, end_date, assigned_year, duration_days,
                           crosses_calendar_year, peak_temperature_c, mean_temperature_c,
                           max_threshold_exceedance_c, cumulative_exceedance_c,
                           secondary_peak_tmin_c, secondary_mean_tmin_c,
                           baseline_support_min_years, missing_days_adjacent_before,
                           missing_days_adjacent_after, continuity_unverified_by_missing_neighbor,
                           data_origin, is_synthetic, official_warning
                    FROM meteorology.meteorology_temperature_episodes
                    {where}
                    ORDER BY start_date DESC, episode_id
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


@router.get("/temperature/heatwaves", response_model=PaginatedDbResponse)
async def list_temperature_heatwaves(
    connection: Database,
    definition_id: str | None = Query(default=None, max_length=64),
    entity_id: str | None = Query(default=None, max_length=128),
    year: int | None = Query(default=None, ge=1991, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_temperature_episodes(
        connection,
        hazard_type="HEATWAVE",
        definition_id=definition_id,
        entity_id=entity_id,
        year=year,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/temperature/cold-waves", response_model=PaginatedDbResponse)
async def list_temperature_cold_waves(
    connection: Database,
    definition_id: str | None = Query(default=None, max_length=64),
    entity_id: str | None = Query(default=None, max_length=128),
    year: int | None = Query(default=None, ge=1991, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_temperature_episodes(
        connection,
        hazard_type="COLD_WAVE",
        definition_id=definition_id,
        entity_id=entity_id,
        year=year,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/temperature/compound-heat", response_model=PaginatedDbResponse)
async def list_temperature_compound_heat(
    connection: Database,
    definition_id: str | None = Query(default=None, max_length=64),
    entity_id: str | None = Query(default=None, max_length=128),
    year: int | None = Query(default=None, ge=1991, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_temperature_episodes(
        connection,
        hazard_type="COMPOUND_HEAT",
        definition_id=definition_id,
        entity_id=entity_id,
        year=year,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/temperature/episodes/{episode_id}")
async def get_temperature_episode(
    episode_id: str, connection: Database
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                        SELECT episode_id, run_id, definition_id, entity_id, entity_type,
                               hazard_type, start_date, end_date, assigned_year, duration_days,
                               crosses_calendar_year, peak_temperature_c, mean_temperature_c,
                               max_threshold_exceedance_c, cumulative_exceedance_c,
                               secondary_peak_tmin_c, secondary_mean_tmin_c,
                               baseline_support_min_years, missing_days_adjacent_before,
                               missing_days_adjacent_after, continuity_unverified_by_missing_neighbor,
                               data_origin, is_synthetic, official_warning
                        FROM meteorology.meteorology_temperature_episodes
                        WHERE episode_id = :eid
                        """
                    ),
                    {"eid": episode_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Temperature episode not found")
    return dict(row)


async def _query_temperature_metrics(
    connection: Database,
    *,
    entity_id: str | None,
    year: int | None,
    include_synthetic: bool,
    limit: int,
    offset: int,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        if year is not None:
            clauses.append("metric_year = :year")
            params["year"] = year
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_episode_metrics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, run_id, entity_id, entity_type, metric_year,
                           valid_tmax_days, valid_tmin_days, frost_days_fd, ice_days_id,
                           tropical_nights_tr, last_spring_frost_date, first_autumn_frost_date,
                           frost_free_span_days, compound_tx90p_tn90p_days, compound_tx90p_tr20_days,
                           completeness_status, data_origin, is_synthetic
                    FROM meteorology.meteorology_temperature_episode_metrics
                    {where}
                    ORDER BY metric_year DESC, entity_id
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


@router.get("/temperature/frost", response_model=PaginatedDbResponse)
async def list_temperature_frost(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    year: int | None = Query(default=None, ge=1991, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_temperature_metrics(
        connection,
        entity_id=entity_id,
        year=year,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/temperature/tropical-nights", response_model=PaginatedDbResponse)
async def list_temperature_tropical_nights(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    year: int | None = Query(default=None, ge=1991, le=2030),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_temperature_metrics(
        connection,
        entity_id=entity_id,
        year=year,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/temperature/stations", response_model=PaginatedDbResponse)
async def list_temperature_stations(
    connection: Database,
    province_id: str | None = Query(default=None, max_length=32),
    eligible_only: bool = Query(default=False),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if province_id:
            clauses.append("province_id = :province_id")
            params["province_id"] = province_id
        if eligible_only:
            clauses.append("(heatwave_eligible = TRUE OR cold_wave_eligible = TRUE)")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, run_id, entity_id, entity_type, province_id,
                           tx90_eligible_doys, tn10_eligible_doys, tn90_eligible_doys,
                           eval_tx_days, eval_tn_days, heatwave_eligible,
                           cold_wave_eligible, compound_heat_eligible,
                           readiness_status, is_synthetic
                    FROM meteorology.meteorology_temperature_readiness
                    {where}
                    ORDER BY entity_id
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


@router.get("/temperature/coverage")
async def get_temperature_coverage(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        total_entities = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        hw_elig = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness "
                        f"{'WHERE' if not syn_clause else syn_clause + ' AND'} heatwave_eligible = TRUE"
                    )
                )
            ).scalar_one()
        )
        cw_elig = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness "
                        f"{'WHERE' if not syn_clause else syn_clause + ' AND'} cold_wave_eligible = TRUE"
                    )
                )
            ).scalar_one()
        )
        comp_elig = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_temperature_readiness "
                        f"{'WHERE' if not syn_clause else syn_clause + ' AND'} compound_heat_eligible = TRUE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if total_entities > 0
        else "CONNECTED_EMPTY",
        "persisted_entities": total_entities,
        "heatwave_eligible_entities": hw_elig,
        "cold_wave_eligible_entities": cw_elig,
        "compound_heat_eligible_entities": comp_elig,
        "era5_acquisition_status": "PARTIAL_PENDING_CDS_QUEUE",
        "national_continuous_grid_available": False,
        "single_station_represents_whole_province": False,
        "offline_station_research_separate_from_live_db": True,
    }


@router.get("/temperature/quality", response_model=PaginatedDbResponse)
async def list_temperature_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_temperature_quality"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT id, run_id, dimension, scope, status, detail, evaluated_at
                    FROM meteorology.meteorology_temperature_quality
                    ORDER BY id DESC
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


# ---------------------------------------------------------------------------
# MET-5 Read-Only Extreme Precipitation, Wind & Compound Weather Endpoints (15 endpoints)
# ---------------------------------------------------------------------------


@router.get("/precipitation/overview")
async def get_precipitation_overview(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_runs {syn}"
                    )
                )
            ).scalar_one()
        )
        win_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_windows {syn}"
                    )
                )
            ).scalar_one()
        )
        ep_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_episodes {syn}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": (
            "CONNECTED_POPULATED"
            if (runs_cnt + win_cnt + ep_cnt) > 0
            else "CONNECTED_EMPTY"
        ),
        "persisted_runs": runs_cnt,
        "persisted_windows": win_cnt,
        "persisted_episodes": ep_cnt,
        "registered_definitions": len(MET5_PRECIPITATION_DEFINITIONS),
        "supported_durations_hours": list(SUPPORTED_ACCUMULATION_DURATIONS_HOURS),
        "era5_acquisition_status": "PARTIAL_PENDING_CDS_QUEUE",
        "offline_research_separate_from_live_db": True,
        "official_warning": False,
        "model_status": "MODEL_NOT_TRAINED",
    }


@router.get("/precipitation/definitions")
async def get_precipitation_definitions() -> dict[str, object]:
    return {
        "registry_version": "met5.precipitation_definitions.v1",
        "concept_count": len(MET5_CONCEPT_REGISTRY),
        "definition_count": len(MET5_PRECIPITATION_DEFINITIONS),
        "official_warning": False,
        "concepts": [c.model_dump(mode="json") for c in MET5_CONCEPT_REGISTRY],
        "definitions": [
            d.model_dump(mode="json") for d in MET5_PRECIPITATION_DEFINITIONS
        ],
        "cross_hazard_handoffs": [
            h.model_dump(mode="json") for h in MET5_CROSS_HAZARD_HANDOFFS
        ],
    }


@router.get("/precipitation/extremes", response_model=PaginatedDbResponse)
async def list_precipitation_extremes(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    duration_hours: int | None = Query(default=None, ge=1, le=72),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses = ["window_completeness = 'COMPLETE'"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        if duration_hours is not None:
            clauses.append("duration_hours = :duration_hours")
            params["duration_hours"] = duration_hours
        where = "WHERE " + " AND ".join(clauses)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_windows {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, run_id, entity_id, duration_hours, window_start_utc,
                           window_end_utc, expected_duration_hours, covered_duration_hours,
                           missing_interval_hours, overlap_conflicts_count,
                           observed_accumulation_mm, strict_complete_max_mm,
                           window_completeness, is_synthetic
                    FROM meteorology.meteorology_precipitation_windows
                    {where}
                    ORDER BY strict_complete_max_mm DESC NULLS LAST, id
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


@router.get("/precipitation/windows", response_model=PaginatedDbResponse)
async def list_precipitation_windows(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    duration_hours: int | None = Query(default=None, ge=1, le=72),
    completeness: str | None = Query(default=None, max_length=32),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        if duration_hours is not None:
            clauses.append("duration_hours = :duration_hours")
            params["duration_hours"] = duration_hours
        if completeness:
            clauses.append("window_completeness = :completeness")
            params["completeness"] = completeness
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_windows {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, run_id, entity_id, duration_hours, window_start_utc,
                           window_end_utc, expected_duration_hours, covered_duration_hours,
                           missing_interval_hours, overlap_conflicts_count,
                           observed_accumulation_mm, strict_complete_max_mm,
                           window_completeness, is_synthetic
                    FROM meteorology.meteorology_precipitation_windows
                    {where}
                    ORDER BY entity_id, duration_hours, id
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


@router.get("/precipitation/episodes", response_model=PaginatedDbResponse)
async def list_precipitation_episodes(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_episodes {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT episode_id, run_id, definition_id, definition_version, entity_id,
                           start_date, end_date, duration_days, total_precipitation_mm,
                           peak_daily_accumulation_mm, mean_daily_intensity_mm_per_day,
                           start_boundary_status, end_boundary_status, data_origin,
                           is_synthetic, verified_storm, official_warning
                    FROM meteorology.meteorology_precipitation_episodes
                    {where}
                    ORDER BY start_date DESC, episode_id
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


@router.get("/precipitation/coverage")
async def get_precipitation_coverage(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        ent_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(DISTINCT entity_id) FROM meteorology.meteorology_precipitation_windows {syn}"
                    )
                )
            ).scalar_one()
        )
        comp_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_windows "
                        f"{'WHERE' if not syn else syn + ' AND'} window_completeness = 'COMPLETE'"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if ent_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_entities": ent_cnt,
        "complete_windows": comp_cnt,
        "era5_acquisition_status": "PARTIAL_PENDING_CDS_QUEUE",
        "national_continuous_grid_available": False,
        "offline_research_separate_from_live_db": True,
    }


@router.get("/wind/overview")
async def get_wind_overview(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_wind_runs {syn}"
                    )
                )
            ).scalar_one()
        )
        exc_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_wind_exceedances {syn}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": (
            "CONNECTED_POPULATED" if (runs_cnt + exc_cnt) > 0 else "CONNECTED_EMPTY"
        ),
        "persisted_wind_runs": runs_cnt,
        "persisted_wind_exceedances": exc_cnt,
        "registered_wind_definitions": len(MET5_WIND_DEFINITIONS),
        "era5_wind_in_core_manifest": False,
        "offline_research_separate_from_live_db": True,
        "official_warning": False,
        "model_status": "MODEL_NOT_TRAINED",
    }


@router.get("/wind/definitions")
async def get_wind_definitions() -> dict[str, object]:
    return {
        "registry_version": "met5.wind_definitions.v1",
        "definition_count": len(MET5_WIND_DEFINITIONS),
        "official_warning": False,
        "beaufort_equated_to_gust": False,
        "definitions": [d.model_dump(mode="json") for d in MET5_WIND_DEFINITIONS],
    }


async def _query_wind_exceedances(
    connection: Database,
    *,
    variable_kind: Literal["SUSTAINED_WIND", "WIND_GUST"] | None,
    entity_id: str | None,
    include_synthetic: bool,
    limit: int,
    offset: int,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if variable_kind is not None:
            clauses.append("variable_kind = :vk")
            params["vk"] = variable_kind
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_wind_exceedances {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, run_id, entity_id, variable_kind, valid_observations,
                           max_observed_ms, max_observed_kmh, exceedance_ge_15ms,
                           exceedance_ge_20ms, exceedance_ge_25ms, exceedance_ge_30ms,
                           gust_lt_sustained_conflicts, unit_circular_mean_deg,
                           resultant_vector_length_r, vector_mean_speed_ms,
                           scalar_mean_speed_ms, calm_count, is_synthetic, official_warning
                    FROM meteorology.meteorology_wind_exceedances
                    {where}
                    ORDER BY max_observed_ms DESC NULLS LAST, id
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


@router.get("/wind/extremes", response_model=PaginatedDbResponse)
async def list_wind_extremes(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_wind_exceedances(
        connection,
        variable_kind="SUSTAINED_WIND",
        entity_id=entity_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/wind/gusts", response_model=PaginatedDbResponse)
async def list_wind_gusts(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_wind_exceedances(
        connection,
        variable_kind="WIND_GUST",
        entity_id=entity_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/wind/direction", response_model=PaginatedDbResponse)
async def list_wind_direction(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    return await _query_wind_exceedances(
        connection,
        variable_kind=None,
        entity_id=entity_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/wind/coverage")
async def get_wind_coverage(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        ent_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(DISTINCT entity_id) FROM meteorology.meteorology_wind_exceedances {syn}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if ent_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_wind_entities": ent_cnt,
        "era5_wind_in_core_manifest": False,
        "isd_pilot_scope_note": "7 ISD stations (2023-2024) only; NOT equivalent to 1991-2025 GHCN daily scope.",
        "offline_research_separate_from_live_db": True,
    }


@router.get("/analysis/compound-weather", response_model=PaginatedDbResponse)
async def list_compound_weather_candidates(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_compound_weather_candidates {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT candidate_id, entity_id, overlap_start_utc, overlap_end_utc,
                           overlap_hours, precipitation_mm, precipitation_interval_hours,
                           max_overlapping_wind_ms, max_overlapping_gust_ms,
                           temporal_alignment_class, is_synthetic, verified_storm, official_warning
                    FROM meteorology.meteorology_compound_weather_candidates
                    {where}
                    ORDER BY overlap_start_utc DESC, candidate_id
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


@router.get("/analysis/extreme-value-readiness", response_model=PaginatedDbResponse)
async def list_extreme_value_readiness(
    connection: Database,
    entity_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic_fixture = FALSE")
        if entity_id:
            clauses.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_extreme_value_readiness {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT id, entity_id, variable_id, method, complete_eligible_years,
                           min_years_required, declustered_exceedance_count,
                           homogenization_applied, readiness_status,
                           return_levels_computed, is_synthetic_fixture, evaluated_at
                    FROM meteorology.meteorology_extreme_value_readiness
                    {where}
                    ORDER BY id DESC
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


@router.get("/analysis/precipitation-wind-quality", response_model=PaginatedDbResponse)
async def list_precipitation_wind_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_precipitation_wind_quality"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT id, dimension, scope, status, detail, evaluated_at
                    FROM meteorology.meteorology_precipitation_wind_quality
                    ORDER BY id DESC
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


# ---------------------------------------------------------------------------
# MET-6 Read-Only Severe Convective Storms, Tornado, Hail & Lightning Endpoints (15 endpoints)
# ---------------------------------------------------------------------------


@router.get("/convection/overview")
async def get_convection_overview(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    """Live DB overview for MET-6 severe convective environments (offline pilot strictly separated)."""
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        cases_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_case_studies {syn}"
                    )
                )
            ).scalar_one()
        )
        assets_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_atmospheric_profile_assets {syn}"
                    )
                )
            ).scalar_one()
        )
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_runs {syn}"
                    )
                )
            ).scalar_one()
        )
        metrics_cnt = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_metrics {syn}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    populated = (cases_cnt + assets_cnt + runs_cnt + metrics_cnt) > 0
    return {
        "database_status": "CONNECTED_POPULATED" if populated else "CONNECTED_EMPTY",
        "persisted_cases": cases_cnt,
        "persisted_profile_assets": assets_cnt,
        "persisted_environment_runs": runs_cnt,
        "persisted_environment_metrics": metrics_cnt,
        "offline_research_status": "OFFLINE_4_CASE_OPEN_METEO_PILOT_SEPARATED_FROM_LIVE_DB",
        "model_status": "MODEL_NOT_TRAINED",
        "ml_readiness": "NOT_MODEL_READY",
        "negative_label_count": 0,
        "official_warning": False,
        "calibrated_tornado_probability": None,
        "predicted_hail_size_cm": None,
    }


@router.get("/convection/definitions")
async def get_convection_definitions() -> dict[str, object]:
    """Return MET-6 15-concept scientific taxonomy and 21-variable convective registry."""
    from afet360_api.meteorology.convective_environments import (
        MET6_CONCEPT_REGISTRY,
        MET6_CONVECTIVE_VARIABLE_REGISTRY,
        MET6_ENGINE_VERSION,
    )

    return {
        "engine_version": MET6_ENGINE_VERSION,
        "concept_count": len(MET6_CONCEPT_REGISTRY),
        "variable_count": len(MET6_CONVECTIVE_VARIABLE_REGISTRY),
        "concepts": [c.model_dump(mode="json") for c in MET6_CONCEPT_REGISTRY],
        "variables": [
            v.model_dump(mode="json") for v in MET6_CONVECTIVE_VARIABLE_REGISTRY
        ],
        "official_warning": False,
    }


@router.get("/convection/cases")
async def list_convection_cases(
    connection: Database,
    case_classification: str | None = Query(default=None, max_length=64),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if case_classification:
            clauses.append("case_classification = :cls")
            params["cls"] = case_classification
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_case_studies {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT case_id, entity_id, case_classification, window_start_utc, window_end_utc,
                           latitude, longitude, anchor_source_dataset, anchor_source_revision,
                           license_status, verified_tornado, verified_hail, official_warning, is_synthetic
                    FROM meteorology.meteorology_convective_case_studies
                    {where}
                    ORDER BY window_start_utc DESC, case_id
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


@router.get("/convection/cases/{case_id}")
async def get_convection_case_detail(
    case_id: str,
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "AND is_synthetic = FALSE"
        row = (
            (
                await connection.execute(
                    text(
                        f"""
                    SELECT case_id, entity_id, case_classification, window_start_utc, window_end_utc,
                           latitude, longitude, anchor_source_dataset, anchor_source_revision,
                           license_status, verified_tornado, verified_hail, official_warning,
                           scientific_note, is_synthetic
                    FROM meteorology.meteorology_convective_case_studies
                    WHERE case_id = :case_id {syn}
                    """
                    ),
                    {"case_id": case_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Convective case study not found")
    return dict(row)


@router.get("/convection/profiles")
async def list_convection_profiles(
    connection: Database,
    case_id: str | None = Query(default=None, max_length=128),
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if case_id:
            clauses.append("case_id = :case_id")
            params["case_id"] = case_id
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_atmospheric_profile_assets {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, case_id, source_dataset_id, source_revision, native_grid_identity,
                           vertical_coordinate, valid_start_utc, valid_end_utc, actual_transfer_bytes,
                           sha256, acquisition_status, license_note, is_synthetic
                    FROM meteorology.meteorology_atmospheric_profile_assets
                    {where}
                    ORDER BY valid_start_utc DESC, asset_id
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


@router.get("/convection/profiles/{profile_id}")
async def get_convection_profile_levels(
    profile_id: str,
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        syn = "" if include_synthetic else "AND is_synthetic = FALSE"
        params: dict[str, object] = {
            "profile_id": profile_id,
            "limit": limit + 1,
            "offset": offset,
        }
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_atmospheric_profile_levels "
                        f"WHERE profile_id = :profile_id {syn}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT profile_level_id, asset_id, profile_id, valid_time_utc, pressure_hpa,
                           geopotential_height_msl_m, terrain_elevation_m, height_agl_m,
                           temperature_c, relative_humidity_pct, u_wind_ms, v_wind_ms,
                           below_ground_excluded, is_synthetic
                    FROM meteorology.meteorology_atmospheric_profile_levels
                    WHERE profile_id = :profile_id {syn}
                    ORDER BY height_agl_m ASC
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


@router.get("/convection/instability")
async def list_convection_instability(
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_metrics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT metric_row_id, run_id, profile_id, valid_time_utc, parcel_definition,
                           cape_j_kg, cin_magnitude_j_kg, cape_x_shear_m3_s3, is_synthetic
                    FROM meteorology.meteorology_convective_environment_metrics
                    {where}
                    ORDER BY valid_time_utc DESC, metric_row_id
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


@router.get("/convection/wind-shear")
async def list_convection_wind_shear(
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_metrics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT metric_row_id, run_id, profile_id, valid_time_utc,
                           shear_0_6km_agl_ms, shear_0_1km_agl_ms, proxy_10m_500hpa_ms, is_synthetic
                    FROM meteorology.meteorology_convective_environment_metrics
                    {where}
                    ORDER BY valid_time_utc DESC, metric_row_id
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


@router.get("/convection/freezing-level")
async def list_convection_freezing_level(
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_metrics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT metric_row_id, run_id, profile_id, valid_time_utc,
                           freezing_level_status, freezing_level_lowest_agl_m,
                           predicted_hail_size_cm, is_synthetic
                    FROM meteorology.meteorology_convective_environment_metrics
                    {where}
                    ORDER BY valid_time_utc DESC, metric_row_id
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


@router.get("/convection/helicity")
async def list_convection_helicity(
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_convective_environment_metrics {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT metric_row_id, run_id, profile_id, valid_time_utc,
                           srh_0_1km_m2_s2, srh_0_3km_m2_s2, srh_status,
                           scp_research_value, stp_research_value, ehi_0_1km_value,
                           calibrated_probability, is_synthetic
                    FROM meteorology.meteorology_convective_environment_metrics
                    {where}
                    ORDER BY valid_time_utc DESC, metric_row_id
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


@router.get("/convection/tornado-readiness")
async def get_convection_tornado_readiness(
    connection: Database,
) -> dict[str, object]:
    from afet360_api.meteorology.convective_environments import (
        evaluate_convective_hazard_readiness,
    )

    try:
        await _set_query_timeout(connection)
        persisted = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_convective_readiness "
                        "WHERE hazard = 'TORNADO'"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    rec = next(
        r for r in evaluate_convective_hazard_readiness() if r.hazard == "TORNADO"
    )
    return {
        "database_status": "CONNECTED_POPULATED"
        if persisted > 0
        else "CONNECTED_EMPTY",
        "persisted_readiness_rows": persisted,
        "scientific_readiness_contract": rec.model_dump(mode="json"),
    }


@router.get("/convection/hail-readiness")
async def get_convection_hail_readiness(
    connection: Database,
) -> dict[str, object]:
    from afet360_api.meteorology.convective_environments import (
        evaluate_convective_hazard_readiness,
    )

    try:
        await _set_query_timeout(connection)
        persisted = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_convective_readiness "
                        "WHERE hazard = 'HAIL'"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    rec = next(r for r in evaluate_convective_hazard_readiness() if r.hazard == "HAIL")
    return {
        "database_status": "CONNECTED_POPULATED"
        if persisted > 0
        else "CONNECTED_EMPTY",
        "persisted_readiness_rows": persisted,
        "predicted_hail_size_cm": None,
        "scientific_readiness_contract": rec.model_dump(mode="json"),
    }


@router.get("/convection/lightning")
async def get_convection_lightning(
    connection: Database,
    include_synthetic: bool = Query(default=False),
) -> dict[str, object]:
    from afet360_api.meteorology.convective_environments import (
        MET6_REMOTE_SENSING_REGISTRY,
    )

    try:
        await _set_query_timeout(connection)
        where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        persisted = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_lightning_observation_assets {where}"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if persisted > 0
        else "CONNECTED_EMPTY",
        "persisted_lightning_assets": persisted,
        "observed_flash_count": None,
        "observed_flash_density_km2_yr": None,
        "availability_status": "METADATA_ONLY" if persisted == 0 else "AVAILABLE",
        "remote_sensing_registry": [
            r.model_dump(mode="json") for r in MET6_REMOTE_SENSING_REGISTRY
        ],
    }


@router.get("/convection/coverage")
async def get_convection_coverage(
    connection: Database,
) -> dict[str, object]:
    from afet360_api.meteorology.convective_environments import (
        MET6_REMOTE_SENSING_REGISTRY,
        evaluate_convective_hazard_readiness,
    )

    try:
        await _set_query_timeout(connection)
        cases_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_convective_case_studies "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if cases_cnt > 0
        else "CONNECTED_EMPTY",
        "persisted_real_cases": cases_cnt,
        "hazard_readiness": [
            r.model_dump(mode="json") for r in evaluate_convective_hazard_readiness()
        ],
        "remote_sensing_sources": [
            r.model_dump(mode="json") for r in MET6_REMOTE_SENSING_REGISTRY
        ],
    }


@router.get("/convection/quality")
async def list_convection_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_convective_quality"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT quality_id, run_id, below_ground_levels_excluded, sparse_srh_refusals,
                           missing_cape_hours, quality_status, scientific_note, recorded_at_utc
                    FROM meteorology.meteorology_convective_quality
                    ORDER BY recorded_at_utc DESC, quality_id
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


# ---------------------------------------------------------------------------
# MET-7 Read-Only Winter Weather, Fog, Visibility, Dust & Avalanche Handoff APIs (16 Endpoints)
# ---------------------------------------------------------------------------


@router.get("/winter/definitions")
async def get_winter_definitions() -> dict[str, object]:
    from afet360_api.meteorology.atmospheric_dust import (
        CAMS_DUST_SOURCE_REGISTRY,
        MET7_DUST_VARIABLE_REGISTRY,
    )
    from afet360_api.meteorology.winter_hazards import (
        LOW_VISIBILITY_RESEARCH_THRESHOLDS_M,
        MET7_CONCEPT_REGISTRY,
        MET7_ENGINE_VERSION,
        MET7_HEAVY_SNOWFALL_THRESHOLDS,
    )

    return {
        "engine_version": MET7_ENGINE_VERSION,
        "concept_count": len(MET7_CONCEPT_REGISTRY),
        "concepts": [c.model_dump(mode="json") for c in MET7_CONCEPT_REGISTRY],
        "heavy_snowfall_research_thresholds": [
            t.model_dump(mode="json") for t in MET7_HEAVY_SNOWFALL_THRESHOLDS
        ],
        "low_visibility_research_thresholds_m": list(
            LOW_VISIBILITY_RESEARCH_THRESHOLDS_M
        ),
        "dust_variables": [
            v.model_dump(mode="json") for v in MET7_DUST_VARIABLE_REGISTRY
        ],
        "dust_sources": [s.model_dump(mode="json") for s in CAMS_DUST_SOURCE_REGISTRY],
        "model_status": "MODEL_NOT_TRAINED",
        "ml_readiness": "NOT_MODEL_READY",
        "official_warning": False,
    }


@router.get("/winter/overview")
async def get_winter_overview(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.atmospheric_dust import check_cams_ads_access_readonly
    from afet360_api.meteorology.winter_hazards import evaluate_winter_hazard_readiness

    try:
        await _set_query_timeout(connection)
        snow_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_snow_observation_summaries "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        pw_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_present_weather_records "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        dust_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_dust_case_studies "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    total_live = snow_cnt + pw_cnt + dust_cnt
    return {
        "database_status": "CONNECTED_POPULATED"
        if total_live > 0
        else "CONNECTED_EMPTY",
        "persisted_snow_summaries": snow_cnt,
        "persisted_present_weather_records": pw_cnt,
        "persisted_dust_cases": dust_cnt,
        "cams_ads_status": check_cams_ads_access_readonly().status,
        "model_status": "MODEL_NOT_TRAINED",
        "ml_readiness": "NOT_MODEL_READY",
        "negative_label_count": 0,
        "official_warning": False,
        "avalanche_susceptibility_score": None,
        "hazard_readiness": [
            r.model_dump(mode="json") for r in evaluate_winter_hazard_readiness()
        ],
    }


@router.get("/winter/snowfall")
async def list_winter_snowfall(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = [
            "element = 'SNOW'",
            "is_synthetic = FALSE",
            "license_status IN ('PUBLIC_DOMAIN', 'CC_BY_4_0', 'PERMITTED_WITH_ATTRIBUTION')",
        ]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_snow_observation_summaries WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT summary_id, station_id, element, period_label, source_dataset_id, source_revision,
                           units, valid_observation_count, missing_day_count, trace_observation_count,
                           rejected_qc_count, max_observed_cm, median_observed_cm, availability_status, method_version
                    FROM meteorology.meteorology_snow_observation_summaries
                    WHERE {w_sql}
                    ORDER BY station_id, period_label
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


@router.get("/winter/snow-depth")
async def list_winter_snow_depth(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = [
            "element = 'SNWD'",
            "is_synthetic = FALSE",
            "license_status IN ('PUBLIC_DOMAIN', 'CC_BY_4_0', 'PERMITTED_WITH_ATTRIBUTION')",
        ]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_snow_observation_summaries WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT summary_id, station_id, element, period_label, source_dataset_id, source_revision,
                           units, valid_observation_count, missing_day_count, rejected_qc_count,
                           max_observed_cm, median_observed_cm, snow_cover_days, availability_status, method_version
                    FROM meteorology.meteorology_snow_observation_summaries
                    WHERE {w_sql}
                    ORDER BY station_id, period_label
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


@router.get("/winter/snow-episodes")
async def list_winter_snow_episodes(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_snow_research_episodes WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT episode_id, station_id, episode_kind, season_scheme, season_label,
                           start_date, end_date, duration_days, peak_value_cm, threshold_id,
                           is_official_warning, method_version
                    FROM meteorology.meteorology_snow_research_episodes
                    WHERE {w_sql}
                    ORDER BY start_date DESC, episode_id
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


@router.get("/winter/blizzard")
async def list_winter_blizzard(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["hazard_kind IN ('BLIZZARD', 'BLOWING_SNOW')", "is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_winter_weather_candidates WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT candidate_id, station_id, hazard_kind, evidence_class, observed_at_utc,
                           temporal_support_class, supported_duration_hours, is_official_warning, scientific_note
                    FROM meteorology.meteorology_winter_weather_candidates
                    WHERE {w_sql}
                    ORDER BY observed_at_utc DESC, candidate_id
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


@router.get("/winter/freezing-rain")
async def list_winter_freezing_rain(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["hazard_kind = 'FREEZING_RAIN'", "is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_winter_weather_candidates WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT candidate_id, station_id, hazard_kind, evidence_class, observed_at_utc,
                           temporal_support_class, supported_duration_hours, is_official_warning, scientific_note
                    FROM meteorology.meteorology_winter_weather_candidates
                    WHERE {w_sql}
                    ORDER BY observed_at_utc DESC, candidate_id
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


@router.get("/winter/precipitation-phase")
async def list_winter_precipitation_phase(
    connection: Database,
    entity_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if entity_id:
            where.append("entity_id = :entity_id")
            params["entity_id"] = entity_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_precipitation_phase_profiles WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT phase_profile_id, profile_id, entity_id, valid_time_utc, classification,
                           surface_temp_c, surface_wet_bulb_c, has_elevated_warm_nose,
                           warm_nose_depth_m, near_surface_cold_depth_m, is_verified_ground_freezing_rain, policy_version
                    FROM meteorology.meteorology_precipitation_phase_profiles
                    WHERE {w_sql}
                    ORDER BY valid_time_utc DESC, phase_profile_id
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


@router.get("/atmosphere/visibility")
async def list_atmosphere_visibility(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_visibility_research_runs WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT run_id, station_id, window_start_utc, window_end_utc, valid_measured_count,
                           right_censored_count, missing_sentinel_count, below_1000m_count,
                           below_500m_count, below_200m_count, below_50m_count, policy_version
                    FROM meteorology.meteorology_visibility_research_runs
                    WHERE {w_sql}
                    ORDER BY window_start_utc DESC, run_id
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


@router.get("/atmosphere/fog")
async def list_atmosphere_fog(
    connection: Database,
    station_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["hazard_kind IN ('FOG', 'FREEZING_FOG')", "is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_winter_weather_candidates WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT candidate_id, station_id, hazard_kind, evidence_class, observed_at_utc,
                           temporal_support_class, supported_duration_hours, scientific_note
                    FROM meteorology.meteorology_winter_weather_candidates
                    WHERE {w_sql}
                    ORDER BY observed_at_utc DESC, candidate_id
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


@router.get("/atmosphere/present-weather")
async def list_atmosphere_present_weather(
    connection: Database,
    station_id: str | None = None,
    code_system: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if station_id:
            where.append("station_id = :station_id")
            params["station_id"] = station_id
        if code_system:
            where.append("code_system = :code_system")
            params["code_system"] = code_system
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_present_weather_records WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT pw_record_id, station_id, observation_time_utc, raw_field_name, raw_weather_code,
                           code_system, source_report_type, provider_qc_flag, normalized_phenomenon, is_unknown_code
                    FROM meteorology.meteorology_present_weather_records
                    WHERE {w_sql}
                    ORDER BY observation_time_utc DESC, pw_record_id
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


@router.get("/atmosphere/dust")
async def get_atmosphere_dust(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.atmospheric_dust import (
        CAMS_DUST_SOURCE_REGISTRY,
        MET7_DUST_VARIABLE_REGISTRY,
        check_cams_ads_access_readonly,
    )

    try:
        await _set_query_timeout(connection)
        persisted_assets = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_atmospheric_dust_assets "
                        "WHERE is_synthetic = FALSE AND redistribution_rights IN ('PUBLIC_DOMAIN', 'PERMITTED_WITH_ATTRIBUTION')"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    ads_check = check_cams_ads_access_readonly()
    return {
        "database_status": "CONNECTED_POPULATED"
        if persisted_assets > 0
        else "CONNECTED_EMPTY",
        "persisted_dust_assets": persisted_assets,
        "cams_ads_access": ads_check.model_dump(mode="json"),
        "availability_status": "METADATA_ONLY"
        if persisted_assets == 0
        else "AVAILABLE",
        "dust_source_registry": [
            s.model_dump(mode="json") for s in CAMS_DUST_SOURCE_REGISTRY
        ],
        "dust_variable_registry": [
            v.model_dump(mode="json") for v in MET7_DUST_VARIABLE_REGISTRY
        ],
    }


@router.get("/atmosphere/dust/cases")
async def list_atmosphere_dust_cases(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = "is_synthetic = FALSE AND license_status IN ('PUBLIC_DOMAIN', 'CC_BY_4_0', 'PERMITTED_WITH_ATTRIBUTION')"
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_dust_case_studies WHERE {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT dust_case_id, entity_id, evidence_class, window_start_utc, window_end_utc,
                           source_region_attributed, source_region_label, source_dataset_id, source_revision, scientific_note
                    FROM meteorology.meteorology_dust_case_studies
                    WHERE {where}
                    ORDER BY window_start_utc DESC, dust_case_id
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


@router.get("/winter/avalanche-readiness")
async def get_winter_avalanche_readiness(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.winter_hazards import evaluate_winter_hazard_readiness

    try:
        await _set_query_timeout(connection)
        handoff_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_avalanche_feature_handoffs "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    rec = next(
        r
        for r in evaluate_winter_hazard_readiness()
        if r.hazard == "AVALANCHE_METEOROLOGICAL_HANDOFF"
    )
    return {
        "database_status": "CONNECTED_POPULATED"
        if handoff_cnt > 0
        else "CONNECTED_EMPTY",
        "persisted_handoff_records": handoff_cnt,
        "avalanche_susceptibility_score": None,
        "snowpack_stability_verified": False,
        "official_warning": False,
        "readiness": rec.model_dump(mode="json"),
    }


@router.get("/winter/coverage")
async def get_winter_coverage(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.winter_hazards import evaluate_winter_hazard_readiness

    try:
        await _set_query_timeout(connection)
        snow_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_snow_observation_summaries "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        vis_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_visibility_research_runs "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    return {
        "database_status": "CONNECTED_POPULATED"
        if (snow_cnt + vis_cnt) > 0
        else "CONNECTED_EMPTY",
        "persisted_snow_summaries": snow_cnt,
        "persisted_visibility_runs": vis_cnt,
        "hazard_readiness": [
            r.model_dump(mode="json") for r in evaluate_winter_hazard_readiness()
        ],
    }


@router.get("/winter/quality")
async def list_winter_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_winter_atmosphere_quality"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT quality_id, hazard_scope, source_dataset_id, source_revision,
                           total_records, rejected_or_flagged_records, missing_or_unavailable_variables,
                           quality_status, model_status, ml_readiness, negative_label_count,
                           scientific_note, recorded_at_utc
                    FROM meteorology.meteorology_winter_atmosphere_quality
                    ORDER BY recorded_at_utc DESC, quality_id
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


# ---------------------------------------------------------------------------
# MET-8 Read-Only NWP & Ensemble Research APIs (16 Endpoints)
# ---------------------------------------------------------------------------


@router.get("/forecasts/models")
async def get_nwp_models() -> dict[str, object]:
    from afet360_api.meteorology.nwp_ensemble import (
        MET8_CROSS_HAZARD_HANDOFFS,
        MET8_ENGINE_VERSION,
        MET8_NATIVE_GRID_REGISTRY,
        MET8_NWP_CONCEPT_REGISTRY,
        MET8_NWP_SOURCE_REGISTRY,
    )

    return {
        "engine_version": MET8_ENGINE_VERSION,
        "concept_count": len(MET8_NWP_CONCEPT_REGISTRY),
        "models": [m.model_dump(mode="json") for m in MET8_NWP_SOURCE_REGISTRY],
        "native_grids": [g.model_dump(mode="json") for g in MET8_NATIVE_GRID_REGISTRY],
        "cross_hazard_handoffs": [
            h.model_dump(mode="json") for h in MET8_CROSS_HAZARD_HANDOFFS
        ],
        "forecast_active": False,
        "official_warning": False,
    }


@router.get("/forecasts/overview")
async def get_forecasts_overview(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.nwp_ensemble import evaluate_nwp_scientific_readiness

    try:
        await _set_query_timeout(connection)
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_runs "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        assets_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_assets "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        ens_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_ensemble_summaries "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    return {
        "database_status": "CONNECTED_POPULATED"
        if (runs_cnt + assets_cnt) > 0
        else "CONNECTED_EMPTY",
        "persisted_forecast_runs": runs_cnt,
        "persisted_forecast_assets": assets_cnt,
        "persisted_ensemble_summaries": ens_cnt,
        "model_status": "MODEL_NOT_TRAINED",
        "ml_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "negative_label_count": 0,
        "readiness_dimensions": [
            r.model_dump(mode="json") for r in evaluate_nwp_scientific_readiness()
        ],
    }


@router.get("/forecasts/runs")
async def list_forecast_runs(
    connection: Database,
    source_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if source_id:
            where.append("source_id = :source_id")
            params["source_id"] = source_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_forecast_runs WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT forecast_run_id, source_id, model_version, initialization_time_utc,
                           issue_time_utc, cycle_utc, is_ensemble, expected_member_count,
                           forecast_active, official_warning
                    FROM meteorology.meteorology_forecast_runs
                    WHERE {w_sql}
                    ORDER BY initialization_time_utc DESC, forecast_run_id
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


@router.get("/forecasts/runs/{run_id}")
async def get_forecast_run_detail(
    run_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT forecast_run_id, source_id, model_version, initialization_time_utc,
                           issue_time_utc, cycle_utc, is_ensemble, expected_member_count,
                           forecast_active, official_warning
                    FROM meteorology.meteorology_forecast_runs
                    WHERE forecast_run_id = :run_id AND is_synthetic = FALSE
                    """
                    ),
                    {"run_id": run_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Forecast run not found")
    return dict(row)


@router.get("/forecasts/assets")
async def list_forecast_assets(
    connection: Database,
    forecast_run_id: str | None = None,
    variable_short_name: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = [
            "is_synthetic = FALSE",
            "license_status IN ('PUBLIC_DOMAIN', 'CC_BY_4_0', 'PERMITTED_WITH_ATTRIBUTION')",
        ]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if forecast_run_id:
            where.append("forecast_run_id = :forecast_run_id")
            params["forecast_run_id"] = forecast_run_id
        if variable_short_name:
            where.append("variable_short_name = :variable_short_name")
            params["variable_short_name"] = variable_short_name
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_forecast_assets WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, forecast_run_id, grid_id, ensemble_member_id, variable_short_name,
                           level_desc, valid_time_utc, lead_hours, accumulation_mode, http_status,
                           actual_bytes, local_sha256, decoder_version, retrieved_at_utc
                    FROM meteorology.meteorology_forecast_assets
                    WHERE {w_sql}
                    ORDER BY valid_time_utc DESC, asset_id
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


@router.get("/forecasts/assets/{asset_id}")
async def get_forecast_asset_detail(
    asset_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT asset_id, forecast_run_id, grid_id, ensemble_member_id, variable_short_name,
                           level_desc, valid_time_utc, lead_hours, accumulation_mode, official_url,
                           http_status, requested_byte_range, actual_bytes, local_sha256,
                           upstream_etag, upstream_last_modified, decoder_version, retrieved_at_utc
                    FROM meteorology.meteorology_forecast_assets
                    WHERE asset_id = :asset_id AND is_synthetic = FALSE
                    """
                    ),
                    {"asset_id": asset_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Forecast asset not found")
    return dict(row)


@router.get("/forecasts/availability")
async def list_forecast_availability(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_availability_evidence "
                        "WHERE is_synthetic = FALSE"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT evidence_id, asset_id, publication_time_utc, publication_evidence_type,
                           publication_evidence_source, decision_cutoff_utc, strict_as_of_eligible,
                           availability_status, recorded_at_utc
                    FROM meteorology.meteorology_forecast_availability_evidence
                    WHERE is_synthetic = FALSE
                    ORDER BY recorded_at_utc DESC, evidence_id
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


@router.get("/forecasts/strict-as-of")
async def get_forecasts_strict_as_of(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_availability_evidence "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        eligible = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_availability_evidence "
                        "WHERE is_synthetic = FALSE AND strict_as_of_eligible = TRUE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if total > 0 else "CONNECTED_EMPTY",
        "total_evidence_records": total,
        "strict_as_of_eligible_count": eligible,
        "fail_closed_policy": True,
        "last_modified_alone_eligible": False,
    }


@router.get("/forecasts/deterministic")
async def list_deterministic_forecasts(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = "ensemble_member_id = 'deterministic' AND is_synthetic = FALSE"
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_forecast_assets WHERE {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT asset_id, forecast_run_id, grid_id, variable_short_name, level_desc,
                           valid_time_utc, lead_hours, accumulation_mode, actual_bytes, local_sha256
                    FROM meteorology.meteorology_forecast_assets
                    WHERE {where}
                    ORDER BY valid_time_utc DESC, asset_id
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


@router.get("/forecasts/ensemble/members")
async def list_ensemble_members(
    connection: Database,
    forecast_run_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        where = ["is_synthetic = FALSE"]
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if forecast_run_id:
            where.append("forecast_run_id = :forecast_run_id")
            params["forecast_run_id"] = forecast_run_id
        w_sql = " AND ".join(where)
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_ensemble_members WHERE {w_sql}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT member_row_id, forecast_run_id, member_id, member_role, variable_id,
                           lead_hours, turkiye_mean_value, turkiye_min_value, turkiye_max_value,
                           units, decoded_ok
                    FROM meteorology.meteorology_ensemble_members
                    WHERE {w_sql}
                    ORDER BY forecast_run_id, member_id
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


@router.get("/forecasts/ensemble/statistics")
async def list_ensemble_statistics(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_ensemble_summaries "
                        "WHERE is_synthetic = FALSE"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT summary_id, forecast_run_id, variable_id, units, lead_hours,
                           expected_member_count, valid_member_count, completeness_status,
                           ensemble_mean, ensemble_median, ensemble_std, p10, p25, p50, p75, p90,
                           quantile_estimator, std_convention, calibration_status
                    FROM meteorology.meteorology_ensemble_summaries
                    WHERE is_synthetic = FALSE
                    ORDER BY computed_at_utc DESC, summary_id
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


@router.get("/forecasts/ensemble/exceedance")
async def list_ensemble_exceedance(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_exceedance_research "
                        "WHERE is_synthetic = FALSE"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT exceedance_id, forecast_run_id, variable_id, units,
                           accumulation_duration_hours, threshold_operator, threshold_value,
                           exceeding_member_count, valid_member_denominator,
                           raw_exceedance_fraction, is_calibrated_probability
                    FROM meteorology.meteorology_forecast_exceedance_research
                    WHERE is_synthetic = FALSE
                    ORDER BY computed_at_utc DESC, exceedance_id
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


@router.get("/forecasts/uncertainty")
async def get_forecasts_uncertainty(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.nwp_ensemble import MET8_UNCERTAINTY_DIMENSIONS

    try:
        await _set_query_timeout(connection)
        ens_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_ensemble_summaries "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if ens_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_ensemble_summaries": ens_cnt,
        "calibration_status": "NOT_CALIBRATED",
        "reliability_score": None,
        "uncertainty_dimensions": list(MET8_UNCERTAINTY_DIMENSIONS),
    }


@router.get("/forecasts/coverage")
async def get_forecasts_coverage(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.nwp_ensemble import MET8_NWP_SOURCE_REGISTRY

    try:
        await _set_query_timeout(connection)
        assets_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_assets "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if assets_cnt > 0
        else "CONNECTED_EMPTY",
        "persisted_real_assets": assets_cnt,
        "source_registry": [
            m.model_dump(mode="json") for m in MET8_NWP_SOURCE_REGISTRY
        ],
    }


@router.get("/forecasts/quality")
async def list_forecasts_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_nwp_quality"),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT quality_id, forecast_run_id, total_assets, decoded_assets,
                           strict_as_of_eligible_assets, transfer_bytes, quality_status,
                           model_status, ml_readiness, negative_label_count, scientific_note, recorded_at_utc
                    FROM meteorology.meteorology_nwp_quality
                    ORDER BY recorded_at_utc DESC, quality_id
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


@router.get("/forecasts/readiness")
async def get_forecasts_readiness(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.nwp_ensemble import evaluate_nwp_scientific_readiness

    try:
        await _set_query_timeout(connection)
        runs_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_runs "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED" if runs_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_runs": runs_cnt,
        "model_status": "MODEL_NOT_TRAINED",
        "ml_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "negative_label_count": 0,
        "dimensions": [
            r.model_dump(mode="json") for r in evaluate_nwp_scientific_readiness()
        ],
    }


# ---------------------------------------------------------------------------
# MET-9: Historical Meteorological Forecast Verification & Calibration Readiness
# (17 Read-Only Endpoints; total meteorology endpoints: 123 + 17 = 140)
# ---------------------------------------------------------------------------


@router.get("/verification/overview")
async def get_verification_overview(connection: Database) -> dict[str, object]:
    from afet360_api.meteorology.verification_engine import (
        MET9_VERIFICATION_CONCEPT_REGISTRY,
    )

    try:
        await _set_query_timeout(connection)
        studies_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_verification_studies "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
        pairs_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_forecast_observation_pairs "
                        "WHERE is_synthetic = FALSE"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if studies_cnt > 0
        else "CONNECTED_EMPTY",
        "persisted_studies": studies_cnt,
        "persisted_pairs": pairs_cnt,
        "taxonomy_concepts_count": len(MET9_VERIFICATION_CONCEPT_REGISTRY),
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "baseline_frozen": False,
        "forecast_active": False,
        "official_warning": False,
        "negative_label_count": 0,
        "verification_scope_note": "Historical archive meteorological forecast verification only; NOT physical disaster validation or official warning evaluation.",
    }


@router.get("/verification/studies")
async def list_verification_studies(
    connection: Database,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        syn_clause = "" if include_synthetic else "WHERE is_synthetic = FALSE"
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_verification_studies {syn_clause}"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT study_id, study_name, model_id, observation_source_id,
                           verification_scope, strict_as_of_eligible, evaluation_start_utc,
                           evaluation_end_utc, planned_init_days, matched_init_days,
                           unique_stations, transfer_bytes, is_synthetic, method_version
                    FROM meteorology.meteorology_verification_studies
                    {syn_clause}
                    ORDER BY created_at_utc DESC, study_id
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


@router.get("/verification/studies/{study_id}")
async def get_verification_study(
    study_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT study_id, study_name, model_id, observation_source_id,
                           verification_scope, strict_as_of_eligible, evaluation_start_utc,
                           evaluation_end_utc, planned_init_days, matched_init_days,
                           unique_stations, transfer_bytes, is_synthetic, method_version
                    FROM meteorology.meteorology_verification_studies
                    WHERE study_id = :sid
                    """
                    ),
                    {"sid": study_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Verification study not found")
    return {"database_status": "CONNECTED_POPULATED", "item": dict(row)}


@router.get("/verification/pairs")
async def list_verification_pairs(
    connection: Database,
    study_id: str | None = None,
    variable_id: str | None = None,
    include_synthetic: bool = Query(default=False),
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        clauses: list[str] = []
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        if not include_synthetic:
            clauses.append("is_synthetic = FALSE")
        if study_id:
            clauses.append("study_id = :study_id")
            params["study_id"] = study_id
        if variable_id:
            clauses.append("variable_id = :variable_id")
            params["variable_id"] = variable_id
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_forecast_observation_pairs {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT match_id, study_id, station_id, observation_source_id, forecast_run_id,
                           model_id, variable_id, unit, forecast_lead_hours, valid_time_utc,
                           observation_time_utc, temporal_diff_seconds, spatial_sampling_method,
                           forecast_value, observation_value, strict_as_of_eligible, match_eligible
                    FROM meteorology.meteorology_forecast_observation_pairs
                    {where}
                    ORDER BY valid_time_utc DESC, match_id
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


@router.get("/verification/deterministic")
async def list_deterministic_verification(
    connection: Database,
    study_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = ""
        if study_id:
            where = "WHERE study_id = :study_id"
            params["study_id"] = study_id
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_deterministic_verification {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT det_id, study_id, model_id, variable_id, unit, lead_hours,
                           station_scope, verification_scope, strict_as_of_eligible,
                           eligible_sample_count, bias, mae, rmse, medae, error_std, pearson_r
                    FROM meteorology.meteorology_deterministic_verification
                    {where}
                    ORDER BY det_id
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


@router.get("/verification/categorical")
async def list_categorical_verification(
    connection: Database,
    study_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = "WHERE study_id = :study_id" if study_id else ""
        if study_id:
            params["study_id"] = study_id
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_categorical_verification {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT cat_id, study_id, variable_id, unit, threshold_value, operator,
                           total_pairs, hits, misses, false_alarms, correct_negatives,
                           base_rate, pod, far, csi, frequency_bias, specificity,
                           domain_negative_label_count
                    FROM meteorology.meteorology_categorical_verification
                    {where}
                    ORDER BY cat_id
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


@router.get("/verification/ensemble")
async def list_ensemble_verification(
    connection: Database,
    study_id: str | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        where = "WHERE study_id = :study_id" if study_id else ""
        if study_id:
            params["study_id"] = study_id
        total = int(
            (
                await connection.execute(
                    text(
                        f"SELECT COUNT(*) FROM meteorology.meteorology_ensemble_verification {where}"
                    ),
                    params,
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    f"""
                    SELECT ens_verif_id, study_id, model_id, variable_id, unit, lead_hours,
                           expected_member_count, actual_member_count, roster_scope,
                           sample_count, mean_empirical_crps, mean_fair_crps,
                           rmse_of_ensemble_mean, rms_ensemble_spread, spread_skill_ratio,
                           calibration_status
                    FROM meteorology.meteorology_ensemble_verification
                    {where}
                    ORDER BY ens_verif_id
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


@router.get("/verification/crps")
async def list_verification_crps(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_ensemble_verification"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT ens_verif_id, study_id, model_id, variable_id, unit, lead_hours,
                           expected_member_count, actual_member_count, roster_scope,
                           sample_count, mean_empirical_crps, mean_fair_crps
                    FROM meteorology.meteorology_ensemble_verification
                    ORDER BY ens_verif_id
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


@router.get("/verification/brier")
async def list_verification_brier(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_brier_scores")
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT brier_id, study_id, variable_id, threshold_value, operator,
                           paired_sample_count, member_denominator, brier_score,
                           reference_probability, reference_brier_score, brier_skill_score,
                           calibration_status, reference_source_note
                    FROM meteorology.meteorology_brier_scores
                    ORDER BY brier_id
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


@router.get("/verification/reliability")
async def list_verification_reliability(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_reliability_bins"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT rel_bin_id, study_id, brier_id, bin_index, bin_lower, bin_upper,
                           sample_count, mean_forecast_prob, observed_frequency, base_rate, is_empty
                    FROM meteorology.meteorology_reliability_bins
                    ORDER BY study_id, bin_index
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


@router.get("/verification/rank-histogram")
async def list_verification_rank_histograms(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_rank_histograms")
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT rank_hist_id, study_id, variable_id, lead_hours, member_count,
                           num_rank_bins, sample_count, bin_counts_json, edge_bin_fraction,
                           tie_handling_method, diagnostic_note
                    FROM meteorology.meteorology_rank_histograms
                    ORDER BY rank_hist_id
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


@router.get("/verification/spread-skill")
async def list_verification_spread_skill(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text("SELECT COUNT(*) FROM meteorology.meteorology_spread_skill")
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT spread_skill_id, study_id, variable_id, lead_hours, sample_count,
                           member_count, rmse_of_ensemble_mean, rms_ensemble_spread,
                           spread_skill_ratio, scientific_note
                    FROM meteorology.meteorology_spread_skill
                    ORDER BY spread_skill_id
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


@router.get("/verification/baselines")
async def list_verification_baselines(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_baseline_comparisons"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT baseline_id, study_id, baseline_type, variable_id, lead_hours,
                           matched_sample_count, model_rmse, baseline_rmse,
                           mse_skill_score, mae_skill_score, baseline_eligible,
                           baseline_frozen, limitation_note
                    FROM meteorology.meteorology_baseline_comparisons
                    ORDER BY baseline_id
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


@router.get("/verification/calibration-readiness")
async def get_verification_calibration_readiness(
    connection: Database,
) -> dict[str, object]:
    from afet360_api.meteorology.verification_engine import (
        evaluate_calibration_readiness,
    )

    try:
        await _set_query_timeout(connection)
        rows_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_calibration_readiness"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    report = evaluate_calibration_readiness(
        matched_deterministic_days=0,
        matched_full_ensemble_days=0,
        strict_as_of_verified_days=0,
        era5_baseline_frozen=False,
    )
    return {
        "database_status": "CONNECTED_POPULATED" if rows_cnt > 0 else "CONNECTED_EMPTY",
        "persisted_assessments": rows_cnt,
        "readiness": report.model_dump(mode="json"),
    }


@router.get("/verification/coverage")
async def get_verification_coverage(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_verification_packages"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT package_id, study_id, forecast_run_id, model_id, variable_id,
                           lead_hours, member_scope, expected_bytes, actual_bytes,
                           acquisition_status, decode_status, matching_status, strict_as_of_eligible
                    FROM meteorology.meteorology_verification_packages
                    ORDER BY package_id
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


@router.get("/verification/quality")
async def list_verification_quality(
    connection: Database,
    limit: Limit = 100,
    offset: Offset = 0,
) -> PaginatedDbResponse:
    try:
        await _set_query_timeout(connection)
        params: dict[str, object] = {"limit": limit + 1, "offset": offset}
        total = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_verification_quality"
                    )
                )
            ).scalar_one()
        )
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT quality_id, study_id, planned_cases, acquired_cases, decoded_cases,
                           strictly_comparable_matches, rejected_matches,
                           strict_as_of_eligible_cases, transfer_bytes, quality_status,
                           scientific_note, recorded_at_utc
                    FROM meteorology.meteorology_verification_quality
                    ORDER BY recorded_at_utc DESC, quality_id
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


@router.get("/verification/limitations")
async def get_verification_limitations(connection: Database) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        studies_cnt = int(
            (
                await connection.execute(
                    text(
                        "SELECT COUNT(*) FROM meteorology.meteorology_verification_studies"
                    )
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "database_status": "CONNECTED_POPULATED"
        if studies_cnt > 0
        else "CONNECTED_EMPTY",
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "baseline_frozen": False,
        "forecast_active": False,
        "official_warning": False,
        "negative_label_count": 0,
        "limitations": [
            "Historical NOAA AWS archive Last-Modified timestamps are NOT proof of original first publication (strict_as_of_eligible=false).",
            "Station verification covers 7 NOAA ISD stations (2023-2024); sparse point network cannot support gridded spatial FSS.",
            "MET-3 ERA5 climatology baseline_frozen=false (production 0/105); climatology skill scores are withheld.",
            "CAMS ADS remains AUTH_REQUIRED/METADATA_ONLY; no real atmospheric dust verification.",
            "Threshold-negative meteorological observations are NOT physical disaster negative labels (negative_label_count=0).",
            "No MGM, AFAD, or ESWD physical disaster inventory is integrated; physical hazard validation is NOT_VALIDATED.",
            "No calibration or ML model has been trained (MODEL_NOT_TRAINED, NOT_CALIBRATED).",
        ],
    }
