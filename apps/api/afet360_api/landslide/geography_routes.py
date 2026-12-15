"""LS-1 Read-only national geographic API routes for AFET360 Landslide Intelligence.

Endpoints:
- GET /api/v1/landslide/geography/provinces
- GET /api/v1/landslide/geography/provinces/{province_id}
- GET /api/v1/landslide/geography/provinces/{province_id}/geometry
- GET /api/v1/landslide/geography/coverage
- GET /api/v1/landslide/geography/pilot-areas
- GET /api/v1/landslide/geography/crs-zones
- GET /api/v1/landslide/geography/crosswalk
- GET /api/v1/landslide/map/layers

Never fabricates geometries or database records: when PostGIS or local verified
GeoJSON is unavailable, returns honest METADATA_ONLY or NOT_AVAILABLE envelopes.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query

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


def _now() -> datetime:
    return datetime.now(UTC)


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
        title_tr="SoilGrids 2.0 (250 m) Toprak Tekstürü Fizibilitesi",
        title_en="SoilGrids 2.0 (250 m) Soil Texture Feasibility",
        geometry_type="Raster (250 m WCS)",
        capability_state=CapabilityState.NOT_AVAILABLE,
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
    "/geography/provinces/{province_id}/geometry", response_model=LandslideEnvelope
)
async def get_province_geometry(province_id: str) -> LandslideEnvelope:
    province = lookup_province(province_id)
    if province is None:
        raise HTTPException(status_code=404, detail="Province not found")
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Raw province MultiPolygon geometry is not embedded in API source control or fabricated when PostGIS table `landslide.landslide_provinces` is unpopulated.",
            "Bounding box and geodesic area metadata are provided honestly; full vector geometry requires populated PostGIS LS-1 table.",
        ),
        record_count=0,
        data={
            "province_id": province.province_id,
            "geometry_available": False,
            "status": "METADATA_ONLY_NO_POPULATED_GEOMETRY",
            "bbox_wgs84": province.bbox_wgs84,
            "area_km2_geodesic": province.area_km2_geodesic,
            "expected_source_sha256": GEOBOUNDARIES_TUR_ADM1_SHA256,
        },
    )


@geo_router.get("/geography/coverage", response_model=LandslideEnvelope)
async def get_geography_coverage() -> LandslideEnvelope:
    total_area = round(sum(p.area_km2_geodesic for p in TURKEY_PROVINCES_81), 2)
    by_region: dict[str, int] = {}
    by_utm: dict[str, int] = {}
    for p in TURKEY_PROVINCES_81:
        by_region[p.region] = by_region.get(p.region, 0) + 1
        by_utm[p.utm_crs] = by_utm.get(p.utm_crs, 0) + 1
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.PARTIAL,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=81,
        data={
            "national_provinces_registered": len(TURKEY_PROVINCES_81),
            "total_geodesic_area_km2": total_area,
            "provinces_by_region": by_region,
            "provinces_by_utm_zone": by_utm,
            "reusable_artifacts_verified": {
                "geoBoundaries_TUR_ADM1_sha256": GEOBOUNDARIES_TUR_ADM1_SHA256,
                "hydrobasins_eu_l6_sha256": HYDROBASINS_EU_L6_SHA256,
            },
            "validated_model_coverage": "NONE_LS1_GEOGRAPHY_ONLY",
            "lithology_status": "PURCHASE_REQUIRED_NO_FABRICATED_LITHOLOGY",
            "soilgrids_250m_status": "FEASIBILITY_ONLY_NOT_GEOTECHNICAL_PARAMETERS",
        },
    )


@geo_router.get("/geography/pilot-areas", response_model=LandslideEnvelope)
async def get_pilot_areas() -> LandslideEnvelope:
    return LandslideEnvelope(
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


@geo_router.get("/geography/crosswalk", response_model=LandslideEnvelope)
async def get_province_basin_crosswalk(
    province_id: Annotated[
        str | None, Query(description="Optional province filter e.g. TR-53")
    ] = None,
) -> LandslideEnvelope:
    if province_id is not None and lookup_province(province_id) is None:
        raise HTTPException(status_code=404, detail="Province not found")
    payload: dict[str, Any] = {
        "crosswalk_type": "PROVINCE_TO_HYDROBASINS_L6",
        "authority_status": "ALTERNATIVE_GEOMETRY_AVAILABLE_LOCAL_ONLY",
        "license": "HydroSHEDS Academic/Research Licence (WWF) — no public redistribution",
        "source_sha256": HYDROBASINS_EU_L6_SHA256,
        "database_populated": False,
        "province_filter": province_id,
        "links": [],
    }
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Crosswalk rows are served only when `landslide.landslide_province_basin_crosswalk` is populated in PostGIS; never fabricated.",
            "HydroSHEDS v1.c is restricted to academic/research use without public redistribution.",
        ),
        record_count=0,
        data=payload,
    )


@geo_router.get("/map/layers", response_model=LandslideEnvelope)
async def get_landslide_map_layers() -> LandslideEnvelope:
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=len(LANDSLIDE_MAP_LAYERS),
        data=LANDSLIDE_MAP_LAYERS,
    )
