"""Multi-year NASA FIRMS VIIRS Standard Archive acquisition and scientific inventory."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
import gzip
import json
from pathlib import Path
import time
from typing import Any
from urllib.parse import urlparse

import httpx

from afet360_api.operational.firms_catalog import (
    ATTRIBUTION as FIRMS_ATTRIBUTION,
    FirmsSourceId,
    LICENSE as FIRMS_LICENSE,
    PilotBbox,
    VIIRS_SOURCES,
)
from afet360_api.operational.nasa_firms import (
    AREA_BASE_URL,
    NormalizedHotspot,
    parse_firms_csv,
    redact_firms_url,
)

from .catalog import (
    ALLOWED_WILDFIRE_HOSTS,
    CANDIDATE_END_DATE,
    CANDIDATE_START_DATE,
    PHASE_4A_BUDGET,
    PRIMARY_GRID_M,
    SENSITIVITY_GRID_M,
    ResourceBudget,
)
from .grid import MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    AcquisitionStatus,
    CheckpointLedger,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_bytes,
    write_atomic_json,
)

# Verified live via FIRMS Data Availability API (2026-11-26)
STANDARD_ARCHIVE_WINDOWS: dict[FirmsSourceId, tuple[date, date]] = {
    "VIIRS_SNPP_SP": (date(2018, 1, 1), date(2025, 12, 31)),
    "VIIRS_NOAA20_SP": (date(2018, 4, 1), date(2025, 12, 31)),
    "VIIRS_NOAA21_SP": (date(2023, 3, 1), date(2025, 12, 31)),
}

# Safe WGS84 bbox derived from actual Muğla AOI v1 geometry bounds
# (27.118267, 36.2350456, 29.7932051, 37.6017545) with ~0.02-0.05 deg safety margin
MUGLA_AOI_SAFE_BBOX = PilotBbox(
    bbox_id="mugla-pilot-bbox",
    label="Muğla AOI v1 safe enclosing request bbox (membership checked separately against AOI polygon)",
    west=27.1,
    south=36.2,
    east=29.8,
    north=37.65,
)


@dataclass(frozen=True)
class ChunkWindow:
    source_id: FirmsSourceId
    start_date: date
    day_range: int

    @property
    def chunk_key(self) -> str:
        return f"{self.source_id}:{self.start_date.isoformat()}:{self.day_range}d"

    @property
    def end_date_inclusive(self) -> date:
        return self.start_date + timedelta(days=self.day_range - 1)


def build_five_day_windows(
    source_id: FirmsSourceId, start_date: date, end_date: date
) -> list[ChunkWindow]:
    if end_date < start_date:
        raise ValueError("end_date must be >= start_date")
    windows: list[ChunkWindow] = []
    cur = start_date
    while cur <= end_date:
        remaining = (end_date - cur).days + 1
        step = min(5, remaining)
        windows.append(ChunkWindow(source_id=source_id, start_date=cur, day_range=step))
        cur += timedelta(days=step)
    return windows


def _hotspot_to_record(
    h: NormalizedHotspot,
    *,
    ctx: MuglaSpatialContext,
    acquisition_id: str,
    source_revision_id: str,
    provenance_record_id: str,
) -> dict[str, Any]:
    lon, lat = h.location.coordinates
    inside_aoi, primary_cell = ctx.assign_cell(lon, lat, PRIMARY_GRID_M)
    _, sens_cell = ctx.assign_cell(lon, lat, SENSITIVITY_GRID_M)
    return {
        "external_id": h.external_id,
        "source_id": h.source_id,
        "product": VIIRS_SOURCES[h.source_id].product_id,
        "product_family": VIIRS_SOURCES[h.source_id].product_family,
        "product_version": h.product_version,
        "satellite": h.satellite,
        "sensor": h.instrument,
        "latitude": lat,
        "longitude": lon,
        "acq_date": h.observed_at.strftime("%Y-%m-%d"),
        "acq_time": h.observed_at.strftime("%H%M"),
        "observed_at_utc": h.observed_at.isoformat(),
        "bright_ti4_k": h.bright_ti4_k,
        "bright_ti5_k": h.bright_ti5_k,
        "frp_mw": h.frp_mw,
        "raw_confidence": h.raw_confidence,
        "confidence": h.confidence_class,
        "daynight": h.daynight,
        "scan_km": h.scan_km,
        "track_km": h.track_km,
        "anomaly_type": h.anomaly_type,
        "aoi_membership": "INSIDE_AOI" if inside_aoi else "OUTSIDE_AOI_IN_BBOX",
        "primary_cell_key": primary_cell.cell_key if primary_cell else None,
        "sensitivity_cell_key": sens_cell.cell_key if sens_cell else None,
        "coverage_status": "UNKNOWN",
        "as_of_eligible": False,
        "historical_acquisition_id": acquisition_id,
        "source_revision_id": source_revision_id,
        "provenance_record_id": provenance_record_id,
    }


def _fetch_firms_chunk(
    window: ChunkWindow,
    *,
    map_key: str,
    budget: ResourceBudget,
) -> tuple[ChunkWindow, bytes, datetime]:
    bbox = MUGLA_AOI_SAFE_BBOX
    url = (
        f"{AREA_BASE_URL}/{map_key}/{window.source_id}/"
        f"{bbox.api_param()}/{window.day_range}/{window.start_date.isoformat()}"
    )
    host = urlparse(url).hostname or ""
    if host not in ALLOWED_WILDFIRE_HOSTS:
        raise ValueError(f"Host not allowlisted: {host}")

    last_err: Exception | None = None
    for attempt in range(1, max(budget.max_retries, 6) + 1):
        try:
            with httpx.Client(
                timeout=httpx.Timeout(
                    connect=budget.connect_timeout_s,
                    read=budget.read_timeout_s,
                    write=10.0,
                    pool=10.0,
                ),
                follow_redirects=False,
                verify=True,
            ) as client:
                resp = client.get(url)
                if resp.status_code in {400, 429}:
                    # FIRMS returns 400/429 when 5,000 transactions/10-min rolling quota is reached
                    time.sleep(65.0)
                    raise RuntimeError(f"HTTP {resp.status_code} quota/rate limited")
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                body = resp.content
                if len(body) > budget.max_single_download_bytes:
                    raise RuntimeError("Response exceeded single-file download budget")
                return window, body, datetime.now(UTC)
        except Exception as exc:
            last_err = exc
            if attempt < max(budget.max_retries, 6):
                if "quota/rate limited" not in str(exc):
                    time.sleep(min(2.0 * attempt, 8.0))
    raise RuntimeError(
        f"Failed FIRMS chunk {window.chunk_key} after retries: {last_err}"
    )


def acquire_viirs_standard_archive(
    *,
    map_key: str,
    ctx: MuglaSpatialContext,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    sources: dict[FirmsSourceId, tuple[date, date]] | None = None,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Acquire, validate, deduplicate, and inventory multi-year VIIRS Standard Archive."""
    if not map_key:
        raise ValueError("NASA FIRMS MAP_KEY is required for live acquisition")

    target_sources = sources or STANDARD_ARCHIVE_WINDOWS
    bbox = MUGLA_AOI_SAFE_BBOX
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    ledger = CheckpointLedger(raw_dir / "firms_checkpoint.json")
    all_windows: list[ChunkWindow] = []
    for src, (s_dt, e_dt) in target_sources.items():
        all_windows.extend(build_five_day_windows(src, s_dt, e_dt))

    pending = [w for w in all_windows if not ledger.is_done(w.chunk_key)]
    failed_chunks: list[str] = []

    if pending:
        # Polite concurrency=2 with periodic quota check to respect 5,000 tx / 10-min rolling window
        with ThreadPoolExecutor(max_workers=min(2, budget.max_concurrency)) as pool:
            futures = {
                pool.submit(_fetch_firms_chunk, w, map_key=map_key, budget=budget): w
                for w in pending
            }
            for fut in as_completed(futures):
                w = futures[fut]
                try:
                    _, body, retrieved_at = fut.result()
                    parsed = parse_firms_csv(
                        body,
                        source_id=w.source_id,
                        bbox=bbox,
                        retrieved_at=retrieved_at,
                    )
                    chunk_file = (
                        raw_dir
                        / w.source_id
                        / f"{w.start_date.year}"
                        / f"{w.start_date.isoformat()}_{w.day_range}d.csv.gz"
                    )
                    compressed = gzip.compress(body, compresslevel=6)
                    write_atomic_bytes(chunk_file, compressed)
                    ledger.mark_done(
                        w.chunk_key,
                        {
                            "file": str(chunk_file).replace("\\", "/"),
                            "raw_bytes": len(body),
                            "gz_bytes": len(compressed),
                            "accepted": parsed.accepted_count,
                            "rejected": parsed.rejected_count,
                            "duplicates": parsed.duplicate_count,
                            "retrieved_at": retrieved_at.isoformat(),
                        },
                    )
                except Exception as exc:
                    ledger.mark_failed(w.chunk_key, str(exc)[:200])
                    failed_chunks.append(w.chunk_key)

    # Rebuild normalized, deduplicated multi-year archive deterministically from raw chunks
    seen_ids: set[tuple[str, str]] = set()
    records: list[dict[str, Any]] = []
    total_rejected = 0
    total_duplicates = 0
    total_raw_bytes = 0
    per_source_stats: dict[str, dict[str, Any]] = {}

    for src, (s_dt, e_dt) in target_sources.items():
        src_windows = build_five_day_windows(src, s_dt, e_dt)
        src_records: list[dict[str, Any]] = []
        src_rejected = 0
        src_dups = 0
        src_completed_windows = 0
        src_raw_bytes = 0
        src_rev_id = deterministic_revision_id(
            "firms_viirs_multiyear_2018_2025",
            src,
            f"{s_dt.isoformat()}_{e_dt.isoformat()}",
            "pending",
        )
        src_prov_id = deterministic_provenance_id(src_rev_id, "firms-multiyear-normalization.v1")
        acq_id = f"phase4a-viirs-{src.lower()}-{s_dt.year}-{e_dt.year}"

        for w in src_windows:
            meta = ledger.completed.get(w.chunk_key)
            if not meta:
                continue
            src_completed_windows += 1
            p = Path(meta["file"])
            if not p.is_file():
                continue
            body = gzip.decompress(p.read_bytes())
            src_raw_bytes += len(body)
            total_raw_bytes += len(body)
            retrieved_at = datetime.fromisoformat(meta["retrieved_at"])
            parsed = parse_firms_csv(
                body, source_id=src, bbox=bbox, retrieved_at=retrieved_at
            )
            src_rejected += parsed.rejected_count
            total_rejected += parsed.rejected_count
            src_dups += parsed.duplicate_count
            total_duplicates += parsed.duplicate_count
            for h in parsed.hotspots:
                # Key includes source_id + external_id so distinct satellites are NEVER collapsed
                key = (src, h.external_id)
                if key in seen_ids:
                    src_dups += 1
                    total_duplicates += 1
                    continue
                seen_ids.add(key)
                rec = _hotspot_to_record(
                    h,
                    ctx=ctx,
                    acquisition_id=acq_id,
                    source_revision_id=str(src_rev_id),
                    provenance_record_id=str(src_prov_id),
                )
                src_records.append(rec)
                records.append(rec)

        src_records.sort(key=lambda r: (r["observed_at_utc"], r["external_id"]))
        out_gz = processed_dir / f"{src.lower()}_2018_2025.jsonl.gz"
        jsonl_bytes = "".join(
            json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
            for r in src_records
        ).encode("utf-8")
        write_atomic_bytes(out_gz, gzip.compress(jsonl_bytes, compresslevel=6))
        digest = file_sha256(out_gz)

        final_rev_id = deterministic_revision_id(
            "firms_viirs_multiyear_2018_2025",
            src,
            f"{s_dt.isoformat()}_{e_dt.isoformat()}",
            digest,
        )
        final_prov_id = deterministic_provenance_id(
            final_rev_id, "firms-multiyear-normalization.v1"
        )
        redacted_url = redact_firms_url(
            f"{AREA_BASE_URL}/PLACEHOLDERKEY123/{src}/{bbox.api_param()}/5/{s_dt.isoformat()}"
        )
        obs_dates = sorted({r["acq_date"] for r in src_records})
        status: AcquisitionStatus = (
            "COMPLETED"
            if src_completed_windows == len(src_windows) and len(src_records) > 0
            else "EMPTY_VALID"
            if src_completed_windows == len(src_windows) and len(src_records) == 0
            else "PARTIAL"
        )
        manifest = AcquisitionManifest(
            dataset_id=f"firms_{src.lower()}_2018_2025",
            provider="nasa_firms",
            product=src,
            product_version="Collection 2 Standard",
            data_origin="OBSERVED",
            source_url_redacted=redacted_url,
            query_params_redacted={
                "bbox": bbox.api_param(),
                "day_range_per_chunk": 5,
                "windows_requested": len(src_windows),
                "windows_completed": src_completed_windows,
            },
            requested_temporal_coverage={
                "start": s_dt.isoformat(),
                "end": e_dt.isoformat(),
            },
            returned_temporal_coverage={
                "start": obs_dates[0] if obs_dates else None,
                "end": obs_dates[-1] if obs_dates else None,
            },
            retrieved_at=datetime.now(UTC),
            publication_evidence="UNKNOWN",
            as_of_eligible=False,
            coverage_status="UNKNOWN",
            record_count=len(src_records) + src_rejected + src_dups,
            accepted_count=len(src_records),
            rejected_count=src_rejected,
            duplicate_count=src_dups,
            missing_count=len(src_windows) - src_completed_windows,
            file_size_bytes=out_gz.stat().st_size,
            sha256=digest,
            license_ref=FIRMS_LICENSE,
            attribution=FIRMS_ATTRIBUTION,
            source_revision_id=final_rev_id,
            provenance_record_id=final_prov_id,
            acquisition_status=status,
            local_artifact_ref=str(out_gz).replace("\\", "/"),
            notes=(
                "Standard Archive only (separate from NRT).",
                "Cross-satellite concurrent observations preserved without collapsing.",
                "ObservationCoverage remains UNKNOWN; no negative labels generated.",
            ),
        )
        manifest.save(manifest_dir / f"firms_{src.lower()}_manifest.json")
        per_source_stats[src] = {
            "windows_requested": len(src_windows),
            "windows_completed": src_completed_windows,
            "accepted": len(src_records),
            "rejected": src_rejected,
            "duplicates": src_dups,
            "raw_uncompressed_bytes": src_raw_bytes,
            "processed_gz_bytes": out_gz.stat().st_size,
            "sha256": digest,
            "status": status,
        }

    inventory = compute_thermal_inventory(records, total_rejected=total_rejected, total_duplicates=total_duplicates)
    inventory["per_source"] = per_source_stats
    inventory["failed_chunks"] = failed_chunks
    inventory["candidate_period"] = {
        "start": CANDIDATE_START_DATE.isoformat(),
        "end": CANDIDATE_END_DATE.isoformat(),
    }
    write_atomic_json(processed_dir / "viirs_multiyear_inventory.json", inventory)
    return inventory


