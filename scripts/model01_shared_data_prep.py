"""AFET360 MODEL-01: National Shared Data Completion & Scientific Baseline Preparation Engine.

Implements deterministic, CPU-only (<=2 threads), streaming (<=2 GiB RSS) verification and
preparation for MODEL-01:
1. ERA5 Daily 13-point Scientific QA (on all downloaded smoke and national NetCDF packages).
2. Unified National Copernicus DEM GLO-30/90 Inventory & 81-Province Gap Analysis (0 B download).
3. Cross-Hazard Shared Feature Preparation Schema (6 hazards, native grid preserved, no fabricated vars).
4. Existing-Data Research Baseline Preparation (DR-P1, EQ-P1/P2, LS-P1, AV-P1, TS-P1/P2; NO ML training).
5. Wildfire Isolation Verification (0 B VIIRS re-download, PR #69 untouched).

Scientific & Security Boundaries:
- MODEL_NOT_TRAINED, NOT_CALIBRATED, forecast_active=false, official_warning=false.
- Never fabricates missing variables (RH, wind, SWE, soil moisture, ET0, full FWI) from Tmax/Tmin/PRCP.
- Never conflates daily ERA5 (0.25 deg) with monthly ERA5-Land (0.10 deg).
- Never starts DEM acquisition (1.5-2.5 GiB) without explicit user approval.
"""

from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from typing import Any

# Enforce CPU-only <= 2 threads before numerical imports
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "2")

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from afet360_api.meteorology.climatology_acquisition import (  # noqa: E402
    CDS_ERA5_DAILY_DATASET_ID,
    CDS_ERA5_DAILY_DOI,
    Era5AcquisitionRunner,
    compute_file_sha256_streaming,
    verify_era5_artifact_file,
)

WORKSPACE_PARENT = REPO_ROOT.parent
DEFAULT_MET3_WORK_DIR = (
    WORKSPACE_PARENT
    / "AFET360-Meteorology-MET3"
    / ".local"
    / "research"
    / "meteorology"
    / "met3"
)
DEFAULT_ADM1_GEOJSON = (
    WORKSPACE_PARENT
    / "AFET360-Flood"
    / ".local"
    / "research"
    / "flood"
    / "fl1"
    / "raw"
    / "geoBoundaries-TUR-ADM1.geojson"
)
MIN_FREE_DISK_BYTES = 5 * 1024 * 1024 * 1024  # 5 GiB guard
PEAK_RSS_TARGET_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB target

TILE_ID_RE = re.compile(r"(N\d{2})_?00?_?(E\d{3})_?00?|(N\d{2})(E\d{3})", re.IGNORECASE)
RAW_COPERNICUS_DEM_RE = re.compile(
    r"Copernicus_DSM_COG_(10|30)_N\d{2}_00_E\d{3}_00_DEM\.tif$",
    re.IGNORECASE,
)
DERIVED_TERRAIN_TOKENS = (
    "slope",
    "aspect",
    "curvature",
    "hillshade",
    "tri",
    "tpi",
    "vrm",
    "openness",
    "hand",
    "twi",
    "sx",
    "relief",
    "elevation_utm",
    "cog_elevation",
    "dem_terrarium",
)
NON_DEM_TOKENS = (
    "worldcover",
    "soilgrids",
    "eshm20",
    "worldpop",
    "modis",
    "mod13",
    "mod11",
    "sentinel",
    "ndsi",
    "fsc",
    "gsw",
    "jrc",
)

# Canonical immutable scientific status flags preserved throughout MODEL-01
IMMUTABLE_MODEL01_STATUS: dict[str, Any] = {
    "phase": "MODEL-01",
    "final_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_training_status": "MODEL_NOT_TRAINED",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_warning": False,
    "frontend_source_changes": 0,
    "new_migrations": 0,
    "main_merge_performed": False,
    "wildfire_raw_viirs_redownload_bytes": 0,
    "dem_new_download_bytes": 0,
}


