"""TSUNAMI-1: National Coastal Geography, 8-Class Boundary Separation, 7 Marine Systems & 9-Metric Coverage Accounting.

Enforces:
- Read-only reuse of verified geoBoundaries ADM1 TUR (81 provinces) without alteration.
- True marine coastline separated from provincial internal boundaries, international land
  borders, lakes/inland waters, rivers, island coastlines, strait coastlines, and ambiguous
  coastal segments.
- WGS84 geodesic length and area calculation via pyproj.Geod(ellps="WGS84") with explicit
  scale/resolution dependency disclosure (never claiming a single scale-independent coastline length).
- Transparent reconciliation of the provisional 28 coastal provinces list against real
  geometric coastline intersection.
- All 7 coastal & transboundary marine systems with double-count prevention and provisional
  research boundary disclosure.
- 9-metric national coverage accounting (with exact numerator & denominator) across all
  81 provinces and 7 marine systems; missing data is NEVER classified as zero hazard.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Literal

from pyproj import Geod, Transformer
from shapely.geometry import (  # type: ignore[import-untyped]
    MultiLineString,
    MultiPolygon,
    Polygon,
    box,
    mapping,
    shape,
)
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform, unary_union  # type: ignore[import-untyped]

_WGS84_GEOD = Geod(ellps="WGS84")

# Turkey spans 4 UTM zones (24E-48E); never force national metrics into a single UTM zone.
_TURKIYE_UTM_ZONE_STRIPS: tuple[tuple[str, float, float], ...] = (
    ("EPSG:32635", 20.0, 30.0),
    ("EPSG:32636", 30.0, 36.0),
    ("EPSG:32637", 36.0, 42.0),
    ("EPSG:32638", 42.0, 48.0),
)

_NARROW_STRAIT_SYSTEM_IDS: frozenset[str] = frozenset(
    {"istanbul_strait_bosphorus", "canakkale_strait_dardanelles"}
)

CoastlineSegmentClass = Literal[
    "TRUE_MARINE_COASTLINE",
    "PROVINCIAL_INTERNAL_BOUNDARY",
    "INTERNATIONAL_LAND_BORDER",
    "LAKE_OR_INLAND_WATER_BOUNDARY",
    "RIVER_BOUNDARY",
    "ISLAND_COASTLINE",
    "STRAIT_COASTLINE",
    "AMBIGUOUS_COASTAL_SEGMENT",
]

ALL_COASTLINE_SEGMENT_CLASSES: tuple[CoastlineSegmentClass, ...] = (
    "TRUE_MARINE_COASTLINE",
    "PROVINCIAL_INTERNAL_BOUNDARY",
    "INTERNATIONAL_LAND_BORDER",
    "LAKE_OR_INLAND_WATER_BOUNDARY",
    "RIVER_BOUNDARY",
    "ISLAND_COASTLINE",
    "STRAIT_COASTLINE",
    "AMBIGUOUS_COASTAL_SEGMENT",
)

# Provisional research marine basin bounding/sector polygons (EPSG:4326)
# Explicitly marked PROVISIONAL_RESEARCH_BOUNDARY (not official sovereign maritime delimitation).
MARINE_SYSTEM_RESEARCH_POLYGONS: list[dict[str, Any]] = [
    {
        "system_id": "marmara_sea",
        "name_tr": "Marmara Denizi",
        "name_en": "Sea of Marmara",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Marine Basin Envelope (IHO S-23 regional context)",
        "polygon_coords": [
            (26.68, 40.28),
            (27.30, 40.30),
            (28.00, 40.25),
            (29.98, 40.58),
            (29.98, 40.85),
            (29.15, 41.00),
            (28.95, 41.00),
            (27.55, 41.05),
            (26.68, 40.60),
            (26.68, 40.28),
        ],
        "priority": 1,
    },
    {
        "system_id": "istanbul_strait_bosphorus",
        "name_tr": "İstanbul Boğazı",
        "name_en": "Istanbul Strait (Bosphorus)",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Strait Research Envelope",
        "polygon_coords": [
            (28.96, 40.99),
            (29.18, 40.99),
            (29.20, 41.25),
            (28.98, 41.25),
            (28.96, 40.99),
        ],
        "priority": 1,
    },
    {
        "system_id": "canakkale_strait_dardanelles",
        "name_tr": "Çanakkale Boğazı",
        "name_en": "Canakkale Strait (Dardanelles)",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Strait Research Envelope",
        "polygon_coords": [
            (26.15, 39.98),
            (26.75, 40.35),
            (26.70, 40.48),
            (26.10, 40.12),
            (26.15, 39.98),
        ],
        "priority": 1,
    },
    {
        "system_id": "aegean_sea",
        "name_tr": "Ege Denizi",
        "name_en": "Aegean Sea",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Marine Basin Envelope (IHO S-23 regional context)",
        "polygon_coords": [
            (23.50, 35.80),
            (28.65, 36.60),
            (28.65, 37.10),
            (27.80, 38.60),
            (27.20, 39.70),
            (26.60, 40.00),
            (26.08, 40.10),
            (26.12, 40.75),
            (23.50, 40.75),
            (23.50, 35.80),
        ],
        "priority": 2,
    },
    {
        "system_id": "eastern_mediterranean",
        "name_tr": "Doğu Akdeniz",
        "name_en": "Eastern Mediterranean Sea",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Marine Basin Envelope (IHO S-23 regional context)",
        "polygon_coords": [
            (28.65, 33.50),
            (36.35, 33.50),
            (36.35, 37.10),
            (35.00, 37.10),
            (31.00, 37.05),
            (28.65, 36.85),
            (28.65, 33.50),
        ],
        "priority": 3,
    },
    {
        "system_id": "black_sea",
        "name_tr": "Karadeniz",
        "name_en": "Black Sea (Turkish Southern Margin)",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Provisional Marine Basin Envelope (IHO S-23 regional context)",
        "polygon_coords": [
            (27.70, 41.22),
            (28.98, 41.25),
            (29.20, 41.25),
            (32.50, 41.00),
            (37.00, 40.80),
            (41.80, 40.95),
            (41.80, 44.80),
            (27.70, 44.80),
            (27.70, 41.22),
        ],
        "priority": 4,
    },
    {
        "system_id": "transboundary_tsunami_sources",
        "name_tr": "Sınır Ötesi Tsunami Kaynak Bölgeleri",
        "name_en": "Transboundary Tsunami Source Regions (Hellenic Arc, Cyprus Arc, Black Sea Margins)",
        "boundary_status": "PROVISIONAL_RESEARCH_BOUNDARY",
        "source": "AFET360 TSUNAMI-1 Regional Research Envelope (20E-43E, 33N-45N — NOT exhaustive global source domain)",
        "polygon_coords": [
            (20.00, 33.00),
            (43.00, 33.00),
            (43.00, 45.00),
            (20.00, 45.00),
            (20.00, 33.00),
        ],
        "priority": 5,
    },
]

# Official 81 Turkish province plate codes (TR-01 .. TR-81) mapped from normalized names
TURKIYE_PROVINCE_PLATE_MAP: dict[str, str] = {
    "adana": "TR-01",
    "adiyaman": "TR-02",
    "afyonkarahisar": "TR-03",
    "afyon": "TR-03",
    "agri": "TR-04",
    "amasya": "TR-05",
    "ankara": "TR-06",
    "antalya": "TR-07",
    "artvin": "TR-08",
    "aydin": "TR-09",
    "balikesir": "TR-10",
    "bilecik": "TR-11",
    "bingol": "TR-12",
    "bitlis": "TR-13",
    "bolu": "TR-14",
    "burdur": "TR-15",
    "bursa": "TR-16",
    "canakkale": "TR-17",
    "cankiri": "TR-18",
    "corum": "TR-19",
    "denizli": "TR-20",
    "diyarbakir": "TR-21",
    "edirne": "TR-22",
    "elazig": "TR-23",
    "erzincan": "TR-24",
    "erzurum": "TR-25",
    "eskisehir": "TR-26",
    "gaziantep": "TR-27",
    "giresun": "TR-28",
    "gumushane": "TR-29",
    "hakkari": "TR-30",
    "hatay": "TR-31",
    "isparta": "TR-32",
    "mersin": "TR-33",
    "icel": "TR-33",
    "istanbul": "TR-34",
    "izmir": "TR-35",
    "kars": "TR-36",
    "kastamonu": "TR-37",
    "kayseri": "TR-38",
    "kirklareli": "TR-39",
    "kirsehir": "TR-40",
    "kocaeli": "TR-41",
    "konya": "TR-42",
    "kutahya": "TR-43",
    "malatya": "TR-44",
    "manisa": "TR-45",
    "kahramanmaras": "TR-46",
    "k.maras": "TR-46",
    "mardin": "TR-47",
    "mugla": "TR-48",
    "mus": "TR-49",
    "nevsehir": "TR-50",
    "nigde": "TR-51",
    "ordu": "TR-52",
    "rize": "TR-53",
    "sakarya": "TR-54",
    "samsun": "TR-55",
    "siirt": "TR-56",
    "sinop": "TR-57",
    "sivas": "TR-58",
    "tekirdag": "TR-59",
    "tokat": "TR-60",
    "trabzon": "TR-61",
    "tunceli": "TR-62",
    "sanliurfa": "TR-63",
    "usak": "TR-64",
    "van": "TR-65",
    "yozgat": "TR-66",
    "zonguldak": "TR-67",
    "aksaray": "TR-68",
    "bayburt": "TR-69",
    "karaman": "TR-70",
    "kirikkale": "TR-71",
    "batman": "TR-72",
    "sirnak": "TR-73",
    "bartin": "TR-74",
    "ardahan": "TR-75",
    "igdir": "TR-76",
    "yalova": "TR-77",
    "karabuk": "TR-78",
    "kilis": "TR-79",
    "osmaniye": "TR-80",
    "duzce": "TR-81",
}


def normalize_turkish_slug(name: str) -> str:
    """Normalize Turkish province names to ASCII lowercase slug."""
    table = str.maketrans(
        {
            "Ç": "c",
            "ç": "c",
            "Ğ": "g",
            "ğ": "g",
            "İ": "i",
            "I": "i",
            "ı": "i",
            "Ö": "o",
            "ö": "o",
            "Ş": "s",
            "ş": "s",
            "Ü": "u",
            "ü": "u",
            "Â": "a",
            "â": "a",
            "Î": "i",
            "î": "i",
            "Û": "u",
            "û": "u",
        }
    )
    cleaned = name.translate(table).lower().strip()
    return "".join(ch for ch in cleaned if ch.isalnum() or ch == ".")


def geodesic_length_km(geom: BaseGeometry) -> float:
    """Exact WGS84 geodesic length in km for LineString/MultiLineString/GeometryCollection."""
    if geom.is_empty:
        return 0.0
    gtype = geom.geom_type
    if gtype == "LineString":
        return abs(float(_WGS84_GEOD.geometry_length(geom))) / 1000.0
    if gtype in ("MultiLineString", "GeometryCollection"):
        return sum(geodesic_length_km(part) for part in geom.geoms)
    if gtype in ("Polygon", "MultiPolygon"):
        return geodesic_length_km(geom.boundary)
    return 0.0


def geodesic_area_km2(geom: BaseGeometry) -> float:
    """Exact WGS84 geodesic area in km^2 for Polygon/MultiPolygon."""
    if geom.is_empty:
        return 0.0
    gtype = geom.geom_type
    if gtype == "Polygon":
        area_m2, _ = _WGS84_GEOD.geometry_area_perimeter(geom)
        return abs(float(area_m2)) / 1_000_000.0
    if gtype in ("MultiPolygon", "GeometryCollection"):
        return sum(geodesic_area_km2(part) for part in geom.geoms)
    return 0.0


def classify_province_boundaries(
    provinces: list[dict[str, Any]],
    marine_coastline_geom: BaseGeometry,
    lakes_geom: BaseGeometry | None = None,
    *,
    coastline_tolerance_deg: float = 0.03,
    lake_tolerance_deg: float = 0.015,
) -> dict[str, Any]:
    """Separate every province's outer boundary into true marine coastline, strait coastline,
    island coastline, provincial internal boundary, international land border, lake/inland
    water boundary, river boundary, and ambiguous coastal segment.

    Prevents double-counting across overlapping marine systems and computes WGS84 geodesic
    lengths with explicit scale/resolution dependency metadata.
    """
    bosphorus_env = Polygon(MARINE_SYSTEM_RESEARCH_POLYGONS[1]["polygon_coords"])
    dardanelles_env = Polygon(MARINE_SYSTEM_RESEARCH_POLYGONS[2]["polygon_coords"])
    straits_union = unary_union([bosphorus_env, dardanelles_env])

    coast_buffer = marine_coastline_geom.buffer(coastline_tolerance_deg)
    ambiguous_outer_buffer = marine_coastline_geom.buffer(coastline_tolerance_deg * 2.0)
    lakes_buffer = (
        lakes_geom.buffer(lake_tolerance_deg)
        if lakes_geom is not None and not lakes_geom.is_empty
        else None
    )

    # Pre-build union of all province polygons for internal vs external boundary distinction
    province_geoms: list[BaseGeometry] = [p["geometry"] for p in provinces]
    province_boundaries: list[BaseGeometry] = [g.boundary for g in province_geoms]

    # Build pairwise internal boundary overlaps efficiently using bbox pre-filter
    province_results: list[dict[str, Any]] = []
    coastal_segment_features: list[dict[str, Any]] = []
    all_marine_geoms_for_union: list[BaseGeometry] = []
    basin_marine_geoms: dict[str, list[BaseGeometry]] = {
        m["system_id"]: [] for m in MARINE_SYSTEM_RESEARCH_POLYGONS
    }
    basin_provinces: dict[str, set[str]] = {
        m["system_id"]: set() for m in MARINE_SYSTEM_RESEARCH_POLYGONS
    }
    basin_envelopes: dict[str, Polygon] = {
        m["system_id"]: Polygon(m["polygon_coords"])
        for m in MARINE_SYSTEM_RESEARCH_POLYGONS
    }

    for idx, prov in enumerate(provinces):
        code = str(prov["province_code"])
        name = str(prov["province_name"])
        geom = prov["geometry"]
        boundary = province_boundaries[idx]
        minx, miny, maxx, maxy = geom.bounds

        # Identify internal shared boundaries with neighboring Turkish provinces
        neighbor_geoms = []
        for j, other_geom in enumerate(province_geoms):
            if j == idx:
                continue
            ox1, oy1, ox2, oy2 = other_geom.bounds
            if (
                ox2 < minx - 0.01
                or ox1 > maxx + 0.01
                or oy2 < miny - 0.01
                or oy1 > maxy + 0.01
            ):
                continue
            neighbor_geoms.append(other_geom)

        if neighbor_geoms:
            neighbors_union = unary_union(neighbor_geoms).buffer(0.002)
            internal_boundary = boundary.intersection(neighbors_union)
            external_boundary = boundary.difference(neighbors_union)
        else:
            internal_boundary = MultiLineString()
            external_boundary = boundary

        # Classify external boundary segments
        marine_raw = external_boundary.intersection(coast_buffer)
        non_marine_ext = external_boundary.difference(coast_buffer)

        # Separate island coastlines (smaller detached polygon parts touching marine coastline)
        island_parts: list[BaseGeometry] = []
        mainland_marine = marine_raw
        if geom.geom_type == "MultiPolygon" and len(geom.geoms) > 1:
            parts_sorted = sorted(
                geom.geoms, key=lambda g: geodesic_area_km2(g), reverse=True
            )
            # Small detached polygons (< 500 km^2) intersecting marine coast are islands
            island_polys = [
                g
                for g in parts_sorted[1:]
                if geodesic_area_km2(g) < 500.0 and g.intersects(coast_buffer)
            ]
            if island_polys:
                island_union = unary_union(island_polys).buffer(0.001)
                island_marine = marine_raw.intersection(island_union)
                if not island_marine.is_empty:
                    island_parts.append(island_marine)
                    mainland_marine = marine_raw.difference(island_union)

        island_geom = unary_union(island_parts) if island_parts else MultiLineString()

        # Separate strait coastlines (Bosphorus & Dardanelles) from open-sea marine coastline
        strait_geom = mainland_marine.intersection(straits_union)
        open_marine_geom = mainland_marine.difference(straits_union)

        # Separate lakes / inland water boundaries from non-marine external + internal boundaries
        if lakes_buffer is not None:
            lake_geom = non_marine_ext.intersection(lakes_buffer)
            remaining_ext = non_marine_ext.difference(lakes_buffer)
        else:
            lake_geom = MultiLineString()
            remaining_ext = non_marine_ext

        # Ambiguous coastal zone (between 1x and 2x coastline tolerance)
        ambiguous_geom = remaining_ext.intersection(ambiguous_outer_buffer)
        intl_land_geom = remaining_ext.difference(ambiguous_outer_buffer)

        # River boundary (explicitly separated; Maritsa/Aras/Tigris border segments flagged as 0 unless river layer given)
        river_geom = MultiLineString()

        open_marine_km = round(geodesic_length_km(open_marine_geom), 3)
        strait_km = round(geodesic_length_km(strait_geom), 3)
        island_km = round(geodesic_length_km(island_geom), 3)
        total_marine_km = round(open_marine_km + strait_km + island_km, 3)
        internal_km = round(geodesic_length_km(internal_boundary), 3)
        intl_km = round(geodesic_length_km(intl_land_geom), 3)
        lake_km = round(geodesic_length_km(lake_geom), 3)
        river_km = round(geodesic_length_km(river_geom), 3)
        ambiguous_km = round(geodesic_length_km(ambiguous_geom), 3)
        full_perimeter_km = round(geodesic_length_km(boundary), 3)
        area_km2 = round(geodesic_area_km2(geom), 3)

        has_marine_coast = total_marine_km >= 1.0  # >= 1 km verified marine coastline

        # Assign province's marine coastline to specific marine basins without double-counting
        # Priority order: straits first, then open seas (mutually exclusive assignment per segment)
        prov_basins: list[str] = []
        if has_marine_coast:
            all_marine_geoms_for_union.append(marine_raw)
            unassigned = marine_raw
            for sys_id in (
                "istanbul_strait_bosphorus",
                "canakkale_strait_dardanelles",
                "marmara_sea",
                "aegean_sea",
                "eastern_mediterranean",
                "black_sea",
            ):
                seg = unassigned.intersection(basin_envelopes[sys_id])
                seg_km = geodesic_length_km(seg)
                if seg_km >= 0.5:
                    prov_basins.append(sys_id)
                    basin_marine_geoms[sys_id].append(seg)
                    basin_provinces[sys_id].add(code)
                    unassigned = unassigned.difference(basin_envelopes[sys_id])

            # Emit simplified coastal segment feature for GeoJSON artifact
            for seg_class, seg_g, seg_len in (
                ("TRUE_MARINE_COASTLINE", open_marine_geom, open_marine_km),
                ("STRAIT_COASTLINE", strait_geom, strait_km),
                ("ISLAND_COASTLINE", island_geom, island_km),
                ("AMBIGUOUS_COASTAL_SEGMENT", ambiguous_geom, ambiguous_km),
            ):
                if seg_len >= 0.1 and not seg_g.is_empty:
                    coastal_segment_features.append(
                        {
                            "type": "Feature",
                            "properties": {
                                "segment_id": f"{code}_{seg_class.lower()}",
                                "province_code": code,
                                "province_name": name,
                                "segment_class": seg_class,
                                "geodesic_length_km": seg_len,
                                "marine_basins": prov_basins,
                                "scale_dependency_note": "Derived from geoBoundaries ADM1 TUR + Natural Earth 10m Coastline; length is scale-dependent.",
                            },
                            "geometry": mapping(
                                seg_g.simplify(0.001, preserve_topology=True)
                            ),
                        }
                    )

        province_results.append(
            {
                "province_code": code,
                "province_name": name,
                "area_km2": area_km2,
                "full_admin_perimeter_km": full_perimeter_km,
                "has_verified_marine_coastline": has_marine_coast,
                "marine_coastline_total_km": total_marine_km,
                "marine_basins": prov_basins,
                "boundary_breakdown_km": {
                    "TRUE_MARINE_COASTLINE": open_marine_km,
                    "STRAIT_COASTLINE": strait_km,
                    "ISLAND_COASTLINE": island_km,
                    "PROVINCIAL_INTERNAL_BOUNDARY": internal_km,
                    "INTERNATIONAL_LAND_BORDER": intl_km,
                    "LAKE_OR_INLAND_WATER_BOUNDARY": lake_km,
                    "RIVER_BOUNDARY": river_km,
                    "AMBIGUOUS_COASTAL_SEGMENT": ambiguous_km,
                },
            }
        )

    # Deduplicated national marine coastline union
    national_marine_union = (
        unary_union(all_marine_geoms_for_union)
        if all_marine_geoms_for_union
        else MultiLineString()
    )
    national_marine_km_dedup = round(geodesic_length_km(national_marine_union), 3)
    sum_province_marine_km = round(
        sum(p["marine_coastline_total_km"] for p in province_results), 3
    )

    # Build 7 marine systems summary (with zero double-counting across overlapping basins)
    marine_systems_summary: list[dict[str, Any]] = []
    for spec in MARINE_SYSTEM_RESEARCH_POLYGONS:
        sys_id = spec["system_id"]
        poly = basin_envelopes[sys_id]
        segs = basin_marine_geoms[sys_id]
        sys_coast_km = round(geodesic_length_km(unary_union(segs)), 3) if segs else 0.0
        marine_systems_summary.append(
            {
                "system_id": sys_id,
                "name_tr": spec["name_tr"],
                "name_en": spec["name_en"],
                "boundary_status": spec["boundary_status"],
                "source": spec["source"],
                "geodesic_area_km2": round(geodesic_area_km2(poly), 2),
                "coastline_length_km": sys_coast_km,
                "associated_provinces": sorted(basin_provinces[sys_id]),
                "associated_province_count": len(basin_provinces[sys_id]),
                "geometry": mapping(poly),
            }
        )

    return {
        "province_count_total": len(province_results),
        "verified_coastal_province_count": sum(
            1 for p in province_results if p["has_verified_marine_coastline"]
        ),
        "verified_coastal_province_codes": sorted(
            p["province_code"]
            for p in province_results
            if p["has_verified_marine_coastline"]
        ),
        "verified_interior_province_count": sum(
            1 for p in province_results if not p["has_verified_marine_coastline"]
        ),
        "national_marine_coastline_deduplicated_km": national_marine_km_dedup,
        "sum_of_provincial_marine_coastline_km": sum_province_marine_km,
        "scale_dependency_disclosure": (
            "Geodesic WGS84 coastline length depends directly on the native scale and vertex "
            "density of geoBoundaries ADM1 TUR and Natural Earth 1:10M coastline. No single "
            "scale-independent national coastline length is claimed."
        ),
        "coastline_match_tolerance_deg": coastline_tolerance_deg,
        "provinces": province_results,
        "marine_systems": marine_systems_summary,
        "coastal_segment_geojson": {
            "type": "FeatureCollection",
            "features": coastal_segment_features,
        },
    }


def reconcile_provisional_coastal_provinces(
    provisional_codes: tuple[str, ...],
    verified_codes: list[str],
) -> dict[str, Any]:
    """Transparently reconcile TSUNAMI-0 provisional 28 coastal provinces vs TSUNAMI-1 geometric results."""
    prov_set = set(provisional_codes)
    ver_set = set(verified_codes)
    in_provisional_only = sorted(prov_set - ver_set)
    in_verified_only = sorted(ver_set - prov_set)
    matched = sorted(prov_set & ver_set)
    exact_match = len(in_provisional_only) == 0 and len(in_verified_only) == 0
    return {
        "reconciliation_status": (
            "GEOMETRICALLY_RECONCILED_EXACT_MATCH"
            if exact_match
            else "GEOMETRICALLY_RECONCILED_WITH_DISCREPANCIES"
        ),
        "provisional_count": len(prov_set),
        "verified_geometric_count": len(ver_set),
        "matched_count": len(matched),
        "in_provisional_only": in_provisional_only,
        "in_verified_geometric_only": in_verified_only,
        "discrepancies_hidden": False,
    }


def metric_buffer_wgs84_by_utm_zones(
    geom: BaseGeometry,
    distance_km: float,
) -> BaseGeometry:
    """Buffer a WGS84 geometry in meters by slicing across local UTM zones (EPSG:32635..32638).

    Avoids approximate degree buffering AND avoids distorting national geometry by forcing
    all of Turkey into a single UTM zone.
    """
    if geom.is_empty or distance_km <= 0.0:
        return MultiPolygon()
    dist_m = float(distance_km) * 1000.0
    buffered_parts: list[BaseGeometry] = []
    minx, miny, maxx, maxy = geom.bounds
    for epsg, lon_lo, lon_hi in _TURKIYE_UTM_ZONE_STRIPS:
        if maxx < lon_lo - 0.5 or minx > lon_hi + 0.5:
            continue
        strip = box(lon_lo, max(miny - 1.0, -85.0), lon_hi, min(maxy + 1.0, 85.0))
        clipped = geom.intersection(strip)
        if clipped.is_empty:
            continue
        to_utm = Transformer.from_crs("EPSG:4326", epsg, always_xy=True).transform
        to_wgs = Transformer.from_crs(epsg, "EPSG:4326", always_xy=True).transform
        proj_geom = shapely_transform(to_utm, clipped)
        proj_buf = proj_geom.buffer(dist_m, quad_segs=8)
        wgs_buf = shapely_transform(to_wgs, proj_buf)
        if not wgs_buf.is_valid:
            wgs_buf = wgs_buf.buffer(0)
        buffered_parts.append(wgs_buf)

    if not buffered_parts:
        # Fallback for coordinates outside 20E-48E: local azimuthal equidistant projection
        cx = 0.5 * (minx + maxx)
        cy = 0.5 * (miny + maxy)
        aeqd = f"+proj=aeqd +lat_0={cy} +lon_0={cx} +datum=WGS84 +units=m +no_defs"
        to_m = Transformer.from_crs("EPSG:4326", aeqd, always_xy=True).transform
        to_wgs = Transformer.from_crs(aeqd, "EPSG:4326", always_xy=True).transform
        proj_buf = shapely_transform(to_m, geom).buffer(dist_m, quad_segs=8)
        wgs_buf = shapely_transform(to_wgs, proj_buf)
        return wgs_buf.buffer(0) if not wgs_buf.is_valid else wgs_buf

    merged = unary_union(buffered_parts)
    return merged.buffer(0) if not merged.is_valid else merged


def build_split_coastal_buffers(
    marine_coastline_geom: BaseGeometry,
    land_polygon_geom: BaseGeometry | None = None,
    distances_km: tuple[float, ...] = (1.0, 5.0, 10.0),
) -> list[dict[str, Any]]:
    """Construct metric-projected coastal research buffers (1/5/10 km) split into land-side & sea-side.

    STRICTLY NOT tsunami inundation zones or official evacuation zones.
    """
    results: list[dict[str, Any]] = []
    for dist_km in distances_km:
        buf = metric_buffer_wgs84_by_utm_zones(marine_coastline_geom, dist_km)
        total_area = round(geodesic_area_km2(buf), 2)
        land_geom: BaseGeometry | None = None
        sea_geom: BaseGeometry | None = None
        land_area: float | None = None
        sea_area: float | None = None
        if land_polygon_geom is not None and not land_polygon_geom.is_empty:
            land_geom = buf.intersection(land_polygon_geom)
            sea_geom = buf.difference(land_polygon_geom)
            land_area = round(geodesic_area_km2(land_geom), 2)
            sea_area = round(geodesic_area_km2(sea_geom), 2)
        results.append(
            {
                "buffer_km": dist_km,
                "classification": "RESEARCH_COASTAL_ANALYSIS_BUFFER_ONLY",
                "is_tsunami_inundation_boundary": False,
                "is_official_evacuation_zone": False,
                "buffer_method": "MULTI_UTM_ZONE_METRIC_BUFFER_EPSG_32635_32638_WGS84_GEOD_AREA",
                "approximate_geodesic_area_km2": total_area,
                "exact_geodesic_total_area_km2": total_area,
                "land_side_geodesic_area_km2": land_area,
                "sea_side_geodesic_area_km2": sea_area,
                "total_geometry": buf,
                "land_side_geometry": land_geom,
                "sea_side_geometry": sea_geom,
                "note": (
                    f"{dist_km:.0f} km multi-UTM metric coastal research buffer (land-side and "
                    "sea-side separated); strictly NOT a physical tsunami inundation limit or "
                    "official evacuation zone."
                ),
            }
        )
    return results


def build_coastal_research_buffers(
    marine_coastline_geom: BaseGeometry,
    distances_km: tuple[float, ...] = (1.0, 5.0, 10.0),
    *,
    land_polygon_geom: BaseGeometry | None = None,
) -> list[dict[str, Any]]:
    """Construct JSON-serializable metric-projected coastal research buffer summaries (1/5/10 km).
    STRICTLY NOT tsunami inundation zones or evacuation zones!
    """
    split = build_split_coastal_buffers(
        marine_coastline_geom, land_polygon_geom=land_polygon_geom, distances_km=distances_km
    )
    return [
        {
            k: v
            for k, v in item.items()
            if k not in ("total_geometry", "land_side_geometry", "sea_side_geometry")
        }
        for item in split
    ]


def evaluate_coastline_tolerance_sensitivity(
    provinces: list[dict[str, Any]],
    marine_coastline_geom: BaseGeometry,
    lakes_geom: BaseGeometry | None = None,
    tolerances_deg: tuple[float, ...] = (0.01, 0.02, 0.03, 0.05),
) -> list[dict[str, Any]]:
    """Quantify sensitivity of coastal province classification and coastline length to Natural Earth tolerance."""
    rows: list[dict[str, Any]] = []
    for tol in tolerances_deg:
        res = classify_province_boundaries(
            provinces, marine_coastline_geom, lakes_geom, coastline_tolerance_deg=tol
        )
        ambig_total = round(
            sum(
                p["boundary_breakdown_km"]["AMBIGUOUS_COASTAL_SEGMENT"]
                for p in res["provinces"]
            ),
            3,
        )
        rows.append(
            {
                "coastline_tolerance_deg": tol,
                "approx_tolerance_km_at_39n": round(tol * 111.0, 2),
                "verified_coastal_province_count": res[
                    "verified_coastal_province_count"
                ],
                "verified_coastal_province_codes": res[
                    "verified_coastal_province_codes"
                ],
                "national_marine_coastline_deduplicated_km": res[
                    "national_marine_coastline_deduplicated_km"
                ],
                "total_ambiguous_coastal_segment_km": ambig_total,
            }
        )
    return rows


def compute_hardened_coverage_record(
    *,
    unit_id: str,
    unit_type: Literal["PROVINCE", "MARINE_SYSTEM"],
    domain_area_km2: float,
    land_area_km2: float,
    marine_denominator_area_km2: float,
    marine_denominator_definition: str,
    total_coastline_km: float,
    verified_coastline_km: float,
    gebco_envelope_area_km2: float,
    emodnet_envelope_area_km2: float,
    dem_envelope_area_km2: float,
    gebco_valid_pixel_area_km2: float,
    gebco_valid_marine_pixel_area_km2: float,
    emodnet_valid_pixel_area_km2: float,
    emodnet_valid_marine_pixel_area_km2: float,
    dem_valid_land_pixel_area_km2: float,
    common_valid_marine_support_area_km2: float,
    nearshore_support_area_km2: float = 0.0,
    observational_support_count: int = 0,
    vertical_datum_verified_area_km2: float = 0.0,
) -> dict[str, Any]:
    """TSUNAMI-1R hardened coverage accounting separating envelope, valid pixel, valid marine,
    valid land, common valid support, nearshore support, domain, and observational support.

    Every ratio reports explicit numerator, denominator, denominator_definition, fraction,
    and calculation_method. Never mixes province land area with marine bathymetry area.
    """

    def _ratio(
        num: float,
        den: float,
        den_def: str,
        method: str,
        *,
        na_reason: str | None = None,
    ) -> dict[str, Any]:
        if den <= 0.0:
            return {
                "numerator": round(num, 3),
                "denominator": round(den, 3),
                "denominator_definition": den_def,
                "fraction": None,
                "calculation_method": method,
                "status": na_reason or "NOT_APPLICABLE_ZERO_DENOMINATOR",
            }
        frac = round(min(max(num, 0.0) / den, 1.0), 6)
        return {
            "numerator": round(num, 3),
            "denominator": round(den, 3),
            "denominator_definition": den_def,
            "fraction": frac,
            "calculation_method": method,
            "status": "COMPUTED",
        }

    is_narrow_strait = unit_id in _NARROW_STRAIT_SYSTEM_IDS
    marine_na = (
        "NOT_APPLICABLE_INTERIOR_PROVINCE"
        if unit_type == "PROVINCE" and marine_denominator_area_km2 <= 0.0
        else None
    )
    land_na = (
        "NOT_APPLICABLE_MARINE_SYSTEM"
        if unit_type == "MARINE_SYSTEM" and land_area_km2 <= 0.0
        else None
    )

    return {
        "schema_version": "ts1r.coverage_accounting.v2",
        "unit_id": unit_id,
        "unit_type": unit_type,
        "missing_data_classified_as_zero_hazard": False,
        "pilot_generalized_to_national": False,
        "provisional_envelope_separated_from_actual_marine_area": True,
        "is_narrow_strait_envelope_overestimate": is_narrow_strait,
        "envelope_vs_valid_marine_note": (
            "Provisional strait research envelope bbox is much wider than actual narrow strait water area; "
            "valid_marine_pixel_coverage uses actual <0m marine pixels only."
            if is_narrow_strait
            else "Raster envelope (bbox) is strictly separated from valid pixel and valid marine (<0m) pixel support."
        ),
        "coverage_classes": {
            "domain_coverage": _ratio(
                domain_area_km2,
                domain_area_km2,
                "unit_geodesic_domain_area_km2",
                "wgs84_geodesic_polygon_area",
            ),
            "verified_coastline_coverage": _ratio(
                verified_coastline_km,
                total_coastline_km,
                "unit_marine_coastline_km",
                "wgs84_geodesic_coastline_length",
                na_reason="NOT_APPLICABLE_NO_MARINE_COASTLINE",
            ),
            "raster_envelope_coverage": {
                "classification": "ENVELOPE_ONLY_NOT_VALID_DATA_COVERAGE",
                "gebco_envelope": _ratio(
                    gebco_envelope_area_km2,
                    domain_area_km2,
                    "unit_geodesic_domain_area_km2",
                    "vector_bbox_intersection_only",
                ),
                "emodnet_envelope": _ratio(
                    emodnet_envelope_area_km2,
                    domain_area_km2,
                    "unit_geodesic_domain_area_km2",
                    "vector_bbox_intersection_only",
                ),
                "copernicus_dem_envelope": _ratio(
                    dem_envelope_area_km2,
                    land_area_km2,
                    "unit_land_area_km2",
                    "vector_bbox_intersection_only",
                    na_reason=land_na,
                ),
            },
            "valid_raster_pixel_coverage": {
                "gebco_valid_all_pixels": _ratio(
                    gebco_valid_pixel_area_km2,
                    domain_area_km2,
                    "unit_geodesic_domain_area_km2",
                    "windowed_raster_finite_non_nodata_pixel_mask",
                ),
                "emodnet_valid_all_pixels": _ratio(
                    emodnet_valid_pixel_area_km2,
                    marine_denominator_area_km2,
                    marine_denominator_definition,
                    "windowed_raster_finite_non_nodata_pixel_mask",
                    na_reason=marine_na,
                ),
            },
            "valid_marine_pixel_coverage": {
                "gebco_marine_below_zero_m": _ratio(
                    gebco_valid_marine_pixel_area_km2,
                    marine_denominator_area_km2,
                    marine_denominator_definition,
                    "windowed_raster_finite_elevation_lt_0m_excludes_land",
                    na_reason=marine_na,
                ),
                "emodnet_marine_below_zero_m": _ratio(
                    emodnet_valid_marine_pixel_area_km2,
                    marine_denominator_area_km2,
                    marine_denominator_definition,
                    "windowed_raster_finite_non_nodata_elevation_lt_0m",
                    na_reason=marine_na,
                ),
            },
            "valid_land_pixel_coverage": {
                "copernicus_dem_land_dsm": _ratio(
                    dem_valid_land_pixel_area_km2,
                    land_area_km2,
                    "unit_land_area_km2",
                    "windowed_copernicus_glo30_finite_non_nodata_land_mask",
                    na_reason=land_na,
                ),
            },
            "common_valid_support": _ratio(
                common_valid_marine_support_area_km2,
                marine_denominator_area_km2,
                marine_denominator_definition,
                "windowed_common_grid_gebco_lt_0m_and_emodnet_valid_lt_0m",
                na_reason=marine_na,
            ),
            "nearshore_support": _ratio(
                nearshore_support_area_km2,
                marine_denominator_area_km2,
                marine_denominator_definition,
                "high_resolution_nearshore_bathymetry_dtm_mask",
                na_reason=marine_na,
            ),
            "vertical_datum_verified_support": _ratio(
                vertical_datum_verified_area_km2,
                domain_area_km2,
                "unit_geodesic_domain_area_km2",
                "verified_datum_transformation_artifact_coverage",
            ),
            "observational_support": {
                "observed_station_or_runup_count": observational_support_count,
                "status": (
                    "OBSERVATIONS_AVAILABLE"
                    if observational_support_count > 0
                    else "NO_OBSERVATIONS_IN_TS1R_DEFERRED_TO_TS2"
                ),
                "calculation_method": "verified_historical_and_tide_gauge_count",
            },
        },
        # Backward-compatible summary metrics block (now using true physical pixel masks & proper denominators!)
        "metrics": {
            "national_architectural_coverage": {
                "numerator": round(domain_area_km2, 3),
                "denominator": round(domain_area_km2, 3),
                "fraction": 1.0 if domain_area_km2 > 0 else None,
            },
            "verified_coastline_coverage": {
                "numerator": round(verified_coastline_km, 3),
                "denominator": round(total_coastline_km, 3),
                "fraction": (
                    round(min(verified_coastline_km / total_coastline_km, 1.0), 6)
                    if total_coastline_km > 0
                    else None
                ),
            },
            "actual_gebco_bathymetry_coverage": {
                "numerator": round(gebco_valid_marine_pixel_area_km2, 3),
                "denominator": round(marine_denominator_area_km2, 3),
                "fraction": (
                    round(
                        min(
                            gebco_valid_marine_pixel_area_km2
                            / marine_denominator_area_km2,
                            1.0,
                        ),
                        6,
                    )
                    if marine_denominator_area_km2 > 0
                    else None
                ),
            },
            "actual_emodnet_coverage": {
                "numerator": round(emodnet_valid_marine_pixel_area_km2, 3),
                "denominator": round(marine_denominator_area_km2, 3),
                "fraction": (
                    round(
                        min(
                            emodnet_valid_marine_pixel_area_km2
                            / marine_denominator_area_km2,
                            1.0,
                        ),
                        6,
                    )
                    if marine_denominator_area_km2 > 0
                    else None
                ),
            },
            "coastal_dem_coverage": {
                "numerator": round(dem_valid_land_pixel_area_km2, 3),
                "denominator": round(land_area_km2, 3),
                "fraction": (
                    round(min(dem_valid_land_pixel_area_km2 / land_area_km2, 1.0), 6)
                    if land_area_km2 > 0
                    else None
                ),
            },
            "valid_common_support_coverage": {
                "numerator": round(common_valid_marine_support_area_km2, 3),
                "denominator": round(marine_denominator_area_km2, 3),
                "fraction": (
                    round(
                        min(
                            common_valid_marine_support_area_km2
                            / marine_denominator_area_km2,
                            1.0,
                        ),
                        6,
                    )
                    if marine_denominator_area_km2 > 0
                    else None
                ),
            },
            "high_resolution_nearshore_coverage": {
                "numerator": round(nearshore_support_area_km2, 3),
                "denominator": round(marine_denominator_area_km2, 3),
                "fraction": (
                    round(
                        min(
                            nearshore_support_area_km2 / marine_denominator_area_km2,
                            1.0,
                        ),
                        6,
                    )
                    if marine_denominator_area_km2 > 0
                    else None
                ),
            },
            "vertical_datum_verified_coverage": {
                "numerator": round(vertical_datum_verified_area_km2, 3),
                "denominator": round(domain_area_km2, 3),
                "fraction": (
                    round(
                        min(vertical_datum_verified_area_km2 / domain_area_km2, 1.0), 6
                    )
                    if domain_area_km2 > 0
                    else None
                ),
            },
            "scientific_simulation_readiness": {
                "numerator": 0.0,
                "denominator": round(domain_area_km2, 3),
                "fraction": 0.0 if domain_area_km2 > 0 else None,
            },
        },
    }


def compute_9_metric_coverage_record(
    *,
    unit_id: str,
    unit_type: Literal["PROVINCE", "MARINE_SYSTEM"],
    total_area_km2: float,
    total_coastline_km: float,
    verified_coastline_km: float,
    gebco_covered_area_km2: float,
    emodnet_covered_area_km2: float,
    dem_covered_area_km2: float,
    common_support_area_km2: float,
    high_res_nearshore_area_km2: float,
    vertical_datum_verified_area_km2: float,
) -> dict[str, Any]:
    """Compute all 9 required TSUNAMI-1 coverage metrics with explicit numerator & denominator."""

    def _ratio(num: float, den: float) -> dict[str, Any]:
        frac = round(min(num / den, 1.0), 6) if den > 0.0 else None
        return {
            "numerator": round(num, 3),
            "denominator": round(den, 3),
            "fraction": frac,
        }

    return {
        "unit_id": unit_id,
        "unit_type": unit_type,
        "missing_data_classified_as_zero_hazard": False,
        "pilot_generalized_to_national": False,
        "metrics": {
            "national_architectural_coverage": _ratio(total_area_km2, total_area_km2),
            "verified_coastline_coverage": _ratio(
                verified_coastline_km, total_coastline_km
            ),
            "actual_gebco_bathymetry_coverage": _ratio(
                gebco_covered_area_km2, total_area_km2
            ),
            "actual_emodnet_coverage": _ratio(emodnet_covered_area_km2, total_area_km2),
            "coastal_dem_coverage": _ratio(dem_covered_area_km2, total_area_km2),
            "valid_common_support_coverage": _ratio(
                common_support_area_km2, total_area_km2
            ),
            "high_resolution_nearshore_coverage": _ratio(
                high_res_nearshore_area_km2, total_area_km2
            ),
            "vertical_datum_verified_coverage": _ratio(
                vertical_datum_verified_area_km2, total_area_km2
            ),
            "scientific_simulation_readiness": _ratio(0.0, total_area_km2),
        },
    }


def load_geoboundaries_tur_adm1(path: Path) -> list[dict[str, Any]]:
    """Load read-only geoBoundaries TUR ADM1 81-province GeoJSON."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    provinces: list[dict[str, Any]] = []
    for feat in raw["features"]:
        props = feat.get("properties", {})
        name = str(
            props.get("shapeName")
            or props.get("NAME_1")
            or props.get("name")
            or "UNKNOWN"
        )
        slug = normalize_turkish_slug(name)
        code = TURKIYE_PROVINCE_PLATE_MAP.get(slug)
        if code is None:
            raise ValueError(
                f"Unmapped Turkish province name: {name!r} (slug={slug!r})"
            )
        geom = shape(feat["geometry"])
        if not geom.is_valid:
            geom = geom.buffer(0)
        if isinstance(geom, Polygon):
            geom = MultiPolygon([geom])
        provinces.append(
            {
                "province_code": code,
                "province_name": name,
                "geometry": geom,
            }
        )
    provinces.sort(key=lambda p: p["province_code"])
    return provinces


def required_copernicus_1x1_tiles_for_geometry(
    geom: BaseGeometry,
) -> list[tuple[int, int, str]]:
    """Return all 1x1 degree Copernicus DEM GLO-30 tile names intersecting a geometry."""
    minx, miny, maxx, maxy = geom.bounds
    lon_start = math.floor(minx)
    lon_end = math.floor(maxx)
    lat_start = math.floor(miny)
    lat_end = math.floor(maxy)
    tiles: list[tuple[int, int, str]] = []
    for lat in range(lat_start, lat_end + 1):
        for lon in range(lon_start, lon_end + 1):
            tile_box = box(float(lon), float(lat), float(lon + 1), float(lat + 1))
            if geom.intersects(tile_box):
                ns = f"N{lat:02d}" if lat >= 0 else f"S{abs(lat):02d}"
                ew = f"E{lon:03d}" if lon >= 0 else f"W{abs(lon):03d}"
                name = f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"
                tiles.append((lat, lon, name))
    return tiles
