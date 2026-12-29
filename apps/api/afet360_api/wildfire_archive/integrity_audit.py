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


class SpatialCoverageAccumulator:
    """Streaming accumulator computing real cell-level geographic support without hardcoding."""

    def __init__(self) -> None:
        self.primary_valid_cells: set[str] = set()
        self.primary_fire_cells: set[str] = set()
        self.sensitivity_valid_cells: set[str] = set()
        self.sensitivity_fire_cells: set[str] = set()
        self.timestamps: list[datetime] = []
        self.overpass_count: int = 0

    def to_state_dict(self) -> dict[str, Any]:
        """Serialize accumulator sets into JSON-safe checkpoint state so resume never loses cells."""
        return {
            "schema_version": "afet360.wildfire.spatial_accumulator_state.v1",
            "overpass_count": self.overpass_count,
            "primary_valid_cells": sorted(self.primary_valid_cells),
            "primary_fire_cells": sorted(self.primary_fire_cells),
            "sensitivity_valid_cells": sorted(self.sensitivity_valid_cells),
            "sensitivity_fire_cells": sorted(self.sensitivity_fire_cells),
            "min_timestamp_utc": min(self.timestamps).isoformat() if self.timestamps else None,
            "max_timestamp_utc": max(self.timestamps).isoformat() if self.timestamps else None,
        }

    @classmethod
    def from_state_dict(cls, state: dict[str, Any] | None) -> SpatialCoverageAccumulator:
        """Hydrate accumulator from persisted checkpoint state."""
        acc = cls()
        if not isinstance(state, dict) or not state:
            return acc
        acc.overpass_count = int(state.get("overpass_count", 0) or 0)
        acc.primary_valid_cells = {str(x) for x in state.get("primary_valid_cells", []) or []}
        acc.primary_fire_cells = {str(x) for x in state.get("primary_fire_cells", []) or []}
        acc.sensitivity_valid_cells = {
            str(x) for x in state.get("sensitivity_valid_cells", []) or []
        }
        acc.sensitivity_fire_cells = {
            str(x) for x in state.get("sensitivity_fire_cells", []) or []
        }
        for key in ("min_timestamp_utc", "max_timestamp_utc"):
            raw = state.get(key)
            if isinstance(raw, str) and raw.strip():
                try:
                    acc.timestamps.append(
                        datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(UTC)
                    )
                except ValueError:
                    pass
        return acc

    def update_from_payload(self, payload: dict[str, Any]) -> None:
        self.overpass_count += 1
        ts_raw = payload.get("acquisition_timestamp_utc")
        if isinstance(ts_raw, str) and ts_raw.strip():
            try:
                self.timestamps.append(
                    datetime.fromisoformat(ts_raw.replace("Z", "+00:00")).astimezone(UTC)
                )
            except ValueError:
                pass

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

    def build_summary(
        self,
        *,
        aoi_name: str = "Mugla Pilot AOI v1 (OSM TR-48 rel 223136 v78)",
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

        t_start = min(self.timestamps) if self.timestamps else None
        t_end = max(self.timestamps) if self.timestamps else None
        mean_per_day: float | None = None
        if t_start and t_end and self.overpass_count > 0:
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
        )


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
