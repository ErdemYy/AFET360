"""Resumable, budgeted EQ-2 historical earthquake catalogue acquisition & quality reporting.

- Single-worker, rate-limited, strict-TLS, bounded network (250 MiB) and disk (1 GiB).
- Fixed acquisition cutoff_at timestamp prevents silent snapshot drift across resumes.
- Supports USGS (net=us public domain; third-party contributors fail-closed excluded),
  EMSC (CC BY 4.0), and ISC (compact FDSN text 'isc-bulletin-text-v1' for multi-year
  coverage + QuakeML XML 'isc-bulletin-quakeml-v1' for detailed reference validation).
- Automatic scheduler remains DISABLED.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import time
from typing import Any, Literal

import httpx

from afet360_api.science.spatial import BoundingBox

from .client import EarthquakeHttpClient
from .contracts import (
    AOI_BY_KEY,
    ISC_LICENSE_URL,
    EarthquakeProviderRecord,
    ReviewStatus,
    RightsStatus,
)
from .emsc import fetch_emsc_catalog
from .isc import ISC_BASE_URL, fetch_isc_bulletin
from .reconciliation import ReconciliationResult
from .storage import may_persist_record
from .usgs import ParseResult, ProviderFetchBatch, fetch_usgs_catalog

DEFAULT_CUTOFF_AT = datetime(2026, 11, 27, 16, 0, 0, tzinfo=UTC)
DEFAULT_NETWORK_BUDGET_BYTES = 250 * 1024 * 1024  # 250 MiB
DEFAULT_DISK_BUDGET_BYTES = 1024 * 1024 * 1024  # 1 GiB
ISC_TEXT_PRODUCT_ID = "isc-bulletin-text-v1"
ISC_TEXT_PARSER_VERSION = "eq2.isc.fdsn.text.v1"
ISC_TEXT_ALLOWED_MEDIA = ("text/plain",)


def _opt_float(raw: str) -> float | None:
    s = raw.strip()
    if not s:
        return None
    try:
        val = float(s)
        return val if isfinite(val) else None
    except ValueError:
        return None


def _parse_iso_utc(raw: str) -> datetime | None:
    s = raw.strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def parse_isc_text(body: bytes, *, retrieved_at: datetime) -> ParseResult:
    """Parse ISC FDSN pipe-delimited text format (compact multi-year product).

    Explicitly leaves fields absent in FDSN text (depth_fixed, uncertainties,
    station_count, azimuthal_gap_deg, rms_residual_s, alternative origins) as None.
    Never fabricates missing quality metadata.
    """
    lines = body.decode("utf-8", errors="replace").splitlines()
    records: list[EarthquakeProviderRecord] = []
    invalid_count = 0
    raw_count = 0

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        raw_count += 1
        parts = stripped.split("|")
        if len(parts) < 13:
            invalid_count += 1
            continue
        try:
            ext_id = parts[0].strip()
            origin_time = _parse_iso_utc(parts[1])
            lat = _opt_float(parts[2])
            lon = _opt_float(parts[3])
            depth_km = _opt_float(parts[4])
            author = parts[5].strip() or "ISC"
            catalog = parts[6].strip() or None
            contributor = parts[7].strip() or None
            contributor_id = parts[8].strip() or None
            mag_type = parts[9].strip() or None
            mag = _opt_float(parts[10])
            mag_author = parts[11].strip() or None
            place = parts[12].strip()[:250] or None
            ev_type = (
                parts[13].strip()
                if len(parts) > 13 and parts[13].strip()
                else "earthquake"
            )

            if not ext_id or origin_time is None or lat is None or lon is None:
                raise ValueError("Missing ISC text required field")

            rec = EarthquakeProviderRecord(
                provider="isc",
                product_id=ISC_TEXT_PRODUCT_ID,
                provider_event_id=ext_id,
                origin_time=origin_time,
                latitude=lat,
                longitude=lon,
                depth_km=depth_km,
                depth_fixed=None,  # Not available in compact FDSN text format
                magnitude=mag,
                magnitude_type=mag_type,
                magnitude_uncertainty=None,  # Not available in compact FDSN text
                horizontal_uncertainty_km=None,
                vertical_uncertainty_km=None,
                origin_time_uncertainty_s=None,
                event_type=ev_type,
                review_status=ReviewStatus.REVIEWED
                if author == "ISC"
                else ReviewStatus.UNKNOWN,
                station_count=None,
                azimuthal_gap_deg=None,
                rms_residual_s=None,
                source_agency=author,
                place=place,
                published_at=None,
                updated_at=None,
                retrieved_at=retrieved_at,
                alternative_origins_count=None,
                alternative_magnitudes=(),
                raw_payload={
                    "format": "fdsn-text",
                    "author": author,
                    "catalog": catalog,
                    "contributor": contributor,
                    "contributor_id": contributor_id,
                    "mag_author": mag_author,
                },
                license_ref=ISC_LICENSE_URL,
                attribution="International Seismological Centre (ISC), https://doi.org/10.31905/D808B830",
                rights_status=RightsStatus.ACADEMIC_CITATION_REQUIRED,
            )
            records.append(rec)
        except (ValueError, TypeError):
            invalid_count += 1

    return ParseResult(
        records=tuple(records),
        invalid_count=invalid_count,
        raw_count=raw_count,
    )


async def fetch_isc_text_catalog(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
) -> ProviderFetchBatch:
    if end <= start:
        raise ValueError("end must be after start")
    params: dict[str, str] = {
        "format": "text",
        "starttime": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
        "minlongitude": str(bbox.west),
        "maxlongitude": str(bbox.east),
        "minlatitude": str(bbox.south),
        "maxlatitude": str(bbox.north),
    }
    if min_magnitude is not None:
        params["minmagnitude"] = str(min_magnitude)
    if max_magnitude is not None:
        params["maxmagnitude"] = str(max_magnitude)

    url = httpx.URL(ISC_BASE_URL, params=params)
    resp = await client.get("isc", url, allowed_media=ISC_TEXT_ALLOWED_MEDIA)
    if resp.status_code == 204 or not resp.body:
        empty_hash = sha256(b"").hexdigest()
        return ProviderFetchBatch(
            provider="isc",
            product_id=ISC_TEXT_PRODUCT_ID,
            responses=(resp,),
            records=(),
            downloaded_count=0,
            invalid_count=0,
            normalized_sha256=empty_hash,
        )
    parsed = parse_isc_text(resp.body, retrieved_at=resp.retrieved_at)
    norm_hash = sha256(
        "\n".join(r.content_checksum for r in parsed.records).encode("utf-8")
    ).hexdigest()
    return ProviderFetchBatch(
        provider="isc",
        product_id=ISC_TEXT_PRODUCT_ID,
        responses=(resp,),
        records=parsed.records,
        downloaded_count=parsed.raw_count,
        invalid_count=parsed.invalid_count,
        normalized_sha256=norm_hash,
    )


@dataclass(frozen=True)
class HistoricalBatchSpec:
    batch_id: str
    provider: Literal["usgs", "emsc", "isc"]
    product_mode: Literal["default", "isc_text", "isc_quakeml"]
    aoi_code: str
    start: datetime
    end: datetime
    min_magnitude: float
    cutoff_at: datetime


def plan_yearly_batches(
    *,
    provider: Literal["usgs", "emsc", "isc"],
    aoi_code: str,
    start_year: int,
    end_year: int,
    min_magnitude: float,
    cutoff_at: datetime = DEFAULT_CUTOFF_AT,
    product_mode: Literal["default", "isc_text", "isc_quakeml"] = "default",
    chunk_years: int = 1,
) -> tuple[HistoricalBatchSpec, ...]:
    """Generate deterministic non-overlapping year-chunked batches capped at cutoff_at."""
    if aoi_code not in AOI_BY_KEY:
        raise ValueError(f"Unknown AOI: {aoi_code}")
    if start_year > end_year or chunk_years < 1:
        raise ValueError("Invalid year range or chunk size")
    batches: list[HistoricalBatchSpec] = []
    yr = start_year
    while yr <= end_year:
        chunk_end_yr = min(end_year, yr + chunk_years - 1)
        b_start = datetime(yr, 1, 1, 0, 0, 0, tzinfo=UTC)
        b_end = datetime(chunk_end_yr, 12, 31, 23, 59, 59, tzinfo=UTC)
        if b_end > cutoff_at:
            b_end = cutoff_at
        if b_start < b_end:
            bid = f"{provider}:{aoi_code}:{yr}-{chunk_end_yr}:m{min_magnitude}:{product_mode}"
            batches.append(
                HistoricalBatchSpec(
                    batch_id=bid,
                    provider=provider,
                    product_mode=product_mode,
                    aoi_code=aoi_code,
                    start=b_start,
                    end=b_end,
                    min_magnitude=min_magnitude,
                    cutoff_at=cutoff_at,
                )
            )
        yr = chunk_end_yr + 1
    return tuple(batches)


class HistoricalCheckpointStore:
    """Append-safe JSON checkpoint & NDJSON record store under .local/research/earthquake."""

    def __init__(self, base_dir: Path, snapshot_label: str) -> None:
        self.base_dir = base_dir
        self.snapshot_label = snapshot_label
        self.snapshot_dir = base_dir / snapshot_label
        self.checkpoint_path = self.snapshot_dir / "checkpoint.json"
        self.records_path = self.snapshot_dir / "provider_records.ndjson"
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if not self.checkpoint_path.is_file():
            return {
                "snapshot_label": self.snapshot_label,
                "cutoff_at": DEFAULT_CUTOFF_AT.isoformat(),
                "automatic_collection_enabled": False,
                "total_transfer_bytes": 0,
                "completed_batches": {},
                "truncated_batches": {},
                "failed_batches": {},
                "coverage_ledger": [],
            }
        loaded: dict[str, Any] = json.loads(
            self.checkpoint_path.read_text(encoding="utf-8")
        )
        loaded.setdefault("truncated_batches", {})
        loaded.setdefault("coverage_ledger", [])
        return loaded

    def save(self, state: dict[str, Any]) -> None:
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(self.checkpoint_path)

    def append_records(self, records: tuple[EarthquakeProviderRecord, ...]) -> int:
        if not records:
            return 0
        written = 0
        with self.records_path.open("a", encoding="utf-8") as fh:
            for rec in records:
                line = rec.model_dump_json() + "\n"
                fh.write(line)
                written += len(line.encode("utf-8"))
        return written

    def load_all_records(self) -> tuple[EarthquakeProviderRecord, ...]:
        if not self.records_path.is_file():
            return ()
        out: list[EarthquakeProviderRecord] = []
        with self.records_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if s:
                    out.append(EarthquakeProviderRecord.model_validate_json(s))
        return tuple(out)

    def disk_usage_bytes(self) -> int:
        if not self.snapshot_dir.is_dir():
            return 0
        return sum(
            p.stat().st_size for p in self.snapshot_dir.rglob("*") if p.is_file()
        )


async def run_historical_acquisition(
    client: EarthquakeHttpClient,
    store: HistoricalCheckpointStore,
    batches: tuple[HistoricalBatchSpec, ...],
    *,
    cutoff_at: datetime = DEFAULT_CUTOFF_AT,
    max_network_bytes: int = DEFAULT_NETWORK_BUDGET_BYTES,
    max_disk_bytes: int = DEFAULT_DISK_BUDGET_BYTES,
    max_requests: int = 200,
    wall_clock_seconds: float = 600.0,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute budgeted, resumable historical acquisition with per-batch checkpoints."""
    state = store.load()
    if (
        state.get("completed_batches")
        and state.get("cutoff_at") != cutoff_at.isoformat()
    ):
        raise ValueError(
            f"Cutoff mismatch: checkpoint locked at {state['cutoff_at']}, got {cutoff_at.isoformat()}"
        )
    state["cutoff_at"] = cutoff_at.isoformat()
    state["automatic_collection_enabled"] = False

    if dry_run:
        pending = [
            b.batch_id for b in batches if b.batch_id not in state["completed_batches"]
        ]
        return {
            "mode": "DRY_RUN",
            "cutoff_at": cutoff_at.isoformat(),
            "total_batches": len(batches),
            "already_completed": len(batches) - len(pending),
            "pending_batches": pending,
            "network_budget_bytes": max_network_bytes,
            "disk_budget_bytes": max_disk_bytes,
        }

    t0 = time.monotonic()
    requests_made = 0
    stopped_reason: str | None = None

    for spec in batches:
        if spec.batch_id in state["completed_batches"]:
            continue
        if state["total_transfer_bytes"] >= max_network_bytes:
            stopped_reason = "NETWORK_BUDGET_REACHED"
            break
        if store.disk_usage_bytes() >= max_disk_bytes:
            stopped_reason = "DISK_BUDGET_REACHED"
            break
        if requests_made >= max_requests:
            stopped_reason = "MAX_REQUESTS_REACHED"
            break
        if (time.monotonic() - t0) >= wall_clock_seconds:
            stopped_reason = "WALL_CLOCK_BUDGET_REACHED"
            break

        bbox = AOI_BY_KEY[spec.aoi_code].bounds_wgs84
        try:
            if spec.provider == "usgs":
                batch = await fetch_usgs_catalog(
                    client,
                    start=spec.start,
                    end=spec.end,
                    bbox=bbox,
                    min_magnitude=spec.min_magnitude,
                    usgs_authored_only=False,
                    limit=200,
                    max_pages=5,
                )
            elif spec.provider == "emsc":
                batch = await fetch_emsc_catalog(
                    client,
                    start=spec.start,
                    end=spec.end,
                    bbox=bbox,
                    min_magnitude=spec.min_magnitude,
                    limit=1000,
                    max_pages=20,
                )
            elif spec.provider == "isc":
                if spec.product_mode == "isc_quakeml":
                    batch = await fetch_isc_bulletin(
                        client,
                        start=spec.start,
                        end=spec.end,
                        bbox=bbox,
                        min_magnitude=spec.min_magnitude,
                        limit=50,
                        max_pages=2,
                    )
                else:
                    batch = await fetch_isc_text_catalog(
                        client,
                        start=spec.start,
                        end=spec.end,
                        bbox=bbox,
                        min_magnitude=spec.min_magnitude,
                    )
            else:
                raise ValueError(f"Unsupported provider: {spec.provider}")

            requests_made += max(1, len(batch.responses))
            batch_bytes = sum(len(r.body) for r in batch.responses)
            authorized = tuple(
                r
                for r in batch.records
                if (r.product_id == ISC_TEXT_PRODUCT_ID or may_persist_record(r))
            )
            rejected_rights = len(batch.records) - len(authorized)
            # Deduplicate within batch by (provider, provider_event_id, content_checksum).
            seen_keys: set[tuple[str, str, str]] = set()
            unique_recs: list[EarthquakeProviderRecord] = []
            dups = 0
            for r in authorized:
                k = (r.provider, r.provider_event_id, r.content_checksum)
                if k in seen_keys:
                    dups += 1
                    continue
                seen_keys.add(k)
                unique_recs.append(r)

            state["total_transfer_bytes"] += batch_bytes
            raw_hash = sha256(
                "\n".join(r.raw_sha256 for r in batch.responses).encode("utf-8")
            ).hexdigest()
            unique_ids = len({r.provider_event_id for r in unique_recs})

            if batch.truncated:
                # CRITICAL REGRESSION GUARD: HTTP 200 hitting page/record cap is TRUNCATED,
                # NEVER COMPLETED / COVERAGE_COMPLETE.
                trunc_entry = {
                    "batch_id": spec.batch_id,
                    "provider": spec.provider,
                    "product_id": batch.product_id,
                    "aoi_code": spec.aoi_code,
                    "start": spec.start.isoformat(),
                    "end": spec.end.isoformat(),
                    "min_magnitude": spec.min_magnitude,
                    "page_count": len(batch.responses),
                    "http_statuses": [r.status_code for r in batch.responses],
                    "returned_count": batch.downloaded_count,
                    "unique_provider_ids": unique_ids,
                    "expected_count": batch.expected_count,
                    "pagination_complete": False,
                    "truncated": True,
                    "transfer_bytes": batch_bytes,
                    "raw_sha256": raw_hash,
                    "derived_sha256": batch.normalized_sha256,
                    "status": "TRUNCATED",
                    "coverage_status": "TRUNCATED",
                }
                state["truncated_batches"][spec.batch_id] = trunc_entry
                state["coverage_ledger"].append(trunc_entry)
                store.save(state)
                continue

            store.append_records(tuple(unique_recs))
            cov_status = (
                "COVERAGE_COMPLETE"
                if (
                    batch.expected_count is not None
                    and (
                        batch.downloaded_count == batch.expected_count
                        or unique_ids == batch.expected_count
                    )
                )
                else (
                    "COUNT_MISMATCH"
                    if batch.expected_count is not None
                    else "REQUEST_COMPLETED"
                )
            )
            batch_entry = {
                "batch_id": spec.batch_id,
                "provider": spec.provider,
                "product_id": batch.product_id,
                "aoi_code": spec.aoi_code,
                "start": spec.start.isoformat(),
                "end": spec.end.isoformat(),
                "min_magnitude": spec.min_magnitude,
                "page_count": len(batch.responses),
                "http_statuses": [r.status_code for r in batch.responses],
                "returned_count": batch.downloaded_count,
                "persisted_count": len(unique_recs),
                "unique_provider_ids": unique_ids,
                "expected_count": batch.expected_count,
                "pagination_complete": batch.pagination_complete,
                "truncated": False,
                "rejected_invalid_count": batch.invalid_count,
                "rejected_rights_count": rejected_rights,
                "duplicate_count": dups,
                "transfer_bytes": batch_bytes,
                "raw_sha256": raw_hash,
                "derived_sha256": batch.normalized_sha256,
                "status": "COMPLETED",
                "coverage_status": cov_status,
            }
            state["completed_batches"][spec.batch_id] = batch_entry
            state["truncated_batches"].pop(spec.batch_id, None)
            state["failed_batches"].pop(spec.batch_id, None)
            state["coverage_ledger"].append(batch_entry)
            store.save(state)
        except Exception as exc:
            # Never mark partial/failed batch as completed!
            state["failed_batches"][spec.batch_id] = {
                "provider": spec.provider,
                "error": type(exc).__name__,
                "detail": str(exc)[:200],
                "status": "FAILED_PARTIAL",
                "coverage_status": "PARTIAL",
            }
            store.save(state)

    return {
        "mode": "EXECUTED",
        "cutoff_at": cutoff_at.isoformat(),
        "completed_batches": len(state["completed_batches"]),
        "truncated_batches": len(state["truncated_batches"]),
        "failed_batches": len(state["failed_batches"]),
        "total_transfer_bytes": state["total_transfer_bytes"],
        "disk_usage_bytes": store.disk_usage_bytes(),
        "requests_made": requests_made,
        "stopped_reason": stopped_reason or "ALL_BATCHES_PROCESSED",
    }


