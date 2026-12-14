"""Read-only FastAPI foundation for AFET360 Flood Module (/api/v1/flood/*)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from .contracts import (
    OFFICIAL_TURKEY_BASINS,
    PILOT_BASINS,
    AuthorityStatus,
    CapabilityState,
    DataOrigin,
    FloodCapabilityItem,
    FloodEnvelope,
    OutputClass,
)

router = APIRouter(prefix="/api/v1/flood", tags=["flood"])

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_FLOOD_ARTIFACT_DIR = REPO_ROOT / ".local" / "research" / "flood" / "fl1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _load_json_artifact(
    name: str, base_dir: Path | None = None
) -> dict[str, Any] | None:
    root = base_dir or DEFAULT_FLOOD_ARTIFACT_DIR
    path = root / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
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
    if minx >= maxx or miny >= maxy:
        raise HTTPException(status_code=422, detail="Invalid bbox ordering")
    if (maxx - minx) > 30.0 or (maxy - miny) > 20.0:
        raise HTTPException(
            status_code=422,
            detail="Requested bbox exceeds maximum allowed spatial extent",
        )
    return (minx, miny, maxx, maxy)


def _bbox_intersects(
    a: list[float] | tuple[float, ...], b: tuple[float, float, float, float]
) -> bool:
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


@router.get("/capabilities", response_model=FloodEnvelope)
def get_flood_capabilities() -> FloodEnvelope:
    summary = _load_json_artifact("fl1_summary.json")
    has_provinces = bool(summary and summary.get("province_count", 0) == 81)
    has_hydro = bool(summary and summary.get("hydrobasins_l6_count", 0) > 0)
    has_terrain = bool(summary and summary.get("pilot_terrain_asset_count", 0) > 0)

    items = [
        FloodCapabilityItem(
            capability="national_provinces_81",
            state=CapabilityState.AVAILABLE
            if has_provinces
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.NON_AUTHORITATIVE_OPEN,
            native_resolution="Vector (geoBoundaries TUR ADM1)",
            effective_scientific_resolution="Administrative reporting & filtering only",
            limitations=[
                "Non-authoritative open boundary (CC BY-SA 2.0); not HGM official digital cadastre"
            ],
        ),
        FloodCapabilityItem(
            capability="official_25_basin_metadata",
            state=CapabilityState.AVAILABLE,
            authority_status=AuthorityStatus.OFFICIAL_METADATA_ONLY,
            limitations=[
                "Official SYGM 25-basin digital polygons are not openly downloadable"
            ],
        ),
        FloodCapabilityItem(
            capability="hydrobasins_hydrorivers_network",
            state=CapabilityState.AVAILABLE
            if has_hydro
            else CapabilityState.LICENSE_REVIEW_REQUIRED,
            authority_status=AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
            native_resolution="15 arc-second (~500 m, HydroSHEDS v1c/v10)",
            effective_scientific_resolution="Basin/sub-basin topology & major river network",
            limitations=[
                "HydroSHEDS academic/research license; non-commercial redistribution constraints apply"
            ],
        ),
        FloodCapabilityItem(
            capability="pilot_terrain_hand_twi",
            state=CapabilityState.AVAILABLE
            if has_terrain
            else CapabilityState.NOT_AVAILABLE,
            authority_status=AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
            native_resolution="30 m (Copernicus DEM GLO-30 DSM)",
            effective_scientific_resolution="Pilot catchment terrain indicators (not validated flood depth)",
            limitations=[
                "GLO-30 is a Digital Surface Model (DSM), not bare-earth bathymetry",
                "HAND and TWI are terrain indicators, not validated flood probabilities or inundation maps",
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
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={"phase": "FL-1", "registry_version": "1.0.0"},
        limitations=[
            "AFET360 is a scientific research platform and does not replace AFAD, MGM, or DSI official warnings.",
            "Forecasting, susceptibility, and inundation depth capabilities remain NOT_AVAILABLE in FL-1.",
        ],
        data={"capabilities": [i.model_dump() for i in items]},
    )


@router.get("/geography/overview", response_model=FloodEnvelope)
def get_geography_overview() -> FloodEnvelope:
    summary = _load_json_artifact("fl1_summary.json")
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE
        if summary
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.DERIVED_TERRAIN if summary else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "phase": "FL-1",
            "official_basin_registry_count": len(OFFICIAL_TURKEY_BASINS),
        },
        limitations=[
            "Official 25-basin geometries are metadata-only; alternative HydroBASINS polygons are explicitly separated."
        ],
        data=summary
        or {
            "province_count": 0,
            "official_basin_metadata_count": len(OFFICIAL_TURKEY_BASINS),
            "pilot_area_count": len(PILOT_BASINS),
            "status": "NOT_ACQUIRED_LOCALLY",
        },
    )


@router.get("/geography/provinces", response_model=FloodEnvelope)
def list_provinces(
    limit: int = Query(default=81, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    bbox: str | None = Query(default=None),
) -> FloodEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    catalog = _load_json_artifact("provinces_index.json")
    if not catalog:
        return FloodEnvelope(
            capability_state=CapabilityState.NOT_AVAILABLE,
            output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
            data_origin=DataOrigin.METADATA_ONLY,
            generated_at=_now(),
            limitations=[
                "Province geometries have not been loaded in this environment."
            ],
            data={"total": 0, "items": []},
        )
    items: list[dict[str, Any]] = catalog.get("items", [])
    if parsed_bbox:
        items = [p for p in items if _bbox_intersects(p["bounding_box"], parsed_bbox)]
    page = items[offset : offset + limit]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={"source": catalog.get("source"), "license": catalog.get("license")},
        limitations=[
            "Non-authoritative open administrative boundaries (geoBoundaries TUR ADM1)."
        ],
        data={"total": len(items), "limit": limit, "offset": offset, "items": page},
    )


@router.get("/geography/provinces/{province_id}", response_model=FloodEnvelope)
def get_province(province_id: str) -> FloodEnvelope:
    catalog = _load_json_artifact("provinces_index.json")
    if not catalog:
        raise HTTPException(status_code=404, detail="Province registry not loaded")
    for item in catalog.get("items", []):
        if item["province_id"] == province_id or item["province_code"] == province_id:
            return FloodEnvelope(
                capability_state=CapabilityState.AVAILABLE,
                output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
                data_origin=DataOrigin.OBSERVED,
                generated_at=_now(),
                provenance={
                    "source": catalog.get("source"),
                    "license": catalog.get("license"),
                },
                data=item,
            )
    raise HTTPException(status_code=404, detail="Province not found")


@router.get("/geography/basins", response_model=FloodEnvelope)
def list_official_basins(
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    items = [b.model_dump() for b in OFFICIAL_TURKEY_BASINS]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "source": "SYGM 25-Basin Classification",
            "authority_status": AuthorityStatus.OFFICIAL_METADATA_ONLY,
        },
        limitations=[
            "Official 25-basin digital polygons are not openly downloadable; metadata registry only."
        ],
        data={
            "total": len(items),
            "limit": limit,
            "offset": offset,
            "items": items[offset : offset + limit],
        },
    )


@router.get("/geography/basins/{basin_id}", response_model=FloodEnvelope)
def get_official_basin(basin_id: str) -> FloodEnvelope:
    for b in OFFICIAL_TURKEY_BASINS:
        if b.basin_id == basin_id or b.official_basin_code == basin_id:
            return FloodEnvelope(
                capability_state=CapabilityState.AVAILABLE,
                output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
                data_origin=DataOrigin.METADATA_ONLY,
                generated_at=_now(),
                provenance={"authority_status": b.authority_status},
                data=b.model_dump(),
            )
    raise HTTPException(status_code=404, detail="Basin not found")


@router.get("/geography/subbasins", response_model=FloodEnvelope)
def list_subbasins(
    level: int = Query(default=6, ge=5, le=12),
    official_basin_code: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    catalog = _load_json_artifact(f"hydrobasins_l{level}_index.json")
    if not catalog:
        return FloodEnvelope(
            capability_state=CapabilityState.NOT_AVAILABLE,
            output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
            data_origin=DataOrigin.METADATA_ONLY,
            generated_at=_now(),
            limitations=[f"HydroBASINS level {level} not loaded in this environment."],
            data={"total": 0, "items": []},
        )
    items: list[dict[str, Any]] = catalog.get("items", [])
    if official_basin_code:
        items = [
            x
            for x in items
            if x.get("approx_official_basin_code") == official_basin_code
        ]
    if parsed_bbox:
        items = [x for x in items if _bbox_intersects(x["bounding_box"], parsed_bbox)]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={
            "source": "HydroSHEDS HydroBASINS v1c",
            "authority_status": AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE,
        },
        limitations=[
            "Approximate crosswalk to official SYGM 25 basins; includes transboundary upstream polygons."
        ],
        data={
            "total": len(items),
            "limit": limit,
            "offset": offset,
            "items": items[offset : offset + limit],
        },
    )


@router.get("/geography/catchments", response_model=FloodEnvelope)
def list_catchments(
    official_basin_code: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    return list_subbasins(
        level=8,
        official_basin_code=official_basin_code,
        bbox=bbox,
        limit=limit,
        offset=offset,
    )


@router.get("/geography/river-reaches", response_model=FloodEnvelope)
def list_river_reaches(
    min_strahler: int = Query(default=3, ge=1, le=10),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    catalog = _load_json_artifact("hydrorivers_index.json")
    if not catalog:
        return FloodEnvelope(
            capability_state=CapabilityState.NOT_AVAILABLE,
            output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
            data_origin=DataOrigin.METADATA_ONLY,
            generated_at=_now(),
            limitations=["HydroRIVERS v10 not loaded in this environment."],
            data={"total": 0, "items": []},
        )
    items = [
        r
        for r in catalog.get("items", [])
        if r.get("strahler_order", 0) >= min_strahler
    ]
    if parsed_bbox:
        items = [r for r in items if _bbox_intersects(r["bounding_box"], parsed_bbox)]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={
            "source": "HydroSHEDS HydroRIVERS v10",
            "resolution": "15 arc-second (~500 m)",
        },
        limitations=[
            "Bounded attribute summary; full national river geometry is intended for MVT vector tiles."
        ],
        data={
            "total": len(items),
            "limit": limit,
            "offset": offset,
            "items": items[offset : offset + limit],
        },
    )


@router.get("/geography/crosswalk", response_model=FloodEnvelope)
def list_crosswalk(
    province_code: str | None = Query(default=None),
    hybas_id: str | None = Query(default=None),
    exclude_slivers: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    catalog = _load_json_artifact("crosswalk_province_hybas_l6.json")
    if not catalog:
        return FloodEnvelope(
            capability_state=CapabilityState.NOT_AVAILABLE,
            output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
            data_origin=DataOrigin.METADATA_ONLY,
            generated_at=_now(),
            limitations=["Spatial crosswalk not loaded in this environment."],
            data={"total": 0, "items": []},
        )
    items: list[dict[str, Any]] = catalog.get("items", [])
    if province_code:
        items = [x for x in items if x.get("source_feature_id") == province_code]
    if hybas_id:
        items = [x for x in items if x.get("target_feature_id") == hybas_id]
    if exclude_slivers:
        items = [x for x in items if not x.get("sliver_flag")]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.DERIVED_TERRAIN,
        generated_at=_now(),
        provenance={
            "method": "EPSG:3035_EQUAL_AREA_INTERSECTION",
            "authority_status": AuthorityStatus.APPROXIMATE_CROSSWALK,
        },
        limitations=[
            "Many-to-many equal-area intersection; fractions are not artificially normalized to 100%."
        ],
        data={
            "total": len(items),
            "limit": limit,
            "offset": offset,
            "items": items[offset : offset + limit],
        },
    )


@router.get("/geography/pilot-areas", response_model=FloodEnvelope)
def list_pilot_areas() -> FloodEnvelope:
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={"phase": "FL-1", "selection_frozen_before_training": True},
        limitations=[
            "Pilot 4 (Lower Seyhan) is holdout_protected=true to prevent accidental training leakage."
        ],
        data={
            "total": len(PILOT_BASINS),
            "items": [p.model_dump() for p in PILOT_BASINS],
        },
    )


@router.get("/terrain/assets", response_model=FloodEnvelope)
def list_terrain_assets(
    pilot_id: str | None = Query(default=None),
    asset_role: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    catalog = _load_json_artifact("terrain_assets_manifest.json")
    if not catalog:
        return FloodEnvelope(
            capability_state=CapabilityState.NOT_AVAILABLE,
            output_class=OutputClass.HYDROLOGICAL_TERRAIN_INDICATOR,
            data_origin=DataOrigin.METADATA_ONLY,
            generated_at=_now(),
            limitations=["Pilot terrain assets not loaded in this environment."],
            data={"total": 0, "items": []},
        )
    items: list[dict[str, Any]] = catalog.get("assets", [])
    if pilot_id:
        items = [a for a in items if a.get("pilot_id") == pilot_id]
    if asset_role:
        items = [a for a in items if a.get("asset_role") == asset_role]
    # Sanitize: never expose absolute local filesystem paths
    sanitized = [{k: v for k, v in a.items() if k != "local_abs_path"} for a in items]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.HYDROLOGICAL_TERRAIN_INDICATOR,
        data_origin=DataOrigin.DERIVED_TERRAIN,
        generated_at=_now(),
        provenance={
            "product": "Copernicus DEM GLO-30",
            "vertical_datum": "EGM2008",
            "surface_type": "DSM",
        },
        limitations=[
            "HAND and TWI are terrain indicators, not validated flood inundation maps or probabilities."
        ],
        data={
            "total": len(sanitized),
            "limit": limit,
            "offset": offset,
            "items": sanitized[offset : offset + limit],
        },
    )


@router.get("/terrain/assets/{asset_id}", response_model=FloodEnvelope)
def get_terrain_asset(asset_id: str) -> FloodEnvelope:
    catalog = _load_json_artifact("terrain_assets_manifest.json")
    if not catalog:
        raise HTTPException(status_code=404, detail="Terrain manifest not loaded")
    for a in catalog.get("assets", []):
        if a.get("asset_id") == asset_id:
            clean = {k: v for k, v in a.items() if k != "local_abs_path"}
            return FloodEnvelope(
                capability_state=CapabilityState.AVAILABLE,
                output_class=OutputClass.HYDROLOGICAL_TERRAIN_INDICATOR,
                data_origin=DataOrigin.DERIVED_TERRAIN,
                generated_at=_now(),
                provenance={"algorithm_version": a.get("algorithm_version")},
                limitations=[
                    "Terrain indicator only; not a validated flood depth or probability."
                ],
                data=clean,
            )
    raise HTTPException(status_code=404, detail="Terrain asset not found")


@router.get("/map/layers", response_model=FloodEnvelope)
def get_map_layer_contract() -> FloodEnvelope:
    """Codex-compatible map layer contract separating source, display, and simplified geometries."""
    layers = [
        {
            "layer_id": "flood-provinces-81",
            "geometry_type": "MultiPolygon",
            "delivery_mode": "GeoJSON (overview/simplified) or MVT",
            "supported_zooms": [4, 12],
            "native_resolution": "Vector (geoBoundaries TUR ADM1)",
            "display_resolution": "Zoom-dependent simplified in EPSG:3857",
            "bounds_wgs84": [25.66, 35.81, 44.82, 42.11],
            "source_attribution": "geoBoundaries (CC BY-SA 2.0)",
            "license": "CC BY-SA 2.0",
            "capability_state": CapabilityState.AVAILABLE,
            "limitations": ["Non-authoritative open administrative geometry"],
        },
        {
            "layer_id": "flood-hydrobasins-l6",
            "geometry_type": "MultiPolygon",
            "delivery_mode": "MVT / TileJSON (national)",
            "supported_zooms": [4, 11],
            "native_resolution": "15 arc-second (~500 m)",
            "display_resolution": "Simplified display geometry (source geometry preserved separately)",
            "bounds_wgs84": [23.0, 34.0, 48.0, 44.0],
            "source_attribution": "WWF HydroSHEDS HydroBASINS v1c",
            "license": "HydroSHEDS Academic/Research Licence",
            "capability_state": CapabilityState.AVAILABLE,
            "limitations": [
                "Includes transboundary upstream catchments; approximate crosswalk to SYGM 25 basins"
            ],
        },
        {
            "layer_id": "flood-hydrorivers-v10",
            "geometry_type": "MultiLineString",
            "delivery_mode": "MVT / TileJSON (zoom-filtered by Strahler order)",
            "supported_zooms": [5, 14],
            "native_resolution": "15 arc-second (~500 m)",
            "display_resolution": "Strahler >= 4 at z5-7, >= 3 at z8-10, all at z11+",
            "bounds_wgs84": [23.0, 34.0, 48.0, 44.0],
            "source_attribution": "WWF HydroSHEDS HydroRIVERS v10",
            "license": "HydroSHEDS Academic/Research Licence",
            "capability_state": CapabilityState.AVAILABLE,
            "limitations": ["Never transmitted as a single unbounded national GeoJSON"],
        },
        {
            "layer_id": "flood-pilot-terrain-hand",
            "geometry_type": "Raster (COG)",
            "delivery_mode": "COG tile / point sample (4 pilot areas only)",
            "supported_zooms": [8, 15],
            "native_resolution": "30 m (Copernicus DEM GLO-30 DSM)",
            "display_resolution": "30 m native metric UTM -> 3857 tile",
            "bounds_wgs84": [26.38, 36.75, 35.50, 42.02],
            "source_attribution": "Copernicus DEM GLO-30 (EGM2008)",
            "license": "Copernicus DEM Licence",
            "capability_state": CapabilityState.AVAILABLE,
            "limitations": ["Terrain indicator only; not a flood inundation depth map"],
        },
    ]
    return FloodEnvelope(
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.GEOGRAPHIC_FOUNDATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={"phase": "FL-1", "codex_handoff_ready": True},
        limitations=[
            "No frontend rendering is performed in FL-1; Codex integration occurs in FL-9."
        ],
        data={"layers": layers},
    )
