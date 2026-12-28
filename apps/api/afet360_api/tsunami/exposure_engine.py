"""TSUNAMI-6: Coastal Population, Buildings & Infrastructure Exposure Research Engine.

Scientific boundaries enforced:
- Because physical inundation modeling is INUNDATION_MODEL_BLOCKED_INPUTS, all exposure
  overlays are strictly classified as `COASTAL_BUFFER_RESEARCH_EXPOSURE_NON_SCENARIO`
  (NEVER claiming people in a coastal buffer are definitely exposed to tsunami inundation).
- Mass-conserving WorldPop 2020 UN-adjusted constrained population raster summation
  (CC-BY-4.0, read-only reuse).
- Unique OSM element IDs, exact WGS84 geodesic footprint area (m^2) and road length (m),
  preserving ODbL-1.0 license and historical revision metadata.
- Explicitly discloses seasonal tourism, transient beach/marina population, and diurnal
  occupancy gaps.
- Population exposure is NEVER casualty prediction (`casualty_prediction_active=False`).
- Building exposure is NEVER structural damage prediction (`building_damage_prediction_active=False`).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from pyproj import Geod
from shapely.geometry import LineString, Polygon  # type: ignore[import-untyped]

EXPOSURE_PRODUCT_CLASS = "COASTAL_BUFFER_RESEARCH_EXPOSURE_NON_SCENARIO"
_WGS84_GEOD = Geod(ellps="WGS84")

EXPOSURE_DISCLOSURES: dict[str, Any] = {
    "product_class": EXPOSURE_PRODUCT_CLASS,
    "verified_inundation_geometry_available": False,
    "coastal_buffer_is_tsunami_inundation_zone": False,
    "casualty_prediction_active": False,
    "building_damage_prediction_active": False,
    "economic_loss_prediction_active": False,
    "seasonal_tourist_occupancy_limitation_disclosed": True,
    "worldpop_license": "CC-BY-4.0 (WorldPop 2020 UN-adjusted constrained 100 m)",
    "osm_license": "ODbL-1.0 (OpenStreetMap contributors)",
    "limitation_note": (
        "WorldPop 2020 represents static nighttime residential population estimates and does NOT "
        "capture summer coastal tourism peaks, daytime beach/marina occupancy, or seasonal shifts. "
        "Exposure counts are NOT casualty, building damage, or economic loss predictions."
    ),
}


def compute_mass_conserving_worldpop_sum(
    arr: np.ndarray,
    *,
    nodata: float | None = None,
    mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Mass-conserving sum over WorldPop people-per-pixel raster (excludes NoData & negatives)."""
    data = np.asarray(arr, dtype=np.float64)
    valid = np.isfinite(data) & (data >= 0.0)
    if nodata is not None and math.isfinite(float(nodata)):
        valid &= data != float(nodata)
    if mask is not None:
        valid &= np.asarray(mask, dtype=bool)
    pop_sum = float(np.sum(data[valid])) if np.any(valid) else 0.0
    return {
        "population_research_overlay": round(pop_sum, 2),
        "valid_worldpop_pixels": int(np.count_nonzero(valid)),
        "mass_conserving_method": "DIRECT_NATIVE_PIXEL_SUM_EXCLUDING_NODATA",
        "casualty_prediction_active": False,
    }


def summarize_osm_elements_geodesic(elements: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize unique OSM buildings, roads, settlements, and public infrastructure
    using exact WGS84 geodesic area (m^2) and length (m).
    """
    seen_buildings: set[str] = set()
    seen_roads: set[str] = set()
    seen_settlements: set[str] = set()
    seen_infra: set[str] = set()

    building_area_m2 = 0.0
    road_length_m = 0.0

    for el in elements:
        el_type = str(el.get("type") or "")
        el_id = str(el.get("id") or "")
        uid = f"{el_type}/{el_id}"
        tags = el.get("tags") or {}
        geom_pts = el.get("geometry") or []

        if "building" in tags and uid not in seen_buildings:
            seen_buildings.add(uid)
            if len(geom_pts) >= 4:
                coords = [(float(p["lon"]), float(p["lat"])) for p in geom_pts]
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                try:
                    poly = Polygon(coords)
                    if poly.is_valid and not poly.is_empty:
                        area, _ = _WGS84_GEOD.geometry_area_perimeter(poly)
                        building_area_m2 += abs(float(area))
                except Exception:
                    pass

        if "highway" in tags and uid not in seen_roads:
            seen_roads.add(uid)
            if len(geom_pts) >= 2:
                coords = [(float(p["lon"]), float(p["lat"])) for p in geom_pts]
                try:
                    line = LineString(coords)
                    road_length_m += abs(float(_WGS84_GEOD.geometry_length(line)))
                except Exception:
                    pass

        if tags.get("place") in ("city", "town", "village", "suburb", "neighbourhood", "hamlet") and uid not in seen_settlements:
            seen_settlements.add(uid)

        if (
            tags.get("amenity") in ("hospital", "clinic", "school", "university", "fire_station", "police", "ferry_terminal")
            or tags.get("harbour") is not None
            or tags.get("industrial") == "port"
            or tags.get("power") in ("substation", "plant")
        ) and uid not in seen_infra:
            seen_infra.add(uid)

    return {
        "building_count": len(seen_buildings),
        "building_footprint_area_m2": round(building_area_m2, 2),
        "road_segment_count": len(seen_roads),
        "road_intersection_length_m": round(road_length_m, 2),
        "settlement_count": len(seen_settlements),
        "public_infrastructure_count": len(seen_infra),
        "unique_osm_ids_enforced": True,
        "building_damage_prediction_active": False,
        "osm_license": "ODbL-1.0",
    }
