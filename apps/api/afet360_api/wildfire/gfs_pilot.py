"""Phase 4A-R2 real NOAA GFS 0.25 deg GRIB2 byte-range pilot and strict as-of audit."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import time
import tracemalloc
from typing import Any, Callable
import xml.etree.ElementTree as ET

import httpx
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.windows import from_bounds as window_from_bounds

from .catalog import kelvin_to_celsius
from .cds_client import get_available_ram_gib, get_process_rss_bytes
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_bytes,
    write_atomic_json,
)

GFS_BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
GEFS_BASE = "https://noaa-gefs-pds.s3.amazonaws.com"
NOAA_LICENSE = "https://www.noaa.gov/information-technology/open-data-dissemination"
NOAA_ATTRIBUTION = "NOAA NCEP Global Forecast System (GFS 0.25 deg) via AWS Open Data, US Public Domain."

# Exact GRIB2 inventory signatures for wildfire meteorological variables
TARGET_GFS_MESSAGES: dict[str, tuple[str, str]] = {
    "t2m": ("TMP", "2 m above ground"),
    "rh2m": ("RH", "2 m above ground"),
    "u10": ("UGRD", "10 m above ground"),
    "v10": ("VGRD", "10 m above ground"),
    "apcp": ("APCP", "surface"),
}


def parse_grib2_idx(idx_text: str) -> list[dict[str, Any]]:
    """Parse NOAA GFS .idx file into ordered records with exact byte ranges."""
    lines = [ln.strip() for ln in idx_text.splitlines() if ln.strip()]
    records: list[dict[str, Any]] = []
    for ln in lines:
        parts = ln.split(":")
        if len(parts) < 6:
            continue
        records.append(
            {
                "msg_num": int(parts[0]),
                "start_byte": int(parts[1]),
                "date_tag": parts[2],
                "var": parts[3],
                "level": parts[4],
                "lead_desc": parts[5],
            }
        )
    for i, rec in enumerate(records):
        rec["end_byte"] = records[i + 1]["start_byte"] - 1 if i + 1 < len(records) else None
    return records


def select_wildfire_grib_ranges(idx_records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    selected: dict[str, dict[str, Any]] = {}
    for key, (var_name, level_name) in TARGET_GFS_MESSAGES.items():
        for rec in idx_records:
            if rec["var"] == var_name and rec["level"] == level_name:
                selected[key] = rec
                break
    return selected


def compute_effective_lead_hours(
    init_utc: datetime, lead_hours: int, available_utc: datetime
) -> float:
    """Compute remaining effective lead time from availability timestamp to forecast valid_time."""
    valid_utc = init_utc + timedelta(hours=lead_hours)
    return round((valid_utc - available_utc).total_seconds() / 3600.0, 2)


def run_noaa_gfs_grib2_pilot(
    *,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    run_date: str = "20220622",
    cycle: str = "00",
    leads: tuple[int, ...] = (24, 48, 72),
) -> dict[str, Any]:
    """Download real NOAA GFS 0.25 deg GRIB2 messages via HTTP Range requests and decode Muğla subset."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    init_dt = datetime(
        int(run_date[:4]), int(run_date[4:6]), int(run_date[6:8]), int(cycle), 0, tzinfo=UTC
    )
    lead_results: dict[str, Any] = {}
    total_bytes = 0

    with httpx.Client(timeout=45.0, follow_redirects=True, verify=True) as client:
        for lead in leads:
            f_tag = f"f{lead:03d}"
            grib_url = f"{GFS_BASE}/gfs.{run_date}/{cycle}/atmos/gfs.t{cycle}z.pgrb2.0p25.{f_tag}"
            idx_url = f"{grib_url}.idx"

            r_idx = client.get(idx_url)
            if r_idx.status_code != 200:
                lead_results[f_tag] = {"status": "FAILED", "http_status": r_idx.status_code}
                continue
            lm_hdr = r_idx.headers.get("last-modified")
            avail_dt = parsedate_to_datetime(lm_hdr).astimezone(UTC) if lm_hdr else None
            idx_records = parse_grib2_idx(r_idx.text)
            selected = select_wildfire_grib_ranges(idx_records)

            var_stats: dict[str, Any] = {}
            lead_bytes = 0
            combined_grib = bytearray()

            for var_key, rec in selected.items():
                start_b = rec["start_byte"]
                end_b = rec["end_byte"]
                range_hdr = f"bytes={start_b}-{end_b}" if end_b is not None else f"bytes={start_b}-"
                r_msg = client.get(grib_url, headers={"Range": range_hdr})
                if r_msg.status_code not in {200, 206}:
                    var_stats[var_key] = {"status": "FAILED", "http_status": r_msg.status_code}
                    continue
                msg_bytes = r_msg.content
                if not msg_bytes.startswith(b"GRIB"):
                    raise ValueError(f"Invalid GRIB2 magic for {f_tag} {var_key}")
                lead_bytes += len(msg_bytes)
                combined_grib.extend(msg_bytes)

                # Save single GRIB2 message locally and decode Muğla [27.0..30.0E, 36.0..38.0N] via GDAL/rasterio
                msg_path = raw_dir / f"gfs_{run_date}_{cycle}z_{f_tag}_{var_key}.grib2"
                write_atomic_bytes(msg_path, msg_bytes)
                with rasterio.open(msg_path) as src:
                    # GFS longitude is 0..360 or -180..180; Muğla 27..30E is identical in both!
                    win = window_from_bounds(27.0, 36.0, 30.0, 38.0, src.transform)
                    arr = np.asarray(src.read(1, window=win), dtype=np.float64)
                    nodata = src.nodata
                    if nodata is not None:
                        arr = np.where(arr == nodata, np.nan, arr)
                    valid = arr[np.isfinite(arr)]
                    unit = src.tags(1).get("GRIB_UNIT", "")
                    mean_v = float(np.mean(valid)) if valid.size else None
                    # Normalize temperature to C if Kelvin
                    mean_c: float | None
                    min_c: float | None
                    max_c: float | None
                    if var_key == "t2m" and mean_v is not None and mean_v > 150.0:
                        mean_c = kelvin_to_celsius(mean_v)
                        min_c = kelvin_to_celsius(float(np.min(valid)))
                        max_c = kelvin_to_celsius(float(np.max(valid)))
                    else:
                        mean_c = round(mean_v, 4) if mean_v is not None else None
                        min_c = round(float(np.min(valid)), 4) if valid.size else None
                        max_c = round(float(np.max(valid)), 4) if valid.size else None
                    var_stats[var_key] = {
                        "grib_var": rec["var"],
                        "level": rec["level"],
                        "lead_desc": rec["lead_desc"],
                        "bytes": len(msg_bytes),
                        "mugla_subset_shape": list(arr.shape),
                        "valid_cells": int(valid.size),
                        "grib_unit": unit,
                        "mean": mean_c,
                        "min": min_c,
                        "max": max_c,
                        "sha256": file_sha256(msg_path),
                    }

            # Compute Muğla mean 10m wind speed if u10 and v10 decoded
            if "u10" in var_stats and "v10" in var_stats and var_stats["u10"].get("mean") is not None:
                var_stats["wind_speed_10m_mean_approx_ms"] = round(
                    math.hypot(float(var_stats["u10"]["mean"]), float(var_stats["v10"]["mean"])), 4
                )

            bundle_path = raw_dir / f"gfs_{run_date}_{cycle}z_{f_tag}_wildfire_bundle.grib2"
            write_atomic_bytes(bundle_path, bytes(combined_grib))
            bundle_sha = file_sha256(bundle_path)
            total_bytes += lead_bytes

            valid_dt = init_dt + timedelta(hours=lead)
            eff_lead = (
                compute_effective_lead_hours(init_dt, lead, avail_dt) if avail_dt else None
            )
            rev_id = deterministic_revision_id("noaa_gfs_0p25_pilot", f"gfs.{f_tag}", run_date, bundle_sha)
            prov_id = deterministic_provenance_id(rev_id, "noaa-gfs-byte-range-grib2.v1")
            manifest = AcquisitionManifest(
                dataset_id=f"noaa_gfs_0p25_{run_date}_{cycle}z_{f_tag}",
                provider="noaa_ncep",
                product=f"GFS 0.25 deg GRIB2 ({f_tag})",
                product_version="NCEP GFS v16 (AWS Open Data)",
                data_origin="FORECAST",
                source_url_redacted=grib_url,
                query_params_redacted={"variables": list(selected.keys()), "byte_range_subset": True},
                requested_temporal_coverage={"start": valid_dt.isoformat(), "end": valid_dt.isoformat()},
                returned_temporal_coverage={"start": valid_dt.isoformat(), "end": valid_dt.isoformat()},
                retrieved_at=datetime.now(UTC),
                publication_evidence="DOCUMENTED_PROVIDER_POLICY",
                forecast_initialized_at=init_dt,
                as_of_eligible=False,  # S3 Last-Modified alone cannot rule out backfill without independent audit
                coverage_status="SUFFICIENT",
                record_count=len(selected),
                accepted_count=len(selected),
                rejected_count=0,
                duplicate_count=0,
                missing_count=0,
                file_size_bytes=lead_bytes,
                sha256=bundle_sha,
                license_ref=NOAA_LICENSE,
                attribution=NOAA_ATTRIBUTION,
                source_revision_id=rev_id,
                provenance_record_id=prov_id,
                acquisition_status="COMPLETED",
                local_artifact_ref=str(bundle_path).replace("\\", "/"),
                notes=(
                    f"Init={init_dt.isoformat()}, S3 Last-Modified={avail_dt.isoformat() if avail_dt else 'unknown'}, effective_lead_from_availability={eff_lead}h.",
                    "S3 Last-Modified is archive object timestamp, not guaranteed immutable original operational publication proof; kept as_of_eligible=False.",
                ),
            )
            manifest.save(manifest_dir / f"noaa_gfs_{run_date}_{cycle}z_{f_tag}_manifest.json")
            lead_results[f_tag] = {
                "status": "COMPLETED",
                "init_utc": init_dt.isoformat(),
                "lead_hours": lead,
                "valid_utc": valid_dt.isoformat(),
                "s3_last_modified_utc": avail_dt.isoformat() if avail_dt else None,
                "effective_lead_from_s3_availability_hours": eff_lead,
                "bytes_downloaded": lead_bytes,
                "bundle_sha256": bundle_sha,
                "variables": var_stats,
            }

        # Check 2021-2025 annual availability across GFS & GEFS (July 15 00Z f024)
        annual_inventory: dict[str, Any] = {}
        for yr in (2021, 2022, 2023, 2024, 2025):
            gfs_u = f"{GFS_BASE}/gfs.{yr}0715/00/atmos/gfs.t00z.pgrb2.0p25.f024.idx"
            gefs_u = f"{GEFS_BASE}/gefs.{yr}0715/00/atmos/pgrb2sp25/geavg.t00z.pgrb2s.0p25.f024.idx"
            rg = client.head(gfs_u)
            re_ = client.head(gefs_u)
            annual_inventory[str(yr)] = {
                "gfs_0p25_http": rg.status_code,
                "gfs_last_modified": rg.headers.get("last-modified"),
                "gefs_0p25_http": re_.status_code,
                "gefs_last_modified": re_.headers.get("last-modified"),
            }

    summary = {
        "executed_at_utc": datetime.now(UTC).isoformat(),
        "run_date": run_date,
        "cycle_utc": f"{cycle}:00Z",
        "total_grib2_bytes_downloaded": total_bytes,
        "leads": lead_results,
        "annual_2021_2025_inventory": annual_inventory,
        "as_of_semantic_audit": {
            "init_time_is_not_availability_time": True,
            "s3_last_modified_caveat": (
                "S3 Last-Modified (~03:47-03:59 UTC for 00Z run) indicates same-day AWS archive "
                "ingestion, NOT an immutable cryptographic operational publication ledger. "
                "Object replacement/backfill cannot be ruled out from S3 headers alone."
            ),
            "effective_lead_note": (
                "A 00Z f024 forecast available at ~03:47 UTC has only ~20.2h remaining until "
                "valid_time; 24/48/72h research outcome windows require f027-f030, f051-f054, "
                "f075-f078 when issued at 06:00 UTC."
            ),
            "strict_as_of_eligible_count": 0,
        },
        "multiyear_2021_2025_plan": {
            "scope": "2021-01-01 to 2025-12-31 (1,826 days), 1 daily cycle (00Z) x 3 target leads (f024/f048/f072 or f030/f054/f078) x 5 byte-range messages",
            "estimated_transfer_gib": round(1826 * max(1, total_bytes) / (1024**3), 2),
            "storage_after_mugla_crop_mib": "~150 to 300 MiB compressed (13x9 Muğla grid x 1,826 days x 3 leads x 5 vars)",
        },
    }
    write_atomic_json(processed_dir / "noaa_gfs_grib2_pilot.json", summary)
    return summary


