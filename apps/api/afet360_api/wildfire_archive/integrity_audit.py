"""Independent streaming SHA-256 archive integrity audit engine (WF-ARCHIVE-R).

Never relies solely on Google Drive metadata `sha256Checksum`: computes an independent
streaming SHA-256 over real file bytes in fixed 1 MiB chunks without loading large
archives into RAM.

Hardened scientific audit invariants:
- Drive metadata SHA-256 mismatch NEVER produces qc_status='PASS'.
- Real byte length is verified against manifest/Drive expected byte length.
- JSON payload size is capped (`max_json_payload_bytes`) during streaming to prevent OOM.
- Cross-batch duplicate pair_keys and duplicate remote Drive files are explicitly caught.
- Canonical `pair_key` inside the JSON payload must match the manifest `pair_key`.
- Real geographic coverage summary is computed from observed cell records (never hardcoded).
- Every per-pair audit record can be persisted as a permanent JSONL.gz + SHA-256 artifact.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import UTC, datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Final, Literal

from .contracts import (
    MUGLA_AOI_REFERENCE_SHA256,
    ArchiveFileAuditRecord,
    ArchiveIntegritySummary,
    SpatialCoverageSummary,
)

ARCHIVE_AUDIT_SCHEMA_VERSION: Final = "afet360.wildfire.archive_integrity_audit.v1"
STREAM_CHUNK_BYTES: Final = 1024 * 1024  # 1 MiB streaming chunks
DEFAULT_MAX_JSON_PAYLOAD_BYTES: Final = 32 * 1024 * 1024  # 32 MiB bounded JSON cap
EXPECTED_COVERAGE_SCHEMA: Final = "afet360.wildfire.viirs_pair_coverage.v1"
EXPECTED_GRID_CRS: Final = "EPSG:32635"
EXPECTED_PRIMARY_TOTAL: Final = 229
EXPECTED_SENSITIVITY_TOTAL: Final = 813


def compute_streaming_sha256(chunks: Iterable[bytes]) -> tuple[str, int]:
    """Compute independent SHA-256 digest and exact byte length from a byte-chunk stream."""
    hasher = sha256()
    total_bytes = 0
    for chunk in chunks:
        if chunk:
            hasher.update(chunk)
            total_bytes += len(chunk)
    return hasher.hexdigest(), total_bytes


def stream_local_file_chunks(
    path: Path, *, chunk_size: int = STREAM_CHUNK_BYTES
) -> Iterable[bytes]:
    """Yield fixed-size chunks from a local file without loading the file into RAM."""
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk_size)
            if not block:
                break
            yield block


def validate_processed_coverage_payload(
    payload: dict[str, Any],
    *,
    expected_pair_key: str | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Validate processed VIIRS coverage JSON against canonical AFET360 schema."""
    errors: list[str] = []
    if payload.get("schema_version") != EXPECTED_COVERAGE_SCHEMA:
        errors.append(
            f"unexpected_schema_version:{payload.get('schema_version')}"
        )
    if payload.get("data_origin") != "OBSERVED":
        errors.append(f"non_observed_data_origin:{payload.get('data_origin')}")
    pair_key = payload.get("pair_key")
    if not isinstance(pair_key, str) or not pair_key.strip():
        errors.append("missing_pair_key")
    elif expected_pair_key and pair_key != expected_pair_key:
        errors.append(f"pair_key_mismatch:{pair_key}!={expected_pair_key}")

    for req_str in (
        "platform",
        "fire_granule_id",
        "geo_granule_id",
        "acquisition_timestamp_utc",
    ):
        val = payload.get(req_str)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing_{req_str}")

    if payload.get("grid_crs") != EXPECTED_GRID_CRS:
        errors.append(f"unexpected_grid_crs:{payload.get('grid_crs')}")
    if payload.get("aoi_reference_sha256") != MUGLA_AOI_REFERENCE_SHA256:
        errors.append("aoi_reference_sha256_mismatch")
    if payload.get("primary_cell_count_total") != EXPECTED_PRIMARY_TOTAL:
        errors.append(
            f"unexpected_primary_total:{payload.get('primary_cell_count_total')}"
        )
    if payload.get("sensitivity_cell_count_total") != EXPECTED_SENSITIVITY_TOTAL:
        errors.append(
            f"unexpected_sensitivity_total:{payload.get('sensitivity_cell_count_total')}"
        )

    for list_field in ("primary_cell_records", "sensitivity_cell_records"):
        if not isinstance(payload.get(list_field), list):
            errors.append(f"invalid_{list_field}")
    if not isinstance(payload.get("aoi_metrics"), dict):
        errors.append("missing_aoi_metrics")

    return (len(errors) == 0), tuple(errors)


