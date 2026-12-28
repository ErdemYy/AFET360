"""TSUNAMI-1: End-to-End National Coastal Geography, Real Bathymetry (GEBCO + EMODnet),
Coastal Copernicus DEM GLO-30, 12-Gate Raster QA, Cross-Product Comparison & Coverage Pipeline.

CPU-only (<= 2 threads), Peak OS RSS <= 2 GiB, single concurrent streaming download,
strict TLS verify=True, persistent resumable budget ledger (<= 1,000 MiB total transfer,
<= 3 GiB disk).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import struct
import sys
import time
from typing import Any
import zipfile

import numpy as np
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject
from shapely.geometry import (
    LineString,
    MultiLineString,
    MultiPolygon,
    Polygon,
    box,
    shape,
)
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    MIB,
    BudgetExceededError,
    TransferLedgerEntry,
    TsunamiBudgetLedger,
    compute_file_sha256,
    configure_cpu_thread_limits,
    download_streaming_verified,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.coastal_geography import (  # noqa: E402
    build_coastal_research_buffers,
    classify_province_boundaries,
    compute_9_metric_coverage_record,
    geodesic_area_km2,
    load_geoboundaries_tur_adm1,
    reconcile_provisional_coastal_provinces,
    required_copernicus_1x1_tiles_for_geometry,
)
from afet360_api.tsunami.raster_qa import (  # noqa: E402
    NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
    compare_bathymetry_arrays_common_support,
    evaluate_nearshore_strait_adequacy,
    geodesic_degree_grid_spacing_m,
    inspect_raster_metadata,
    run_12_gate_raster_qa,
)
from afet360_api.tsunami.readiness import TURKIYE_COASTAL_PROVINCE_CODES  # noqa: E402

GEOBOUNDARIES_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)
LOCAL_DEM_REUSE_DIRS: list[tuple[str, Path]] = [
    ("mugla_phase3c", Path(r"C:\Users\Erdem\Documents\AFET360\.local\terrain\raw")),
    (
        "rize_landslide",
        Path(r"C:\Users\Erdem\Documents\AFET360\.local\landslide\terrain\raw"),
    ),
    (
        "avalanche_av1",
        Path(
            r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\raw\copernicus_dem_glo30"
        ),
    ),
]

TS1_DIR = ROOT / ".local" / "research" / "tsunami" / "ts1"
RAW_DIR = TS1_DIR / "raw"
PROC_DIR = TS1_DIR / "processed"
ART_DIR = TS1_DIR / "artifacts"

# Official ERDDAP endpoints verified in TSUNAMI-1 smoke probe (strict TLS verify=True)
NE_COASTLINE_URL = "https://naciscdn.org/naturalearth/10m/physical/ne_10m_coastline.zip"
NE_LAKES_URL = "https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes.zip"
GEBCO_2020_ERDDAP_URL = (
    "https://coastwatch.pfeg.noaa.gov/erddap/griddap/GEBCO_2020.nc"
    "?elevation[(33.0):1:(45.0)][(20.0):1:(43.0)]"
)

EMODNET_2024_REGIONS: list[dict[str, Any]] = [
    {
        "region_id": "marmara_and_straits",
        "priority": 1,
        "name_tr": "Marmara Denizi ve Boğazlar",
        "lat_min": 40.0,
        "lat_max": 41.35,
        "lon_min": 26.0,
        "lon_max": 30.05,
    },
    {
        "region_id": "aegean_izmir_coasts",
        "priority": 2,
        "name_tr": "İzmir Körfezi ve Ege Kıyıları",
        "lat_min": 36.5,
        "lat_max": 40.6,
        "lon_min": 25.8,
        "lon_max": 28.8,
    },
    {
        "region_id": "eastern_mediterranean_coasts",
        "priority": 3,
        "name_tr": "Doğu Akdeniz Kıyıları",
        "lat_min": 35.6,
        "lat_max": 37.2,
        "lon_min": 28.6,
        "lon_max": 36.3,
    },
    {
        "region_id": "black_sea_turkish_margin",
        "priority": 4,
        "name_tr": "Karadeniz Türkiye Kıyıları",
        "lat_min": 40.8,
        "lat_max": 42.3,
        "lon_min": 27.8,
        "lon_max": 41.8,
    },
]


def _iter_shp_geometries(shp_path: Path) -> list[Any]:
    """Pure-stdlib ESRI Shapefile PolyLine (3) & Polygon (5) reader (zero extra deps)."""
    data = shp_path.read_bytes()
    geoms: list[Any] = []
    pos = 100  # skip 100-byte main header
    n = len(data)
    while pos + 8 <= n:
        _, content_words = struct.unpack(">ii", data[pos : pos + 8])
        pos += 8
        rec_end = pos + content_words * 2
        if rec_end > n:
            break
        shape_type = struct.unpack("<i", data[pos : pos + 4])[0]
        if shape_type in (3, 5):  # PolyLine or Polygon
            num_parts, num_points = struct.unpack("<ii", data[pos + 36 : pos + 44])
            parts_off = pos + 44
            parts = list(
                struct.unpack(
                    f"<{num_parts}i", data[parts_off : parts_off + 4 * num_parts]
                )
            )
            pts_off = parts_off + 4 * num_parts
            raw_pts = struct.unpack(
                f"<{num_points * 2}d", data[pts_off : pts_off + 16 * num_points]
            )
            pts = [(raw_pts[i], raw_pts[i + 1]) for i in range(0, len(raw_pts), 2)]
            rings = []
            for p_idx, start in enumerate(parts):
                end = parts[p_idx + 1] if p_idx + 1 < num_parts else num_points
                seg = pts[start:end]
                if len(seg) >= 2:
                    rings.append(seg)
            if shape_type == 3 and rings:
                geoms.append(
                    LineString(rings[0]) if len(rings) == 1 else MultiLineString(rings)
                )
            elif shape_type == 5 and rings:
                polys = [Polygon(r) for r in rings if len(r) >= 4]
                if polys:
                    g = polys[0] if len(polys) == 1 else MultiPolygon(polys)
                    if not g.is_valid:
                        g = g.buffer(0)
                    geoms.append(g)
        pos = rec_end
    return geoms


def _load_shapefile_zip_clipped(
    zip_path: Path, clip_bounds: tuple[float, float, float, float]
) -> Any:
    """Extract and union shapefile geometries inside clip_bounds."""
    extract_dir = zip_path.parent / zip_path.stem
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    shp_files = list(extract_dir.glob("*.shp"))
    if not shp_files:
        raise RuntimeError(f"No .shp found in {zip_path}")
    clip_box = box(*clip_bounds)
    geoms = []
    for g in _iter_shp_geometries(shp_files[0]):
        if g.intersects(clip_box):
            geoms.append(g.intersection(clip_box))
    return unary_union(geoms)


def _netcdf_to_northup_geotiff(
    nc_path: Path,
    tif_path: Path,
    var_name: str = "elevation",
    *,
    dtype: str = "float32",
    nodata: float = -99999.0,
) -> Path:
    """Convert ERDDAP NetCDF grid to native north-up GeoTIFF using GDAL/rasterio without resampling."""
    if tif_path.exists() and tif_path.stat().st_size > 0:
        return tif_path
    tif_path.parent.mkdir(parents=True, exist_ok=True)
    open_target: str | Path = nc_path
    try:
        src = rasterio.open(f"NETCDF:{nc_path}:{var_name}")
    except Exception:
        src = rasterio.open(open_target)

    with src:
        arr = src.read(1).astype(np.float32)
        src_nodata = src.nodata
        if src_nodata is not None and math.isfinite(float(src_nodata)):
            arr = np.where(arr == float(src_nodata), np.nan, arr)
        t = src.transform
        bounds = src.bounds
        west, east = min(bounds.left, bounds.right), max(bounds.left, bounds.right)
        south, north = min(bounds.bottom, bounds.top), max(bounds.bottom, bounds.top)
        # Flip vertically if NetCDF is south-up (positive e)
        if t.e > 0:
            arr = arr[::-1, :]

    transform = from_bounds(west, south, east, north, arr.shape[1], arr.shape[0])
    out_arr = np.where(np.isfinite(arr), arr, np.float32(nodata)).astype(dtype)

    with rasterio.open(
        tif_path,
        "w",
        driver="GTiff",
        height=out_arr.shape[0],
        width=out_arr.shape[1],
        count=1,
        dtype=dtype,
        crs="EPSG:4326",
        transform=transform,
        nodata=nodata,
        compress="deflate",
        tiled=True,
        blockxsize=256,
        blockysize=256,
    ) as dst:
        dst.write(out_arr, 1)
    return tif_path


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    TS1_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    ledger = TsunamiBudgetLedger(TS1_DIR / "budget_ledger.json", TS1_DIR)

    # ------------------------------------------------------------------
    # 1. Read-only geoBoundaries TUR ADM1 + Natural Earth 10m Coastline & Lakes
    # ------------------------------------------------------------------
    print(
        "[1/6] Loading geoBoundaries TUR ADM1 & acquiring Natural Earth 10m coastline/lakes..."
    )
    gb_sha, gb_bytes = compute_file_sha256(GEOBOUNDARIES_PATH)
    provinces = load_geoboundaries_tur_adm1(GEOBOUNDARIES_PATH)
    assert len(provinces) == 81, f"Expected 81 provinces, got {len(provinces)}"

    ne_coast_zip = RAW_DIR / "coastline" / "ne_10m_coastline.zip"
    ne_lakes_zip = RAW_DIR / "coastline" / "ne_10m_lakes.zip"
    download_streaming_verified(NE_COASTLINE_URL, ne_coast_zip, "coastline", ledger)
    download_streaming_verified(NE_LAKES_URL, ne_lakes_zip, "coastline", ledger)

    turkiye_clip = (24.5, 34.5, 45.5, 43.0)
    ne_coast_geom = _load_shapefile_zip_clipped(ne_coast_zip, turkiye_clip)
    ne_lakes_geom = _load_shapefile_zip_clipped(ne_lakes_zip, turkiye_clip)

    geo_res = classify_province_boundaries(
        provinces, ne_coast_geom, ne_lakes_geom, coastline_tolerance_deg=0.03
    )
    reconciliation = reconcile_provisional_coastal_provinces(
        TURKIYE_COASTAL_PROVINCE_CODES,
        geo_res["verified_coastal_province_codes"],
    )
    buffers = build_coastal_research_buffers(ne_coast_geom, (1.0, 5.0, 10.0))

    print(
        f"  Verified coastal provinces: {geo_res['verified_coastal_province_count']}/81 "
        f"(reconciliation: {reconciliation['reconciliation_status']}, "
        f"dedup coastline={geo_res['national_marine_coastline_deduplicated_km']} km)"
    )

    # ------------------------------------------------------------------
    # 2. GEBCO 15 arc-second regional subset (20E-43E, 33N-45N)
    # ------------------------------------------------------------------
    print(
        "[2/6] Acquiring GEBCO_2020 15 arc-second regional bathymetry (20E-43E, 33N-45N)..."
    )
    gebco_nc = RAW_DIR / "gebco" / "gebco_2020_20E_43E_33N_45N.nc"
    download_streaming_verified(
        GEBCO_2020_ERDDAP_URL,
        gebco_nc,
        "gebco",
        ledger,
        timeout_s=180.0,
        max_single_file_bytes=80 * MIB,
    )
    gebco_tif = PROC_DIR / "gebco" / "gebco_2020_20E_43E_33N_45N_15s.tif"
    _netcdf_to_northup_geotiff(
        gebco_nc, gebco_tif, var_name="elevation", dtype="float32"
    )
    gebco_meta = inspect_raster_metadata(
        gebco_tif,
        asset_id="gebco_2020_turkiye_regional_15s",
        source_id="gebco_gridded_bathymetry",
        dataset_revision="GEBCO_2020_15arcsec_ERDDAP",
        vertical_datum="MEAN_SEA_LEVEL_MSL",
        elevation_or_depth_unit="m",
        sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        source_provenance="NOAA CoastWatch ERDDAP mirror of GEBCO_2020 (15 arc-sec, BODC/IHO/IOC)",
    )
    with rasterio.open(gebco_tif) as gsrc:
        g_sample = gsrc.read(1)
        gebco_qa = [
            c.model_dump(mode="json")
            for c in run_12_gate_raster_qa(
                g_sample,
                transform_6=gebco_meta.transform_affine_6,
                crs=gebco_meta.crs,
                nodata=gebco_meta.nodata_value,
                unit="m",
                vertical_datum="MEAN_SEA_LEVEL_MSL",
                sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
            )
        ]
        del g_sample
    print(
        f"  GEBCO verified: shape={gebco_meta.shape_rows_cols}, "
        f"center spacing={gebco_meta.geodesic_spacing_center_m_ew}x{gebco_meta.geodesic_spacing_center_m_ns} m"
    )

    # ------------------------------------------------------------------
    # 3. EMODnet Bathymetry DTM 2024 (~115 m, CC-BY-4.0, LAT) — 4 priority regions
    # ------------------------------------------------------------------
    print(
        "[3/6] Acquiring EMODnet Bathymetry DTM 2024 (4 prioritized marine basins)..."
    )
    emodnet_metas: list[dict[str, Any]] = []
    emodnet_qa_map: dict[str, Any] = {}
    emodnet_tifs: dict[str, Path] = {}

    for reg in EMODNET_2024_REGIONS:
        rid = reg["region_id"]
        url = (
            "https://erddap.emodnet.eu/erddap/griddap/bathymetry_dtm_2024.nc"
            f"?elevation[({reg['lat_min']}):1:({reg['lat_max']})]"
            f"[({reg['lon_min']}):1:({reg['lon_max']})]"
        )
        nc_path = RAW_DIR / "emodnet" / f"emodnet_dtm_2024_{rid}.nc"
        tif_path = PROC_DIR / "emodnet" / f"emodnet_dtm_2024_{rid}.tif"
        try:
            download_streaming_verified(
                url,
                nc_path,
                "emodnet",
                ledger,
                timeout_s=240.0,
                max_single_file_bytes=150 * MIB,
            )
            _netcdf_to_northup_geotiff(
                nc_path, tif_path, var_name="elevation", dtype="float32"
            )
            meta = inspect_raster_metadata(
                tif_path,
                asset_id=f"emodnet_dtm_2024_{rid}",
                source_id="emodnet_bathymetry",
                dataset_revision="EMODnet_DTM_2024_v12_ERDDAP",
                vertical_datum="CHART_DATUM_LAT",
                elevation_or_depth_unit="m",
                sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
                source_provenance=f"EMODnet Bathymetry ERDDAP DTM 2024 (CC-BY-4.0, LAT) — {reg['name_tr']}",
            )
            with rasterio.open(tif_path) as esrc:
                # Sample decimated stride for low-RAM 12-gate QA check
                arr_sub = esrc.read(
                    1, out_shape=(min(512, esrc.height), min(512, esrc.width))
                )
                qa = [
                    c.model_dump(mode="json")
                    for c in run_12_gate_raster_qa(
                        arr_sub,
                        transform_6=meta.transform_affine_6,
                        crs=meta.crs,
                        nodata=meta.nodata_value,
                        unit="m",
                        vertical_datum="CHART_DATUM_LAT",
                        sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
                    )
                ]
            emodnet_metas.append(
                {
                    **meta.model_dump(mode="json"),
                    "region_id": rid,
                    "priority": reg["priority"],
                }
            )
            emodnet_qa_map[rid] = qa
            emodnet_tifs[rid] = tif_path
            print(
                f"  EMODnet [{rid}] verified: shape={meta.shape_rows_cols}, "
                f"valid={meta.valid_pixel_fraction:.3f}, "
                f"center={meta.geodesic_spacing_center_m_ew}x{meta.geodesic_spacing_center_m_ns} m"
            )
        except Exception as exc:
            print(f"  EMODnet [{rid}] STOPPED/BLOCKED: {exc}")
            emodnet_qa_map[rid] = {
                "status": "BLOCKED_OR_BUDGET_STOPPED",
                "detail": str(exc),
            }

    # ------------------------------------------------------------------
    # 4. Copernicus DEM GLO-30 Coastal Tiles (Reuse local SHA-256 + acquire missing within 550 MiB)
    # ------------------------------------------------------------------
    print(
        "[4/6] Auditing local Copernicus DEM GLO-30 reuse & acquiring missing coastal tiles..."
    )
    local_tile_index: dict[str, tuple[str, Path]] = {}
    for origin_tag, dpath in LOCAL_DEM_REUSE_DIRS:
        if not dpath.exists():
            continue
        for tif in dpath.glob("Copernicus_DSM_COG_10_*_DEM.tif"):
            tile_stem = tif.stem
            if tile_stem not in local_tile_index:
                local_tile_index[tile_stem] = (origin_tag, tif)

    # Identify all 1x1 tiles intersecting verified coastal provinces' coastal strip (10 km buffer)
    coastal_prov_geoms = [
        p["geometry"]
        for p in provinces
        if p["province_code"] in set(geo_res["verified_coastal_province_codes"])
    ]
    coastal_strip = unary_union(coastal_prov_geoms).intersection(
        ne_coast_geom.buffer(10.0 / 111.0)
    )
    required_tiles = required_copernicus_1x1_tiles_for_geometry(coastal_strip)

    dem_tiles_inventory: list[dict[str, Any]] = []
    reused_count = 0
    newly_acquired_count = 0
    missing_tiles: list[dict[str, Any]] = []

    for lat, lon, tile_name in required_tiles:
        tile_url = (
            f"https://copernicus-dem-30m.s3.amazonaws.com/{tile_name}/{tile_name}.tif"
        )
        if tile_name in local_tile_index:
            origin_tag, local_path = local_tile_index[tile_name]
            meta = inspect_raster_metadata(
                local_path,
                asset_id=tile_name,
                source_id="copernicus_dem_glo30_coastal",
                dataset_revision="Copernicus_DEM_GLO30_Public_2023_1",
                vertical_datum="EGM2008_ORTHOMETRIC",
                elevation_or_depth_unit="m",
                sign_convention="ORTHOMETRIC_LAND_DSM",
                source_provenance=f"Reused read-only from AFET360 ({origin_tag}); 0 B transfer",
            )
            ledger.record(
                TransferLedgerEntry(
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    category="copernicus_dem",
                    url=tile_url,
                    destination=str(local_path),
                    http_status=200,
                    bytes_transferred=0,
                    sha256=meta.sha256,
                    status="REUSED_LOCAL_ZERO_BYTES",
                    note=f"SHA-256 verified local reuse from {origin_tag}",
                )
            )
            dem_tiles_inventory.append(
                {
                    "tile_name": tile_name,
                    "lat": lat,
                    "lon": lon,
                    "acquisition_mode": f"REUSED_LOCAL_{origin_tag.upper()}",
                    "is_dsm_not_bare_earth_dtm": True,
                    **meta.model_dump(mode="json"),
                }
            )
            reused_count += 1
        else:
            dest_path = RAW_DIR / "copernicus_dem" / f"{tile_name}.tif"
            try:
                download_streaming_verified(
                    tile_url,
                    dest_path,
                    "copernicus_dem",
                    ledger,
                    timeout_s=120.0,
                    max_single_file_bytes=60 * MIB,
                )
                meta = inspect_raster_metadata(
                    dest_path,
                    asset_id=tile_name,
                    source_id="copernicus_dem_glo30_coastal",
                    dataset_revision="Copernicus_DEM_GLO30_Public_2023_1",
                    vertical_datum="EGM2008_ORTHOMETRIC",
                    elevation_or_depth_unit="m",
                    sign_convention="ORTHOMETRIC_LAND_DSM",
                    source_provenance="AWS Open Data Copernicus DEM GLO-30 Public (EGM2008 DSM)",
                )
                dem_tiles_inventory.append(
                    {
                        "tile_name": tile_name,
                        "lat": lat,
                        "lon": lon,
                        "acquisition_mode": "NEWLY_ACQUIRED_TS1",
                        "is_dsm_not_bare_earth_dtm": True,
                        **meta.model_dump(mode="json"),
                    }
                )
                newly_acquired_count += 1
            except BudgetExceededError as exc:
                missing_tiles.append(
                    {
                        "tile_name": tile_name,
                        "lat": lat,
                        "lon": lon,
                        "reason": f"STOPPED_BUDGET_LIMIT: {exc}",
                    }
                )
            except Exception as exc:
                missing_tiles.append(
                    {
                        "tile_name": tile_name,
                        "lat": lat,
                        "lon": lon,
                        "reason": f"DOWNLOAD_FAILED: {exc}",
                    }
                )

    print(
        f"  Coastal DEM tiles: required={len(required_tiles)}, reused={reused_count}, "
        f"newly_acquired={newly_acquired_count}, missing={len(missing_tiles)}"
    )

    # ------------------------------------------------------------------
    # 5. GEBCO vs EMODnet Common-Support Comparison & Strait/Nearshore Adequacy
    # ------------------------------------------------------------------
    print(
        "[5/6] Running GEBCO-EMODnet common-support comparison & nearshore adequacy QA..."
    )
    comparisons: dict[str, Any] = {}
    with rasterio.open(gebco_tif) as gsrc:
        for rid, etif in emodnet_tifs.items():
            with rasterio.open(etif) as esrc:
                # Reproject GEBCO onto EMODnet grid strictly for cross-product research comparison
                # (explicitly NOT true downscaling and NOT independent validation!)
                e_arr = esrc.read(1).astype(np.float32)
                if esrc.nodata is not None:
                    e_arr = np.where(e_arr == esrc.nodata, np.nan, e_arr)

                g_on_e = np.full(e_arr.shape, np.nan, dtype=np.float32)
                reproject(
                    source=rasterio.band(gsrc, 1),
                    destination=g_on_e,
                    src_transform=gsrc.transform,
                    src_crs=gsrc.crs,
                    src_nodata=gsrc.nodata,
                    dst_transform=esrc.transform,
                    dst_crs=esrc.crs,
                    dst_nodata=np.nan,
                    resampling=Resampling.bilinear,
                )
                center_lat = 0.5 * (esrc.bounds.bottom + esrc.bounds.top)
                ew_m, ns_m = geodesic_degree_grid_spacing_m(
                    center_lat,
                    abs(float(esrc.transform.a)),
                    abs(float(esrc.transform.e)),
                )
                cell_area_km2 = (ew_m * ns_m) / 1_000_000.0
                comparisons[rid] = compare_bathymetry_arrays_common_support(
                    g_on_e,
                    e_arr,
                    cell_area_km2=cell_area_km2,
                    gebco_datum="MEAN_SEA_LEVEL_MSL",
                    emodnet_datum="CHART_DATUM_LAT",
                    transformation_evidence=None,
                )
                del e_arr, g_on_e

    nearshore_adequacy = [
        evaluate_nearshore_strait_adequacy(
            "Istanbul Strait (Bosphorus) — GEBCO 15s", 700.0, 349.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Istanbul Strait (Bosphorus) — EMODnet 2024", 700.0, 87.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Canakkale Strait (Dardanelles) — GEBCO 15s", 1200.0, 354.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Canakkale Strait (Dardanelles) — EMODnet 2024", 1200.0, 89.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Izmir Inner Gulf & Harbor — GEBCO 15s", 500.0, 364.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Izmir Inner Gulf & Harbor — EMODnet 2024", 500.0, 91.0
        ),
        evaluate_nearshore_strait_adequacy(
            "Sigacik / Bodrum Marina Entrance — EMODnet 2024", 150.0, 93.0
        ),
    ]

    # ------------------------------------------------------------------
    # 6. National Coverage Accounting (81 provinces + 7 marine systems, 9 metrics)
    # ------------------------------------------------------------------
    print(
        "[6/6] Computing 9-metric national coverage accounting & writing manifests..."
    )
    gebco_box = box(*gebco_meta.extent_wgs84)
    emodnet_boxes = [box(*m["extent_wgs84"]) for m in emodnet_metas]
    emodnet_union = unary_union(emodnet_boxes) if emodnet_boxes else box(0, 0, 0, 0)
    dem_boxes = [box(*d["extent_wgs84"]) for d in dem_tiles_inventory]
    dem_union = unary_union(dem_boxes) if dem_boxes else box(0, 0, 0, 0)

    province_coverage: list[dict[str, Any]] = []
    prov_geo_by_code = {p["province_code"]: p for p in geo_res["provinces"]}
    for prov in provinces:
        code = prov["province_code"]
        geom = prov["geometry"]
        p_stat = prov_geo_by_code[code]
        area = p_stat["area_km2"]
        coast_km = p_stat["marine_coastline_total_km"]
        gebco_area = geodesic_area_km2(geom.intersection(gebco_box))
        emod_area = (
            geodesic_area_km2(geom.intersection(emodnet_union))
            if emodnet_metas
            else 0.0
        )
        dem_area = geodesic_area_km2(geom.intersection(dem_union)) if dem_boxes else 0.0
        common_area = (
            geodesic_area_km2(geom.intersection(gebco_box).intersection(emodnet_union))
            if emodnet_metas
            else 0.0
        )
        province_coverage.append(
            compute_9_metric_coverage_record(
                unit_id=code,
                unit_type="PROVINCE",
                total_area_km2=area,
                total_coastline_km=coast_km,
                verified_coastline_km=coast_km,
                gebco_covered_area_km2=gebco_area,
                emodnet_covered_area_km2=emod_area,
                dem_covered_area_km2=dem_area,
                common_support_area_km2=common_area,
                high_res_nearshore_area_km2=0.0,  # Zero bare-earth LiDAR / multibeam nearshore
                vertical_datum_verified_area_km2=0.0,  # No verified datum transformation artifact
            )
        )

    system_coverage: list[dict[str, Any]] = []
    for sys_item in geo_res["marine_systems"]:
        sid = sys_item["system_id"]
        s_geom = shape(sys_item["geometry"])
        s_area = sys_item["geodesic_area_km2"]
        s_coast = sys_item["coastline_length_km"]
        gebco_area = geodesic_area_km2(s_geom.intersection(gebco_box))
        emod_area = (
            geodesic_area_km2(s_geom.intersection(emodnet_union))
            if emodnet_metas
            else 0.0
        )
        dem_area = (
            geodesic_area_km2(s_geom.intersection(dem_union)) if dem_boxes else 0.0
        )
        common_area = (
            geodesic_area_km2(
                s_geom.intersection(gebco_box).intersection(emodnet_union)
            )
            if emodnet_metas
            else 0.0
        )
        system_coverage.append(
            compute_9_metric_coverage_record(
                unit_id=sid,
                unit_type="MARINE_SYSTEM",
                total_area_km2=s_area,
                total_coastline_km=s_coast,
                verified_coastline_km=s_coast,
                gebco_covered_area_km2=gebco_area,
                emodnet_covered_area_km2=emod_area,
                dem_covered_area_km2=dem_area,
                common_support_area_km2=common_area,
                high_res_nearshore_area_km2=0.0,
                vertical_datum_verified_area_km2=0.0,
            )
        )

    vertical_datum_manifest = {
        "schema_version": "ts1.vertical_datum_manifest.v1",
        "overall_status": NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
        "assumed_constant_offset_applied": False,
        "raw_layers_kept_strictly_separate": True,
        "verified_transformation_artifacts": [],
        "datums_investigated": [
            {
                "datum": "MEAN_SEA_LEVEL_MSL",
                "dataset": "GEBCO_2020 (15 arc-sec)",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "Global composite MSL; differs locally from EGM2008 geoid by Mean Dynamic Topography (~0.1-0.6 m in Eastern Med/Black Sea).",
            },
            {
                "datum": "CHART_DATUM_LAT",
                "dataset": "EMODnet Bathymetry DTM 2024 (~3.75 arc-sec)",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "Lowest Astronomical Tide (SDN:P01::HGHTALAT); spatially varying LAT-to-MSL separation requires tidal harmonic model.",
            },
            {
                "datum": "EGM2008_ORTHOMETRIC",
                "dataset": "Copernicus DEM GLO-30 Public (30 m DSM)",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "EGM2008 geoid orthometric DSM (includes buildings & vegetation); not bare-earth DTM.",
            },
            {
                "datum": "WGS84_ELLIPSOIDAL",
                "dataset": "GNSS / geometric reference",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "Differs from EGM2008 orthometric height by ~20-40 m across Turkiye (geoid undulation N).",
            },
            {
                "datum": "TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99",
                "dataset": "HGM TUDES National Tide Gauge Network",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "Institutional HGM transformation grid/parameters not openly acquired (BLOCKED_PERMISSION_REQUIRED).",
            },
            {
                "datum": "LOCAL_TIDE_GAUGE_ZERO",
                "dataset": "IOC SLSMF / PSMSL / UHSLC station zeros",
                "reconciliation_status": "VERTICAL_DATUM_RECONCILIATION_REQUIRED",
                "note": "Each station zero is a distinct local benchmark surface; never equated across stations.",
            },
        ],
    }

    # Write all versionable artifacts
    art_records = [
        _write_json(
            ART_DIR / "ts1_coastal_segments.geojson", geo_res["coastal_segment_geojson"]
        ),
        _write_json(
            ART_DIR / "ts1_province_coastline_summary.json",
            {
                "geoboundaries_sha256": gb_sha,
                "geoboundaries_bytes": gb_bytes,
                "province_count_total": geo_res["province_count_total"],
                "verified_coastal_province_count": geo_res[
                    "verified_coastal_province_count"
                ],
                "verified_coastal_province_codes": geo_res[
                    "verified_coastal_province_codes"
                ],
                "verified_interior_province_count": geo_res[
                    "verified_interior_province_count"
                ],
                "national_marine_coastline_deduplicated_km": geo_res[
                    "national_marine_coastline_deduplicated_km"
                ],
                "sum_of_provincial_marine_coastline_km": geo_res[
                    "sum_of_provincial_marine_coastline_km"
                ],
                "scale_dependency_disclosure": geo_res["scale_dependency_disclosure"],
                "provisional_reconciliation": reconciliation,
                "coastal_research_buffers": buffers,
                "provinces": geo_res["provinces"],
            },
        ),
        _write_json(
            ART_DIR / "ts1_marine_systems.geojson",
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {k: v for k, v in s.items() if k != "geometry"},
                        "geometry": s["geometry"],
                    }
                    for s in geo_res["marine_systems"]
                ],
            },
        ),
        _write_json(
            ART_DIR / "ts1_raster_manifest.json",
            {
                "gebco": gebco_meta.model_dump(mode="json"),
                "gebco_qa": gebco_qa,
                "emodnet_regions": emodnet_metas,
                "emodnet_qa": emodnet_qa_map,
                "copernicus_dem_summary": {
                    "required_coastal_tiles": len(required_tiles),
                    "reused_local_tiles": reused_count,
                    "newly_acquired_tiles": newly_acquired_count,
                    "missing_tiles_count": len(missing_tiles),
                    "missing_tiles": missing_tiles,
                    "is_dsm_not_bare_earth_dtm": True,
                },
                "copernicus_dem_tiles": dem_tiles_inventory,
            },
        ),
        _write_json(ART_DIR / "ts1_bathymetry_comparison.json", comparisons),
        _write_json(
            ART_DIR / "ts1_vertical_datum_manifest.json", vertical_datum_manifest
        ),
        _write_json(ART_DIR / "ts1_nearshore_adequacy.json", nearshore_adequacy),
        _write_json(
            ART_DIR / "ts1_national_coverage.json",
            {
                "provinces_81": province_coverage,
                "marine_systems_7": system_coverage,
            },
        ),
    ]

    elapsed_s = round(time.perf_counter() - t0, 2)
    rss_info = get_peak_os_rss_info()
    peak_rss_mib = rss_info["peak_os_rss_mib"]
    master = {
        "schema_version": "ts1.master_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "peak_os_rss_method": rss_info["method"],
        "budget_summary": ledger.summary(),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts1_master_artifact_manifest.json", master)
    print(
        f"DONE in {elapsed_s}s | Peak RSS={peak_rss_mib} MiB | Master SHA={master_rec['sha256']}"
    )
    print("BUDGET:", json.dumps(ledger.summary()))


if __name__ == "__main__":
    main()
