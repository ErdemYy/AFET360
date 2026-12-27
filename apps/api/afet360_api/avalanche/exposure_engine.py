"""AVALANCHE-7: Spatial Exposure & Potential Impact Research Engine (`EXPOSURE_RESEARCH_OVERLAY_ONLY`).

Strictly enforces:
- Separation of 7 distinct scientific products:
  1. POTENTIAL_RELEASE_AREA (PRA — AV-4R)
  2. POTENTIAL_RUNOUT_SCENARIO (AV-6R V2 uncalibrated geometric reach)
  3. SPATIAL_EXPOSURE_OVERLAY (AV-7 active product — `EXPOSURE_RESEARCH_OVERLAY_ONLY`)
  4. PHYSICAL_VULNERABILITY (NOT_COMPUTED)
  5. POTENTIAL_RISK (NOT_COMPUTED)
  6. REALIZED_DISASTER_IMPACT (ONLY from documented historical evidence in AV-2R)
  7. OFFICIAL_EVACUATION_ZONE (PROHIBITED — `official_evacuation_zone=false`)
- Zero casualty, injury, building destruction, or economic loss prediction.
- OSM double-counting protection:
  * Excludes `building:part` from building counts.
  * Deduplicates multipolygon relation member ways.
  * Strictly separates `BUILDING_FOOTPRINT_POLYGON` from `BUILDING_POINT_NODE`.
  * Strictly separates `SETTLEMENT_POINT_REFERENCE`, `SETTLEMENT_LANDUSE_POLYGON`,
    `ADMIN_BOUNDARY_RELATION`, and `POPULATION_RASTER_PRODUCT`.
  * Separates underground `TUNNEL` road segments from surface roads (`road_intersection_equals_road_closure=false`).
  * Scenario-level deduplication via dissolved `unary_union` (each asset counted at most once per scenario;
    never summed across scenarios).
- Exact WGS84 geodesic area (`compute_geodesic_area_m2`) and geodesic line length (`compute_geodesic_length_m`),
  STRtree spatial indexing, invalid geometry quarantine, and fail-closed missing coverage accounting.
- Mass-conserving WorldPop cell-area fractional population overlay tagged strictly as
  `ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE` (or `POPULATION_EXPOSURE_NOT_AVAILABLE`).
- Historical AV-2R overlay tagged strictly as `RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY`.
"""

from __future__ import annotations

from hashlib import sha256
import math
from typing import Any, Literal, Sequence

from pyproj import Geod
from pydantic import BaseModel, ConfigDict
from shapely.geometry import (  # type: ignore[import-untyped]
    LineString,
    MultiPolygon,
    Point,
    Polygon,
)
from shapely.strtree import STRtree  # type: ignore[import-untyped]

from .runout_engine import compute_geodesic_area_m2

AV7_METHOD_VERSION: str = "av7.exposure_research.v1"
GEOD = Geod(ellps="WGS84")

ExposureProductType = Literal[
    "POTENTIAL_RELEASE_AREA",
    "POTENTIAL_RUNOUT_SCENARIO",
    "SPATIAL_EXPOSURE_OVERLAY",
    "PHYSICAL_VULNERABILITY",
    "POTENTIAL_RISK",
    "REALIZED_DISASTER_IMPACT",
    "OFFICIAL_EVACUATION_ZONE",
]

ExposureCoverageStatus = Literal[
    "COMPLETE_SUPPORT_RESEARCH_EXPOSURE",
    "BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE",
    "INSUFFICIENT_TERRAIN_SUPPORT",
    "INSUFFICIENT_INFRASTRUCTURE_INVENTORY",
]

IMMUTABLE_AV7_STATUS: dict[str, Any] = {
    "active_product_mode": "EXPOSURE_RESEARCH_OVERLAY_ONLY",
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "official_avalanche_hazard_zone": False,
    "validated_runout_prediction": False,
    "official_evacuation_zone": False,
    "casualty_prediction_active": False,
    "building_damage_prediction_active": False,
    "economic_loss_prediction_active": False,
    "attribution_claim": False,
}


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Av7LiteratureReference(_StrictModel):
    ref_id: str
    authors: str
    year: int
    title: str
    journal_or_publisher: str
    doi: str
    scope_in_av7: str