def _extract_cell_fire_and_valid(cell_rec: dict[str, Any]) -> tuple[bool, bool]:
    """Return (has_valid_observation, has_fire_detected) for one canonical cell record."""
    counts = cell_rec.get("class_counts")
    if not isinstance(counts, dict):
        counts = {}
    clear_land = int(counts.get("clear_land", 0) or 0)
    fire_px = (
        int(counts.get("low_confidence_fire", 0) or 0)
        + int(counts.get("nominal_confidence_fire", 0) or 0)
        + int(counts.get("high_confidence_fire", 0) or 0)
    )
    has_fire = fire_px > 0
    has_valid = (clear_land + fire_px) > 0
    return has_valid, has_fire


SPATIAL_STATE_SCHEMA_V2: Final = "afet360.wildfire.spatial_accumulator_state.v2"
SpatialReconstructionSource = Literal[
    "AUDIT_STREAM_FULL",
    "DATASET_PRODUCTION_STREAM",
    "PARTIAL_CHECKPOINT_RESUME",
    "NONE",
]


def _parse_utc_iso(raw: Any) -> datetime | None:
    if isinstance(raw, str) and raw.strip():
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(UTC)
        except ValueError:
            return None
    return None


class SpatialCoverageAccumulator:
    """Bounded-memory, idempotent streaming accumulator for cell-level geographic support.

    Guarantees:
    - Never fabricates cell IDs from aggregate counters.
    - Tracks exact accumulated observation IDs (`accumulated_pair_keys`) so repeated
      reads on resume never double-count `overpass_count` and completeness is set-proven.
    - Tracks `min_timestamp_utc` / `max_timestamp_utc` in O(1) memory.
    - Preserves prior fire cells, valid cells, temporal span, and observation IDs on merge/resume.
    - Refuses to report incomplete or legacy untracked state as complete.
    """

    def __init__(self) -> None:
        self.primary_valid_cells: set[str] = set()
        self.primary_fire_cells: set[str] = set()
        self.sensitivity_valid_cells: set[str] = set()
        self.sensitivity_fire_cells: set[str] = set()
        self.accumulated_pair_keys: set[str] = set()
        self.min_timestamp_utc: datetime | None = None
        self.max_timestamp_utc: datetime | None = None
        self.overpass_count: int = 0
        self.state_has_exact_pair_tracking: bool = True
        self.reconstruction_source: SpatialReconstructionSource = "NONE"

    def _update_time_bounds(self, dt: datetime | None) -> None:
        if dt is None:
            return
        if self.min_timestamp_utc is None or dt < self.min_timestamp_utc:
            self.min_timestamp_utc = dt
        if self.max_timestamp_utc is None or dt > self.max_timestamp_utc:
            self.max_timestamp_utc = dt

    def to_state_dict(self) -> dict[str, Any]:
        """Serialize accumulator sets and observation IDs into JSON-safe checkpoint state."""
        return {
            "schema_version": SPATIAL_STATE_SCHEMA_V2,
            "overpass_count": (
                len(self.accumulated_pair_keys)
                if self.state_has_exact_pair_tracking
                else self.overpass_count
            ),
            "state_has_exact_pair_tracking": self.state_has_exact_pair_tracking,
            "reconstruction_source": self.reconstruction_source,
            "accumulated_pair_keys": sorted(self.accumulated_pair_keys),
            "primary_valid_cells": sorted(self.primary_valid_cells),
            "primary_fire_cells": sorted(self.primary_fire_cells),
            "sensitivity_valid_cells": sorted(self.sensitivity_valid_cells),
            "sensitivity_fire_cells": sorted(self.sensitivity_fire_cells),
            "min_timestamp_utc": (
                self.min_timestamp_utc.isoformat() if self.min_timestamp_utc else None
            ),
            "max_timestamp_utc": (
                self.max_timestamp_utc.isoformat() if self.max_timestamp_utc else None
            ),
        }

    @classmethod
    def from_state_dict(cls, state: dict[str, Any] | None) -> SpatialCoverageAccumulator:
        """Hydrate accumulator from persisted checkpoint state (supports legacy v1 and v2)."""
        acc = cls()
        if not isinstance(state, dict) or not state:
            return acc
        acc.primary_valid_cells = {str(x) for x in state.get("primary_valid_cells", []) or []}
        acc.primary_fire_cells = {str(x) for x in state.get("primary_fire_cells", []) or []}
        acc.sensitivity_valid_cells = {
            str(x) for x in state.get("sensitivity_valid_cells", []) or []
        }
        acc.sensitivity_fire_cells = {
            str(x) for x in state.get("sensitivity_fire_cells", []) or []
        }
        acc._update_time_bounds(_parse_utc_iso(state.get("min_timestamp_utc")))
        acc._update_time_bounds(_parse_utc_iso(state.get("max_timestamp_utc")))

        has_pair_keys_field = "accumulated_pair_keys" in state
        if has_pair_keys_field:
            acc.accumulated_pair_keys = {
                str(x).strip()
                for x in (state.get("accumulated_pair_keys") or [])
                if str(x).strip()
            }
            acc.state_has_exact_pair_tracking = bool(
                state.get("state_has_exact_pair_tracking", True)
            )
            if acc.state_has_exact_pair_tracking:
                acc.overpass_count = len(acc.accumulated_pair_keys)
            else:
                acc.overpass_count = max(
                    int(state.get("overpass_count", 0) or 0), len(acc.accumulated_pair_keys)
                )
        else:
            # Legacy v1 spatial state (e.g. R2 pre-hotfix) lacks exact pair_key tracking
            acc.state_has_exact_pair_tracking = False
            acc.overpass_count = int(state.get("overpass_count", 0) or 0)

        raw_src = str(state.get("reconstruction_source") or "")
        if raw_src in (
            "AUDIT_STREAM_FULL",
            "DATASET_PRODUCTION_STREAM",
            "PARTIAL_CHECKPOINT_RESUME",
            "NONE",
        ):
            acc.reconstruction_source = raw_src  # type: ignore[assignment]
        elif acc.overpass_count > 0:
            acc.reconstruction_source = "PARTIAL_CHECKPOINT_RESUME"
        return acc

    def merge_from(self, other: SpatialCoverageAccumulator) -> None:
        """Monotonically union another accumulator into this one without losing prior state."""
        self.primary_valid_cells.update(other.primary_valid_cells)
        self.primary_fire_cells.update(other.primary_fire_cells)
        self.sensitivity_valid_cells.update(other.sensitivity_valid_cells)
        self.sensitivity_fire_cells.update(other.sensitivity_fire_cells)
        self.accumulated_pair_keys.update(other.accumulated_pair_keys)
        self._update_time_bounds(other.min_timestamp_utc)
        self._update_time_bounds(other.max_timestamp_utc)

        if self.state_has_exact_pair_tracking and other.state_has_exact_pair_tracking:
            self.overpass_count = len(self.accumulated_pair_keys)
        else:
            self.state_has_exact_pair_tracking = False
            self.overpass_count = max(
                self.overpass_count, other.overpass_count, len(self.accumulated_pair_keys)
            )

        if other.reconstruction_source != "NONE":
            if self.reconstruction_source == "NONE":
                self.reconstruction_source = other.reconstruction_source
            elif other.reconstruction_source == "DATASET_PRODUCTION_STREAM":
                self.reconstruction_source = "DATASET_PRODUCTION_STREAM"

    def update_from_payload(
        self,
        payload: dict[str, Any],
        *,
        source: SpatialReconstructionSource | None = None,
    ) -> bool:
        """Accumulate one coverage payload idempotently; returns False if pair_key already seen."""
        pair_key = str(payload.get("pair_key") or "").strip()
        if pair_key:
            if pair_key in self.accumulated_pair_keys:
                return False
            self.accumulated_pair_keys.add(pair_key)
            if self.state_has_exact_pair_tracking:
                self.overpass_count = len(self.accumulated_pair_keys)
            else:
                self.overpass_count += 1
        else:
            self.state_has_exact_pair_tracking = False
            self.overpass_count += 1

        if source is not None:
            self.reconstruction_source = source
        elif self.reconstruction_source == "NONE":
            self.reconstruction_source = "AUDIT_STREAM_FULL"

        self._update_time_bounds(_parse_utc_iso(payload.get("acquisition_timestamp_utc")))

        for rec in payload.get("primary_cell_records", []) or []:
            if not isinstance(rec, dict):
                continue
            cid = str(rec.get("cell_key") or rec.get("grid_id") or "").strip()
            if not cid:
                continue
            has_valid, has_fire = _extract_cell_fire_and_valid(rec)
            if has_valid:
                self.primary_valid_cells.add(cid)
            if has_fire:
                self.primary_fire_cells.add(cid)

        for rec in payload.get("sensitivity_cell_records", []) or []:
            if not isinstance(rec, dict):
                continue
            cid = str(rec.get("cell_key") or rec.get("grid_id") or "").strip()
            if not cid:
                continue
            has_valid, has_fire = _extract_cell_fire_and_valid(rec)
            if has_valid:
                self.sensitivity_valid_cells.add(cid)
            if has_fire:
                self.sensitivity_fire_cells.add(cid)
        return True

    def assess_completeness(
        self, expected_pair_keys: Iterable[str]
    ) -> tuple[bool, int, int, int]:
        """Return (is_complete, matched_count, expected_total, missing_count) by exact set proof."""
        expected_set = {str(k).strip() for k in expected_pair_keys if str(k).strip()}
        expected_total = len(expected_set)
        if expected_total == 0:
            return False, 0, 0, 0
        if not self.state_has_exact_pair_tracking:
            approx_count = min(self.overpass_count, expected_total)
            missing = max(1, expected_total - approx_count)
            return False, approx_count, expected_total, missing
        matched = len(expected_set & self.accumulated_pair_keys)
        missing = len(expected_set - self.accumulated_pair_keys)
        return (missing == 0 and matched == expected_total), matched, expected_total, missing

    def build_summary(
        self,
        *,
        aoi_name: str = "Mugla Pilot AOI v1 (OSM TR-48 rel 223136 v78)",
        expected_pair_keys: Iterable[str] | None = None,
    ) -> SpatialCoverageSummary:
        prim_valid = min(len(self.primary_valid_cells), EXPECTED_PRIMARY_TOTAL)
        prim_fire = min(len(self.primary_fire_cells & self.primary_valid_cells), prim_valid)
        prim_valid_no_fire = max(0, prim_valid - prim_fire)
        prim_missing = max(0, EXPECTED_PRIMARY_TOTAL - prim_valid)

        sens_valid = min(len(self.sensitivity_valid_cells), EXPECTED_SENSITIVITY_TOTAL)
        sens_fire = min(
            len(self.sensitivity_fire_cells & self.sensitivity_valid_cells), sens_valid
        )
        sens_valid_no_fire = max(0, sens_valid - sens_fire)
        sens_missing = max(0, EXPECTED_SENSITIVITY_TOTAL - sens_valid)

        t_start = self.min_timestamp_utc
        t_end = self.max_timestamp_utc

        notes: list[str] = []
        expected_total: int | None = None
        missing_pairs = 0
        is_complete = False
        completeness_status: Literal[
            "COMPLETE_ALL_VERIFIED_PAIRS",
            "PARTIAL_RESUMED_STATE_INCOMPLETE",
            "EMPTY_NOT_COMPUTED",
        ]
        recon_source: SpatialReconstructionSource = self.reconstruction_source

        if expected_pair_keys is not None:
            is_complete, matched_cnt, expected_total, missing_pairs = (
                self.assess_completeness(expected_pair_keys)
            )
            acc_count = matched_cnt
            if is_complete:
                completeness_status = "COMPLETE_ALL_VERIFIED_PAIRS"
                if recon_source == "NONE":
                    recon_source = "AUDIT_STREAM_FULL"
            elif acc_count == 0 and self.overpass_count == 0:
                completeness_status = "EMPTY_NOT_COMPUTED"
                recon_source = "NONE"
                notes.append(
                    f"No coverage payloads accumulated yet (0/{expected_total}). "
                    "Prior checkpoint lacked per-cell IDs; cell IDs are never fabricated from aggregate counters."
                )
                notes.append(
                    "Full bounded-memory spatial coverage will be reconstructed automatically "
                    "during APPROVED_DATASET_PRODUCTION with 0 extra Drive reads."
                )
            else:
                completeness_status = "PARTIAL_RESUMED_STATE_INCOMPLETE"
                recon_source = "PARTIAL_CHECKPOINT_RESUME"
                notes.append(
                    f"Spatial coverage reflects only {acc_count}/{expected_total} verified pairs "
                    f"({missing_pairs} pairs missing from spatial_coverage_state); NOT complete."
                )
                if not self.state_has_exact_pair_tracking:
                    notes.append(
                        "Legacy v1 spatial_coverage_state lacks exact accumulated_pair_keys tracking; "
                        "cannot prove completeness without full stream reconstruction."
                    )
                notes.append(
                    "Prior v34/legacy checkpoints and audit records do not store per-cell IDs; "
                    "full bounded-memory spatial coverage is reconstructed automatically during "
                    "APPROVED_DATASET_PRODUCTION with 0 extra Drive reads."
                )
        else:
            acc_count = (
                len(self.accumulated_pair_keys)
                if self.state_has_exact_pair_tracking
                else self.overpass_count
            )
            is_complete = acc_count > 0
            completeness_status = (
                "COMPLETE_ALL_VERIFIED_PAIRS" if is_complete else "EMPTY_NOT_COMPUTED"
            )
            if is_complete and recon_source == "NONE":
                recon_source = "AUDIT_STREAM_FULL"

        mean_per_day: float | None = None
        if is_complete and t_start and t_end and self.overpass_count > 0:
            span_days = max(1.0, (t_end - t_start).total_seconds() / 86400.0)
            mean_per_day = round(self.overpass_count / span_days, 4)

        return SpatialCoverageSummary(
            aoi_name=aoi_name,
            aoi_reference_sha256=MUGLA_AOI_REFERENCE_SHA256,
            provinces_covered_count=1,
            is_national_coverage=False,
            observed_primary_cells_with_valid_passes=prim_valid,
            observed_sensitivity_cells_with_valid_passes=sens_valid,
            primary_cells_with_fire_detected=prim_fire,
            sensitivity_cells_with_fire_detected=sens_fire,
            primary_cells_valid_no_fire=prim_valid_no_fire,
            sensitivity_cells_valid_no_fire=sens_valid_no_fire,
            missing_or_invalid_primary_cells=prim_missing,
            missing_or_invalid_sensitivity_cells=sens_missing,
            temporal_span_start_utc=t_start,
            temporal_span_end_utc=t_end,
            mean_overpasses_per_day=mean_per_day,
            coverage_completeness_status=completeness_status,
            spatial_coverage_complete=is_complete,
            accumulated_pair_count=acc_count,
            expected_total_pairs=expected_total,
            missing_spatial_pair_count=missing_pairs,
            reconstruction_source=recon_source,
            completeness_notes=tuple(notes),
        )


