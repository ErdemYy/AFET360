"""National administrative geography, HydroBASINS/HydroRIVERS topology, and crosswalk engine."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from pyproj import CRS, Geod, Transformer
from shapely import STRtree, make_valid  # type: ignore[import-untyped]
from shapely.geometry import MultiPolygon, Polygon  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import transform  # type: ignore[import-untyped]

from .contracts import OFFICIAL_TURKEY_BASINS, AuthorityStatus, QualityStatus

# Extended Türkiye + transboundary hydrological bounding box (includes Maritsa/Bulgaria, Orontes/Syria, Aras/Coruh)
TURKEY_POLITICAL_BBOX = (25.5, 35.7, 44.9, 42.2)
TURKEY_TRANSBOUNDARY_BBOX = (23.0, 34.0, 48.0, 44.0)

_GEOD = Geod(ellps="WGS84")
_TO_LAEA = Transformer.from_crs(
    CRS.from_epsg(4326), CRS.from_epsg(3035), always_xy=True
)


def compute_geodesic_area_km2(geom: BaseGeometry) -> float:
    """Compute exact WGS84 ellipsoidal geodesic area in km² (never degrees²)."""
    if geom.is_empty:
        return 0.0
    area_m2, _ = _GEOD.geometry_area_perimeter(geom)
    return abs(float(area_m2)) / 1_000_000.0


def project_to_equal_area(geom: BaseGeometry) -> BaseGeometry:
    """Project WGS84 geometry to ETRS89 / LAEA Europe (EPSG:3035) for equal-area operations."""
    return transform(_TO_LAEA.transform, geom)


def compute_equal_area_km2(geom: BaseGeometry) -> float:
    """Compute equal-area projected area in km² using EPSG:3035."""
    if geom.is_empty:
        return 0.0
    return float(project_to_equal_area(geom).area) / 1_000_000.0


def ensure_multipolygon(
    geom: BaseGeometry,
) -> tuple[MultiPolygon, QualityStatus, list[str]]:
    """Validate and repair polygon geometry while recording every repair transparently."""
    notes: list[str] = []
    status = QualityStatus.VALID
    if geom.is_empty:
        return MultiPolygon(), QualityStatus.FAILED, ["Empty geometry"]
    working = geom
    if not working.is_valid:
        working = make_valid(working)
        status = QualityStatus.REPAIRED
        notes.append("Repaired invalid rings via shapely.make_valid")

    polys: list[Polygon] = []
    if isinstance(working, Polygon):
        polys = [working]
    elif isinstance(working, MultiPolygon):
        polys = list(working.geoms)
    elif hasattr(working, "geoms"):
        for g in working.geoms:
            if isinstance(g, Polygon) and not g.is_empty:
                polys.append(g)
            elif isinstance(g, MultiPolygon):
                polys.extend(p for p in g.geoms if not p.is_empty)
        if polys:
            status = QualityStatus.REPAIRED
            notes.append("Extracted polygonal components from GeometryCollection")
    if not polys:
        return (
            MultiPolygon(),
            QualityStatus.FAILED,
            [*notes, "No polygonal geometry after repair"],
        )
    return MultiPolygon(polys), status, notes


@dataclass(frozen=True)
class ProvinceRecord:
    province_id: str
    province_code: str
    province_name_tr: str
    province_name_en: str
    source: str
    source_feature_id: str
    source_version: str
    geometry: MultiPolygon
    bounding_box: tuple[float, float, float, float]
    area_km2_geodesic: float
    area_km2_laea: float
    coordinate_reference_system: str
    geometry_quality_status: QualityStatus
    repair_notes: list[str]
    license: str
    authority_status: AuthorityStatus


@dataclass
class ProvinceValidationReport:
    province_count: int
    expected_count: int
    unique_ids: bool
    unique_codes: bool
    valid_count: int
    repaired_count: int
    failed_count: int
    total_area_km2_geodesic: float
    total_area_km2_laea: float
    overlap_pair_count: int
    max_overlap_km2: float
    within_turkey_bounds: bool
    passed: bool
    issues: list[str] = field(default_factory=list)


def validate_provinces(provinces: list[ProvinceRecord]) -> ProvinceValidationReport:
    """Validate national 81-province registry for completeness, topology, and area consistency."""
    issues: list[str] = []
    ids = [p.province_id for p in provinces]
    codes = [p.province_code for p in provinces]
    unique_ids = len(ids) == len(set(ids))
    unique_codes = len(codes) == len(set(codes))
    if not unique_ids:
        issues.append("Duplicate province_id values detected")
    if not unique_codes:
        issues.append("Duplicate province_code values detected")
    if len(provinces) != 81:
        issues.append(f"Expected 81 provinces, found {len(provinces)}")

    valid_count = sum(
        1 for p in provinces if p.geometry_quality_status == QualityStatus.VALID
    )
    repaired_count = sum(
        1 for p in provinces if p.geometry_quality_status == QualityStatus.REPAIRED
    )
    failed_count = sum(
        1 for p in provinces if p.geometry_quality_status == QualityStatus.FAILED
    )
    if failed_count > 0:
        issues.append(f"{failed_count} provinces have invalid/empty geometries")

    within_bounds = True
    for p in provinces:
        minx, miny, maxx, maxy = p.bounding_box
        if (
            minx < TURKEY_POLITICAL_BBOX[0]
            or miny < TURKEY_POLITICAL_BBOX[1]
            or maxx > TURKEY_POLITICAL_BBOX[2]
            or maxy > TURKEY_POLITICAL_BBOX[3]
        ):
            within_bounds = False
            issues.append(
                f"Province {p.province_name_tr} exceeds Türkiye bounds: {p.bounding_box}"
            )

    # Check pairwise overlaps using STRtree
    geoms = [p.geometry for p in provinces]
    tree = STRtree(geoms)
    overlap_pairs = 0
    max_overlap_km2 = 0.0
    for i, g in enumerate(geoms):
        for j in tree.query(g, predicate="intersects"):
            if j <= i:
                continue
            inter = g.intersection(geoms[j])
            if not inter.is_empty and inter.geom_type in (
                "Polygon",
                "MultiPolygon",
                "GeometryCollection",
            ):
                ov_km2 = compute_geodesic_area_km2(inter)
                if ov_km2 > 0.5:  # ignore boundary slivers < 0.5 km²
                    overlap_pairs += 1
                    max_overlap_km2 = max(max_overlap_km2, ov_km2)

    total_geo = sum(p.area_km2_geodesic for p in provinces)
    total_laea = sum(p.area_km2_laea for p in provinces)
    passed = (
        len(provinces) == 81
        and unique_ids
        and unique_codes
        and failed_count == 0
        and within_bounds
    )
    return ProvinceValidationReport(
        province_count=len(provinces),
        expected_count=81,
        unique_ids=unique_ids,
        unique_codes=unique_codes,
        valid_count=valid_count,
        repaired_count=repaired_count,
        failed_count=failed_count,
        total_area_km2_geodesic=round(total_geo, 2),
        total_area_km2_laea=round(total_laea, 2),
        overlap_pair_count=overlap_pairs,
        max_overlap_km2=round(max_overlap_km2, 4),
        within_turkey_bounds=within_bounds,
        passed=passed,
        issues=issues,
    )


@dataclass(frozen=True)
class HydroNode:
    hybas_id: int
    next_down: int
    main_bas: int
    pfaf_id: int
    sub_area_km2: float
    up_area_km2: float
    endo: int
    coast: int


@dataclass
class TopologyValidationReport:
    node_count: int
    unique_ids: bool
    self_reference_count: int
    cycle_count: int
    missing_downstream_count: int
    external_outlet_count: int
    coastal_outlet_count: int
    endorheic_outlet_count: int
    connected_components: int
    transboundary_upstream_nodes: int
    passed: bool
    issues: list[str] = field(default_factory=list)


def validate_hydrological_topology(
    nodes: list[HydroNode],
    *,
    external_node_ids: set[int] | None = None,
) -> TopologyValidationReport:
    """Validate HydroBASINS directed drainage graph for cycles, self-edges, and outlet integrity."""
    issues: list[str] = []
    id_list = [n.hybas_id for n in nodes]
    id_set = set(id_list)
    unique_ids = len(id_list) == len(id_set)
    if not unique_ids:
        issues.append("Duplicate HYBAS_ID detected")

    self_refs = sum(1 for n in nodes if n.next_down == n.hybas_id)
    if self_refs > 0:
        issues.append(f"{self_refs} self-referencing drainage edges detected")

    missing_down = 0
    external_outlets = 0
    coastal_outlets = 0
    endorheic_outlets = 0
    adj_down: dict[int, int | None] = {}
    undirected: dict[int, set[int]] = {n.hybas_id: set() for n in nodes}

    for n in nodes:
        if n.next_down == 0:
            adj_down[n.hybas_id] = None
            if n.endo > 0:
                endorheic_outlets += 1
            else:
                coastal_outlets += 1
        elif n.next_down in id_set:
            adj_down[n.hybas_id] = n.next_down
            undirected[n.hybas_id].add(n.next_down)
            undirected[n.next_down].add(n.hybas_id)
        else:
            adj_down[n.hybas_id] = None
            # Downstream node outside cropped Türkiye/transboundary bbox is an external downstream outlet
            external_outlets += 1
            if external_node_ids is not None and n.next_down not in external_node_ids:
                missing_down += 1

    # 3-color DFS cycle detection (0=unvisited, 1=visiting, 2=done)
    color: dict[int, int] = {nid: 0 for nid in id_set}
    cycles = 0
    for start in id_set:
        if color[start] != 0:
            continue
        path_set: set[int] = set()
        curr: int | None = start
        while curr is not None:
            if color[curr] == 2:
                break
            if curr in path_set:
                cycles += 1
                break
            color[curr] = 1
            path_set.add(curr)
            nxt = adj_down.get(curr)
            if nxt == curr:
                cycles += 1
                break
            curr = nxt
        for p in path_set:
            color[p] = 2

    if cycles > 0:
        issues.append(f"{cycles} drainage cycles detected")
    if missing_down > 0:
        issues.append(f"{missing_down} invalid missing downstream references detected")

    # Connected components (undirected)
    visited: set[int] = set()
    components = 0
    for nid in id_set:
        if nid in visited:
            continue
        components += 1
        stack = [nid]
        visited.add(nid)
        while stack:
            cur = stack.pop()
            for nb in undirected[cur]:
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)

    transboundary_upstream = len(external_node_ids) if external_node_ids else 0
    passed = unique_ids and self_refs == 0 and cycles == 0 and missing_down == 0
    return TopologyValidationReport(
        node_count=len(nodes),
        unique_ids=unique_ids,
        self_reference_count=self_refs,
        cycle_count=cycles,
        missing_downstream_count=missing_down,
        external_outlet_count=external_outlets,
        coastal_outlet_count=coastal_outlets,
        endorheic_outlet_count=endorheic_outlets,
        connected_components=components,
        transboundary_upstream_nodes=transboundary_upstream,
        passed=passed,
        issues=issues,
    )


@dataclass(frozen=True)
class CrosswalkLink:
    source_feature_id: str
    target_feature_id: str
    intersection_area_km2: float
    source_area_fraction: float
    target_area_fraction: float
    sliver_flag: bool
    crosswalk_method: str
    crosswalk_quality: str
    authority_status: AuthorityStatus


def compute_spatial_crosswalk(
    sources: list[tuple[str, BaseGeometry]],
    targets: list[tuple[str, BaseGeometry]],
    *,
    authority_status: AuthorityStatus,
    sliver_threshold_km2: float = 0.25,
) -> list[CrosswalkLink]:
    """Deterministic many-to-many equal-area (EPSG:3035) crosswalk without forced 100% normalization."""
    src_proj = [(sid, project_to_equal_area(g)) for sid, g in sources if not g.is_empty]
    tgt_proj = [(tid, project_to_equal_area(g)) for tid, g in targets if not g.is_empty]
    if not src_proj or not tgt_proj:
        return []

    tgt_geoms = [g for _, g in tgt_proj]
    tree = STRtree(tgt_geoms)
    links: list[CrosswalkLink] = []

    for sid, sg in src_proj:
        s_area_km2 = float(sg.area) / 1_000_000.0
        if s_area_km2 <= 0.0:
            continue
        for idx in tree.query(sg, predicate="intersects"):
            tid, tg = tgt_proj[idx]
            t_area_km2 = float(tg.area) / 1_000_000.0
            if t_area_km2 <= 0.0:
                continue
            inter = sg.intersection(tg)
            if inter.is_empty:
                continue
            i_area_km2 = float(inter.area) / 1_000_000.0
            if i_area_km2 <= 1e-6:
                continue
            is_sliver = i_area_km2 < sliver_threshold_km2
            links.append(
                CrosswalkLink(
                    source_feature_id=sid,
                    target_feature_id=tid,
                    intersection_area_km2=round(i_area_km2, 4),
                    source_area_fraction=round(min(i_area_km2 / s_area_km2, 1.0), 6),
                    target_area_fraction=round(min(i_area_km2 / t_area_km2, 1.0), 6),
                    sliver_flag=is_sliver,
                    crosswalk_method="EPSG:3035_EQUAL_AREA_INTERSECTION",
                    crosswalk_quality="SLIVER_MINOR" if is_sliver else "VALID_OVERLAP",
                    authority_status=authority_status,
                )
            )
    links.sort(
        key=lambda x: (
            x.source_feature_id,
            -x.intersection_area_km2,
            x.target_feature_id,
        )
    )
    return links


def assign_nearest_official_basin(centroid_lon: float, centroid_lat: float) -> str:
    """Approximate crosswalk from a HydroBASINS polygon centroid to nearest official SYGM basin code."""
    best_code = "01"
    best_dist = math.inf
    for b in OFFICIAL_TURKEY_BASINS:
        dlon = (centroid_lon - b.approx_centroid_wgs84[0]) * math.cos(
            math.radians(centroid_lat)
        )
        dlat = centroid_lat - b.approx_centroid_wgs84[1]
        d2 = dlon * dlon + dlat * dlat
        if d2 < best_dist:
            best_dist = d2
            best_code = b.official_basin_code
    return best_code
