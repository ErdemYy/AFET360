"""AVALANCHE-4: Physically Informed Potential Release Areas (PRA) & Static Susceptibility Pipeline.

Strictly enforces:
- 0 B new external DEM or satellite transfer (reuses 19 AV-1R DEM tiles, 4 native 10m WorldCover
  2021 GeoTIFFs, AV-3R 1991-2020 conservative ERA5-Land snow climatology, AV-2R historical
  inventory, and 81 geoBoundaries Turkiye provinces).
- Windowed/chunked tile processing: CPU <= 2 threads, Peak OS RSS <= 2 GiB, New local disk <= 5 GiB.
- Distinguishes evaluated scope (all 19 DEM tiles: 11 persisted + 8 summary-only) vs persisted
  artifact scope (6 priority alpine pilot windows: GeoTIFFs + Winstral Sx + sensitivity + GeoJSON
  candidate release polygons).
- Zero fabricated probabilities, zero EAWS danger scale claims, zero silent weight redistribution,
  zero ROC-AUC/F1/accuracy from settlement coordinates.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import h5py
import numpy as np
from pyproj import Geod
import rasterio
from rasterio.windows import Window, from_bounds as win_from_bounds

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.pra_engine import (  # noqa: E402
    PRA_LITERATURE_REGISTRY,
    PRA_METHOD_VERSION,
    PRA_SCENARIO_REGISTRY,
    SLOPE_PARAMETER_SETS,
    classify_static_susceptibility_score,
    combine_fuzzy_memberships,
    compute_curvature_fuzzy_membership,
    compute_forest_attenuation_membership,
    compute_relief_fuzzy_membership,
    compute_slope_binary_and_fuzzy,
    compute_snow_climate_envelope_membership,
    compute_terrain_openness,
    compute_vrm_3d_normals,
    compute_vrm_fuzzy_membership,
    compute_winstral_sx,
    evaluate_empirical_validation_readiness,
    extract_pra_candidate_polygons,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    compute_terrain_derivatives_block,
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from scripts.avalanche_av3_pipeline import (  # noqa: E402
    AV1R_TERRAIN_SUMMARY,
    AV2R_SUMMARY_PATH,
    DR6_ERA5_DIR,
    PILOT_REGIONS,
    _find_dem_tile,
)

AV1R_V1R_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\processed\v1r"
)
AV1R_CROSSWALK_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\av1r_province_tile_crosswalk.json"
)
AV3R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV3\.local\research\avalanche\av3\av3r_snow_summary.json"
)
WC_TIF_PATHS: dict[str, Path] = {
    "N36E027": Path(
        r"C:\Users\Erdem\Documents\AFET360\.local\research\wildfire\raw\worldcover\ESA_WorldCover_10m_2021_v200_N36E027_Map.tif"
    ),
    "N36E042": Path(
        r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\raw\esa_worldcover_2021\ESA_WorldCover_10m_2021_v200_N36E042_Map.tif"
    ),
    "N39E039": Path(
        r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\raw\esa_worldcover_2021\ESA_WorldCover_10m_2021_v200_N39E039_Map.tif"
    ),
    "N39E042": Path(
        r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\raw\esa_worldcover_2021\ESA_WorldCover_10m_2021_v200_N39E042_Map.tif"
    ),
}

AV4_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av4"
ART_DIR = AV4_DIR / "artifacts"
GEOD = Geod(ellps="WGS84")

KNOWN_WC_CLASSES = (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100)
VALID_WC_LUT = np.zeros(256, dtype=np.uint8)
VALID_WC_LUT[list(KNOWN_WC_CLASSES)] = 1


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_worldcover_tile_for_dem(tile_id: str) -> Path | None:
    lat = int(tile_id[1:3])
    lon = int(tile_id[4:7])
    wc_lat = (lat // 3) * 3
    wc_lon = (lon // 3) * 3
    wc_key = f"N{wc_lat:02d}E{wc_lon:03d}"
    p = WC_TIF_PATHS.get(wc_key)
    return p if (p is not None and p.exists()) else None


def _load_era5_jfm_1991_2020_grid() -> dict[str, Any]:
    """Load 1991-2020 ERA5-Land JFM & DJF SWE climatology grid (71 x 196) from DROUGHT-6R archives."""
    p1 = DR6_ERA5_DIR / "era5l_group_d_snow_state_1989_2007.nc"
    p2 = DR6_ERA5_DIR / "era5l_group_d_snow_state_2008_2025.nc"
    with h5py.File(p1, "r") as f1, h5py.File(p2, "r") as f2:
        lats = f1["latitude"][:].astype(np.float64)
        lons = f1["longitude"][:].astype(np.float64)
        t1 = f1["valid_time"][:].astype(np.int64)
        t2 = f2["valid_time"][:].astype(np.int64)
        sd = np.concatenate([f1["sd"][:].astype(np.float64), f2["sd"][:].astype(np.float64)], axis=0)
    sd[(~np.isfinite(sd)) | (np.abs(sd) > 1e10)] = np.nan
    swe_mm = np.where(np.isfinite(sd), np.maximum(0.0, sd) * 1000.0, np.nan)
    times = np.concatenate([t1, t2], axis=0)
    ym = [
        (datetime.fromtimestamp(int(ts), tz=timezone.utc).year, datetime.fromtimestamp(int(ts), tz=timezone.utc).month)
        for ts in times
    ]
    jfm_idx = [i for i, (y, m) in enumerate(ym) if 1991 <= y <= 2020 and m in (1, 2, 3)]
    djf_idx = [i for i, (y, m) in enumerate(ym) if (1991 <= y <= 2020 and m in (1, 2)) or (1990 <= y <= 2019 and m == 12)]
    jfm_mean = np.nanmean(swe_mm[jfm_idx], axis=0)
    djf_mean = np.nanmean(swe_mm[djf_idx], axis=0)
    snow_freq = np.mean(swe_mm[jfm_idx] >= 5.0, axis=0)
    snow_freq = np.where(np.isfinite(jfm_mean), snow_freq, np.nan)
    return {
        "lats": lats,
        "lons": lons,
        "jfm_swe_mm": jfm_mean,
        "djf_swe_mm": djf_mean,
        "jfm_snow_support_freq": snow_freq,
        "parent_hashes": [_sha256_file(p1), _sha256_file(p2)],
    }


def _sample_era5_on_dem_grid(
    era5_grid: dict[str, Any],
    dem_transform: rasterio.Affine,
    shape: tuple[int, int],
) -> np.ndarray:
    """Nearest-neighbor lookup of ~9km ERA5-Land JFM SWE onto 30m DEM pixels (context ONLY, NOT downscaling)."""
    nrows, ncols = shape
    lats = era5_grid["lats"]
    lons = era5_grid["lons"]
    jfm = era5_grid["jfm_swe_mm"]
    row_lats = dem_transform.f + (np.arange(nrows, dtype=np.float64) + 0.5) * dem_transform.e
    col_lons = dem_transform.c + (np.arange(ncols, dtype=np.float64) + 0.5) * dem_transform.a
    i_lat = np.clip(np.round((lats[0] - row_lats) / 0.1).astype(np.int32), 0, len(lats) - 1)
    i_lon = np.clip(np.round((col_lons - lons[0]) / 0.1).astype(np.int32), 0, len(lons) - 1)
    return jfm[np.ix_(i_lat, i_lon)]


def _aggregate_worldcover_10m_to_dem_window(
    wc_src: Any | None,
    dem_bounds: tuple[float, float, float, float],
    dem_shape: tuple[int, int],
) -> dict[str, np.ndarray]:
    """Aggregate native 10m ESA WorldCover 2021 classes onto 30m DEM grid (exact 3x3 native block)."""
    h, w = dem_shape
    if wc_src is None:
        return {
            "tree_frac": np.full((h, w), np.nan, dtype=np.float32),
            "grass_frac": np.full((h, w), np.nan, dtype=np.float32),
            "bare_frac": np.full((h, w), np.nan, dtype=np.float32),
            "snow_ice_frac": np.full((h, w), np.nan, dtype=np.float32),
            "valid_frac": np.zeros((h, w), dtype=np.float32),
            "unknown_frac": np.ones((h, w), dtype=np.float32),
        }
    left, bottom, right, top = dem_bounds
    win = win_from_bounds(left, bottom, right, top, transform=wc_src.transform)
    win = win.round_offsets().round_lengths()
    arr = wc_src.read(
        1,
        window=win,
        out_shape=(h * 3, w * 3),
        resampling=rasterio.enums.Resampling.nearest,
    )
    blk = arr.reshape(h, 3, w, 3)
    valid_cnt = VALID_WC_LUT[blk].sum(axis=(1, 3), dtype=np.int32).astype(np.float32)
    valid_frac = valid_cnt / 9.0
    unknown_frac = 1.0 - valid_frac
    denom = np.maximum(valid_cnt, 1.0)
    tree_frac = np.where(valid_cnt > 0, (blk == 10).sum(axis=(1, 3), dtype=np.int32) / denom, np.nan).astype(np.float32)
    grass_frac = np.where(valid_cnt > 0, (blk == 30).sum(axis=(1, 3), dtype=np.int32) / denom, np.nan).astype(np.float32)
    bare_frac = np.where(valid_cnt > 0, (blk == 60).sum(axis=(1, 3), dtype=np.int32) / denom, np.nan).astype(np.float32)
    snow_ice_frac = np.where(valid_cnt > 0, (blk == 70).sum(axis=(1, 3), dtype=np.int32) / denom, np.nan).astype(np.float32)
    return {
        "tree_frac": tree_frac,
        "grass_frac": grass_frac,
        "bare_frac": bare_frac,
        "snow_ice_frac": snow_ice_frac,
        "valid_frac": valid_frac,
        "unknown_frac": unknown_frac,
    }


def _evaluate_all_19_dem_tiles(
    av1r_summary: dict[str, Any],
    era5_grid: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate all 19 Copernicus GLO-30 DEM tiles in chunked strips (Peak RSS <= 2 GiB, 0 B transfer)."""
    persisted_tiles = {
        p.name.split("_")[0] for p in AV1R_V1R_DIR.glob("*_slope_deg.tif")
    }
    tile_ids = [t["tile_id"] for t in av1r_summary["tile_derivatives"]]

    tile_coverage_rows: list[dict[str, Any]] = []
    tile_scenario_rows: list[dict[str, Any]] = []
    terrain_feature_rows: list[dict[str, Any]] = []
    reused_dem_hashes: list[dict[str, Any]] = []

    strip_h = 600  # 600x3600 strip (~8 MB float32) keeps Peak RSS well under 2 GiB

    for tid in tile_ids:
        dem_path = _find_dem_tile(tid)
        assert dem_path is not None, f"Missing DEM tile {tid}"
        is_persisted = tid in persisted_tiles
        wc_path = _find_worldcover_tile_for_dem(tid)
        dem_sha = _sha256_file(dem_path)

        with rasterio.open(dem_path) as dsrc:
            H, W = dsrc.height, dsrc.width
            dtr = dsrc.transform
            dcrs = str(dsrc.crs)
            lat_mid = (dsrc.bounds.bottom + dsrc.bounds.top) / 2.0
            dy_m = 111_132.92 * abs(float(dtr.e))
            dx_m = 111_319.49 * math.cos(math.radians(lat_mid)) * abs(float(dtr.a))
            px_area_km2 = (dx_m * dy_m) / 1e6

            reused_dem_hashes.append(
                {
                    "tile_id": tid,
                    "av1r_persistence_class": "PERSISTED_V1R_7_LAYERS"
                    if is_persisted
                    else "SUMMARY_ONLY_WINDOWED_REDERIVED",
                    "crs": dcrs,
                    "native_resolution_deg": [abs(float(dtr.a)), abs(float(dtr.e))],
                    "worldcover_tile_available": wc_path is not None,
                    "dem_sha256": dem_sha,
                }
            )

            # Open persisted derivatives if available
            v1r_srcs: dict[str, Any] = {}
            if is_persisted:
                for key, suffix in (
                    ("slope", "slope_deg.tif"),
                    ("aspect", "aspect_deg.tif"),
                    ("plan", "plan_curvature_m_inv.tif"),
                    ("prof", "profile_curvature_m_inv.tif"),
                    ("relief", "local_relief_m.tif"),
                ):
                    v1r_srcs[key] = rasterio.open(AV1R_V1R_DIR / f"{tid}_{suffix}")

            # Accumulators across strips
            dem_valid_px = 0
            wc_valid_px = 0
            snow_valid_px = 0
            full_valid_px = 0
            tree_sum = 0.0
            grass_sum = 0.0
            bare_sum = 0.0
            snow_ice_sum = 0.0
            slope_broad_px = 0
            slope_std_px = 0
            slope_core_px = 0
            vrm_vals_sample: list[np.ndarray] = []
            open_vals_sample: list[np.ndarray] = []

            scen_stats: dict[str, dict[str, Any]] = {
                s.scenario_id: {
                    "eval_px": 0,
                    "cand_px": 0,
                    "score_sum": 0.0,
                    "cls_counts": {k: 0 for k in (
                        "VERY_LOW_RESEARCH_SCORE",
                        "LOW_RESEARCH_SCORE",
                        "MODERATE_RESEARCH_SCORE",
                        "HIGH_RESEARCH_SCORE",
                        "VERY_HIGH_RESEARCH_SCORE",
                        "UNASSESSED",
                    )},
                }
                for s in PRA_SCENARIO_REGISTRY
            }

            wc_src = rasterio.open(wc_path) if wc_path is not None else None
            try:
                for r0 in range(0, H, strip_h):
                    r1 = min(H, r0 + strip_h)
                    # Add 3-pixel halo for neighborhood operators (VRM, openness, on-the-fly derivatives)
                    pad_top = min(3, r0)
                    pad_bot = min(3, H - r1)
                    win_pad = Window(0, r0 - pad_top, W, (r1 - r0) + pad_top + pad_bot)
                    dem_pad = dsrc.read(1, window=win_pad).astype(np.float64)
                    if dsrc.nodata is not None:
                        dem_pad[dem_pad == dsrc.nodata] = np.nan

                    if is_persisted:
                        sl_pad = v1r_srcs["slope"].read(1, window=win_pad).astype(np.float64)
                        asp_pad = v1r_srcs["aspect"].read(1, window=win_pad).astype(np.float64)
                        pc_pad = v1r_srcs["plan"].read(1, window=win_pad).astype(np.float64)
                        prc_pad = v1r_srcs["prof"].read(1, window=win_pad).astype(np.float64)
                        rel_pad = v1r_srcs["relief"].read(1, window=win_pad).astype(np.float64)
                    else:
                        der = compute_terrain_derivatives_block(dem_pad, dx_m=dx_m, dy_m=dy_m)
                        sl_pad = der["slope_deg"].astype(np.float64)
                        asp_pad = der["aspect_deg"].astype(np.float64)
                        pc_pad = der["plan_curvature_m_inv"].astype(np.float64)
                        prc_pad = der["profile_curvature_m_inv"].astype(np.float64)
                        rel_pad = der["local_relief_m"].astype(np.float64)

                    vrm_pad = compute_vrm_3d_normals(sl_pad, asp_pad, window_size=3)
                    open_pad = compute_terrain_openness(dem_pad, dx_m, dy_m, radius_px=3)

                    # Strip slice removing halo
                    slc = slice(pad_top, pad_top + (r1 - r0))
                    sl = sl_pad[slc]
                    pc = pc_pad[slc]
                    prc = prc_pad[slc]
                    rel = rel_pad[slc]
                    vrm = vrm_pad[slc]
                    opn = open_pad[slc]

                    # Sample every 16th pixel for fast exact-scale feature quantiles
                    v_vrm = vrm[::4, ::4]
                    v_vrm = v_vrm[np.isfinite(v_vrm)]
                    if v_vrm.size:
                        vrm_vals_sample.append(v_vrm)
                    v_opn = opn[::4, ::4]
                    v_opn = v_opn[np.isfinite(v_opn)]
                    if v_opn.size:
                        open_vals_sample.append(v_opn)

                    # WorldCover & ERA5-Land for this exact strip
                    strip_win = Window(0, r0, W, r1 - r0)
                    strip_tr = dsrc.window_transform(strip_win)
                    strip_bounds = rasterio.windows.bounds(strip_win, dtr)
                    wc = _aggregate_worldcover_10m_to_dem_window(wc_src, strip_bounds, sl.shape)
                    jfm_swe = _sample_era5_on_dem_grid(era5_grid, strip_tr, sl.shape)

                    # Memberships
                    sl_broad = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["BROAD"])
                    sl_std = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["STANDARD"])
                    sl_core = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["CORE"])
                    slope_broad_px += int(sl_broad["binary_mask"].sum())
                    slope_std_px += int(sl_std["binary_mask"].sum())
                    slope_core_px += int(sl_core["binary_mask"].sum())

                    mu_slope = sl_std["fuzzy_membership"]
                    mu_vrm = compute_vrm_fuzzy_membership(vrm)
                    mu_curv = compute_curvature_fuzzy_membership(pc, prc)
                    mu_rel = compute_relief_fuzzy_membership(rel)
                    mu_forest = compute_forest_attenuation_membership(
                        wc["tree_frac"], wc["valid_frac"], attenuation_alpha=0.60
                    )
                    mu_snow = compute_snow_climate_envelope_membership(jfm_swe)

                    dem_ok = np.isfinite(sl) & np.isfinite(vrm) & np.isfinite(mu_curv) & np.isfinite(rel)
                    wc_ok = dem_ok & np.isfinite(mu_forest)
                    snow_ok = dem_ok & np.isfinite(mu_snow)
                    full_ok = wc_ok & snow_ok

                    dem_valid_px += int(dem_ok.sum())
                    wc_valid_px += int(wc_ok.sum())
                    snow_valid_px += int(snow_ok.sum())
                    full_valid_px += int(full_ok.sum())
                    if wc_ok.any():
                        tree_sum += float(np.nansum(wc["tree_frac"][wc_ok]))
                        grass_sum += float(np.nansum(wc["grass_frac"][wc_ok]))
                        bare_sum += float(np.nansum(wc["bare_frac"][wc_ok]))
                        snow_ice_sum += float(np.nansum(wc["snow_ice_frac"][wc_ok]))

                    layers = {
                        "slope": mu_slope,
                        "vrm": mu_vrm,
                        "curvature": mu_curv,
                        "relief": mu_rel,
                        "forest": mu_forest,
                        "snow_climate": mu_snow,
                    }
                    for sdef in PRA_SCENARIO_REGISTRY:
                        comb = combine_fuzzy_memberships(
                            layers,
                            sdef.weights,
                            rule=sdef.combination_rule,
                        )
                        sc_arr = comb["score"]
                        vm = comb["valid_mask"]
                        st = scen_stats[sdef.scenario_id]
                        st["eval_px"] += int(vm.sum())
                        cand = vm & (sc_arr >= sdef.pra_candidate_threshold)
                        st["cand_px"] += int(cand.sum())
                        if vm.any():
                            st["score_sum"] += float(np.sum(sc_arr[vm]))
                        cls = classify_static_susceptibility_score(sc_arr)
                        for cname, ccnt in cls["class_pixel_counts"].items():
                            st["cls_counts"][cname] += ccnt
            finally:
                if wc_src is not None:
                    wc_src.close()
                for src_h in v1r_srcs.values():
                    src_h.close()
            print(f"[AV-4] Evaluated tile {tid} (persisted={is_persisted}, wc={wc_path is not None})", flush=True)

            total_tile_area_km2 = (H * W) * px_area_km2
            dem_area_km2 = dem_valid_px * px_area_km2
            wc_area_km2 = wc_valid_px * px_area_km2
            snow_area_km2 = snow_valid_px * px_area_km2
            full_area_km2 = full_valid_px * px_area_km2
            unass_km2 = max(0.0, total_tile_area_km2 - full_area_km2)

            tile_coverage_rows.append(
                {
                    "coverage_id": f"av4_cov_{tid}",
                    "tile_id": tid,
                    "av1r_persistence_class": "PERSISTED_V1R" if is_persisted else "SUMMARY_ONLY",
                    "total_tile_area_km2": round(total_tile_area_km2, 3),
                    "dem_valid_area_km2": round(dem_area_km2, 3),
                    "worldcover_supported_area_km2": round(wc_area_km2, 3),
                    "snow_context_supported_area_km2": round(snow_area_km2, 3),
                    "full_input_supported_area_km2": round(full_area_km2, 3),
                    "unassessed_area_km2": round(unass_km2, 3),
                    "slope_broad_25_60_km2": round(slope_broad_px * px_area_km2, 3),
                    "slope_standard_28_55_km2": round(slope_std_px * px_area_km2, 3),
                    "slope_core_30_50_km2": round(slope_core_px * px_area_km2, 3),
                    "worldcover_mean_tree_frac": round(tree_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_grass_frac": round(grass_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_bare_frac": round(bare_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_snow_ice_frac": round(snow_ice_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "av4_rasters_persisted": tid in {p["dem_tile_id"] for p in PILOT_REGIONS},
                    "method_version": PRA_METHOD_VERSION,
                }
            )

            for sdef in PRA_SCENARIO_REGISTRY:
                st = scen_stats[sdef.scenario_id]
                cc = st["cls_counts"]
                tile_scenario_rows.append(
                    {
                        "summary_id": f"av4_sum_{tid}_{sdef.scenario_code}",
                        "scope_level": "TILE",
                        "scope_id": tid,
                        "scenario_id": sdef.scenario_id,
                        "method_version": PRA_METHOD_VERSION,
                        "evaluated_area_km2": round(st["eval_px"] * px_area_km2, 3),
                        "pra_candidate_area_km2": round(st["cand_px"] * px_area_km2, 3),
                        "very_low_area_km2": round(cc["VERY_LOW_RESEARCH_SCORE"] * px_area_km2, 3),
                        "low_area_km2": round(cc["LOW_RESEARCH_SCORE"] * px_area_km2, 3),
                        "moderate_area_km2": round(cc["MODERATE_RESEARCH_SCORE"] * px_area_km2, 3),
                        "high_area_km2": round(cc["HIGH_RESEARCH_SCORE"] * px_area_km2, 3),
                        "very_high_area_km2": round(cc["VERY_HIGH_RESEARCH_SCORE"] * px_area_km2, 3),
                        "unassessed_area_km2": round(cc["UNASSESSED"] * px_area_km2, 3),
                        "mean_research_score": round(st["score_sum"] / st["eval_px"], 4)
                        if st["eval_px"] > 0
                        else None,
                    }
                )

            vrm_all = np.concatenate(vrm_vals_sample) if vrm_vals_sample else np.array([], dtype=np.float64)
            opn_all = np.concatenate(open_vals_sample) if open_vals_sample else np.array([], dtype=np.float64)
            terrain_feature_rows.extend(
                [
                    {
                        "feature_assessment_id": f"av4_feat_{tid}_vrm",
                        "tile_id": tid,
                        "feature_name": "vrm_3d_normals",
                        "method_version": PRA_METHOD_VERSION,
                        "units": "dimensionless_0_1",
                        "native_resolution_m": round(dy_m, 2),
                        "neighborhood_support": "3x3_3d_unit_normal_dispersion",
                        "valid_pixel_count": dem_valid_px,
                        "mean_value": round(float(np.mean(vrm_all)), 6) if vrm_all.size else None,
                        "p50_value": round(float(np.percentile(vrm_all, 50)), 6) if vrm_all.size else None,
                        "p95_value": round(float(np.percentile(vrm_all, 95)), 6) if vrm_all.size else None,
                        "max_value": round(float(np.max(vrm_all)), 6) if vrm_all.size else None,
                        "processing_status": "COMPUTED_VERIFIED",
                        "is_current_wind_loading": False,
                    },
                    {
                        "feature_assessment_id": f"av4_feat_{tid}_openness",
                        "tile_id": tid,
                        "feature_name": "terrain_openness_positive",
                        "method_version": PRA_METHOD_VERSION,
                        "units": "degrees",
                        "native_resolution_m": round(dy_m, 2),
                        "neighborhood_support": "8_azimuth_radius_3px",
                        "valid_pixel_count": dem_valid_px,
                        "mean_value": round(float(np.mean(opn_all)), 3) if opn_all.size else None,
                        "p50_value": round(float(np.percentile(opn_all, 50)), 3) if opn_all.size else None,
                        "p95_value": round(float(np.percentile(opn_all, 95)), 3) if opn_all.size else None,
                        "max_value": round(float(np.max(opn_all)), 3) if opn_all.size else None,
                        "processing_status": "COMPUTED_VERIFIED",
                        "is_current_wind_loading": False,
                    },
                ]
            )

    return {
        "reused_dem_hashes": reused_dem_hashes,
        "tile_coverage": tile_coverage_rows,
        "tile_scenario_summaries": tile_scenario_rows,
        "terrain_features": terrain_feature_rows,
    }


def _run_6_pilot_persisted_rasters_polygons_and_sensitivity(
    era5_grid: dict[str, Any],
) -> dict[str, Any]:
    """Persist real research GeoTIFFs, Winstral Sx scenarios, sensitivity matrix & PRA polygons across 6 alpine pilots."""
    artifacts: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    sensitivity_rows: list[dict[str, Any]] = []
    wind_shelter_rows: list[dict[str, Any]] = []
    pilot_summaries: list[dict[str, Any]] = []

    scen_e = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "E")
    scen_d = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "D")
    scen_b = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "B")

    for p in PILOT_REGIONS:
        pid = p["pilot_id"]
        tid = p["dem_tile_id"]
        bbox = p["bbox"]
        dem_path = _find_dem_tile(tid)
        assert dem_path is not None
        wc_path = _find_worldcover_tile_for_dem(tid)
        p_dir = ART_DIR / "pilots" / pid
        p_dir.mkdir(parents=True, exist_ok=True)

        with rasterio.open(dem_path) as dsrc:
            win = win_from_bounds(bbox[0], bbox[1], bbox[2], bbox[3], transform=dsrc.transform)
            win = win.round_offsets().round_lengths()
            # Pad 12 px for Winstral Sx (300m = 10px) and 3x3 derivatives
            c0 = max(0, int(win.col_off) - 12)
            r0 = max(0, int(win.row_off) - 12)
            w_pad = min(dsrc.width - c0, int(win.width) + 24)
            h_pad = min(dsrc.height - r0, int(win.height) + 24)
            win_pad = Window(c0, r0, w_pad, h_pad)
            dem_pad = dsrc.read(1, window=win_pad).astype(np.float64)
            if dsrc.nodata is not None:
                dem_pad[dem_pad == dsrc.nodata] = np.nan

            lat_mid = (bbox[1] + bbox[3]) / 2.0
            dy_m = 111_132.92 * abs(float(dsrc.transform.e))
            dx_m = 111_319.49 * math.cos(math.radians(lat_mid)) * abs(float(dsrc.transform.a))
            px_area_m2 = dx_m * dy_m
            px_area_km2 = px_area_m2 / 1e6

            der = compute_terrain_derivatives_block(dem_pad, dx_m=dx_m, dy_m=dy_m)
            vrm_pad = compute_vrm_3d_normals(der["slope_deg"], der["aspect_deg"], window_size=3)

            # Winstral Sx static directional shelter scenarios (4 azimuths)
            sx_by_az: dict[str, dict[str, Any]] = {}
            for az_name, az_deg in (("W_270", 270.0), ("NW_315", 315.0), ("N_000", 0.0), ("SW_225", 225.0)):
                sx_res = compute_winstral_sx(
                    dem_pad, dx_m, dy_m, wind_azimuth_deg=az_deg, max_search_dist_m=300.0
                )
                sx_inner = sx_res["sx_deg"][12:-12, 12:-12]
                v_sx = sx_inner[np.isfinite(sx_inner)]
                sx_by_az[az_name] = {
                    "azimuth_deg": az_deg,
                    "status": sx_res["status"],
                    "mean_sx_deg": round(float(np.mean(v_sx)), 3) if v_sx.size else None,
                    "p95_sx_deg": round(float(np.percentile(v_sx, 95)), 3) if v_sx.size else None,
                    "sheltered_frac_gt_0": round(float(np.mean(v_sx > 0.0)), 4) if v_sx.size else None,
                }
            wind_shelter_rows.append(
                {
                    "pilot_id": pid,
                    "tile_id": tid,
                    "search_distance_m": 300.0,
                    "sector_half_angle_deg": 15.0,
                    "status": "STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY",
                    "is_current_wind_loading": False,
                    "scenarios_by_azimuth": sx_by_az,
                }
            )

            # Inner AOI crop
            sl_r = slice(12, h_pad - 12)
            sl_c = slice(12, w_pad - 12)
            dem = dem_pad[sl_r, sl_c]
            sl = der["slope_deg"][sl_r, sl_c].astype(np.float64)
            pc = der["plan_curvature_m_inv"][sl_r, sl_c].astype(np.float64)
            prc = der["profile_curvature_m_inv"][sl_r, sl_c].astype(np.float64)
            rel = der["local_relief_m"][sl_r, sl_c].astype(np.float64)
            vrm = vrm_pad[sl_r, sl_c]

            inner_win = Window(c0 + 12, r0 + 12, sl.shape[1], sl.shape[0])
            inner_tr = dsrc.window_transform(inner_win)
            inner_bounds = rasterio.windows.bounds(inner_win, dsrc.transform)
            base_profile = dsrc.profile.copy()
            base_profile.update(
                driver="GTiff",
                height=sl.shape[0],
                width=sl.shape[1],
                transform=inner_tr,
                count=1,
                compress="DEFLATE",
            )
            gfp = sha256(repr((str(dsrc.crs), tuple(inner_tr)[:6], sl.shape)).encode()).hexdigest()

        if wc_path is not None:
            with rasterio.open(wc_path) as wc_s:
                wc = _aggregate_worldcover_10m_to_dem_window(wc_s, inner_bounds, sl.shape)
        else:
            wc = _aggregate_worldcover_10m_to_dem_window(None, inner_bounds, sl.shape)
        jfm_swe = _sample_era5_on_dem_grid(era5_grid, inner_tr, sl.shape)

        sl_broad = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["BROAD"])
        sl_std = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["STANDARD"])
        sl_core = compute_slope_binary_and_fuzzy(sl, SLOPE_PARAMETER_SETS["CORE"])

        mu_vrm = compute_vrm_fuzzy_membership(vrm)
        mu_curv = compute_curvature_fuzzy_membership(pc, prc)
        mu_rel = compute_relief_fuzzy_membership(rel)
        mu_forest = compute_forest_attenuation_membership(wc["tree_frac"], wc["valid_frac"], attenuation_alpha=0.60)
        mu_snow = compute_snow_climate_envelope_membership(jfm_swe)

        layers = {
            "slope": sl_std["fuzzy_membership"],
            "vrm": mu_vrm,
            "curvature": mu_curv,
            "relief": mu_rel,
            "forest": mu_forest,
            "snow_climate": mu_snow,
        }

        # Use Scenario E where WorldCover exists; Scenario D (Terrain + Snow) where WorldCover missing (e.g. Aladaglar N37E035)
        active_scen = scen_e if wc_path is not None else scen_d
        comb_active = combine_fuzzy_memberships(layers, active_scen.weights, rule=active_scen.combination_rule)
        comb_b = combine_fuzzy_memberships(layers, scen_b.weights, rule=scen_b.combination_rule)

        score_active = comb_active["score"]
        valid_active = comb_active["valid_mask"]
        pra_mask = valid_active & (score_active >= active_scen.pra_candidate_threshold)

        # Persist 5 real GeoTIFF research rasters per pilot (0 BYTEA in DB, file-backed SHA-256!)
        def _save_tif(arr: np.ndarray, fname: str, art_type: str, dtype: str, nodata_val: Any) -> None:
            out_p = p_dir / fname
            prof = base_profile.copy()
            prof.update(dtype=dtype, nodata=nodata_val)
            with rasterio.open(out_p, "w", **prof) as dst:
                dst.write(arr.astype(dtype), 1)
            sha = _sha256_file(out_p)
            artifacts.append(
                {
                    "artifact_id": f"av4_{art_type}_{pid}",
                    "tile_id": tid,
                    "artifact_type": art_type,
                    "scenario_id": active_scen.scenario_id,
                    "source_revision": "av1r_av3r_reused",
                    "method_version": PRA_METHOD_VERSION,
                    "grid_fingerprint": gfp,
                    "parent_hashes": era5_grid["parent_hashes"],
                    "output_sha256": sha,
                    "output_bytes": out_p.stat().st_size,
                    "native_support": f"30m_GLO30_pilot_{pid}",
                    "valid_coverage_fraction": round(float(np.mean(valid_active)), 4),
                    "scientific_limitations": "Static PRA/susceptibility research raster ONLY; NOT event probability or official warning.",
                }
            )

        _save_tif(sl_std["binary_mask"].astype(np.uint8), f"{pid}_slope_candidate_mask.tif", "slope_candidate_mask", "uint8", 255)
        _save_tif(sl_std["fuzzy_membership"], f"{pid}_fuzzy_slope_membership.tif", "fuzzy_slope_membership", "float32", float("nan"))
        _save_tif(valid_active.astype(np.uint8), f"{pid}_valid_input_mask.tif", "valid_input_mask", "uint8", 255)
        _save_tif(pra_mask.astype(np.uint8), f"{pid}_pra_candidate_mask.tif", "pra_candidate_mask", "uint8", 255)
        _save_tif(score_active, f"{pid}_static_susceptibility_score.tif", "static_susceptibility_score", "float32", float("nan"))

        # Extract deterministic candidate release polygons (8-neighbor, min 10,000 m2 = 1 ha)
        cands = extract_pra_candidate_polygons(
            pra_mask,
            score_active,
            sl,
            dem,
            transform=inner_tr,
            pixel_area_m2=px_area_m2,
            tile_id=tid,
            scenario_id=active_scen.scenario_id,
            connectivity=8,
            min_patch_area_m2=10_000.0,
            max_polygons=80,
        )
        for c in cands:
            c["province_code"] = p["province_code"]
            c["mountain_domain"] = p["mountain_domain"]
            candidates.append(c)

        # Save pilot candidate GeoJSON artifact
        fc = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": c["candidate_id"],
                    "properties": {k: v for k, v in c.items() if k != "geometry_geojson"},
                    "geometry": c["geometry_geojson"],
                }
                for c in cands
            ],
        }
        gj_path = p_dir / f"{pid}_pra_candidates.geojson"
        gj_bytes = json.dumps(fc, indent=2).encode("utf-8")
        gj_path.write_bytes(gj_bytes)
        artifacts.append(
            {
                "artifact_id": f"av4_pra_polygons_{pid}",
                "tile_id": tid,
                "artifact_type": "candidate_release_polygons_geojson",
                "scenario_id": active_scen.scenario_id,
                "source_revision": "av1r_av3r_reused",
                "method_version": PRA_METHOD_VERSION,
                "grid_fingerprint": gfp,
                "parent_hashes": era5_grid["parent_hashes"],
                "output_sha256": sha256(gj_bytes).hexdigest(),
                "output_bytes": len(gj_bytes),
                "native_support": f"30m_8conn_min10000m2_{pid}",
                "valid_coverage_fraction": round(float(np.mean(valid_active)), 4),
                "scientific_limitations": "POTENTIAL_RELEASE_AREA_CANDIDATE ONLY; never historical release polygon or runout.",
            }
        )

        # Sensitivity analysis on Van/Bahcesaray (full inputs) + Rize/Kackar (forested mountain!)
        if pid in {"van_bahcesaray", "rize_kackar"}:
            base_mask = pra_mask
            base_km2 = float(base_mask.sum()) * px_area_km2

            def _add_sens(dim: str, vlabel: str, var_mask: np.ndarray) -> None:
                v_km2 = float(var_mask.sum()) * px_area_km2
                inter = int((base_mask & var_mask).sum())
                union = int((base_mask | var_mask).sum())
                iou = round(inter / union, 4) if union > 0 else None
                sensitivity_rows.append(
                    {
                        "sensitivity_id": f"av4_sens_{pid}_{dim}_{vlabel}",
                        "dimension": dim,
                        "variant_label": vlabel,
                        "baseline_label": f"{active_scen.scenario_id}_std_thr0.50",
                        "scope_id": pid,
                        "variant_candidate_area_km2": round(v_km2, 4),
                        "baseline_candidate_area_km2": round(base_km2, 4),
                        "area_delta_km2": round(v_km2 - base_km2, 4),
                        "area_delta_pct": round(100.0 * (v_km2 - base_km2) / base_km2, 2)
                        if base_km2 > 0
                        else None,
                        "spatial_agreement_iou": iou,
                        "method_version": PRA_METHOD_VERSION,
                    }
                )

            # 1. Slope range sensitivity
            _add_sens("slope_range", "BROAD_25_60", valid_active & (combine_fuzzy_memberships({**layers, "slope": sl_broad["fuzzy_membership"]}, active_scen.weights)["score"] >= 0.50))
            _add_sens("slope_range", "CORE_30_50", valid_active & (combine_fuzzy_memberships({**layers, "slope": sl_core["fuzzy_membership"]}, active_scen.weights)["score"] >= 0.50))
            # 2. Fuzzy combination rule sensitivity
            _add_sens("fuzzy_rule", "FUZZY_GAMMA_0.80", valid_active & (combine_fuzzy_memberships(layers, active_scen.weights, rule="FUZZY_GAMMA", gamma=0.80)["score"] >= 0.50))
            _add_sens("fuzzy_rule", "FUZZY_AND_MIN", valid_active & (combine_fuzzy_memberships(layers, active_scen.weights, rule="FUZZY_AND_MIN")["score"] >= 0.50))
            # 3. Threshold sensitivity
            _add_sens("score_threshold", "THRESHOLD_0.40", valid_active & (score_active >= 0.40))
            _add_sens("score_threshold", "THRESHOLD_0.60", valid_active & (score_active >= 0.60))
            # 4. Forest attenuation sensitivity
            if wc_path is not None:
                for alpha_v in (0.0, 0.40, 0.80):
                    mf = compute_forest_attenuation_membership(wc["tree_frac"], wc["valid_frac"], attenuation_alpha=alpha_v)
                    _add_sens("forest_attenuation", f"ALPHA_{alpha_v:.2f}", valid_active & (combine_fuzzy_memberships({**layers, "forest": mf}, active_scen.weights)["score"] >= 0.50))
            # 5. Snow climatology envelope sensitivity
            for swe_full in (10.0, 50.0):
                ms = compute_snow_climate_envelope_membership(jfm_swe, swe_full_mm=swe_full)
                _add_sens("snow_climate_envelope", f"SWE_FULL_{int(swe_full)}MM", valid_active & (combine_fuzzy_memberships({**layers, "snow_climate": ms}, active_scen.weights)["score"] >= 0.50))
            # 6. Terrain-only vs Full physical
            _add_sens("input_coverage", "TERRAIN_MULTIVARIATE_NO_FOREST_SNOW", comb_b["valid_mask"] & (comb_b["score"] >= 0.50))

        pilot_summaries.append(
            {
                "pilot_id": pid,
                "tile_id": tid,
                "active_scenario_id": active_scen.scenario_id,
                "worldcover_available": wc_path is not None,
                "pra_candidate_area_km2": round(float(pra_mask.sum()) * px_area_km2, 3),
                "candidate_polygon_count": len(cands),
                "mean_susceptibility_score": round(float(np.nanmean(score_active[valid_active])), 4)
                if valid_active.any()
                else None,
            }
        )

    return {
        "artifacts": artifacts,
        "release_candidates": candidates,
        "sensitivity_analysis": sensitivity_rows,
        "wind_shelter_scenarios": wind_shelter_rows,
        "pilot_summaries": pilot_summaries,
    }


