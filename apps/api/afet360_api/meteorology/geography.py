"""MET-1 Türkiye 81-Province Reference Geography, Native ERA5 0.25-deg Grid,
Provisional 10 km Cross-Hazard Research Grid (EPSG:3035), and Conservative Area Crosswalk."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import FiniteFloat, StrictInt
from pyproj import Geod, Transformer
from shapely.geometry import MultiPolygon, Polygon, box, mapping, shape  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]
from shapely.strtree import STRtree  # type: ignore[import-untyped]

from afet360_api.science.common import Contract, Text

GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256 = (
    "7f2bd35a9229932f484e1fd4a630073b502a2342b7037ed48c78efa95111f938"
)
GEOBOUNDARIES_TUR_ADM1_SOURCE_REVISION = "geoBoundaries-TUR-ADM1-gbOpen-v6.0"
GEOBOUNDARIES_TUR_ADM1_ATTRIBUTION = (
    "geoBoundaries gbOpen TUR ADM1 (CC BY 4.0 / OSM-derived administrative reference); "
    "reused read-only from AFET360 Flood/Landslide archive."
)

# 7 geographical regions of Türkiye (explicitly NOT 7 homogeneous climate zones)
PROVINCE_REGION_MAP: dict[str, tuple[str, str]] = {
    "Adana": ("Akdeniz", "Mediterranean"),
    "Adıyaman": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Afyonkarahisar": ("Ege", "Aegean"),
    "Ağrı": ("Doğu Anadolu", "Eastern Anatolia"),
    "Aksaray": ("İç Anadolu", "Central Anatolia"),
    "Amasya": ("Karadeniz", "Black Sea"),
    "Ankara": ("İç Anadolu", "Central Anatolia"),
    "Antalya": ("Akdeniz", "Mediterranean"),
    "Ardahan": ("Doğu Anadolu", "Eastern Anatolia"),
    "Artvin": ("Karadeniz", "Black Sea"),
    "Aydın": ("Ege", "Aegean"),
    "Balıkesir": ("Marmara", "Marmara"),
    "Bartın": ("Karadeniz", "Black Sea"),
    "Batman": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Bayburt": ("Karadeniz", "Black Sea"),
    "Bilecik": ("Marmara", "Marmara"),
    "Bingöl": ("Doğu Anadolu", "Eastern Anatolia"),
    "Bitlis": ("Doğu Anadolu", "Eastern Anatolia"),
    "Bolu": ("Karadeniz", "Black Sea"),
    "Burdur": ("Akdeniz", "Mediterranean"),
    "Bursa": ("Marmara", "Marmara"),
    "Çanakkale": ("Marmara", "Marmara"),
    "Çankırı": ("İç Anadolu", "Central Anatolia"),
    "Çorum": ("Karadeniz", "Black Sea"),
    "Denizli": ("Ege", "Aegean"),
    "Diyarbakır": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Düzce": ("Karadeniz", "Black Sea"),
    "Edirne": ("Marmara", "Marmara"),
    "Elazığ": ("Doğu Anadolu", "Eastern Anatolia"),
    "Erzincan": ("Doğu Anadolu", "Eastern Anatolia"),
    "Erzurum": ("Doğu Anadolu", "Eastern Anatolia"),
    "Eskişehir": ("İç Anadolu", "Central Anatolia"),
    "Gaziantep": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Giresun": ("Karadeniz", "Black Sea"),
    "Gümüşhane": ("Karadeniz", "Black Sea"),
    "Hakkari": ("Doğu Anadolu", "Eastern Anatolia"),
    "Hakkâri": ("Doğu Anadolu", "Eastern Anatolia"),
    "Hatay": ("Akdeniz", "Mediterranean"),
    "Iğdır": ("Doğu Anadolu", "Eastern Anatolia"),
    "Isparta": ("Akdeniz", "Mediterranean"),
    "İstanbul": ("Marmara", "Marmara"),
    "İzmir": ("Ege", "Aegean"),
    "Kahramanmaraş": ("Akdeniz", "Mediterranean"),
    "Karabük": ("Karadeniz", "Black Sea"),
    "Karaman": ("İç Anadolu", "Central Anatolia"),
    "Kars": ("Doğu Anadolu", "Eastern Anatolia"),
    "Kastamonu": ("Karadeniz", "Black Sea"),
    "Kayseri": ("İç Anadolu", "Central Anatolia"),
    "Kırıkkale": ("İç Anadolu", "Central Anatolia"),
    "Kırklareli": ("Marmara", "Marmara"),
    "Kırşehir": ("İç Anadolu", "Central Anatolia"),
    "Kilis": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Kocaeli": ("Marmara", "Marmara"),
    "Konya": ("İç Anadolu", "Central Anatolia"),
    "Kütahya": ("Ege", "Aegean"),
    "Malatya": ("Doğu Anadolu", "Eastern Anatolia"),
    "Manisa": ("Ege", "Aegean"),
    "Mardin": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Mersin": ("Akdeniz", "Mediterranean"),
    "Muğla": ("Ege", "Aegean"),
    "Muş": ("Doğu Anadolu", "Eastern Anatolia"),
    "Nevşehir": ("İç Anadolu", "Central Anatolia"),
    "Niğde": ("İç Anadolu", "Central Anatolia"),
    "Ordu": ("Karadeniz", "Black Sea"),
    "Osmaniye": ("Akdeniz", "Mediterranean"),
    "Rize": ("Karadeniz", "Black Sea"),
    "Sakarya": ("Marmara", "Marmara"),
    "Samsun": ("Karadeniz", "Black Sea"),
    "Siirt": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Sinop": ("Karadeniz", "Black Sea"),
    "Sivas": ("İç Anadolu", "Central Anatolia"),
    "Şanlıurfa": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Şırnak": ("Güneydoğu Anadolu", "Southeastern Anatolia"),
    "Tekirdağ": ("Marmara", "Marmara"),
    "Tokat": ("Karadeniz", "Black Sea"),
    "Trabzon": ("Karadeniz", "Black Sea"),
    "Tunceli": ("Doğu Anadolu", "Eastern Anatolia"),
    "Uşak": ("Ege", "Aegean"),
    "Van": ("Doğu Anadolu", "Eastern Anatolia"),
    "Yalova": ("Marmara", "Marmara"),
    "Yozgat": ("İç Anadolu", "Central Anatolia"),
    "Zonguldak": ("Karadeniz", "Black Sea"),
}


class ProvinceReferenceRecord(Contract):
    province_id: Text
    shape_iso: Text | None = None
    name_tr: Text
    name_en: Text
    region_tr: Text
    region_en: Text
    geometry_sha256: Text
    bbox_wgs84: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]
    representative_lon: FiniteFloat
    representative_lat: FiniteFloat
    geodesic_area_km2: FiniteFloat
    elevation_context_available: bool = False
    source_revision: Text = GEOBOUNDARIES_TUR_ADM1_SOURCE_REVISION
    attribution: Text = GEOBOUNDARIES_TUR_ADM1_ATTRIBUTION


class GridDefinitionSpec(Contract):
    grid_id: Text
    grid_version: Text
    crs: Text
    origin_lon_or_x: FiniteFloat
    origin_lat_or_y: FiniteFloat
    resolution_label: Text
    cell_count: StrictInt
    provisional: bool = True
    is_native_meteorological_grid: bool
    source_support: Text
    mapping_method: Text
    scientific_note: str


class GridCellRecord(Contract):
    grid_id: Text
    cell_id: Text
    crs: Text
    center_lon: FiniteFloat
    center_lat: FiniteFloat
    cell_area_km2: FiniteFloat
    turkiye_intersection_fraction: FiniteFloat
    land_fraction: FiniteFloat
    boundary_status: Literal["INTERIOR", "BOUNDARY_PARTIAL"]
    source_support: Text
    mapping_method: Text


class GridCrosswalkRecord(Contract):
    source_grid_id: Text
    source_cell_id: Text
    target_type: Literal["PROVINCE", "RESEARCH_GRID_10KM"]
    target_id: Text
    intersection_area_km2: FiniteFloat
    area_fraction_of_target: FiniteFloat
    mapping_algorithm: Literal["CONSERVATIVE_AREA_INTERSECTION"] = (
        "CONSERVATIVE_AREA_INTERSECTION"
    )
    spatial_support: Text
    source_resolution: Text
    is_downscaling_model: Literal[False] = False
    uncertainty_note: str


class CrossHazardGridAdapterContract(Contract):
    """Versioned adapter contract for future Flood/Landslide/Wildfire/Drought/Avalanche coupling."""

    adapter_version: Literal["met1.cross_hazard_grid_adapter.v1"] = (
        "met1.cross_hazard_grid_adapter.v1"
    )
    native_grid_id: Text = "era5_native_025deg_v1"
    research_grid_id: Text = "tur_research_10km_epsg3035_provisional_v1"
    projected_crs: Text = "EPSG:3035"
    utm35n_forced_nationally: Literal[False] = False
    resampling_creates_new_measurement: Literal[False] = False
    area_weighted_summary_distinct_from_interpolation: Literal[True] = True
    target_hazard_domains: tuple[Text, ...] = (
        "FLOOD",
        "LANDSLIDE",
        "WILDFIRE",
        "DROUGHT_FUTURE",
        "AVALANCHE_FUTURE",
    )


@dataclass(frozen=True)
class LoadedNationalGeography:
    source_path: Path
    source_sha256: str
    provinces: tuple[ProvinceReferenceRecord, ...]
    province_geometries: dict[str, MultiPolygon]


def _normalize_ascii_slug(name: str) -> str:
    table = str.maketrans(
        {
            "ç": "c",
            "Ç": "c",
            "ğ": "g",
            "Ğ": "g",
            "ı": "i",
            "İ": "i",
            "ö": "o",
            "Ö": "o",
            "ş": "s",
            "Ş": "s",
            "ü": "u",
            "Ü": "u",
            "â": "a",
            "Â": "a",
            " ": "_",
            "-": "_",
        }
    )
    return "tr_" + name.translate(table).lower()


def _to_multipolygon(geom: Any) -> MultiPolygon:
    if isinstance(geom, MultiPolygon):
        return geom
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    raise ValueError(f"Unsupported province geometry type: {type(geom).__name__}")


def compute_geodesic_area_km2(geom: Polygon | MultiPolygon) -> float:
    geod = Geod(ellps="WGS84")
    area_m2, _ = geod.geometry_area_perimeter(geom)
    return round(abs(area_m2) / 1_000_000.0, 4)


def load_geoboundaries_tur_adm1(
    geojson_path: Path,
    *,
    expected_sha256: str | None = GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256,
) -> LoadedNationalGeography:
    """Read-only verified loader for geoBoundaries TUR ADM1 (81 provinces)."""
    raw_bytes = geojson_path.read_bytes()
    actual_sha256 = sha256(raw_bytes).hexdigest()
    if expected_sha256 is not None and actual_sha256 != expected_sha256:
        raise ValueError(
            f"geoBoundaries TUR ADM1 SHA-256 mismatch: expected {expected_sha256}, "
            f"got {actual_sha256}"
        )
    doc = json.loads(raw_bytes.decode("utf-8"))
    features = doc.get("features", [])
    if len(features) != 81:
        raise ValueError(f"Expected 81 Turkish provinces, found {len(features)}")

    provinces: list[ProvinceReferenceRecord] = []
    geom_map: dict[str, MultiPolygon] = {}

    for feat in features:
        props = feat.get("properties", {})
        name_tr = str(props.get("shapeName", "")).strip()
        shape_iso = props.get("shapeISO")
        pid = _normalize_ascii_slug(name_tr)
        mp = _to_multipolygon(shape(feat["geometry"]))
        geom_digest = sha256(
            json.dumps(mapping(mp), sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest()
        minx, miny, maxx, maxy = mp.bounds
        rep = mp.representative_point()
        area_km2 = compute_geodesic_area_km2(mp)
        reg_tr, reg_en = PROVINCE_REGION_MAP.get(name_tr, ("Bilinmiyor", "Unknown"))
        rec = ProvinceReferenceRecord(
            province_id=pid,
            shape_iso=str(shape_iso) if shape_iso else None,
            name_tr=name_tr,
            name_en=name_tr,
            region_tr=reg_tr,
            region_en=reg_en,
            geometry_sha256=geom_digest,
            bbox_wgs84=(round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)),
            representative_lon=round(rep.x, 6),
            representative_lat=round(rep.y, 6),
            geodesic_area_km2=area_km2,
            elevation_context_available=(pid == "tr_mugla"),
        )
        provinces.append(rec)
        geom_map[pid] = mp

    provinces.sort(key=lambda p: p.province_id)
    return LoadedNationalGeography(
        source_path=geojson_path,
        source_sha256=actual_sha256,
        provinces=tuple(provinces),
        province_geometries=geom_map,
    )


def build_native_era5_grid_and_crosswalk(
    geo: LoadedNationalGeography,
    *,
    step_deg: float = 0.25,
) -> tuple[
    GridDefinitionSpec,
    list[GridCellRecord],
    dict[str, Polygon],
    list[GridCrosswalkRecord],
]:
    """Build Native ERA5 0.25-deg geographic grid (EPSG:4326) intersecting Türkiye + province crosswalk."""
    prov_ids = list(geo.province_geometries.keys())
    prov_geoms = [geo.province_geometries[pid] for pid in prov_ids]
    prov_areas = {p.province_id: p.geodesic_area_km2 for p in geo.provinces}
    tree = STRtree(prov_geoms)

    # Bounding box snapped to native ERA5 0.25-deg centers
    min_lon = 25.5
    max_lon = 45.0
    min_lat = 35.75
    max_lat = 42.25
    half = step_deg / 2.0

    cells: list[GridCellRecord] = []
    cell_geoms: dict[str, Polygon] = {}
    crosswalk: list[GridCrosswalkRecord] = []

    lat = min_lat
    while lat <= max_lat + 1e-9:
        lon = min_lon
        while lon <= max_lon + 1e-9:
            c_box = box(lon - half, lat - half, lon + half, lat + half)
            candidate_idxs = tree.query(c_box, predicate="intersects")
            if len(candidate_idxs) > 0:
                cell_area = compute_geodesic_area_km2(c_box)
                total_inter_area = 0.0
                cell_id = f"era5_025_{lat:05.2f}N_{lon:05.2f}E"
                for idx in candidate_idxs:
                    pid = prov_ids[int(idx)]
                    inter = c_box.intersection(prov_geoms[int(idx)])
                    if inter.is_empty:
                        continue
                    inter_area = compute_geodesic_area_km2(inter)
                    if inter_area <= 0.0:
                        continue
                    total_inter_area += inter_area
                    crosswalk.append(
                        GridCrosswalkRecord(
                            source_grid_id="era5_native_025deg_v1",
                            source_cell_id=cell_id,
                            target_type="PROVINCE",
                            target_id=pid,
                            intersection_area_km2=inter_area,
                            area_fraction_of_target=round(
                                min(1.0, inter_area / max(prov_areas[pid], 1e-6)), 6
                            ),
                            spatial_support="0.25 deg grid-box areal mean intersected with province polygon",
                            source_resolution="0.25 deg (~27.8 km x 21.3 km at 40N)",
                            uncertainty_note=(
                                "Conservative areal intersection only; not a physical downscaling model."
                            ),
                        )
                    )
                if total_inter_area > 0.0:
                    inter_frac = round(
                        min(1.0, total_inter_area / max(cell_area, 1e-6)), 6
                    )
                    cells.append(
                        GridCellRecord(
                            grid_id="era5_native_025deg_v1",
                            cell_id=cell_id,
                            crs="EPSG:4326",
                            center_lon=round(lon, 4),
                            center_lat=round(lat, 4),
                            cell_area_km2=cell_area,
                            turkiye_intersection_fraction=inter_frac,
                            land_fraction=inter_frac,
                            boundary_status="INTERIOR"
                            if inter_frac >= 0.99
                            else "BOUNDARY_PARTIAL",
                            source_support="NATIVE_ERA5_025DEG_GRID_BOX",
                            mapping_method="EXACT_NATIVE_GRID_FOOTPRINT",
                        )
                    )
                    cell_geoms[cell_id] = c_box
            lon = round(lon + step_deg, 4)
        lat = round(lat + step_deg, 4)

    grid_def = GridDefinitionSpec(
        grid_id="era5_native_025deg_v1",
        grid_version="v1.0-met1",
        crs="EPSG:4326",
        origin_lon_or_x=min_lon,
        origin_lat_or_y=min_lat,
        resolution_label="0.25 deg x 0.25 deg",
        cell_count=len(cells),
        provisional=False,
        is_native_meteorological_grid=True,
        source_support="ECMWF ERA5 & NOAA GFS native 0.25-deg grid footprint",
        mapping_method="NATIVE_GEOGRAPHIC_GRID",
        scientific_note=(
            "Native meteorological grid preserving original 0.25-deg physical support without artificial downscaling."
        ),
    )
    return grid_def, cells, cell_geoms, crosswalk


def build_provisional_10km_research_grid_and_crosswalk(
    geo: LoadedNationalGeography,
    era5_cell_geoms: dict[str, Polygon],
    *,
    cell_size_m: float = 10_000.0,
) -> tuple[GridDefinitionSpec, list[GridCellRecord], list[GridCrosswalkRecord]]:
    """Build provisional 10 km equal-area research grid (EPSG:3035) + ERA5->10 km crosswalk.

    Aligned with Landslide LS-1 CRS audit: EPSG:3035 (LAEA Europe) preserves equal area
    across all 81 provinces (<=0.0001% distortion in Hakkari), avoiding UTM 35N's +5.68%
    eastern distortion. Provisional until user acceptance.
    """
    to_3035 = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform
    to_4326 = Transformer.from_crs("EPSG:3035", "EPSG:4326", always_xy=True).transform

    prov_geoms_3035 = [
        shapely_transform(to_3035, g) for g in geo.province_geometries.values()
    ]
    prov_tree = STRtree(prov_geoms_3035)

    era5_ids = list(era5_cell_geoms.keys())
    era5_geoms_3035 = [
        shapely_transform(to_3035, era5_cell_geoms[cid]) for cid in era5_ids
    ]
    era5_tree = STRtree(era5_geoms_3035)

    minx = min(g.bounds[0] for g in prov_geoms_3035)
    miny = min(g.bounds[1] for g in prov_geoms_3035)
    maxx = max(g.bounds[2] for g in prov_geoms_3035)
    maxy = max(g.bounds[3] for g in prov_geoms_3035)

    origin_x = (int(minx // cell_size_m)) * cell_size_m
    origin_y = (int(miny // cell_size_m)) * cell_size_m
    cell_area_km2 = round((cell_size_m * cell_size_m) / 1_000_000.0, 4)

    cells: list[GridCellRecord] = []
    crosswalk: list[GridCrosswalkRecord] = []

    y = origin_y
    row = 0
    while y < maxy:
        x = origin_x
        col = 0
        while x < maxx:
            c_3035 = box(x, y, x + cell_size_m, y + cell_size_m)
            p_idxs = prov_tree.query(c_3035, predicate="intersects")
            if len(p_idxs) > 0:
                inter_m2 = 0.0
                for pidx in p_idxs:
                    inter = c_3035.intersection(prov_geoms_3035[int(pidx)])
                    if not inter.is_empty:
                        inter_m2 += inter.area
                if inter_m2 > 0.0:
                    inter_frac = round(
                        min(1.0, inter_m2 / (cell_size_m * cell_size_m)), 6
                    )
                    cx, cy = c_3035.centroid.x, c_3035.centroid.y
                    clon, clat = to_4326(cx, cy)
                    cell_id = f"tur10k_r{row:03d}_c{col:03d}"
                    cells.append(
                        GridCellRecord(
                            grid_id="tur_research_10km_epsg3035_provisional_v1",
                            cell_id=cell_id,
                            crs="EPSG:3035",
                            center_lon=round(float(clon), 6),
                            center_lat=round(float(clat), 6),
                            cell_area_km2=cell_area_km2,
                            turkiye_intersection_fraction=inter_frac,
                            land_fraction=inter_frac,
                            boundary_status="INTERIOR"
                            if inter_frac >= 0.99
                            else "BOUNDARY_PARTIAL",
                            source_support="PROVISIONAL_10KM_CROSS_HAZARD_CELL_NOT_INDEPENDENT_MEASUREMENT",
                            mapping_method="EQUAL_AREA_EPSG3035_10KM_GRID",
                        )
                    )
                    # Crosswalk against native ERA5 0.25-deg cells
                    e_idxs = era5_tree.query(c_3035, predicate="intersects")
                    for eidx in e_idxs:
                        e_inter = c_3035.intersection(era5_geoms_3035[int(eidx)])
                        if e_inter.is_empty or e_inter.area <= 0.0:
                            continue
                        e_km2 = round(e_inter.area / 1_000_000.0, 4)
                        crosswalk.append(
                            GridCrosswalkRecord(
                                source_grid_id="era5_native_025deg_v1",
                                source_cell_id=era5_ids[int(eidx)],
                                target_type="RESEARCH_GRID_10KM",
                                target_id=cell_id,
                                intersection_area_km2=e_km2,
                                area_fraction_of_target=round(
                                    min(
                                        1.0, e_inter.area / (cell_size_m * cell_size_m)
                                    ),
                                    6,
                                ),
                                spatial_support="Coarse 0.25-deg ERA5 cell mapped to provisional 10 km equal-area cell",
                                source_resolution="0.25 deg (~27.8 km x 21.3 km at 40N)",
                                uncertainty_note=(
                                    "Intersecting a 10 km research cell with a 0.25-deg cell does NOT create "
                                    "a new independent meteorological measurement."
                                ),
                            )
                        )
            x += cell_size_m
            col += 1
        y += cell_size_m
        row += 1

    grid_def = GridDefinitionSpec(
        grid_id="tur_research_10km_epsg3035_provisional_v1",
        grid_version="v1.0-provisional",
        crs="EPSG:3035",
        origin_lon_or_x=origin_x,
        origin_lat_or_y=origin_y,
        resolution_label="10 km x 10 km (100 km2 equal-area)",
        cell_count=len(cells),
        provisional=True,
        is_native_meteorological_grid=False,
        source_support="Provisional cross-hazard interface grid (EPSG:3035 LAEA; NOT UTM 35N)",
        mapping_method="CONSERVATIVE_AREA_INTERSECTION",
        scientific_note=(
            "Provisional candidate pending user approval; resampling coarse 0.25-deg reanalysis "
            "onto 10 km cells does NOT increase physical meteorological information."
        ),
    )
    return grid_def, cells, crosswalk