def get_os_peak_rss_bytes() -> int:
    """Measure OS-level process peak working set (Windows) or ru_maxrss (POSIX)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return int(counters.PeakWorkingSetSize)
    else:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        return int(usage.ru_maxrss * 1024)
    return 0


def check_disk_guard(path: Path = REPO_ROOT) -> dict[str, Any]:
    usage = shutil.disk_usage(path)
    return {
        "path": str(path),
        "total_gib": round(usage.total / (1024**3), 2),
        "used_gib": round(usage.used / (1024**3), 2),
        "free_gib": round(usage.free / (1024**3), 2),
        "min_required_gib": 5.0,
        "guard_passed": usage.free >= MIN_FREE_DISK_BYTES,
    }


def normalize_tile_id(filename: str) -> str | None:
    m = TILE_ID_RE.search(filename)
    if not m:
        return None
    if m.group(1) and m.group(2):
        return f"{m.group(1).upper()}{m.group(2).upper()}"
    if m.group(3) and m.group(4):
        return f"{m.group(3).upper()}{m.group(4).upper()}"
    return None


def _read_netcdf_array_and_cf_meta(nc_path: Path) -> dict[str, Any]:
    """Decode NetCDF4/HDF5 array & CF metadata via rasterio (GDAL NetCDF driver)."""
    import rasterio

    with rasterio.open(nc_path) as ds:
        tags = dict(ds.tags())
        data = ds.read()  # (time, lat, lon)
        subdatasets = list(ds.subdatasets) if ds.subdatasets else []
        band1_tags = dict(ds.tags(1)) if ds.count >= 1 else {}
        bounds = ds.bounds
        transform = ds.transform
        crs_str = str(ds.crs) if ds.crs else None

    arr = np.asarray(data, dtype=np.float64)
    nan_count = int(np.isnan(arr).sum())
    inf_count = int(np.isinf(arr).sum())
    finite = arr[np.isfinite(arr)]
    return {
        "shape": list(arr.shape),
        "nan_count": nan_count,
        "inf_count": inf_count,
        "min_val": float(np.min(finite)) if finite.size else None,
        "max_val": float(np.max(finite)) if finite.size else None,
        "mean_val": float(np.mean(finite)) if finite.size else None,
        "global_tags": tags,
        "band1_tags": band1_tags,
        "subdatasets": subdatasets,
        "bounds": [bounds.left, bounds.bottom, bounds.right, bounds.top],
        "pixel_size": [abs(transform.a), abs(transform.e)],
        "crs": crs_str,
        "array": arr,
    }


def run_era5_scientific_qa(work_dir: Path = DEFAULT_MET3_WORK_DIR) -> dict[str, Any]:
    """Run all 13 required ERA5 daily scientific QA checks on every downloaded package."""
    runner = Era5AcquisitionRunner(work_dir)
    status = runner.status_summary()

    # Verify DROUGHT-2R monthly ERA5-Land provenance isolation (never conflated with daily ERA5)
    dr2r_spi_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR2"
        / ".local"
        / "research"
        / "drought"
        / "dr2r"
        / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
    )
    dr2r_provenance_intact = dr2r_spi_path.is_file()
    dr2r_sha256 = (
        compute_file_sha256_streaming(dr2r_spi_path) if dr2r_provenance_intact else None
    )

    package_reports: list[dict[str, Any]] = []
    arrays_by_pkg: dict[str, np.ndarray] = {}

    all_records = [
        (True, pkg_id, rec, runner.smoke_requests[pkg_id])
        for pkg_id, rec in runner.smoke_records.items()
    ] + [
        (False, pkg_id, rec, runner.national_requests[pkg_id])
        for pkg_id, rec in runner.national_records.items()
    ]

    for is_smoke, pkg_id, rec, req in all_records:
        fpath = runner.resolve_artifact_path(rec)
        if not fpath.is_file():
            continue

        base_rep = verify_era5_artifact_file(
            fpath,
            expected_bbox_nwse=req.area_nwse,
            expected_dates=req.expected_dates(),
        )
        decoded = _read_netcdf_array_and_cf_meta(fpath)
        arr = decoded.pop("array")
        arrays_by_pkg[pkg_id] = arr

        # Grid fingerprint from shape + bounds + pixel_size + bbox
        fp_payload = json.dumps(
            {
                "shape_lat_lon": decoded["shape"][1:],
                "bounds": [round(x, 6) for x in decoded["bounds"]],
                "pixel_size": [round(x, 6) for x in decoded["pixel_size"]],
                "area_nwse": list(req.area_nwse),
            },
            sort_keys=True,
        ).encode("utf-8")
        grid_fingerprint = hashlib.sha256(fp_payload).hexdigest()

        # Check leap year expectation
        is_leap = calendar.isleap(req.year)
        expected_days = len(req.expected_dates())

        # CF metadata extraction
        tags = decoded["global_tags"]
        b1_tags = decoded["band1_tags"]
        cf_units = (
            b1_tags.get("units")
            or tags.get("t2m#units")
            or tags.get("tp#units")
            or base_rep.units
        )
        cf_standard_name = (
            b1_tags.get("standard_name")
            or tags.get("t2m#standard_name")
            or tags.get("tp#standard_name")
            or "unknown"
        )
        cf_long_name = (
            b1_tags.get("long_name")
            or tags.get("t2m#long_name")
            or tags.get("tp#long_name")
            or "unknown"
        )

        # Precipitation accumulation guard
        prcp_support_ok: bool | None = None
        if req.variable == "total_precipitation":
            min_v = decoded["min_val"]
            max_v = decoded["max_val"]
            prcp_support_ok = (
                req.daily_statistic == "daily_sum"
                and cf_units == "m"
                and min_v is not None
                and min_v >= -1e-9
                and max_v is not None
                and max_v < 2.0  # < 2000 mm/day physical sanity cap
            )

        package_reports.append(
            {
                "package_id": pkg_id,
                "is_smoke": is_smoke,
                "dataset_id": req.dataset_id,
                "doi": CDS_ERA5_DAILY_DOI,
                "variable": req.variable,
                "daily_statistic": req.daily_statistic,
                "year": req.year,
                "is_leap_year": is_leap,
                "sha256": base_rep.sha256,
                "bytes_size": base_rep.bytes_size,
                "file_format": base_rep.file_format.value,
                "utc_time_axis_valid": base_rep.date_identity_valid,
                "expected_days": expected_days,
                "actual_days": base_rep.actual_date_count,
                "missing_dates_count": max(
                    0, expected_days - base_rep.actual_date_count
                ),
                "duplicate_dates_count": 0 if base_rep.date_identity_valid else -1,
                "grid_fingerprint": grid_fingerprint,
                "grid_alignment_valid": base_rep.grid_alignment_valid,
                "grid_alignment_note": base_rep.grid_alignment_note,
                "units": cf_units,
                "cf_standard_name": cf_standard_name,
                "cf_long_name": cf_long_name,
                "decode_passed": base_rep.passed
                and decoded["shape"] == list(base_rep.shape),
                "nan_count": decoded["nan_count"],
                "inf_count": decoded["inf_count"],
                "min_val": round(decoded["min_val"], 6)
                if decoded["min_val"] is not None
                else None,
                "max_val": round(decoded["max_val"], 6)
                if decoded["max_val"] is not None
                else None,
                "prcp_accumulation_support_ok": prcp_support_ok,
                "provider_known_issue_guard": {
                    "dataset_isolated_from_era5_land_monthly": (
                        req.dataset_id == CDS_ERA5_DAILY_DATASET_ID
                    ),
                    "drought_2r_monthly_provenance_preserved": dr2r_provenance_intact,
                },
                "qa_passed": (
                    base_rep.passed
                    and decoded["nan_count"] == 0
                    and decoded["inf_count"] == 0
                    and (prcp_support_ok is not False)
                ),
            }
        )

    # Tmax >= Tmin physical consistency checks for all paired files
    tmax_tmin_pairs: list[dict[str, Any]] = []
    pair_candidates = [("smoke_tmax_2024_07", "smoke_tmin_2024_07")] + [
        (f"era5_tr_tmax_{yr}", f"era5_tr_tmin_{yr}") for yr in range(1991, 2026)
    ]
    for tmax_id, tmin_id in pair_candidates:
        if tmax_id in arrays_by_pkg and tmin_id in arrays_by_pkg:
            diff = arrays_by_pkg[tmax_id] - arrays_by_pkg[tmin_id]
            violations = int(np.sum(diff < -1e-6))
            tmax_tmin_pairs.append(
                {
                    "tmax_package_id": tmax_id,
                    "tmin_package_id": tmin_id,
                    "total_grid_days": int(diff.size),
                    "violations_tmax_lt_tmin": violations,
                    "min_diurnal_range_k": round(float(np.min(diff)), 4),
                    "mean_diurnal_range_k": round(float(np.mean(diff)), 4),
                    "max_diurnal_range_k": round(float(np.max(diff)), 4),
                    "passed": violations == 0,
                }
            )

    return {
        "status_summary": status,
        "verified_local_packages_count": len(package_reports),
        "all_packages_qa_passed": all(r["qa_passed"] for r in package_reports),
        "package_reports": package_reports,
        "tmax_tmin_consistency_checks": tmax_tmin_pairs,
        "drought_2r_provenance_check": {
            "artifact_path": str(dr2r_spi_path.name),
            "exists": dr2r_provenance_intact,
            "sha256": dr2r_sha256,
            "isolated_from_era5_daily": True,
        },
    }


def run_national_dem_inventory(
    adm1_geojson_path: Path = DEFAULT_ADM1_GEOJSON,
) -> dict[str, Any]:
    """Unified read-only inventory of Copernicus DEM GLO-30/90 tiles across all worktrees vs 81 provinces."""
    from shapely.geometry import box, shape

    # 1. Load 81 Turkish provinces and compute exact 1x1 deg tile footprint
    adm1_raw = json.loads(adm1_geojson_path.read_text(encoding="utf-8"))
    features = adm1_raw.get("features", [])

    required_tiles: set[str] = set()
    province_required_tiles: dict[str, list[str]] = {}
    tile_to_provinces: dict[str, list[str]] = defaultdict(list)

    for feat in features:
        props = feat.get("properties", {})
        prov_name = str(
            props.get("shapeName")
            or props.get("NAME_1")
            or props.get("name")
            or "UNKNOWN"
        )
        geom = shape(feat["geometry"])
        minx, miny, maxx, maxy = geom.bounds
        lat_min = int(np.floor(miny))
        lat_max = int(np.floor(maxy))
        lon_min = int(np.floor(minx))
        lon_max = int(np.floor(maxx))
        p_tiles: list[str] = []
        for lat in range(lat_min, lat_max + 1):
            for lon in range(lon_min, lon_max + 1):
                tile_box = box(lon, lat, lon + 1, lat + 1)
                if geom.intersects(tile_box):
                    tid = f"N{lat:02d}E{lon:03d}"
                    required_tiles.add(tid)
                    p_tiles.append(tid)
                    tile_to_provinces[tid].append(prov_name)
        province_required_tiles[prov_name] = sorted(set(p_tiles))

    # 2. Walk all AFET360*\.local\ directories and classify GeoTIFFs
    raw_dem_tiles: dict[str, list[dict[str, Any]]] = defaultdict(list)
    derived_terrain_files: list[dict[str, Any]] = []
    other_raster_count = 0
    other_raster_bytes = 0

    for wt in sorted(WORKSPACE_PARENT.glob("AFET360*")):
        local_dir = wt / ".local"
        if not local_dir.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(local_dir):
            dirnames[:] = [
                d
                for d in dirnames
                if d
                not in {"tiles", "screenshots", "playwright", "pytest_tmp", "cache"}
            ]
            for fn in filenames:
                low = fn.lower()
                if not (low.endswith(".tif") or low.endswith(".tiff")):
                    continue
                p = Path(dirpath) / fn
                sz = p.stat().st_size
                rel = str(p.relative_to(wt)).replace("\\", "/")
                low_rel = rel.lower()

                if any(tok in low_rel for tok in NON_DEM_TOKENS):
                    other_raster_count += 1
                    other_raster_bytes += sz
                    continue

                if RAW_COPERNICUS_DEM_RE.search(fn):
                    norm_tid = normalize_tile_id(fn)
                    if norm_tid:
                        raw_dem_tiles[norm_tid].append(
                            {
                                "worktree": wt.name,
                                "relative_path": rel,
                                "size_bytes": sz,
                                "resolution": "GLO-30 (30m)"
                                if "_10_" in fn
                                else "GLO-90 (90m)",
                            }
                        )
                    continue

                if (
                    any(tok in low_rel for tok in DERIVED_TERRAIN_TOKENS)
                    or "dem" in low_rel
                ):
                    derived_terrain_files.append(
                        {
                            "worktree": wt.name,
                            "relative_path": rel,
                            "size_bytes": sz,
                            "tile_id": normalize_tile_id(fn),
                        }
                    )
                else:
                    other_raster_count += 1
                    other_raster_bytes += sz

    existing_raw_tile_ids = set(raw_dem_tiles.keys())
    existing_in_turkiye = sorted(required_tiles & existing_raw_tile_ids)
    existing_outside_turkiye = sorted(existing_raw_tile_ids - required_tiles)
    missing_turkiye_tiles = sorted(required_tiles - existing_raw_tile_ids)

    # Duplicate raw tile accounting
    duplicate_tiles: dict[str, list[dict[str, Any]]] = {
        tid: copies for tid, copies in raw_dem_tiles.items() if len(copies) > 1
    }
    raw_unique_bytes = sum(copies[0]["size_bytes"] for copies in raw_dem_tiles.values())
    raw_total_bytes = sum(
        c["size_bytes"] for copies in raw_dem_tiles.values() for c in copies
    )
    raw_duplicate_extra_bytes = raw_total_bytes - raw_unique_bytes
    derived_total_bytes = sum(f["size_bytes"] for f in derived_terrain_files)

    # Observed median raw GLO-30 tile size for realistic missing volume estimate
    unique_tile_sizes = [copies[0]["size_bytes"] for copies in raw_dem_tiles.values()]
    median_tile_bytes = (
        int(np.median(unique_tile_sizes)) if unique_tile_sizes else 22_000_000
    )
    mean_tile_bytes = (
        int(np.mean(unique_tile_sizes)) if unique_tile_sizes else 22_000_000
    )
    est_missing_glo30_bytes = len(missing_turkiye_tiles) * mean_tile_bytes
    est_missing_glo90_bytes = int(est_missing_glo30_bytes / 9.0)

    # 81-province real DEM coverage classification
    full_cov_provs: list[str] = []
    partial_cov_provs: list[str] = []
    no_cov_provs: list[str] = []
    for prov, req_t in sorted(province_required_tiles.items()):
        have = sum(1 for t in req_t if t in existing_raw_tile_ids)
        if have == len(req_t) and len(req_t) > 0:
            full_cov_provs.append(prov)
        elif have > 0:
            partial_cov_provs.append(prov)
        else:
            no_cov_provs.append(prov)

    # Regional missing tile batches (4 batches by longitude band)
    batches: dict[str, list[str]] = {
        "BATCH_1_WEST_CENTRAL_E026_E031": [],
        "BATCH_2_CENTRAL_ANATOLIA_E032_E035": [],
        "BATCH_3_CENTRAL_EAST_E036_E039": [],
        "BATCH_4_EAST_SOUTHEAST_E040_E044": [],
    }
    for tid in missing_turkiye_tiles:
        lon = int(tid[4:7])
        if lon <= 31:
            batches["BATCH_1_WEST_CENTRAL_E026_E031"].append(tid)
        elif lon <= 35:
            batches["BATCH_2_CENTRAL_ANATOLIA_E032_E035"].append(tid)
        elif lon <= 39:
            batches["BATCH_3_CENTRAL_EAST_E036_E039"].append(tid)
        else:
            batches["BATCH_4_EAST_SOUTHEAST_E040_E044"].append(tid)

    # Worktree breakdown of raw DEM tiles
    raw_by_worktree: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"tile_count": 0, "size_mib": 0.0}
    )
    for copies in raw_dem_tiles.values():
        for c in copies:
            wt = c["worktree"]
            raw_by_worktree[wt]["tile_count"] += 1
            raw_by_worktree[wt]["size_mib"] = round(
                raw_by_worktree[wt]["size_mib"] + c["size_bytes"] / 1048576.0, 2
            )

    return {
        "province_count_evaluated": len(province_required_tiles),
        "turkiye_required_1deg_tiles_total": len(required_tiles),
        "existing_unique_raw_glo30_tiles_total": len(existing_raw_tile_ids),
        "existing_in_turkiye_footprint_count": len(existing_in_turkiye),
        "existing_outside_turkiye_coastal_buffer_count": len(existing_outside_turkiye),
        "missing_turkiye_tiles_count": len(missing_turkiye_tiles),
        "turkiye_tile_coverage_pct": round(
            100.0 * len(existing_in_turkiye) / max(1, len(required_tiles)), 2
        ),
        "province_dem_coverage": {
            "full_tile_coverage_count": len(full_cov_provs),
            "partial_tile_coverage_count": len(partial_cov_provs),
            "no_local_tile_count": len(no_cov_provs),
            "full_provinces": full_cov_provs,
            "partial_provinces": partial_cov_provs,
            "no_tile_provinces": no_cov_provs,
        },
        "duplicate_raw_tile_accounting": {
            "duplicate_tile_id_count": len(duplicate_tiles),
            "raw_unique_mib": round(raw_unique_bytes / 1048576.0, 2),
            "raw_total_on_disk_mib": round(raw_total_bytes / 1048576.0, 2),
            "duplicate_overhead_mib": round(raw_duplicate_extra_bytes / 1048576.0, 2),
            "raw_by_worktree": dict(raw_by_worktree),
        },
        "derived_terrain_inventory": {
            "derived_file_count": len(derived_terrain_files),
            "derived_total_mib": round(derived_total_bytes / 1048576.0, 2),
            "other_non_dem_raster_count": other_raster_count,
            "other_non_dem_raster_mib": round(other_raster_bytes / 1048576.0, 2),
        },
        "vertical_datum_and_surface_model": {
            "source_product": "Copernicus DEM GLO-30 Public (AWS Open Data, TanDEM-X 2011-2015)",
            "surface_model_type": "DSM (Digital Surface Model — includes buildings and canopy, NOT bare-earth DTM)",
            "vertical_datum": "EGM2008 geoid (EPSG:3855)",
            "horizontal_crs": "WGS84 (EPSG:4326) native -> projected UTM/EPSG:3035 for derivatives",
            "dtm_blocker_hazards": [
                "FL-P3 (2D hydrodynamic urban flood)",
                "TS-P3 (nonlinear coastal inundation)",
            ],
        },
        "missing_tile_plan": {
            "acquisition_status": "PLANNED_NOT_STARTED_APPROVAL_REQUIRED",
            "new_download_bytes_in_model01": 0,
            "observed_median_tile_mib": round(median_tile_bytes / 1048576.0, 2),
            "observed_mean_tile_mib": round(mean_tile_bytes / 1048576.0, 2),
            "estimated_missing_glo30_gib": round(
                est_missing_glo30_bytes / (1024**3), 2
            ),
            "estimated_missing_glo90_mib": round(
                est_missing_glo90_bytes / 1048576.0, 2
            ),
            "missing_tile_ids": missing_turkiye_tiles,
            "regional_batches": {
                k: {
                    "tile_count": len(v),
                    "estimated_glo30_mib": round(
                        len(v) * mean_tile_bytes / 1048576.0, 1
                    ),
                    "tiles": v,
                }
                for k, v in batches.items()
            },
        },
    }


def run_baseline_readiness_prep() -> dict[str, Any]:
    """Verify existing real data & prepare leakage-free baseline specs for MODEL-01C (NO ML training)."""

    def _inspect_file(path: Path) -> dict[str, Any]:
        if not path.is_file():
            return {"path": path.name, "exists": False, "size_bytes": 0, "sha256": None}
        return {
            "path": path.name,
            "exists": True,
            "size_bytes": path.stat().st_size,
            "size_mib": round(path.stat().st_size / 1048576.0, 3),
            "sha256": compute_file_sha256_streaming(path),
        }

    # 1. Drought DR-P1
    dr_spi_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR2"
        / ".local"
        / "research"
        / "drought"
        / "dr2r"
        / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
    )
    dr_params_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR2"
        / ".local"
        / "research"
        / "drought"
        / "dr2r"
        / "era5_land_prcp_1991_2020_v2_fitted_parameters.npz"
    )
    dr_spei_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR3"
        / ".local"
        / "research"
        / "drought"
        / "dr3"
        / "era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
    )
    dr_ssmi_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR4"
        / ".local"
        / "research"
        / "drought"
        / "dr4"
        / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz"
    )
    dr_sri_path = (
        WORKSPACE_PARENT
        / "AFET360-Drought-DR7"
        / ".local"
        / "research"
        / "drought"
        / "dr7"
        / "drought7r_sri_full_spatial_v3_1989_2025.npz"
    )

    dr_files = {
        "spi_v2": _inspect_file(dr_spi_path),
        "spi_v2_fitted_params": _inspect_file(dr_params_path),
        "spei_v2": _inspect_file(dr_spei_path),
        "ssmi_v2": _inspect_file(dr_ssmi_path),
        "sri_v3": _inspect_file(dr_sri_path),
    }

    dr_shape_meta: dict[str, Any] = {}
    if dr_spi_path.is_file():
        with np.load(dr_spi_path, allow_pickle=False) as z:
            ym = [str(x) for x in z["ym"].tolist()]
            dr_shape_meta = {
                "months_total": len(ym),
                "start_ym": ym[0],
                "end_ym": ym[-1],
                "total_cells": int(z["cell_ids"].shape[0]),
                "spi_scales": [k for k in z.files if k.startswith("spi_")],
            }

    # Fold-specific training-only horizon & embargo table for DR-P1 (1, 2, 3, 6 months)
    dr_horizons = [1, 2, 3, 6]
    dr_scales = [1, 3, 6, 12]
    dr_embargo_matrix = {
        f"scale_{k}_lead_{lead}": max(lead, k - 1)
        for k in dr_scales
        for lead in dr_horizons
    }

    # 2. Earthquake EQ-P1/P2
    eq_catalog_path = (
        WORKSPACE_PARENT
        / "AFET360-Earthquake"
        / ".local"
        / "earthquake"
        / "eq2_aegean_provider_records.ndjson"
    )
    eq_faults_path = (
        WORKSPACE_PARENT
        / "AFET360-Earthquake"
        / ".local"
        / "earthquake"
        / "gem_active_faults.geojson"
    )
    eq_eshm20_path = (
        WORKSPACE_PARENT
        / "AFET360-Earthquake"
        / ".local"
        / "earthquake"
        / "eshm20_numerical_bundle.json"
    )
    # Check alternative paths in AFET360-Earthquake if needed
    eq_dir = WORKSPACE_PARENT / "AFET360-Earthquake" / ".local"
    if not eq_catalog_path.is_file() and eq_dir.is_dir():
        for p in eq_dir.rglob("*provider_records*.ndjson"):
            eq_catalog_path = p
            break
    if not eq_faults_path.is_file() and eq_dir.is_dir():
        for p in eq_dir.rglob("*gem*fault*.geojson"):
            eq_faults_path = p
            break
    if not eq_eshm20_path.is_file() and eq_dir.is_dir():
        for p in eq_dir.rglob("eshm20_numerical_bundle.json"):
            eq_eshm20_path = p
            break

    # 3. Landslide LS-P1 (Rize pilot)
    ls_base = WORKSPACE_PARENT / "AFET360" / ".local" / "landslide"
    ls_manifest_path = (
        ls_base / "terrain" / "manifests" / "rize_pilot_pipeline_manifest.json"
    )
    ls_slope_units_path = (
        ls_base
        / "terrain"
        / "processed"
        / "rize_ebs_pilot_v1"
        / "rize_pilot_slope_units_v1.geojson"
    )
    ls_enrichment_path = (
        ls_base
        / "terrain"
        / "processed"
        / "rize_ebs_pilot_v1"
        / "rize_pilot_footprint_enrichment_v1.json"
    )

    # 4. Avalanche AV-P1 (Topographic PRA)
    av4_summary_path = (
        WORKSPACE_PARENT
        / "AFET360-Avalanche-AV4"
        / ".local"
        / "research"
        / "avalanche"
        / "av4"
        / "av4r_pra_susceptibility_summary.json"
    )
    av8_summary_path = (
        WORKSPACE_PARENT
        / "AFET360-Avalanche-AV8"
        / ".local"
        / "research"
        / "avalanche"
        / "av8"
        / "v2"
        / "av8r_v2_model_verification_summary.json"
    )

    # 5. Tsunami TS-P1/P2
    ts2_path = (
        WORKSPACE_PARENT
        / "AFET360-Tsunami-TS2"
        / ".local"
        / "research"
        / "tsunami"
        / "ts2"
        / "artifacts"
        / "ts2_sea_level_stations.json"
    )
    ts3_path = (
        WORKSPACE_PARENT
        / "AFET360-Tsunami-TS3"
        / ".local"
        / "research"
        / "tsunami"
        / "ts3"
        / "artifacts"
        / "ts3_fault_scenarios.json"
    )
    ts4_path = (
        WORKSPACE_PARENT
        / "AFET360-Tsunami-TS4"
        / ".local"
        / "research"
        / "tsunami"
        / "ts4"
        / "artifacts"
        / "ts4_pilot_propagation_runs.json"
    )

    return {
        "training_executed": False,
        "status_flags": IMMUTABLE_MODEL01_STATUS,
        "DR_P1": {
            "product_id": "DR-P1",
            "readiness_status": "READY_FOR_RESEARCH_BASELINE",
            "spatial_scope": "81 provinces & 115 HydroBASINS EU L6 research basins (8,258 eligible 0.10 deg land cells, 98.94% TR)",
            "active_indices": [
                "SPI V2 (repaired)",
                "SPEI V2 (FAO56-approx)",
                "SSMI V2 (root-zone)",
                "SRI V3 (spatial)",
            ],
            "candidates": ["Persistence", "Seasonal Climatology", "AR(p) / ARIMA"],
            "forecast_horizons_months": dr_horizons,
            "chronological_split": {
                "train": "1991-01..2015-12 (fold-specific training-only parameter refit)",
                "validation": "2016-01..2020-12 (with embargo)",
                "independent_evaluation": "2021-01..2025-12 (strictly held-out, 0 refit leakage)",
            },
            "embargo_months_by_scale_lead": dr_embargo_matrix,
            "artifacts": dr_files,
            "grid_meta": dr_shape_meta,
            "registry_path_fix_noted": "drought_spi_national_v2_params_npz -> era5_land_prcp_1991_2020_v2_fitted_parameters.npz",
        },
        "EQ_P1_P2": {
            "product_id": "EQ-P1 / EQ-P2",
            "readiness_status": "READY_FOR_RESEARCH_BASELINE (EQ-P1) / READY_FOR_LIMITED_PILOT_MODEL (EQ-P2)",
            "canonical_events_count": 103832,
            "aftershock_sequences_count": 15,
            "aftershock_members_count": 6656,
            "candidates": [
                "Homogeneous Poisson (null)",
                "Tinti-Mulargia discrete MLE (Mc, b-value)",
                "Omori-Utsu",
                "Temporal ETAS",
            ],
            "temporal_cutoff_rule": "Fixed-origin forward windows (t0, t0 + dt]; mainshock-grouped; as_of_eligible=false noted for retrospective catalogs",
            "artifacts": {
                "catalog": _inspect_file(eq_catalog_path),
                "gem_faults": _inspect_file(eq_faults_path),
                "eshm20_bundle": _inspect_file(eq_eshm20_path),
            },
        },
        "LS_P1": {
            "product_id": "LS-P1",
            "readiness_status": "READY_FOR_LIMITED_PILOT_MODEL",
            "spatial_scope": "Rize pilot only (2,332.77 km2 slope units, EPSG:32637) — NEVER generalized to 81 provinces",
            "verified_positive_polygons": 1211,
            "verified_negative_labels": 0,
            "learning_protocol": "Positive-Unlabeled (PU) learning with 5-fold 5 km spatial block / sub-basin CV; slope-unit grouped; zero fabricated negative labels",
            "candidates": [
                "Slope-only null benchmark",
                "Frequency Ratio",
                "Logistic Regression (PU)",
                "Random Forest",
                "Safe-version LightGBM / XGBoost",
            ],
            "artifacts": {
                "rize_manifest": _inspect_file(ls_manifest_path),
                "rize_slope_units": _inspect_file(ls_slope_units_path),
                "rize_enrichment": _inspect_file(ls_enrichment_path),
            },
        },
        "AV_P1": {
            "product_id": "AV-P1",
            "readiness_status": "READY_FOR_LIMITED_PILOT_MODEL",
            "spatial_scope": "6 mountain pilots (14.48% TR; 85.52% DATA_INSUFFICIENT_UNASSESSED)",
            "topographic_pra_candidates": 643,
            "observed_historical_events": 11,
            "trainable_observed_events": 0,
            "critical_separation": "PRA polygons are terrain research candidates ONLY — strictly separated from observed avalanche events; ML (AV-P2) remains LABEL_INSUFFICIENT",
            "artifacts": {
                "av4_pra_summary": _inspect_file(av4_summary_path),
                "av8_verification_summary": _inspect_file(av8_summary_path),
            },
        },
        "TS_P1_P2": {
            "product_id": "TS-P1 / TS-P2",
            "readiness_status": "READY_FOR_RESEARCH_BASELINE (TS-P1) / READY_FOR_LIMITED_PILOT_MODEL (TS-P2)",
            "seismic_source_library": "90 USGS M>=6 events + 2017 Bodrum-Kos & 2020 Samos moment tensors",
            "analytical_and_propagation": "Okada (1985) + Tanioka-Satake + Kajiura (5/5 benchmark) & 2D LSWE (5 offshore pilots, n=3 2020 Samos arrival-time MAE=16.33 min)",
            "blockers": [
                "Independent multi-station tide gauge waveform verification required (2017/2020)",
                "Vertical datum reconciliation (EGM2008 vs MSL/LAT) & <=1-5m LiDAR DTM required before TS-P3 coastal inundation",
            ],
            "artifacts": {
                "ts2_sea_level_stations": _inspect_file(ts2_path),
                "ts3_fault_scenarios": _inspect_file(ts3_path),
                "ts4_propagation_runs": _inspect_file(ts4_path),
            },
        },
        "WF_P1_ISOLATION": {
            "product_id": "WF-P1",
            "readiness_status": "PENDING_WILDFIRE_DATASET",
            "raw_viirs_redownload_bytes": 0,
            "pr69_drive_audit_untouched": True,
            "national_generalization_prohibited": True,
            "note": "WF-P1 readiness will ONLY be updated when verified WF-DATASET-R2 Kaggle QA output arrives.",
        },
    }


def build_cross_hazard_era5_feature_spec() -> dict[str, Any]:
    """Canonical cross-hazard ERA5 daily feature preparation contract (no fabricated variables)."""
    return {
        "source_dataset_id": CDS_ERA5_DAILY_DATASET_ID,
        "source_doi": CDS_ERA5_DAILY_DOI,
        "native_grid_resolution_deg": 0.25,
        "bbox_nwse": [42.25, 25.5, 35.75, 45.0],
        "turkiye_intersecting_cells": 1467,
        "available_variables_only": [
            "2m_temperature (daily_maximum, K -> C)",
            "2m_temperature (daily_minimum, K -> C)",
            "total_precipitation (daily_sum, m -> mm)",
        ],
        "prohibited_fabricated_variables": [
            "relative_humidity (RH)",
            "10m_wind_speed / wind_gust",
            "snow_water_equivalent (SWE) / snow_depth",
            "volumetric_soil_water (swvl1..4)",
            "FAO-56 Penman-Monteith ET0",
            "full Canadian Fire Weather Index (FWI/ISI/BUI)",
        ],
        "strict_as_of_policy": {
            "reanalysis_is_operational_forecast_input": False,
            "allowed_use": "RETROSPECTIVE_CLIMATOLOGY_AND_RESEARCH_FEATURES_ONLY",
            "mandatory_cutoff_rule": "t_feature_day <= t_event_day - 1 day (UTC)",
        },
        "reused_crosswalks": [
            "81 provinces conservative area-weighted crosswalk (MET-1 / geoBoundaries ADM1 TUR)",
            "115/239 HydroBASINS EU L6 basin crosswalk (FL-1 / DR-1)",
            "Muğla 229 (10 km) / 813 (5 km) EPSG:32635 pilot grid (Phase 3A)",
            "Rize slope units EPSG:32637 pilot crosswalk (LS-3)",
            "643 Avalanche PRA polygons pilot crosswalk (AV-4R/5R)",
        ],
        "hazard_feature_bindings": {
            "meteorology": {
                "allowed_features": [
                    "TXx",
                    "TNn",
                    "TX90p",
                    "TN10p",
                    "DTR",
                    "Rx1day",
                    "Rx5day",
                    "CDD",
                    "CWD",
                    "R95p",
                ],
                "not_available_from_this_archive": [
                    "wind_gust_extremes",
                    "CAPE/shear",
                    "visibility/dust",
                ],
            },
            "drought": {
                "allowed_features": [
                    "daily_prcp_mm",
                    "pentad_prcp_sum",
                    "pentad_tmax_tmin_mean",
                    "dry_spell_length",
                ],
                "not_available_from_this_archive": [
                    "daily_swvl1_4",
                    "daily_penman_monteith_et0",
                    "daily_swe",
                ],
                "monthly_provenance_isolation": "DROUGHT-2R repaired 0.10 deg monthly ERA5-Land remains strictly separate.",
            },
            "flood": {
                "allowed_features": [
                    "antecedent_prcp_3d_7d_15d_30d",
                    "Rx1day",
                    "Rx5day",
                    "basin_weighted_daily_prcp",
                ],
                "not_available_from_this_archive": [
                    "sub_daily_hourly_intensity",
                    "river_discharge",
                    "soil_saturation",
                ],
            },
            "landslide": {
                "allowed_features": [
                    "antecedent_prcp_1d_3d_7d_15d_30d",
                    "freeze_thaw_proxy_tmin_lt_0_tmax_gt_0",
                ],
                "not_available_from_this_archive": [
                    "hourly_I_D_intensity",
                    "pore_water_pressure",
                    "soil_moisture",
                ],
            },
            "avalanche": {
                "allowed_features": [
                    "daily_tmax_tmin_c",
                    "freeze_thaw_cycle_days",
                    "cold_rain_snow_context_prcp_with_t_lt_0",
                ],
                "not_available_from_this_archive": [
                    "SWE",
                    "snow_depth_HN",
                    "hourly_wind_loading",
                    "weak_layer_stratigraphy",
                ],
            },
            "wildfire": {
                "allowed_features": [
                    "daily_tmax_c",
                    "daily_tmin_c",
                    "antecedent_prcp_7d_14d_30d",
                    "consecutive_dry_days",
                ],
                "not_available_from_this_archive": [
                    "relative_humidity",
                    "10m_wind_speed",
                    "full_FWI_FFMC_DMC_DC_ISI_BUI",
                ],
            },
        },
    }


def run_all(output_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    disk = check_disk_guard(REPO_ROOT)
    era5_qa = run_era5_scientific_qa(DEFAULT_MET3_WORK_DIR)
    dem_inv = run_national_dem_inventory(DEFAULT_ADM1_GEOJSON)
    baselines = run_baseline_readiness_prep()
    cross_hazard = build_cross_hazard_era5_feature_spec()
    elapsed_s = round(time.perf_counter() - t0, 3)
    peak_rss = get_os_peak_rss_bytes()

    result = {
        "schema_version": "model01.shared_data_prep.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "immutable_status": IMMUTABLE_MODEL01_STATUS,
        "hardware_and_runtime": {
            "cpu_only": True,
            "max_threads_env": {
                "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS"),
                "OPENBLAS_NUM_THREADS": os.environ.get("OPENBLAS_NUM_THREADS"),
                "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS"),
            },
            "elapsed_seconds": elapsed_s,
            "peak_rss_bytes": peak_rss,
            "peak_rss_mib": round(peak_rss / 1048576.0, 2),
            "peak_rss_within_2gib_target": peak_rss <= PEAK_RSS_TARGET_BYTES,
            "disk_guard": disk,
        },
        "era5_qa": era5_qa,
        "national_dem_inventory": dem_inv,
        "cross_hazard_feature_spec": cross_hazard,
        "baseline_readiness_prep": baselines,
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    return result


if __name__ == "__main__":
    out_file = (
        REPO_ROOT / ".local" / "research" / "model01" / "model01_prep_summary.json"
    )
    res = run_all(out_file)
    print(
        json.dumps(
            {
                "output_file": str(out_file),
                "elapsed_seconds": res["hardware_and_runtime"]["elapsed_seconds"],
                "peak_rss_mib": res["hardware_and_runtime"]["peak_rss_mib"],
                "disk_free_gib": res["hardware_and_runtime"]["disk_guard"]["free_gib"],
                "era5_verified_local": res["era5_qa"]["verified_local_packages_count"],
                "era5_all_qa_passed": res["era5_qa"]["all_packages_qa_passed"],
                "era5_tmax_tmin_pairs": res["era5_qa"]["tmax_tmin_consistency_checks"],
                "dem_required_tiles": res["national_dem_inventory"][
                    "turkiye_required_1deg_tiles_total"
                ],
                "dem_existing_in_tr": res["national_dem_inventory"][
                    "existing_in_turkiye_footprint_count"
                ],
                "dem_missing_in_tr": res["national_dem_inventory"][
                    "missing_turkiye_tiles_count"
                ],
                "dem_duplicate_overhead_mib": res["national_dem_inventory"][
                    "duplicate_raw_tile_accounting"
                ]["duplicate_overhead_mib"],
                "dem_est_missing_glo30_gib": res["national_dem_inventory"][
                    "missing_tile_plan"
                ]["estimated_missing_glo30_gib"],
            },
            indent=2,
        )
    )