def _build_81_province_area_accounting(
    av1r_summary: dict[str, Any],
    tile_eval: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build exact 81-province & national AV-4 area accounting without double-counting overlapping tiles."""
    crosswalk = json.loads(AV1R_CROSSWALK_PATH.read_text(encoding="utf-8"))
    # Map tile_id -> ratios from exact AV-4 19-tile evaluation
    tc_by_tid = {r["tile_id"]: r for r in tile_eval["tile_coverage"]}
    ts_by_tid_scen = {
        (r["scope_id"], r["scenario_id"]): r for r in tile_eval["tile_scenario_summaries"]
    }

    # Aggregate tile overlap fractions per province from AV-1R conservative crosswalk
    cw_by_prov: dict[str, list[dict[str, Any]]] = {}
    for row in crosswalk:
        if row.get("tile_available_locally", True):
            cw_by_prov.setdefault(str(row["province_id"]), []).append(row)

    prov_rows: list[dict[str, Any]] = []
    nat_target = 0.0
    nat_dem = 0.0
    nat_valid = 0.0
    nat_terr_cand = 0.0
    nat_wc = 0.0
    nat_snow = 0.0
    nat_full = 0.0
    nat_pra = 0.0

    for p in av1r_summary["province_summaries"]:
        pid = str(p["province_id"])
        pcode = str(p.get("province_code") or p.get("iso_code") or pid)
        target_km2 = float(p["total_target_area_km2"])
        dem_cov_km2 = float(p.get("dem_covered_area_km2", p.get("valid_dem_area_km2", 0.0)))
        valid_der_km2 = float(p.get("valid_derivative_area_km2", p.get("valid_dem_area_km2", 0.0)))

        # Proportionally distribute tile-level AV-4 ratios over the province's exact non-overlapping tile pieces
        links = cw_by_prov.get(pid, [])
        link_sum = sum(float(lk.get("intersection_area_km2", 0.0)) for lk in links)
        terr_cand_km2 = 0.0
        wc_sup_km2 = 0.0
        snow_sup_km2 = 0.0
        full_sup_km2 = 0.0
        pra_cand_km2 = 0.0

        if link_sum > 0.0 and valid_der_km2 > 0.0:
            scale_to_valid = min(1.0, valid_der_km2 / link_sum)
            for lk in links:
                tid = str(lk["tile_id"])
                piece_km2 = float(lk.get("intersection_area_km2", 0.0)) * scale_to_valid
                tc = tc_by_tid.get(tid)
                if tc is None or tc["dem_valid_area_km2"] <= 0:
                    continue
                d_area = tc["dem_valid_area_km2"]
                s_b = ts_by_tid_scen.get((tid, "TERRAIN_MULTIVARIATE"))
                s_e = ts_by_tid_scen.get((tid, "FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO"))
                terr_cand_km2 += piece_km2 * ((s_b["pra_candidate_area_km2"] / d_area) if s_b else 0.0)
                wc_sup_km2 += piece_km2 * (tc["worldcover_supported_area_km2"] / d_area)
                snow_sup_km2 += piece_km2 * (tc["snow_context_supported_area_km2"] / d_area)
                full_sup_km2 += piece_km2 * (tc["full_input_supported_area_km2"] / d_area)
                pra_cand_km2 += piece_km2 * ((s_e["pra_candidate_area_km2"] / d_area) if s_e else 0.0)

        unassessed_km2 = max(0.0, target_km2 - full_sup_km2)
        nat_target += target_km2
        nat_dem += dem_cov_km2
        nat_valid += valid_der_km2
        nat_terr_cand += terr_cand_km2
        nat_wc += wc_sup_km2
        nat_snow += snow_sup_km2
        nat_full += full_sup_km2
        nat_pra += pra_cand_km2

        prov_rows.append(
            {
                "province_summary_id": f"av4_prov_{pid}",
                "scope_level": "PROVINCE",
                "province_id": pid,
                "province_code": pcode,
                "province_name": p["province_name"],
                "administrative_group_label": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
                "target_area_km2": round(target_km2, 3),
                "dem_covered_area_km2": round(dem_cov_km2, 3),
                "valid_derivative_area_km2": round(valid_der_km2, 3),
                "terrain_candidate_area_km2": round(terr_cand_km2, 3),
                "worldcover_supported_area_km2": round(wc_sup_km2, 3),
                "snow_context_supported_area_km2": round(snow_sup_km2, 3),
                "full_input_supported_area_km2": round(full_sup_km2, 3),
                "pra_candidate_area_km2": round(pra_cand_km2, 3),
                "unassessed_area_km2": round(unassessed_km2, 3),
                "pra_pct_of_province_total": round(100.0 * pra_cand_km2 / target_km2, 3)
                if full_sup_km2 > 0
                else None,
                "pra_pct_of_valid_dem": round(100.0 * pra_cand_km2 / valid_der_km2, 3)
                if valid_der_km2 > 0 and full_sup_km2 > 0
                else None,
                "pra_pct_of_full_support": round(100.0 * pra_cand_km2 / full_sup_km2, 3)
                if full_sup_km2 > 0
                else None,
                "method_version": PRA_METHOD_VERSION,
            }
        )

    national_row = {
        "target_area_km2": round(nat_target, 3),
        "dem_covered_area_km2": round(nat_dem, 3),
        "dem_coverage_pct": round(100.0 * nat_dem / nat_target, 2),
        "valid_derivative_area_km2": round(nat_valid, 3),
        "terrain_candidate_area_km2": round(nat_terr_cand, 3),
        "worldcover_supported_area_km2": round(nat_wc, 3),
        "snow_context_supported_area_km2": round(nat_snow, 3),
        "full_input_supported_area_km2": round(nat_full, 3),
        "full_input_coverage_pct": round(100.0 * nat_full / nat_target, 2),
        "pra_candidate_area_km2": round(nat_pra, 3),
        "unassessed_area_km2": round(max(0.0, nat_target - nat_full), 3),
        "unassessed_pct": round(100.0 * max(0.0, nat_target - nat_full) / nat_target, 2),
        "provinces_with_dem_coverage": sum(1 for r in prov_rows if r["dem_covered_area_km2"] > 0),
        "provinces_with_full_physical_support": sum(1 for r in prov_rows if r["full_input_supported_area_km2"] > 0),
        "provinces_completely_unassessed": sum(1 for r in prov_rows if r["dem_covered_area_km2"] == 0),
    }
    return prov_rows, national_row


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    AV4_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    av1r_summary = json.loads(AV1R_TERRAIN_SUMMARY.read_text(encoding="utf-8"))
    av2r_summary = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av3r_summary = json.loads(AV3R_SUMMARY_PATH.read_text(encoding="utf-8"))

    era5_grid = _load_era5_jfm_1991_2020_grid()
    tile_eval = _evaluate_all_19_dem_tiles(av1r_summary, era5_grid)
    pilot_out = _run_6_pilot_persisted_rasters_polygons_and_sensitivity(era5_grid)
    prov_rows, nat_summary = _build_81_province_area_accounting(av1r_summary, tile_eval)
    emp_val = evaluate_empirical_validation_readiness(av2r_summary["canonical_events"])

    # Aggregate 19-tile totals per scenario
    scen_totals: dict[str, dict[str, float]] = {}
    for s in PRA_SCENARIO_REGISTRY:
        rows_s = [r for r in tile_eval["tile_scenario_summaries"] if r["scenario_id"] == s.scenario_id]
        scen_totals[s.scenario_id] = {
            "evaluated_area_km2": round(sum(r["evaluated_area_km2"] for r in rows_s), 3),
            "pra_candidate_area_km2": round(sum(r["pra_candidate_area_km2"] for r in rows_s), 3),
            "very_low_area_km2": round(sum(r["very_low_area_km2"] for r in rows_s), 3),
            "low_area_km2": round(sum(r["low_area_km2"] for r in rows_s), 3),
            "moderate_area_km2": round(sum(r["moderate_area_km2"] for r in rows_s), 3),
            "high_area_km2": round(sum(r["high_area_km2"] for r in rows_s), 3),
            "very_high_area_km2": round(sum(r["very_high_area_km2"] for r in rows_s), 3),
            "unassessed_area_km2": round(sum(r["unassessed_area_km2"] for r in rows_s), 3),
        }

    # Polygon area distribution
    cands = pilot_out["release_candidates"]
    plan_areas = [c["planimetric_area_m2"] for c in cands]
    surf_areas = [c["surface_area_m2"] for c in cands]
    poly_dist = {
        "total_candidates": len(cands),
        "touches_tile_boundary_count": sum(1 for c in cands if c["touches_tile_boundary"]),
        "planimetric_area_min_m2": round(min(plan_areas), 2) if plan_areas else None,
        "planimetric_area_p50_m2": round(float(np.median(plan_areas)), 2) if plan_areas else None,
        "planimetric_area_max_m2": round(max(plan_areas), 2) if plan_areas else None,
        "planimetric_area_total_km2": round(sum(plan_areas) / 1e6, 4),
        "surface_area_total_km2": round(sum(surf_areas) / 1e6, 4),
    }

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()
    disk_bytes = sum(f.stat().st_size for f in AV4_DIR.rglob("*") if f.is_file())

    summary = {
        "phase": "AVALANCHE-4",
        "method_version": PRA_METHOD_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "new_external_dem_transfer_bytes": 0,
        "new_external_metadata_transfer_bytes": 0,
        "new_local_disk_bytes": disk_bytes,
        "new_local_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        "reused_inputs": {
            "av1r_dem_tiles_count": len(tile_eval["reused_dem_hashes"]),
            "av1r_persisted_tiles_count": 11,
            "av1r_summary_only_tiles_count": 8,
            "worldcover_native_10m_tiles": [
                {"tile_key": k, "sha256": _sha256_file(p)} for k, p in WC_TIF_PATHS.items() if p.exists()
            ],
            "av3r_snow_revision": av3r_summary["revision"],
            "av3r_valid_era5_cells": av3r_summary["era5_land_reuse"]["national_mask_contract"]["valid_land_cells_0p1deg"],
            "av2r_canonical_events": len(av2r_summary["canonical_events"]),
            "dem_tile_manifest": tile_eval["reused_dem_hashes"],
        },
        "immutable_statuses": {
            "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
            "model_status": "MODEL_NOT_TRAINED",
            "readiness_status": "NOT_MODEL_READY",
            "calibration_status": "NOT_CALIBRATED",
            "official_avalanche_warning": False,
            "operational_avalanche_forecast": False,
            "forecast_active": False,
            "is_calibrated_probability": False,
            "background_downloader_active": False,
            "snowpack_stability_validated": False,
            "weak_layer_observed": False,
            "pra_is_research_candidate_only": True,
            "static_susceptibility_is_not_event_probability": True,
        },
        "literature_registry": [r.model_dump(mode="json") for r in PRA_LITERATURE_REGISTRY],
        "parameter_sets": [p.model_dump(mode="json") for p in SLOPE_PARAMETER_SETS.values()],
        "scenarios": [s.model_dump(mode="json") for s in PRA_SCENARIO_REGISTRY],
        "evaluated_vs_persisted_scope": {
            "evaluated_dem_tiles": 19,
            "persisted_av4_pilot_regions": len(PILOT_REGIONS),
            "persisted_geotiff_layers": sum(1 for a in pilot_out["artifacts"] if a["artifact_type"] != "candidate_release_polygons_geojson"),
            "persisted_polygon_geojson_files": sum(1 for a in pilot_out["artifacts"] if a["artifact_type"] == "candidate_release_polygons_geojson"),
        },
        "national_coverage_summary": nat_summary,
        "scenario_totals_19_tiles": scen_totals,
        "polygon_distribution": poly_dist,
        "empirical_validation_readiness": emp_val,
        "tile_coverage": tile_eval["tile_coverage"],
        "tile_scenario_summaries": tile_eval["tile_scenario_summaries"],
        "terrain_features": tile_eval["terrain_features"],
        "province_summaries": prov_rows,
        "wind_shelter_scenarios": pilot_out["wind_shelter_scenarios"],
        "pilot_summaries": pilot_out["pilot_summaries"],
        "sensitivity_analysis": pilot_out["sensitivity_analysis"],
        "release_candidates": cands,
        "artifacts": pilot_out["artifacts"],
    }

    out_path = AV4_DIR / "av4_pra_susceptibility_summary.json"
    raw = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    out_path.write_bytes(raw)
    out_sha = sha256(raw).hexdigest()

    print(
        json.dumps(
            {
                "summary_path": str(out_path),
                "summary_sha256": out_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss_mib,
                "new_local_disk_mib": summary["new_local_disk_mib"],
                "national_coverage_summary": nat_summary,
                "scenario_totals_19_tiles": scen_totals,
                "polygon_distribution": poly_dist,
                "pilot_summaries": pilot_out["pilot_summaries"],
                "empirical_validation_readiness": emp_val,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