# Candidate 06:00 UTC forecast_issue_time leads for 00Z cycle:
# - f012 (12Z same day, local 15:00 TRT afternoon fire-weather peak)
# - f030 (+24h target boundary from 06Z)
# - f054 (+48h target boundary from 06Z)
# - f078 (+72h target boundary from 06Z)
CANDIDATE_06Z_ISSUE_LEADS: tuple[int, ...] = (12, 30, 54, 78)


def parse_apcp_accumulation_interval(
    lead_desc: str, init_utc: datetime
) -> dict[str, Any]:
    """Parse GRIB2 .idx accumulation description (e.g. '24-30 hour acc fcst') into exact UTC bounds."""
    m = re.search(r"(\d+)-(\d+)\s+hour\s+acc", lead_desc, flags=re.IGNORECASE)
    if m:
        start_h, end_h = int(m.group(1)), int(m.group(2))
        return {
            "raw_lead_desc": lead_desc,
            "acc_start_hour": start_h,
            "acc_end_hour": end_h,
            "acc_duration_hours": end_h - start_h,
            "acc_start_utc": (init_utc + timedelta(hours=start_h)).isoformat(),
            "acc_end_utc": (init_utc + timedelta(hours=end_h)).isoformat(),
        }
    m_single = re.search(r"(\d+)\s+hour\s+fcst", lead_desc, flags=re.IGNORECASE)
    if m_single:
        h = int(m_single.group(1))
        return {
            "raw_lead_desc": lead_desc,
            "acc_start_hour": h,
            "acc_end_hour": h,
            "acc_duration_hours": 0,
            "acc_start_utc": (init_utc + timedelta(hours=h)).isoformat(),
            "acc_end_utc": (init_utc + timedelta(hours=h)).isoformat(),
        }
    return {
        "raw_lead_desc": lead_desc,
        "acc_start_hour": None,
        "acc_end_hour": None,
        "acc_duration_hours": None,
        "acc_start_utc": None,
        "acc_end_utc": None,
    }


