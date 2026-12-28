"""TSUNAMI-1R: Scientific Geography & Raster QA Hardening Pipeline.

Implements:
1. True windowed pixel-mask coverage accounting (never bbox-only):
   - raster_envelope_coverage (bbox only, explicitly labeled)
   - valid_raster_pixel_coverage (finite non-NoData)
   - valid_marine_pixel_coverage (finite non-NoData & elevation < 0.0 m; excludes GEBCO land)
   - valid_land_pixel_coverage (Copernicus DEM GLO-30 finite non-NoData land pixels)
   - common_valid_support (GEBCO < 0 m AND EMODnet valid < 0 m on common grid)
   - nearshore_support, domain_coverage, observational_support
   - Proper physical denominators: province land area for land/DEM, province 10 km sea-side
     coastal buffer for marine bathymetry (NOT_APPLICABLE for 53 interior provinces), and
     actual valid marine pixel area separated from provisional research envelope for all
     7 marine systems (especially narrow Bosphorus & Dardanelles straits).
2. Coastline geometry QA:
   - Preserves 28 coastal provinces & 8,933.968 km baseline (scale-dependent)
   - Tolerance sensitivity analysis (0.01, 0.02, 0.03, 0.05 deg)
   - Multi-UTM zone metric coastal buffers (1, 5, 10 km) split into land-side & sea-side
3. Real Peak OS RSS measurement (64-bit Windows GetProcessMemoryInfo / POSIX; never 0.0 MiB)
4. Remaining Black Sea Copernicus DEM GLO-30 tiles under separate TSUNAMI-1R ledger (<= 450 MiB)
   without re-downloading existing 34 tiles; compares old vs new required tile lists.
5. Vertical datum & open-license nearshore DTM/bathymetry feasibility audit; preserves
   NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds as window_from_bounds
from shapely.geometry import box, shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    GIB,
    MIB,
    BudgetExceededError,
    TsunamiBudgetLedger,
    compute_file_sha256,
    configure_cpu_thread_limits,
    download_streaming_verified,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.coastal_geography import (  # noqa: E402
    build_split_coastal_buffers,
    classify_province_boundaries,
    compute_hardened_coverage_record,
    evaluate_coastline_tolerance_sensitivity,
    geodesic_area_km2,
    load_geoboundaries_tur_adm1,
    reconcile_provisional_coastal_provinces,
    required_copernicus_1x1_tiles_for_geometry,
)
from afet360_api.tsunami.raster_qa import (  # noqa: E402
    NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
    geodesic_degree_grid_spacing_m,
    inspect_raster_metadata,
)
from afet360_api.tsunami.readiness import TURKIYE_COASTAL_PROVINCE_CODES  # noqa: E402
from tsunami_ts1_pipeline import (  # noqa: E402
    ART_DIR,
    GEOBOUNDARIES_PATH,
    LOCAL_DEM_REUSE_DIRS,
    PROC_DIR,
    RAW_DIR,
    TS1_DIR,
    _load_shapefile_zip_clipped,
    _write_json,
)

TS1R_DEM_BUDGET_BYTES = 450 * MIB
TS1R_LIMITS = {
    "ts1r_dem_completion": TS1R_DEM_BUDGET_BYTES,
    "total_transfer": TS1R_DEM_BUDGET_BYTES,
    "new_disk": 5 * GIB,
}


def _row_cell_areas_km2(
    transform: Any, height: int, width: int
) -> np.ndarray:
    """Compute exact WGS84 geodesic cell area (km^2) per row for a geographic raster."""
    dx = abs(float(transform.a))
    dy = abs(float(transform.e))
    # Top edge + (row + 0.5) * e
    rows = np.arange(height, dtype=np.float64)
    lats = float(transform.f) + (rows + 0.5) * float(transform.e)
    # Sample at 3 latitudes and interpolate smoothly (exact to <0.001% over Turkey latitudes)
    lat_min = float(np.min(lats))
    lat_max = float(np.max(lats))
    if abs(lat_max - lat_min) < 1e-6:
        ew, ns = geodesic_degree_grid_spacing_m(lat_min, dx, dy)
        return np.full((height, 1), (ew * ns) / 1_000_000.0, dtype=np.float64)
    sample_lats = np.linspace(lat_min, lat_max, min(17, max(3, height)))
    sample_areas = []
    for slat in sample_lats:
        ew, ns = geodesic_degree_grid_spacing_m(float(slat), dx, dy)
        sample_areas.append((ew * ns) / 1_000_000.0)
    interp = np.interp(lats, sample_lats, sample_areas)
    return interp.reshape((height, 1))


def _windowed_raster_mask_areas_km2(
    tif_path: Path,
    geom: Any,
    *,
    count_marine_lt_zero: bool = True,
    count_land_ge_zero: bool = False,
) -> dict[str, float]:
    """Evaluate valid pixel, valid marine (<0 m), and valid land (>=0 m) area in km^2
    strictly inside ``geom`` using a windowed read (low RSS).
    """
    if geom is None or geom.is_empty:
        return {"valid_all_km2": 0.0, "valid_marine_km2": 0.0, "valid_land_km2": 0.0}

    with rasterio.open(tif_path) as src:
        rbox = box(src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top)
        inter = geom.intersection(rbox)
        if inter.is_empty:
            return {"valid_all_km2": 0.0, "valid_marine_km2": 0.0, "valid_land_km2": 0.0}

        minx, miny, maxx, maxy = inter.bounds
        win = window_from_bounds(minx, miny, maxx, maxy, transform=src.transform)
        win = win.round_offsets().round_lengths()
        # Clamp window to raster bounds
        col_off = max(0, int(win.col_off))
        row_off = max(0, int(win.row_off))
        w = min(src.width - col_off, int(win.width) + 1)
        h = min(src.height - row_off, int(win.height) + 1)
        if w <= 0 or h <= 0:
            return {"valid_all_km2": 0.0, "valid_marine_km2": 0.0, "valid_land_km2": 0.0}

        win_clamped = rasterio.windows.Window(col_off, row_off, w, h)
        win_transform = src.window_transform(win_clamped)
        arr = src.read(1, window=win_clamped)
        nodata = src.nodata

        # True for pixels inside geometry (invert=True)
        in_geom = geometry_mask(
            [inter],
            out_shape=(h, w),
            transform=win_transform,
            invert=True,
            all_touched=False,
        )
        valid = in_geom & np.isfinite(arr)
        if nodata is not None and math.isfinite(float(nodata)):
            valid &= arr != float(nodata)

        row_areas = _row_cell_areas_km2(win_transform, h, w)
        valid_all = float(np.sum(np.count_nonzero(valid, axis=1) * row_areas[:, 0]))
        valid_marine = 0.0
        valid_land = 0.0
        if count_marine_lt_zero:
            marine = valid & (arr < 0.0)
            valid_marine = float(
                np.sum(np.count_nonzero(marine, axis=1) * row_areas[:, 0])
            )
        if count_land_ge_zero:
            land = valid & (arr >= 0.0)
            valid_land = float(np.sum(np.count_nonzero(land, axis=1) * row_areas[:, 0]))

        return {
            "valid_all_km2": round(valid_all, 3),
            "valid_marine_km2": round(valid_marine, 3),
            "valid_land_km2": round(valid_land, 3),
        }


def _evaluate_emodnet_and_common_support_km2(
    emodnet_tifs: list[Path],
    gebco_tif: Path,
    geom: Any,
) -> dict[str, float]:
    """Evaluate EMODnet valid pixel, valid marine (<0 m), and GEBCO∩EMODnet common valid
    marine support inside ``geom`` without double-counting overlapping EMODnet regions.
    """
    if geom is None or geom.is_empty or not emodnet_tifs:
        return {
            "emodnet_valid_all_km2": 0.0,
            "emodnet_valid_marine_km2": 0.0,
            "common_valid_marine_km2": 0.0,
        }

    remaining = geom
    total_valid = 0.0
    total_marine = 0.0
    total_common = 0.0

    with rasterio.open(gebco_tif) as gsrc:
        for etif in emodnet_tifs:
            if remaining.is_empty:
                break
            with rasterio.open(etif) as esrc:
                ebox = box(
                    esrc.bounds.left,
                    esrc.bounds.bottom,
                    esrc.bounds.right,
                    esrc.bounds.top,
                )
                part = remaining.intersection(ebox)
                if part.is_empty:
                    continue
                # Subtract this basin box from remaining to prevent double-counting overlapping basins
                remaining = remaining.difference(ebox)

                minx, miny, maxx, maxy = part.bounds
                win = window_from_bounds(minx, miny, maxx, maxy, transform=esrc.transform)
                win = win.round_offsets().round_lengths()
                col_off = max(0, int(win.col_off))
                row_off = max(0, int(win.row_off))
                w = min(esrc.width - col_off, int(win.width) + 1)
                h = min(esrc.height - row_off, int(win.height) + 1)
                if w <= 0 or h <= 0:
                    continue
                win_c = rasterio.windows.Window(col_off, row_off, w, h)
                wt = esrc.window_transform(win_c)
                e_arr = esrc.read(1, window=win_c).astype(np.float32)
                enodata = esrc.nodata

                in_geom = geometry_mask(
                    [part],
                    out_shape=(h, w),
                    transform=wt,
                    invert=True,
                    all_touched=False,
                )
                e_valid = in_geom & np.isfinite(e_arr)
                if enodata is not None and math.isfinite(float(enodata)):
                    e_valid &= e_arr != float(enodata)
                e_marine = e_valid & (e_arr < 0.0)

                row_areas = _row_cell_areas_km2(wt, h, w)[:, 0]
                total_valid += float(np.sum(np.count_nonzero(e_valid, axis=1) * row_areas))
                total_marine += float(
                    np.sum(np.count_nonzero(e_marine, axis=1) * row_areas)
                )

                # Reproject GEBCO strictly onto this clipped window for common valid marine support
                if np.any(e_marine):
                    g_on_e = np.full((h, w), np.nan, dtype=np.float32)
                    reproject(
                        source=rasterio.band(gsrc, 1),
                        destination=g_on_e,
                        src_transform=gsrc.transform,
                        src_crs=gsrc.crs,
                        src_nodata=gsrc.nodata,
                        dst_transform=wt,
                        dst_crs=esrc.crs,
                        dst_nodata=np.nan,
                        resampling=Resampling.nearest,
                    )
                    common = e_marine & np.isfinite(g_on_e) & (g_on_e < 0.0)
                    total_common += float(
                        np.sum(np.count_nonzero(common, axis=1) * row_areas)
                    )

    return {
        "emodnet_valid_all_km2": round(total_valid, 3),
        "emodnet_valid_marine_km2": round(total_marine, 3),
        "common_valid_marine_km2": round(total_common, 3),
    }


def _evaluate_dem_valid_land_km2(
    dem_tiles: list[dict[str, Any]],
    land_geom: Any,
) -> float:
    """Windowed valid pixel area (km^2) across non-overlapping 1x1 deg Copernicus DEM tiles."""
    if land_geom is None or land_geom.is_empty:
        return 0.0
    total_valid = 0.0
    for tile in dem_tiles:
        tbox = box(*tile["extent_wgs84"])
        if not land_geom.intersects(tbox):
            continue
        tpath = Path(tile["local_path"])
        if not tpath.exists():
            continue
        res = _windowed_raster_mask_areas_km2(
            tpath, land_geom, count_marine_lt_zero=False, count_land_ge_zero=False
        )
        total_valid += res["valid_all_km2"]
    return round(total_valid, 3)


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    print("=== TSUNAMI-1R: Scientific Geography & Raster QA Hardening ===")

    # Separate TSUNAMI-1R budget ledger (preserves TS1 ledger untouched!)
    ts1r_ledger = TsunamiBudgetLedger(
        TS1_DIR / "budget_ledger_ts1r.json",
        TS1_DIR,
        limits=TS1R_LIMITS,
    )

    # ------------------------------------------------------------------
    # 1. Geography QA: Tolerance sensitivity & Multi-UTM Metric Split Buffers
    # ------------------------------------------------------------------
    print("[1/5] Loading 81 provinces & Natural Earth 10m; running tolerance & metric buffer QA...")
    gb_sha, gb_bytes = compute_file_sha256(GEOBOUNDARIES_PATH)
    provinces = load_geoboundaries_tur_adm1(GEOBOUNDARIES_PATH)
    turkiye_clip = (24.5, 34.5, 45.5, 43.0)
    ne_coast_geom = _load_shapefile_zip_clipped(
        RAW_DIR / "coastline" / "ne_10m_coastline.zip", turkiye_clip
    )
    ne_lakes_geom = _load_shapefile_zip_clipped(
        RAW_DIR / "coastline" / "ne_10m_lakes.zip", turkiye_clip
    )

    # Clip Natural Earth coastline to Turkey + 0.25 deg margin (simplified envelope for fast clip)
    turkiye_land_union = unary_union([p["geometry"] for p in provinces])
    turkiye_near_margin = turkiye_land_union.simplify(0.02, preserve_topology=True).buffer(0.25)
    ne_coast_turkiye = ne_coast_geom.intersection(turkiye_near_margin)
    print("  Loaded & clipped Natural Earth coastline.", flush=True)

    # Baseline classification (0.03 deg) — preserves 28 coastal provinces & 8,933.968 km
    geo_res = classify_province_boundaries(
        provinces, ne_coast_turkiye, ne_lakes_geom, coastline_tolerance_deg=0.03
    )
    print("  Baseline 0.03 deg classification complete.", flush=True)
    reconciliation = reconcile_provisional_coastal_provinces(
        TURKIYE_COASTAL_PROVINCE_CODES,
        geo_res["verified_coastal_province_codes"],
    )
    tolerance_sensitivity = evaluate_coastline_tolerance_sensitivity(
        provinces, ne_coast_turkiye, ne_lakes_geom, tolerances_deg=(0.01, 0.02, 0.03, 0.05)
    )
    print("  Tolerance sensitivity complete.", flush=True)

    split_buffers = build_split_coastal_buffers(
        ne_coast_turkiye, land_polygon_geom=turkiye_land_union, distances_km=(1.0, 5.0, 10.0)
    )
    buffers_summary = [
        {
            k: v
            for k, v in b.items()
            if k not in ("total_geometry", "land_side_geometry", "sea_side_geometry")
        }
        for b in split_buffers
    ]
    buf_10km = next(b for b in split_buffers if b["buffer_km"] == 10.0)
    land_10km_geom = buf_10km["land_side_geometry"]
    sea_10km_geom = buf_10km["sea_side_geometry"]

    print(
        f"  Baseline: {geo_res['verified_coastal_province_count']}/81 coastal provinces, "
        f"coastline={geo_res['national_marine_coastline_deduplicated_km']} km"
    )
    for b in buffers_summary:
        print(
            f"  Metric buffer {b['buffer_km']:.0f} km: total={b['exact_geodesic_total_area_km2']} km^2 "
            f"(land-side={b['land_side_geodesic_area_km2']} km^2, sea-side={b['sea_side_geodesic_area_km2']} km^2)"
        )

    # ------------------------------------------------------------------
    # 2. Remaining Copernicus DEM GLO-30 Tiles (Separate 450 MiB TS1R Budget)
    # ------------------------------------------------------------------
    print("[2/5] Comparing old vs metric-buffer required DEM tiles & acquiring remaining tiles...")
    old_manifest = json.loads((ART_DIR / "ts1_raster_manifest.json").read_text(encoding="utf-8"))
    old_acquired_names = {t["tile_name"] for t in old_manifest["copernicus_dem_tiles"]}
    old_missing_names = {t["tile_name"] for t in old_manifest["copernicus_dem_summary"]["missing_tiles"]}
    old_required_names = sorted(old_acquired_names | old_missing_names)

    # New required tiles from metric 10 km land-side coastal strip
    coastal_prov_set = set(geo_res["verified_coastal_province_codes"])
    coastal_land_union = unary_union(
        [p["geometry"] for p in provinces if p["province_code"] in coastal_prov_set]
    )
    metric_coastal_strip = coastal_land_union.intersection(land_10km_geom)
    new_required_tuples = required_copernicus_1x1_tiles_for_geometry(metric_coastal_strip)
    new_required_names = sorted(t[2] for t in new_required_tuples)

    # Index all existing local tiles (do NOT re-download existing 34 tiles!)
    local_tile_index: dict[str, tuple[str, Path]] = {}
    for origin_tag, dpath in [
        *LOCAL_DEM_REUSE_DIRS,
        ("ts1_already_acquired", RAW_DIR / "copernicus_dem"),
    ]:
        if not dpath.exists():
            continue
        for tif in dpath.glob("Copernicus_DSM_COG_10_*_DEM.tif"):
            if tif.stem not in local_tile_index and tif.stat().st_size > 0:
                local_tile_index[tif.stem] = (origin_tag, tif)

    # Union of old + new required tiles so we never lose coverage
    all_required_map: dict[str, tuple[int, int, str]] = {t[2]: t for t in new_required_tuples}
    for m in old_manifest["copernicus_dem_summary"]["missing_tiles"]:
        if m["tile_name"] not in all_required_map:
            all_required_map[m["tile_name"]] = (m["lat"], m["lon"], m["tile_name"])
    for t in old_manifest["copernicus_dem_tiles"]:
        if t["tile_name"] not in all_required_map:
            all_required_map[t["tile_name"]] = (t["lat"], t["lon"], t["tile_name"])

    dem_tiles_inventory: list[dict[str, Any]] = []
    still_missing: list[dict[str, Any]] = []
    reused_count = 0
    ts1_existing_count = 0
    ts1r_new_count = 0

    for tile_name in sorted(all_required_map.keys()):
        lat, lon, _ = all_required_map[tile_name]
        tile_url = f"https://copernicus-dem-30m.s3.amazonaws.com/{tile_name}/{tile_name}.tif"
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
                source_provenance=f"Existing local tile verified SHA-256 ({origin_tag}); 0 B TS1R transfer",
            )
            mode = (
                "EXISTING_TS1_ACQUIRED"
                if origin_tag == "ts1_already_acquired"
                else f"REUSED_LOCAL_{origin_tag.upper()}"
            )
            if origin_tag == "ts1_already_acquired":
                ts1_existing_count += 1
            else:
                reused_count += 1
            dem_tiles_inventory.append(
                {
                    "tile_name": tile_name,
                    "lat": lat,
                    "lon": lon,
                    "acquisition_mode": mode,
                    "local_path": str(local_path),
                    "license": "Copernicus DEM Open License (ESA/Airbus)",
                    "is_dsm_not_bare_earth_dtm": True,
                    **meta.model_dump(mode="json"),
                }
            )
        else:
            dest_path = RAW_DIR / "copernicus_dem" / f"{tile_name}.tif"
            try:
                download_streaming_verified(
                    tile_url,
                    dest_path,
                    "ts1r_dem_completion",
                    ts1r_ledger,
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
                    source_provenance="AWS Open Data Copernicus DEM GLO-30 Public (TS1R Black Sea completion, EGM2008 DSM)",
                )
                dem_tiles_inventory.append(
                    {
                        "tile_name": tile_name,
                        "lat": lat,
                        "lon": lon,
                        "acquisition_mode": "NEWLY_ACQUIRED_TS1R",
                        "local_path": str(dest_path),
                        "license": "Copernicus DEM Open License (ESA/Airbus)",
                        "is_dsm_not_bare_earth_dtm": True,
                        **meta.model_dump(mode="json"),
                    }
                )
                ts1r_new_count += 1
                print(f"    + Acquired TS1R tile {tile_name} ({meta.file_bytes / MIB:.2f} MiB, valid={meta.valid_pixel_fraction:.3f})")
            except BudgetExceededError as exc:
                still_missing.append(
                    {"tile_name": tile_name, "lat": lat, "lon": lon, "reason": f"STOPPED_BUDGET_LIMIT: {exc}"}
                )
            except Exception as exc:
                still_missing.append(
                    {"tile_name": tile_name, "lat": lat, "lon": lon, "reason": f"DOWNLOAD_FAILED: {exc}"}
                )

    print(
        f"  DEM tiles complete: total_required={len(all_required_map)}, reused={reused_count}, "
        f"ts1_existing={ts1_existing_count}, ts1r_new={ts1r_new_count}, missing={len(still_missing)}"
    )

    # ------------------------------------------------------------------
    # 3. True Windowed Pixel-Mask Coverage Accounting (81 Provinces + 7 Marine Systems)
    # ------------------------------------------------------------------
    print("[3/5] Computing true windowed pixel-mask coverage accounting (81 provinces + 7 marine systems)...")
    gebco_tif = PROC_DIR / "gebco" / "gebco_2020_20E_43E_33N_45N_15s.tif"
    emodnet_tifs = sorted((PROC_DIR / "emodnet").glob("emodnet_dtm_2024_*.tif"))

    with rasterio.open(gebco_tif) as gsrc:
        gebco_box = box(gsrc.bounds.left, gsrc.bounds.bottom, gsrc.bounds.right, gsrc.bounds.top)
    emodnet_boxes = []
    for et in emodnet_tifs:
        with rasterio.open(et) as esrc:
            emodnet_boxes.append(box(esrc.bounds.left, esrc.bounds.bottom, esrc.bounds.right, esrc.bounds.top))
    emodnet_union_box = unary_union(emodnet_boxes) if emodnet_boxes else box(0, 0, 0, 0)
    dem_union_box = unary_union([box(*d["extent_wgs84"]) for d in dem_tiles_inventory]) if dem_tiles_inventory else box(0, 0, 0, 0)

    prov_geo_by_code = {p["province_code"]: p for p in geo_res["provinces"]}
    province_coverage_v2: list[dict[str, Any]] = []

    for prov in provinces:
        code = prov["province_code"]
        geom = prov["geometry"]
        p_stat = prov_geo_by_code[code]
        land_area = p_stat["area_km2"]
        coast_km = p_stat["marine_coastline_total_km"]
        is_coastal = p_stat["has_verified_marine_coastline"]

        # Envelope areas (strictly labeled ENVELOPE_ONLY)
        gebco_env = geodesic_area_km2(geom.intersection(gebco_box))
        emod_env = geodesic_area_km2(geom.intersection(emodnet_union_box))
        dem_env = geodesic_area_km2(geom.intersection(dem_union_box))

        # True windowed DEM land pixel coverage inside province land polygon
        dem_valid_land = _evaluate_dem_valid_land_km2(dem_tiles_inventory, geom)
        # True windowed GEBCO valid all-pixel coverage inside province land polygon
        gebco_land_res = _windowed_raster_mask_areas_km2(
            gebco_tif, geom, count_marine_lt_zero=False, count_land_ge_zero=True
        )

        # For coastal provinces, evaluate marine bathymetry on the province's adjacent 10 km sea-side buffer
        # (NEVER divide marine bathymetry area by province land area!)
        if is_coastal:
            prov_sea_zone = sea_10km_geom.intersection(geom.buffer(0.15))
            marine_den = round(geodesic_area_km2(prov_sea_zone), 3)
            marine_den_def = "province_adjacent_10km_sea_side_buffer_km2"
            gebco_sea_res = _windowed_raster_mask_areas_km2(
                gebco_tif, prov_sea_zone, count_marine_lt_zero=True, count_land_ge_zero=False
            )
            emod_sea_res = _evaluate_emodnet_and_common_support_km2(
                emodnet_tifs, gebco_tif, prov_sea_zone
            )
            gebco_valid_marine = gebco_sea_res["valid_marine_km2"]
            emod_valid_all = emod_sea_res["emodnet_valid_all_km2"]
            emod_valid_marine = emod_sea_res["emodnet_valid_marine_km2"]
            common_valid_marine = emod_sea_res["common_valid_marine_km2"]
        else:
            marine_den = 0.0
            marine_den_def = "not_applicable_interior_province_no_marine_coastline"
            gebco_valid_marine = 0.0
            emod_valid_all = 0.0
            emod_valid_marine = 0.0
            common_valid_marine = 0.0

        province_coverage_v2.append(
            compute_hardened_coverage_record(
                unit_id=code,
                unit_type="PROVINCE",
                domain_area_km2=land_area,
                land_area_km2=land_area,
                marine_denominator_area_km2=marine_den,
                marine_denominator_definition=marine_den_def,
                total_coastline_km=coast_km,
                verified_coastline_km=coast_km,
                gebco_envelope_area_km2=gebco_env,
                emodnet_envelope_area_km2=emod_env,
                dem_envelope_area_km2=dem_env,
                gebco_valid_pixel_area_km2=gebco_land_res["valid_all_km2"],
                gebco_valid_marine_pixel_area_km2=gebco_valid_marine,
                emodnet_valid_pixel_area_km2=emod_valid_all,
                emodnet_valid_marine_pixel_area_km2=emod_valid_marine,
                dem_valid_land_pixel_area_km2=dem_valid_land,
                common_valid_marine_support_area_km2=common_valid_marine,
                nearshore_support_area_km2=0.0,
                observational_support_count=0,
                vertical_datum_verified_area_km2=0.0,
            )
        )

    system_coverage_v2: list[dict[str, Any]] = []
    for sys_item in geo_res["marine_systems"]:
        sid = sys_item["system_id"]
        s_geom = shape(sys_item["geometry"])
        env_area = sys_item["geodesic_area_km2"]
        s_coast = sys_item["coastline_length_km"]

        gebco_env = geodesic_area_km2(s_geom.intersection(gebco_box))
        emod_env = geodesic_area_km2(s_geom.intersection(emodnet_union_box))

        # True windowed GEBCO pixel mask inside provisional research envelope
        gebco_sys = _windowed_raster_mask_areas_km2(
            gebco_tif, s_geom, count_marine_lt_zero=True, count_land_ge_zero=True
        )
        # Actual marine water area inside envelope = GEBCO < 0 m pixels (excludes land inside bbox!)
        actual_marine_area = gebco_sys["valid_marine_km2"]
        emod_sys = _evaluate_emodnet_and_common_support_km2(emodnet_tifs, gebco_tif, s_geom)

        rec = compute_hardened_coverage_record(
            unit_id=sid,
            unit_type="MARINE_SYSTEM",
            domain_area_km2=env_area,
            land_area_km2=0.0,
            marine_denominator_area_km2=actual_marine_area,
            marine_denominator_definition="actual_valid_marine_water_area_gebco_lt_0m_inside_envelope_km2",
            total_coastline_km=s_coast,
            verified_coastline_km=s_coast,
            gebco_envelope_area_km2=gebco_env,
            emodnet_envelope_area_km2=emod_env,
            dem_envelope_area_km2=0.0,
            gebco_valid_pixel_area_km2=gebco_sys["valid_all_km2"],
            gebco_valid_marine_pixel_area_km2=gebco_sys["valid_marine_km2"],
            emodnet_valid_pixel_area_km2=emod_sys["emodnet_valid_all_km2"],
            emodnet_valid_marine_pixel_area_km2=emod_sys["emodnet_valid_marine_km2"],
            dem_valid_land_pixel_area_km2=0.0,
            common_valid_marine_support_area_km2=emod_sys["common_valid_marine_km2"],
            nearshore_support_area_km2=0.0,
            observational_support_count=0,
            vertical_datum_verified_area_km2=0.0,
        )
        rec["provisional_research_envelope_area_km2"] = env_area
        rec["gebco_land_pixels_inside_envelope_excluded_km2"] = gebco_sys["valid_land_km2"]
        rec["actual_marine_water_fraction_of_envelope"] = (
            round(actual_marine_area / env_area, 4) if env_area > 0 else 0.0
        )
        system_coverage_v2.append(rec)
        print(
            f"  System [{sid}]: env={env_area:.1f} km^2, actual_marine(<0m)={actual_marine_area:.1f} km^2 "
            f"({rec['actual_marine_water_fraction_of_envelope']*100:.1f}%), "
            f"emodnet_marine={emod_sys['emodnet_valid_marine_km2']:.1f} km^2, "
            f"common={emod_sys['common_valid_marine_km2']:.1f} km^2"
        )

    # ------------------------------------------------------------------
    # 4. Vertical Datum & Open-License High-Res Nearshore Feasibility Audit
    # ------------------------------------------------------------------
    print("[4/5] Writing TSUNAMI-1R QA & Datum Feasibility artifacts...")
    nearshore_open_feasibility = {
        "schema_version": "ts1r.nearshore_open_feasibility.v1",
        "overall_seamless_topo_bathy_status": NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
        "datum_layers_strictly_separated": True,
        "merged_topo_bathymetry_produced": False,
        "candidates_audited": [
            {
                "candidate_id": "turkiye_coastal_lidar_dtm_hgm",
                "provider": "Harita Genel Müdürlüğü (HGM) / national coastal LiDAR",
                "open_license_available": False,
                "status": "BLOCKED_PERMISSION_REQUIRED",
                "note": "No openly redistributable national bare-earth coastal LiDAR DTM for Turkey.",
            },
            {
                "candidate_id": "shodb_nautical_chart_bathymetry",
                "provider": "SHODB (Seyir, Hidrografi ve Oşinografi Dairesi Başkanlığı)",
                "open_license_available": False,
                "status": "BLOCKED_PERMISSION_REQUIRED",
                "note": "High-resolution harbor/strait hydrographic charts are restricted; cannot be redistributed.",
            },
            {
                "candidate_id": "emodnet_high_res_bathymetry_2024",
                "provider": "EMODnet Bathymetry DTM 2024 (CC-BY-4.0, CHART_DATUM_LAT)",
                "open_license_available": True,
                "status": "ACQUIRED_REGIONAL_NOT_NEARSHORE_HARBOR_SUFFICIENT",
                "note": "~115 m (~87-93 m E-W) open bathymetry; insufficient for narrow straits/harbors and requires verified LAT->MSL datum transformation.",
            },
            {
                "candidate_id": "copernicus_dem_glo30_dsm",
                "provider": "Copernicus DEM GLO-30 Public (EGM2008_ORTHOMETRIC DSM)",
                "open_license_available": True,
                "status": "ACQUIRED_DSM_NOT_BARE_EARTH_DTM",
                "note": "30 m DSM includes buildings & vegetation; cannot substitute for bare-earth coastal LiDAR DTM.",
            },
        ],
    }

    # ------------------------------------------------------------------
    # 5. Persist TSUNAMI-1R Hardened Artifacts & Master Manifest
    # ------------------------------------------------------------------
    print("[5/5] Saving hardened TSUNAMI-1R artifacts & measuring real Peak OS RSS...")
    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)

    # Strip local_path before writing public-safe raster manifest
    dem_tiles_public = [
        {k: v for k, v in d.items() if k != "local_path"} for d in dem_tiles_inventory
    ]

    old_master = json.loads((ART_DIR / "ts1_master_artifact_manifest.json").read_text(encoding="utf-8"))
    superseded_sha = old_master.get("artifacts", [{}])[0].get("sha256", "unknown")

    ts1r_summary = {
        "schema_version": "ts1r.hardening_summary.v2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_info": rss_info,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "ts1_previous_master_schema": old_master.get("schema_version"),
        "ts1_previous_transfer_mib": old_master.get("budget_summary", {}).get("total_transfer_mib"),
        "ts1r_budget_summary": ts1r_ledger.summary(),
        "coastline_baseline": {
            "verified_coastal_province_count": geo_res["verified_coastal_province_count"],
            "national_marine_coastline_deduplicated_km": geo_res["national_marine_coastline_deduplicated_km"],
            "reconciliation_status": reconciliation["reconciliation_status"],
        },
        "tolerance_sensitivity": tolerance_sensitivity,
        "metric_split_buffers": buffers_summary,
        "dem_tile_reconciliation": {
            "old_required_count": len(old_required_names),
            "new_metric_required_count": len(new_required_names),
            "union_required_count": len(all_required_map),
            "added_by_metric_buffer": sorted(set(new_required_names) - set(old_required_names)),
            "removed_by_metric_buffer": sorted(set(old_required_names) - set(new_required_names)),
            "reused_local_count": reused_count,
            "ts1_existing_count": ts1_existing_count,
            "ts1r_newly_acquired_count": ts1r_new_count,
            "total_available_tiles": len(dem_tiles_inventory),
            "still_missing_count": len(still_missing),
            "still_missing": still_missing,
        },
        "nearshore_open_feasibility": nearshore_open_feasibility,
    }

    # Update active TS1 artifacts to hardened TS1R V2 + write dedicated TS1R QA artifacts
    updated_raster_manifest = {
        **old_manifest,
        "schema_version": "ts1r.raster_manifest.v2",
        "copernicus_dem_summary": {
            "required_coastal_tiles": len(all_required_map),
            "reused_local_tiles": reused_count,
            "ts1_existing_tiles": ts1_existing_count,
            "newly_acquired_tiles": ts1_existing_count + ts1r_new_count,
            "ts1r_newly_acquired_tiles": ts1r_new_count,
            "total_available_tiles": len(dem_tiles_inventory),
            "missing_tiles_count": len(still_missing),
            "missing_tiles": still_missing,
            "is_dsm_not_bare_earth_dtm": True,
        },
        "copernicus_dem_tiles": dem_tiles_public,
    }

    updated_prov_summary = json.loads(
        (ART_DIR / "ts1_province_coastline_summary.json").read_text(encoding="utf-8")
    )
    updated_prov_summary["schema_version"] = "ts1r.province_coastline_summary.v2"
    updated_prov_summary["coastal_research_buffers"] = buffers_summary
    updated_prov_summary["tolerance_sensitivity"] = tolerance_sensitivity

    art_records = [
        _write_json(ART_DIR / "ts1_province_coastline_summary.json", updated_prov_summary),
        _write_json(ART_DIR / "ts1_raster_manifest.json", updated_raster_manifest),
        _write_json(
            ART_DIR / "ts1_national_coverage.json",
            {
                "schema_version": "ts1r.national_coverage.v2",
                "provinces_81": province_coverage_v2,
                "marine_systems_7": system_coverage_v2,
            },
        ),
        _write_json(ART_DIR / "ts1r_hardening_summary.json", ts1r_summary),
        _write_json(ART_DIR / "ts1r_nearshore_feasibility.json", nearshore_open_feasibility),
    ]

    master_v2 = {
        "schema_version": "ts1r.master_manifest.v2",
        "supersedes_schema": "ts1.master_manifest.v1",
        "superseded_reference_sha": superseded_sha,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "peak_os_rss_method": rss_info["method"],
        "ts1_budget_summary": old_master.get("budget_summary"),
        "ts1r_budget_summary": ts1r_ledger.summary(),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts1_master_artifact_manifest.json", master_v2)

    print(
        f"TSUNAMI-1R DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB "
        f"({rss_info['measurement_status']} via {rss_info['method']}) | "
        f"DEM={len(dem_tiles_inventory)}/{len(all_required_map)} | "
        f"TS1R transfer={ts1r_ledger.summary()['total_transfer_mib']} MiB | "
        f"Master SHA={master_rec['sha256']}"
    )


if __name__ == "__main__":
    main()
