"""AFET360 MODEL-01R: National Shared Data Completion Engine.

Implements deterministic, CPU-only (<=2 threads), bounded-memory (<=2 GiB OS Peak RSS)
operations for MODEL-01R:
1. Streaming SHA-256 verification and raster QA of existing 63 Copernicus DEM GLO-30 tiles
   and duplicate detection across all local AFET360 worktrees.
2. Controlled, budget-capped (<=1.6 GiB new transfer, >=5 GiB free disk) acquisition of
   missing 55 Copernicus DEM GLO-30 tiles via DEM-BATCH-1..4 with first-tile smoke QA gate
   and strict no-GLO-90 fallback.
3. Exact 81-province geometric intersection coverage recomputation (geoBoundaries ADM1 TUR).
4. Bounded-memory tile-based shared terrain feature generation (elevation, slope, aspect,
   profile & plan curvature, TRI/ruggedness, tile-local hydrological terrain features) with
   1-pixel neighbor halo, seam QA, NoData edge audit, and 8-hazard shared terrain registry.
5. Wildfire WF-DATASET-R3 user-provided Kaggle execution evidence recording (strictly
   non-independent Drive verification, PR #69 untouched, 0 B VIIRS re-download).
6. Updated 8-hazard product-level scientific model readiness registry.

Immutable Scientific & Security Boundaries:
- MODEL_NOT_TRAINED, NOT_CALIBRATED, forecast_active=false, official_warning=false.
- Copernicus DEM GLO-30 is DSM (EGM2008 / EPSG:3855), NOT bare-earth DTM.
- DEM acquisition alone does NOT establish national model adequacy or tsunami inundation validation.
- Rasters are NEVER stored in Git or PostgreSQL BYTEA.
- TLS verification is ALWAYS enabled (verify=True).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import gc
import hashlib
import json
import math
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

import httpx
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

WORKSPACE_PARENT = REPO_ROOT.parent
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
DEFAULT_SHARED_DEM_DIR = REPO_ROOT / ".local" / "research" / "shared_dem"
DEFAULT_MET3_WORK_DIR = (
    WORKSPACE_PARENT
    / "AFET360-Meteorology-MET3"
    / ".local"
    / "research"
    / "meteorology"
    / "met3"
)

# Hard safety & resource ceilings
DEM_NEW_TRANSFER_CAP_BYTES = int(1.6 * 1024 * 1024 * 1024)  # 1.6 GiB strict cap
MIN_FREE_DISK_BYTES = 5 * 1024 * 1024 * 1024  # 5 GiB minimum free disk
PEAK_RSS_TARGET_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB OS Peak RSS target
COPERNICUS_GLO30_S3_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"

RAW_COPERNICUS_GLO30_RE = re.compile(
    r"^Copernicus_DSM_COG_10_(N\d{2})_00_(E\d{3})_00_DEM\.tif$",
    re.IGNORECASE,
)
RAW_COPERNICUS_ANY_RE = re.compile(
    r"^Copernicus_DSM_COG_(10|30)_(N\d{2})_00_(E\d{3})_00_DEM\.tif$",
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

# Immutable scientific guardrails for MODEL-01R
IMMUTABLE_MODEL01R_STATUS: dict[str, Any] = {
    "phase": "MODEL-01R",
    "final_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_training_status": "MODEL_NOT_TRAINED",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_warning": False,
    "frontend_source_changes": 0,
    "new_migrations": 0,
    "main_merge_performed": False,
    "graphify_status": "NOT_RUN",
    "model02_started": False,
    "wildfire_raw_viirs_redownload_bytes": 0,
    "gfs_new_archive_bytes": 0,
    "dem_new_transfer_cap_bytes": DEM_NEW_TRANSFER_CAP_BYTES,
    "dem_surface_type": "DSM_DIGITAL_SURFACE_MODEL_NOT_BARE_EARTH_DTM",
    "dem_vertical_datum": "EGM2008 (EPSG:3855)",
    "dem_alone_sufficient_for_national_model_or_tsunami_inundation": False,
}

# User-provided Kaggle WF-DATASET-R3 execution evidence (verbatim, non-independent Drive check)
WF_DATASET_R3_USER_EVIDENCE: dict[str, Any] = {
    "evidence_classification": "USER_PROVIDED_KAGGLE_EXECUTION_EVIDENCE",
    "drive_files_independently_verified": False,
    "pr69_modified": False,
    "drive_archive_modified": False,
    "notebook_rerun": False,
    "raw_viirs_redownload_bytes": 0,
    "dataset_stage": "DATASET_COMPLETE",
    "viirs_pairs_processed": 8189,
    "viirs_pairs_total": 8189,
    "partitions_completed": 36,
    "partitions_total": 36,
    "unique_samples": 227168,
    "positive_labels": 595,
    "valid_negative_labels": 156835,
    "ambiguous_or_excluded_labels": 69738,
    "independent_fire_event_groups": 439,
    "split_counts": {
        "train": 123372,
        "validation": 40986,
        "test": 40986,
        "spatial_holdout": 21824,
    },
    "leakage_checks": {
        "temporal_leakage": 0,
        "event_group_leakage": 0,
        "spatial_leakage": 0,
    },
    "spatial_coverage_complete": True,
    "model_trained": False,
    "readiness_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "preserved_limitations": [
        "Mugla pilot spatial boundary only (NOT national 81-province wildfire training data)",
        "Severe class imbalance: 595 positives vs 156,835 valid negatives (0.3779% positive prevalence among valid labels)",
        "Missing satellite vegetation stress indices (VCI/VHI) in feature table",
        "Missing multi-year operational NWP forecast archive (reanalysis != operational forecast)",
        "LightGBM security gate preserved (no vulnerable version allowed; security gates untouched)",
        "Google Drive artifacts were NOT independently downloaded or SHA-256 inspected in MODEL-01R",
    ],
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


def compute_sha256_streaming(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 digest in constant memory."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def check_disk_guard(path: Path = REPO_ROOT) -> dict[str, Any]:
    usage = shutil.disk_usage(path)
    return {
        "free_bytes": int(usage.free),
        "free_gib": round(usage.free / (1024**3), 2),
        "min_required_gib": 5.0,
        "guard_passed": usage.free >= MIN_FREE_DISK_BYTES,
    }


def copernicus_glo30_tile_name(tile_id: str) -> str:
    """Build canonical Copernicus DEM GLO-30 COG filename stem from tile ID (e.g. N39E032)."""
    m = re.fullmatch(r"(N\d{2})(E\d{3})", tile_id.upper())
    if not m:
        raise ValueError(f"Invalid tile_id: {tile_id!r}")
    return f"Copernicus_DSM_COG_10_{m.group(1)}_00_{m.group(2)}_00_DEM"


def copernicus_glo30_s3_url(tile_id: str) -> str:
    """Strict GLO-30 (10 arcsec=30m? No, COG_10 = 1 arcsec = 30m) AWS Open Data HTTPS URL."""
    stem = copernicus_glo30_tile_name(tile_id)
    return f"{COPERNICUS_GLO30_S3_BASE}/{stem}/{stem}.tif"


def assign_dem_batch(tile_id: str) -> str:
    """Assign a Turkey tile ID to DEM-BATCH-1..4 matching MODEL_01_NATIONAL_DEM_PLAN."""
    lon = int(tile_id[4:7])
    if lon <= 31:
        return "DEM-BATCH-1"
    if lon <= 35:
        return "DEM-BATCH-2"
    if lon <= 39:
        return "DEM-BATCH-3"
    return "DEM-BATCH-4"


def compute_turkiye_required_tiles(
    adm1_geojson_path: Path = DEFAULT_ADM1_GEOJSON,
) -> tuple[set[str], dict[str, list[str]], dict[str, list[str]]]:
    """Compute exact 1x1 deg Copernicus DEM tile footprint intersecting 81 Turkish provinces."""
    from shapely.geometry import box, shape  # type: ignore[import-untyped]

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
        lat_min = int(math.floor(miny))
        lat_max = int(math.floor(maxy))
        lon_min = int(math.floor(minx))
        lon_max = int(math.floor(maxx))
        p_tiles: list[str] = []
        for lat in range(lat_min, lat_max + 1):
            for lon in range(lon_min, lon_max + 1):
                if geom.intersects(box(lon, lat, lon + 1, lat + 1)):
                    tid = f"N{lat:02d}E{lon:03d}"
                    required_tiles.add(tid)
                    p_tiles.append(tid)
                    tile_to_provinces[tid].append(prov_name)
        province_required_tiles[prov_name] = sorted(set(p_tiles))

    return required_tiles, province_required_tiles, dict(tile_to_provinces)


def qa_dem_geotiff(
    tif_path: Path,
    expected_tile_id: str,
    *,
    compute_stats: bool = True,
) -> dict[str, Any]:
    """Verify CRS, resolution, extent, NoData, vertical datum, geometry, and SHA-256 of a GLO-30 tile."""
    import rasterio

    m = re.fullmatch(r"N(\d{2})E(\d{3})", expected_tile_id.upper())
    if not m:
        raise ValueError(f"Invalid expected_tile_id: {expected_tile_id!r}")
    exp_lat = float(int(m.group(1)))
    exp_lon = float(int(m.group(2)))

    sha = compute_sha256_streaming(tif_path)
    file_bytes = tif_path.stat().st_size

    with rasterio.open(tif_path) as ds:
        crs_str = str(ds.crs) if ds.crs else ""
        epsg = ds.crs.to_epsg() if ds.crs else None
        width = ds.width
        height = ds.height
        count = ds.count
        dtype = str(ds.dtypes[0]) if ds.dtypes else "unknown"
        nodata = ds.nodata
        bounds = ds.bounds
        res_x = abs(ds.transform.a)
        res_y = abs(ds.transform.e)
        driver = ds.driver
        is_tiled = bool(ds.is_tiled)

        # Check extent matches expected 1x1 deg tile (tolerance 0.01 deg for half-pixel registration)
        extent_ok = (
            abs(bounds.left - exp_lon) <= 0.01
            and abs(bounds.right - (exp_lon + 1.0)) <= 0.01
            and abs(bounds.bottom - exp_lat) <= 0.01
            and abs(bounds.top - (exp_lat + 1.0)) <= 0.01
        )
        # Copernicus GLO-30: 1 arcsec latitude (~0.00027778 deg); longitude 1 arcsec for <50N
        # Turkey is 35N-43N so both res_x and res_y must be ~1/3600 deg (0.00027778 deg)
        expected_res = 1.0 / 3600.0
        res_ok = (
            abs(res_y - expected_res) <= 1e-5
            and abs(res_x - expected_res) <= 1e-5
            and width == 3600
            and height == 3600
        )
        crs_ok = epsg == 4326

        min_elev: float | None = None
        max_elev: float | None = None
        mean_elev: float | None = None
        nodata_pixels = 0
        nan_pixels = 0
        valid_pixels = 0

        if compute_stats:
            arr = ds.read(1)
            nan_mask = np.isnan(arr) | np.isinf(arr)
            nan_pixels = int(nan_mask.sum())
            if nodata is not None and not np.isnan(nodata):
                nd_mask = arr == nodata
            else:
                nd_mask = np.zeros(arr.shape, dtype=bool)
            nodata_pixels = int(nd_mask.sum())
            valid_mask = (~nan_mask) & (~nd_mask)
            valid_pixels = int(valid_mask.sum())
            if valid_pixels > 0:
                valid_vals = arr[valid_mask]
                min_elev = round(float(np.min(valid_vals)), 3)
                max_elev = round(float(np.max(valid_vals)), 3)
                mean_elev = round(float(np.mean(valid_vals)), 3)
            del arr

        # Turkey physical elevation sanity (-500 m to +6000 m; Mt Ararat is 5137 m)
        elev_sane = (
            valid_pixels > 0
            and min_elev is not None
            and max_elev is not None
            and -500.0 <= min_elev <= 6000.0
            and -500.0 <= max_elev <= 6000.0
        )

    qa_passed = bool(
        file_bytes > 0
        and driver == "GTiff"
        and count == 1
        and crs_ok
        and res_ok
        and extent_ok
        and nan_pixels == 0
        and elev_sane
    )

    return {
        "tile_id": expected_tile_id.upper(),
        "file_bytes": file_bytes,
        "sha256": sha,
        "driver": driver,
        "is_tiled": is_tiled,
        "crs": crs_str,
        "epsg": epsg,
        "vertical_datum": "EGM2008 (EPSG:3855)",
        "surface_model_type": "DSM",
        "width": width,
        "height": height,
        "bands": count,
        "dtype": dtype,
        "resolution_deg": [round(res_x, 8), round(res_y, 8)],
        "bounds_wsen": [
            round(bounds.left, 6),
            round(bounds.bottom, 6),
            round(bounds.right, 6),
            round(bounds.top, 6),
        ],
        "nodata_value": nodata,
        "nodata_pixels": nodata_pixels,
        "nan_or_inf_pixels": nan_pixels,
        "valid_pixels": valid_pixels,
        "min_elev_m": min_elev,
        "max_elev_m": max_elev,
        "mean_elev_m": mean_elev,
        "crs_ok": crs_ok,
        "resolution_ok": res_ok,
        "extent_ok": extent_ok,
        "elevation_sanity_ok": elev_sane,
        "qa_passed": qa_passed,
    }


def verify_existing_dem_inventory(
    adm1_geojson_path: Path = DEFAULT_ADM1_GEOJSON,
    shared_dem_dir: Path = DEFAULT_SHARED_DEM_DIR,
) -> dict[str, Any]:
    """Scan all AFET360* worktrees, verify every existing GLO-30 tile with SHA-256 & QA, detect duplicates."""
    required_tiles, province_required_tiles, tile_to_provinces = (
        compute_turkiye_required_tiles(adm1_geojson_path)
    )

    raw_tiles_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    derived_rasters: list[dict[str, Any]] = []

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
            for fn in sorted(filenames):
                low = fn.lower()
                if not (low.endswith(".tif") or low.endswith(".tiff")):
                    continue
                p = Path(dirpath) / fn
                rel = str(p.relative_to(wt)).replace("\\", "/")
                low_rel = rel.lower()
                if any(tok in low_rel for tok in NON_DEM_TOKENS):
                    continue
                m = RAW_COPERNICUS_ANY_RE.match(fn)
                if m:
                    res_code, lat_s, lon_s = m.group(1), m.group(2), m.group(3)
                    tid = f"{lat_s.upper()}{lon_s.upper()}"
                    if res_code != "10":
                        # Do not treat GLO-90 as GLO-30
                        continue
                    qa = qa_dem_geotiff(p, tid, compute_stats=True)
                    raw_tiles_by_id[tid].append(
                        {
                            "worktree": wt.name,
                            "relative_path": rel,
                            "abs_path": str(p),
                            **qa,
                        }
                    )
                elif (
                    any(tok in low_rel for tok in DERIVED_TERRAIN_TOKENS)
                    or "dem" in low_rel
                ):
                    derived_rasters.append(
                        {
                            "worktree": wt.name,
                            "relative_path": rel,
                            "size_bytes": p.stat().st_size,
                        }
                    )

    # Deduplicate and verify duplicate SHA-256 identity
    canonical_tiles: dict[str, dict[str, Any]] = {}
    duplicates: list[dict[str, Any]] = []
    duplicate_extra_bytes = 0

    for tid in sorted(raw_tiles_by_id.keys()):
        copies = raw_tiles_by_id[tid]
        # Prefer verified copies; deterministic sort by worktree/path
        verified_copies = [c for c in copies if c["qa_passed"]]
        if not verified_copies:
            continue
        canonical = verified_copies[0]
        canonical_tiles[tid] = canonical
        if len(copies) > 1:
            unique_hashes = sorted({c["sha256"] for c in copies})
            extra = sum(c["file_bytes"] for c in copies[1:])
            duplicate_extra_bytes += extra
            duplicates.append(
                {
                    "tile_id": tid,
                    "copy_count": len(copies),
                    "identical_sha256": len(unique_hashes) == 1,
                    "sha256_values": unique_hashes,
                    "extra_bytes": extra,
                    "locations": [
                        f"{c['worktree']}/{c['relative_path']}" for c in copies
                    ],
                }
            )

    existing_in_tr = sorted(required_tiles & set(canonical_tiles.keys()))
    missing_in_tr = sorted(required_tiles - set(canonical_tiles.keys()))
    coverage = compute_province_coverage(
        province_required_tiles, set(canonical_tiles.keys())
    )

    return {
        "required_turkiye_tiles_count": len(required_tiles),
        "existing_verified_unique_tiles_count": len(existing_in_tr),
        "missing_tiles_count": len(missing_in_tr),
        "missing_tiles": missing_in_tr,
        "duplicate_tile_ids_count": len(duplicates),
        "duplicate_extra_bytes": duplicate_extra_bytes,
        "duplicates": duplicates,
        "canonical_tiles": canonical_tiles,
        "existing_derived_rasters_count": len(derived_rasters),
        "existing_derived_rasters_bytes": sum(d["size_bytes"] for d in derived_rasters),
        "province_coverage": coverage,
        "tile_to_provinces": tile_to_provinces,
        "province_required_tiles": province_required_tiles,
    }


def compute_province_coverage(
    province_required_tiles: dict[str, list[str]],
    available_tile_ids: set[str],
) -> dict[str, Any]:
    """Compute exact 81-province full/partial/missing DEM coverage."""
    full_provs: list[str] = []
    partial_provs: list[str] = []
    none_provs: list[str] = []
    per_province: list[dict[str, Any]] = []

    for prov, req_t in sorted(province_required_tiles.items()):
        have = [t for t in req_t if t in available_tile_ids]
        miss = [t for t in req_t if t not in available_tile_ids]
        pct = round(100.0 * len(have) / len(req_t), 2) if req_t else 0.0
        if len(have) == len(req_t) and len(req_t) > 0:
            status = "FULL"
            full_provs.append(prov)
        elif len(have) > 0:
            status = "PARTIAL"
            partial_provs.append(prov)
        else:
            status = "MISSING"
            none_provs.append(prov)
        per_province.append(
            {
                "province": prov,
                "required_tiles": len(req_t),
                "available_tiles": len(have),
                "missing_tiles": len(miss),
                "coverage_pct": pct,
                "status": status,
            }
        )

    return {
        "total_provinces": len(province_required_tiles),
        "full_coverage_count": len(full_provs),
        "partial_coverage_count": len(partial_provs),
        "no_coverage_count": len(none_provs),
        "full_provinces": full_provs,
        "partial_provinces": partial_provs,
        "no_coverage_provinces": none_provs,
        "per_province": per_province,
    }


def acquire_missing_glo30_tiles(
    missing_tiles: list[str],
    *,
    output_dir: Path = DEFAULT_SHARED_DEM_DIR / "raw_glo30",
    ledger_path: Path = DEFAULT_SHARED_DEM_DIR / "dem_acquisition_ledger.json",
    approve_real_acquisition: bool = False,
    max_new_bytes: int = DEM_NEW_TRANSFER_CAP_BYTES,
    max_additional_bytes: int | None = None,
) -> dict[str, Any]:
    """Controlled acquisition of missing GLO-30 tiles via DEM-BATCH-1..4 with smoke gate & budget cap."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)

    # Load persistent ledger if resuming
    if ledger_path.is_file():
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    else:
        ledger = {
            "phase": "MODEL-01R",
            "product": "Copernicus DEM GLO-30 Public (AWS Open Data, DSM, EGM2008)",
            "glo90_fallback_allowed": False,
            "tls_verify_enforced": True,
            "max_new_transfer_bytes": max_new_bytes,
            "total_new_transfer_bytes": 0,
            "smoke_probe_bytes": 0,
            "retry_and_failed_bytes": 0,
            "smoke_gate": None,
            "tiles": {},
        }

    prior_transfer_bytes = int(ledger.get("total_new_transfer_bytes", 0))
    if max_additional_bytes is not None:
        effective_cap_bytes = prior_transfer_bytes + int(max_additional_bytes)
        ledger["max_new_transfer_bytes"] = effective_cap_bytes
    else:
        effective_cap_bytes = max_new_bytes
    max_new_bytes = effective_cap_bytes

    # Order missing tiles by DEM-BATCH-1..4 then tile_id
    ordered = sorted(missing_tiles, key=lambda t: (assign_dem_batch(t), t))
    if not approve_real_acquisition:
        return {
            "dry_run": True,
            "planned_tiles_count": len(ordered),
            "batches": {
                b: [t for t in ordered if assign_dem_batch(t) == b]
                for b in ("DEM-BATCH-1", "DEM-BATCH-2", "DEM-BATCH-3", "DEM-BATCH-4")
            },
            "ledger": ledger,
        }

    stopped_reason: str | None = None
    with httpx.Client(verify=True, timeout=180.0, follow_redirects=True) as client:
        for idx, tid in enumerate(ordered):
            batch_id = assign_dem_batch(tid)
            stem = copernicus_glo30_tile_name(tid)
            dest = output_dir / f"{stem}.tif"
            url = copernicus_glo30_s3_url(tid)

            # Skip if already downloaded & verified in ledger and on disk
            prev = ledger["tiles"].get(tid)
            if (
                prev
                and prev.get("status") == "VERIFIED_COMPLETE"
                and dest.is_file()
                and dest.stat().st_size > 0
            ):
                continue

            # Disk guard (>= 5 GiB free)
            disk = check_disk_guard(output_dir)
            if not disk["guard_passed"]:
                stopped_reason = f"DISK_GUARD_STOP: free={disk['free_gib']} GiB < 5.0 GiB before {tid}"
                break

            # Smoke probe on very first new tile before full batch
            if ledger["smoke_gate"] is None:
                rem = max_new_bytes - ledger["total_new_transfer_bytes"]
                if rem < 65536:
                    stopped_reason = "BUDGET_EXCEEDED_BEFORE_SMOKE"
                    break
                r_probe = client.get(url, headers={"Range": "bytes=0-65535"})
                probe_bytes = len(r_probe.content)
                ledger["smoke_probe_bytes"] += probe_bytes
                ledger["total_new_transfer_bytes"] += probe_bytes
                magic = r_probe.content[:4]
                is_tiff = magic in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
                if r_probe.status_code not in (200, 206) or not is_tiff:
                    stopped_reason = f"SMOKE_GATE_FAILED: {tid} status={r_probe.status_code} is_tiff={is_tiff}"
                    ledger["smoke_gate"] = {
                        "tile_id": tid,
                        "passed": False,
                        "http_status": r_probe.status_code,
                        "probe_bytes": probe_bytes,
                        "is_tiff_magic": is_tiff,
                    }
                    ledger_path.write_text(
                        json.dumps(ledger, indent=2), encoding="utf-8"
                    )
                    break
                ledger["smoke_gate"] = {
                    "tile_id": tid,
                    "batch_id": batch_id,
                    "passed": True,
                    "http_status": r_probe.status_code,
                    "probe_bytes": probe_bytes,
                    "is_tiff_magic": is_tiff,
                    "tls_verified": True,
                    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
                }

            # Stream-download full GLO-30 tile with strict budget cap
            tmp_path = dest.with_suffix(".tif.part")
            downloaded_ok = False
            tile_err: str | None = None

            for attempt in range(3):
                rem = max_new_bytes - ledger["total_new_transfer_bytes"]
                if rem <= 0:
                    stopped_reason = f"BUDGET_CAP_REACHED_1_6_GIB before {tid}"
                    break
                attempt_bytes = 0
                try:
                    with client.stream("GET", url) as resp:
                        resp.raise_for_status()
                        cl = resp.headers.get("content-length")
                        if cl and int(cl) > rem:
                            stopped_reason = (
                                f"BUDGET_CAP_WOULD_EXCEED before {tid}: "
                                f"content_length={cl} > remaining={rem}"
                            )
                            break
                        with tmp_path.open("wb") as out_f:
                            for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                                attempt_bytes += len(chunk)
                                if attempt_bytes > rem:
                                    raise RuntimeError(
                                        f"Budget cap exceeded mid-stream for {tid}"
                                    )
                                out_f.write(chunk)
                    ledger["total_new_transfer_bytes"] += attempt_bytes
                    tmp_path.replace(dest)
                    downloaded_ok = True
                    break
                except Exception as exc:
                    ledger["retry_and_failed_bytes"] += attempt_bytes
                    ledger["total_new_transfer_bytes"] += attempt_bytes
                    if tmp_path.exists():
                        tmp_path.unlink(missing_ok=True)
                    tile_err = str(exc)
                    if "Budget cap exceeded" in tile_err:
                        stopped_reason = tile_err
                        break
                    if attempt < 2:
                        time.sleep(2.0 * (attempt + 1))

            if stopped_reason is not None:
                ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
                break

            if not downloaded_ok:
                is_upstream_404 = bool(tile_err and "404 Not Found" in tile_err)
                ledger["tiles"][tid] = {
                    "tile_id": tid,
                    "batch_id": batch_id,
                    "status": (
                        "UNAVAILABLE_UPSTREAM_404_GLO30_PUBLIC"
                        if is_upstream_404
                        else "FAILED"
                    ),
                    "error": tile_err,
                }
                ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
                if is_upstream_404:
                    continue
                stopped_reason = f"DOWNLOAD_FAILED: {tid}: {tile_err}"
                break

            # Real file QA gate immediately after download
            qa = qa_dem_geotiff(dest, tid, compute_stats=True)
            if not qa["qa_passed"]:
                ledger["tiles"][tid] = {
                    "tile_id": tid,
                    "batch_id": batch_id,
                    "status": "QA_FAILED",
                    "qa": qa,
                }
                ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
                stopped_reason = f"QA_GATE_FAILED: {tid}"
                break

            if idx == 0 and ledger["smoke_gate"] is not None:
                ledger["smoke_gate"]["full_tile_qa_passed"] = True
                ledger["smoke_gate"]["full_tile_sha256"] = qa["sha256"]
                ledger["smoke_gate"]["full_tile_bytes"] = qa["file_bytes"]

            ledger["tiles"][tid] = {
                "tile_id": tid,
                "batch_id": batch_id,
                "status": "VERIFIED_COMPLETE",
                "relative_path": str(dest.relative_to(REPO_ROOT)).replace("\\", "/"),
                "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
                **qa,
            }
            ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    return {
        "dry_run": False,
        "stopped_reason": stopped_reason,
        "completed_new_tiles_count": sum(
            1
            for t in ledger["tiles"].values()
            if t.get("status") == "VERIFIED_COMPLETE"
        ),
        "total_new_transfer_bytes": ledger["total_new_transfer_bytes"],
        "total_new_transfer_gib": round(
            ledger["total_new_transfer_bytes"] / (1024**3), 4
        ),
        "within_1_6_gib_cap": ledger["total_new_transfer_bytes"] <= max_new_bytes,
        "ledger_path": str(ledger_path),
        "ledger": ledger,
    }