AV7_LITERATURE_REGISTRY: tuple[Av7LiteratureReference, ...] = (
    Av7LiteratureReference(
        ref_id="fuchs_2015_nhess",
        authors="Fuchs, S., Keiler, M., & Zischg, A.",
        year=2015,
        title="A spatiotemporal multi-hazard exposure assessment based on property data",
        journal_or_publisher="Natural Hazards and Earth System Sciences, 15, 2127–2142",
        doi="10.5194/nhess-15-2127-2015",
        scope_in_av7="Strict separation of spatial exposure (object-level overlay) from physical vulnerability and monetary risk.",
    ),
    Av7LiteratureReference(
        ref_id="cappabianca_2008_crst",
        authors="Cappabianca, F., Barbolini, M., & Natale, L.",
        year=2008,
        title="Snow avalanche risk assessment and mapping: a new method based on a combination of statistical analysis, avalanche dynamics simulation and empirically-based vulnerability relations integrated in a GIS platform",
        journal_or_publisher="Cold Regions Science and Technology, 54(3), 193–205",
        doi="10.1016/j.coldregions.2008.06.005",
        scope_in_av7="Demonstrates that physical vulnerability and fatality estimation require dynamic impact pressure (kPa) and empirical fragility curves—prohibiting damage/casualty claims from geometric overlay alone.",
    ),
    Av7LiteratureReference(
        ref_id="papathoma_kohle_2017_esr",
        authors="Papathoma-Köhle, M., Gems, B., Sturm, M., & Fuchs, S.",
        year=2017,
        title="Matrices, curves and indicators: A review of approaches to assess physical vulnerability to debris flows",
        journal_or_publisher="Earth-Science Reviews, 171, 272–288",
        doi="10.1016/j.earscirev.2017.06.007",
        scope_in_av7="Methodological separation between exposure inventory, structural vulnerability curves, and risk.",
    ),
    Av7LiteratureReference(
        ref_id="herfort_2023_scidata",
        authors="Herfort, B., Lautenbach, S., Porto de Albuquerque, J., Anderson, J., & Zipf, A.",
        year=2023,
        title="A spatio-temporal analysis investigating completeness and inequalities of global urban building data in OpenStreetMap",
        journal_or_publisher="Nature Communications, 14, 3985",
        doi="10.1038/s41467-023-39698-6",
        scope_in_av7="Documents rural/mountain OpenStreetMap building completeness inequalities, motivating explicit OSM completeness limitations in Turkiye alpine pilots.",
    ),
    Av7LiteratureReference(
        ref_id="bondarenko_2020_worldpop",
        authors="Bondarenko, M., Kerr, D., Sorichetta, A., & Tatem, A. J.",
        year=2020,
        title="Census/projection-disaggregated gridded population datasets, adjusted to match the corresponding UNPD 2020 estimates, for 183 countries in 2020 using Built-Settlement Growth Model (BSGM) outputs",
        journal_or_publisher="WorldPop, University of Southampton",
        doi="10.5258/SOTON/WP00685",
        scope_in_av7="WorldPop 2020 100 m constrained UN-adjusted gridded resident population count product (`CC-BY-4.0`); resident estimate only, NOT real-time occupancy.",
    ),
    Av7LiteratureReference(
        ref_id="undrr_2017_terminology",
        authors="UNDRR (formerly UNISDR)",
        year=2017,
        title="Report of the open-ended intergovernmental expert working group on indicators and terminology relating to disaster risk reduction",
        journal_or_publisher="United Nations General Assembly A/71/644",
        doi="10.18356/9789210051668",
        scope_in_av7="Canonical international definitions separating Hazard, Exposure, Vulnerability, Risk, and Disaster Impact.",
    ),
)


class ExposureSourceSpec(_StrictModel):
    source_id: str
    provider: str
    product_name: str
    license: str
    attribution_required: bool
    share_alike_or_derived_db_obligation: str
    redistribution_permission: Literal[
        "OPEN_WITH_ATTRIBUTION",
        "OPEN_WITH_ODBL_SHARE_ALIKE",
        "INTERNAL_RESEARCH_ONLY",
        "BLOCKED_PERMISSION_OR_SENSITIVITY",
    ]
    acquisition_status: Literal[
        "ACQUIRED_PILOT_BOUNDED",
        "REUSED_LOCAL_READ_ONLY",
        "NOT_ACQUIRED_ALTERNATIVE_SELECTED",
        "BLOCKED_PERMISSION_OR_SENSITIVITY",
    ]
    scope_note: str


