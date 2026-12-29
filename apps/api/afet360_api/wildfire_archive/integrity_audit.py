"""Independent streaming SHA-256 archive integrity audit engine (WF-ARCHIVE).

Never relies solely on Google Drive metadata `sha256Checksum`: computes an independent
streaming SHA-256 over real file bytes in fixed 1 MiB chunks without loading large
archives into RAM.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Final, Literal

from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256

from .contracts import ArchiveFileAuditRecord, ArchiveIntegritySummary

ARCHIVE_AUDIT_SCHEMA_VERSION: Final = "afet360.wildfire.archive_integrity_audit.v1"
STREAM_CHUNK_BYTES: Final = 1024 * 1024  # 1 MiB streaming chunks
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
    if not isinstance(pair_key, str) or not pair_key:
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
    if payload.get("aoi_reference_sha256") != MUGLA_REFERENCE_SHA256:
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


def audit_archive_files(
    *,
    manifest_entries: list[dict[str, Any]],
    commit_journal_keys: set[str],
    package_index_by_pair: dict[str, str],
    chunk_provider: Callable[[dict[str, Any]], Iterable[bytes] | None],
    archive_root_label: str,
    execution_environment: Literal["LOCAL_OFFLINE_TEST", "KAGGLE_CPU_DRIVE_READONLY"],
    max_pairs: int | None = None,
) -> tuple[list[ArchiveFileAuditRecord], ArchiveIntegritySummary]:
    """Audit each unique manifest pair with independent streaming SHA-256 and schema checks."""
    seen_keys: set[str] = set()
    duplicate_pair_keys = 0
    unique_fire_ids: set[str] = set()
    unique_geo_ids: set[str] = set()
    platform_counts: dict[str, int] = {}
    records: list[ArchiveFileAuditRecord] = []

    drive_bytes_read = 0
    passed = 0
    missing = 0
    hash_mismatches = 0
    schema_failures = 0
    journal_failures = 0
    package_failures = 0

    for idx, entry in enumerate(manifest_entries):
        if max_pairs is not None and idx >= max_pairs:
            break
        pair_key = str(entry["pair_key"])
        pkg_id = str(entry["package_id"])
        rel_path = str(entry.get("relative_path", f"processed/{pkg_id}/{pair_key}.coverage.json"))
        manifest_sha = entry.get("manifest_sha256")
        drive_meta_sha = entry.get("drive_metadata_sha256")

        if pair_key in seen_keys:
            duplicate_pair_keys += 1
        seen_keys.add(pair_key)

        journal_ok = pair_key in commit_journal_keys
        if not journal_ok:
            journal_failures += 1

        pkg_ok = package_index_by_pair.get(pair_key) == pkg_id
        if not pkg_ok:
            package_failures += 1

        chunks = chunk_provider(entry)
        if chunks is None:
            missing += 1
            records.append(
                ArchiveFileAuditRecord(
                    pair_key=pair_key,
                    package_id=pkg_id,
                    relative_path=rel_path,
                    file_exists=False,
                    real_byte_size=0,
                    manifest_sha256=manifest_sha,
                    drive_metadata_sha256=drive_meta_sha,
                    computed_streaming_sha256=None,
                    hash_verified_independently=False,
                    hash_matches_manifest=False,
                    commit_journal_parity=journal_ok,
                    package_parity=pkg_ok,
                    schema_valid=False,
                    qc_status="MISSING",
                    failure_reasons=("file_missing_in_archive",),
                )
            )
            continue

        # Stream chunks to compute independent SHA-256 while accumulating bounded JSON payload
        hasher = sha256()
        byte_size = 0
        payload_buf = bytearray()
        for chunk in chunks:
            if chunk:
                hasher.update(chunk)
                byte_size += len(chunk)
                payload_buf.extend(chunk)
        computed_sha = hasher.hexdigest()
        drive_bytes_read += byte_size

        hash_matches = (manifest_sha is not None) and (computed_sha == str(manifest_sha))
        failures: list[str] = []
        if not hash_matches:
            hash_mismatches += 1
            failures.append("manifest_sha256_mismatch")
        if drive_meta_sha is not None and computed_sha != str(drive_meta_sha):
            failures.append("drive_metadata_sha256_mismatch")

        parsed: dict[str, Any] | None = None
        schema_ok = False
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

        fire_gid = str(parsed["fire_granule_id"]) if parsed and parsed.get("fire_granule_id") else None
        geo_gid = str(parsed["geo_granule_id"]) if parsed and parsed.get("geo_granule_id") else None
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
        if not hash_matches:
            qc_status = "HASH_MISMATCH"
        elif not schema_ok:
            qc_status = "SCHEMA_INVALID"
        elif not (journal_ok and pkg_ok):
            qc_status = "FAIL"
        else:
            qc_status = "PASS"
            passed += 1

        records.append(
            ArchiveFileAuditRecord(
                pair_key=pair_key,
                package_id=pkg_id,
                relative_path=rel_path,
                file_exists=True,
                real_byte_size=byte_size,
                manifest_sha256=str(manifest_sha) if manifest_sha else None,
                drive_metadata_sha256=str(drive_meta_sha) if drive_meta_sha else None,
                computed_streaming_sha256=computed_sha,
                hash_verified_independently=True,
                hash_matches_manifest=hash_matches,
                commit_journal_parity=journal_ok,
                package_parity=pkg_ok,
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
        or schema_failures > 0
        or journal_failures > 0
        or package_failures > 0
        or duplicate_pair_keys > 0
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
        schema_failures=schema_failures,
        journal_parity_failures=journal_failures,
        package_parity_failures=package_failures,
        duplicate_pair_keys=duplicate_pair_keys,
        unique_fire_granule_ids=len(unique_fire_ids),
        unique_geo_granule_ids=len(unique_geo_ids),
        platform_counts=dict(sorted(platform_counts.items())),
        independent_sha256_completed=(audited_count == total_manifest and total_manifest > 0),
        verdict=verdict,
    )
    return records, summary