def _neighbor_tile_id(tile_id: str, dlat: int, dlon: int) -> str:
    lat = int(tile_id[1:3]) + dlat
    lon = int(tile_id[4:7]) + dlon
    return f"N{lat:02d}E{lon:03d}"


def _load_tile_with_1px_halo(
    tile_id: str,
    tile_paths: dict[str, Path],
) -> tuple[np.ndarray, dict[str, Any], dict[str, bool]]:
    """Load 3600x3600 tile padded with a 1-pixel halo from adjacent tiles when available."""
    import rasterio
    from rasterio.windows import Window

    p = tile_paths[tile_id]
    with rasterio.open(p) as ds:
        core = ds.read(1).astype(np.float32)
        h, w = core.shape
        profile = ds.profile.copy()
        bounds = ds.bounds
        transform = ds.transform
        nodata = ds.nodata

    if nodata is not None and not np.isnan(nodata):
        core = np.where(core == nodata, np.nan, core)

    padded = np.empty((h + 2, w + 2), dtype=np.float32)
    padded[1:-1, 1:-1] = core
    # Default edge replicate before filling from real neighbors
    padded[0, 1:-1] = core[0, :]
    padded[-1, 1:-1] = core[-1, :]
    padded[1:-1, 0] = core[:, 0]
    padded[1:-1, -1] = core[:, -1]
    padded[0, 0] = core[0, 0]
    padded[0, -1] = core[0, -1]
    padded[-1, 0] = core[-1, 0]
    padded[-1, -1] = core[-1, -1]

    neighbors_used: dict[str, bool] = {}

    def _read_edge(
        nid: str, col_off: int, row_off: int, width: int, height: int
    ) -> np.ndarray | None:
        np_path = tile_paths.get(nid)
        if np_path is None or not np_path.is_file():
            return None
        with rasterio.open(np_path) as nds:
            arr = nds.read(1, window=Window(col_off, row_off, width, height)).astype(
                np.float32
            )
            if nds.nodata is not None and not np.isnan(nds.nodata):
                arr = np.where(arr == nds.nodata, np.nan, arr)
            return np.asarray(arr, dtype=np.float32)

    # North neighbor (lat+1): its bottom row (row h-1)
    n_id = _neighbor_tile_id(tile_id, 1, 0)
    n_arr = _read_edge(n_id, 0, h - 1, w, 1)
    if n_arr is not None:
        padded[0, 1:-1] = n_arr[0, :]
        neighbors_used["N"] = True
    else:
        neighbors_used["N"] = False

    # South neighbor (lat-1): its top row (row 0)
    s_id = _neighbor_tile_id(tile_id, -1, 0)
    s_arr = _read_edge(s_id, 0, 0, w, 1)
    if s_arr is not None:
        padded[-1, 1:-1] = s_arr[0, :]
        neighbors_used["S"] = True
    else:
        neighbors_used["S"] = False

    # West neighbor (lon-1): its rightmost col (col w-1)
    w_id = _neighbor_tile_id(tile_id, 0, -1)
    w_arr = _read_edge(w_id, w - 1, 0, 1, h)
    if w_arr is not None:
        padded[1:-1, 0] = w_arr[:, 0]
        neighbors_used["W"] = True
    else:
        neighbors_used["W"] = False

    # East neighbor (lon+1): its leftmost col (col 0)
    e_id = _neighbor_tile_id(tile_id, 0, 1)
    e_arr = _read_edge(e_id, 0, 0, 1, h)
    if e_arr is not None:
        padded[1:-1, -1] = e_arr[:, 0]
        neighbors_used["E"] = True
    else:
        neighbors_used["E"] = False

    meta = {
        "profile": profile,
        "bounds": bounds,
        "transform": transform,
        "height": h,
        "width": w,
        "lat_south": int(tile_id[1:3]),
    }
    return padded, meta, neighbors_used


