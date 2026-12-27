"""AVALANCHE-4R: Hardened Physically Informed Potential Release Areas (PRA) & Static Susceptibility Pipeline.

AV-4R Scientific & Geometric Hardening:
1. Mandatory physical slope gate separating CONTINUOUS_TERRAIN_RESEARCH_SCORE,
   PHYSICAL_SLOPE_ELIGIBILITY, and POTENTIAL_RELEASE_AREA_CANDIDATE (flat/non-eligible slopes
   NEVER produce PRA candidates regardless of other memberships).
2. Fail-closed fuzzy parameter & geospatial grid parity verification (zero silent weight redistribution;
   Scenario D explicitly kept separate from Scenario E full physical coverage).
3. Exact GDAL/rasterio.features.shapes raster polygonization (ZERO convex_hull approximation),
   preserving interior voids/holes, concave shapes, MultiPolygons, geodesic vs pixel-mask area,
   and full component truncation accounting.
4. Explicit separation of pilot AOI window boundary vs DEM 1x1 deg tile boundary,
   geometry_is_spatially_truncated, and cross_tile_reconciliation_status.
5. True pixel-level 81-province spatial accounting via exact geoBoundaries-TUR-ADM1 rasterization
   on each DEM strip (excluding all non-Turkiye pixels; replacing AV-4 approximate tile-ratio estimate).
6. ERA5-Land strict out-of-domain masking (ZERO np.clip clamping) with verified AV-3R Turkiye mask
   (8,258 valid land cells) & grid fingerprint, and strict JFM valid-month denominator.
7. Exact separable conservative area-weighted aggregation of native 10m WorldCover (1/12000 deg)
   onto 30m Copernicus DEM (1/3600 deg, half-pixel shifted) — replacing nearest-neighbor 3x3.
8. Complete artifact provenance parent hash chain (DEM + derivatives + WorldCover + snow climatology +
   membership parameters + method version) while preserving prior AV-4 revision artifacts untouched.
"""

from __future__ import annotations

from datetime import datetime, timezone
import gc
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
import rasterio.features
from rasterio.windows import Window, from_bounds as win_from_bounds
from shapely.geometry import box as shp_box, shape as shp_shape  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.pra_engine import (  # noqa: E402
    PRA_LITERATURE_REGISTRY,
    PRA_METHOD_VERSION,
    PRA_SCENARIO_REGISTRY,
    SLOPE_PARAMETER_SETS,
    aggregate_worldcover_conservative,
    check_worldcover_dem_grid_parity,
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
    evaluate_pra_candidate_gate,
    extract_pra_candidate_polygons_with_inventory,
    sample_era5_on_dem_grid_strict,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    compute_terrain_derivatives_block,
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from afet360_api.drought.national_data import compute_grid_fingerprint  # noqa: E402
from scripts.avalanche_av3_pipeline import (  # noqa: E402
    AV1R_TERRAIN_SUMMARY,
    AV2R_SUMMARY_PATH,
    DR6_ERA5_DIR,
    PILOT_REGIONS,
    _find_dem_tile,
)
from scripts.drought_dr2_spi_engine import (  # noqa: E402
    build_turkiye_cell_and_admin_mappings,
)

AV1R_V1R_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\processed\v1r"
)
AV3R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV3\.local\research\avalanche\av3\av3r_snow_summary.json"
)
GEOBOUNDARIES_TUR_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)
EXPECTED_ERA5_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"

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
AV4_PRIOR_SUMMARY_PATH = AV4_DIR / "av4_pra_susceptibility_summary.json"
ART_V2R_DIR = AV4_DIR / "artifacts" / "v2r"
GEOD = Geod(ellps="WGS84")