def merge_spatial_coverage_states(
    prior_state: dict[str, Any] | None,
    new_state: dict[str, Any] | None,
) -> dict[str, Any]:
    """Monotonically union two serialized spatial coverage states without losing cells or time span."""
    if not prior_state and not new_state:
        return {}
    if not prior_state:
        return SpatialCoverageAccumulator.from_state_dict(new_state).to_state_dict()
    if not new_state:
        return SpatialCoverageAccumulator.from_state_dict(prior_state).to_state_dict()
    acc = SpatialCoverageAccumulator.from_state_dict(prior_state)
    acc.merge_from(SpatialCoverageAccumulator.from_state_dict(new_state))
    return acc.to_state_dict()


def audit_archive_files(
    *,
    manifest_entries: list[dict[str, Any]],
    commit_journal_keys: set[str] | frozenset[str],
    package_index_by_pair: dict[str, str],
    chunk_provider: Callable[[dict[str, Any]], Iterable[bytes] | None],
    archive_root_label: str,
    execution_environment: Literal["LOCAL_OFFLINE_TEST", "KAGGLE_CPU_DRIVE_READONLY"],
    max_pairs: int | None = None,
    max_json_payload_bytes: int = DEFAULT_MAX_JSON_PAYLOAD_BYTES,
    previously_seen_pair_keys: set[str] | None = None,
    spatial_accumulator: SpatialCoverageAccumulator | None = None,
) -> tuple[list[ArchiveFileAuditRecord], ArchiveIntegritySummary]:
    """Audit each unique manifest pair with independent streaming SHA-256 and schema checks."""
    seen_keys: set[str] = set(previously_seen_pair_keys or set())
    duplicate_pair_keys = 0
    remote_conflict_pairs = 0
    unique_fire_ids: set[str] = set()
    unique_geo_ids: set[str] = set()
    platform_counts: dict[str, int] = {}
    records: list[ArchiveFileAuditRecord] = []

    drive_bytes_read = 0
    passed = 0
    missing = 0
    hash_mismatches = 0
    byte_size_mismatches = 0
    schema_failures = 0
    journal_failures = 0
    package_failures = 0

    for idx, entry in enumerate(manifest_entries):
        if max_pairs is not None and idx >= max_pairs:
            break
        pair_key = str(entry["pair_key"])
        pkg_id = str(entry["package_id"])
        rel_path = str(
            entry.get("relative_path", f"processed/{pkg_id}/{pair_key}.coverage.json")
        )
        manifest_sha = entry.get("manifest_sha256")
        drive_meta_sha = entry.get("drive_metadata_sha256")
        expected_byte_size_raw = entry.get("expected_byte_size")
        expected_byte_size = (
            int(expected_byte_size_raw) if expected_byte_size_raw is not None else None
        )
        dup_remote_count = int(entry.get("duplicate_remote_file_count", 1))

        is_duplicate_pair = pair_key in seen_keys
        if is_duplicate_pair:
            duplicate_pair_keys += 1
        seen_keys.add(pair_key)

        journal_ok = pair_key in commit_journal_keys
        if not journal_ok:
            journal_failures += 1

        pkg_ok = package_index_by_pair.get(pair_key) == pkg_id
        if not pkg_ok:
            package_failures += 1

        has_remote_conflict = dup_remote_count > 1
        if has_remote_conflict:
            remote_conflict_pairs += 1

        chunks = chunk_provider(entry)
        if chunks is None:
            missing += 1
            miss_reasons: list[str] = ["file_missing_in_archive"]
            if is_duplicate_pair:
                miss_reasons.append("duplicate_pair_key_across_batches")
            if has_remote_conflict:
                miss_reasons.append(f"duplicate_remote_files:{dup_remote_count}")
            records.append(
                ArchiveFileAuditRecord(
                    pair_key=pair_key,
                    package_id=pkg_id,
                    relative_path=rel_path,
                    file_exists=False,
                    real_byte_size=0,
                    expected_byte_size=expected_byte_size,
                    byte_size_matches=(expected_byte_size is None),
                    manifest_sha256=str(manifest_sha) if manifest_sha else None,
                    drive_metadata_sha256=str(drive_meta_sha) if drive_meta_sha else None,
                    computed_streaming_sha256=None,
                    hash_verified_independently=False,
                    hash_matches_manifest=False,
                    drive_metadata_hash_matches=False,
                    commit_journal_parity=journal_ok,
                    package_parity=pkg_ok,
                    duplicate_remote_file_count=0,
                    schema_valid=False,
                    qc_status="MISSING",
                    failure_reasons=tuple(miss_reasons),
                )
            )
            continue

        # Stream chunks to compute independent SHA-256 while bounding JSON payload RAM
        hasher = sha256()
        byte_size = 0
        payload_buf = bytearray()
        payload_too_large = False
        for chunk in chunks:
            if chunk:
                hasher.update(chunk)
                byte_size += len(chunk)
                if not payload_too_large:
                    if len(payload_buf) + len(chunk) > max_json_payload_bytes:
                        payload_too_large = True
                        payload_buf.clear()
                    else:
                        payload_buf.extend(chunk)
        computed_sha = hasher.hexdigest()
        drive_bytes_read += byte_size

        hash_matches = (manifest_sha is not None) and (
            computed_sha == str(manifest_sha).lower()
        )
        drive_meta_matches = (drive_meta_sha is None) or (
            computed_sha == str(drive_meta_sha).lower()
        )
        byte_size_matches = (expected_byte_size is None) or (
            byte_size == expected_byte_size
        )

        failures: list[str] = []
        if not hash_matches:
            failures.append("manifest_sha256_mismatch")
        if not drive_meta_matches:
            failures.append("drive_metadata_sha256_mismatch")
        if not hash_matches or not drive_meta_matches:
            hash_mismatches += 1
        if not byte_size_matches:
            byte_size_mismatches += 1
            failures.append(
                f"byte_size_mismatch:actual={byte_size}!=expected={expected_byte_size}"
            )
        if is_duplicate_pair:
            failures.append("duplicate_pair_key_across_batches")
        if has_remote_conflict:
            failures.append(f"duplicate_remote_files:{dup_remote_count}")

        parsed: dict[str, Any] | None = None
        schema_ok = False
        if payload_too_large:
            failures.append(
                f"payload_exceeds_max_json_bytes:{byte_size}>{max_json_payload_bytes}"
            )
        else:
            try:
                raw_obj = json.loads(payload_buf.decode("utf-8"))
                if isinstance(raw_obj, dict):
                    parsed = raw_obj
                    schema_ok, schema_errs = validate_processed_coverage_payload(
                        parsed, expected_pair_key=pair_key
                    )
                    failures.extend(schema_errs)
                else:
                    failures.append("json_root_not_object")
            except Exception as exc:
                failures.append(f"json_decode_error:{type(exc).__name__}")

        if not schema_ok:
            schema_failures += 1
        if not journal_ok:
            failures.append("missing_in_commit_journal")
        if not pkg_ok:
            failures.append("package_manifest_parity_mismatch")

        fire_gid = (
            str(parsed["fire_granule_id"])
            if parsed and parsed.get("fire_granule_id")
            else None
        )
        geo_gid = (
            str(parsed["geo_granule_id"])
            if parsed and parsed.get("geo_granule_id")
            else None
        )
        platform = str(parsed["platform"]) if parsed and parsed.get("platform") else None
        acq_ts = (
            str(parsed["acquisition_timestamp_utc"])
            if parsed and parsed.get("acquisition_timestamp_utc")
            else None
        )
        grid_crs = str(parsed["grid_crs"]) if parsed and parsed.get("grid_crs") else None
        prim_obs = (
            int(parsed.get("primary_cells_observed", 0))
            if parsed and isinstance(parsed.get("primary_cells_observed"), int)
            else 0
        )
        sens_obs = (
            int(parsed.get("sensitivity_cells_observed", 0))
            if parsed and isinstance(parsed.get("sensitivity_cells_observed"), int)
            else 0
        )

        if fire_gid:
            unique_fire_ids.add(fire_gid)
        if geo_gid:
            unique_geo_ids.add(geo_gid)
        if platform:
            platform_counts[platform] = platform_counts.get(platform, 0) + 1

        qc_status: Literal["PASS", "FAIL", "MISSING", "HASH_MISMATCH", "SCHEMA_INVALID"]
        if not hash_matches or not drive_meta_matches:
            qc_status = "HASH_MISMATCH"
        elif not schema_ok:
            qc_status = "SCHEMA_INVALID"
        elif (
            not journal_ok
            or not pkg_ok
            or not byte_size_matches
            or is_duplicate_pair
            or has_remote_conflict
        ):
            qc_status = "FAIL"
        else:
            qc_status = "PASS"
            passed += 1
            if spatial_accumulator is not None and parsed is not None:
                spatial_accumulator.update_from_payload(parsed)

        records.append(
            ArchiveFileAuditRecord(
                pair_key=pair_key,
                package_id=pkg_id,
                relative_path=rel_path,
                file_exists=True,
                real_byte_size=byte_size,
                expected_byte_size=expected_byte_size,
                byte_size_matches=byte_size_matches,
                manifest_sha256=str(manifest_sha) if manifest_sha else None,
                drive_metadata_sha256=str(drive_meta_sha) if drive_meta_sha else None,
                computed_streaming_sha256=computed_sha,
                hash_verified_independently=True,
                hash_matches_manifest=hash_matches,
                drive_metadata_hash_matches=drive_meta_matches,
                commit_journal_parity=journal_ok,
                package_parity=pkg_ok,
                duplicate_remote_file_count=dup_remote_count,
                fire_granule_id=fire_gid,
                geo_granule_id=geo_gid,
                platform=platform,
                acquisition_timestamp_utc=acq_ts,
                grid_crs=grid_crs,
                primary_cells_observed=prim_obs,
                sensitivity_cells_observed=sens_obs,
                schema_valid=schema_ok,
                qc_status=qc_status,
                failure_reasons=tuple(failures),
            )
        )

    if previously_seen_pair_keys is not None:
        previously_seen_pair_keys.update(seen_keys)

    total_manifest = len(manifest_entries)
    audited_count = len(records)
    if audited_count == 0:
        verdict: Literal[
            "VERIFIED_PASS",
            "PARTIAL_CHECKPOINTED",
            "INTEGRITY_DEFECTS_FOUND",
            "NOT_RUN_NO_DRIVE_ACCESS",
        ] = "NOT_RUN_NO_DRIVE_ACCESS"
    elif (
        missing > 0
        or hash_mismatches > 0
        or byte_size_mismatches > 0
        or schema_failures > 0
        or journal_failures > 0
        or package_failures > 0
        or duplicate_pair_keys > 0
        or remote_conflict_pairs > 0
    ):
        verdict = "INTEGRITY_DEFECTS_FOUND"
    elif audited_count < total_manifest:
        verdict = "PARTIAL_CHECKPOINTED"
    else:
        verdict = "VERIFIED_PASS"

    summary = ArchiveIntegritySummary(
        audited_at_utc=datetime.now(UTC),
        execution_environment=execution_environment,
        archive_root_label=archive_root_label,
        raw_viirs_bytes_downloaded=0,
        drive_scientific_bytes_read=drive_bytes_read,
        total_manifest_pairs=total_manifest,
        audited_pairs=audited_count,
        passed_pairs=passed,
        missing_files=missing,
        hash_mismatches=hash_mismatches,
        byte_size_mismatches=byte_size_mismatches,
        schema_failures=schema_failures,
        journal_parity_failures=journal_failures,
        package_parity_failures=package_failures,
        duplicate_pair_keys=duplicate_pair_keys,
        remote_conflict_pairs=remote_conflict_pairs,
        unique_fire_granule_ids=len(unique_fire_ids),
        unique_geo_granule_ids=len(unique_geo_ids),
        platform_counts=dict(sorted(platform_counts.items())),
        independent_sha256_completed=(audited_count == total_manifest and total_manifest > 0),
        verdict=verdict,
    )
    return records, summary


def write_audit_artifacts(
    *,
    records: list[ArchiveFileAuditRecord],
    summary: ArchiveIntegritySummary,
    output_dir: Path,
) -> dict[str, Any]:
    """Persist per-pair audit records (JSONL.gz) and aggregate summary JSON with SHA-256."""
    output_dir.mkdir(parents=True, exist_ok=True)
    records_path = output_dir / "archive_audit_records.jsonl.gz"
    summary_path = output_dir / "archive_integrity_summary.json"

    with gzip.open(records_path, "wt", encoding="utf-8") as gz:
        for rec in records:
            gz.write(json.dumps(rec.model_dump(mode="json"), sort_keys=True) + "\n")
    records_sha = sha256(records_path.read_bytes()).hexdigest()

    summary_bytes = (
        json.dumps(summary.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    summary_path.write_bytes(summary_bytes)
    summary_sha = sha256(summary_bytes).hexdigest()

    return {
        "records_path": str(records_path),
        "records_sha256": records_sha,
        "records_count": len(records),
        "summary_path": str(summary_path),
        "summary_sha256": summary_sha,
    }