AV7_SOURCE_FEASIBILITY_REGISTRY: tuple[ExposureSourceSpec, ...] = (
    ExposureSourceSpec(
        source_id="osm_overpass_pilot_extracts",
        provider="OpenStreetMap Contributors via Overpass API",
        product_name="Pilot-bounded OSM Buildings, Settlements, Transport & Public Infrastructure",
        license="ODbL-1.0 (Open Database License 1.0)",
        attribution_required=True,
        share_alike_or_derived_db_obligation="ODbL 1.0 requires attribution ('© OpenStreetMap contributors') and Share-Alike if a publicly redistributed Derivative Database is published; open access != unrestricted redistribution.",
        redistribution_permission="OPEN_WITH_ODBL_SHARE_ALIKE",
        acquisition_status="ACQUIRED_PILOT_BOUNDED",
        scope_note="Bounded strictly to 6 AV-6R pilot bboxes (+0.01 deg margin); avoids downloading full Turkiye Geofabrik PBF.",
    ),
    ExposureSourceSpec(
        source_id="geofabrik_turkiye_pbf",
        provider="Geofabrik GmbH / OpenStreetMap",
        product_name="turkey-latest.osm.pbf (Full National OSM Archive)",
        license="ODbL-1.0",
        attribution_required=True,
        share_alike_or_derived_db_obligation="ODbL 1.0 Share-Alike.",
        redistribution_permission="OPEN_WITH_ODBL_SHARE_ALIKE",
        acquisition_status="NOT_ACQUIRED_ALTERNATIVE_SELECTED",
        scope_note="Full Turkiye PBF (~600+ MiB) exceeds AV-7 150 MiB budget and is unnecessary for 6 pilot overlays.",
    ),
    ExposureSourceSpec(
        source_id="worldpop_tur_2020_constrained_100m",
        provider="WorldPop (University of Southampton)",
        product_name="tur_ppp_2020_UNadj_constrained.tif (100m UN-adjusted 2020 Constrained Population Count)",
        license="CC-BY-4.0",
        attribution_required=True,
        share_alike_or_derived_db_obligation="CC-BY-4.0 attribution required; non-share-alike.",
        redistribution_permission="OPEN_WITH_ATTRIBUTION",
        acquisition_status="ACQUIRED_PILOT_BOUNDED",
        scope_note="19.56 MiB national 100 m GeoTIFF (persons per cell count, reference year 2020); cropped/evaluated on 6 pilots.",
    ),
    ExposureSourceSpec(
        source_id="jrc_ghsl_pop_built",
        provider="European Commission JRC (GHSL)",
        product_name="GHS-POP / GHS-BUILT-S R2023A (100m)",
        license="CC-BY-4.0",
        attribution_required=True,
        share_alike_or_derived_db_obligation="CC-BY-4.0 attribution required.",
        redistribution_permission="OPEN_WITH_ATTRIBUTION",
        acquisition_status="NOT_ACQUIRED_ALTERNATIVE_SELECTED",
        scope_note="Feasible open source; WorldPop 2020 100m constrained selected as primary within 150 MiB budget.",
    ),
    ExposureSourceSpec(
        source_id="geoboundaries_tur_adm1",
        provider="geoBoundaries (William & Mary geoLab)",
        product_name="geoBoundaries-TUR-ADM1.geojson (81 Provinces)",
        license="CC-BY-4.0",
        attribution_required=True,
        share_alike_or_derived_db_obligation="CC-BY-4.0 attribution required.",
        redistribution_permission="OPEN_WITH_ATTRIBUTION",
        acquisition_status="REUSED_LOCAL_READ_ONLY",
        scope_note="Reused read-only from local FL-1 archive (0 B external transfer).",
    ),
    ExposureSourceSpec(
        source_id="esa_worldcover_2021_10m",
        provider="ESA WorldCover Consortium",
        product_name="ESA WorldCover 2021 v200 (10m Land Cover, Built-up Class 50)",
        license="CC-BY-4.0",
        attribution_required=True,
        share_alike_or_derived_db_obligation="CC-BY-4.0 attribution required.",
        redistribution_permission="OPEN_WITH_ATTRIBUTION",
        acquisition_status="REUSED_LOCAL_READ_ONLY",
        scope_note="Reused read-only from AV-1R local archive (0 B external transfer).",
    ),
    ExposureSourceSpec(
        source_id="turkiye_nonpublic_critical_infra",
        provider="National Energy / Security / Restricted Public Operators (TEIAS, BOTAS, etc.)",
        product_name="Non-public or Security-Restricted Critical Infrastructure Registries",
        license="RESTRICTED_NOT_PUBLIC",
        attribution_required=True,
        share_alike_or_derived_db_obligation="Restricted; non-public acquisition prohibited.",
        redistribution_permission="BLOCKED_PERMISSION_OR_SENSITIVITY",
        acquisition_status="BLOCKED_PERMISSION_OR_SENSITIVITY",
        scope_note="Sensitive non-public facility data is strictly excluded from AV-7.",
    ),
)


class CrossHazardExposureHandoffSpec(_StrictModel):
    target_module: Literal["landslide", "flood", "earthquake", "meteorology", "wildfire"]
    shared_asset_id_scheme: str
    compatible_geometry_types: tuple[str, ...]
    planned_national_exposure_registry_alignment: str
    runtime_modification_to_target_module: Literal[False] = False


AV7_CROSS_HAZARD_HANDOFFS: tuple[CrossHazardExposureHandoffSpec, ...] = (
    CrossHazardExposureHandoffSpec(
        target_module="landslide",
        shared_asset_id_scheme="nat_exp_osm_{osm_type}_{osm_id}",
        compatible_geometry_types=("Polygon", "MultiPolygon", "LineString", "Point"),
        planned_national_exposure_registry_alignment="Shared mountain road/building/settlement exposure table keyed by deterministic OSM element ID + source_revision.",
    ),
    CrossHazardExposureHandoffSpec(
        target_module="flood",
        shared_asset_id_scheme="nat_exp_osm_{osm_type}_{osm_id}",
        compatible_geometry_types=("Polygon", "MultiPolygon", "LineString", "Point"),
        planned_national_exposure_registry_alignment="Shared valley-floor building footprint, bridge, and WorldPop 100m resident population overlay contract.",
    ),
    CrossHazardExposureHandoffSpec(
        target_module="earthquake",
        shared_asset_id_scheme="nat_exp_osm_{osm_type}_{osm_id}",
        compatible_geometry_types=("Polygon", "MultiPolygon", "LineString", "Point"),
        planned_national_exposure_registry_alignment="Building footprint inventory compatible with future structural taxonomy extension (zero structural resistance fabricated in AV-7).",
    ),
    CrossHazardExposureHandoffSpec(
        target_module="meteorology",
        shared_asset_id_scheme="nat_exp_osm_{osm_type}_{osm_id}",
        compatible_geometry_types=("LineString", "Point", "Polygon"),
        planned_national_exposure_registry_alignment="Mountain passes, power transmission lines, and highland settlements linked to MET-7 winter hazard zones.",
    ),
    CrossHazardExposureHandoffSpec(
        target_module="wildfire",
        shared_asset_id_scheme="nat_exp_osm_{osm_type}_{osm_id}",
        compatible_geometry_types=("Polygon", "MultiPolygon", "LineString", "Point"),
        planned_national_exposure_registry_alignment="Wildland-urban interface (WUI) building footprints, settlements, and power lines sharing deterministic ODbL provenance.",
    ),
)