def compute_tile_terrain_features(
    padded: np.ndarray,
    *,
    lat_center_deg: float,
) -> dict[str, Any]:
    """Compute slope, aspect, profile/plan curvature, TRI, and local hydro index in bounded memory.

    Uses Horn (1981) 3x3 for slope/aspect, Zevenbergen & Thorne (1987) for profile/plan
    curvature (flat surfaces -> NaN), Riley et al. (1999) TRI, and tile-local steepest-descent
    hydrological terrain index (local drainage proxy; NOT full watershed flow accumulation).
    """
    # Geodetic pixel spacing at tile center latitude (~30.87 m in y, 30.87*cos(lat) in x)
    dy = np.float32(111_132.92 / 3600.0)
    dx = np.float32((111_319.49 * math.cos(math.radians(lat_center_deg))) / 3600.0)

    z1 = padded[:-2, :-2]
    z2 = padded[:-2, 1:-1]
    z3 = padded[:-2, 2:]
    z4 = padded[1:-1, :-2]
    z5 = padded[1:-1, 1:-1]
    z6 = padded[1:-1, 2:]
    z7 = padded[2:, :-2]
    z8 = padded[2:, 1:-1]
    z9 = padded[2:, 2:]

    # Horn (1981) derivatives
    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * dx)
    dz_dy = ((z1 + 2.0 * z2 + z3) - (z7 + 2.0 * z8 + z9)) / (8.0 * dy)
    grad_sq = dz_dx * dz_dx + dz_dy * dz_dy
    slope_rad = np.arctan(np.sqrt(grad_sq))
    slope_deg = np.degrees(slope_rad).astype(np.float32)

    # Aspect (0..360 deg clockwise from North; flat slope < 1e-4 deg -> NaN)
    aspect_deg = np.degrees(np.arctan2(-dz_dx, dz_dy))
    aspect_deg = np.where(aspect_deg < 0.0, aspect_deg + 360.0, aspect_deg)
    aspect_deg = np.where(slope_deg < 1e-4, np.nan, aspect_deg).astype(np.float32)

    # Zevenbergen & Thorne (1987) curvature (1/m; flat surfaces -> NaN)
    d_xx = ((z4 + z6) / 2.0 - z5) / (dx * dx)
    d_yy = ((z2 + z8) / 2.0 - z5) / (dy * dy)
    d_xy = (-z1 + z3 + z7 - z9) / (4.0 * dx * dy)
    p_x = (z6 - z4) / (2.0 * dx)
    p_y = (z2 - z8) / (2.0 * dy)
    p_sq = p_x * p_x + p_y * p_y
    flat_mask = p_sq < 1e-10
    safe_p_sq = np.where(flat_mask, np.float32(1.0), p_sq)

    prof_curv = (
        -2.0
        * (d_xx * p_x * p_x + d_xy * p_x * p_y + d_yy * p_y * p_y)
        / (safe_p_sq * np.power(1.0 + safe_p_sq, 1.5))
    )
    plan_curv = (
        -2.0
        * (d_xx * p_y * p_y - d_xy * p_x * p_y + d_yy * p_x * p_x)
        / np.power(safe_p_sq, 1.5)
    )
    prof_curv = np.where(flat_mask, np.nan, prof_curv).astype(np.float32)
    plan_curv = np.where(flat_mask, np.nan, plan_curv).astype(np.float32)

    # Riley et al. (1999) Terrain Ruggedness Index (TRI, meters)
    tri_sq = (
        (z1 - z5) ** 2
        + (z2 - z5) ** 2
        + (z3 - z5) ** 2
        + (z4 - z5) ** 2
        + (z6 - z5) ** 2
        + (z7 - z5) ** 2
        + (z8 - z5) ** 2
        + (z9 - z5) ** 2
    )
    tri_m = np.sqrt(tri_sq).astype(np.float32)

    # Tile-local hydrological terrain features:
    # 1) Local drainage convergence (count of 8 neighbors higher than center, 0..8)
    # 2) Local Topographic Wetness Index proxy: ln((cell_area * (1 + higher_neighbors)) / (cell_width * max(tan(slope), 0.001)))
    higher_count = (
        (z1 > z5).astype(np.float32)
        + (z2 > z5).astype(np.float32)
        + (z3 > z5).astype(np.float32)
        + (z4 > z5).astype(np.float32)
        + (z6 > z5).astype(np.float32)
        + (z7 > z5).astype(np.float32)
        + (z8 > z5).astype(np.float32)
        + (z9 > z5).astype(np.float32)
    )
    is_local_pit = (higher_count == 8.0).astype(np.float32)
    cell_width = np.float32(math.sqrt(float(dx) * float(dy)))
    specific_area_proxy = cell_width * (1.0 + higher_count)
    tan_beta = np.maximum(np.tan(slope_rad), np.float32(0.001))
    twi_local = np.log(specific_area_proxy / tan_beta).astype(np.float32)

    def _stats(a: np.ndarray) -> dict[str, Any]:
        finite = a[np.isfinite(a)]
        if finite.size == 0:
            return {"valid_px": 0, "min": None, "p50": None, "mean": None, "max": None}
        return {
            "valid_px": int(finite.size),
            "min": round(float(np.min(finite)), 5),
            "p50": round(float(np.median(finite)), 5),
            "mean": round(float(np.mean(finite)), 5),
            "max": round(float(np.max(finite)), 5),
        }

    # Seam & boundary edge QA: compare border 1px ring mean slope vs interior mean slope
    edge_slope = np.concatenate(
        [slope_deg[0, :], slope_deg[-1, :], slope_deg[1:-1, 0], slope_deg[1:-1, -1]]
    )
    interior_slope = slope_deg[1:-1, 1:-1]
    edge_valid = edge_slope[np.isfinite(edge_slope)]
    int_valid = interior_slope[np.isfinite(interior_slope)]
    edge_nodata_count = int(np.sum(~np.isfinite(edge_slope)))

    # Elevation seam jump across N/S/E/W boundaries
    n_jump = float(np.nanmax(np.abs(padded[0, 1:-1] - z5[0, :])))
    s_jump = float(np.nanmax(np.abs(padded[-1, 1:-1] - z5[-1, :])))
    w_jump = float(np.nanmax(np.abs(padded[1:-1, 0] - z5[:, 0])))
    e_jump = float(np.nanmax(np.abs(padded[1:-1, -1] - z5[:, -1])))

    summary = {
        "dx_m": round(float(dx), 3),
        "dy_m": round(float(dy), 3),
        "elevation_m": _stats(z5),
        "slope_deg": _stats(slope_deg),
        "aspect_deg": _stats(aspect_deg),
        "profile_curvature_inv_m": _stats(prof_curv),
        "plan_curvature_inv_m": _stats(plan_curv),
        "tri_m": _stats(tri_m),
        "twi_local_proxy": _stats(twi_local),
        "local_pit_fraction_pct": round(100.0 * float(np.nanmean(is_local_pit)), 4),
        "seam_and_edge_qa": {
            "edge_nodata_pixels": edge_nodata_count,
            "edge_mean_slope_deg": round(float(np.mean(edge_valid)), 4)
            if edge_valid.size
            else None,
            "interior_mean_slope_deg": round(float(np.mean(int_valid)), 4)
            if int_valid.size
            else None,
            "max_elev_step_N_m": round(n_jump, 3),
            "max_elev_step_S_m": round(s_jump, 3),
            "max_elev_step_W_m": round(w_jump, 3),
            "max_elev_step_E_m": round(e_jump, 3),
        },
    }

    return {
        "summary": summary,
        "arrays": {
            "slope_deg": slope_deg,
            "aspect_deg": aspect_deg,
            "profile_curvature": prof_curv,
            "plan_curvature": plan_curv,
            "tri_m": tri_m,
            "twi_local": twi_local,
        },
    }