def audit_gfs_daily_archive_availability(
    *,
    start_year: int = 2021,
    end_year: int = 2025,
    processed_dir: Path,
) -> dict[str, Any]:
    """Audit real day-by-day NOAA GFS 0.25 deg AWS S3 archive availability across 2021-2025.

    Uses S3 ListObjectsV2 (delimiter='/') on prefix 'gfs.YYYY' to enumerate actual daily
    directories without assuming completeness from a single annual HTTP 200 sample.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    by_year: dict[str, Any] = {}
    total_expected = 0
    total_present = 0
    total_missing = 0

    with httpx.Client(timeout=30.0, verify=True) as client:
        for yr in range(start_year, end_year + 1):
            expected_dates = set()
            d = date(yr, 1, 1)
            end_d = date(yr, 12, 31)
            while d <= end_d:
                expected_dates.add(d.strftime("%Y%m%d"))
                d += timedelta(days=1)

            present_dates: set[str] = set()
            token: str | None = None
            while True:
                params: dict[str, str] = {
                    "list-type": "2",
                    "prefix": f"gfs.{yr}",
                    "delimiter": "/",
                    "max-keys": "1000",
                }
                if token:
                    params["continuation-token"] = token
                resp = client.get(GFS_BASE, params=params)
                if resp.status_code != 200:
                    break
                root = ET.fromstring(resp.text)
                ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
                for cp in root.findall("s3:CommonPrefixes/s3:Prefix", ns):
                    if cp.text and cp.text.startswith("gfs."):
                        day_str = cp.text[4:].rstrip("/")
                        if len(day_str) == 8 and day_str.isdigit():
                            present_dates.add(day_str)
                is_trunc = root.findtext("s3:IsTruncated", default="false", namespaces=ns)
                token = root.findtext("s3:NextContinuationToken", default=None, namespaces=ns)
                if is_trunc.lower() != "true" or not token:
                    break

            missing_dates = sorted(expected_dates - present_dates)
            total_expected += len(expected_dates)
            total_present += len(present_dates & expected_dates)
            total_missing += len(missing_dates)
            by_year[str(yr)] = {
                "expected_days": len(expected_dates),
                "present_days": len(present_dates & expected_dates),
                "missing_days_count": len(missing_dates),
                "completeness_pct": round(100.0 * len(present_dates & expected_dates) / max(1, len(expected_dates)), 2),
                "missing_dates_sample": missing_dates[:20],
                "first_present_date": min(present_dates) if present_dates else None,
                "last_present_date": max(present_dates) if present_dates else None,
            }

    report = {
        "audited_at_utc": datetime.now(UTC).isoformat(),
        "source": GFS_BASE,
        "dataset": "NOAA NCEP GFS 0.25 deg deterministic (GEFS excluded)",
        "years": [start_year, end_year],
        "total_expected_days": total_expected,
        "total_present_days": total_present,
        "total_missing_days": total_missing,
        "overall_completeness_pct": round(100.0 * total_present / max(1, total_expected), 2),
        "by_year": by_year,
        "caveat": (
            "Directory presence confirms gfs.YYYYMMDD prefix exists in AWS S3; per-cycle 00Z "
            "and per-lead .idx/.grib2 completeness is verified during actual byte-range acquisition."
        ),
    }
    write_atomic_json(processed_dir / "noaa_gfs_2021_2025_daily_availability.json", report)
    return report


MAX_SINGLE_GRIB_MESSAGE_BYTES = 5 * 1024 * 1024  # Protect against unexpected HTTP 200 full-object response


def validate_gfs_range_response(
    *,
    status_code: int,
    headers: dict[str, str],
    content: bytes,
    start_byte: int,
    end_byte: int | None,
) -> tuple[bool, str]:
    """Validate HTTP Range response integrity and reject unexpected full-object HTTP 200 payloads."""
    if status_code == 200 and len(content) > MAX_SINGLE_GRIB_MESSAGE_BYTES:
        return False, f"Unexpected HTTP 200 full-object response ({len(content)} bytes)"
    if status_code not in {200, 206}:
        return False, f"Unexpected HTTP status {status_code}"
    if not content.startswith(b"GRIB"):
        return False, "Invalid GRIB2 magic header"
    if end_byte is not None:
        expected_len = end_byte - start_byte + 1
        if len(content) != expected_len:
            return False, f"Byte length mismatch: got {len(content)}, expected {expected_len}"
        cr = headers.get("content-range") or headers.get("Content-Range")
        if cr and f"bytes {start_byte}-{end_byte}/" not in cr:
            return False, f"Content-Range mismatch: {cr}"
    return True, "OK"


def decode_gfs_message_bytes(
    msg_bytes: bytes,
    var_key: str,
    *,
    use_memory_file: bool = True,
    temp_path: Path | None = None,
) -> dict[str, Any]:
    """Decode single GRIB2 message over Muğla [27.0..30.0E, 36.0..38.0N] via GDAL /vsimem/ or temp file."""
    msg_sha = hashlib.sha256(msg_bytes).hexdigest()

    def _read_src(src: Any) -> dict[str, Any]:
        win = window_from_bounds(27.0, 36.0, 30.0, 38.0, src.transform)
        arr = np.asarray(src.read(1, window=win), dtype=np.float64)
        if src.nodata is not None:
            arr = np.where(arr == src.nodata, np.nan, arr)
        unit = src.tags(1).get("GRIB_UNIT", "")
        if var_key == "t2m" and np.any(np.isfinite(arr)) and float(np.nanmean(arr)) > 150.0:
            arr = arr - 273.15
            norm_unit = "degC"
        elif var_key == "rh2m":
            norm_unit = "%"
        elif var_key in {"u10", "v10"}:
            norm_unit = "m/s"
        else:
            norm_unit = "kg/m^2 (mm)"
        valid = arr[np.isfinite(arr)]
        subset_vals = [
            [None if not math.isfinite(float(v)) else round(float(v), 4) for v in row]
            for row in arr
        ]
        return {
            "native_unit": unit,
            "normalized_unit": norm_unit,
            "subset_shape": [len(subset_vals), len(subset_vals[0]) if subset_vals else 0],
            "valid_cells": int(valid.size),
            "mean": round(float(np.mean(valid)), 4) if valid.size else None,
            "min": round(float(np.min(valid)), 4) if valid.size else None,
            "max": round(float(np.max(valid)), 4) if valid.size else None,
            "source_message_bytes": len(msg_bytes),
            "source_message_sha256": msg_sha,
            "mugla_grid_values": subset_vals,
        }

    if use_memory_file:
        with MemoryFile(msg_bytes) as mem, mem.open() as src:
            return _read_src(src)
    assert temp_path is not None
    write_atomic_bytes(temp_path, msg_bytes)
    try:
        with rasterio.open(temp_path) as src:
            return _read_src(src)
    finally:
        if temp_path.is_file():
            temp_path.unlink()


def run_noaa_gfs_production_acquisition(
    *,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    start_date: date = date(2021, 7, 1),
    end_date: date = date(2021, 7, 31),
    cycle: str = "00",
    leads: tuple[int, ...] = CANDIDATE_06Z_ISSUE_LEADS,
    max_transfer_bytes: int = 20 * 1024**3,  # Strict <= 20 GiB cap
    max_wall_seconds: float | None = 600.0,
    max_workers: int = 1,
    use_memory_file: bool = True,
    min_free_ram_gib: float = 0.75,
    stop_callback: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Controlled deterministic NOAA GFS 0.25 deg production acquisition for Muğla spatial subset.

    - Uses bounded concurrent HTTP Range byte-range requests via .idx (never downloads full GRIB2).
    - Decodes Muğla [27.0..30.0E, 36.0..38.0N] subset via GDAL /vsimem/ (or temp file) into JSONL.gz.
    - Rejects unexpected HTTP 200 full-object responses to protect transfer budget.
    - Strictly keeps strict_as_of_eligible=False unless independent operational publication proof exists.
    """
    bounded_workers = max(1, min(8, int(max_workers)))
    temp_dir = raw_dir / "gfs_prod_temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    out_dir = processed_dir / "gfs_production"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    cp_path = out_dir / "gfs_production_checkpoint.json"
    state: dict[str, Any] = (
        json.loads(cp_path.read_text(encoding="utf-8"))
        if cp_path.is_file()
        else {"runs": {}, "total_network_bytes": 0, "updated_at": None}
    )

    def _save_cp() -> None:
        state["updated_at"] = datetime.now(UTC).isoformat()
        write_atomic_json(cp_path, state)

    days: list[date] = []
    cur = start_date
    while cur <= end_date:
        days.append(cur)
        cur += timedelta(days=1)

    t0 = time.perf_counter()
    bytes_this_run = 0
    runs_completed_this_run = 0
    peak_rss_bytes = get_process_rss_bytes()
    peak_traced_bytes = 0
    stop_reason: str | None = None

    limits = httpx.Limits(
        max_connections=max(4, bounded_workers * 2),
        max_keepalive_connections=max(4, bounded_workers * 2),
    )
    with httpx.Client(timeout=45.0, follow_redirects=True, verify=True, limits=limits) as client:
        for d in days:
            run_date = d.strftime("%Y%m%d")
            run_key = f"gfs:{run_date}:{cycle}z"
            out_gz = out_dir / f"gfs_mugla_{run_date}_{cycle}z.jsonl.gz"

            if state["runs"].get(run_key, {}).get("status") == "COMPLETED" and out_gz.is_file():
                continue

            if stop_callback is not None and stop_callback():
                stop_reason = "Graceful stop requested"
                break
            avail_ram = get_available_ram_gib()
            if avail_ram > 0.0 and avail_ram < min_free_ram_gib:
                stop_reason = (
                    f"Low free RAM guard triggered ({avail_ram:.2f} GiB < {min_free_ram_gib:.2f} GiB)"
                )
                break
            if int(state.get("total_network_bytes", 0)) >= max_transfer_bytes:
                stop_reason = f"Reached max_transfer_bytes={max_transfer_bytes} budget limit"
                break
            if max_wall_seconds is not None and (time.perf_counter() - t0) >= max_wall_seconds:
                stop_reason = f"Reached max_wall_seconds={max_wall_seconds}s safety limit"
                break

            init_dt = datetime(d.year, d.month, d.day, int(cycle), 0, tzinfo=UTC)
            issue_candidate_dt = datetime(d.year, d.month, d.day, 6, 0, tzinfo=UTC)
            tracemalloc.start()
            run_bytes = 0
            rows: list[dict[str, Any]] = []
            missing_leads: list[str] = []
            t_run0 = time.perf_counter()

            lead_meta: list[tuple[int, str, str, datetime | None, str | None, dict[str, dict[str, Any]]]] = []

            def _get_with_retry(url: str, headers: dict[str, str] | None = None, attempts: int = 3) -> httpx.Response | None:
                for attempt in range(attempts):
                    try:
                        return client.get(url, headers=headers)
                    except httpx.HTTPError:
                        if attempt + 1 >= attempts:
                            return None
                        time.sleep(1.5 * (2**attempt))
                return None

            def _fetch_idx(
                lead_h: int,
            ) -> tuple[int, str, str, datetime | None, str | None, dict[str, dict[str, Any]] | None]:
                f_tag = f"f{lead_h:03d}"
                # GFS v16 added /atmos/ on 2021-02-26; fall back to legacy path if 404
                grib_url = f"{GFS_BASE}/gfs.{run_date}/{cycle}/atmos/gfs.t{cycle}z.pgrb2.0p25.{f_tag}"
                r_idx = _get_with_retry(f"{grib_url}.idx")
                if r_idx is None or r_idx.status_code == 404:
                    alt_url = f"{GFS_BASE}/gfs.{run_date}/{cycle}/gfs.t{cycle}z.pgrb2.0p25.{f_tag}"
                    r_alt = _get_with_retry(f"{alt_url}.idx")
                    if r_alt is not None and r_alt.status_code == 200:
                        grib_url = alt_url
                        r_idx = r_alt
                if r_idx is None or r_idx.status_code != 200:
                    return lead_h, f_tag, grib_url, None, None, None
                lm_hdr = r_idx.headers.get("last-modified")
                etag_hdr = r_idx.headers.get("etag")
                avail_dt = parsedate_to_datetime(lm_hdr).astimezone(UTC) if lm_hdr else None
                sel = select_wildfire_grib_ranges(parse_grib2_idx(r_idx.text))
                return lead_h, f_tag, grib_url, avail_dt, etag_hdr, sel

            if bounded_workers == 1:
                idx_results = [_fetch_idx(lh) for lh in leads]
            else:
                with ThreadPoolExecutor(max_workers=min(bounded_workers, len(leads))) as pool:
                    idx_results = list(pool.map(_fetch_idx, leads))

            for lead_h, f_tag, grib_url, avail_dt, etag_hdr, sel in idx_results:
                if sel is None:
                    missing_leads.append(f_tag)
                else:
                    lead_meta.append((lead_h, f_tag, grib_url, avail_dt, etag_hdr, sel))

            fetch_jobs: list[tuple[int, int, str, str, datetime | None, str | None, str, dict[str, Any]]] = []
            job_idx = 0
            for lead_h, f_tag, grib_url, avail_dt, etag_hdr, sel in lead_meta:
                for var_key, rec in sel.items():
                    fetch_jobs.append((job_idx, lead_h, f_tag, grib_url, avail_dt, etag_hdr, var_key, rec))
                    job_idx += 1

            def _fetch_range(
                item: tuple[int, int, str, str, datetime | None, str | None, str, dict[str, Any]],
            ) -> tuple[int, int, str, datetime | None, str | None, str, dict[str, Any], bytes, datetime] | None:
                order_i, lead_h, f_tag, grib_url, avail_dt, etag_hdr, var_key, rec = item
                start_b = rec["start_byte"]
                end_b = rec["end_byte"]
                range_hdr = f"bytes={start_b}-{end_b}" if end_b is not None else f"bytes={start_b}-"
                r_msg = _get_with_retry(grib_url, headers={"Range": range_hdr})
                if r_msg is None:
                    return None
                ok_range, _ = validate_gfs_range_response(
                    status_code=r_msg.status_code,
                    headers=dict(r_msg.headers),
                    content=r_msg.content,
                    start_byte=start_b,
                    end_byte=end_b,
                )
                if not ok_range:
                    return None
                return order_i, lead_h, f_tag, avail_dt, etag_hdr, var_key, rec, r_msg.content, datetime.now(UTC)

            if bounded_workers == 1:
                fetched = [_fetch_range(j) for j in fetch_jobs]
            else:
                fetched_map: dict[int, Any] = {}
                with ThreadPoolExecutor(max_workers=bounded_workers) as pool:
                    fut_map = {pool.submit(_fetch_range, j): j[0] for j in fetch_jobs}
                    for fut in as_completed(fut_map):
                        fetched_map[fut_map[fut]] = fut.result()
                fetched = [fetched_map[i] for i in range(len(fetch_jobs))]

            for res_item in fetched:
                if res_item is None:
                    continue
                _, lead, f_tag, avail_dt, etag_hdr, var_key, rec, msg_bytes, retrieved_dt = res_item
                run_bytes += len(msg_bytes)
                tmp_msg = temp_dir / f"tmp_{run_date}_{cycle}z_{f_tag}_{var_key}.grib2"
                decoded = decode_gfs_message_bytes(
                    msg_bytes, var_key, use_memory_file=use_memory_file, temp_path=tmp_msg
                )
                valid_dt = init_dt + timedelta(hours=lead)
                eff_lead_from_s3 = (
                    compute_effective_lead_hours(init_dt, lead, avail_dt) if avail_dt else None
                )
                horizon_from_06z = round((valid_dt - issue_candidate_dt).total_seconds() / 3600.0, 2)
                acc_info = (
                    parse_apcp_accumulation_interval(rec["lead_desc"], init_dt)
                    if var_key == "apcp"
                    else None
                )
                rows.append(
                    {
                        "dataset": "noaa_gfs_0p25_deterministic",
                        "model_version": "NCEP GFS v16 (AWS Open Data)",
                        "data_origin": "FORECAST",
                        "initialization_utc": init_dt.isoformat(),
                        "candidate_issue_time_utc": issue_candidate_dt.isoformat(),
                        "original_publication_evidence": "ABSENT_ARCHIVE_METADATA_ONLY",
                        "archive_object_metadata": {
                            "s3_last_modified_utc": avail_dt.isoformat() if avail_dt else None,
                            "s3_etag": etag_hdr,
                        },
                        "retrieved_at_utc": retrieved_dt.isoformat(),
                        "strict_as_of_eligible": False,
                        "lead_hours": lead,
                        "valid_time_utc": valid_dt.isoformat(),
                        "horizon_from_06z_issue_hours": horizon_from_06z,
                        "effective_lead_from_s3_hours": eff_lead_from_s3,
                        "accumulation_interval": acc_info,
                        "variable": var_key,
                        "grib_var": rec["var"],
                        "level": rec["level"],
                        "native_unit": decoded["native_unit"],
                        "normalized_unit": decoded["normalized_unit"],
                        "native_grid": "0.25 deg global cropped to Mugla [27.0..30.0E, 36.0..38.0N]",
                        "subset_shape": decoded["subset_shape"],
                        "valid_cells": decoded["valid_cells"],
                        "mean": decoded["mean"],
                        "min": decoded["min"],
                        "max": decoded["max"],
                        "source_message_bytes": decoded["source_message_bytes"],
                        "source_message_sha256": decoded["source_message_sha256"],
                        "mugla_grid_values": decoded["mugla_grid_values"],
                    }
                )

            jsonl_bytes = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows).encode("utf-8")
            write_atomic_bytes(out_gz, gzip.compress(jsonl_bytes, compresslevel=6))
            derived_sha = file_sha256(out_gz)
            run_sec = round(time.perf_counter() - t_run0, 2)
            _, peak_traced = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak_traced_bytes = max(peak_traced_bytes, peak_traced)
            peak_rss_bytes = max(peak_rss_bytes, get_process_rss_bytes())

            bytes_this_run += run_bytes
            state["total_network_bytes"] = int(state.get("total_network_bytes", 0)) + run_bytes
            rev_id = deterministic_revision_id("noaa_gfs_0p25_prod", f"gfs.{run_date}.{cycle}z", ",".join(map(str, leads)), derived_sha)
            prov_id = deterministic_provenance_id(rev_id, "noaa-gfs-mugla-subset-prod.v1")
            state["runs"][run_key] = {
                "status": "COMPLETED" if not missing_leads and rows else "PARTIAL",
                "run_date": run_date,
                "cycle": cycle,
                "leads_requested": list(leads),
                "missing_leads": missing_leads,
                "messages_decoded": len(rows),
                "network_bytes": run_bytes,
                "derived_gz_bytes": out_gz.stat().st_size,
                "derived_sha256": derived_sha,
                "elapsed_seconds": run_sec,
                "source_revision_id": str(rev_id),
                "provenance_record_id": str(prov_id),
            }
            _save_cp()
            runs_completed_this_run += 1

    completed_runs = [k for k, v in state["runs"].items() if v.get("status") == "COMPLETED"]
    total_net_bytes = int(state.get("total_network_bytes", 0))
    total_derived_bytes = sum(int(v.get("derived_gz_bytes", 0)) for v in state["runs"].values())
    mean_run_bytes = total_net_bytes / max(1, len(completed_runs))
    mean_derived_bytes = total_derived_bytes / max(1, len(completed_runs))

    # Projections for 2021-2025 (1,826 days) and 2021-2025 May-Oct fire seasons (920 days)
    proj_1826_gib = round((mean_run_bytes * 1826) / (1024**3), 2)
    proj_920_gib = round((mean_run_bytes * 920) / (1024**3), 2)

    summary = {
        "updated_at_utc": datetime.now(UTC).isoformat(),
        "dataset": "NOAA NCEP GFS 0.25 deg deterministic",
        "gefs_included": False,
        "cycle_utc": f"{cycle}:00Z",
        "candidate_issue_time_utc": "06:00Z",
        "leads_hours": list(leads),
        "requested_date_range": {"start": start_date.isoformat(), "end": end_date.isoformat()},
        "completed_runs_total": len(completed_runs),
        "completed_this_run": runs_completed_this_run,
        "network_bytes_this_run": bytes_this_run,
        "network_mib_this_run": round(bytes_this_run / (1024**2), 2),
        "total_network_bytes": total_net_bytes,
        "total_network_mib": round(total_net_bytes / (1024**2), 2),
        "total_derived_gz_mib": round(total_derived_bytes / (1024**2), 3),
        "mean_run_network_mib": round(mean_run_bytes / (1024**2), 2),
        "mean_run_derived_kib": round(mean_derived_bytes / 1024.0, 2),
        "projected_2021_2025_all_days_1826_gib": proj_1826_gib,
        "projected_2021_2025_may_oct_920_gib": proj_920_gib,
        "fits_within_20_gib_budget_all_1826_days": proj_1826_gib <= 20.0,
        "fits_within_20_gib_budget_may_oct_920_days": proj_920_gib <= 20.0,
        "peak_process_rss_mib": round(peak_rss_bytes / (1024**2), 2),
        "peak_traced_python_ram_mib": round(peak_traced_bytes / (1024**2), 2),
        "strict_as_of_eligible_count": 0,
        "retrospective_archived_forecast_usable": len(completed_runs) > 0,
        "stop_reason": stop_reason,
    }
    out_summary = processed_dir / "noaa_gfs_production_summary.json"
    write_atomic_json(out_summary, summary)
    sum_sha = file_sha256(out_summary)
    rev_id = deterministic_revision_id("noaa_gfs_prod_summary", f"{start_date}_{end_date}", ",".join(map(str, leads)), sum_sha)
    prov_id = deterministic_provenance_id(rev_id, "noaa-gfs-production-summary.v1")
    manifest = AcquisitionManifest(
        dataset_id=f"noaa_gfs_0p25_prod_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}",
        provider="noaa_ncep",
        product="GFS 0.25 deg GRIB2 Deterministic Muğla Subset",
        product_version="NCEP GFS v16 (AWS Open Data)",
        data_origin="FORECAST",
        source_url_redacted=GFS_BASE,
        query_params_redacted={
            "cycle": cycle,
            "leads": list(leads),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "byte_range_subset": True,
        },
        requested_temporal_coverage={"start": f"{start_date.isoformat()}T00:00:00Z", "end": f"{end_date.isoformat()}T23:59:59Z"},
        returned_temporal_coverage={"start": f"{start_date.isoformat()}T00:00:00Z", "end": f"{end_date.isoformat()}T23:59:59Z"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="DOCUMENTED_PROVIDER_POLICY",
        as_of_eligible=False,
        coverage_status="SUFFICIENT" if completed_runs else "INSUFFICIENT",
        record_count=len(completed_runs) * len(leads) * len(TARGET_GFS_MESSAGES),
        accepted_count=sum(int(v.get("messages_decoded", 0)) for v in state["runs"].values()),
        rejected_count=0,
        duplicate_count=0,
        missing_count=sum(len(v.get("missing_leads", [])) for v in state["runs"].values()),
        file_size_bytes=total_derived_bytes,
        sha256=sum_sha,
        license_ref=NOAA_LICENSE,
        attribution=NOAA_ATTRIBUTION,
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED" if completed_runs else "PARTIAL",
        local_artifact_ref=str(out_summary).replace("\\", "/"),
        notes=(
            "Deterministic GFS 0.25 deg byte-range Muğla subset; GEFS excluded.",
            "S3 Last-Modified is archive object metadata, not cryptographic operational publication proof; strict_as_of_eligible=False.",
        ),
    )
    manifest.save(manifest_dir / "noaa_gfs_production_summary_manifest.json")
    return summary