def build_catalogue_quality_report(
    records: tuple[EarthquakeProviderRecord, ...],
    reconciliation: ReconciliationResult,
    *,
    rights_filtered_total: int = 0,
) -> dict[str, Any]:
    """Build EQ-2 Section 23 historical catalogue quality report."""
    mugla = AOI_BY_KEY["eq-aoi-mugla-offshore-v1"].bounds_wgs84

    def _in_mugla(lat: float, lon: float) -> bool:
        return mugla.south <= lat <= mugla.north and mugla.west <= lon <= mugla.east

    by_provider = Counter(r.provider for r in records)
    by_year = Counter(str(r.origin_time.year) for r in records)
    by_mag_type = Counter(r.magnitude_type or "NULL" for r in records)
    by_review = Counter(r.review_status.value for r in records)

    seen_ids: set[tuple[str, str]] = set()
    dup_count = 0
    for r in records:
        k = (r.provider, r.provider_event_id)
        if k in seen_ids:
            dup_count += 1
        seen_ids.add(k)

    def _window_stats(subset: list[EarthquakeProviderRecord]) -> dict[str, Any]:
        return {
            "provider_records": len(subset),
            "by_provider": dict(sorted(Counter(r.provider for r in subset).items())),
            "mugla_offshore_records": sum(
                1 for r in subset if _in_mugla(r.latitude, r.longitude)
            ),
        }

    w_1970_1999 = [r for r in records if 1970 <= r.origin_time.year <= 1999]
    w_2000_plus = [r for r in records if r.origin_time.year >= 2000]
    w_2010_plus = [r for r in records if r.origin_time.year >= 2010]

    canonical = reconciliation.canonical_events
    return {
        "total_provider_records": len(records),
        "provider_contribution": dict(sorted(by_provider.items())),
        "year_distribution": dict(sorted(by_year.items())),
        "magnitude_type_distribution": dict(sorted(by_mag_type.items())),
        "missing_magnitude": sum(1 for r in records if r.magnitude is None),
        "missing_depth": sum(1 for r in records if r.depth_km is None),
        "fixed_depth_true": sum(1 for r in records if r.depth_fixed is True),
        "fixed_depth_unknown": sum(1 for r in records if r.depth_fixed is None),
        "missing_horizontal_uncertainty": sum(
            1 for r in records if r.horizontal_uncertainty_km is None
        ),
        "missing_magnitude_uncertainty": sum(
            1 for r in records if r.magnitude_uncertainty is None
        ),
        "review_status_distribution": dict(sorted(by_review.items())),
        "duplicate_provider_event_ids": dup_count,
        "rights_filtered_records": rights_filtered_total,
        "reconciliation_summary": {
            "canonical_events": reconciliation.summary.canonical_event_count,
            "multi_source_canonical": reconciliation.summary.multi_source_canonical_count,
            "single_source_canonical": reconciliation.summary.single_source_canonical_count,
            "matched_provider_records": reconciliation.summary.matched_provider_records,
            "unmatched_provider_records": reconciliation.summary.unmatched_provider_records,
            "ambiguous_review_items": reconciliation.summary.ambiguous_pair_count,
            "mugla_offshore_canonical": sum(
                1 for c in canonical if _in_mugla(c.latitude, c.longitude)
            ),
        },
        "period_breakdowns": {
            "1970_1999_context_m5": _window_stats(w_1970_1999),
            "2000_cutoff_primary": _window_stats(w_2000_plus),
            "2010_cutoff_high_res": _window_stats(w_2010_plus),
        },
        "scientific_notes": [
            "Absence of catalog records does not imply zero earthquakes.",
            "Catalogue completeness (Mc) analysis is deferred to EQ-4.",
            "Different magnitude scales are preserved without empirical homogenization.",
        ],
    }