def compute_thermal_inventory(
    records: list[dict[str, Any]],
    *,
    total_rejected: int = 0,
    total_duplicates: int = 0,
) -> dict[str, Any]:
    """Compute multi-year thermal detection inventory (NOT independent fire event counts)."""
    by_year: Counter[str] = Counter()
    by_year_inside_aoi: Counter[str] = Counter()
    by_month: Counter[str] = Counter()
    by_platform: Counter[str] = Counter()
    by_product: Counter[str] = Counter()
    by_confidence: Counter[str] = Counter()
    by_daynight: Counter[str] = Counter()
    by_aoi: Counter[str] = Counter()
    by_year_product: dict[str, Counter[str]] = {}
    unique_days_all: set[str] = set()
    unique_days_aoi: set[str] = set()
    unique_days_by_year: dict[str, set[str]] = {}
    primary_cells_hit: set[str] = set()
    sensitivity_cells_hit: set[str] = set()
    primary_cells_by_year: dict[str, set[str]] = {}
    fire_season_count = 0  # May-Oct
    off_season_count = 0  # Nov-Apr

    for r in records:
        yr = r["acq_date"][:4]
        mo = r["acq_date"][5:7]
        by_year[yr] += 1
        by_month[mo] += 1
        by_platform[r["satellite"]] += 1
        by_product[r["product"]] += 1
        by_confidence[r["confidence"]] += 1
        by_daynight[r["daynight"]] += 1
        by_aoi[r["aoi_membership"]] += 1
        by_year_product.setdefault(yr, Counter())[r["product"]] += 1
        unique_days_all.add(r["acq_date"])
        unique_days_by_year.setdefault(yr, set()).add(r["acq_date"])
        if int(mo) in {5, 6, 7, 8, 9, 10}:
            fire_season_count += 1
        else:
            off_season_count += 1
        if r["aoi_membership"] == "INSIDE_AOI":
            by_year_inside_aoi[yr] += 1
            unique_days_aoi.add(r["acq_date"])
            if r["primary_cell_key"]:
                primary_cells_hit.add(r["primary_cell_key"])
                primary_cells_by_year.setdefault(yr, set()).add(r["primary_cell_key"])
            if r["sensitivity_cell_key"]:
                sensitivity_cells_hit.add(r["sensitivity_cell_key"])

    return {
        "scientific_note": (
            "Counts represent satellite thermal anomaly detections, NOT independent fire events "
            "or confirmed ignitions. Cross-satellite detections are preserved separately."
        ),
        "total_detections_bbox": len(records),
        "total_detections_inside_aoi": by_aoi.get("INSIDE_AOI", 0),
        "total_detections_outside_aoi_in_bbox": by_aoi.get("OUTSIDE_AOI_IN_BBOX", 0),
        "rejected_count": total_rejected,
        "duplicate_count": total_duplicates,
        "unique_acquisition_days_bbox": len(unique_days_all),
        "unique_acquisition_days_inside_aoi": len(unique_days_aoi),
        "fire_season_may_oct_detections": fire_season_count,
        "off_season_nov_apr_detections": off_season_count,
        "primary_grid_cells_with_detections": len(primary_cells_hit),
        "primary_grid_cells_total": 229,
        "sensitivity_grid_cells_with_detections": len(sensitivity_cells_hit),
        "sensitivity_grid_cells_total": 813,
        "by_year_bbox": dict(sorted(by_year.items())),
        "by_year_inside_aoi": dict(sorted(by_year_inside_aoi.items())),
        "unique_days_by_year": {
            y: len(ds) for y, ds in sorted(unique_days_by_year.items())
        },
        "primary_cells_hit_by_year": {
            y: len(cs) for y, cs in sorted(primary_cells_by_year.items())
        },
        "by_year_and_product": {
            y: dict(sorted(c.items())) for y, c in sorted(by_year_product.items())
        },
        "by_month": dict(sorted(by_month.items())),
        "by_platform": dict(sorted(by_platform.items())),
        "by_product": dict(sorted(by_product.items())),
        "by_confidence": dict(sorted(by_confidence.items())),
        "by_daynight": dict(sorted(by_daynight.items())),
        "by_aoi_membership": dict(sorted(by_aoi.items())),
    }