def compute_geodesic_length_m(geom: Any) -> float:
    """Exact WGS84 ellipsoidal geodesic length in meters for LineString / MultiLineString / GeometryCollection."""
    if geom is None or geom.is_empty:
        return 0.0
    gtype = geom.geom_type
    if gtype == "LineString":
        coords = list(geom.coords)
        if len(coords) < 2:
            return 0.0
        lons = [c[0] for c in coords]
        lats = [c[1] for c in coords]
        return abs(float(GEOD.line_length(lons, lats)))
    if gtype in ("MultiLineString", "GeometryCollection"):
        return sum(compute_geodesic_length_m(part) for part in geom.geoms)
    return 0.0


def deterministic_osm_asset_id(element_type: str, osm_id: int) -> str:
    """Deterministic cross-hazard compatible asset identifier."""
    return f"nat_exp_osm_{element_type.lower()}_{int(osm_id)}"


def classify_osm_building_category(tags: dict[str, Any]) -> str:
    """Normalize OSM building=* and amenity=* tags into 8 explicit AV-7 categories without fabricating occupancy."""
    bval = str(tags.get("building", "")).strip().lower()
    aval = str(tags.get("amenity", "")).strip().lower()
    tval = str(tags.get("tourism", "")).strip().lower()

    if bval in {"hospital", "clinic"} or aval in {"hospital", "clinic", "doctors", "pharmacy"}:
        return "HEALTH"
    if bval in {"school", "university", "college", "kindergarten"} or aval in {"school", "university", "college", "kindergarten"}:
        return "EDUCATION"
    if bval in {"hotel", "chalet", "motel", "guest_house", "resort"} or tval in {"hotel", "chalet", "guest_house", "hostel", "alpine_hut", "motel"}:
        return "TOURISM"
    if bval in {"public", "civic", "government", "townhall", "mosque", "church", "fire_station", "train_station"} or aval in {"townhall", "police", "fire_station", "public_building", "place_of_worship", "community_centre"}:
        return "PUBLIC"
    if bval in {"commercial", "retail", "office", "supermarket", "shop", "warehouse", "industrial", "kiosk"} or "shop" in tags:
        return "COMMERCIAL"
    if bval in {"farm", "farm_auxiliary", "barn", "cowshed", "stable", "greenhouse", "silo", "sty", "shed"}:
        return "AGRICULTURAL"
    if bval in {"house", "residential", "apartments", "detached", "semidetached_house", "terrace", "bungalow", "cabin", "hut", "dormitory"}:
        return "RESIDENTIAL"
    return "UNKNOWN_TYPE"


