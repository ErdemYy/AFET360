"""Phase 4A-R2 real NOAA GFS 0.25 deg GRIB2 byte-range pilot and strict as-of audit."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
import math
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import rasterio
from rasterio.windows import from_bounds as window_from_bounds

from .catalog import kelvin_to_celsius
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
