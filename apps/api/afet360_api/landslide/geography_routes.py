"""LS-1 / LS-1R Read-only national geographic API routes for AFET360 Landslide Intelligence.

Endpoints:
- GET /api/v1/landslide/geography/provinces
- GET /api/v1/landslide/geography/provinces/{province_id}
- GET /api/v1/landslide/geography/provinces/{province_id}/geometry  (PostGIS-backed)
- GET /api/v1/landslide/geography/coverage                           (PostGIS-aware)
- GET /api/v1/landslide/geography/pilot-areas
- GET /api/v1/landslide/geography/crs-zones
- GET /api/v1/landslide/geography/crosswalk                          (PostGIS-backed)
- GET /api/v1/landslide/map/layers

Distinguishes strictly between:
- Connected & populated PostGIS (real geometries / crosswalk links)
- Connected & empty PostGIS (honest NOT_AVAILABLE / CONNECTED_EMPTY)
- Unavailable database (HTTP 503 on DB-backed endpoints; UNAVAILABLE flag on coverage)
Never presents static metadata fallback as live database records.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..science.common import Contract, DataOrigin
from .capabilities import SCIENTIFIC_BOUNDARIES
from .contracts import CapabilityState, LandslideConceptClass, LandslideEnvelope
from .crs_analysis import compute_crs_comparison_report
from .geography import (
    PILOT_REGION_CANDIDATES,
    PILOT_SCORING_WEIGHTS,
    SPATIAL_UNIT_OPTIONS,
)
from .provinces_ref import (
    GEOBOUNDARIES_TUR_ADM1_SHA256,
    HYDROBASINS_EU_L6_SHA256,
    TURKEY_PROVINCES_81,
    lookup_province,
)

geo_router = APIRouter(tags=["landslide-geography"])

MAX_LIMIT = 100
MAX_CROSSWALK_LIMIT = 200


def _now() -> datetime:
    return datetime.now(UTC)


async def landslide_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        raise HTTPException(
            status_code=503, detail="Landslide geospatial database unavailable"
        )
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SET LOCAL statement_timeout = '3000ms'"))
            yield connection
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide geospatial database unavailable"
        ) from None


LandslideDatabase = Annotated[AsyncConnection, Depends(landslide_connection)]


def _parse_bbox(
    bbox: str | None, *, max_lon_span: float = 30.0, max_lat_span: float = 15.0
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


def _bbox_intersects(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> bool:
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


class MapLayerSpec(Contract):
    layer_id: str
    title_tr: str
    title_en: str
    geometry_type: str
    capability_state: CapabilityState
    source: str
    license: str
    attribution: str
    scientific_warning: str


LANDSLIDE_MAP_LAYERS: tuple[MapLayerSpec, ...] = (
    MapLayerSpec(
        layer_id="landslide-provinces-81",
        title_tr="Türkiye 81 İl Referans Sınırları (Açık Alternatif)",
        title_en="Türkiye 81 Provinces Reference Boundaries (Open Alternative)",
        geometry_type="MultiPolygon",
        capability_state=CapabilityState.PARTIAL,
        source="geoBoundaries gbOpen TUR ADM1 (SHA-256 verified read-only reuse)",
        license="CC BY-SA 2.0",
        attribution="geoBoundaries / OpenStreetMap contributors",
        scientific_warning="NON_AUTHORITATIVE_OPEN administrative boundary; not a geomorphological modeling unit.",
    ),
    MapLayerSpec(
        layer_id="landslide-hydrobasins-l6-crosswalk",
        title_tr="HydroBASINS Seviye 6 Havza Çapraz Bağlantısı",
        title_en="HydroBASINS Level 6 Catchment Crosswalk",
        geometry_type="Polygon",
        capability_state=CapabilityState.RESEARCH_ONLY,
        source="HydroSHEDS HydroBASINS v1.c (SHA-256 verified read-only reuse)",
        license="HydroSHEDS Academic/Research Licence (WWF) — no public redistribution",
        attribution="Lehner & Grill (2013), HydroSHEDS",
        scientific_warning="Alternative catchment layer; commercial and public redistribution restricted.",
    ),
    MapLayerSpec(
        layer_id="landslide-pilot-candidates",
        title_tr="LS-1 Aday Pilot ve Coğrafi Holdout Bölgeleri",
        title_en="LS-1 Candidate Pilot & Geographic Holdout Regions",
        geometry_type="Metadata / Province Grouping",
        capability_state=CapabilityState.RESEARCH_ONLY,
        source="AFET360 LS-1 Reproducible Pilot Scoring",
        license="AFET360 Internal Research Metadata",
        attribution="AFET360",
        scientific_warning="Candidate boundaries not frozen until LS-2/LS-3 real data verification.",
    ),
    MapLayerSpec(
        layer_id="landslide-soilgrids-250m-feasibility",
        title_tr="SoilGrids 2.0 (250 m) Toprak Tekstürü Pilotu",
        title_en="SoilGrids 2.0 (250 m) Soil Texture Pilot",
        geometry_type="Raster (250 m WCS)",
        capability_state=CapabilityState.RESEARCH_ONLY,
        source="ISRIC SoilGrids 2.0",
        license="CC BY 4.0",
        attribution="Poggio et al. (2021), ISRIC",
        scientific_warning="250 m statistical surface soil prediction; NOT geotechnical shear parameters (c', phi') and resampling to 30 m does not create 30 m information.",
    ),
    MapLayerSpec(
        layer_id="landslide-mta-inventory-blocked",
        title_tr="MTA Ulusal Heyelan ve Jeoloji Katmanı (Kilitli)",
        title_en="MTA National Landslide & Geology Layer (Locked)",
        geometry_type="Polygon",
        capability_state=CapabilityState.PURCHASE_REQUIRED,
        source="MTA",
        license="PURCHASE_REQUIRED / Institutional Permission",
        attribution="MTA",
        scientific_warning="Fail-closed: no unauthorized WMS/WFS extraction or scraping.",
    ),
)


@geo_router.get("/geography/provinces", response_model=LandslideEnvelope)
async def list_provinces(
    region: Annotated[
        str | None, Query(description="Filter by Turkish geographical region")
    ] = None,
    utm_zone: Annotated[
        str | None, Query(description="Filter by primary UTM CRS e.g. EPSG:32637")
    ] = None,
    bbox: Annotated[
        str | None, Query(description="Filter by minLon,minLat,maxLon,maxLat")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 81,
    offset: Annotated[int, Query(ge=0, le=81)] = 0,
) -> LandslideEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    items = TURKEY_PROVINCES_81
    if region is not None:
        reg_key = region.strip().upper()
        items = tuple(p for p in items if p.region == reg_key)
    if utm_zone is not None:
        utm_key = utm_zone.strip().upper()
        items = tuple(p for p in items if p.utm_crs == utm_key)
    if parsed_bbox is not None:
        items = tuple(p for p in items if _bbox_intersects(p.bbox_wgs84, parsed_bbox))

    sliced = items[offset : offset + limit]
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "81-province canonical reference registry derived read-only from geoBoundaries gbOpen TUR ADM1 (CC BY-SA 2.0).",
            "Administrative units are for governance/summary only and are NOT geomorphological landslide modeling units.",
            "MODEL_NOT_TRAINED; forecast and official warnings are disabled.",
        ),
        record_count=len(sliced),
        data={
            "total_matching": len(items),
            "limit": limit,
            "offset": offset,
            "source_sha256": GEOBOUNDARIES_TUR_ADM1_SHA256,
            "provinces": sliced,
        },
    )


@geo_router.get("/geography/provinces/{province_id}", response_model=LandslideEnvelope)
async def get_province_detail(province_id: str) -> LandslideEnvelope:
    province = lookup_province(province_id)
    if province is None:
        raise HTTPException(status_code=404, detail="Province not found")
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "NON_AUTHORITATIVE_OPEN administrative metadata (geoBoundaries gbOpen TUR ADM1, CC BY-SA 2.0).",
            "Use zone-specific UTM or TUREF TM CRS for local metric terrain analysis.",
        ),
        record_count=1,
        data=province,
    )


@geo_router.get(
    "/geography/provinces/{province_id}/geometry",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide geospatial database unavailable"}},
)
async def get_province_geometry(
    province_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    province = lookup_province(province_id)
    if province is None:
        raise HTTPException(status_code=404, detail="Province not found")

    try:
        row = (
            (
                await conn.execute(
                    text(
                        """
                    SELECT
                        p.province_id,
                        p.area_km2_geodesic,
                        p.authority_status,
                        p.license_text,
                        p.source_revision_id::text AS source_revision_id,
                        ST_AsGeoJSON(p.geom, 6) AS geom_json,
                        ST_IsValid(p.geom) AS geom_valid
                    FROM landslide.landslide_provinces p
                    WHERE p.province_id = :pid
                    """
                    ),
                    {"pid": province.province_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide geospatial database unavailable"
        ) from None

    if row is None or row["geom_json"] is None or not row["geom_valid"]:
        return LandslideEnvelope(
            phase="LS-1",
            data_origin=DataOrigin.DERIVED,
            concept_class=LandslideConceptClass.METADATA_FOUNDATION,
            capability_state=CapabilityState.NOT_AVAILABLE,
            generated_at=_now(),
            limitations=(
                "PostGIS is reachable, but `landslide.landslide_provinces` does not yet hold a valid persisted MultiPolygon for this province.",
                "Static bbox metadata is not presented as a live PostGIS geometry.",
            ),
            record_count=0,
            data={
                "province_id": province.province_id,
                "database_status": "CONNECTED_EMPTY",
                "geometry_available": False,
                "bbox_wgs84": province.bbox_wgs84,
                "expected_source_sha256": GEOBOUNDARIES_TUR_ADM1_SHA256,
            },
        )

    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.OBSERVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Persisted PostGIS MultiPolygon (SRID 4326) from geoBoundaries gbOpen TUR ADM1 (CC BY-SA 2.0).",
            "NON_AUTHORITATIVE_OPEN administrative boundary; not an official legal border.",
        ),
        record_count=1,
        data={
            "province_id": row["province_id"],
            "database_status": "CONNECTED_POPULATED",
            "geometry_available": True,
            "area_km2_geodesic": row["area_km2_geodesic"],
            "authority_status": row["authority_status"],
            "license": row["license_text"],
            "source_revision_id": row["source_revision_id"],
            "geometry": json.loads(row["geom_json"]),
        },
    )


@geo_router.get("/geography/coverage", response_model=LandslideEnvelope)
async def get_geography_coverage(request: Request) -> LandslideEnvelope:
    total_area = round(sum(p.area_km2_geodesic for p in TURKEY_PROVINCES_81), 2)
    by_region: dict[str, int] = {}
    by_utm: dict[str, int] = {}
    for p in TURKEY_PROVINCES_81:
        by_region[p.region] = by_region.get(p.region, 0) + 1
        by_utm[p.utm_crs] = by_utm.get(p.utm_crs, 0) + 1

    db_available = False
    persisted_provinces: int | None = None
    valid_geoms: int | None = None
    missing_geoms: int | None = None
    persisted_crosswalk: int | None = None
    source_revisions: list[str] = []

    engine = getattr(request.app.state, "engine", None)
    if engine is not None:
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SET LOCAL statement_timeout = '3000ms'"))
                prov_row = (
                    (
                        await conn.execute(
                            text(
                                """
                            SELECT
                                count(*)::int AS total_rows,
                                count(*) FILTER (WHERE geom IS NOT NULL AND ST_IsValid(geom))::int AS valid_geoms,
                                count(*) FILTER (WHERE geom IS NULL OR NOT ST_IsValid(geom))::int AS missing_geoms
                            FROM landslide.landslide_provinces
                            """
                            )
                        )
                    )
                    .mappings()
                    .one()
                )
                cw_count = (
                    await conn.execute(
                        text(
                            "SELECT count(*)::int FROM landslide.landslide_province_basin_crosswalk"
                        )
                    )
                ).scalar_one()
                revs = (
                    (
                        await conn.execute(
                            text(
                                "SELECT DISTINCT version_label FROM landslide.landslide_source_revisions ORDER BY 1"
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                db_available = True
                persisted_provinces = int(prov_row["total_rows"])
                valid_geoms = int(prov_row["valid_geoms"])
                missing_geoms = int(prov_row["missing_geoms"])
                persisted_crosswalk = int(cw_count)
                source_revisions = [str(r) for r in revs]
        except SQLAlchemyError:
            db_available = False

    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if (db_available and valid_geoms == 81)
        else CapabilityState.PARTIAL,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=81,
        data={
            "reference_provinces_registered": len(TURKEY_PROVINCES_81),
            "persisted_province_records": persisted_provinces,
            "valid_persisted_geometries": valid_geoms,
            "missing_geometries": missing_geoms,
            "persisted_crosswalk_relations": persisted_crosswalk,
            "source_revision": source_revisions,
            "assessment_scope": "NATIONAL_81_PROVINCE_GEOGRAPHIC_FOUNDATION",
            "database_availability": "AVAILABLE" if db_available else "UNAVAILABLE",
            "total_geodesic_area_km2": total_area,
            "provinces_by_region": by_region,
            "provinces_by_utm_zone": by_utm,
            "reusable_artifacts_verified": {
                "geoBoundaries_TUR_ADM1_sha256": GEOBOUNDARIES_TUR_ADM1_SHA256,
                "hydrobasins_eu_l6_sha256": HYDROBASINS_EU_L6_SHA256,
            },
            "validated_model_coverage": "NONE_LS1_GEOGRAPHY_ONLY",
            "lithology_status": "PURCHASE_REQUIRED_NO_FABRICATED_LITHOLOGY",
            "soilgrids_250m_status": "PILOT_ONLY_NOT_GEOTECHNICAL_PARAMETERS",
        },
    )


@geo_router.get("/geography/pilot-areas", response_model=LandslideEnvelope)
async def get_pilot_areas() -> LandslideEnvelope:
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Approved LS-1 scientific work plan: Eastern Black Sea (primary rainfall pilot), EAFZ (separate coseismic pilot), Western Black Sea (independent geographic holdout candidate).",
            "Exact pilot polygons, holdout boundaries, and final resolution remain unfrozen until LS-2/LS-3 real data verification.",
            "No feature selection, model selection, or hyperparameter tuning data may leak from the geographic holdout region.",
        ),
        record_count=len(PILOT_REGION_CANDIDATES),
        data={
            "scoring_weights": PILOT_SCORING_WEIGHTS,
            "boundaries_frozen": False,
            "spatial_units": SPATIAL_UNIT_OPTIONS,
            "candidates": PILOT_REGION_CANDIDATES,
        },
    )


@geo_router.get("/geography/crs-zones", response_model=LandslideEnvelope)
async def get_crs_zones() -> LandslideEnvelope:
    report = compute_crs_comparison_report()
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Empirical WGS84 geodesic vs projected area comparison computed dynamically with pyproj.",
            "Single-zone Muğla EPSG:32635 causes >3% to >5% area distortion in eastern Türkiye and must not be applied nationally.",
        ),
        record_count=len(report.zones),
        data=report,
    )


@geo_router.get(
    "/geography/crosswalk",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide geospatial database unavailable"}},
)
async def get_province_basin_crosswalk(
    conn: LandslideDatabase,
    province_id: Annotated[
        str | None, Query(description="Optional province filter e.g. TR-53")
    ] = None,
    include_slivers: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=MAX_CROSSWALK_LIMIT)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    resolved_pid: str | None = None
    if province_id is not None:
        prov = lookup_province(province_id)
        if prov is None:
            raise HTTPException(status_code=404, detail="Province not found")
        resolved_pid = prov.province_id

    where_clauses = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if resolved_pid is not None:
        where_clauses.append("province_id = :pid")
        params["pid"] = resolved_pid
    if not include_slivers:
        where_clauses.append("is_sliver = FALSE")
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    try:
        total = (
            await conn.execute(
                text(
                    f"SELECT count(*)::int FROM landslide.landslide_province_basin_crosswalk {where_sql}"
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
                        province_id,
                        hybas_id,
                        hybas_level,
                        overlap_area_km2,
                        province_share_pct,
                        is_sliver,
                        authority_status,
                        source_revision_id::text AS source_revision_id
                    FROM landslide.landslide_province_basin_crosswalk
                    {where_sql}
                    ORDER BY province_id, overlap_area_km2 DESC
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
            status_code=503, detail="Landslide geospatial database unavailable"
        ) from None

    links = [dict(r) for r in rows]
    populated = int(total) > 0
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Alternative research catchment linkage (HydroBASINS L6); NOT an official SYGM basin boundary.",
            "HydroSHEDS v1.c is restricted to academic/research use without public redistribution.",
        ),
        record_count=len(links),
        data={
            "crosswalk_type": "PROVINCE_TO_HYDROBASINS_L6",
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "total_matching": int(total),
            "limit": limit,
            "offset": offset,
            "include_slivers": include_slivers,
            "license": "HydroSHEDS Academic/Research Licence (WWF) — no public redistribution",
            "source_sha256": HYDROBASINS_EU_L6_SHA256,
            "links": links,
        },
    )


@geo_router.get("/map/layers", response_model=LandslideEnvelope)
async def get_landslide_map_layers() -> LandslideEnvelope:
    return LandslideEnvelope(
        phase="LS-1",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=len(LANDSLIDE_MAP_LAYERS),
        data=LANDSLIDE_MAP_LAYERS,
    )