def classify_osm_transport_category(tags: dict[str, Any]) -> tuple[str, bool, bool]:
    """Classify OSM transport element -> (category, is_bridge, is_tunnel_underground)."""
    hw = str(tags.get("highway", "")).strip().lower()
    rw = str(tags.get("railway", "")).strip().lower()
    is_bridge = str(tags.get("bridge", "")).strip().lower() not in ("", "no", "false", "0")
    is_tunnel = str(tags.get("tunnel", "")).strip().lower() not in ("", "no", "false", "0")
    if str(tags.get("mountain_pass", "")).strip().lower() == "yes":
        return "MOUNTAIN_PASS", is_bridge, is_tunnel
    if rw in {"rail", "light_rail", "narrow_gauge", "subway", "tram"}:
        return "RAILWAY", is_bridge, is_tunnel
    if is_tunnel:
        return "TUNNEL", is_bridge, True
    if is_bridge:
        return "BRIDGE", True, False
    if hw in {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link"}:
        return "MAJOR_HIGHWAY", False, False
    if hw in {"secondary", "secondary_link", "tertiary", "tertiary_link"}:
        return "REGIONAL_ROAD", False, False
    return "VILLAGE_ROAD", False, False


def classify_osm_critical_infrastructure(tags: dict[str, Any]) -> str | None:
    """Classify public OSM tags into 6 AV-7 critical infrastructure categories."""
    pw = str(tags.get("power", "")).strip().lower()
    am = str(tags.get("amenity", "")).strip().lower()
    mm = str(tags.get("man_made", "")).strip().lower()
    tc = str(tags.get("telecom", "")).strip().lower()
    aw = str(tags.get("aeroway", "")).strip().lower()
    if pw in {"line", "minor_line", "cable"}:
        return "POWER_TRANSMISSION_LINE"
    if pw in {"substation", "plant", "generator", "transformer", "tower"}:
        return "ENERGY_FACILITY"
    if mm in {"water_works", "water_tower", "reservoir_covered", "pipeline", "water_well", "pumping_station"} or str(tags.get("waterway", "")).lower() == "dam":
        return "WATER_INFRASTRUCTURE"
    if am in {"hospital", "clinic", "doctors", "pharmacy"} or str(tags.get("healthcare", "")).strip():
        return "HEALTH_FACILITY"
    if mm in {"mast", "communications_tower", "tower"} and ("communication" in str(tags.get("tower:type", "")).lower() or mm == "communications_tower") or tc != "":
        return "TELECOM_INFRASTRUCTURE"
    if aw in {"aerodrome", "helipad", "heliport"} or am in {"bus_station", "ferry_terminal"} or str(tags.get("railway", "")).lower() == "station":
        return "TRANSPORT_FACILITY"
    return None


def _build_polygon_from_overpass_geom(coords_list: list[dict[str, float]]) -> Polygon | None:
    if len(coords_list) < 4:
        return None
    pts = [(float(pt["lon"]), float(pt["lat"])) for pt in coords_list]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    if len(pts) < 4:
        return None
    poly = Polygon(pts)
    return poly


def _build_linestring_from_overpass_geom(coords_list: list[dict[str, float]]) -> LineString | None:
    if len(coords_list) < 2:
        return None
    pts = [(float(pt["lon"]), float(pt["lat"])) for pt in coords_list]
    return LineString(pts)


def normalize_overpass_elements(
    elements: Sequence[dict[str, Any]],
    *,
    source_revision: str,
) -> dict[str, Any]:
    """Normalize raw Overpass JSON elements into deduplicated, geometry-validated AV-7 inventories.

    - Excludes `building:part` from building counts (logged explicitly).
    - Deduplicates multipolygon relation member ways so buildings/residential areas are never double-counted.
    - Quarantines invalid geometries cleanly instead of silently dropping or crashing.
    """
    # Collect outer member way IDs of building & landuse multipolygon relations to avoid double-counting
    rel_member_way_ids: set[int] = set()
    for el in elements:
        if el.get("type") == "relation":
            tags = el.get("tags", {})
            if "building" in tags or tags.get("landuse") == "residential":
                for mem in el.get("members", []):
                    if mem.get("type") == "way" and mem.get("ref") is not None:
                        rel_member_way_ids.add(int(mem["ref"]))

    buildings: list[dict[str, Any]] = []
    settlements: list[dict[str, Any]] = []
    roads: list[dict[str, Any]] = []
    infrastructure: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []

    seen_ids: set[str] = set()
    building_parts_excluded = 0
    relation_member_ways_deduped = 0

    for el in elements:
        etype = str(el.get("type", "")).lower()
        eid = el.get("id")
        if etype not in {"node", "way", "relation"} or eid is None:
            continue
        tags = el.get("tags") or {}
        if not tags:
            continue

        asset_id = deterministic_osm_asset_id(etype, int(eid))
        if asset_id in seen_ids:
            continue

        # Build shapely geometry
        geom: Any = None
        if etype == "node" and "lat" in el and "lon" in el:
            geom = Point(float(el["lon"]), float(el["lat"]))
        elif etype == "way" and el.get("geometry"):
            gcoords = el["geometry"]
            is_closed = len(gcoords) >= 4 and gcoords[0]["lon"] == gcoords[-1]["lon"] and gcoords[0]["lat"] == gcoords[-1]["lat"]
            if is_closed and ("building" in tags or tags.get("landuse") == "residential" or "amenity" in tags or "power" in tags and tags.get("power") not in {"line", "minor_line"}):
                geom = _build_polygon_from_overpass_geom(gcoords)
            else:
                geom = _build_linestring_from_overpass_geom(gcoords)
        elif etype == "relation" and el.get("members"):
            outer_polys: list[Polygon] = []
            for mem in el["members"]:
                if mem.get("role", "outer") in ("outer", "") and mem.get("geometry"):
                    p = _build_polygon_from_overpass_geom(mem["geometry"])
                    if p is not None:
                        outer_polys.append(p)
            if len(outer_polys) == 1:
                geom = outer_polys[0]
            elif len(outer_polys) > 1:
                geom = MultiPolygon(outer_polys)

        if geom is None or geom.is_empty:
            continue

        # Invalid geometry quarantine
        if not geom.is_valid:
            repaired = geom.buffer(0)
            if repaired.is_empty or not repaired.is_valid:
                quarantined.append(
                    {
                        "asset_id": asset_id,
                        "osm_type": etype,
                        "osm_id": int(eid),
                        "reason": "INVALID_GEOMETRY_UNREPAIRABLE",
                    }
                )
                continue
            geom = repaired

        # 1. Buildings (exclude building:part, deduplicate relation member ways)
        if "building:part" in tags and "building" not in tags:
            building_parts_excluded += 1
            continue
        if "building" in tags and str(tags.get("building", "")).lower() not in ("no", "false"):
            if etype == "way" and int(eid) in rel_member_way_ids:
                relation_member_ways_deduped += 1
                continue
            seen_ids.add(asset_id)
            bcat = classify_osm_building_category(tags)
            is_footprint = geom.geom_type in ("Polygon", "MultiPolygon")
            buildings.append(
                {
                    "asset_id": asset_id,
                    "osm_type": etype,
                    "osm_id": int(eid),
                    "source_revision": source_revision,
                    "building_category": bcat,
                    "geometry_representation": "BUILDING_FOOTPRINT_POLYGON" if is_footprint else "BUILDING_POINT_NODE",
                    "footprint_area_m2": round(compute_geodesic_area_m2(geom), 2) if is_footprint else None,
                    "geometry": geom,
                    "occupancy_fabricated": False,
                    "structural_resistance_fabricated": False,
                }
            )
            # Also check if this building is a critical facility (e.g., hospital)
            ci_cat = classify_osm_critical_infrastructure(tags)
            if ci_cat is not None:
                infrastructure.append(
                    {
                        "asset_id": f"{asset_id}_ci",
                        "parent_osm_asset_id": asset_id,
                        "osm_type": etype,
                        "osm_id": int(eid),
                        "source_revision": source_revision,
                        "infra_category": ci_cat,
                        "geometry_type": geom.geom_type,
                        "total_area_m2": round(compute_geodesic_area_m2(geom), 2) if is_footprint else None,
                        "total_length_m": None,
                        "geometry": geom,
                    }
                )
            continue

        # 2. Settlements (strictly separate point references vs residential polygons vs admin boundaries)
        if "place" in tags and etype == "node":
            seen_ids.add(asset_id)
            settlements.append(
                {
                    "asset_id": asset_id,
                    "osm_type": etype,
                    "osm_id": int(eid),
                    "source_revision": source_revision,
                    "settlement_name": str(tags.get("name", "")),
                    "place_type": str(tags.get("place", "")),
                    "settlement_representation": "SETTLEMENT_POINT_REFERENCE",
                    "area_m2": None,
                    "geometry": geom,
                    "point_in_scenario_equals_full_settlement_exposed": False,
                }
            )
            continue

        if tags.get("landuse") == "residential" and geom.geom_type in ("Polygon", "MultiPolygon"):
            if etype == "way" and int(eid) in rel_member_way_ids:
                relation_member_ways_deduped += 1
                continue
            seen_ids.add(asset_id)
            settlements.append(
                {
                    "asset_id": asset_id,
                    "osm_type": etype,
                    "osm_id": int(eid),
                    "source_revision": source_revision,
                    "settlement_name": str(tags.get("name", "")),
                    "place_type": "residential_landuse",
                    "settlement_representation": "SETTLEMENT_LANDUSE_POLYGON",
                    "area_m2": round(compute_geodesic_area_m2(geom), 2),
                    "geometry": geom,
                    "point_in_scenario_equals_full_settlement_exposed": False,
                }
            )
            continue

        # 3. Transport (roads, railways, passes, bridges, tunnels)
        if ("highway" in tags or "railway" in tags or str(tags.get("mountain_pass", "")).lower() == "yes") and geom.geom_type in ("LineString", "MultiLineString", "Point"):
            seen_ids.add(asset_id)
            tcat, is_bridge, is_tunnel = classify_osm_transport_category(tags)
            total_len = round(compute_geodesic_length_m(geom), 2) if geom.geom_type in ("LineString", "MultiLineString") else None
            roads.append(
                {
                    "asset_id": asset_id,
                    "osm_type": etype,
                    "osm_id": int(eid),
                    "source_revision": source_revision,
                    "road_name": str(tags.get("name", tags.get("ref", ""))),
                    "highway_tag": str(tags.get("highway", tags.get("railway", "mountain_pass"))),
                    "transport_category": tcat,
                    "is_bridge": is_bridge,
                    "is_tunnel_underground": is_tunnel,
                    "geometry_type": geom.geom_type,
                    "total_length_m": total_len,
                    "geometry": geom,
                    "road_intersection_equals_road_closure": False,
                }
            )
            continue

        # 4. Critical infrastructure (non-building)
        ci_cat = classify_osm_critical_infrastructure(tags)
        if ci_cat is not None:
            seen_ids.add(asset_id)
            infrastructure.append(
                {
                    "asset_id": asset_id,
                    "parent_osm_asset_id": asset_id,
                    "osm_type": etype,
                    "osm_id": int(eid),
                    "source_revision": source_revision,
                    "infra_category": ci_cat,
                    "geometry_type": geom.geom_type,
                    "total_area_m2": round(compute_geodesic_area_m2(geom), 2) if geom.geom_type in ("Polygon", "MultiPolygon") else None,
                    "total_length_m": round(compute_geodesic_length_m(geom), 2) if geom.geom_type in ("LineString", "MultiLineString") else None,
                    "geometry": geom,
                }
            )

    return {
        "buildings": buildings,
        "settlements": settlements,
        "roads": roads,
        "infrastructure": infrastructure,
        "quarantined_invalid_geometries": quarantined,
        "qa_counters": {
            "building_parts_excluded_count": building_parts_excluded,
            "relation_member_ways_deduplicated_count": relation_member_ways_deduped,
            "quarantined_invalid_geometry_count": len(quarantined),
            "unique_building_count": len(buildings),
            "building_footprint_count": sum(1 for b in buildings if b["geometry_representation"] == "BUILDING_FOOTPRINT_POLYGON"),
            "building_point_count": sum(1 for b in buildings if b["geometry_representation"] == "BUILDING_POINT_NODE"),
            "unique_settlement_count": len(settlements),
            "settlement_point_count": sum(1 for s in settlements if s["settlement_representation"] == "SETTLEMENT_POINT_REFERENCE"),
            "settlement_polygon_count": sum(1 for s in settlements if s["settlement_representation"] == "SETTLEMENT_LANDUSE_POLYGON"),
            "unique_road_count": len(roads),
            "underground_tunnel_count": sum(1 for r in roads if r["is_tunnel_underground"]),
            "unique_infrastructure_count": len(infrastructure),
        },
    }


def compute_spatial_exposure_overlay(
    *,
    scenario_id: str,
    scenario_geometry: Any,
    assets: Sequence[dict[str, Any]],
    asset_domain: Literal["BUILDING", "SETTLEMENT", "TRANSPORT", "INFRASTRUCTURE"],
    coverage_status: ExposureCoverageStatus,
    boundary_censored: bool,
    analysis_run_id: str,
    geometry_revision: str = "av6r.v2",
) -> dict[str, Any]:
    """Compute exact STRtree-indexed spatial exposure overlay against a dissolved scenario geometry.

    - Guarantees each asset is counted AT MOST ONCE per scenario (scenario_geometry is dissolved union).
    - Rejects zero-area polygon touches and zero-length line touches.
    - Returns mandatory provenance fields on every exposure record.
    """
    if scenario_geometry is None or scenario_geometry.is_empty:
        return {
            "scenario_id": scenario_id,
            "asset_domain": asset_domain,
            "coverage_status": coverage_status,
            "unique_exposed_count": 0,
            "total_intersecting_area_m2": 0.0,
            "total_intersecting_length_m": 0.0,
            "zero_measure_touches_rejected": 0,
            "records": [],
        }

    if not assets:
        return {
            "scenario_id": scenario_id,
            "asset_domain": asset_domain,
            "coverage_status": coverage_status,
            "unique_exposed_count": 0,
            "total_intersecting_area_m2": 0.0,
            "total_intersecting_length_m": 0.0,
            "zero_measure_touches_rejected": 0,
            "records": [],
        }

    geoms = [a["geometry"] for a in assets]
    tree = STRtree(geoms)
    cand_indices = tree.query(scenario_geometry, predicate="intersects")

    records: list[dict[str, Any]] = []
    seen_assets: set[str] = set()
    total_area_m2 = 0.0
    total_len_m = 0.0
    zero_touches = 0

    for idx in sorted(int(i) for i in cand_indices):
        asset = assets[idx]
        aid = str(asset["asset_id"])
        if aid in seen_assets:
            continue
        ag = asset["geometry"]
        gtype = ag.geom_type

        if gtype in ("Polygon", "MultiPolygon"):
            inter = ag.intersection(scenario_geometry)
            area_m2 = compute_geodesic_area_m2(inter)
            if area_m2 <= 0.0:
                zero_touches += 1
                continue
            seen_assets.add(aid)
            total_area_m2 += area_m2
            records.append(
                {
                    "exposure_record_id": f"av7_exp_{sha256(f'{analysis_run_id}|{scenario_id}|{aid}'.encode()).hexdigest()[:16]}",
                    "asset_id": aid,
                    "scenario_id": scenario_id,
                    "source_revision": asset["source_revision"],
                    "geometry_revision": geometry_revision,
                    "intersection_type": "POLYGON_POLYGON_INTERSECTION",
                    "intersection_area_m2": round(area_m2, 2),
                    "intersection_length_m": None,
                    "coverage_status": coverage_status,
                    "boundary_censored": boundary_censored,
                    "analysis_run_id": analysis_run_id,
                    "method_version": AV7_METHOD_VERSION,
                    "asset_category": asset.get("building_category") or asset.get("settlement_representation") or asset.get("infra_category"),
                    "is_tunnel_underground": False,
                }
            )
        elif gtype in ("LineString", "MultiLineString"):
            inter = ag.intersection(scenario_geometry)
            length_m = compute_geodesic_length_m(inter)
            if length_m <= 0.0:
                zero_touches += 1
                continue
            seen_assets.add(aid)
            total_len_m += length_m
            records.append(
                {
                    "exposure_record_id": f"av7_exp_{sha256(f'{analysis_run_id}|{scenario_id}|{aid}'.encode()).hexdigest()[:16]}",
                    "asset_id": aid,
                    "scenario_id": scenario_id,
                    "source_revision": asset["source_revision"],
                    "geometry_revision": geometry_revision,
                    "intersection_type": "LINE_POLYGON_INTERSECTION",
                    "intersection_area_m2": None,
                    "intersection_length_m": round(length_m, 2),
                    "coverage_status": coverage_status,
                    "boundary_censored": boundary_censored,
                    "analysis_run_id": analysis_run_id,
                    "method_version": AV7_METHOD_VERSION,
                    "asset_category": asset.get("transport_category") or asset.get("infra_category"),
                    "is_tunnel_underground": bool(asset.get("is_tunnel_underground", False)),
                }
            )
        elif gtype == "Point":
            if not scenario_geometry.intersects(ag):
                continue
            seen_assets.add(aid)
            records.append(
                {
                    "exposure_record_id": f"av7_exp_{sha256(f'{analysis_run_id}|{scenario_id}|{aid}'.encode()).hexdigest()[:16]}",
                    "asset_id": aid,
                    "scenario_id": scenario_id,
                    "source_revision": asset["source_revision"],
                    "geometry_revision": geometry_revision,
                    "intersection_type": "POINT_POLYGON_RELATION",
                    "intersection_area_m2": None,
                    "intersection_length_m": None,
                    "coverage_status": coverage_status,
                    "boundary_censored": boundary_censored,
                    "analysis_run_id": analysis_run_id,
                    "method_version": AV7_METHOD_VERSION,
                    "asset_category": asset.get("building_category") or asset.get("settlement_representation") or asset.get("transport_category") or asset.get("infra_category"),
                    "is_tunnel_underground": bool(asset.get("is_tunnel_underground", False)),
                }
            )

    return {
        "scenario_id": scenario_id,
        "asset_domain": asset_domain,
        "coverage_status": coverage_status,
        "unique_exposed_count": len(records),
        "total_intersecting_area_m2": round(total_area_m2, 2),
        "total_intersecting_length_m": round(total_len_m, 2),
        "zero_measure_touches_rejected": zero_touches,
        "records": records,
    }


def compute_mass_conserving_population_exposure(
    *,
    pop_array: Any,
    transform: Any,
    scenario_geometry: Any,
    reference_year: int = 2020,
    product_id: str = "worldpop_tur_ppp_2020_UNadj_constrained_100m",
) -> dict[str, Any]:
    """Mass-conserving fractional cell-area intersection of resident population count raster.

    - Preserves native raster resolution (~100 m / 3 arc-sec).
    - Assumes homogeneous resident distribution within each intersecting cell (explicitly declared).
    - Strictly tagged `ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE`.
    - Returns `POPULATION_EXPOSURE_NOT_AVAILABLE` if `pop_array` is None.
    """
    if pop_array is None or transform is None:
        return {
            "status": "POPULATION_EXPOSURE_NOT_AVAILABLE",
            "estimated_resident_population": None,
            "product_id": None,
            "reference_year": None,
            "unit": None,
            "is_real_time_occupancy_or_casualty_estimate": False,
        }

    if scenario_geometry is None or scenario_geometry.is_empty:
        return {
            "status": "ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE",
            "estimated_resident_population": 0.0,
            "intersecting_positive_cells": 0,
            "product_id": product_id,
            "reference_year": reference_year,
            "unit": "PERSONS_PER_CELL_COUNT_NOT_DENSITY",
            "intra_cell_assumption": "HOMOGENEOUS_RESIDENT_DISTRIBUTION_WITHIN_NATIVE_CELL",
            "mass_conserving_method": "EXACT_GEODESIC_CELL_AREA_FRACTION",
            "is_real_time_occupancy_or_casualty_estimate": False,
        }

    h, w = pop_array.shape
    minx, miny, maxx, maxy = scenario_geometry.bounds
    a = float(transform.a)
    e = float(transform.e)
    c0_x = float(transform.c)
    f0_y = float(transform.f)

    col_min = max(0, int(math.floor((minx - c0_x) / a)))
    col_max = min(w - 1, int(math.ceil((maxx - c0_x) / a)))
    row_min = max(0, int(math.floor((maxy - f0_y) / e)))
    row_max = min(h - 1, int(math.ceil((miny - f0_y) / e)))

    est_pop = 0.0
    pos_cells = 0
    for r in range(row_min, row_max + 1):
        for c in range(col_min, col_max + 1):
            val = float(pop_array[r, c])
            if not math.isfinite(val) or val <= 0.0:
                continue
            x0 = c0_x + c * a
            x1 = x0 + a
            y0 = f0_y + r * e
            y1 = y0 + e
            cell_poly = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            if not cell_poly.intersects(scenario_geometry):
                continue
            inter = cell_poly.intersection(scenario_geometry)
            inter_area = compute_geodesic_area_m2(inter)
            if inter_area <= 0.0:
                continue
            cell_area = compute_geodesic_area_m2(cell_poly)
            if cell_area <= 0.0:
                continue
            frac = min(1.0, inter_area / cell_area)
            est_pop += val * frac
            pos_cells += 1

    return {
        "status": "ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE",
        "estimated_resident_population": round(est_pop, 2),
        "intersecting_positive_cells": pos_cells,
        "product_id": product_id,
        "reference_year": reference_year,
        "unit": "PERSONS_PER_CELL_COUNT_NOT_DENSITY",
        "intra_cell_assumption": "HOMOGENEOUS_RESIDENT_DISTRIBUTION_WITHIN_NATIVE_CELL",
        "mass_conserving_method": "EXACT_GEODESIC_CELL_AREA_FRACTION",
        "is_real_time_occupancy_or_casualty_estimate": False,
    }


def build_retrospective_historical_exposure_overlay(
    canonical_events: Sequence[dict[str, Any]],
    *,
    scenario_geometry_24deg: Any,
) -> dict[str, Any]:
    """Relate AV-2R canonical historical avalanche events to modern present-day exposure overlays.

    NEVER treats modern OSM inventory as historical building stock and NEVER equates scenario
    intersection with actual historical impact.
    """
    records: list[dict[str, Any]] = []
    for ev in canonical_events:
        lat = ev.get("latitude_deg")
        lon = ev.get("longitude_deg")
        intersects_24 = False
        if lat is not None and lon is not None and scenario_geometry_24deg is not None and not scenario_geometry_24deg.is_empty:
            pt = Point(float(lon), float(lat))
            intersects_24 = bool(scenario_geometry_24deg.intersects(pt))
        records.append(
            {
                "canonical_event_id": str(ev.get("canonical_event_id", ev.get("event_id", ""))),
                "event_year": ev.get("event_year"),
                "province_code": ev.get("province_code"),
                "geometry_type": ev.get("geometry_type"),
                "intersects_present_day_24deg_envelope": intersects_24,
                "temporal_provenance_status": "RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY",
                "strict_as_of_eligible": False,
                "modern_osm_is_historical_building_stock": False,
                "scenario_intersection_equals_historical_impact": False,
                "documented_impact_evidence_source": "AV2R_HISTORICAL_LITERATURE_ONLY",
            }
        )
    return {
        "overlay_classification": "RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY",
        "total_canonical_events_evaluated": len(records),
        "events_intersecting_24deg_envelope": sum(1 for r in records if r["intersects_present_day_24deg_envelope"]),
        "strict_as_of_eligible": False,
        "modern_osm_is_historical_building_stock": False,
        "scenario_intersection_equals_historical_impact": False,
        "records": records,
    }