def run_shared_terrain_feature_pipeline(
    canonical_tiles: dict[str, dict[str, Any]],
    *,
    output_dir: Path = DEFAULT_SHARED_DEM_DIR / "derived_terrain",
    write_compact_cogs: bool = True,
    incremental: bool = False,
) -> dict[str, Any]:
    """Generate bounded-memory shared terrain features for verified national GLO-30 tiles.

    When incremental=True and an existing shared_terrain_registry.json is present, only
    newly added tiles and existing immediate N/S/E/W neighbor tiles whose halo edges changed
    are recomputed; unaffected tiles preserve their existing verified summaries and GeoTIFFs.
    """
    import rasterio

    output_dir.mkdir(parents=True, exist_ok=True)
    reg_path = output_dir.parent / "shared_terrain_registry.json"
    tile_paths = {tid: Path(info["abs_path"]) for tid, info in canonical_tiles.items()}

    tile_summaries: dict[str, Any] = {}
    new_tiles: set[str] = set()
    affected_neighbors: set[str] = set()

    if incremental and reg_path.is_file():
        prev_reg = json.loads(reg_path.read_text(encoding="utf-8"))
        prev_tiles: dict[str, Any] = prev_reg.get("tiles", {})
        for tid, summary in prev_tiles.items():
            if tid in tile_paths:
                tile_summaries[tid] = summary
        new_tiles = set(tile_paths.keys()) - set(tile_summaries.keys())
        for ntid in new_tiles:
            for dlat, dlon in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nbr = _neighbor_tile_id(ntid, dlat, dlon)
                if nbr in tile_summaries and nbr not in new_tiles:
                    affected_neighbors.add(nbr)
        tiles_to_compute = sorted(new_tiles | affected_neighbors)
    else:
        tiles_to_compute = sorted(tile_paths.keys())

    t0 = time.perf_counter()

    for tid in tiles_to_compute:
        padded, meta, neighbors_used = _load_tile_with_1px_halo(tid, tile_paths)
        lat_center = float(meta["lat_south"]) + 0.5
        res = compute_tile_terrain_features(padded, lat_center_deg=lat_center)
        summary = res["summary"]
        summary["neighbors_halo_used"] = neighbors_used

        cog_path = output_dir / f"AFET360_TERRAIN_GLO30_{tid}_6BAND.tif"
        if write_compact_cogs:
            arrs = res["arrays"]

            def _pack_i16(
                a: np.ndarray, scale: float, lo: float = -32000.0, hi: float = 32000.0
            ) -> np.ndarray:
                out = np.full(a.shape, -32768, dtype=np.int16)
                fin = np.isfinite(a)
                out[fin] = np.clip(np.round(a[fin] * scale), lo, hi).astype(np.int16)
                return out

            profile = meta["profile"].copy()
            profile.update(
                driver="GTiff",
                count=6,
                dtype="int16",
                nodata=-32768,
                tiled=True,
                blockxsize=512,
                blockysize=512,
                compress="DEFLATE",
                predictor=2,
            )
            with rasterio.open(cog_path, "w", **profile) as dst:
                dst.write(_pack_i16(arrs["slope_deg"], 100.0, 0.0, 9000.0), 1)
                dst.write(_pack_i16(arrs["aspect_deg"], 10.0, 0.0, 3600.0), 2)
                dst.write(_pack_i16(arrs["profile_curvature"], 100000.0), 3)
                dst.write(_pack_i16(arrs["plan_curvature"], 100000.0), 4)
                dst.write(_pack_i16(arrs["tri_m"], 10.0, 0.0, 32000.0), 5)
                dst.write(_pack_i16(arrs["twi_local"], 100.0), 6)
                dst.set_band_description(1, "slope_deg_x100")
                dst.set_band_description(2, "aspect_deg_x10")
                dst.set_band_description(3, "profile_curvature_inv_m_x1e5")
                dst.set_band_description(4, "plan_curvature_inv_m_x1e5")
                dst.set_band_description(5, "tri_m_x10")
                dst.set_band_description(6, "twi_local_proxy_x100")
                dst.update_tags(
                    AFET360_PHASE="MODEL-01R-FINAL" if incremental else "MODEL-01R",
                    SOURCE_DEM="Copernicus DEM GLO-30 Public (DSM, EGM2008 / EPSG:3855)",
                    BARE_EARTH_DTM="false",
                    HYDRO_METHOD="TILE_LOCAL_HYDRO_PROXY_NOT_WATERSHED_FLOW_ACCUM",
                )
            sz = cog_path.stat().st_size
            summary["derived_stack_file"] = str(
                cog_path.relative_to(REPO_ROOT)
            ).replace("\\", "/")
            summary["derived_stack_bytes"] = sz
            summary["derived_stack_sha256"] = compute_sha256_streaming(cog_path)

        tile_summaries[tid] = summary
        del padded, res
        gc.collect()

    elapsed_s = round(time.perf_counter() - t0, 2)
    peak_rss_mib = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)

    written_cogs_count = sum(
        1 for s in tile_summaries.values() if s.get("derived_stack_file")
    )
    written_cogs_bytes = sum(
        int(s.get("derived_stack_bytes", 0)) for s in tile_summaries.values()
    )
    halo_connected_edges = sum(
        sum(1 for v in s.get("neighbors_halo_used", {}).values() if v)
        for s in tile_summaries.values()
    )
    total_edges = len(tile_summaries) * 4

    registry = {
        "schema_version": "afet360.shared_terrain_registry.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "incremental_mode": incremental,
        "new_tiles_computed": sorted(new_tiles),
        "affected_neighbor_tiles_recomputed": sorted(affected_neighbors),
        "tiles_computed_this_run": len(tiles_to_compute),
        "tiles_processed": len(tile_summaries),
        "derived_stacks_written": written_cogs_count,
        "derived_stacks_total_bytes": written_cogs_bytes,
        "derived_stacks_total_mib": round(written_cogs_bytes / (1024 * 1024), 2),
        "halo_connected_edges": halo_connected_edges,
        "total_tile_edges": total_edges,
        "elapsed_seconds": elapsed_s,
        "os_peak_rss_mib": peak_rss_mib,
        "scientific_caveats": {
            "surface_model": "DSM (Digital Surface Model, TanDEM-X 2011-2015) — NOT bare-earth DTM",
            "vertical_datum": "EGM2008 (EPSG:3855)",
            "hydro_feature_scope": "TILE_LOCAL_HYDRO_PROXY (local convergence + local TWI proxy; full catchment flow accumulation / HAND requires hydrologically conditioned multi-tile watershed mosaics)",
            "dem_alone_sufficient_for_national_model": False,
            "dem_alone_sufficient_for_tsunami_inundation": False,
            "stored_in_git_or_bytea": False,
        },
        "hazard_consumers": [
            "wildfire",
            "landslide",
            "flood",
            "avalanche",
            "meteorology",
            "drought",
            "earthquake",
            "tsunami_coastal_topography",
        ],
        "tiles": tile_summaries,
    }
    reg_path = output_dir.parent / "shared_terrain_registry.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    return registry


