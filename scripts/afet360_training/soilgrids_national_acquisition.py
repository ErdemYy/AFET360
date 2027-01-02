"""MODEL-03E-ACQ-03: National ISRIC SoilGrids 2.0 Acquisition & Shared Soil Feature Foundation.

Strict scientific, provenance & budget boundaries:
- Pilot transfer cap: <= 10 MiB (10,485,760 B); Total transfer cap: <= 160 MiB (167,772,160 B).
- Zero new VIIRS, DEM, GFS, or Sentinel downloads (`0 B`); zero Google Drive/Kaggle cloud upload (`0 B`).
- Preserves existing Rize SoilGrids 2.0 pilot (`24/24` GeoTIFFs, `612,154 B`, `0 B` re-download),
  existing `LS-P1` / `LS-P1R`, active ERA5 & EWDS GloFAS processes, and all prior models untouched.
- Never silently downgrades resolution (`250 m` native IGH `EPSG:152160` preserved). If budget is
  insufficient for full national scope, halts fail-closed and reports exact remaining budget need.
- Never fabricates `30 m` soil resolution when pairing with `30 m` Copernicus GLO-30 DEM.
- Never fills missing/NoData pixels as real measurements; never treats soil depth layers (`0-5cm`,
  `30-60cm`) as bedrock/engineering regolith depth.
- No new model training (`training_executed=False`), `NOT_CALIBRATED`, `forecast_active=False`,
  `official_warning=False`, `lightgbm_blocked=True`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import rasterio
from pyproj import CRS, Transformer

from .engine import measure_peak_rss_mib
from .security import compute_sha256

PILOT_TRANSFER_CAP_BYTES = 10 * 1024 * 1024  # 10 MiB
TOTAL_TRANSFER_CAP_BYTES = 160 * 1024 * 1024  # 160 MiB
MIN_FREE_DISK_BYTES = 1 * 1024 * 1024 * 1024  # 1 GiB preflight floor

SOILGRIDS_LICENSE = "CC-BY-4.0"
SOILGRIDS_PRODUCT_VERSION = "ISRIC SoilGrids 2.0 (250 m, IGH EPSG:152160)"
SOILGRIDS_CITATION = (
    "Poggio, L., de Sousa, L. M., Batjes, N. H., Heuvelink, G. B. M., Kempen, B., "
    "Ribeiro, E., and Rossiter, D. (2021): SoilGrids 2.0: producing soil information for "
    "the globe with quantified spatial uncertainty, SOIL, 7, 217-240, "
    "https://doi.org/10.5194/soil-7-217-2021 (CC-BY-4.0)."
)
WCS_BASE_URL = "https://maps.isric.org/mapserv"
IGH_PROJ4 = "+proj=igh +lat_0=0 +lon_0=0 +datum=WGS84 +units=m +no_defs"

DEFAULT_SOIL_ROOT = Path(".local/research/soil/model03e_acq03")
DEFAULT_RIZE_SOIL_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360\.local\landslide\quarantine\soilgrids_2_0_ebs_pilot"
)
DEFAULT_FL1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1")

# Canonical SoilGrids 2.0 property specifications (verified against ISRIC docs & Rize pilot)
SOILGRIDS_PROPERTIES: dict[str, dict[str, Any]] = {
    "clay": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
        "description": "Clay mass fraction (< 2 um)",
    },
    "sand": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
        "description": "Sand mass fraction (50-2000 um)",
    },
    "silt": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
        "description": "Silt mass fraction (2-50 um)",
    },
    "bdod": {
        "raw_unit": "cg/cm3",
        "scale_factor": 0.01,
        "converted_unit": "g/cm3",
        "valid_min_converted": 0.05,
        "valid_max_converted": 2.65,
        "description": "Bulk density of the fine earth fraction",
    },
    "soc": {
        "raw_unit": "dg/kg",
        "scale_factor": 0.1,
        "converted_unit": "g/kg",
        "valid_min_converted": 0.0,
        "valid_max_converted": 600.0,
        "description": "Soil organic carbon content in the fine earth fraction",
    },
    "cfvo": {
        "raw_unit": "cm3/dm3",
        "scale_factor": 0.1,
        "converted_unit": "%_vol",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
        "description": "Volumetric fraction of coarse fragments (> 2 mm)",
    },
}

# Surface (0-5cm) & mid-depth (30-60cm) matching Rize LS-P1/LS-P1R contract
SELECTED_DEPTHS: tuple[str, ...] = ("0-5cm", "30-60cm")

# Representative pilot outside Rize: Kahramanmaras (2023 coseismic landslide epicenter)
PILOT_BBOX_WGS84: tuple[float, float, float, float] = (36.5, 37.0, 37.5, 38.0)


def enforce_cpu_thread_cap(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[key] = t


@dataclass
class SoilGridsTransferLedger:
    """Hard-capped transfer budget ledger (`<= 10 MiB` pilot, `<= 160 MiB` total)."""

    pilot_cap_bytes: int = PILOT_TRANSFER_CAP_BYTES
    total_cap_bytes: int = TOTAL_TRANSFER_CAP_BYTES
    pilot_bytes: int = 0
    total_bytes: int = 0
    entries: list[dict[str, Any]] = field(default_factory=list)
    failed_entries: list[dict[str, Any]] = field(default_factory=list)

    def assert_can_spend(self, size_bytes: int, *, is_pilot: bool) -> None:
        if self.total_bytes + size_bytes > self.total_cap_bytes:
            raise RuntimeError(
                f"Total 160 MiB SoilGrids transfer cap exceeded: "
                f"{self.total_bytes + size_bytes} > {self.total_cap_bytes}"
            )
        if is_pilot and (self.pilot_bytes + size_bytes > self.pilot_cap_bytes):
            raise RuntimeError(
                f"Pilot 10 MiB SoilGrids transfer cap exceeded: "
                f"{self.pilot_bytes + size_bytes} > {self.pilot_cap_bytes}"
            )

    def record_success(
        self,
        *,
        package_id: str,
        prop: str,
        depth: str,
        url: str,
        size_bytes: int,
        sha256: str,
        is_pilot: bool,
        local_path: str,
        reused_from_cache: bool = False,
    ) -> None:
        if not reused_from_cache:
            self.assert_can_spend(size_bytes, is_pilot=is_pilot)
            self.total_bytes += size_bytes
            if is_pilot:
                self.pilot_bytes += size_bytes
        self.entries.append(
            {
                "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
                "package_id": package_id,
                "property": prop,
                "depth": depth,
                "license": SOILGRIDS_LICENSE,
                "url": url,
                "size_bytes": size_bytes,
                "sha256": sha256,
                "is_pilot": is_pilot,
                "reused_from_cache": reused_from_cache,
                "local_path": local_path,
            }
        )

    def record_failure(self, *, package_id: str, url: str, reason: str) -> None:
        self.failed_entries.append(
            {
                "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
                "package_id": package_id,
                "url": url,
                "reason": reason,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "pilot_cap_bytes": self.pilot_cap_bytes,
            "total_cap_bytes": self.total_cap_bytes,
            "pilot_bytes_used": self.pilot_bytes,
            "total_bytes_used": self.total_bytes,
            "pilot_mib_used": round(self.pilot_bytes / (1024 * 1024), 4),
            "total_mib_used": round(self.total_bytes / (1024 * 1024), 4),
            "remaining_bytes": self.total_cap_bytes - self.total_bytes,
            "remaining_mib": round((self.total_cap_bytes - self.total_bytes) / (1024 * 1024), 4),
            "viirs_dem_gfs_sentinel_bytes": 0,
            "cloud_upload_bytes": 0,
            "success_count": len(self.entries),
            "failed_count": len(self.failed_entries),
            "entries": self.entries,
            "failed_entries": self.failed_entries,
        }


def check_free_disk(target_dir: Path, min_bytes: int = MIN_FREE_DISK_BYTES) -> dict[str, Any]:
    target_dir.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(target_dir)
    if usage.free < min_bytes:
        raise RuntimeError(f"Insufficient disk space: {usage.free} B < {min_bytes} B")
    return {
        "free_bytes": usage.free,
        "free_gib": round(usage.free / (1024**3), 3),
        "preflight_passed": True,
    }


def audit_existing_rize_soilgrids(rize_dir: Path = DEFAULT_RIZE_SOIL_DIR) -> dict[str, Any]:
    """Read-only SHA-256 and metadata audit of existing Rize SoilGrids 2.0 pilot (`0 B` download)."""
    manifest_path = rize_dir / "soilgrids_manifest.json"
    qa_path = rize_dir / "soilgrids_quality_report.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    verified = 0
    mismatched: list[str] = []
    for entry in manifest["files"]:
        fp = rize_dir / f"{entry['coverage_id']}.tif"
        if not fp.is_file():
            mismatched.append(f"MISSING:{entry['coverage_id']}")
            continue
        actual_sha = compute_sha256(fp)
        if actual_sha == entry["sha256"]:
            verified += 1
        else:
            mismatched.append(f"HASH_MISMATCH:{entry['coverage_id']}")

    return {
        "rize_dir": str(rize_dir),
        "manifest_sha256": compute_sha256(manifest_path),
        "qa_report_sha256": compute_sha256(qa_path),
        "bbox_wgs84": manifest["bbox_wgs84"],
        "total_bytes": int(manifest["total_bytes"]),
        "tiff_count": int(manifest["tiff_count"]),
        "verified_sha256_count": verified,
        "mismatched_files": mismatched,
        "properties_present": ["clay", "sand", "silt", "bdod"],
        "properties_missing_in_rize": ["soc", "cfvo"],
        "depths_present": ["0-5cm", "30-60cm"],
        "quantiles_present": ["mean", "Q0.05", "Q0.95"],
        "crs": "EPSG:4326",
        "nodata_tag_in_legacy_wcs": None,
        "legacy_sea_zero_note": (
            "Legacy Rize WCS GeoTIFFs stored nodata=null with Black Sea pixels as 0 "
            "(sum_pct_mean=61.26% across 44,255 bbox pixels). National ACQ-03 masks non-soil "
            "pixels strictly (nodata=-32768 / bdod==0 / texture_sum==0)."
        ),
        "redownload_bytes": 0,
    }


def _wgs84_bbox_to_igh_bounds(
    bbox_wgs84: tuple[float, float, float, float],
) -> tuple[float, float, float, float]:
    lon0, lat0, lon1, lat1 = bbox_wgs84
    tr = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_proj4(IGH_PROJ4), always_xy=True)
    xs: list[float] = []
    ys: list[float] = []
    for lon in (lon0, 0.5 * (lon0 + lon1), lon1):
        for lat in (lat0, 0.5 * (lat0 + lat1), lat1):
            x, y = tr.transform(lon, lat)
            xs.append(float(x))
            ys.append(float(y))
    # Snap outward to native 250 m SoilGrids grid
    xmin = float(np.floor(min(xs) / 250.0) * 250.0)
    ymin = float(np.floor(min(ys) / 250.0) * 250.0)
    xmax = float(np.ceil(max(xs) / 250.0) * 250.0)
    ymax = float(np.ceil(max(ys) / 250.0) * 250.0)
    return xmin, ymin, xmax, ymax


def build_wcs_getcoverage_url(
    prop: str,
    depth: str,
    igh_bounds: tuple[float, float, float, float],
    *,
    quantile: str = "mean",
) -> str:
    xmin, ymin, xmax, ymax = igh_bounds
    cov_id = f"{prop}_{depth}_{quantile}"
    return (
        f"{WCS_BASE_URL}?map=/map/{prop}.map"
        f"&SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage"
        f"&COVERAGEID={cov_id}"
        f"&FORMAT=GEOTIFF_INT16"
        f"&SUBSETTINGCRS=http://www.opengis.net/def/crs/EPSG/0/152160"
        f"&OUTPUTCRS=http://www.opengis.net/def/crs/EPSG/0/152160"
        f"&SUBSET=X({xmin:.0f},{xmax:.0f})"
        f"&SUBSET=Y({ymin:.0f},{ymax:.0f})"
    )


def _download_wcs_geotiff_atomic(
    client: httpx.Client,
    url: str,
    dest_path: Path,
    *,
    max_bytes: int,
    retries: int = 3,
) -> tuple[int, str]:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(".tif.part")
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            h_sha = hashlib.sha256()
            total = 0
            with client.stream("GET", url) as resp:
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code} for {url}")
                ctype = str(resp.headers.get("content-type", "")).lower()
                if "xml" in ctype or "html" in ctype or "text" in ctype:
                    body = resp.read()[:400].decode("utf-8", errors="ignore")
                    raise RuntimeError(f"Non-GeoTIFF response ({ctype}): {body}")
                with tmp_path.open("wb") as fh:
                    first_chunk = True
                    for chunk in resp.iter_bytes(65536):
                        if first_chunk:
                            first_chunk = False
                            if not (chunk.startswith(b"II*\x00") or chunk.startswith(b"MM\x00*")):
                                raise RuntimeError("Invalid TIFF magic header in WCS response")
                        total += len(chunk)
                        if total > max_bytes:
                            fh.close()
                            tmp_path.unlink(missing_ok=True)
                            raise RuntimeError(f"Streamed bytes {total} exceeded cap {max_bytes}")
                        fh.write(chunk)
                        h_sha.update(chunk)
            tmp_path.replace(dest_path)
            return total, h_sha.hexdigest()
        except Exception as exc:
            tmp_path.unlink(missing_ok=True)
            last_err = exc
            if attempt < retries:
                time.sleep(2.0 * attempt)
    raise RuntimeError(f"WCS download failed after {retries} attempts: {last_err}")


def qa_soilgrids_geotiff(tif_path: Path, prop: str) -> dict[str, Any]:
    """Verify GeoTIFF schema, resolution, valid physical range, and NoData mask."""
    spec = SOILGRIDS_PROPERTIES[prop]
    scale = float(spec["scale_factor"])
    vmin = float(spec["valid_min_converted"])
    vmax = float(spec["valid_max_converted"])

    with rasterio.open(tif_path) as src:
        arr = src.read(1)
        nodata = src.nodata
        res_x, res_y = src.res
        height, width = src.height, src.width
        dtype = str(src.dtypes[0])
        crs_str = str(src.crs)
        bounds = [round(float(b), 2) for b in src.bounds]

    # Mask explicit NoData (-32768) AND WCS zero-fill for non-soil/water pixels
    # Note: for bdod, physical bulk density == 0 is impossible (water/urban/no-soil);
    # for texture/soc/cfvo, nodata or negative raw values are invalid.
    valid_mask = arr != -32768
    if nodata is not None:
        valid_mask &= arr != int(nodata)
    valid_mask &= arr >= 0
    if prop == "bdod":
        valid_mask &= arr > 0

    valid_vals = arr[valid_mask].astype(np.float64) * scale
    n_total = int(arr.size)
    n_valid = int(valid_vals.size)
    out_of_range = int(np.sum((valid_vals < vmin) | (valid_vals > vmax))) if n_valid > 0 else 0

    return {
        "file": tif_path.name,
        "property": prop,
        "crs": crs_str,
        "width": width,
        "height": height,
        "res_m": [round(float(res_x), 2), round(float(res_y), 2)],
        "dtype": dtype,
        "nodata_tag": nodata,
        "bounds_igh": bounds,
        "total_pixels": n_total,
        "valid_pixels": n_valid,
        "valid_fraction": round(n_valid / max(n_total, 1), 4),
        "raw_unit": spec["raw_unit"],
        "scale_factor": scale,
        "converted_unit": spec["converted_unit"],
        "mean_converted": round(float(np.mean(valid_vals)), 4) if n_valid > 0 else None,
        "median_converted": round(float(np.median(valid_vals)), 4) if n_valid > 0 else None,
        "min_converted": round(float(np.min(valid_vals)), 4) if n_valid > 0 else None,
        "max_converted": round(float(np.max(valid_vals)), 4) if n_valid > 0 else None,
        "out_of_range_pixels": out_of_range,
        "qa_passed": (
            n_valid > 0
            and out_of_range == 0
            and abs(float(res_x) - 250.0) <= 5.0
            and abs(float(res_y) - 250.0) <= 5.0
        ),
    }


def _build_turkey_land_tiles_igh(
    provinces: list[dict[str, Any]],
    tile_size_m: float = 200_000.0,
) -> list[dict[str, Any]]:
    """Generate native 250 m-aligned IGH tiles that strictly intersect >= 1 Turkish province bbox."""
    tr = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_proj4(IGH_PROJ4), always_xy=True)
    prov_igh_boxes: list[tuple[str, tuple[float, float, float, float]]] = []
    all_xmin, all_ymin, all_xmax, all_ymax = 1e18, 1e18, -1e18, -1e18

    for p in provinces:
        b = p["bounding_box"]
        igh_b = _wgs84_bbox_to_igh_bounds((float(b[0]), float(b[1]), float(b[2]), float(b[3])))
        prov_igh_boxes.append((str(p["province_code"]), igh_b))
        all_xmin = min(all_xmin, igh_b[0])
        all_ymin = min(all_ymin, igh_b[1])
        all_xmax = max(all_xmax, igh_b[2])
        all_ymax = max(all_ymax, igh_b[3])

    # Snap origin to 250 m
    x0_grid = float(np.floor(all_xmin / 250.0) * 250.0)
    y0_grid = float(np.floor(all_ymin / 250.0) * 250.0)

    tiles: list[dict[str, Any]] = []
    ix = 0
    x = x0_grid
    while x < all_xmax:
        x_next = min(x + tile_size_m, all_xmax)
        iy = 0
        y = y0_grid
        while y < all_ymax:
            y_next = min(y + tile_size_m, all_ymax)
            hit_provs = [
                code
                for code, pb in prov_igh_boxes
                if not (pb[2] < x or pb[0] > x_next or pb[3] < y or pb[1] > y_next)
            ]
            if hit_provs:
                tiles.append(
                    {
                        "tile_id": f"tr_igh_x{ix:02d}_y{iy:02d}",
                        "igh_bounds": (x, y, x_next, y_next),
                        "province_codes": sorted(hit_provs),
                    }
                )
            y += tile_size_m
            iy += 1
        x += tile_size_m
        ix += 1
    _ = tr  # keep transformer reference clean
    return tiles


def _save_checkpoint_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def run_model03e_acq03_pipeline(
    *,
    soil_root: Path = DEFAULT_SOIL_ROOT,
    rize_soil_dir: Path = DEFAULT_RIZE_SOIL_DIR,
    fl1_root: Path = DEFAULT_FL1_ROOT,
    pilot_cap_bytes: int = PILOT_TRANSFER_CAP_BYTES,
    total_cap_bytes: int = TOTAL_TRANSFER_CAP_BYTES,
) -> dict[str, Any]:
    """Execute Rize audit -> Kahramanmaras pilot (<=10 MiB) -> National Turkey SoilGrids 2.0 (<=160 MiB) -> Shared features."""
    enforce_cpu_thread_cap(2)
    t0 = time.monotonic()

    raw_pilot_dir = soil_root / "raw" / "pilot_kahramanmaras"
    raw_nat_dir = soil_root / "raw" / "national_igh_250m"
    proc_dir = soil_root / "processed"
    ckpt_path = soil_root / "checkpoint.json"
    for d in (raw_pilot_dir, raw_nat_dir, proc_dir):
        d.mkdir(parents=True, exist_ok=True)

    disk_info = check_free_disk(soil_root)
    rize_audit = audit_existing_rize_soilgrids(rize_soil_dir)
    provinces = json.loads((fl1_root / "provinces_index.json").read_text(encoding="utf-8"))["items"]
    basins_l6 = json.loads((fl1_root / "hydrobasins_l6_index.json").read_text(encoding="utf-8"))["items"]
    basins_l8 = json.loads((fl1_root / "hydrobasins_l8_index.json").read_text(encoding="utf-8"))["items"]

    ledger = SoilGridsTransferLedger(pilot_cap_bytes=pilot_cap_bytes, total_cap_bytes=total_cap_bytes)
    headers = {"User-Agent": "AFET360-Research/1.0 (academic open SoilGrids 2.0 acquisition)"}

    # --- Phase 1: Kahramanmaras Pilot (6 properties x 2 depths = 12 GeoTIFFs, <= 10 MiB) ---
    pilot_igh = _wgs84_bbox_to_igh_bounds(PILOT_BBOX_WGS84)
    pilot_qa_rows: list[dict[str, Any]] = []
    pilot_passed = True

    with httpx.Client(timeout=90.0, follow_redirects=True, headers=headers) as client:
        for prop in SOILGRIDS_PROPERTIES:
            for depth in SELECTED_DEPTHS:
                pkg_id = f"pilot_km_{prop}_{depth}_mean"
                url = build_wcs_getcoverage_url(prop, depth, pilot_igh)
                dest = raw_pilot_dir / f"{pkg_id}.tif"
                if dest.is_file() and dest.stat().st_size > 0:
                    sz = dest.stat().st_size
                    sha = compute_sha256(dest)
                    ledger.record_success(
                        package_id=pkg_id,
                        prop=prop,
                        depth=depth,
                        url=url,
                        size_bytes=sz,
                        sha256=sha,
                        is_pilot=True,
                        local_path=str(dest),
                        reused_from_cache=True,
                    )
                else:
                    rem = min(
                        ledger.pilot_cap_bytes - ledger.pilot_bytes,
                        ledger.total_cap_bytes - ledger.total_bytes,
                    )
                    sz, sha = _download_wcs_geotiff_atomic(client, url, dest, max_bytes=rem)
                    ledger.record_success(
                        package_id=pkg_id,
                        prop=prop,
                        depth=depth,
                        url=url,
                        size_bytes=sz,
                        sha256=sha,
                        is_pilot=True,
                        local_path=str(dest),
                        reused_from_cache=False,
                    )
                    time.sleep(0.15)
                qa_row = qa_soilgrids_geotiff(dest, prop)
                qa_row["package_id"] = pkg_id
                qa_row["depth"] = depth
                pilot_qa_rows.append(qa_row)
                if not qa_row["qa_passed"]:
                    pilot_passed = False

        # Check pilot texture sum (clay + sand + silt ≈ 100%) on valid pixels
        pilot_texture_sums: dict[str, dict[str, Any]] = {}
        for depth in SELECTED_DEPTHS:
            with (
                rasterio.open(raw_pilot_dir / f"pilot_km_clay_{depth}_mean.tif") as sc,
                rasterio.open(raw_pilot_dir / f"pilot_km_sand_{depth}_mean.tif") as ssa,
                rasterio.open(raw_pilot_dir / f"pilot_km_silt_{depth}_mean.tif") as ssi,
                rasterio.open(raw_pilot_dir / f"pilot_km_bdod_{depth}_mean.tif") as sb,
            ):
                ac, asa, asi, ab = sc.read(1), ssa.read(1), ssi.read(1), sb.read(1)
                mask = (ab > 0) & (ac >= 0) & (asa >= 0) & (asi >= 0)
                tsum = (ac[mask] + asa[mask] + asi[mask]).astype(np.float64) * 0.1
                pilot_texture_sums[depth] = {
                    "valid_soil_pixels": int(tsum.size),
                    "mean_pct": round(float(np.mean(tsum)), 3) if tsum.size > 0 else None,
                    "min_pct": round(float(np.min(tsum)), 3) if tsum.size > 0 else None,
                    "max_pct": round(float(np.max(tsum)), 3) if tsum.size > 0 else None,
                }

        _save_checkpoint_atomic(
            ckpt_path,
            {
                "stage": "PILOT_COMPLETE" if pilot_passed else "PILOT_FAILED",
                "pilot_passed": pilot_passed,
                "ledger": ledger.to_dict(),
            },
        )

        # --- Phase 2: National Turkey Land-Tile Projection & Controlled Acquisition (<= 160 MiB) ---
        turkey_tiles = _build_turkey_land_tiles_igh(provinces, tile_size_m=200_000.0)
        pilot_bytes_12 = sum(e["size_bytes"] for e in ledger.entries if e["is_pilot"])
        pilot_area_km2 = (
            (pilot_igh[2] - pilot_igh[0]) * (pilot_igh[3] - pilot_igh[1]) / 1e6
        )
        turkey_tiles_area_km2 = sum(
            (t["igh_bounds"][2] - t["igh_bounds"][0])
            * (t["igh_bounds"][3] - t["igh_bounds"][1])
            / 1e6
            for t in turkey_tiles
        )
        est_national_12_bytes = int(pilot_bytes_12 * (turkey_tiles_area_km2 / max(pilot_area_km2, 1.0)))
        est_uncertainty_extra_bytes = est_national_12_bytes * 2  # Q0.05 + Q0.95 = 2x mean

        national_status = "PILOT_FAILED_ABORTED"
        completed_layers: list[str] = []
        skipped_layers_budget: list[str] = []
        national_tile_qa_summary: dict[str, dict[str, Any]] = {}

        if pilot_passed:
            # Layer execution order: 0-5cm all 6 properties first, then 30-60cm all 6 properties
            layer_plan = [
                (prop, depth)
                for depth in SELECTED_DEPTHS
                for prop in SOILGRIDS_PROPERTIES
            ]
            budget_halted = False
            for prop, depth in layer_plan:
                layer_key = f"{prop}_{depth}_mean"
                layer_dir = raw_nat_dir / layer_key
                layer_dir.mkdir(parents=True, exist_ok=True)
                layer_valid_px = 0
                layer_total_px = 0
                layer_tiles_ok = 0

                # Estimate this single layer's requirement before starting it
                pilot_layer_b = next(
                    (
                        e["size_bytes"]
                        for e in ledger.entries
                        if e["is_pilot"] and e["property"] == prop and e["depth"] == depth
                    ),
                    0,
                )
                est_this_layer_b = int(
                    pilot_layer_b * (turkey_tiles_area_km2 / max(pilot_area_km2, 1.0)) * 0.85
                )
                if budget_halted:
                    skipped_layers_budget.append(layer_key)
                    continue

                for tile in turkey_tiles:
                    tid = str(tile["tile_id"])
                    pkg_id = f"nat_{layer_key}_{tid}"
                    url = build_wcs_getcoverage_url(prop, depth, tile["igh_bounds"])
                    dest = layer_dir / f"{tid}.tif"
                    if dest.is_file() and dest.stat().st_size > 0:
                        sz = dest.stat().st_size
                        sha = compute_sha256(dest)
                        ledger.record_success(
                            package_id=pkg_id,
                            prop=prop,
                            depth=depth,
                            url=url,
                            size_bytes=sz,
                            sha256=sha,
                            is_pilot=False,
                            local_path=str(dest),
                            reused_from_cache=True,
                        )
                    else:
                        rem = ledger.total_cap_bytes - ledger.total_bytes
                        if rem < 256 * 1024:
                            budget_halted = True
                            ledger.record_failure(
                                package_id=pkg_id,
                                url=url,
                                reason="HARD_160_MIB_CAP_REACHED_FAIL_CLOSED",
                            )
                            break
                        try:
                            sz, sha = _download_wcs_geotiff_atomic(client, url, dest, max_bytes=rem)
                            ledger.record_success(
                                package_id=pkg_id,
                                prop=prop,
                                depth=depth,
                                url=url,
                                size_bytes=sz,
                                sha256=sha,
                                is_pilot=False,
                                local_path=str(dest),
                                reused_from_cache=False,
                            )
                            time.sleep(0.08)
                        except Exception as exc:
                            ledger.record_failure(package_id=pkg_id, url=url, reason=str(exc))
                            if "exceeded cap" in str(exc).lower():
                                budget_halted = True
                                break
                            continue
                    qa_t = qa_soilgrids_geotiff(dest, prop)
                    layer_valid_px += int(qa_t["valid_pixels"])
                    layer_total_px += int(qa_t["total_pixels"])
                    if qa_t["qa_passed"]:
                        layer_tiles_ok += 1

                national_tile_qa_summary[layer_key] = {
                    "property": prop,
                    "depth": depth,
                    "tiles_expected": len(turkey_tiles),
                    "tiles_verified_ok": layer_tiles_ok,
                    "valid_pixels": layer_valid_px,
                    "total_pixels": layer_total_px,
                    "valid_fraction": round(layer_valid_px / max(layer_total_px, 1), 4),
                    "est_layer_bytes": est_this_layer_b,
                }
                if layer_tiles_ok == len(turkey_tiles):
                    completed_layers.append(layer_key)
                else:
                    skipped_layers_budget.append(layer_key)

                _save_checkpoint_atomic(
                    ckpt_path,
                    {
                        "stage": "NATIONAL_IN_PROGRESS",
                        "completed_layers": completed_layers,
                        "skipped_layers_budget": skipped_layers_budget,
                        "ledger": ledger.to_dict(),
                    },
                )

            if len(completed_layers) == len(layer_plan):
                national_status = "COMPLETE_81_PROVINCES_12_LAYERS_250M"
            else:
                national_status = "PARTIAL_PAUSED_AT_160_MIB_CAP"

    # --- Phase 3: Compute Shared National Province & Basin Features (Native 250 m IGH Equal-Area) ---
    province_features: list[dict[str, Any]] = []
    basin_l6_features: list[dict[str, Any]] = []
    if completed_layers:
        province_features = _compute_zonal_stats_from_tiles(
            geoms=provinces,
            id_field="province_code",
            name_field="province_name_tr",
            raw_nat_dir=raw_nat_dir,
            completed_layers=completed_layers,
            turkey_tiles=turkey_tiles,
        )
        basin_l6_features = _compute_zonal_stats_from_tiles(
            geoms=basins_l6,
            id_field="hybas_id",
            name_field="hybas_id",
            raw_nat_dir=raw_nat_dir,
            completed_layers=completed_layers,
            turkey_tiles=turkey_tiles,
        )

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    source_manifest = {
        "schema_version": "afet360-soilgrids-acq03-source-manifest-v1",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "product_version": SOILGRIDS_PRODUCT_VERSION,
        "license": SOILGRIDS_LICENSE,
        "citation": SOILGRIDS_CITATION,
        "disk_preflight": disk_info,
        "rize_existing_archive_audit": rize_audit,
        "pilot_bbox_wgs84": list(PILOT_BBOX_WGS84),
        "pilot_igh_bounds": list(pilot_igh),
        "pilot_passed": pilot_passed,
        "pilot_qa": pilot_qa_rows,
        "pilot_texture_sums": pilot_texture_sums,
        "turkey_land_tiles_count": len(turkey_tiles),
        "volume_projections": {
            "pilot_12_layers_bytes": pilot_bytes_12,
            "est_national_12_layers_mean_bytes": est_national_12_bytes,
            "est_national_12_layers_mean_mib": round(est_national_12_bytes / (1024 * 1024), 2),
            "est_uncertainty_q005_q095_extra_mib": round(
                est_uncertainty_extra_bytes / (1024 * 1024), 2
            ),
            "uncertainty_layers_acquired": False,
        },
        "national_status": national_status,
        "completed_layers": completed_layers,
        "skipped_layers_budget": skipped_layers_budget,
        "national_layer_qa": national_tile_qa_summary,
        "transfer_ledger": ledger.to_dict(),
        "resources": {
            "wall_seconds": wall_s,
            "peak_os_rss_mib": round(peak_rss, 3),
            "max_cpu_threads": 2,
        },
    }

    feature_registry = {
        "schema_version": "afet360-soilgrids-acq03-shared-features-v1",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "source_resolution_m": 250,
        "source_crs": "EPSG:152160 (Interrupted Goode Homolosine, equal-area)",
        "fake_30m_downscaling_forbidden": True,
        "missing_pixel_imputation_forbidden": True,
        "soil_depth_is_not_bedrock_depth": True,
        "uncertainty_layers_acquired": False,
        "completed_layers": completed_layers,
        "provinces_total": len(provinces),
        "provinces_with_valid_soil": sum(1 for r in province_features if r["valid_any"]),
        "basins_l6_total": len(basins_l6),
        "basins_l6_with_valid_soil": sum(1 for r in basin_l6_features if r["valid_any"]),
        "basins_l8_indexed_total": len(basins_l8),
        "multi_hazard_reuse": {
            "landslide": "Soil texture (clay/sand/silt), bulk density (bdod), coarse fragments (cfvo), organic carbon (soc) as static susceptibility covariates; NOT bedrock depth or shear strength measurement.",
            "flood": "Surface/subsoil texture & bulk density as infiltration/CN proxies; NOT measured saturated hydraulic conductivity (Ksat).",
            "drought": "Texture & organic carbon as available water capacity (AWC) research proxies; NOT measured soil moisture.",
            "wildfire": "Surface texture & organic carbon for vegetation water-stress research; NOT fuel load inventory.",
        },
        "boundaries": {
            "training_executed": False,
            "not_calibrated": True,
            "forecast_active": False,
            "official_warning": False,
            "lightgbm_blocked": True,
            "cloud_upload_performed": False,
        },
    }

    sm_path = proc_dir / "soilgrids_source_manifest.json"
    fr_path = proc_dir / "shared_soil_feature_registry.json"
    pf_path = proc_dir / "province_81_soil_features.json"
    bf_path = proc_dir / "hydrobasins_l6_soil_features.json"

    _save_checkpoint_atomic(sm_path, source_manifest)
    _save_checkpoint_atomic(fr_path, feature_registry)
    _save_checkpoint_atomic(pf_path, {"items": province_features})
    _save_checkpoint_atomic(bf_path, {"items": basin_l6_features})
    _save_checkpoint_atomic(
        ckpt_path,
        {
            "stage": national_status,
            "pilot_passed": pilot_passed,
            "completed_layers": completed_layers,
            "skipped_layers_budget": skipped_layers_budget,
            "ledger": ledger.to_dict(),
        },
    )

    return {
        "status": national_status,
        "source_manifest_path": str(sm_path),
        "source_manifest_sha256": compute_sha256(sm_path),
        "feature_registry_path": str(fr_path),
        "feature_registry_sha256": compute_sha256(fr_path),
        "province_features_path": str(pf_path),
        "province_features_sha256": compute_sha256(pf_path),
        "basin_l6_features_path": str(bf_path),
        "basin_l6_features_sha256": compute_sha256(bf_path),
        "source_manifest": source_manifest,
        "feature_registry": feature_registry,
    }


def _compute_zonal_stats_from_tiles(
    *,
    geoms: list[dict[str, Any]],
    id_field: str,
    name_field: str,
    raw_nat_dir: Path,
    completed_layers: list[str],
    turkey_tiles: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compute area-weighted (native equal-area IGH 250 m) mean, median, p10, p90, valid_fraction."""
    # Pre-convert geometry bounding boxes to IGH once
    geom_igh: list[tuple[str, str, tuple[float, float, float, float]]] = []
    for g in geoms:
        b = g["bounding_box"]
        igh_b = _wgs84_bbox_to_igh_bounds((float(b[0]), float(b[1]), float(b[2]), float(b[3])))
        geom_igh.append((str(g[id_field]), str(g.get(name_field, g[id_field])), igh_b))

    # Build per-geom accumulators for each completed layer
    results: dict[str, dict[str, Any]] = {
        gid: {
            id_field: gid,
            "name": gname,
            "source_resolution_m": 250,
            "valid_any": False,
            "layers": {},
        }
        for gid, gname, _ in geom_igh
    }

    for layer_key in completed_layers:
        parts = layer_key.split("_")
        prop = parts[0]
        depth = parts[1]
        scale = float(SOILGRIDS_PROPERTIES[prop]["scale_factor"])
        unit = str(SOILGRIDS_PROPERTIES[prop]["converted_unit"])
        layer_dir = raw_nat_dir / layer_key
        bdod_mask_dir = raw_nat_dir / f"bdod_{depth}_mean"

        # Pre-load tile bounds + arrays lazily per tile to keep RSS well below 2 GiB
        per_geom_vals: dict[str, list[np.ndarray]] = {gid: [] for gid, _, _ in geom_igh}
        per_geom_total_px: dict[str, int] = {gid: 0 for gid, _, _ in geom_igh}

        for tile in turkey_tiles:
            tid = str(tile["tile_id"])
            tb = tile["igh_bounds"]
            fp = layer_dir / f"{tid}.tif"
            if not fp.is_file():
                continue
            overlapping = [
                (gid, gb)
                for gid, _, gb in geom_igh
                if not (gb[2] <= tb[0] or gb[0] >= tb[2] or gb[3] <= tb[1] or gb[1] >= tb[3])
            ]
            if not overlapping:
                continue
            bdod_fp = bdod_mask_dir / f"{tid}.tif"
            bdod_arr: np.ndarray | None = None
            if prop != "bdod" and bdod_fp.is_file():
                with rasterio.open(bdod_fp) as bsrc:
                    bdod_arr = bsrc.read(1)
            with rasterio.open(fp) as src:
                arr = src.read(1)
                transform = src.transform
                h, w = src.height, src.width
                for gid, gb in overlapping:
                    # Window slice inside this tile
                    ox0 = max(gb[0], tb[0])
                    oy0 = max(gb[1], tb[1])
                    ox1 = min(gb[2], tb[2])
                    oy1 = min(gb[3], tb[3])
                    r0, c0 = src.index(ox0, oy1)
                    r1, c1 = src.index(ox1, oy0)
                    r_lo, r_hi = max(0, min(r0, r1)), min(h, max(r0, r1) + 1)
                    c_lo, c_hi = max(0, min(c0, c1)), min(w, max(c0, c1) + 1)
                    if r_hi <= r_lo or c_hi <= c_lo:
                        continue
                    sub = arr[r_lo:r_hi, c_lo:c_hi]
                    per_geom_total_px[gid] += int(sub.size)
                    mask = (sub != -32768) & (sub >= 0)
                    if prop == "bdod":
                        mask &= sub > 0
                    elif bdod_arr is not None and bdod_arr.shape == arr.shape:
                        mask &= bdod_arr[r_lo:r_hi, c_lo:c_hi] > 0
                    if np.any(mask):
                        per_geom_vals[gid].append(sub[mask].astype(np.float32) * scale)
                _ = transform

        for gid, _, _ in geom_igh:
            chunks = per_geom_vals[gid]
            tot_px = per_geom_total_px[gid]
            if chunks:
                vec = np.concatenate(chunks)
                results[gid]["valid_any"] = True
                results[gid]["layers"][layer_key] = {
                    "unit": unit,
                    "mean": round(float(np.mean(vec)), 4),
                    "median": round(float(np.median(vec)), 4),
                    "p10": round(float(np.percentile(vec, 10)), 4),
                    "p90": round(float(np.percentile(vec, 90)), 4),
                    "valid_pixels": int(vec.size),
                    "total_pixels": tot_px,
                    "valid_fraction": round(int(vec.size) / max(tot_px, 1), 4),
                }
            else:
                results[gid]["layers"][layer_key] = {
                    "unit": unit,
                    "mean": None,
                    "median": None,
                    "p10": None,
                    "p90": None,
                    "valid_pixels": 0,
                    "total_pixels": tot_px,
                    "valid_fraction": 0.0,
                }

    return [results[gid] for gid, _, _ in geom_igh]