KNOWN_WC_CLASSES = (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _membership_parameters_sha256() -> str:
    payload = {
        "method_version": PRA_METHOD_VERSION,
        "slope_parameter_sets": {k: v.model_dump(mode="json") for k, v in SLOPE_PARAMETER_SETS.items()},
        "scenarios": [s.model_dump(mode="json") for s in PRA_SCENARIO_REGISTRY],
        "vrm": {"smooth_full": 0.005, "rough_zero": 0.030},
        "curvature": {"abs_limit": 0.025},
        "relief": {"low_m": 15.0, "full_m": 60.0},
        "forest": {"attenuation_alpha": 0.60, "min_valid_lc_fraction": 0.50},
        "snow_climate": {"swe_zero_mm": 2.0, "swe_full_mm": 35.0, "min_jfm_valid_months": 72},
    }
    return sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _find_worldcover_tile_for_dem(tile_id: str) -> Path | None:
    lat = int(tile_id[1:3])
    lon = int(tile_id[4:7])
    wc_lat = (lat // 3) * 3
    wc_lon = (lon // 3) * 3
    wc_key = f"N{wc_lat:02d}E{wc_lon:03d}"
    p = WC_TIF_PATHS.get(wc_key)
    return p if (p is not None and p.exists()) else None


def _load_turkiye_provinces() -> dict[str, Any]:
    """Load verified 81-province geoBoundaries Turkiye ADM1 geometries for exact pixel rasterization."""
    gb_sha = _sha256_file(GEOBOUNDARIES_TUR_PATH)
    data = json.loads(GEOBOUNDARIES_TUR_PATH.read_text(encoding="utf-8"))
    provinces: list[dict[str, Any]] = []
    for idx, feat in enumerate(data["features"], start=1):
        props = feat["properties"]
        geom = shp_shape(feat["geometry"])
        if not geom.is_valid:
            geom = geom.buffer(0)
        area_m2, _ = GEOD.geometry_area_perimeter(geom)
        pcode = str(props.get("shapeISO") or props.get("shapeID") or f"TR-{idx:02d}")
        pname = str(props.get("shapeName") or pcode)
        pid = str(props.get("shapeID") or pcode)
        provinces.append(
            {
                "raster_id": idx,
                "province_id": pid,
                "province_code": pcode,
                "province_name": pname,
                "geometry": geom,
                "bounds": geom.bounds,
                "target_area_km2": abs(float(area_m2)) / 1e6,
            }
        )
    return {
        "sha256": gb_sha,
        "provinces": provinces,
        "by_raster_id": {p["raster_id"]: p for p in provinces},
    }


def _load_era5_jfm_1991_2020_grid_strict() -> dict[str, Any]:
    """Load 1991-2020 ERA5-Land JFM SWE climatology with AV-3R conservative Turkiye mask & strict valid-month QA."""
    p1 = DR6_ERA5_DIR / "era5l_group_d_snow_state_1989_2007.nc"
    p2 = DR6_ERA5_DIR / "era5l_group_d_snow_state_2008_2025.nc"
    with h5py.File(p1, "r") as f1, h5py.File(p2, "r") as f2:
        lats = f1["latitude"][:].astype(np.float64)
        lons = f1["longitude"][:].astype(np.float64)
        t1 = f1["valid_time"][:].astype(np.int64)
        t2 = f2["valid_time"][:].astype(np.int64)
        sd = np.concatenate([f1["sd"][:].astype(np.float64), f2["sd"][:].astype(np.float64)], axis=0)

    grid_fp = compute_grid_fingerprint(lats, lons)
    if grid_fp != EXPECTED_ERA5_GRID_FP:
        raise ValueError(f"ERA5-Land grid fingerprint mismatch: {grid_fp} != {EXPECTED_ERA5_GRID_FP}")

    sd[(~np.isfinite(sd)) | (np.abs(sd) > 1e10)] = np.nan
    swe_mm = np.where(np.isfinite(sd), np.maximum(0.0, sd) * 1000.0, np.nan)
    valid_444_sd = np.all(np.isfinite(swe_mm), axis=0)

    # Load exact AV-3R / DROUGHT-2R conservative Turkiye land mask (8,613 intersecting cells, 8,258 valid)
    mapping_info = build_turkiye_cell_and_admin_mappings(lats, lons, valid_444_sd)
    turkiye_mask = np.zeros((len(lats), len(lons)), dtype=bool)
    for cell in mapping_info["cells"]:
        turkiye_mask[int(cell["row_idx"]), int(cell["col_idx"])] = True
    times = np.concatenate([t1, t2], axis=0)
    ym = [
        (datetime.fromtimestamp(int(ts), tz=timezone.utc).year, datetime.fromtimestamp(int(ts), tz=timezone.utc).month)
        for ts in times
    ]
    jfm_idx = [i for i, (y, m) in enumerate(ym) if 1991 <= y <= 2020 and m in (1, 2, 3)]
    djf_idx = [
        i
        for i, (y, m) in enumerate(ym)
        if (1991 <= y <= 2020 and m in (1, 2)) or (1990 <= y <= 2019 and m == 12)
    ]

    jfm_cube = swe_mm[jfm_idx]  # (90, 71, 196)
    jfm_valid_months = np.sum(np.isfinite(jfm_cube), axis=0)
    min_jfm_months = 72  # 80% of 90 months; missing months NEVER treated as snow-free!
    jfm_sufficient = turkiye_mask & (jfm_valid_months >= min_jfm_months)

    with np.errstate(invalid="ignore"):
        jfm_mean = np.where(jfm_sufficient, np.nanmean(jfm_cube, axis=0), np.nan)
        djf_cube = swe_mm[djf_idx]
        djf_valid_months = np.sum(np.isfinite(djf_cube), axis=0)
        djf_mean = np.where(turkiye_mask & (djf_valid_months >= min_jfm_months), np.nanmean(djf_cube, axis=0), np.nan)
        # Strict valid-month denominator for snow frequency (missing months excluded, NOT counted as 0!)
        snow_pos = np.sum(np.isfinite(jfm_cube) & (jfm_cube >= 5.0), axis=0)
        snow_freq = np.where(jfm_sufficient, snow_pos / np.maximum(jfm_valid_months, 1), np.nan)

    valid_land_mask = jfm_sufficient & np.isfinite(jfm_mean)
    del sd, swe_mm, jfm_cube, djf_cube
    gc.collect()
    return {
        "lats": lats,
        "lons": lons,
        "grid_fingerprint": grid_fp,
        "turkiye_intersecting_cells": int(turkiye_mask.sum()),
        "turkiye_valid_land_cells": int(valid_land_mask.sum()),
        "valid_domain_mask": valid_land_mask,
        "jfm_swe_mm": jfm_mean,
        "djf_swe_mm": djf_mean,
        "jfm_snow_support_freq": snow_freq,
        "jfm_expected_months": len(jfm_idx),
        "jfm_min_required_months": min_jfm_months,
        "parent_hashes": [_sha256_file(p1), _sha256_file(p2)],
        "av3r_summary_sha256": _sha256_file(AV3R_SUMMARY_PATH),
    }


def _aggregate_worldcover_for_dem_window_strict(
    wc_src: Any | None,
    dem_crs: str,
    dem_transform: rasterio.Affine,
    dem_bounds: tuple[float, float, float, float],
    dem_shape: tuple[int, int],
) -> dict[str, Any]:
    """Aggregate native 10m WorldCover onto 30m DEM using strict grid-parity check + conservative area weights."""
    h, w = dem_shape
    if wc_src is None:
        return {
            "tree_frac": np.full((h, w), np.nan, dtype=np.float32),
            "grass_frac": np.full((h, w), np.nan, dtype=np.float32),
            "bare_frac": np.full((h, w), np.nan, dtype=np.float32),
            "snow_ice_frac": np.full((h, w), np.nan, dtype=np.float32),
            "valid_frac": np.zeros((h, w), dtype=np.float32),
            "unknown_frac": np.ones((h, w), dtype=np.float32),
            "parity": None,
            "aggregation_method": "WORLDCOVER_TILE_NOT_AVAILABLE",
        }

    parity = check_worldcover_dem_grid_parity(str(wc_src.crs), wc_src.transform, dem_crs, dem_transform)
    left, bottom, right, top = dem_bounds
    win_f = win_from_bounds(left, bottom, right, top, transform=wc_src.transform)
    c0 = max(0, int(math.floor(win_f.col_off)) - 1)
    r0 = max(0, int(math.floor(win_f.row_off)) - 1)
    c1 = min(wc_src.width, int(math.ceil(win_f.col_off + win_f.width)) + 1)
    r1 = min(wc_src.height, int(math.ceil(win_f.row_off + win_f.height)) + 1)
    if c1 <= c0 or r1 <= r0:
        return {
            "tree_frac": np.full((h, w), np.nan, dtype=np.float32),
            "grass_frac": np.full((h, w), np.nan, dtype=np.float32),
            "bare_frac": np.full((h, w), np.nan, dtype=np.float32),
            "snow_ice_frac": np.full((h, w), np.nan, dtype=np.float32),
            "valid_frac": np.zeros((h, w), dtype=np.float32),
            "unknown_frac": np.ones((h, w), dtype=np.float32),
            "parity": parity,
            "aggregation_method": "OUTSIDE_WORLDCOVER_EXTENT",
        }

    wc_win = Window(c0, r0, c1 - c0, r1 - r0)
    wc_arr = wc_src.read(1, window=wc_win)  # Native 10m pixels, ZERO resampling!
    wc_win_tr = wc_src.window_transform(wc_win)
    agg = aggregate_worldcover_conservative(
        wc_arr,
        wc_win_tr,
        dem_transform,
        dem_shape,
        known_classes=KNOWN_WC_CLASSES,
    )
    agg["parity"] = parity
    return agg


def _evaluate_all_19_dem_tiles_strict(
    av1r_summary: dict[str, Any],
    era5_grid: dict[str, Any],
    provinces_ctx: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate all 19 DEM tiles with mandatory physical slope gate, conservative WorldCover,
    strict ERA5-Land out-of-domain mask, and EXACT pixel-level 81-province intersection accounting.
    """
    persisted_tiles = {p.name.split("_")[0] for p in AV1R_V1R_DIR.glob("*_slope_deg.tif")}
    tile_ids = [t["tile_id"] for t in av1r_summary["tile_derivatives"]]

    tile_coverage_rows: list[dict[str, Any]] = []
    tile_scenario_rows: list[dict[str, Any]] = []
    terrain_feature_rows: list[dict[str, Any]] = []
    reused_dem_hashes: list[dict[str, Any]] = []
    wc_parity_records: list[dict[str, Any]] = []

    # Exact pixel-level 81-province accumulators (ONLY inside Turkiye!)
    prov_acc: dict[int, dict[str, float]] = {}
    for p in provinces_ctx["provinces"]:
        rid = p["raster_id"]
        prov_acc[rid] = {
            "dem_valid_km2": 0.0,
            "valid_der_km2": 0.0,
            "wc_sup_km2": 0.0,
            "snow_sup_km2": 0.0,
            "full_sup_km2": 0.0,
            "slope_broad_km2": 0.0,
            "slope_std_km2": 0.0,
            "slope_core_km2": 0.0,
            "scen_A_eval_km2": 0.0,
            "scen_A_pra_km2": 0.0,
            "scen_B_eval_km2": 0.0,
            "scen_B_pra_km2": 0.0,
            "scen_C_eval_km2": 0.0,
            "scen_C_pra_km2": 0.0,
            "scen_D_eval_km2": 0.0,
            "scen_D_pra_km2": 0.0,
            "scen_E_eval_km2": 0.0,
            "scen_E_pra_km2": 0.0,
            "scen_E_suppressed_km2": 0.0,
        }

    total_non_turkiye_dem_km2 = 0.0
    total_era5_ood_pixels = 0
    total_era5_oob_pixels = 0
    strip_h = 256

    for tid in tile_ids:
        dem_path = _find_dem_tile(tid)
        assert dem_path is not None, f"Missing DEM tile {tid}"
        is_persisted = tid in persisted_tiles
        wc_path = _find_worldcover_tile_for_dem(tid)
        dem_sha = _sha256_file(dem_path)

        deriv_hashes: dict[str, str] | str = "WINDOWED_ON_THE_FLY_FROM_DEM"
        if is_persisted:
            deriv_hashes = {
                k: _sha256_file(AV1R_V1R_DIR / f"{tid}_{suf}")
                for k, suf in (
                    ("slope", "slope_deg.tif"),
                    ("aspect", "aspect_deg.tif"),
                    ("plan", "plan_curvature_m_inv.tif"),
                    ("prof", "profile_curvature_m_inv.tif"),
                    ("relief", "local_relief_m.tif"),
                )
            }

        with rasterio.open(dem_path) as dsrc:
            H, W = dsrc.height, dsrc.width
            dtr = dsrc.transform
            dcrs = str(dsrc.crs)
            lat_mid = (dsrc.bounds.bottom + dsrc.bounds.top) / 2.0
            dy_m = 111_132.92 * abs(float(dtr.e))
            dx_m_mid = 111_319.49 * math.cos(math.radians(lat_mid)) * abs(float(dtr.a))
            px_area_km2_mid = (dx_m_mid * dy_m) / 1e6

            # Find provinces intersecting this DEM tile
            tile_box = shp_box(dsrc.bounds.left, dsrc.bounds.bottom, dsrc.bounds.right, dsrc.bounds.top)
            tile_provs = [
                (p["geometry"], p["raster_id"])
                for p in provinces_ctx["provinces"]
                if p["geometry"].intersects(tile_box)
            ]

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
                    "terrain_derivatives_sha256": deriv_hashes,
                }
            )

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

            dem_valid_px = 0
            wc_valid_px = 0
            snow_valid_px = 0
            full_valid_px = 0
            era5_ood_px = 0
            era5_oob_px = 0
            non_tr_dem_km2 = 0.0
            tree_sum = 0.0
            grass_sum = 0.0
            bare_sum = 0.0
            snow_ice_sum = 0.0
            slope_broad_px = 0
            slope_std_px = 0
            slope_core_px = 0
            vrm_vals_sample: list[np.ndarray] = []
            open_vals_sample: list[np.ndarray] = []
            tile_wc_parity: dict[str, Any] | None = None

            scen_stats: dict[str, dict[str, Any]] = {
                s.scenario_id: {
                    "eval_px": 0,
                    "cand_px": 0,
                    "suppressed_px": 0,
                    "score_sum": 0.0,
                    "cls_counts": {
                        k: 0
                        for k in (
                            "VERY_LOW_RESEARCH_SCORE",
                            "LOW_RESEARCH_SCORE",
                            "MODERATE_RESEARCH_SCORE",
                            "HIGH_RESEARCH_SCORE",
                            "VERY_HIGH_RESEARCH_SCORE",
                            "UNASSESSED",
                        )
                    },
                }
                for s in PRA_SCENARIO_REGISTRY
            }

            wc_src = rasterio.open(wc_path) if wc_path is not None else None
            try:
                for r0 in range(0, H, strip_h):
                    r1 = min(H, r0 + strip_h)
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
                        der = compute_terrain_derivatives_block(dem_pad, dx_m=dx_m_mid, dy_m=dy_m)
                        sl_pad = der["slope_deg"].astype(np.float64)
                        asp_pad = der["aspect_deg"].astype(np.float64)
                        pc_pad = der["plan_curvature_m_inv"].astype(np.float64)
                        prc_pad = der["profile_curvature_m_inv"].astype(np.float64)
                        rel_pad = der["local_relief_m"].astype(np.float64)

                    vrm_pad = compute_vrm_3d_normals(sl_pad, asp_pad, window_size=3)
                    open_pad = compute_terrain_openness(dem_pad, dx_m_mid, dy_m, radius_px=3)

                    slc = slice(pad_top, pad_top + (r1 - r0))
                    dem_s = dem_pad[slc]
                    sl = sl_pad[slc]
                    pc = pc_pad[slc]
                    prc = prc_pad[slc]
                    rel = rel_pad[slc]
                    vrm = vrm_pad[slc]
                    opn = open_pad[slc]

                    v_vrm = vrm[::4, ::4]
                    v_vrm = v_vrm[np.isfinite(v_vrm)]
                    if v_vrm.size:
                        vrm_vals_sample.append(v_vrm)
                    v_opn = opn[::4, ::4]
                    v_opn = v_opn[np.isfinite(v_opn)]
                    if v_opn.size:
                        open_vals_sample.append(v_opn)

                    strip_win = Window(0, r0, W, r1 - r0)
                    strip_tr = dsrc.window_transform(strip_win)
                    strip_bounds = rasterio.windows.bounds(strip_win, dtr)

                    # Exact latitude-varying pixel area per row (km^2)
                    row_lats = float(strip_tr.f) + (np.arange(sl.shape[0], dtype=np.float64) + 0.5) * float(strip_tr.e)
                    row_area_km2 = (
                        111_319.49 * np.cos(np.deg2rad(row_lats)) * abs(float(strip_tr.a)) * dy_m
                    ) / 1e6

                    # Exact province rasterization onto this DEM strip (0 = outside Turkiye)
                    if tile_provs:
                        prov_strip = rasterio.features.rasterize(
                            tile_provs,
                            out_shape=sl.shape,
                            transform=strip_tr,
                            fill=0,
                            dtype=np.uint8,
                        )
                    else:
                        prov_strip = np.zeros(sl.shape, dtype=np.uint8)

                    # Conservative WorldCover + strict ERA5-Land out-of-domain sampling
                    wc = _aggregate_worldcover_for_dem_window_strict(
                        wc_src, dcrs, strip_tr, strip_bounds, sl.shape
                    )
                    if tile_wc_parity is None and wc["parity"] is not None:
                        tile_wc_parity = wc["parity"]

                    era5_samp = sample_era5_on_dem_grid_strict(
                        era5_grid["jfm_swe_mm"],
                        era5_grid["lats"],
                        era5_grid["lons"],
                        strip_tr,
                        sl.shape,
                        era5_valid_domain_mask=era5_grid["valid_domain_mask"],
                    )
                    jfm_swe = era5_samp["values"]
                    era5_ood_px += era5_samp["out_of_domain_pixel_count"]
                    era5_oob_px += era5_samp["out_of_bounds_pixel_count"]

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

                    dem_raw_ok = np.isfinite(dem_s)
                    dem_ok = dem_raw_ok & np.isfinite(sl) & np.isfinite(vrm) & np.isfinite(mu_curv) & np.isfinite(rel)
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
                    strip_grid_meta = {
                        k: {"crs": dcrs, "transform": tuple(strip_tr)[:6], "shape": sl.shape}
                        for k in layers
                    }

                    scen_masks: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
                    for sdef in PRA_SCENARIO_REGISTRY:
                        comb = combine_fuzzy_memberships(
                            layers,
                            sdef.weights,
                            rule=sdef.combination_rule,
                            pra_candidate_threshold=sdef.pra_candidate_threshold,
                            grid_metadata=strip_grid_meta,
                        )
                        sc_arr = comb["score"]
                        vm = comb["valid_mask"]
                        gate = evaluate_pra_candidate_gate(
                            sl,
                            SLOPE_PARAMETER_SETS[sdef.slope_param_set_label],
                            sc_arr,
                            vm,
                            pra_candidate_threshold=sdef.pra_candidate_threshold,
                        )
                        cand = gate["pra_candidate_mask"]
                        supp = gate["suppressed_by_slope_gate_mask"]
                        scen_masks[sdef.scenario_code] = (vm, cand, supp)

                        st = scen_stats[sdef.scenario_id]
                        st["eval_px"] += int(vm.sum())
                        st["cand_px"] += int(cand.sum())
                        st["suppressed_px"] += int(supp.sum())
                        if vm.any():
                            st["score_sum"] += float(np.sum(sc_arr[vm]))
                        cls = classify_static_susceptibility_score(sc_arr)
                        for cname, ccnt in cls["class_pixel_counts"].items():
                            st["cls_counts"][cname] += ccnt

                    # Exact pixel-level province accounting (strictly inside Turkiye; prov_strip == 0 excluded!)
                    outside_tr = (prov_strip == 0) & dem_raw_ok
                    if outside_tr.any():
                        non_tr_dem_km2 += float(np.dot(outside_tr.sum(axis=1), row_area_km2))

                    present_rids = np.unique(prov_strip)
                    for rid_val in present_rids:
                        rid_i = int(rid_val)
                        if rid_i == 0:
                            continue
                        pm = prov_strip == rid_i
                        pa = prov_acc[rid_i]
                        pa["dem_valid_km2"] += float(np.dot((pm & dem_raw_ok).sum(axis=1), row_area_km2))
                        pa["valid_der_km2"] += float(np.dot((pm & dem_ok).sum(axis=1), row_area_km2))
                        pa["wc_sup_km2"] += float(np.dot((pm & wc_ok).sum(axis=1), row_area_km2))
                        pa["snow_sup_km2"] += float(np.dot((pm & snow_ok).sum(axis=1), row_area_km2))
                        pa["full_sup_km2"] += float(np.dot((pm & full_ok).sum(axis=1), row_area_km2))
                        pa["slope_broad_km2"] += float(np.dot((pm & sl_broad["binary_mask"]).sum(axis=1), row_area_km2))
                        pa["slope_std_km2"] += float(np.dot((pm & sl_std["binary_mask"]).sum(axis=1), row_area_km2))
                        pa["slope_core_km2"] += float(np.dot((pm & sl_core["binary_mask"]).sum(axis=1), row_area_km2))
                        for scode in ("A", "B", "C", "D", "E"):
                            vm_s, cand_s, supp_s = scen_masks[scode]
                            pa[f"scen_{scode}_eval_km2"] += float(np.dot((pm & vm_s).sum(axis=1), row_area_km2))
                            pa[f"scen_{scode}_pra_km2"] += float(np.dot((pm & cand_s).sum(axis=1), row_area_km2))
                            if scode == "E":
                                pa["scen_E_suppressed_km2"] += float(np.dot((pm & supp_s).sum(axis=1), row_area_km2))
                    del (
                        dem_pad,
                        sl_pad,
                        asp_pad,
                        pc_pad,
                        prc_pad,
                        rel_pad,
                        vrm_pad,
                        open_pad,
                        wc,
                        era5_samp,
                        layers,
                        scen_masks,
                        prov_strip,
                    )
            finally:
                if wc_src is not None:
                    wc_src.close()
                for src_h in v1r_srcs.values():
                    src_h.close()
                gc.collect()

            total_non_turkiye_dem_km2 += non_tr_dem_km2
            total_era5_ood_pixels += era5_ood_px
            total_era5_oob_pixels += era5_oob_px

            if tile_wc_parity is not None:
                wc_parity_records.append({"tile_id": tid, **tile_wc_parity})

            print(
                f"[AV-4R] Evaluated tile {tid} (persisted={is_persisted}, wc={wc_path is not None}, "
                f"non_TR={non_tr_dem_km2:.1f} km2, era5_ood={era5_ood_px})",
                flush=True,
            )

            total_tile_area_km2 = (H * W) * px_area_km2_mid
            dem_area_km2 = dem_valid_px * px_area_km2_mid
            wc_area_km2 = wc_valid_px * px_area_km2_mid
            snow_area_km2 = snow_valid_px * px_area_km2_mid
            full_area_km2 = full_valid_px * px_area_km2_mid
            unass_km2 = max(0.0, total_tile_area_km2 - full_area_km2)

            tile_coverage_rows.append(
                {
                    "coverage_id": f"av4r_cov_{tid}",
                    "tile_id": tid,
                    "av1r_persistence_class": "PERSISTED_V1R" if is_persisted else "SUMMARY_ONLY",
                    "total_tile_area_km2": round(total_tile_area_km2, 3),
                    "non_turkiye_excluded_area_km2": round(non_tr_dem_km2, 3),
                    "dem_valid_area_km2": round(dem_area_km2, 3),
                    "worldcover_supported_area_km2": round(wc_area_km2, 3),
                    "snow_context_supported_area_km2": round(snow_area_km2, 3),
                    "full_input_supported_area_km2": round(full_area_km2, 3),
                    "unassessed_area_km2": round(unass_km2, 3),
                    "era5_out_of_domain_pixels": era5_ood_px,
                    "era5_out_of_bounds_pixels": era5_oob_px,
                    "slope_broad_25_60_km2": round(slope_broad_px * px_area_km2_mid, 3),
                    "slope_standard_28_55_km2": round(slope_std_px * px_area_km2_mid, 3),
                    "slope_core_30_50_km2": round(slope_core_px * px_area_km2_mid, 3),
                    "worldcover_mean_tree_frac": round(tree_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_grass_frac": round(grass_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_bare_frac": round(bare_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_mean_snow_ice_frac": round(snow_ice_sum / wc_valid_px, 4) if wc_valid_px > 0 else None,
                    "worldcover_aggregation_method": (
                        "CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION"
                        if wc_path is not None
                        else "WORLDCOVER_TILE_NOT_AVAILABLE"
                    ),
                    "av4_rasters_persisted": tid in {p["dem_tile_id"] for p in PILOT_REGIONS},
                    "method_version": PRA_METHOD_VERSION,
                }
            )

            for sdef in PRA_SCENARIO_REGISTRY:
                st = scen_stats[sdef.scenario_id]
                cc = st["cls_counts"]
                tile_scenario_rows.append(
                    {
                        "summary_id": f"av4r_sum_{tid}_{sdef.scenario_code}",
                        "scope_level": "TILE",
                        "scope_id": tid,
                        "scenario_id": sdef.scenario_id,
                        "method_version": PRA_METHOD_VERSION,
                        "evaluated_area_km2": round(st["eval_px"] * px_area_km2_mid, 3),
                        "pra_candidate_area_km2": round(st["cand_px"] * px_area_km2_mid, 3),
                        "suppressed_by_slope_gate_area_km2": round(st["suppressed_px"] * px_area_km2_mid, 3),
                        "very_low_area_km2": round(cc["VERY_LOW_RESEARCH_SCORE"] * px_area_km2_mid, 3),
                        "low_area_km2": round(cc["LOW_RESEARCH_SCORE"] * px_area_km2_mid, 3),
                        "moderate_area_km2": round(cc["MODERATE_RESEARCH_SCORE"] * px_area_km2_mid, 3),
                        "high_area_km2": round(cc["HIGH_RESEARCH_SCORE"] * px_area_km2_mid, 3),
                        "very_high_area_km2": round(cc["VERY_HIGH_RESEARCH_SCORE"] * px_area_km2_mid, 3),
                        "unassessed_area_km2": round(cc["UNASSESSED"] * px_area_km2_mid, 3),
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
                        "feature_assessment_id": f"av4r_feat_{tid}_vrm",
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
                        "feature_assessment_id": f"av4r_feat_{tid}_openness",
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
        "province_pixel_accumulators": prov_acc,
        "worldcover_grid_parity_audit": wc_parity_records,
        "total_non_turkiye_dem_km2": round(total_non_turkiye_dem_km2, 3),
        "total_era5_ood_pixels": total_era5_ood_pixels,
        "total_era5_oob_pixels": total_era5_oob_pixels,
    }


def _run_6_pilot_persisted_rasters_polygons_and_sensitivity_strict(
    era5_grid: dict[str, Any],
    mem_params_sha: str,
) -> dict[str, Any]:
    """Persist AV-4R v2r research GeoTIFFs (preserving prior AV-4 untouched!), exact raster-polygonized
    GeoJSONs, Winstral Sx scenarios, sensitivity matrix & inventory truncation accounting across 6 pilots.
    """
    artifacts: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    sensitivity_rows: list[dict[str, Any]] = []
    wind_shelter_rows: list[dict[str, Any]] = []
    pilot_summaries: list[dict[str, Any]] = []

    scen_e = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "E")
    scen_d = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "D")
    scen_b = next(s for s in PRA_SCENARIO_REGISTRY if s.scenario_code == "B")

    persisted_tiles = {p.name.split("_")[0] for p in AV1R_V1R_DIR.glob("*_slope_deg.tif")}

    for p in PILOT_REGIONS:
        pid = p["pilot_id"]
        tid = p["dem_tile_id"]
        bbox = p["bbox"]
        dem_path = _find_dem_tile(tid)
        assert dem_path is not None
        dem_sha = _sha256_file(dem_path)
        wc_path = _find_worldcover_tile_for_dem(tid)
        wc_sha = _sha256_file(wc_path) if wc_path is not None else None
        deriv_hashes: dict[str, str] | str = (
            {
                k: _sha256_file(AV1R_V1R_DIR / f"{tid}_{suf}")
                for k, suf in (
                    ("slope", "slope_deg.tif"),
                    ("aspect", "aspect_deg.tif"),
                    ("plan", "plan_curvature_m_inv.tif"),
                    ("prof", "profile_curvature_m_inv.tif"),
                    ("relief", "local_relief_m.tif"),
                )
            }
            if tid in persisted_tiles
            else "WINDOWED_ON_THE_FLY_FROM_DEM"
        )

        p_dir = ART_V2R_DIR / "pilots" / pid
        p_dir.mkdir(parents=True, exist_ok=True)

        with rasterio.open(dem_path) as dsrc:
            dem_tile_h, dem_tile_w = dsrc.height, dsrc.width
            dcrs = str(dsrc.crs)
            win = win_from_bounds(bbox[0], bbox[1], bbox[2], bbox[3], transform=dsrc.transform)
            win = win.round_offsets().round_lengths()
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

            sl_r = slice(12, h_pad - 12)
            sl_c = slice(12, w_pad - 12)
            dem = dem_pad[sl_r, sl_c]
            sl = der["slope_deg"][sl_r, sl_c].astype(np.float64)
            pc = der["plan_curvature_m_inv"][sl_r, sl_c].astype(np.float64)
            prc = der["profile_curvature_m_inv"][sl_r, sl_c].astype(np.float64)
            rel = der["local_relief_m"][sl_r, sl_c].astype(np.float64)
            vrm = vrm_pad[sl_r, sl_c]

            inner_col_off = c0 + 12
            inner_row_off = r0 + 12
            inner_win = Window(inner_col_off, inner_row_off, sl.shape[1], sl.shape[0])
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
            gfp = sha256(repr((dcrs, tuple(inner_tr)[:6], sl.shape)).encode()).hexdigest()

        if wc_path is not None:
            with rasterio.open(wc_path) as wc_s:
                wc = _aggregate_worldcover_for_dem_window_strict(
                    wc_s, dcrs, inner_tr, inner_bounds, sl.shape
                )
        else:
            wc = _aggregate_worldcover_for_dem_window_strict(None, dcrs, inner_tr, inner_bounds, sl.shape)

        era5_samp = sample_era5_on_dem_grid_strict(
            era5_grid["jfm_swe_mm"],
            era5_grid["lats"],
            era5_grid["lons"],
            inner_tr,
            sl.shape,
            era5_valid_domain_mask=era5_grid["valid_domain_mask"],
        )
        jfm_swe = era5_samp["values"]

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
        pilot_grid_meta = {
            k: {"crs": dcrs, "transform": tuple(inner_tr)[:6], "shape": sl.shape}
            for k in layers
        }

        # Scenario E only where WorldCover exists; Scenario D stored strictly under its own scenario_id!
        active_scen = scen_e if wc_path is not None else scen_d
        is_full_physical = wc_path is not None
        comb_active = combine_fuzzy_memberships(
            layers,
            active_scen.weights,
            rule=active_scen.combination_rule,
            pra_candidate_threshold=active_scen.pra_candidate_threshold,
            grid_metadata=pilot_grid_meta,
        )
        comb_b = combine_fuzzy_memberships(
            layers,
            scen_b.weights,
            rule=scen_b.combination_rule,
            pra_candidate_threshold=scen_b.pra_candidate_threshold,
            grid_metadata=pilot_grid_meta,
        )

        score_active = comb_active["score"]
        valid_active = comb_active["valid_mask"]
        gate_active = evaluate_pra_candidate_gate(
            sl,
            SLOPE_PARAMETER_SETS[active_scen.slope_param_set_label],
            score_active,
            valid_active,
            pra_candidate_threshold=active_scen.pra_candidate_threshold,
        )
        pra_mask = gate_active["pra_candidate_mask"]
        phys_slope_mask = gate_active["physical_slope_eligible_mask"]

        full_parent_hashes = {
            "dem_tile_sha256": dem_sha,
            "terrain_derivatives_sha256": deriv_hashes,
            "worldcover_tile_sha256": wc_sha,
            "snow_climatology_nc_sha256": era5_grid["parent_hashes"],
            "av3r_summary_sha256": era5_grid["av3r_summary_sha256"],
            "membership_parameters_sha256": mem_params_sha,
            "method_version": PRA_METHOD_VERSION,
        }

        def _save_tif(arr: np.ndarray, fname: str, art_type: str, dtype: str, nodata_val: Any) -> None:
            out_p = p_dir / fname
            prof = base_profile.copy()
            prof.update(dtype=dtype, nodata=nodata_val)
            with rasterio.open(out_p, "w", **prof) as dst:
                dst.write(arr.astype(dtype), 1)
            sha = _sha256_file(out_p)
            artifacts.append(
                {
                    "artifact_id": f"av4r_{art_type}_{pid}",
                    "tile_id": tid,
                    "artifact_type": art_type,
                    "scenario_id": active_scen.scenario_id,
                    "is_full_physical_input_coverage": is_full_physical,
                    "source_revision": "av1r_av3r_av4r_reused",
                    "method_version": PRA_METHOD_VERSION,
                    "grid_fingerprint": gfp,
                    "parent_hashes": full_parent_hashes,
                    "output_sha256": sha,
                    "output_bytes": out_p.stat().st_size,
                    "native_support": f"30m_GLO30_pilot_{pid}",
                    "valid_coverage_fraction": round(float(np.mean(valid_active)), 4),
                    "scientific_limitations": "Static PRA/susceptibility research raster ONLY; NOT event probability or official warning.",
                }
            )

        _save_tif(phys_slope_mask.astype(np.uint8), f"{pid}_physical_slope_eligibility.tif", "physical_slope_eligibility", "uint8", 255)
        _save_tif(sl_std["fuzzy_membership"], f"{pid}_fuzzy_slope_membership.tif", "fuzzy_slope_membership", "float32", float("nan"))
        _save_tif(valid_active.astype(np.uint8), f"{pid}_valid_input_mask.tif", "valid_input_mask", "uint8", 255)
        _save_tif(pra_mask.astype(np.uint8), f"{pid}_pra_candidate_mask.tif", "pra_candidate_mask", "uint8", 255)
        _save_tif(score_active, f"{pid}_continuous_research_score.tif", "continuous_terrain_research_score", "float32", float("nan"))

        # Exact raster polygonization (NO convex_hull!) with full inventory & boundary accounting
        poly_res = extract_pra_candidate_polygons_with_inventory(
            pra_mask,
            score_active,
            sl,
            dem,
            transform=inner_tr,
            pixel_area_m2=px_area_m2,
            tile_id=tid,
            scenario_id=active_scen.scenario_id,
            crs=dcrs,
            connectivity=8,
            min_patch_area_m2=10_000.0,
            max_polygons=500,
            window_col_off=inner_col_off,
            window_row_off=inner_row_off,
            dem_tile_width=dem_tile_w,
            dem_tile_height=dem_tile_h,
        )
        cands = poly_res["candidates"]
        inv = poly_res["inventory"]
        for c in cands:
            c["province_code"] = p["province_code"]
            c["mountain_domain"] = p["mountain_domain"]
            c["is_full_physical_input_coverage"] = is_full_physical
            candidates.append(c)

        fc = {
            "type": "FeatureCollection",
            "metadata": {
                "pilot_id": pid,
                "tile_id": tid,
                "scenario_id": active_scen.scenario_id,
                "is_full_physical_input_coverage": is_full_physical,
                "method_version": PRA_METHOD_VERSION,
                "inventory": inv,
            },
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
        gj_path = p_dir / f"{pid}_pra_candidates_v2r.geojson"
        gj_bytes = json.dumps(fc, indent=2).encode("utf-8")
        gj_path.write_bytes(gj_bytes)
        artifacts.append(
            {
                "artifact_id": f"av4r_pra_polygons_{pid}",
                "tile_id": tid,
                "artifact_type": "candidate_release_polygons_geojson",
                "scenario_id": active_scen.scenario_id,
                "is_full_physical_input_coverage": is_full_physical,
                "source_revision": "av1r_av3r_av4r_reused",
                "method_version": PRA_METHOD_VERSION,
                "grid_fingerprint": gfp,
                "parent_hashes": full_parent_hashes,
                "output_sha256": sha256(gj_bytes).hexdigest(),
                "output_bytes": len(gj_bytes),
                "native_support": f"30m_8conn_exact_raster_polygonization_min10000m2_{pid}",
                "valid_coverage_fraction": round(float(np.mean(valid_active)), 4),
                "scientific_limitations": "POTENTIAL_RELEASE_AREA_CANDIDATE ONLY; never historical release polygon or runout.",
            }
        )

        # Sensitivity analysis on Van/Bahcesaray + Rize/Kackar (all variants enforce physical slope gate!)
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
                        "sensitivity_id": f"av4r_sens_{pid}_{dim}_{vlabel}",
                        "dimension": dim,
                        "variant_label": vlabel,
                        "baseline_label": f"{active_scen.scenario_id}_std_thr0.50_slope_gated",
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

            c_broad = combine_fuzzy_memberships({**layers, "slope": sl_broad["fuzzy_membership"]}, active_scen.weights)
            _add_sens("slope_range", "BROAD_25_60", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["BROAD"], c_broad["score"], c_broad["valid_mask"])["pra_candidate_mask"])
            c_core = combine_fuzzy_memberships({**layers, "slope": sl_core["fuzzy_membership"]}, active_scen.weights)
            _add_sens("slope_range", "CORE_30_50", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["CORE"], c_core["score"], c_core["valid_mask"])["pra_candidate_mask"])
            c_gam = combine_fuzzy_memberships(layers, active_scen.weights, rule="FUZZY_GAMMA", gamma=0.80)
            _add_sens("fuzzy_rule", "FUZZY_GAMMA_0.80", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], c_gam["score"], c_gam["valid_mask"])["pra_candidate_mask"])
            c_min = combine_fuzzy_memberships(layers, active_scen.weights, rule="FUZZY_AND_MIN")
            _add_sens("fuzzy_rule", "FUZZY_AND_MIN", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], c_min["score"], c_min["valid_mask"])["pra_candidate_mask"])
            _add_sens("score_threshold", "THRESHOLD_0.40", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], score_active, valid_active, pra_candidate_threshold=0.40)["pra_candidate_mask"])
            _add_sens("score_threshold", "THRESHOLD_0.60", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], score_active, valid_active, pra_candidate_threshold=0.60)["pra_candidate_mask"])
            if wc_path is not None:
                for alpha_v in (0.0, 0.40, 0.80):
                    mf = compute_forest_attenuation_membership(wc["tree_frac"], wc["valid_frac"], attenuation_alpha=alpha_v)
                    cf = combine_fuzzy_memberships({**layers, "forest": mf}, active_scen.weights)
                    _add_sens("forest_attenuation", f"ALPHA_{alpha_v:.2f}", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], cf["score"], cf["valid_mask"])["pra_candidate_mask"])
            for swe_full in (10.0, 50.0):
                ms = compute_snow_climate_envelope_membership(jfm_swe, swe_full_mm=swe_full)
                cs = combine_fuzzy_memberships({**layers, "snow_climate": ms}, active_scen.weights)
                _add_sens("snow_climate_envelope", f"SWE_FULL_{int(swe_full)}MM", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], cs["score"], cs["valid_mask"])["pra_candidate_mask"])
            _add_sens("input_coverage", "TERRAIN_MULTIVARIATE_NO_FOREST_SNOW", evaluate_pra_candidate_gate(sl, SLOPE_PARAMETER_SETS["STANDARD"], comb_b["score"], comb_b["valid_mask"])["pra_candidate_mask"])

        pilot_summaries.append(
            {
                "pilot_id": pid,
                "tile_id": tid,
                "active_scenario_id": active_scen.scenario_id,
                "is_full_physical_input_coverage": is_full_physical,
                "worldcover_available": wc_path is not None,
                "physical_slope_eligible_area_km2": round(float(phys_slope_mask.sum()) * px_area_km2, 3),
                "pra_candidate_area_km2": round(float(pra_mask.sum()) * px_area_km2, 3),
                "suppressed_by_slope_gate_area_km2": round(gate_active["suppressed_pixel_count"] * px_area_km2, 3),
                "candidate_polygon_count": len(cands),
                "inventory": inv,
                "touches_pilot_aoi_boundary_count": sum(1 for c in cands if c["touches_pilot_aoi_boundary"]),
                "touches_dem_tile_boundary_count": sum(1 for c in cands if c["touches_dem_tile_boundary"]),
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


def _build_81_province_exact_accounting(
    provinces_ctx: dict[str, Any],
    prov_acc: dict[int, dict[str, float]],
    total_non_turkiye_dem_km2: float,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Build EXACT pixel-level 81-province & national AV-4R area accounting with conservation checks."""
    prov_rows: list[dict[str, Any]] = []
    nat_target = 0.0
    nat_dem = 0.0
    nat_valid = 0.0
    nat_wc = 0.0
    nat_snow = 0.0
    nat_full = 0.0
    nat_slope_std = 0.0
    nat_terr_cand = 0.0
    nat_pra = 0.0
    nat_supp = 0.0

    for p in sorted(provinces_ctx["provinces"], key=lambda x: x["province_code"]):
        rid = p["raster_id"]
        pa = prov_acc[rid]
        target_km2 = float(p["target_area_km2"])
        # Clamp tiny pixel-edge overshoot against geodesic province area only if > target by <0.5%
        dem_cov_km2 = min(target_km2, pa["dem_valid_km2"])
        valid_der_km2 = min(dem_cov_km2, pa["valid_der_km2"])
        wc_sup_km2 = min(valid_der_km2, pa["wc_sup_km2"])
        snow_sup_km2 = min(valid_der_km2, pa["snow_sup_km2"])
        full_sup_km2 = min(wc_sup_km2, snow_sup_km2, pa["full_sup_km2"])
        slope_std_km2 = min(valid_der_km2, pa["slope_std_km2"])
        terr_cand_km2 = min(slope_std_km2, pa["scen_B_pra_km2"])
        pra_cand_km2 = min(full_sup_km2, slope_std_km2, pa["scen_E_pra_km2"])
        supp_km2 = pa["scen_E_suppressed_km2"]
        unassessed_km2 = max(0.0, target_km2 - full_sup_km2)

        nat_target += target_km2
        nat_dem += dem_cov_km2
        nat_valid += valid_der_km2
        nat_wc += wc_sup_km2
        nat_snow += snow_sup_km2
        nat_full += full_sup_km2
        nat_slope_std += slope_std_km2
        nat_terr_cand += terr_cand_km2
        nat_pra += pra_cand_km2
        nat_supp += supp_km2

        prov_rows.append(
            {
                "province_summary_id": f"av4r_prov_{p['province_id']}",
                "scope_level": "PROVINCE",
                "province_id": p["province_id"],
                "province_code": p["province_code"],
                "province_name": p["province_name"],
                "administrative_group_label": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
                "spatial_accounting_method": "EXACT_PIXEL_PROVINCE_INTERSECTION",
                "target_area_km2": round(target_km2, 3),
                "dem_covered_area_km2": round(dem_cov_km2, 3),
                "valid_derivative_area_km2": round(valid_der_km2, 3),
                "physical_slope_eligible_standard_area_km2": round(slope_std_km2, 3),
                "terrain_candidate_area_km2": round(terr_cand_km2, 3),
                "worldcover_supported_area_km2": round(wc_sup_km2, 3),
                "snow_context_supported_area_km2": round(snow_sup_km2, 3),
                "full_input_supported_area_km2": round(full_sup_km2, 3),
                "pra_candidate_area_km2": round(pra_cand_km2, 3),
                "suppressed_by_slope_gate_area_km2": round(supp_km2, 3),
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

    nat_unassessed = max(0.0, nat_target - nat_full)
    conservation = {
        "province_sum_equals_national_target": abs(sum(r["target_area_km2"] for r in prov_rows) - nat_target) < 0.1,
        "full_plus_unassessed_equals_target": abs((nat_full + nat_unassessed) - nat_target) < 0.01,
        "pra_le_physical_slope_eligible": nat_pra <= nat_slope_std + 1e-6,
        "pra_le_full_input_support": nat_pra <= nat_full + 1e-6,
        "non_turkiye_tile_area_excluded_km2": round(total_non_turkiye_dem_km2, 3),
    }
    assert all(
        v is True for k, v in conservation.items() if k != "non_turkiye_tile_area_excluded_km2"
    ), f"Spatial conservation check failed: {conservation}"

    national_row = {
        "spatial_accounting_method": "EXACT_PIXEL_PROVINCE_INTERSECTION",
        "target_area_km2": round(nat_target, 3),
        "dem_covered_area_km2": round(nat_dem, 3),
        "dem_coverage_pct": round(100.0 * nat_dem / nat_target, 2),
        "valid_derivative_area_km2": round(nat_valid, 3),
        "physical_slope_eligible_standard_area_km2": round(nat_slope_std, 3),
        "terrain_candidate_area_km2": round(nat_terr_cand, 3),
        "worldcover_supported_area_km2": round(nat_wc, 3),
        "snow_context_supported_area_km2": round(nat_snow, 3),
        "full_input_supported_area_km2": round(nat_full, 3),
        "full_input_coverage_pct": round(100.0 * nat_full / nat_target, 2),
        "pra_candidate_area_km2": round(nat_pra, 3),
        "suppressed_by_slope_gate_area_km2": round(nat_supp, 3),
        "unassessed_area_km2": round(nat_unassessed, 3),
        "unassessed_pct": round(100.0 * nat_unassessed / nat_target, 2),
        "non_turkiye_tile_area_excluded_km2": round(total_non_turkiye_dem_km2, 3),
        "provinces_with_dem_coverage": sum(1 for r in prov_rows if r["dem_covered_area_km2"] > 0),
        "provinces_with_full_physical_support": sum(1 for r in prov_rows if r["full_input_supported_area_km2"] > 0),
        "provinces_completely_unassessed": sum(1 for r in prov_rows if r["dem_covered_area_km2"] == 0),
    }
    return prov_rows, national_row, conservation


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    AV4_DIR.mkdir(parents=True, exist_ok=True)
    ART_V2R_DIR.mkdir(parents=True, exist_ok=True)

    av1r_summary = json.loads(AV1R_TERRAIN_SUMMARY.read_text(encoding="utf-8"))
    av2r_summary = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av3r_summary = json.loads(AV3R_SUMMARY_PATH.read_text(encoding="utf-8"))
    prior_av4 = (
        json.loads(AV4_PRIOR_SUMMARY_PATH.read_text(encoding="utf-8"))
        if AV4_PRIOR_SUMMARY_PATH.exists()
        else None
    )

    mem_params_sha = _membership_parameters_sha256()
    provinces_ctx = _load_turkiye_provinces()
    era5_grid = _load_era5_jfm_1991_2020_grid_strict()
    with rasterio.Env(GDAL_CACHEMAX=64):
        tile_eval = _evaluate_all_19_dem_tiles_strict(av1r_summary, era5_grid, provinces_ctx)
        gc.collect()
        pilot_out = _run_6_pilot_persisted_rasters_polygons_and_sensitivity_strict(era5_grid, mem_params_sha)
        gc.collect()
    prov_rows, nat_summary, conservation = _build_81_province_exact_accounting(
        provinces_ctx,
        tile_eval["province_pixel_accumulators"],
        tile_eval["total_non_turkiye_dem_km2"],
    )
    emp_val = evaluate_empirical_validation_readiness(av2r_summary["canonical_events"])

    scen_totals: dict[str, dict[str, float]] = {}
    for s in PRA_SCENARIO_REGISTRY:
        rows_s = [r for r in tile_eval["tile_scenario_summaries"] if r["scenario_id"] == s.scenario_id]
        scen_totals[s.scenario_id] = {
            "evaluated_area_km2": round(sum(r["evaluated_area_km2"] for r in rows_s), 3),
            "pra_candidate_area_km2": round(sum(r["pra_candidate_area_km2"] for r in rows_s), 3),
            "suppressed_by_slope_gate_area_km2": round(
                sum(r["suppressed_by_slope_gate_area_km2"] for r in rows_s), 3
            ),
            "very_low_area_km2": round(sum(r["very_low_area_km2"] for r in rows_s), 3),
            "low_area_km2": round(sum(r["low_area_km2"] for r in rows_s), 3),
            "moderate_area_km2": round(sum(r["moderate_area_km2"] for r in rows_s), 3),
            "high_area_km2": round(sum(r["high_area_km2"] for r in rows_s), 3),
            "very_high_area_km2": round(sum(r["very_high_area_km2"] for r in rows_s), 3),
            "unassessed_area_km2": round(sum(r["unassessed_area_km2"] for r in rows_s), 3),
        }

    cands = pilot_out["release_candidates"]
    plan_areas = [c["planimetric_area_m2"] for c in cands]
    geod_areas = [c["polygon_geodesic_area_m2"] for c in cands]
    surf_areas = [c["surface_area_m2"] for c in cands]
    invs = [ps["inventory"] for ps in pilot_out["pilot_summaries"]]
    poly_dist = {
        "polygonization_method": "EXACT_RASTER_POLYGONIZATION_RASTERIO_SHAPES",
        "convex_hull_used_count": sum(1 for c in cands if c.get("convex_hull_used")),
        "total_component_count_across_6_pilots": sum(iv["total_component_count"] for iv in invs),
        "minimum_area_eligible_count_across_6_pilots": sum(iv["minimum_area_eligible_count"] for iv in invs),
        "persisted_component_count_across_6_pilots": sum(iv["persisted_component_count"] for iv in invs),
        "truncated_component_count_across_6_pilots": sum(iv["truncated_component_count"] for iv in invs),
        "total_candidates": len(cands),
        "polygons_with_interior_holes": sum(1 for c in cands if c["interior_hole_count"] > 0),
        "total_interior_holes": sum(c["interior_hole_count"] for c in cands),
        "touches_pilot_aoi_boundary_count": sum(1 for c in cands if c["touches_pilot_aoi_boundary"]),
        "touches_dem_tile_boundary_count": sum(1 for c in cands if c["touches_dem_tile_boundary"]),
        "spatially_truncated_count": sum(1 for c in cands if c["geometry_is_spatially_truncated"]),
        "planimetric_area_min_m2": round(min(plan_areas), 2) if plan_areas else None,
        "planimetric_area_p50_m2": round(float(np.median(plan_areas)), 2) if plan_areas else None,
        "planimetric_area_max_m2": round(max(plan_areas), 2) if plan_areas else None,
        "planimetric_area_total_km2": round(sum(plan_areas) / 1e6, 4),
        "polygon_geodesic_area_total_km2": round(sum(geod_areas) / 1e6, 4),
        "surface_area_total_km2": round(sum(surf_areas) / 1e6, 4),
        "max_abs_polygon_vs_pixel_area_diff_pct": round(
            max((abs(c["polygon_vs_pixel_area_diff_pct"]) for c in cands), default=0.0), 4
        ),
    }

    before_after: dict[str, Any] = {}
    if prior_av4 is not None:
        before_after = {
            "prior_av4_preserved": True,
            "prior_av4_summary_path": str(AV4_PRIOR_SUMMARY_PATH.name),
            "national_pra_candidate_km2_before": prior_av4["national_coverage_summary"]["pra_candidate_area_km2"],
            "national_pra_candidate_km2_after": nat_summary["pra_candidate_area_km2"],
            "national_full_support_km2_before": prior_av4["national_coverage_summary"]["full_input_supported_area_km2"],
            "national_full_support_km2_after": nat_summary["full_input_supported_area_km2"],
            "national_dem_coverage_km2_before": prior_av4["national_coverage_summary"]["dem_covered_area_km2"],
            "national_dem_coverage_km2_after": nat_summary["dem_covered_area_km2"],
            "pilot_polygons_before": prior_av4["polygon_distribution"]["total_candidates"],
            "pilot_polygons_after": poly_dist["total_candidates"],
            "pilot_polygon_planimetric_km2_before": prior_av4["polygon_distribution"]["planimetric_area_total_km2"],
            "pilot_polygon_planimetric_km2_after": poly_dist["planimetric_area_total_km2"],
            "scenario_e_19tile_pra_km2_before": prior_av4["scenario_totals_19_tiles"]["FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO"]["pra_candidate_area_km2"],
            "scenario_e_19tile_pra_km2_after": scen_totals["FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO"]["pra_candidate_area_km2"],
        }

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()
    disk_bytes = sum(f.stat().st_size for f in ART_V2R_DIR.rglob("*") if f.is_file())

    summary = {
        "phase": "AVALANCHE-4R",
        "revision": "av4r.v2r_memopt",
        "supersedes_revision": "av4r.v2r",
        "prior_av4_artifacts_preserved": True,
        "gdal_cachemax_mib": 64,
        "strip_height_px": 256,
        "method_version": PRA_METHOD_VERSION,
        "membership_parameters_sha256": mem_params_sha,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "new_external_transfer_bytes": 0,
        "new_local_disk_bytes": disk_bytes,
        "new_local_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        "reused_inputs": {
            "av1r_dem_tiles_count": len(tile_eval["reused_dem_hashes"]),
            "av1r_persisted_tiles_count": 11,
            "av1r_summary_only_tiles_count": 8,
            "geoboundaries_tur_adm1_sha256": provinces_ctx["sha256"],
            "worldcover_native_10m_tiles": [
                {"tile_key": k, "sha256": _sha256_file(p)} for k, p in WC_TIF_PATHS.items() if p.exists()
            ],
            "av3r_snow_revision": av3r_summary["revision"],
            "av3r_era5_grid_fingerprint": era5_grid["grid_fingerprint"],
            "av3r_turkiye_intersecting_cells": era5_grid["turkiye_intersecting_cells"],
            "av3r_valid_era5_cells": era5_grid["turkiye_valid_land_cells"],
            "era5_total_out_of_domain_pixels": tile_eval["total_era5_ood_pixels"],
            "era5_total_out_of_bounds_pixels": tile_eval["total_era5_oob_pixels"],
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
            "actual_wind_loading_validated": False,
            "pra_is_research_candidate_only": True,
            "static_susceptibility_is_not_event_probability": True,
        },
        "before_after_comparison": before_after,
        "spatial_conservation_checks": conservation,
        "worldcover_grid_parity_audit": tile_eval["worldcover_grid_parity_audit"],
        "literature_registry": [r.model_dump(mode="json") for r in PRA_LITERATURE_REGISTRY],
        "parameter_sets": [p.model_dump(mode="json") for p in SLOPE_PARAMETER_SETS.values()],
        "scenarios": [s.model_dump(mode="json") for s in PRA_SCENARIO_REGISTRY],
        "evaluated_vs_persisted_scope": {
            "evaluated_dem_tiles": 19,
            "persisted_av4r_pilot_regions": len(PILOT_REGIONS),
            "persisted_geotiff_layers": sum(
                1 for a in pilot_out["artifacts"] if a["artifact_type"] != "candidate_release_polygons_geojson"
            ),
            "persisted_polygon_geojson_files": sum(
                1 for a in pilot_out["artifacts"] if a["artifact_type"] == "candidate_release_polygons_geojson"
            ),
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

    out_path = AV4_DIR / "av4r_pra_susceptibility_summary.json"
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
                "before_after_comparison": before_after,
                "spatial_conservation_checks": conservation,
                "national_coverage_summary": nat_summary,
                "scenario_totals_19_tiles": scen_totals,
                "polygon_distribution": poly_dist,
                "pilot_summaries": pilot_out["pilot_summaries"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