def build_eight_hazard_readiness_matrix(
    *,
    era5_completed_packages: int,
    era5_total_packages: int,
    dem_verified_tiles: int,
    dem_total_tiles: int,
    dem_full_provinces: int,
) -> list[dict[str, Any]]:
    """Updated MODEL-01R product-level scientific readiness matrix across all 8 hazards."""
    era5_complete = era5_completed_packages >= era5_total_packages
    dem_complete = dem_verified_tiles >= dem_total_tiles

    return [
        # 1. Earthquake
        {
            "hazard": "Deprem",
            "product_id": "EQ-P1",
            "product_name": "Katalog Tamlığı (Mc) ve Gutenberg-Richter b-değeri",
            "model_type": "STATISTICAL_BASELINE",
            "real_data_coverage": f"103.832 kanonik olay (AFAD/USGS), 81/81 il, ulusal DEM {dem_verified_tiles}/{dem_total_tiles}",
            "label_adequacy": "ADEQUATE_CATALOG_OBSERVATIONS",
            "spatiotemporal_adequacy": "Ulusal, çok on yıllık katalog (zamansal tamlık kırılmaları dikkate alınır)",
            "candidate_methods": "MaxC / MBS / Tinti-Mulargia MLE + bootstrap GA",
            "ready_for_training": True,
            "scope": "NATIONAL_RESEARCH_BASELINE",
            "missing_data_and_cost": "0 B ek transfer (mevcut 103.832 olay hazır)",
            "validation_and_calibration": "Zaman penceresi duyarlılığı, KS/Lilliefors uyum testi",
            "operational_limitations": "Kısa vadeli deprem tahmini değildir; istatistiksel katalog karakterizasyonudur.",
        },
        {
            "hazard": "Deprem",
            "product_id": "EQ-P2",
            "product_name": "Artçı Deprem Olasılık & Sönümleme (Omori-Utsu / Zamansal ETAS)",
            "model_type": "STATISTICAL_BASELINE",
            "real_data_coverage": "15 anaşok-artçı dizisi (6.656 üye olay)",
            "label_adequacy": "PILOT_SEQUENCE_ADEQUATE",
            "spatiotemporal_adequacy": "15 tarihsel dizi, sabit-başlangıçlı ileriye dönük pencereler",
            "candidate_methods": "Homojen Poisson → Omori-Utsu → Zamansal ETAS (MLE)",
            "ready_for_training": True,
            "scope": "PILOT_15_SEQUENCES",
            "missing_data_and_cost": "0 B ek transfer (genişletme için ek katalog ~5 MiB)",
            "validation_and_calibration": "N-test / S-test / bilgi kazancı (IGPE), olasılıksal kalibrasyon",
            "operational_limitations": "Anaşok tahmini yapmaz; yalnızca anaşok sonrası artçı hızı araştırma modelidir.",
        },
        {
            "hazard": "Deprem",
            "product_id": "EQ-P5/P6",
            "product_name": "Kesin Zaman / Konum / Büyüklük Deprem Tahmini",
            "model_type": "SCIENTIFICALLY_UNSUPPORTED",
            "real_data_coverage": "N/A",
            "label_adequacy": "SCIENTIFICALLY_UNSUPPORTED",
            "spatiotemporal_adequacy": "Bilimsel olarak desteklenmez",
            "candidate_methods": "YASAKLI — Geliştirilmeyecek",
            "ready_for_training": False,
            "scope": "EXCLUDED_BY_SCIENTIFIC_BOUNDARY",
            "missing_data_and_cost": "N/A (bilimsel sınır)",
            "validation_and_calibration": "N/A",
            "operational_limitations": "Kesin zaman, konum ve büyüklükte deprem tahmini bilimsel olarak mümkün/desteklenir değildir.",
        },
        # 2. Flood
        {
            "hazard": "Sel ve Taşkın",
            "product_id": "FL-P1",
            "product_name": "Ulusal Topografik & Havza Sel Duyarlılık İndeksi",
            "model_type": "STATISTICAL_BASELINE",
            "real_data_coverage": f"Copernicus DEM GLO-30 {dem_verified_tiles}/{dem_total_tiles} ({dem_full_provinces}/81 il tam) + 115/239 HydroBASINS",
            "label_adequacy": "INSUFFICIENT_NATIONAL_FLOOD_FOOTPRINTS (241 kayıt, 61 DFO reddedildi)",
            "spatiotemporal_adequacy": "Ulusal statik topografya tamamlandı; tarihsel taşkın poligonları yetersiz",
            "candidate_methods": "Fiziksel/kural tabanlı TWI/eğim/havza duyarlılık (denetimli ML için etiket eksik)",
            "ready_for_training": False,
            "scope": "NATIONAL_TERRAIN_READY_LABELS_MISSING"
            if dem_complete
            else "PARTIAL",
            "missing_data_and_cost": "CEMS EMSR taşkın poligonları (~50-200 MiB) + DSİ akım/debi (lisans onayı)",
            "validation_and_calibration": "Mekânsal havza blok CV + gerçek taşkın poligonu IoU/PR-AUC",
            "operational_limitations": "DSM çıplak zemin DTM değildir; 2B hidrodinamik su derinliği tahmini yapmaz.",
        },
        {
            "hazard": "Sel ve Taşkın",
            "product_id": "FL-P2/P3",
            "product_name": "Dinamik Taşkın Tahmini & 2B Kent Seli Hidrodinamiği",
            "model_type": "PHYSICAL_MODEL",
            "real_data_coverage": f"ERA5 günlük {era5_completed_packages}/{era5_total_packages}; DSİ akım 0; kent DTM 0",
            "label_adequacy": "BLOCKED_PHYSICAL_AND_LICENSE_INPUTS",
            "spatiotemporal_adequacy": "Saatlik/alt-günlük yağış, nehir kesit/batimetri ve DSİ debisi eksik",
            "candidate_methods": "Hidrolojik-hidrodinamik fiziksel model (HEC-RAS/LISFLOOD) — giriş eksik",
            "ready_for_training": False,
            "scope": "BLOCKED",
            "missing_data_and_cost": "DSİ hidrometri (lisans), GloFAS v4 (EWDS onayı), yüksek çözünürlüklü kent DTM (LiDAR)",
            "validation_and_calibration": "Nash-Sutcliffe (NSE), KGE, taşkın izi CSI",
            "operational_limitations": "Operasyonel taşkın uyarısı (AFAD/MGM/DSİ) yerine geçmez.",
        },
        # 3. Landslide
        {
            "hazard": "Heyelan",
            "product_id": "LS-P1",
            "product_name": "Rize Pilot Statik Heyelan Duyarlılığı (PU-Learning)",
            "model_type": "MACHINE_LEARNING",
            "real_data_coverage": "2.332,77 km² Rize yamaç birimleri + 1.211 Zenodo poligonu + GLO-30 DEM + arazi türevleri",
            "label_adequacy": "PILOT_POSITIVE_UNLABELED_ONLY (negative_label_count=0)",
            "spatiotemporal_adequacy": "Yalnızca Rize pilotu; statik envanter",
            "candidate_methods": "Slope-only → Frequency Ratio → PU Logistic Regression → Random Forest (5-katlı 5 km blok CV)",
            "ready_for_training": True,
            "scope": "PILOT_RIZE_ONLY",
            "missing_data_and_cost": "0 B ek transfer (Rize pilotu hazır)",
            "validation_and_calibration": "5-katlı mekânsal blok CV, PU-uyumlu recall/enrichment, olasılık kalibrasyonu",
            "operational_limitations": "Ulusal genelleme yapılamaz; gerçek negatif etiket yoktur.",
        },
        {
            "hazard": "Heyelan",
            "product_id": "LS-P2/P3",
            "product_name": "Ulusal Heyelan Duyarlılığı & Yağış Tetiklemeli Dinamik Heyelan",
            "model_type": "MACHINE_LEARNING",
            "real_data_coverage": f"Ulusal DEM {dem_verified_tiles}/{dem_total_tiles} ({dem_full_provinces}/81 il tam); ulusal envanter & saatlik I-D yağış eksik",
            "label_adequacy": "NATIONAL_LABELS_MISSING (AFAD/MTA ulusal heyelan envanteri lisans/erişim bekliyor)",
            "spatiotemporal_adequacy": "Ulusal topografya hazır; 80 ilde doğrulanmış olay etiketi yok",
            "candidate_methods": "Ulusal PU/ML + ampirik I-D yağış eşiği (etiket sonrası)",
            "ready_for_training": False,
            "scope": "NATIONAL_TERRAIN_READY_LABELS_MISSING"
            if dem_complete
            else "BLOCKED",
            "missing_data_and_cost": "MTA/AFAD ulusal heyelan envanteri (lisans), ulusal litoloji/toprak, saatlik yağış",
            "validation_and_calibration": "İl-dışı (leave-province-out) mekânsal CV + zamansal test",
            "operational_limitations": "DEM tek başına ulusal heyelan modeli için yeterli değildir.",
        },
        # 4. Meteorology
        {
            "hazard": "Meteoroloji",
            "product_id": "MET-P1",
            "product_name": "Ulusal Günlük Klimatoloji & ETCCDI Aşırılık İndeksleri (1991–2025)",
            "model_type": "STATISTICAL_BASELINE",
            "real_data_coverage": f"ERA5 günlük {era5_completed_packages}/{era5_total_packages} paket + 59 GHCN istasyonu + 81 il DEM",
            "label_adequacy": "OBSERVATION_AND_REANALYSIS_DRIVEN",
            "spatiotemporal_adequacy": "105/105 paket tamamlandığında 1991–2020 ref / 2021–2025 eval tam"
            if era5_complete
            else f"KISMİ ({era5_completed_packages}/{era5_total_packages} paket tamamlandı; 105/105 gerekli)",
            "candidate_methods": "WMO/ETCCDI kantil, Zhang (2005) bootstrap, GEV/GPD uç değer analizi",
            "ready_for_training": era5_complete,
            "scope": "NATIONAL_81_PROVINCES"
            if era5_complete
            else "PENDING_ERA5_COMPLETION",
            "missing_data_and_cost": "0 B ek bütçe (mevcut 1,25 GiB MET-3 bütçesi içinde devam eder)",
            "validation_and_calibration": "1991–2020 fit / 2021–2025 bağımsız değerlendirme, istasyon-grid sapma QA",
            "operational_limitations": "Reanaliz klimatolojisidir; operasyonel hava tahmini veya MGM uyarısı değildir.",
        },
        {
            "hazard": "Meteoroloji",
            "product_id": "MET-P2",
            "product_name": "NWP Ensemble Post-Processing & Kalibrasyon (GFS/GEFS)",
            "model_type": "FORECAST_POSTPROCESSING",
            "real_data_coverage": "Pilot 16 gün GFS + 8 gün GEFS (31 üye); 71 il NOAA ISD arşivi henüz eksik",
            "label_adequacy": "PILOT_INSUFFICIENT_SAMPLE_SIZE",
            "spatiotemporal_adequacy": "Çok mevsimli / çok yıllı reforecast & istasyon eşleşmesi eksik",
            "candidate_methods": "EMOS / NGR (Gneiting et al. 2005), quantile mapping",
            "ready_for_training": False,
            "scope": "DATA_COMPLETION_REQUIRED",
            "missing_data_and_cost": "Çok yıllı NOAA ISD + çok mevsimli GEFS/ECMWF (ayrı kullanıcı onayı gerekir; GFS yeni = 0 B)",
            "validation_and_calibration": "CRPS, Spread-Skill, PIT histogram, strict-as-of doğrulama",
            "operational_limitations": "forecast_active=false; kalibrasyon tamamlanmadan tahmin üretilmez.",
        },
        # 5. Drought
        {
            "hazard": "Kuraklık",
            "product_id": "DR-P1",
            "product_name": "Ulusal İstatistiksel Kuraklık İndeksi Öngörüsü (SPI/SPEI/SSMI/SRI)",
            "model_type": "STATISTICAL_BASELINE",
            "real_data_coverage": "8.258 kara hücresi, 444 ay (1989–2025), 81/81 il & 115 HydroBASINS havza (ERA5-Land V2/V3)",
            "label_adequacy": "ADEQUATE_REANALYSIS_INDEX_SERIES",
            "spatiotemporal_adequacy": "Ulusal 37 yıllık kesintisiz aylık seri (1991–2015 train / 2016–2020 val / 2021–2025 test)",
            "candidate_methods": "Persistence → Seasonal Climatology → AR/ARIMA → Kontrollü hafif ML (embargo max(L, k-1))",
            "ready_for_training": True,
            "scope": "NATIONAL_81_PROVINCES_115_BASINS",
            "missing_data_and_cost": "0 B ek transfer (MODEL-02 öncelik #1 hazır)",
            "validation_and_calibration": "Genişleyen pencere kronolojik CV, RMSE/MAE/CRPSS, Brier/ROC sınıf eşikleri",
            "operational_limitations": "Reanaliz tabanlı araştırma öngörüsüdür; resmî kuraklık ilanı değildir.",
        },
        {
            "hazard": "Kuraklık",
            "product_id": "DR-P2/P3",
            "product_name": "Mevsimsel Dinamik Kuraklık (SEAS5) & Pentad Ani Kuraklık (Flash Drought)",
            "model_type": "FORECAST_AND_EVENT_DETECTION",
            "real_data_coverage": f"SEAS5 0 B; günlük ERA5 {era5_completed_packages}/{era5_total_packages}; TÜİK/DSİ tarım-akım kısmi",
            "label_adequacy": "DATA_COMPLETION_REQUIRED",
            "spatiotemporal_adequacy": "SEAS5 hindcast ve tam 35 yıllık günlük pentad serisi eksik",
            "candidate_methods": "Ford & Labosier (2017) pentad + SEAS5 kalibre topluluk",
            "ready_for_training": False,
            "scope": "PENDING_DATA_COMPLETION",
            "missing_data_and_cost": "C3S SEAS5/5.1 hindcast + 105/105 günlük ERA5 + DSİ akım (ayrı onay)",
            "validation_and_calibration": "CRPSS, güvenilirlik diyagramı, ani kuraklık olay hit/FAR",
            "operational_limitations": "forecast_active=false; resmi tarımsal kuraklık beyanı değildir.",
        },
        # 6. Avalanche
        {
            "hazard": "Çığ",
            "product_id": "AV-P1",
            "product_name": "Topografik Potansiyel Çığ Başlangıç Alanı (PRA) Duyarlılığı",
            "model_type": "PHYSICAL_RULE_BASED",
            "real_data_coverage": f"6 dağlık pilot (643 PRA poligonu) + ulusal DEM {dem_verified_tiles}/{dem_total_tiles} ({dem_full_provinces}/81 il tam)",
            "label_adequacy": "RULE_BASED_UNVALIDATED_EMPIRICALLY (0/11 eğitilebilir olay)",
            "spatiotemporal_adequacy": "Ulusal topografya tamamlandı; kar örtüsü/stabilite gözlemleri yalnız 6 pilotta",
            "candidate_methods": "Bühler et al. (2018) fuzzy PRA + parametre duyarlılık analizi",
            "ready_for_training": True,
            "scope": "PILOT_SENSITIVITY_READY_NATIONAL_TERRAIN_READY",
            "missing_data_and_cost": "0 B (pilot PRA hazır; ulusal genişletme için kar/orman katmanı gerekir)",
            "validation_and_calibration": "Parametre duyarlılık analizi; empirik doğrulama için gerçek çığ ayak izleri şart",
            "operational_limitations": "PRA statik adaydır; olay olasılığı veya resmî çığ uyarısı değildir.",
        },
        {
            "hazard": "Çığ",
            "product_id": "AV-P2/P3",
            "product_name": "Denetimli Çığ ML & Dinamik Kar Paketi / Akma (Runout) Modeli",
            "model_type": "MACHINE_LEARNING_AND_PHYSICAL",
            "real_data_coverage": "11 tarihsel olay (0/11 pozitif eğitim adayı), 0 negatif etiket, 0 kar profili",
            "label_adequacy": "LABEL_INSUFFICIENT",
            "spatiotemporal_adequacy": "Gözlemlenmiş çığ ayak izi ve kar paketi zayıf katman ölçümü yok",
            "candidate_methods": "Engelli — Gözlem envanteri olmadan ML eğitilmez",
            "ready_for_training": False,
            "scope": "BLOCKED_LABELS",
            "missing_data_and_cost": "AFAD TABB / MGM çığ envanteri & kar profili (lisans/izin gerekir)",
            "validation_and_calibration": "Gözlemlenmiş çığ ayak izi ile ROC/PR + alfa-beta kalibrasyonu",
            "operational_limitations": "official_avalanche_warning=false.",
        },
        # 7. Tsunami
        {
            "hazard": "Tsunami",
            "product_id": "TS-P1/P2",
            "product_name": "Analitik Fay Kaynağı (Okada) & 2B LSWE Açık Deniz Yayılımı",
            "model_type": "PHYSICAL_MODEL",
            "real_data_coverage": "90 USGS M>=6 + 2017/2020 MT + GEBCO 15s + EMODnet 4 havza + 131 IOC/PSMSL istasyon + 28/28 kıyı ili DEM",
            "label_adequacy": "PHYSICAL_VALIDATION_EVENTS_2017_2020",
            "spatiotemporal_adequacy": "Açık deniz yayılım ve varış süresi için yeterli; boğaz/liman yakın kıyı yetersiz",
            "candidate_methods": "Okada (1985) + Tanioka-Satake + Kajiura + 2B lineer sığ su denklemleri (LSWE)",
            "ready_for_training": True,
            "scope": "OFFSHORE_PHYSICAL_PILOT_READY",
            "missing_data_and_cost": "0 B ek transfer (2017 Bodrum-Kos & 2020 Samos-İzmir doğrulaması hazır)",
            "validation_and_calibration": "Mareograf varış süresi & ilk dalga polaritesi doğrulaması",
            "operational_limitations": "Açık deniz fiziksel araştırma simülasyonudur; resmi tsunami uyarısı değildir.",
        },
        {
            "hazard": "Tsunami",
            "product_id": "TS-P3",
            "product_name": "Kıyı Su Basması (Inundation) & Tahliye Modellemesi",
            "model_type": "PHYSICAL_MODEL",
            "real_data_coverage": f"Kıyı GLO-30 DSM mevcut ({dem_verified_tiles}/{dem_total_tiles}); kıyı DTM, yakın kıyı batimetri ve dikey datum dönüşümü YOK",
            "label_adequacy": "PHYSICAL_INPUTS_INSUFFICIENT",
            "spatiotemporal_adequacy": "30 m DSM ve sabit offset olmayan dikey datum su basması için yetersiz",
            "candidate_methods": "Nonlineer GeoClaw/COMCOT — fiziksel girdi engelli",
            "ready_for_training": False,
            "scope": "BLOCKED_PHYSICAL_INPUTS",
            "missing_data_and_cost": "Yüksek çözünürlüklü topo-batimetri (<5 m DTM + kıyı batimetrisi) & dikey datum dönüşüm gridi",
            "validation_and_calibration": "Tarihsel run-up (298 TR noktası) ile su derinliği/run-up doğrulaması",
            "operational_limitations": "DEM edinimi tek başına tsunami su basması doğrulaması SAĞLAMAZ.",
        },
        # 8. Wildfire
        {
            "hazard": "Orman Yangını",
            "product_id": "WF-P1",
            "product_name": "Muğla Pilot Günlük Yangın Tutuşma / Aktivite Araştırma Modeli",
            "model_type": "MACHINE_LEARNING",
            "real_data_coverage": "WF-DATASET-R3 (Kullanıcı Kaggle kanıtı: 8.189/8.189 VIIRS çifti, 36/36 partisyon, 227.168 örnek, 595 pozitif / 156.835 negatif / 69.738 hariç, 439 olay grubu, 0 sızıntı) + Muğla DEM",
            "label_adequacy": "PILOT_SEVERE_CLASS_IMBALANCE_REVIEW_REQUIRED (0.378% pozitif)",
            "spatiotemporal_adequacy": "Muğla pilotu tam mekânsal kapsam (spatial_coverage_complete=true); Train 123.372 / Val 40.986 / Test 40.986 / Spatial Holdout 21.824",
            "candidate_methods": "Baseline Logistic Regression / Random Forest / güvenli sürümlü GBDT (LightGBM güvenlik kapısı korunur)",
            "ready_for_training": False,
            "scope": "PILOT_MUGLA_REVIEW_REQUIRED_WITH_LIMITATIONS",
            "missing_data_and_cost": "Drive artifact bağımsız SHA-256 doğrulaması (0 B VIIRS yeniden indirme); eksik VCI/VHI & çok yıllı NWP",
            "validation_and_calibration": "Event-group + spatial holdout PR-AUC, Brier, reliability calibration, karar eşiği duyarlılığı",
            "operational_limitations": "Drive dosyaları bu fazda bağımsız doğrulanmamıştır; Muğla pilot sınırındadır; VCI/VHI ve çok yıllı NWP eksiktir; LightGBM güvenlik engeli kaldırılmaz.",
        },
        {
            "hazard": "Orman Yangını",
            "product_id": "WF-P2/P3",
            "product_name": "Ulusal 81 İl Yangın Tahmini & Yangın Yayılım Simülasyonu",
            "model_type": "FORECAST_AND_PHYSICAL",
            "real_data_coverage": f"Ulusal DEM {dem_verified_tiles}/{dem_total_tiles} hazır; ulusal VIIRS etiketleme, yakıt haritası (OGM) ve çok yıllı NWP yok",
            "label_adequacy": "NATIONAL_LABELS_AND_FUEL_MISSING",
            "spatiotemporal_adequacy": "Muğla dışı 80 ilde doğrulanmış VIIRS+hava eğitim tablosu yok",
            "candidate_methods": "Ulusal ML + fiziksel yayılım (Rothermel/FARSITE) — girdi eksik",
            "ready_for_training": False,
            "scope": "NOT_READY_NATIONAL",
            "missing_data_and_cost": "Ulusal VIIRS işleme, OGM yakıt/orman envanteri (lisans), çok yıllı NWP/VCI/VHI",
            "validation_and_calibration": "Bölge-dışı mekânsal holdout + çok yıllı zamansal test",
            "operational_limitations": "forecast_active=false; resmi OGM/AFAD yangın uyarısı değildir.",
        },
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="model01r_national_completion",
        description="AFET360 MODEL-01R National Shared Data Completion CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "verify-dem", help="Verify all existing DEM tiles with SHA-256 & QA (0 B)"
    )
    p_acq = sub.add_parser(
        "acquire-dem",
        help="Acquire missing GLO-30 DEM tiles via DEM-BATCH-1..4 (budget-capped)",
    )
    p_acq.add_argument("--approve-real-acquisition", action="store_true")
    p_acq.add_argument(
        "--max-additional-gib",
        type=float,
        default=None,
        help="User-approved additional transfer cap in GiB on top of existing ledger",
    )
    p_feat = sub.add_parser(
        "terrain-features",
        help="Compute bounded-memory shared terrain features for verified DEM tiles",
    )
    p_feat.add_argument("--no-write-cogs", action="store_true")
    p_feat.add_argument("--incremental", action="store_true")
    p_summary = sub.add_parser(
        "full-audit",
        help="Run complete read-only MODEL-01R verification & export summary JSON",
    )
    p_summary.add_argument("--output", type=Path, default=None)

    args = parser.parse_args(argv)

    if args.command == "verify-dem":
        inv = verify_existing_dem_inventory()
        out = {
            k: v
            for k, v in inv.items()
            if k
            not in {"canonical_tiles", "tile_to_provinces", "province_required_tiles"}
        }
        out["disk_guard"] = check_disk_guard()
        out["os_peak_rss_mib"] = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.command == "acquire-dem":
        inv = verify_existing_dem_inventory()
        add_bytes = (
            int(args.max_additional_gib * 1024 * 1024 * 1024)
            if args.max_additional_gib is not None
            else None
        )
        res = acquire_missing_glo30_tiles(
            inv["missing_tiles"],
            approve_real_acquisition=args.approve_real_acquisition,
            max_additional_bytes=add_bytes,
        )
        # Re-verify after acquisition
        post_inv = verify_existing_dem_inventory()
        out = {
            "pre_existing_tiles": inv["existing_verified_unique_tiles_count"],
            "pre_missing_tiles": inv["missing_tiles_count"],
            "acquisition": {k: v for k, v in res.items() if k != "ledger"},
            "post_verified_tiles": post_inv["existing_verified_unique_tiles_count"],
            "post_missing_tiles": post_inv["missing_tiles_count"],
            "post_province_coverage": {
                k: v
                for k, v in post_inv["province_coverage"].items()
                if k != "per_province"
            },
            "disk_guard": check_disk_guard(),
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.command == "terrain-features":
        inv = verify_existing_dem_inventory()
        reg = run_shared_terrain_feature_pipeline(
            inv["canonical_tiles"],
            write_compact_cogs=not args.no_write_cogs,
            incremental=args.incremental,
        )
        out = {k: v for k, v in reg.items() if k != "tiles"}
        out["disk_guard"] = check_disk_guard()
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.command == "full-audit":
        inv = verify_existing_dem_inventory()
        out = {
            "immutable_status": IMMUTABLE_MODEL01R_STATUS,
            "dem_summary": {
                "required_tiles": inv["required_turkiye_tiles_count"],
                "verified_unique_tiles": inv["existing_verified_unique_tiles_count"],
                "missing_tiles_count": inv["missing_tiles_count"],
                "duplicate_tile_ids_count": inv["duplicate_tile_ids_count"],
                "duplicate_extra_bytes": inv["duplicate_extra_bytes"],
                "existing_derived_rasters_count": inv["existing_derived_rasters_count"],
                "existing_derived_rasters_bytes": inv["existing_derived_rasters_bytes"],
                "province_coverage": {
                    k: v
                    for k, v in inv["province_coverage"].items()
                    if k != "per_province"
                },
            },
            "wildfire_r3_evidence": WF_DATASET_R3_USER_EVIDENCE,
            "disk_guard": check_disk_guard(),
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
        }
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
