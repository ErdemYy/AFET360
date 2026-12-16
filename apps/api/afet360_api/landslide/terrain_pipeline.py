"""LS-3 Rize Eastern Black Sea Pilot Terrain Processing, Enrichment & National 90m Estimation Pipeline.

Processes the real acquired Copernicus DEM GLO-30 tiles (N40_00_E040_00, N41_00_E040_00),
derives all topographic and hydrological conditioning rasters in EPSG:32637 (30 m),
delineates watershed/divide-based slope units, enriches in-coverage Zenodo 15017591
landslide footprints with terrain + native-250m SoilGrids 2.0 covariates, and records
reproducible SHA-256 manifests and measured resource benchmarks.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import reproject
from shapely.geometry import MultiPolygon, Polygon, box  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]
from shapely.validation import make_valid  # type: ignore[import-untyped]

from .soilgrids_validation import (
    SOILGRIDS_DEPTHS,
    SOILGRIDS_PROPERTIES,
    SOILGRIDS_STATS,
    validate_soilgrids_pilot_directory,
)
from .terrain_factors import (
    circular_aspect_stats,
    compute_hydrological_indicators,
    compute_terrain_derivatives,
    delineate_watershed_slope_units,
)


def _peak_rss_bytes() -> int:
    """Return process peak resident set size in bytes with zero runtime overhead."""
    if os.name == "nt":
        import ctypes

        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        windll = getattr(ctypes, "windll", None)
        if windll is None:
            return 0
        k32 = windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_ulong,
        ]
        handle = k32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return int(counters.PeakWorkingSetSize)
        return 0
    import importlib

    res_mod = importlib.import_module("resource")
    return int(res_mod.getrusage(res_mod.RUSAGE_SELF).ru_maxrss) * 1024


RIZE_PILOT_BBOX_WGS84 = (40.40, 40.80, 41.00, 41.20)
RIZE_PROCESSING_CRS = "EPSG:32637"
TARGET_PIXEL_SIZE_M = 30.0
PROCESSING_BUFFER_M = (
    600.0  # 20 pixels to eliminate border convolution/hydrology edge artifacts
)
INSUFFICIENT_PIXEL_THRESHOLD = (
    4  # <4 30m pixels (3,600 m^2) flagged insufficient support
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _write_cog_float32(
    path: Path,
    arr: np.ndarray,
    transform: Any,
    crs: str,
    nodata: float = -9999.0,
) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = np.where(np.isfinite(arr), arr, nodata).astype(np.float32)
    profile = {
        "driver": "GTiff",
        "height": int(out.shape[0]),
        "width": int(out.shape[1]),
        "count": 1,
        "dtype": "float32",
        "crs": crs,
        "transform": transform,
        "nodata": nodata,
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
        "compress": "deflate",
        "predictor": 3,
        "zlevel": 6,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(out, 1)
        dst.build_overviews([2, 4, 8], Resampling.average)
        dst.update_tags(ns="rio_overview", resampling="average")

    valid = arr[np.isfinite(arr)]
    return {
        "file_name": path.name,
        "byte_size": int(path.stat().st_size),
        "sha256": _sha256_file(path),
        "crs": crs,
        "width": int(out.shape[1]),
        "height": int(out.shape[0]),
        "pixel_size_m": abs(float(transform.a)),
        "affine_transform": [round(float(x), 6) for x in transform[:6]],
        "nodata": nodata,
        "valid_pixel_count": int(valid.size),
        "total_pixel_count": int(arr.size),
        "valid_fraction": round(float(valid.size) / float(arr.size), 6),
        "min": round(float(valid.min()), 4) if valid.size else None,
        "mean": round(float(valid.mean()), 4) if valid.size else None,
        "max": round(float(valid.max()), 4) if valid.size else None,
    }


def read_esri_shapefile_polygons(
    shp_path: Path,
) -> list[tuple[int, Polygon | MultiPolygon]]:
    """Read ESRI Shapefile polygon records (types 5, 15, 25) with proper CW/CCW multi-ring handling."""
    data = shp_path.read_bytes()
    pos = 100
    records: list[tuple[int, Polygon | MultiPolygon]] = []
    while pos < len(data):
        rec_num, clen = struct.unpack(">ii", data[pos : pos + 8])
        pos += 8
        rec = data[pos : pos + clen * 2]
        pos += clen * 2
        stype = struct.unpack("<i", rec[:4])[0]
        if stype == 0:
            records.append((rec_num, Polygon()))
            continue
        num_parts, num_pts = struct.unpack("<ii", rec[36:44])
        parts = list(struct.unpack(f"<{num_parts}i", rec[44 : 44 + 4 * num_parts])) + [
            num_pts
        ]
        pts_off = 44 + 4 * num_parts
        pts = [
            struct.unpack("<dd", rec[pts_off + 16 * i : pts_off + 16 * (i + 1)])
            for i in range(num_pts)
        ]
        rings = [pts[parts[i] : parts[i + 1]] for i in range(num_parts)]
        if len(rings) == 1:
            geom: Polygon | MultiPolygon = Polygon(rings[0])
        else:

            def _signed_area(ring: list[tuple[float, float]]) -> float:
                return 0.5 * sum(
                    ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
                    for i in range(len(ring) - 1)
                )

            outers = [r for r in rings if _signed_area(r) < 0]
            holes = [r for r in rings if _signed_area(r) >= 0]
            if len(outers) == 1:
                geom = Polygon(outers[0], holes)
            elif len(outers) > 1:
                polys = [Polygon(o) for o in outers]
                if holes:
                    hmap: list[list[list[tuple[float, float]]]] = [[] for _ in outers]
                    for h in holes:
                        hp = Polygon(h)
                        for idx, op in enumerate(polys):
                            if op.contains(hp.representative_point()):
                                hmap[idx].append(h)
                                break
                    polys = [Polygon(o, hmap[idx]) for idx, o in enumerate(outers)]
                geom = MultiPolygon(polys)
            else:
                geom = Polygon(rings[0], rings[1:])
        records.append((rec_num, geom))
    return records


def run_rize_pilot_pipeline(
    *,
    raw_dem_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    zenodo_extracted_dir: Path,
    soilgrids_dir: Path,
    tile_manifest_path: Path,
) -> dict[str, Any]:
    """Execute the full deterministic LS-3 Rize pilot terrain, hydrology, slope-unit, and enrichment pipeline."""
    os.environ["GDAL_NUM_THREADS"] = "2"
    os.environ["OMP_NUM_THREADS"] = "2"
    t0 = time.perf_counter()

    tile_manifest = json.loads(tile_manifest_path.read_text(encoding="utf-8"))
    raw_paths = [raw_dem_dir / f"{t['tile_id']}.tif" for t in tile_manifest["tiles"]]
    parent_hashes = [t["sha256"] for t in tile_manifest["tiles"]]

    # 1. Project pilot AOI bbox to EPSG:32637 and build buffered + cropped 30m grids
    tf_wgs_to_utm = Transformer.from_crs(
        CRS.from_epsg(4326), CRS.from_user_input(RIZE_PROCESSING_CRS), always_xy=True
    )
    tf_utm_to_wgs = Transformer.from_crs(
        CRS.from_user_input(RIZE_PROCESSING_CRS), CRS.from_epsg(4326), always_xy=True
    )
    aoi_wgs = box(*RIZE_PILOT_BBOX_WGS84)
    aoi_utm = shapely_transform(tf_wgs_to_utm.transform, aoi_wgs)
    minx, miny, maxx, maxy = aoi_utm.bounds
    # Snap to 30m grid origin
    minx = math.floor(minx / TARGET_PIXEL_SIZE_M) * TARGET_PIXEL_SIZE_M
    miny = math.floor(miny / TARGET_PIXEL_SIZE_M) * TARGET_PIXEL_SIZE_M
    maxx = math.ceil(maxx / TARGET_PIXEL_SIZE_M) * TARGET_PIXEL_SIZE_M
    maxy = math.ceil(maxy / TARGET_PIXEL_SIZE_M) * TARGET_PIXEL_SIZE_M

    buf_px = int(PROCESSING_BUFFER_M / TARGET_PIXEL_SIZE_M)
    buf_minx = minx - PROCESSING_BUFFER_M
    buf_maxy = maxy + PROCESSING_BUFFER_M
    buf_width = int(round((maxx - minx) / TARGET_PIXEL_SIZE_M)) + 2 * buf_px
    buf_height = int(round((maxy - miny) / TARGET_PIXEL_SIZE_M)) + 2 * buf_px
    buf_transform = from_origin(
        buf_minx, buf_maxy, TARGET_PIXEL_SIZE_M, TARGET_PIXEL_SIZE_M
    )
    crop_transform = from_origin(minx, maxy, TARGET_PIXEL_SIZE_M, TARGET_PIXEL_SIZE_M)

    # Merge raw GLO-30 tiles in WGS84 and bilinear-reproject to buffered EPSG:32637 30m grid
    srcs = [rasterio.open(p) for p in raw_paths]
    try:
        mosaic, mosaic_tf = merge(srcs)
        mosaic_crs = srcs[0].crs
    finally:
        for s in srcs:
            s.close()

    dem_buf = np.full((buf_height, buf_width), np.nan, dtype=np.float32)
    reproject(
        source=mosaic[0].astype(np.float32),
        destination=dem_buf,
        src_transform=mosaic_tf,
        src_crs=mosaic_crs,
        dst_transform=buf_transform,
        dst_crs=RIZE_PROCESSING_CRS,
        resampling=Resampling.bilinear,
        dst_nodata=np.nan,
    )
    del mosaic

    # Load official Copernicus DEM GLO-30 Water Body Mask (WBM: 0=land, 1=ocean, 2=lake, 3=river)
    wbm_paths = [
        raw_dem_dir / f"{t['tile_id'].replace('_DEM', '_WBM')}.tif"
        for t in tile_manifest["tiles"]
    ]
    wbm_available = all(p.exists() for p in wbm_paths)
    wbm_buf: np.ndarray | None = None
    if wbm_available:
        wbm_srcs = [rasterio.open(p) for p in wbm_paths]
        try:
            wbm_mosaic, wbm_tf = merge(wbm_srcs)
            wbm_crs = wbm_srcs[0].crs
        finally:
            for ws in wbm_srcs:
                ws.close()
        wbm_buf = np.full((buf_height, buf_width), 255, dtype=np.uint8)
        reproject(
            source=wbm_mosaic[0].astype(np.uint8),
            destination=wbm_buf,
            src_transform=wbm_tf,
            src_crs=wbm_crs,
            dst_transform=buf_transform,
            dst_crs=RIZE_PROCESSING_CRS,
            resampling=Resampling.nearest,
            dst_nodata=255,
        )
        del wbm_mosaic

    # 2. Compute topographic & hydrological derivatives on buffered grid, then crop cleanly
    t_deriv = time.perf_counter()
    deriv_buf = compute_terrain_derivatives(dem_buf, TARGET_PIXEL_SIZE_M)
    t_deriv_s = round(time.perf_counter() - t_deriv, 3)

    t_hydro = time.perf_counter()
    if wbm_buf is not None:
        land_mask_buf = np.isfinite(dem_buf) & (wbm_buf == 0)
        water_mask_buf = np.isfinite(dem_buf) & np.isin(wbm_buf, [1, 2, 3])
        dem_land_buf = np.where(land_mask_buf, dem_buf, np.nan)
    else:
        land_mask_buf = np.isfinite(dem_buf) & (dem_buf > 0.0)
        water_mask_buf = np.isfinite(dem_buf) & (dem_buf <= 0.0)
        dem_land_buf = np.where(land_mask_buf, dem_buf, np.nan)
    hydro_buf = compute_hydrological_indicators(
        dem_land_buf,
        deriv_buf.slope_deg,
        TARGET_PIXEL_SIZE_M,
        channel_threshold_cells=100,
        run_depression_fill=True,
    )
    t_hydro_s = round(time.perf_counter() - t_hydro, 3)

    sl = slice(buf_px, buf_height - buf_px)
    sc = slice(buf_px, buf_width - buf_px)
    land_mask_crop = land_mask_buf[sl, sc]
    water_mask_crop = water_mask_buf[sl, sc]
    hydro_edge_crop = hydro_buf.hydro_edge_status[sl, sc]
    hydro_edge_counts_crop = {
        "nodata_or_water_excluded": int((hydro_edge_crop == 0).sum()),
        "interior_valid": int((hydro_edge_crop == 1).sum()),
        "upstream_coverage_uncertain": int((hydro_edge_crop == 2).sum()),
        "boundary_affected": int((hydro_edge_crop == 3).sum()),
        "hydrologically_unresolved": int((hydro_edge_crop == 4).sum()),
    }
    elev = deriv_buf.elevation[sl, sc]
    slope = deriv_buf.slope_deg[sl, sc]
    aspect = deriv_buf.aspect_deg[sl, sc]
    northness = deriv_buf.northness[sl, sc]
    eastness = deriv_buf.eastness[sl, sc]
    plan_curv = deriv_buf.plan_curvature[sl, sc]
    prof_curv = deriv_buf.profile_curvature[sl, sc]
    tri = deriv_buf.tri[sl, sc]
    tpi = deriv_buf.tpi[sl, sc]
    rel_relief = deriv_buf.relative_relief[sl, sc]
    cond_dem = hydro_buf.conditioned_dem[sl, sc]
    fdir = hydro_buf.flow_direction_d8[sl, sc]
    facc = hydro_buf.flow_accumulation_cells[sl, sc]
    sca = hydro_buf.sca_m2_per_m[sl, sc]
    twi = hydro_buf.twi[sl, sc]
    spi = hydro_buf.spi[sl, sc]
    drain_dist = hydro_buf.drainage_distance_m[sl, sc]
    drain_dens = hydro_buf.drainage_density_km_per_km2[sl, sc]

    # 3. Write COG-compatible GeoTIFF assets with SHA-256 provenance
    layer_specs = [
        ("elevation_dsm_30m", elev, "m", "DSM_ELEVATION"),
        ("slope_deg_30m", slope, "degrees", "TOPOGRAPHIC_CONDITIONING"),
        ("aspect_deg_30m", aspect, "degrees", "TOPOGRAPHIC_CONDITIONING"),
        ("northness_30m", northness, "dimensionless", "TOPOGRAPHIC_CONDITIONING"),
        ("eastness_30m", eastness, "dimensionless", "TOPOGRAPHIC_CONDITIONING"),
        ("plan_curvature_30m", plan_curv, "m^-1", "TOPOGRAPHIC_CONDITIONING"),
        ("profile_curvature_30m", prof_curv, "m^-1", "TOPOGRAPHIC_CONDITIONING"),
        ("tri_30m", tri, "m", "TOPOGRAPHIC_CONDITIONING"),
        ("tpi_30m", tpi, "m", "TOPOGRAPHIC_CONDITIONING"),
        ("relative_relief_5x5_30m", rel_relief, "m", "TOPOGRAPHIC_CONDITIONING"),
        ("conditioned_dem_30m", cond_dem, "m", "HYDROLOGICAL_CONDITIONED_DSM"),
        ("flow_accumulation_d8_30m", facc, "cells", "HYDROLOGICAL_INDICATOR"),
        ("sca_30m", sca, "m^2/m", "HYDROLOGICAL_INDICATOR"),
        ("twi_30m", twi, "ln(m)", "HYDROLOGICAL_INDICATOR"),
        ("spi_30m", spi, "m^2/m", "HYDROLOGICAL_INDICATOR"),
        ("drainage_distance_30m", drain_dist, "m", "HYDROLOGICAL_INDICATOR"),
        ("drainage_density_30m", drain_dens, "km/km^2", "HYDROLOGICAL_INDICATOR"),
    ]
    assets_meta: list[dict[str, Any]] = []
    total_processed_bytes = 0
    for layer_id, arr, unit, sci_class in layer_specs:
        meta = _write_cog_float32(
            processed_dir / f"{layer_id}.cog.tif",
            arr,
            crop_transform,
            RIZE_PROCESSING_CRS,
        )
        meta.update(
            {
                "asset_id": f"rize_ebs_pilot_v1_{layer_id}",
                "dataset_id": "copernicus_dem_glo30_public",
                "unit": unit,
                "scientific_classification": sci_class,
                "parent_asset_hashes": parent_hashes,
                "source_crs": "EPSG:4326",
                "processing_crs": RIZE_PROCESSING_CRS,
                "display_crs": "EPSG:4326",
                "vertical_datum": "EGM2008 (EPSG:3855)",
                "resampling_method": "bilinear (elevation DSM) -> native 30m projected derivation",
                "license": "Copernicus DEM Licence (open, attribution required)",
                "created_at_utc": datetime.now(UTC).isoformat(),
            }
        )
        total_processed_bytes += meta["byte_size"]
        assets_meta.append(meta)

    # 4. Delineate candidate watershed/divide-based slope units with full LS-3R QA
    t_su = time.perf_counter()
    unit_raster, slope_units, su_qa = delineate_watershed_slope_units(
        fdir=fdir,
        acc=facc,
        slope_deg=slope,
        aspect_deg=aspect,
        elevation=elev,
        transform=crop_transform,
        eligible_land_mask=land_mask_crop if wbm_available else None,
        water_mask=water_mask_crop if wbm_available else None,
        drainage_threshold_cells=400,
        min_unit_area_km2=0.05,
        max_unit_area_km2=5.0,
    )
    t_su_s = round(time.perf_counter() - t_su, 3)
    su_by_label = {u["numeric_label"]: u for u in slope_units}

    # Save slope units GeoJSON (WGS84 for display/inspection)
    su_features = []
    for u in slope_units:
        geom_wgs = shapely_transform(tf_utm_to_wgs.transform, u["geom_utm"])
        props = {k: v for k, v in u.items() if k != "geom_utm"}
        su_features.append(
            {
                "type": "Feature",
                "id": u["unit_id"],
                "geometry": geom_wgs.__geo_interface__,
                "properties": props,
            }
        )
    su_geojson_path = processed_dir / "rize_pilot_slope_units_v1.geojson"
    su_geojson_path.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "metadata": su_qa,
                "features": su_features,
            }
        ),
        encoding="utf-8",
    )
    su_geojson_sha256 = _sha256_file(su_geojson_path)
    total_processed_bytes += int(su_geojson_path.stat().st_size)

    # 5. Cross-validate SoilGrids 2.0 zero-coded pixels against official WBM vs elevation heuristic
    with rasterio.open(soilgrids_dir / "clay_0-5cm_mean.tif") as sg_ref:
        sg_shape = (sg_ref.height, sg_ref.width)
        sg_tf = sg_ref.transform
        sg_crs = sg_ref.crs
    dem_on_sg = np.full(sg_shape, np.nan, dtype=np.float32)
    reproject(
        source=elev,
        destination=dem_on_sg,
        src_transform=crop_transform,
        src_crs=RIZE_PROCESSING_CRS,
        dst_transform=sg_tf,
        dst_crs=sg_crs,
        resampling=Resampling.nearest,
        dst_nodata=np.nan,
    )
    candidate_sea_mask = np.isfinite(dem_on_sg) & (dem_on_sg <= 0.0)
    sg_validation_no_mask = validate_soilgrids_pilot_directory(soilgrids_dir)
    sg_validation_candidate = validate_soilgrids_pilot_directory(
        soilgrids_dir,
        candidate_water_mask=candidate_sea_mask,
        mask_source="copernicus_dem_glo30_elevation_le_0m_heuristic",
    )
    sg_validation_wbm = None
    if wbm_available and wbm_buf is not None:
        wbm_on_sg = np.full(sg_shape, 255, dtype=np.uint8)
        reproject(
            source=wbm_buf[sl, sc],
            destination=wbm_on_sg,
            src_transform=crop_transform,
            src_crs=RIZE_PROCESSING_CRS,
            dst_transform=sg_tf,
            dst_crs=sg_crs,
            resampling=Resampling.nearest,
            dst_nodata=255,
        )
        sg_validation_wbm = validate_soilgrids_pilot_directory(
            soilgrids_dir,
            official_wbm_array=wbm_on_sg,
            mask_source="copernicus_dem_glo30_official_wbm",
        )

    # Load native 250m SoilGrids arrays for footprint enrichment (NO 30m resampling!)
    sg_arrays: dict[tuple[str, str, str], np.ndarray] = {}
    for prop in SOILGRIDS_PROPERTIES:
        scale = float(SOILGRIDS_PROPERTIES[prop]["scale_factor"])
        for depth in SOILGRIDS_DEPTHS:
            for stat_name in SOILGRIDS_STATS:
                with rasterio.open(
                    soilgrids_dir / f"{prop}_{depth}_{stat_name}.tif"
                ) as ds:
                    sg_arrays[(prop, depth, stat_name)] = (
                        ds.read(1).astype(np.float32) * scale
                    )

    sg_valid_mask = (
        sg_arrays[("clay", "0-5cm", "mean")]
        + sg_arrays[("sand", "0-5cm", "mean")]
        + sg_arrays[("silt", "0-5cm", "mean")]
    ) > 0.0

    # 6. Enrich ONLY real Zenodo footprints inside the Rize pilot DEM coverage
    t_enr = time.perf_counter()
    enriched_records: list[dict[str, Any]] = []
    total_zenodo_footprints = 0
    in_coverage_count = 0
    out_of_coverage_count = 0
    insufficient_support_count = 0
    episode_breakdown: dict[str, dict[str, int]] = {}

    for shp in sorted(zenodo_extracted_dir.rglob("*_poly.shp")):
        ep = shp.parent.name
        prj_wkt = shp.with_suffix(".prj").read_text(encoding="utf-8")
        src_crs = CRS.from_wkt(prj_wkt)
        tf_to_wgs = (
            Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)
            if src_crs != CRS.from_epsg(4326)
            else None
        )
        tf_to_utm = (
            Transformer.from_crs(
                src_crs, CRS.from_user_input(RIZE_PROCESSING_CRS), always_xy=True
            )
            if src_crs != CRS.from_user_input(RIZE_PROCESSING_CRS)
            else None
        )
        polys = read_esri_shapefile_polygons(shp)
        ep_in = 0
        ep_out = 0
        for rec_num, g_raw in polys:
            total_zenodo_footprints += 1
            g_wgs = (
                shapely_transform(tf_to_wgs.transform, g_raw) if tf_to_wgs else g_raw
            )
            if not g_wgs.is_valid:
                g_wgs = make_valid(g_wgs)
            if not g_wgs.intersects(aoi_wgs):
                out_of_coverage_count += 1
                ep_out += 1
                continue

            in_coverage_count += 1
            ep_in += 1
            g_utm = (
                shapely_transform(tf_to_utm.transform, g_raw) if tf_to_utm else g_raw
            )
            if not g_utm.is_valid:
                g_utm = make_valid(g_utm)
            area_m2 = float(g_utm.area)
            # Windowed raster mask in EPSG:32637
            gx0, gy0, gx1, gy1 = g_utm.bounds
            c0 = max(0, int(math.floor((gx0 - minx) / TARGET_PIXEL_SIZE_M)))
            c1 = min(
                elev.shape[1], int(math.ceil((gx1 - minx) / TARGET_PIXEL_SIZE_M)) + 1
            )
            r0 = max(0, int(math.floor((maxy - gy1) / TARGET_PIXEL_SIZE_M)))
            r1 = min(
                elev.shape[0], int(math.ceil((maxy - gy0) / TARGET_PIXEL_SIZE_M)) + 1
            )

            win_h = max(0, r1 - r0)
            win_w = max(0, c1 - c0)
            px_area = TARGET_PIXEL_SIZE_M * TARGET_PIXEL_SIZE_M
            nominal_area_equiv_px = round(area_m2 / px_area, 4)
            intersecting_px = 0
            valid_px = 0
            area_weighted_eff_px = 0.0
            cov_frac = 0.0
            nodata_frac = 1.0
            feat_stats: dict[str, float | None] = {}
            point_stats: dict[str, float | None] = {}
            su_agg: dict[str, Any] = {}

            if win_h > 0 and win_w > 0:
                win_tf = from_origin(
                    minx + c0 * TARGET_PIXEL_SIZE_M,
                    maxy - r0 * TARGET_PIXEL_SIZE_M,
                    TARGET_PIXEL_SIZE_M,
                    TARGET_PIXEL_SIZE_M,
                )
                mask = ~geometry_mask(
                    [g_utm.__geo_interface__],
                    out_shape=(win_h, win_w),
                    transform=win_tf,
                    all_touched=True,
                )
                # Exact fractional pixel-overlap weights per intersecting cell
                rr_idx, cc_idx = np.nonzero(mask)
                weights = np.zeros(len(rr_idx), dtype=np.float64)
                for k_idx, (lr, lc) in enumerate(zip(rr_idx, cc_idx, strict=True)):
                    px_x0 = minx + (c0 + int(lc)) * TARGET_PIXEL_SIZE_M
                    px_y1 = maxy - (r0 + int(lr)) * TARGET_PIXEL_SIZE_M
                    pbox = box(
                        px_x0,
                        px_y1 - TARGET_PIXEL_SIZE_M,
                        px_x0 + TARGET_PIXEL_SIZE_M,
                        px_y1,
                    )
                    weights[k_idx] = float(g_utm.intersection(pbox).area) / px_area

                pos_w = weights > 1e-9
                rr_idx = rr_idx[pos_w]
                cc_idx = cc_idx[pos_w]
                weights = weights[pos_w]
                intersecting_px = int(len(weights))

                el_v = elev[r0 + rr_idx, c0 + cc_idx]
                finite_el = np.isfinite(el_v)
                valid_px = int(finite_el.sum())
                area_weighted_eff_px = round(float(weights[finite_el].sum()), 4)
                valid_overlap_m2 = float(weights[finite_el].sum()) * px_area
                cov_frac = (
                    round(min(1.0, valid_overlap_m2 / area_m2), 4)
                    if area_m2 > 0
                    else 0.0
                )
                nodata_frac = round(max(0.0, 1.0 - cov_frac), 4)

                def _wmean_or_none(arr_2d: np.ndarray) -> float | None:
                    vals = arr_2d[r0 + rr_idx, c0 + cc_idx]
                    ok = np.isfinite(vals)
                    w_ok = weights[ok]
                    w_sum = float(w_ok.sum())
                    if w_sum <= 0.0:
                        return None
                    return round(float(np.dot(vals[ok], w_ok) / w_sum), 4)

                asp_mean, asp_var = circular_aspect_stats(
                    aspect[r0 + rr_idx, c0 + cc_idx]
                )
                feat_stats = {
                    "elevation_mean_m": _wmean_or_none(elev),
                    "slope_mean_deg": _wmean_or_none(slope),
                    "aspect_circular_mean_deg": asp_mean,
                    "aspect_circular_variance": asp_var,
                    "plan_curvature_mean": _wmean_or_none(plan_curv),
                    "profile_curvature_mean": _wmean_or_none(prof_curv),
                    "tri_mean_m": _wmean_or_none(tri),
                    "tpi_mean_m": _wmean_or_none(tpi),
                    "relative_relief_mean_m": _wmean_or_none(rel_relief),
                    "twi_mean": _wmean_or_none(twi),
                    "spi_mean": _wmean_or_none(spi),
                    "drainage_distance_chamfer_mean_m": _wmean_or_none(drain_dist),
                }

                # Separate point-sample semantics at representative point
                rp_utm = g_utm.representative_point()
                rp_c = int((rp_utm.x - minx) / TARGET_PIXEL_SIZE_M)
                rp_r = int((maxy - rp_utm.y) / TARGET_PIXEL_SIZE_M)
                if 0 <= rp_r < elev.shape[0] and 0 <= rp_c < elev.shape[1]:
                    point_stats = {
                        "elevation_m": round(float(elev[rp_r, rp_c]), 4)
                        if np.isfinite(elev[rp_r, rp_c])
                        else None,
                        "slope_deg": round(float(slope[rp_r, rp_c]), 4)
                        if np.isfinite(slope[rp_r, rp_c])
                        else None,
                        "twi": round(float(twi[rp_r, rp_c]), 4)
                        if np.isfinite(twi[rp_r, rp_c])
                        else None,
                    }
                    su_lbl = int(unit_raster[rp_r, rp_c])
                    if su_lbl in su_by_label:
                        su_row = su_by_label[su_lbl]
                        su_agg = {
                            "candidate_slope_unit_id": su_row["unit_id"],
                            "unit_area_km2": su_row["area_km2"],
                            "unit_slope_mean_deg": su_row["slope_mean_deg"],
                            "unit_relief_m": su_row["relief_m"],
                        }

            insuff = area_weighted_eff_px < float(INSUFFICIENT_PIXEL_THRESHOLD)
            if insuff:
                insufficient_support_count += 1

            # Native 250m SoilGrids sampling at footprint centroid (no 30m resampling)
            cent = g_wgs.representative_point()
            sg_col = int((cent.x - sg_tf.c) / sg_tf.a)
            sg_row = int((cent.y - sg_tf.f) / sg_tf.e)
            sg_sample: dict[str, float | None] = {}
            sg_support = "OUT_OF_SOILGRIDS_VALID_MASK"
            if (
                0 <= sg_row < sg_shape[0]
                and 0 <= sg_col < sg_shape[1]
                and bool(sg_valid_mask[sg_row, sg_col])
            ):
                sg_support = "NATIVE_250M_SINGLE_CELL_REPRESENTATIVE_POINT"
                for prop in SOILGRIDS_PROPERTIES:
                    for depth in SOILGRIDS_DEPTHS:
                        for stat_name in SOILGRIDS_STATS:
                            key = f"sg_{prop}_{depth.replace('-', '_')}_{stat_name.replace('.', '')}"
                            sg_sample[key] = round(
                                float(
                                    sg_arrays[(prop, depth, stat_name)][sg_row, sg_col]
                                ),
                                4,
                            )

            enriched_records.append(
                {
                    "record_id": f"zenodo_15017591_{ep}_{rec_num:05d}",
                    "episode": ep,
                    "footprint_area_m2": round(area_m2, 2),
                    "dem_pixel_area_m2": px_area,
                    "nominal_area_equivalent_pixels": nominal_area_equiv_px,
                    "intersecting_raster_pixels": intersecting_px,
                    "valid_intersecting_pixels": valid_px,
                    "area_weighted_effective_pixel_support": area_weighted_eff_px,
                    "terrain_coverage_fraction": cov_frac,
                    "nodata_fraction": nodata_frac,
                    "insufficient_pixel_support": insuff,
                    "training_ready_claimed": False,
                    "footprint_area_weighted_features": feat_stats,
                    "point_sample_features": point_stats,
                    "slope_unit_aggregate_features": su_agg,
                    "soilgrids_sampling_method": sg_support,
                    "soilgrids_native_resolution_m": 250,
                    "soilgrids_features": sg_sample,
                }
            )
        episode_breakdown[ep] = {
            "total_footprints": len(polys),
            "in_rize_pilot_coverage": ep_in,
            "out_of_pilot_coverage": ep_out,
        }
    t_enr_s = round(time.perf_counter() - t_enr, 3)

    enrichment_path = processed_dir / "rize_pilot_footprint_enrichment_v1.json"
    enrichment_path.write_text(
        json.dumps(
            {
                "pilot_id": "rize_ebs_pilot_v1",
                "total_zenodo_footprints": total_zenodo_footprints,
                "in_pilot_coverage_count": in_coverage_count,
                "out_of_pilot_coverage_count": out_of_coverage_count,
                "out_of_coverage_policy": "STRICTLY_EXCLUDED_NEVER_ZERO_FILLED",
                "insufficient_pixel_support_threshold": INSUFFICIENT_PIXEL_THRESHOLD,
                "insufficient_pixel_support_count": insufficient_support_count,
                "episode_breakdown": episode_breakdown,
                "records": enriched_records,
            }
        ),
        encoding="utf-8",
    )
    enrichment_sha256 = _sha256_file(enrichment_path)
    total_processed_bytes += int(enrichment_path.stat().st_size)

    peak_ram_bytes = _peak_rss_bytes()
    total_wall_s = round(time.perf_counter() - t0, 3)

    # 7. National 90m screening architecture cost estimate (separated from measured pilot!)
    pilot_area_km2 = round((maxx - minx) * (maxy - miny) / 1_000_000.0, 2)
    turkey_area_km2 = 783_562.0
    # At 90m (9x fewer pixels per km^2 than 30m), national pixels ~ (783562 / pilot_area) / 9
    scale_factor_90m = (turkey_area_km2 / pilot_area_km2) / 9.0
    national_90m_estimate = {
        "classification": "THEORETICAL_ESTIMATE_NOT_EXECUTED_IN_LS3",
        "target_resolution_m": 90.0,
        "national_turkey_area_km2": turkey_area_km2,
        "estimated_glo90_tile_count": 115,
        "estimated_raw_dem_storage_gib": 0.95,
        "estimated_derived_layer_count": 17,
        "estimated_processed_cog_storage_gib": round(
            (total_processed_bytes / (1024**3)) * scale_factor_90m, 2
        ),
        "estimated_cpu_time_minutes_2_threads": round(
            (total_wall_s * scale_factor_90m) / 60.0, 1
        ),
        "recommended_chunk_size_px": "2048x2048 with 20-px overlap buffer",
        "recommended_peak_ram_gib": 1.5,
        "processing_order": "UTM Zone 35N -> 36N -> 37N -> 38N (or basin-grouped HydroBASINS L6)",
        "checkpoint_recovery": "Per-tile / per-basin SHA-256 manifest idempotent resume",
        "parallelism_policy": "CPU-only, max 2 threads per worker, sequential tile queue",
    }

    summary = {
        "pilot_id": "rize_ebs_pilot_v1",
        "pilot_bbox_wgs84": list(RIZE_PILOT_BBOX_WGS84),
        "processing_crs": RIZE_PROCESSING_CRS,
        "grid_shape": [int(elev.shape[0]), int(elev.shape[1])],
        "pilot_area_km2": pilot_area_km2,
        "measured_benchmark": {
            "total_wall_seconds": total_wall_s,
            "terrain_derivatives_seconds": t_deriv_s,
            "hydrology_seconds": t_hydro_s,
            "slope_units_seconds": t_su_s,
            "enrichment_seconds": t_enr_s,
            "peak_rss_mib": round(peak_ram_bytes / (1024 * 1024), 2),
            "peak_rss_measured": peak_ram_bytes > 0,
            "total_processed_disk_mib": round(total_processed_bytes / (1024 * 1024), 2),
            "within_1gib_disk_budget": total_processed_bytes <= 1024**3,
            "within_2gib_ram_budget": peak_ram_bytes <= 2 * (1024**3),
        },
        "hydrology_summary": {
            "land_mask_source": "copernicus_dem_glo30_official_wbm"
            if wbm_available
            else "elevation_gt_0m_heuristic",
            "drainage_distance_method": hydro_buf.drainage_distance_method,
            "flow_accumulation_complexity": "O(N log N) elevation sort + O(N) D8 pass",
            "filled_cell_count": hydro_buf.filled_cell_count,
            "max_fill_depth_m": hydro_buf.max_fill_depth_m,
            "channel_cell_count": hydro_buf.channel_cell_count,
            "channel_threshold_cells": hydro_buf.channel_threshold_cells,
            "hydro_edge_status_counts": hydro_edge_counts_crop,
        },
        "slope_unit_qa": {
            **su_qa,
            "geojson_file": su_geojson_path.name,
            "geojson_sha256": su_geojson_sha256,
        },
        "enrichment_summary": {
            "total_zenodo_footprints": total_zenodo_footprints,
            "in_pilot_coverage_count": in_coverage_count,
            "out_of_pilot_coverage_count": out_of_coverage_count,
            "insufficient_pixel_support_count": insufficient_support_count,
            "episode_breakdown": episode_breakdown,
            "enrichment_file": enrichment_path.name,
            "enrichment_sha256": enrichment_sha256,
        },
        "soilgrids_dem_mask_cross_check": {
            "without_independent_mask": {
                "valid_soil_pixels": sg_validation_no_mask.rasters[
                    0
                ].valid_soil_pixel_count,
                "verified_water_pixels": sg_validation_no_mask.rasters[
                    0
                ].verified_water_pixel_count,
                "candidate_water_pixels": sg_validation_no_mask.rasters[
                    0
                ].candidate_water_pixel_count,
                "unresolved_zero_coded_pixels": sg_validation_no_mask.rasters[
                    0
                ].unresolved_zero_coded_pixel_count,
            },
            "with_elevation_le_0_candidate_heuristic": {
                "valid_soil_pixels": sg_validation_candidate.rasters[
                    0
                ].valid_soil_pixel_count,
                "verified_water_pixels": sg_validation_candidate.rasters[
                    0
                ].verified_water_pixel_count,
                "candidate_water_pixels": sg_validation_candidate.rasters[
                    0
                ].candidate_water_pixel_count,
                "unresolved_zero_coded_pixels": sg_validation_candidate.rasters[
                    0
                ].unresolved_zero_coded_pixel_count,
            },
            "with_official_glo30_wbm": (
                {
                    "valid_soil_pixels": sg_validation_wbm.rasters[
                        0
                    ].valid_soil_pixel_count,
                    "verified_water_pixels": sg_validation_wbm.rasters[
                        0
                    ].verified_water_pixel_count,
                    "verified_land_zero_coded_pixels": sg_validation_wbm.rasters[
                        0
                    ].verified_land_zero_coded_pixel_count,
                    "unresolved_zero_coded_pixels": sg_validation_wbm.rasters[
                        0
                    ].unresolved_zero_coded_pixel_count,
                    "wbm_water_class_breakdown": sg_validation_wbm.wbm_water_class_breakdown,
                    "quantile_all_passed": all(
                        q.quantile_order_valid
                        for q in sg_validation_wbm.quantile_checks
                    ),
                    "texture_closure_all_passed": all(
                        t.closure_within_tolerance
                        for t in sg_validation_wbm.texture_closure_checks
                    ),
                }
                if sg_validation_wbm is not None
                else None
            ),
        },
        "derived_assets_count": len(assets_meta),
        "derived_assets": assets_meta,
        "national_90m_estimate": national_90m_estimate,
    }
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "rize_pilot_pipeline_manifest.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary
