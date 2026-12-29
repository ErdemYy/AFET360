"""Comprehensive unit, streaming, resume, audit, dataset production, QA, bundle, and full-notebook tests for WF-ARCHIVE-R + WF-DATASET-R."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any
import zipfile

import httpx
import pytest

from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256
from afet360_api.wildfire_archive.bundle_security import (
    SourceBundleSecurityError,
    safe_extract_source_bundle_zip,
)
from afet360_api.wildfire_archive.checkpoint_store import (
    APPROVED_PRIOR_BUNDLE_SHA256S,
    CheckpointCompatibilityError,
    DriveCheckpointManager,
    SessionLeaseConflictError,
    apply_legacy_pilot_reconciliation_to_checkpoint,
    assess_checkpoint_spatial_completeness,
    merge_audit_records_into_checkpoint,
    verify_and_reuse_audit_evidence,
    verify_audit_completion_set_equality,
)
from afet360_api.wildfire_archive.contracts import (
    MUGLA_AOI_REFERENCE_SHA256,
    DatasetReadinessStatus,
    DatasetSampleRecord,
    LabelQualityGrade,
    SpatialCoverageSummary,
    WildfireObservationStatus,
)
from afet360_api.wildfire_archive.dataset_pipeline import (
    FireObservationPoint,
    audit_split_leakage,
    classify_cell_observation_status,
    cluster_independent_fire_events,
    run_batch_dataset_production,
    run_dataset_qa_and_split,
)
from afet360_api.wildfire_archive.drive_readonly import (
    ArchiveReadOnlyError,
    DriveArchiveConfig,
    DriveDuplicateConflictError,
    DriveIntegrityError,
    ReadOnlyGoogleDriveClient,
    assert_zero_raw_viirs_download,
    detect_duplicate_drive_names,
    parse_retry_after_seconds,
    redact_secret_text,
    resolve_gdrive_credentials,
    validate_oauth_token_uri,
)
from afet360_api.wildfire_archive.feature_store import (
    FEATURE_BUNDLE_SCHEMA_VERSION,
    WildfireFeatureStore,
    prior_completed_calendar_month,
)
from afet360_api.wildfire_archive.integrity_audit import (
    SpatialCoverageAccumulator,
    audit_archive_files,
    merge_spatial_coverage_states,
)
from afet360_api.wildfire_archive.reconciliation import (
    LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS,
    LOCAL_JUL2021_BLOCK_14_PAIR_KEYS,
    reconcile_archive_counts,
    reconcile_legacy_pilot_reuse_records,
)
from afet360_api.wildfire_archive.schema_adapters import (
    build_audit_entries_from_archive,
    compute_manifest_fingerprint,
    index_remote_processed_files,
    parse_commit_journal,
    parse_package_inventories,
    parse_production_ledger,
    validate_progress_summary,
)


def _valid_coverage_payload(
    pair_key: str,
    *,
    platform: str = "NOAA-20",
    acq_ts: str = "2023-07-15T10:30:00.000Z",
    primary_cell_records: list[dict[str, Any]] | None = None,
    sensitivity_cell_records: list[dict[str, Any]] | None = None,
) -> bytes:
    prim_recs = (
        primary_cell_records
        if primary_cell_records is not None
        else [
            {
                "cell_key": "r001_c001",
                "class_counts": {
                    "clear_land": 100,
                    "clouds": 5,
                    "nominal_confidence_fire": 2,
                },
                "metrics": {"land_observation_opportunity": 0.953},
            },
            {
                "cell_key": "r001_c002",
                "class_counts": {
                    "clear_land": 120,
                    "clouds": 5,
                    "nominal_confidence_fire": 0,
                },
                "metrics": {"land_observation_opportunity": 0.96},
            },
        ]
    )
    sens_recs = (
        sensitivity_cell_records
        if sensitivity_cell_records is not None
        else [
            {
                "cell_key": "s001_c001",
                "class_counts": {
                    "clear_land": 60,
                    "clouds": 0,
                    "high_confidence_fire": 1,
                },
                "metrics": {"land_observation_opportunity": 1.0},
            }
        ]
    )
    obj = {
        "schema_version": "afet360.wildfire.viirs_pair_coverage.v1",
        "data_origin": "OBSERVED",
        "pair_key": pair_key,
        "platform": platform,
        "fire_granule_id": f"G_FIRE_{pair_key}",
        "geo_granule_id": f"G_GEO_{pair_key}",
        "acquisition_timestamp_utc": acq_ts,
        "source_revision": "collection_002_2",
        "grid_crs": "EPSG:32635",
        "aoi_reference_sha256": MUGLA_AOI_REFERENCE_SHA256,
        "primary_cell_count_total": 229,
        "sensitivity_cell_count_total": 813,
        "primary_cells_observed": len(prim_recs),
        "sensitivity_cells_observed": len(sens_recs),
        "aoi_metrics": {"valid_land_fraction": 0.92},
        "primary_cell_records": prim_recs,
        "sensitivity_cell_records": sens_recs,
    }
    return json.dumps(obj, sort_keys=True).encode("utf-8")


class InMemoryMockDrive:
    """In-memory Google Drive v3 fake with strict read-only production/ enforcement."""

    def __init__(self) -> None:
        self._seq = 0
        self.scientific_bytes_read = 0
        self.raw_viirs_bytes_downloaded = 0
        self.folders: dict[str, dict[str, Any]] = {}
        self.files: dict[str, dict[str, Any]] = {}
        self.blobs: dict[str, bytes] = {}
        self.allowed_write_folders: set[str] = set()
        self.root_id = self._mk_folder(None, "AFET360_Cloud_Outputs")

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def _mk_folder(self, parent_id: str | None, name: str) -> str:
        fid = self._next_id("fld")
        self.folders[fid] = {
            "id": fid,
            "name": name,
            "parent": parent_id,
            "mimeType": "application/vnd.google-apps.folder",
        }
        return fid

    def seed_file(self, parent_id: str, name: str, data: bytes) -> str:
        fid = self._next_id("fil")
        self.files[fid] = {
            "id": fid,
            "name": name,
            "parent": parent_id,
            "mimeType": "application/octet-stream",
            "size": str(len(data)),
            "sha256Checksum": sha256(data).hexdigest(),
        }
        self.blobs[fid] = data
        return fid

    def resolve_archive_root_id(self) -> str:
        return self.root_id

    def find_child(
        self,
        parent_id: str,
        name: str,
        *,
        mime_type: str | None = None,
        fail_on_duplicate: bool = True,
    ) -> dict[str, Any] | None:
        matches: list[dict[str, Any]] = []
        for item in list(self.folders.values()) + list(self.files.values()):
            if item["parent"] == parent_id and item["name"] == name:
                if mime_type is None or item["mimeType"] == mime_type:
                    matches.append(dict(item))
        if len(matches) > 1 and fail_on_duplicate:
            raise DriveDuplicateConflictError(f"Duplicate item {name}")
        return matches[0] if matches else None

    def list_children(self, parent_id: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in list(self.folders.values()) + list(self.files.values()):
            if item["parent"] == parent_id:
                out.append(dict(item))
        return out

    def stream_file_chunks(
        self,
        file_id: str,
        *,
        chunk_size: int = 1024 * 1024,
        expected_size: int | None = None,
    ) -> list[bytes]:
        data = self.blobs[file_id]
        if expected_size is not None and len(data) != expected_size:
            raise DriveIntegrityError("size mismatch")
        self.scientific_bytes_read += len(data)
        return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)] or [
            b""
        ]

    def read_json_file(
        self,
        file_id: str,
        *,
        max_bytes: int = 32 * 1024 * 1024,
        expected_size: int | None = None,
    ) -> dict[str, Any]:
        raw = b"".join(self.stream_file_chunks(file_id, expected_size=expected_size))
        if len(raw) > max_bytes:
            raise DriveIntegrityError("max_bytes exceeded")
        return dict(json.loads(raw.decode("utf-8")))

    def read_text_file(
        self,
        file_id: str,
        *,
        max_bytes: int = 32 * 1024 * 1024,
        expected_size: int | None = None,
    ) -> str:
        raw = b"".join(self.stream_file_chunks(file_id, expected_size=expected_size))
        if len(raw) > max_bytes:
            raise DriveIntegrityError("max_bytes exceeded")
        return raw.decode("utf-8")

    def ensure_ml_dataset_output_folder(self, root_folder_id: str) -> str:
        parent = root_folder_id
        for seg in ("ml_dataset", "v1"):
            ex = self.find_child(parent, seg)
            parent = str(ex["id"]) if ex else self._mk_folder(parent, seg)
        self.allowed_write_folders.add(parent)
        return parent

    def ensure_output_subfolder(self, parent_output_id: str, name: str) -> str:
        if parent_output_id not in self.allowed_write_folders:
            raise ArchiveReadOnlyError("Outside allowlisted ml_dataset/v1")
        ex = self.find_child(parent_output_id, name)
        fid = str(ex["id"]) if ex else self._mk_folder(parent_output_id, name)
        self.allowed_write_folders.add(fid)
        return fid

    def upload_output_bytes(
        self,
        parent_output_id: str,
        filename: str,
        payload: bytes,
        *,
        mime_type: str = "application/octet-stream",
        verify_remote_stream: bool = False,
    ) -> dict[str, Any]:
        if parent_output_id not in self.allowed_write_folders:
            raise ArchiveReadOnlyError("Outside allowlisted ml_dataset/v1")
        ex = self.find_child(parent_output_id, filename, fail_on_duplicate=True)
        digest = sha256(payload).hexdigest()
        if ex:
            fid = str(ex["id"])
            self.blobs[fid] = payload
            self.files[fid]["size"] = str(len(payload))
            self.files[fid]["sha256Checksum"] = digest
        else:
            fid = self.seed_file(parent_output_id, filename, payload)
        return {
            "id": fid,
            "name": filename,
            "size": str(len(payload)),
            "sha256Checksum": digest,
            "local_sha256": digest,
            "local_size": len(payload),
            "remote_sha256_verified": True,
        }


def test_mugla_reference_sha256_parity() -> None:
    assert MUGLA_AOI_REFERENCE_SHA256 == MUGLA_REFERENCE_SHA256


def test_drive_streaming_401_refresh_429_retry_range_resume_and_upload_integrity() -> (
    None
):
    # 1. OAuth token URI allowlist
    assert validate_oauth_token_uri("https://oauth2.googleapis.com/token").startswith(
        "https://"
    )
    with pytest.raises(ArchiveReadOnlyError):
        validate_oauth_token_uri("https://evil.example.com/token")
    with pytest.raises(ArchiveReadOnlyError):
        validate_oauth_token_uri("http://oauth2.googleapis.com/token")

    assert parse_retry_after_seconds("3") == 3.0
    assert parse_retry_after_seconds("999", max_seconds=30.0) == 30.0

    # 2. Streaming GET with 401 refresh + 429 Retry-After + mid-stream ReadError -> Range 206 resume
    full_payload = b"AFET360_STREAM_PAYLOAD_" + (b"0123456789" * 20)
    calls: dict[str, int] = {"token": 0, "stream": 0}
    slept: list[float] = []

    class InterruptionStream(httpx.SyncByteStream):
        def __init__(self, first_part: bytes) -> None:
            self._part = first_part

        def __iter__(self) -> Any:
            yield self._part
            raise httpx.ReadError("simulated mid-stream disconnect")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "oauth2.googleapis.com":
            calls["token"] += 1
            return httpx.Response(
                200, json={"access_token": f"ya29.tok_{calls['token']}"}
            )
        if request.url.path == "/drive/v3/files/file_stream_1":
            calls["stream"] += 1
            if calls["stream"] == 1:
                return httpx.Response(401, text="expired")
            if calls["stream"] == 2:
                return httpx.Response(
                    429, headers={"Retry-After": "2"}, text="rate limited"
                )
            if calls["stream"] == 3:
                return httpx.Response(
                    200,
                    headers={"Content-Length": str(len(full_payload))},
                    stream=InterruptionStream(full_payload[:50]),
                )
            # 4th call must send Range: bytes=50-
            assert request.headers.get("Range") == "bytes=50-"
            rest = full_payload[50:]
            return httpx.Response(
                206,
                headers={
                    "Content-Range": f"bytes 50-{len(full_payload) - 1}/{len(full_payload)}",
                    "Content-Length": str(len(rest)),
                },
                content=rest,
            )
        if request.url.path == "/drive/v3/files" and request.method == "GET":
            return httpx.Response(200, json={"files": []})
        if request.url.path == "/upload/drive/v3/files" and request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "id": "up_bad",
                    "name": "bad.json",
                    "size": "999999",
                    "sha256Checksum": "0" * 64,
                },
            )
        return httpx.Response(404)

    fake_secret = "GOCSPX" + "-unit-test-placeholder"
    fake_refresh = "1//" + "0gUnitTestPlaceholder"
    cfg = DriveArchiveConfig(
        client_id="cid", client_secret=fake_secret, refresh_token=fake_refresh
    )
    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    drive = ReadOnlyGoogleDriveClient(
        cfg, http_client=http_client, sleep_fn=lambda s: slept.append(s)
    )

    chunks = list(
        drive.stream_file_chunks(
            "file_stream_1", chunk_size=50, expected_size=len(full_payload)
        )
    )
    assert b"".join(chunks) == full_payload
    assert drive.token_refresh_count == 2  # initial + 401 refresh
    assert drive.retry_count == 2  # 429 + mid-stream ReadError
    assert drive.stream_resume_count == 1
    assert 2.0 in slept

    # 3. Upload hash/size mismatch raises DriveIntegrityError
    drive._allowed_write_folder_ids.add("ml_out")
    with pytest.raises(DriveIntegrityError, match="size mismatch"):
        drive.upload_output_bytes("ml_out", "bad.json", b'{"ok":true}')

    # 4. Duplicate filename detection helper
    dupes = detect_duplicate_drive_names(
        [
            {"id": "1", "name": "a.json"},
            {"id": "2", "name": "a.json"},
            {"id": "3", "name": "b.json"},
        ]
    )
    assert list(dupes.keys()) == ["a.json"]
    http_client.close()


def test_pr9_schema_adapters_and_audit_defects_never_pass() -> None:
    # PR #9 commit journal uses PAIR_COMMITTED
    journal_txt = "\n".join(
        [
            json.dumps(
                {"event": "PAIR_COMMITTED", "pair_key": "K_OK", "package_id": "pkg-04"}
            ),
            json.dumps(
                {
                    "event": "PAIR_COMMITTED",
                    "pair_key": "K_DRIVE_HASH_BAD",
                    "package_id": "pkg-04",
                }
            ),
            json.dumps(
                {
                    "event": "PAIR_COMMITTED",
                    "pair_key": "K_SIZE_BAD",
                    "package_id": "pkg-04",
                }
            ),
            json.dumps(
                {
                    "event": "PAIR_COMMITTED",
                    "pair_key": "K_REMOTE_DUP",
                    "package_id": "pkg-04",
                }
            ),
            "NOT_VALID_JSON",
        ]
    )
    pj = parse_commit_journal(journal_txt)
    assert "K_OK" in pj.committed_pair_keys
    assert pj.malformed_lines == (5,)

    p_ok = _valid_coverage_payload("K_OK")
    p_ok_sha = sha256(p_ok).hexdigest()
    p_drv = _valid_coverage_payload("K_DRIVE_HASH_BAD")
    p_drv_sha = sha256(p_drv).hexdigest()
    p_sz = _valid_coverage_payload("K_SIZE_BAD")
    p_sz_sha = sha256(p_sz).hexdigest()
    p_dup = _valid_coverage_payload("K_REMOTE_DUP")
    p_dup_sha = sha256(p_dup).hexdigest()

    remote_idx = index_remote_processed_files(
        {
            "pkg-04": [
                {
                    "id": "f1",
                    "name": "K_OK.coverage.json",
                    "size": str(len(p_ok)),
                    "sha256Checksum": p_ok_sha,
                },
                {
                    "id": "f2",
                    "name": "K_DRIVE_HASH_BAD.coverage.json",
                    "size": str(len(p_drv)),
                    "sha256Checksum": "f" * 64,
                },
                {
                    "id": "f3",
                    "name": "K_SIZE_BAD.coverage.json",
                    "size": str(len(p_sz) + 10),
                    "sha256Checksum": p_sz_sha,
                },
                {
                    "id": "f4a",
                    "name": "K_REMOTE_DUP.coverage.json",
                    "size": str(len(p_dup)),
                    "sha256Checksum": p_dup_sha,
                },
                {
                    "id": "f4b",
                    "name": "K_REMOTE_DUP.coverage.json",
                    "size": str(len(p_dup)),
                    "sha256Checksum": p_dup_sha,
                },
            ]
        }
    )
    assert remote_idx.duplicate_filename_keys == ("K_REMOTE_DUP",)

    inv = parse_package_inventories(
        [
            (
                "pkg-04_inventory.json",
                {
                    "schema_version": "afet360.wildfire.production_package_inventory.v1",
                    "package_id": "pkg-04",
                    "aoi_reference_sha256": MUGLA_AOI_REFERENCE_SHA256,
                    "grid_crs": "EPSG:32635",
                    "pairs": [
                        {"pair_key": "K_OK"},
                        {"pair_key": "K_DRIVE_HASH_BAD"},
                        {"pair_key": "K_SIZE_BAD"},
                        {"pair_key": "K_REMOTE_DUP"},
                    ],
                },
            )
        ]
    )
    led = parse_production_ledger(
        {
            "schema_version": "afet360.wildfire.production_ledger.v1",
            "packages": {
                "pkg-04": {
                    "pair_records": {
                        "K_OK": {
                            "pair_key": "K_OK",
                            "status": "COMPLETED",
                            "output_sha256": p_ok_sha,
                        },
                        "K_DRIVE_HASH_BAD": {
                            "pair_key": "K_DRIVE_HASH_BAD",
                            "status": "COMPLETED",
                            "output_sha256": p_drv_sha,
                        },
                        "K_SIZE_BAD": {
                            "pair_key": "K_SIZE_BAD",
                            "status": "COMPLETED",
                            "output_sha256": p_sz_sha,
                        },
                        "K_REMOTE_DUP": {
                            "pair_key": "K_REMOTE_DUP",
                            "status": "COMPLETED",
                            "output_sha256": p_dup_sha,
                        },
                    }
                }
            },
        }
    )
    assert led.schema_valid
    prog_ok, _ = validate_progress_summary(
        {
            "schema_version": "afet360.wildfire.production_progress_summary.v1",
            "completed_granule_count_total_viirs": 4,
        }
    )
    assert prog_ok

    entries = build_audit_entries_from_archive(
        inventories=inv, ledger=led, remote_index=remote_idx
    )
    blobs = {"f1": p_ok, "f2": p_drv, "f3": p_sz, "f4a": p_dup}
    acc = SpatialCoverageAccumulator()
    seen_across: set[str] = set()
    records, summary = audit_archive_files(
        manifest_entries=entries,
        commit_journal_keys=pj.committed_pair_keys,
        package_index_by_pair=inv.package_index_by_pair,
        chunk_provider=lambda e: (
            [blobs[e["file_id"]]] if e.get("file_id") in blobs else None
        ),
        archive_root_label="LOCAL_TEST",
        execution_environment="LOCAL_OFFLINE_TEST",
        previously_seen_pair_keys=seen_across,
        spatial_accumulator=acc,
    )
    by_key = {r.pair_key: r for r in records}
    assert by_key["K_OK"].qc_status == "PASS"
    # Drive metadata hash mismatch MUST NEVER return PASS
    assert by_key["K_DRIVE_HASH_BAD"].qc_status == "HASH_MISMATCH"
    assert not by_key["K_DRIVE_HASH_BAD"].drive_metadata_hash_matches
    # Byte size mismatch MUST NEVER return PASS
    assert by_key["K_SIZE_BAD"].qc_status == "FAIL"
    assert not by_key["K_SIZE_BAD"].byte_size_matches
    # Duplicate remote file MUST NEVER return PASS
    assert by_key["K_REMOTE_DUP"].qc_status == "FAIL"
    assert by_key["K_REMOTE_DUP"].duplicate_remote_file_count == 2
    assert summary.verdict == "INTEGRITY_DEFECTS_FOUND"

    # Cross-batch duplicate protection: re-auditing K_OK in batch 2 must fail as duplicate
    recs2, _ = audit_archive_files(
        manifest_entries=[entries[0]],
        commit_journal_keys=pj.committed_pair_keys,
        package_index_by_pair=inv.package_index_by_pair,
        chunk_provider=lambda e: [blobs[e["file_id"]]],
        archive_root_label="LOCAL_TEST",
        execution_environment="LOCAL_OFFLINE_TEST",
        previously_seen_pair_keys=seen_across,
    )
    assert recs2[0].qc_status == "FAIL"
    assert "duplicate_pair_key_across_batches" in recs2[0].failure_reasons

    # Real spatial coverage summary (NOT hardcoded 229/813)
    cov = acc.build_summary()
    assert cov.primary_cell_count == 229
    assert cov.observed_primary_cells_with_valid_passes == 2
    assert cov.primary_cells_with_fire_detected == 1
    assert cov.primary_cells_valid_no_fire == 1
    assert cov.missing_or_invalid_primary_cells == 227
    assert cov.observed_sensitivity_cells_with_valid_passes == 1
    assert cov.sensitivity_cells_with_fire_detected == 1
    assert cov.is_national_coverage is False


def test_drive_versioned_checkpoint_cross_session_resume_and_lease(
    tmp_path: Path,
) -> None:
    drive = InMemoryMockDrive()
    out_id = drive.ensure_ml_dataset_output_folder(drive.root_id)
    ckpt_folder = drive.ensure_output_subfolder(out_id, "checkpoints")

    manifest_keys = ["p1", "p2", "p3"]
    fp1 = compute_manifest_fingerprint(
        manifest_pair_keys=manifest_keys,
        package_index_by_pair={k: "pkg-04" for k in manifest_keys},
        ledger_pair_records={k: {"output_sha256": "a" * 64} for k in manifest_keys},
    )
    bundle_sha = "b" * 64

    mgr1 = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "sess1",
        session_id="sess_1",
        manifest_fingerprint=fp1,
        source_bundle_sha256=bundle_sha,
    )
    mgr1.acquire_lease()

    # Concurrent session 2 MUST be blocked by active lease
    mgr_conflict = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "sess_conflict",
        session_id="sess_conflict",
        manifest_fingerprint=fp1,
        source_bundle_sha256=bundle_sha,
    )
    with pytest.raises(SessionLeaseConflictError):
        mgr_conflict.acquire_lease()

    ckpt = mgr1.load_latest_checkpoint(manifest_pair_keys=manifest_keys)
    assert ckpt.pending_pair_keys == ("p1", "p2", "p3")

    # Session 1 completes p1 and publishes v2 checkpoint, then releases lease
    p1_bytes = _valid_coverage_payload("p1")
    p1_sha = sha256(p1_bytes).hexdigest()
    recs1, _ = audit_archive_files(
        manifest_entries=[
            {"pair_key": "p1", "package_id": "pkg-04", "manifest_sha256": p1_sha}
        ],
        commit_journal_keys={"p1"},
        package_index_by_pair={"p1": "pkg-04"},
        chunk_provider=lambda _e: [p1_bytes],
        archive_root_label="TEST",
        execution_environment="LOCAL_OFFLINE_TEST",
    )
    ckpt = merge_audit_records_into_checkpoint(
        checkpoint=ckpt,
        records=recs1,
        manifest_pair_keys=manifest_keys,
        drive_scientific_bytes_read=len(p1_bytes),
        wall_seconds_elapsed=1.0,
    )
    pub = mgr1.publish_checkpoint(ckpt)
    assert pub["checkpoint"].checkpoint_version == 2
    mgr1.release_lease()

    # Session 2 with DIFFERENT manifest fingerprint MUST fail compatibility check
    mgr_bad_fp = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "sess_bad",
        session_id="sess_bad",
        manifest_fingerprint="c" * 64,
        source_bundle_sha256=bundle_sha,
    )
    with pytest.raises(CheckpointCompatibilityError, match="manifest_fingerprint"):
        mgr_bad_fp.load_latest_checkpoint(manifest_pair_keys=manifest_keys)

    # Session 2 with matching fingerprint + bundle SHA resumes cleanly after restart
    mgr2 = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "sess2",
        session_id="sess_2",
        manifest_fingerprint=fp1,
        source_bundle_sha256=bundle_sha,
    )
    mgr2.acquire_lease()
    resumed = mgr2.load_latest_checkpoint(manifest_pair_keys=manifest_keys)
    assert resumed.completed_pair_keys == ("p1",)
    assert resumed.pending_pair_keys == ("p2", "p3")

    # Set equality check rejects incomplete set even if someone tries to pass wrong keys
    ok_eq, reasons = verify_audit_completion_set_equality(resumed, manifest_keys)
    assert not ok_eq and any("missing_completed_pair_keys" in r for r in reasons)
    mgr2.release_lease()


def test_reconcile_archive_counts_set_difference_proof() -> None:
    manifest_keys = [f"pair_{i:04d}" for i in range(8189)]
    overflow_4 = [f"overflow_{i}" for i in range(4)]
    local_14 = manifest_keys[:14]

    report = reconcile_archive_counts(
        reference_baseline_count=8193,
        manifest_pair_keys=manifest_keys,
        drive_processed_pair_keys=manifest_keys,
        ledger_completed_pair_keys=manifest_keys,
        journal_committed_pair_keys=manifest_keys,
        cumulative_viirs_counter_reported=8203,
        overflow_pair_keys=overflow_4,
        pilot_reused_pair_keys=manifest_keys[:5],
        local_historical_block_pair_keys=local_14,
        drive_audit_executed=True,
    )
    assert report.delta_baseline_minus_manifest == 4
    assert report.delta_cumulative_minus_manifest == 14
    assert report.reconciliation_status == "FULLY_RECONCILED_BY_SET_PROOF"


def test_spatial_coverage_rejects_pilot_as_national() -> None:
    with pytest.raises(ValueError, match="national coverage"):
        SpatialCoverageSummary(
            aoi_name="Mugla Pilot AOI v1",
            aoi_reference_sha256=MUGLA_AOI_REFERENCE_SHA256,
            provinces_covered_count=1,
            is_national_coverage=True,
            observed_primary_cells_with_valid_passes=10,
            observed_sensitivity_cells_with_valid_passes=20,
        )


def test_seven_state_label_classification_and_event_clustering() -> None:
    st, gr, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=3,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.05,
        spatial_coverage_fraction=0.95,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert (st, gr, tgt) == (
        WildfireObservationStatus.FIRE_DETECTED,
        LabelQualityGrade.HIGH_VERIFIED,
        1,
    )

    st, gr, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.10,
        spatial_coverage_fraction=0.90,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert (st, gr, tgt) == (
        WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED,
        LabelQualityGrade.HIGH_VERIFIED,
        0,
    )

    for kwargs, exp_status in (
        (
            {
                "pass_count": 0,
                "valid_pixel_count": 0,
                "fire_mask_valid": True,
                "cloud_fraction": 0.0,
                "spatial_coverage_fraction": 0.0,
                "temporal_completeness_verified": True,
            },
            WildfireObservationStatus.NOT_OBSERVED,
        ),
        (
            {
                "pass_count": 2,
                "valid_pixel_count": 120,
                "fire_mask_valid": True,
                "cloud_fraction": 0.60,
                "spatial_coverage_fraction": 0.90,
                "temporal_completeness_verified": True,
            },
            WildfireObservationStatus.CLOUD_OBSCURED,
        ),
        (
            {
                "pass_count": 1,
                "valid_pixel_count": 120,
                "fire_mask_valid": False,
                "cloud_fraction": 0.0,
                "spatial_coverage_fraction": 0.95,
                "temporal_completeness_verified": True,
            },
            WildfireObservationStatus.INVALID_OBSERVATION,
        ),
        (
            {
                "pass_count": 2,
                "valid_pixel_count": 12,
                "fire_mask_valid": True,
                "cloud_fraction": 0.0,
                "spatial_coverage_fraction": 0.95,
                "temporal_completeness_verified": True,
            },
            WildfireObservationStatus.INSUFFICIENT_COVERAGE,
        ),
        (
            {
                "pass_count": 2,
                "valid_pixel_count": 120,
                "fire_mask_valid": True,
                "cloud_fraction": 0.05,
                "spatial_coverage_fraction": 0.95,
                "temporal_completeness_verified": False,
            },
            WildfireObservationStatus.UNKNOWN,
        ),
    ):
        st2, _, tgt2, _ = classify_cell_observation_status(
            fire_pixel_count=0, acquisition_complete=True, **kwargs
        )  # type: ignore[arg-type]
        assert st2 == exp_status and tgt2 is None

    t0 = datetime(2023, 7, 15, 10, 0, tzinfo=UTC)
    obs = [
        FireObservationPoint("o1", "cell_001", t0, "NOAA-20"),
        FireObservationPoint("o2", "cell_001", t0 + timedelta(hours=12), "Suomi-NPP"),
        FireObservationPoint("o3", "cell_001", t0 + timedelta(days=10), "NOAA-20"),
    ]
    mapping = cluster_independent_fire_events(obs, max_temporal_gap_hours=48)
    assert mapping["o1"] == mapping["o2"] != mapping["o3"]


def test_real_batch_dataset_production_qa_and_leakage_audit(tmp_path: Path) -> None:
    payloads: dict[str, dict[str, Any]] = {}
    for day_i in range(1, 7):
        for pass_i, hour in enumerate((1, 13)):
            pk = f"NOAA-20_2023070{day_i}T{hour:02d}0000.000Z"
            prim_recs = [
                {
                    "cell_key": "r001_c001",
                    "class_counts": {
                        "clear_land": 100,
                        "clouds": 5,
                        "nominal_confidence_fire": 2 if day_i in (1, 5) else 0,
                    },
                    "metrics": {"land_observation_opportunity": 0.95},
                },
                {
                    "cell_key": "r001_c002",
                    "class_counts": {
                        "clear_land": 10,
                        "clouds": 90,
                        "nominal_confidence_fire": 0,
                    },
                    "metrics": {"land_observation_opportunity": 0.10},
                },
            ]
            payloads[pk] = json.loads(
                _valid_coverage_payload(
                    pk,
                    acq_ts=f"2023-07-0{day_i}T{hour:02d}:00:00.000Z",
                    primary_cell_records=prim_recs,
                )
            )

    uploaded: dict[str, bytes] = {}

    def _upload(fname: str, data: bytes, _mime: str) -> dict[str, Any]:
        uploaded[fname] = data
        return {
            "id": f"up_{fname}",
            "name": fname,
            "local_sha256": sha256(data).hexdigest(),
        }

    res = run_batch_dataset_production(
        verified_pair_keys=list(payloads.keys()),
        payload_provider=lambda k: payloads.get(k),
        output_dir=tmp_path / "batches",
        upload_fn=_upload,
        feature_lookup=lambda gid, _cut: {
            "terrain_features": {"terrain_elevation_m": 420.0}
        },
        require_parquet=False,
        cleanup_local_after_upload=True,
        is_synthetic=True,
    )
    assert res["total_samples"] == 12
    assert res["positive_samples"] == 2
    assert res["valid_negative_samples"] == 4
    assert res["unknown_or_excluded_samples"] == 6  # cloudy cell NEVER coerced to 0
    assert res["status"] == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT.value
    # Local temp file was cleaned after verified upload
    assert not Path(res["batches"][0]["jsonl_gz_path"]).exists()

    # Re-hydrate from uploaded bytes and run QA + Split
    verify_dir = tmp_path / "qa_verify"
    verify_dir.mkdir()
    qa_inputs = []
    for b in res["batches"]:
        gz_name = Path(b["jsonl_gz_path"]).name
        p = verify_dir / gz_name
        p.write_bytes(uploaded[gz_name])
        qa_inputs.append(
            {"jsonl_gz_path": str(p), "jsonl_gz_sha256": b["jsonl_gz_sha256"]}
        )

    qa, split_manifest = run_dataset_qa_and_split(
        batch_files=qa_inputs,
        aoi_coverage_label="Mugla Pilot AOI v1 (synthetic fixture)",
        is_synthetic=True,
    )
    assert qa.total_unique_samples == 12
    assert qa.positive_labels == 2
    assert qa.valid_negative_labels == 4
    assert qa.unknown_or_excluded_labels == 6
    assert qa.feature_missingness["terrain_elevation_m"] == 0.0
    assert (
        qa.feature_missingness["met_temp_2m_c"] == 1.0
    )  # Missing features NEVER fabricated!
    assert qa.event_group_leakage_violations == 0
    assert qa.spatial_leakage_violations == 0
    assert qa.temporal_leakage_violations == 0
    assert qa.split_manifest_sha256 == split_manifest["manifest_sha256"]
    assert qa.readiness_status == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT


def test_leakage_auditor_catches_tampered_split() -> None:
    base = datetime(2023, 7, 1, 0, 0, tzinfo=UTC)
    s1 = DatasetSampleRecord(
        sample_id="s1",
        grid_id="g1",
        spatial_support={"crs": "EPSG:32635"},
        observation_time=base + timedelta(hours=24),
        information_cutoff_time=base,
        forecast_horizon=24,
        meteorological_features={},
        drought_features={},
        vegetation_features={},
        terrain_features={},
        fire_target=1,
        observation_status=WildfireObservationStatus.FIRE_DETECTED,
        label_quality=LabelQualityGrade.HIGH_VERIFIED,
        independent_event_id="evt_leak",
        source_revision="v1",
        provenance={},
        is_synthetic=True,
    )
    s2 = s1.model_copy(
        update={
            "sample_id": "s2",
            "information_cutoff_time": base + timedelta(days=10),
            "observation_time": base + timedelta(days=11),
        }
    )
    tampered_split = {
        "train_end_utc": (base + timedelta(days=5)).isoformat(),
        "val_end_utc": (base + timedelta(days=20)).isoformat(),
        "effective_embargo_hours": 72,
        "assignments": {"s1": "TRAIN", "s2": "SPATIAL_HOLDOUT_TEST"},
    }
    leak = audit_split_leakage(samples=[s1, s2], split_manifest=tampered_split)
    assert leak["event_group_leakage_violations"] == 1
    assert leak["spatial_leakage_violations"] == 1


def test_safe_zip_extraction_and_clean_bundle_import_smoke(tmp_path: Path) -> None:
    # 1. Zip-slip rejection
    bad_zip = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.py", "print('evil')")
    bad_sha = sha256(bad_zip.read_bytes()).hexdigest()
    with pytest.raises(SourceBundleSecurityError, match="Unsafe ZIP path"):
        safe_extract_source_bundle_zip(
            zip_path=bad_zip, expected_sha256=bad_sha, dest_dir=tmp_path / "out_bad"
        )

    # 2. Build real source bundle, safely extract, and import in clean isolated Python subprocess
    from scripts.wildfire_archive_dataset import build_kaggle_dataset_source_bundle

    zpath, _, digest = build_kaggle_dataset_source_bundle(tmp_path / "rel")
    extract_dir = tmp_path / "extracted"
    res = safe_extract_source_bundle_zip(
        zip_path=zpath, expected_sha256=digest, dest_dir=extract_dir
    )
    assert res["verified"] is True

    # Clean Python import smoke test with PYTHONPATH strictly limited to extracted bundle
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(extract_dir / "apps" / "api")
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import afet360_api.wildfire_archive as wa; "
                "assert hasattr(wa, 'run_batch_dataset_production'); "
                "assert hasattr(wa, 'DriveCheckpointManager'); "
                "assert hasattr(wa, 'parse_commit_journal'); "
                "print('CLEAN_IMPORT_OK')"
            ),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Clean import failed: {proc.stderr}"
    assert "CLEAN_IMPORT_OK" in proc.stdout


def _make_mini_feature_bundle_zip(tmp_path: Path) -> tuple[Path, str]:
    """Create a tiny valid SHA-256-verified Feature Bundle ZIP for offline tests."""
    import gzip as _gzip

    def _gz(obj: Any) -> bytes:
        return _gzip.compress(json.dumps(obj, sort_keys=True).encode("utf-8"), mtime=0)

    def _js(obj: Any) -> bytes:
        return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8")

    members = {
        "spatial_crosswalk.json": _js(
            {
                "cells": {
                    "r001_c001": {
                        "centroid_lat": 37.1,
                        "centroid_lon": 28.3,
                        "era5_point_id": "era5_37.00N_28.25E",
                        "drought_cell_id": "era5l_r054_c028",
                    },
                    "r001_c002": {
                        "centroid_lat": 37.2,
                        "centroid_lon": 28.4,
                        "era5_point_id": "era5_37.00N_28.25E",
                        "drought_cell_id": "era5l_r054_c028",
                    },
                }
            }
        ),
        "terrain_mugla_229.json": _js(
            {
                "cells": {
                    "r001_c001": {
                        "terrain_elevation_m": 420.5,
                        "terrain_elevation_std_m": 35.0,
                        "terrain_slope_deg": 12.4,
                        "terrain_slope_std_deg": 4.1,
                        "terrain_aspect_sin": 0.5,
                        "terrain_aspect_cos": 0.866,
                    },
                    "r001_c002": {
                        "terrain_elevation_m": 180.0,
                        "terrain_elevation_std_m": 15.0,
                        "terrain_slope_deg": 5.2,
                        "terrain_slope_std_deg": 1.8,
                        "terrain_aspect_sin": -0.2,
                        "terrain_aspect_cos": 0.98,
                    },
                }
            }
        ),
        "land_cover_worldcover_2021_229.json": _js(
            {
                "cells": {
                    "r001_c001": {
                        "veg_worldcover_forest_frac": 0.72,
                        "veg_worldcover_water_frac": 0.0,
                    },
                    "r001_c002": {
                        "veg_worldcover_forest_frac": 0.45,
                        "veg_worldcover_water_frac": 0.05,
                    },
                }
            }
        ),
        "drought_mugla_monthly_2020_2025.json.gz": _gz(
            {
                "cells": {
                    "era5l_r054_c028": {
                        "2023-06": {
                            "drought_spi_3": -1.25,
                            "drought_spei_3": -1.42,
                            "drought_ssmi_root": -0.95,
                        },
                        "2023-07": {
                            "drought_spi_3": -2.80,  # Future incomplete month during July!
                            "drought_spei_3": -2.95,
                            "drought_ssmi_root": -2.10,
                        },
                    }
                }
            }
        ),
        "vegetation_vnp13a1_mugla_2020_2025.json.gz": _gz(
            {
                "composites": [
                    {
                        "granule_title": "VNP13A1.A2023161.h20v05.002",
                        "composite_start_utc": "2023-06-10T00:00:00.000Z",
                        "composite_end_utc": "2023-06-25T23:59:59.000Z",
                        "cells": {"r001_c001": {"ndvi_mean": 0.54, "evi_mean": 0.31}},
                    },
                    {
                        "granule_title": "VNP13A1.A2023185.h20v05.002",
                        "composite_start_utc": "2023-07-04T00:00:00.000Z",
                        "composite_end_utc": "2023-07-19T23:59:59.000Z",
                        "cells": {"r001_c001": {"ndvi_mean": 0.11, "evi_mean": 0.08}},
                    },
                ]
            }
        ),
        "meteorology_era5_mugla_daily_cutoff_2020_2025.json.gz": _gz(
            {
                "points": {
                    "era5_37.00N_28.25E": {
                        f"2023-07-0{d}": {
                            "met_temp_2m_c": 31.0 + d * 0.2,
                            "met_rh_2m_pct": 28.0,
                            "met_wind_10m_ms": 4.5,
                            "met_precip_24h_mm": 0.0,
                        }
                        for d in range(1, 8)
                    }
                }
            }
        ),
    }
    file_hashes = {k: sha256(v).hexdigest() for k, v in sorted(members.items())}
    members["feature_bundle_manifest.json"] = _js(
        {
            "schema_version": FEATURE_BUNDLE_SCHEMA_VERSION,
            "built_at_utc": "2026-12-29T00:00:00+00:00",
            "unavailable_variables": [
                {"variable_id": "veg_vci_vhi", "status": "INSUFFICIENT_INPUTS"}
            ],
            "files": file_hashes,
        }
    )
    zpath = tmp_path / "mini_feature_bundle.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for k, v in sorted(members.items()):
            zf.writestr(k, v)
    return zpath, sha256(zpath.read_bytes()).hexdigest()


def test_full_notebook_sequential_offline_execution_with_synthetic_fixtures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Execute ALL 11 code cells of the R2 Kaggle notebook in APPROVED_DATASET_PRODUCTION mode."""
    nb_path = (
        Path(__file__).resolve().parents[2]
        / "notebooks"
        / "AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb"
    )
    nb_raw = nb_path.read_text(encoding="utf-8")
    assert redact_secret_text(nb_raw) == nb_raw
    nb: dict[str, Any] = json.loads(nb_raw)
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 11
    assert "AUDIT_RECONCILIATION_ONLY" in nb_raw
    assert "FEATURE_PREFLIGHT_ONLY" in nb_raw
    assert "APPROVED_DATASET_PRODUCTION" in nb_raw
    assert "MODEL_TRAINING_STARTED = False" in nb_raw

    feat_zip, feat_sha = _make_mini_feature_bundle_zip(tmp_path)

    # Seed an in-memory Drive with realistic PR #9 structure + synthetic coverage fixtures
    mock_drive = InMemoryMockDrive()
    prod_id = mock_drive._mk_folder(mock_drive.root_id, "production")
    inv_id = mock_drive._mk_folder(prod_id, "inventory")
    ck_id = mock_drive._mk_folder(prod_id, "checkpoints")
    proc_id = mock_drive._mk_folder(prod_id, "processed")
    man_id = mock_drive._mk_folder(prod_id, "manifests")
    pkg_proc_id = mock_drive._mk_folder(proc_id, "pkg-04")

    pairs_spec = []
    ledger_recs = {}
    journal_lines = []
    for day_i in range(1, 5):
        for hour in (1, 13):
            pk = f"NOAA-20_2023070{day_i}T{hour:02d}0000.000Z"
            prim_recs = [
                {
                    "cell_key": "r001_c001",
                    "class_counts": {
                        "clear_land": 100,
                        "clouds": 5,
                        "nominal_confidence_fire": 2 if day_i == 2 else 0,
                    },
                    "metrics": {"land_observation_opportunity": 0.95},
                },
                {
                    "cell_key": "r001_c002",
                    "class_counts": {
                        "clear_land": 110,
                        "clouds": 4,
                        "nominal_confidence_fire": 0,
                    },
                    "metrics": {"land_observation_opportunity": 0.96},
                },
            ]
            blob = _valid_coverage_payload(
                pk,
                acq_ts=f"2023-07-0{day_i}T{hour:02d}:00:00.000Z",
                primary_cell_records=prim_recs,
            )
            bsha = sha256(blob).hexdigest()
            mock_drive.seed_file(pkg_proc_id, f"{pk}.coverage.json", blob)
            pairs_spec.append({"pair_key": pk, "platform": "NOAA-20"})
            ledger_recs[pk] = {
                "pair_key": pk,
                "status": "COMPLETED",
                "output_sha256": bsha,
                "output_relative_path": f"processed/pkg-04/{pk}.coverage.json",
                "output_byte_size": len(blob),
            }
            journal_lines.append(
                json.dumps(
                    {
                        "event": "PAIR_COMMITTED",
                        "pair_key": pk,
                        "package_id": "pkg-04",
                        "output_sha256": bsha,
                    }
                )
            )

    mock_drive.seed_file(
        inv_id,
        "pkg-04_inventory.json",
        json.dumps(
            {
                "schema_version": "afet360.wildfire.production_package_inventory.v1",
                "package_id": "pkg-04",
                "aoi_reference_sha256": MUGLA_AOI_REFERENCE_SHA256,
                "grid_crs": "EPSG:32635",
                "pairs": pairs_spec,
            }
        ).encode("utf-8"),
    )
    mock_drive.seed_file(
        ck_id,
        "production_ledger.json",
        json.dumps(
            {
                "schema_version": "afet360.wildfire.production_ledger.v1",
                "packages": {"pkg-04": {"pair_records": ledger_recs}},
            }
        ).encode("utf-8"),
    )
    mock_drive.seed_file(
        ck_id, "commit_journal.jsonl", ("\n".join(journal_lines) + "\n").encode("utf-8")
    )
    mock_drive.seed_file(
        man_id,
        "progress_summary.json",
        json.dumps(
            {
                "schema_version": "afet360.wildfire.production_progress_summary.v1",
                "completed_granule_count_total_viirs": len(pairs_spec),
            }
        ).encode("utf-8"),
    )

    monkeypatch.setenv("AFET360_SYNTHETIC_FIXTURE_TEST", "1")
    monkeypatch.setenv("AFET360_EXECUTION_MODE", "APPROVED_DATASET_PRODUCTION")
    monkeypatch.setenv("AFET360_APPROVE_DATASET_PRODUCTION", "1")
    monkeypatch.setenv("AFET360_ALLOW_NO_PYARROW", "1")
    monkeypatch.setenv("AFET360_WORK_DIR", str(tmp_path / "nb_work"))
    monkeypatch.setenv("AFET360_BUNDLE_DIR", str(Path(__file__).resolve().parents[2]))
    monkeypatch.setenv("AFET360_LOCAL_FEATURE_BUNDLE_ZIP", str(feat_zip))
    monkeypatch.setenv("AFET360_FEATURE_BUNDLE_SHA256", feat_sha)
    monkeypatch.setenv("AFET360_REF_BASELINE_COUNT", str(len(pairs_spec)))
    monkeypatch.setenv("AFET360_SESSION_ID", "offline_nb_r2_sess_1")

    ns: dict[str, Any] = {"drive": mock_drive}
    for idx, cell in enumerate(code_cells, start=1):
        src = "".join(cell["source"])
        exec(compile(src, f"<cell-{idx:02d}>", "exec"), ns)

    assert ns["MODEL_TRAINING_STARTED"] is False
    assert ns["drive"].raw_viirs_bytes_downloaded == 0
    assert ns["spatial_summary"].is_national_coverage is False
    assert ns["qa_report"].total_unique_samples == 8
    assert ns["qa_report"].positive_labels == 1
    assert ns["qa_report"].valid_negative_labels == 7
    assert ns["qa_report"].temporal_leakage_violations == 0
    assert ns["qa_report"].feature_missingness["terrain_elevation_m"] == 0.0
    assert ns["qa_report"].feature_missingness["met_temp_2m_c"] == 0.0
    assert ns["qa_report"].feature_missingness["drought_spi_3"] == 0.0
    assert ns["qa_report"].feature_missingness["veg_vci"] == 1.0  # Never fabricated!
    assert (
        ns["qa_report"].readiness_status
        == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT
    )

    report_names = {f["name"] for f in mock_drive.list_children(ns["ML_REPORTS_ID"])}
    assert any(n.endswith("legacy_pilot_reconciliation.json") for n in report_names)
    assert any(n.endswith("count_reconciliation_report.json") for n in report_names)
    assert any(n.endswith("dataset_quality_report.json") for n in report_names)
    assert any(n.endswith("training_split_manifest.json") for n in report_names)


def test_legacy_pilot_reconciliation_accepts_valid_and_rejects_fake() -> None:
    """Verify 5 pkg-04 pilot reuse reconciliation and strict rejection of forged attempts."""
    entries = []
    blobs: dict[str, bytes] = {}
    ledger_recs: dict[str, dict[str, Any]] = {}
    pkg_idx: dict[str, str] = {}

    for pk in LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS:
        raw = _valid_coverage_payload(
            pk, platform=pk.split("_")[0], acq_ts="2021-05-01T11:00:00.000Z"
        )
        bsha = sha256(raw).hexdigest()
        blobs[pk] = raw
        pkg_idx[pk] = "pkg-04"
        ledger_recs[pk] = {
            "pair_key": pk,
            "status": "COMPLETED",
            "reused_from_pilot": True,
            "output_sha256": bsha,
        }
        entries.append(
            {
                "pair_key": pk,
                "package_id": "pkg-04",
                "manifest_sha256": bsha,
                "drive_metadata_sha256": bsha,
                "expected_byte_size": len(raw),
                "duplicate_remote_file_count": 1,
            }
        )

    # Add two forged/invalid candidates: (1) non-pilot pkg-05 missing journal, (2) corrupted hash pkg-04
    fake_non_pilot = "NOAA-20_20210615T100000.000Z"
    raw_np = _valid_coverage_payload(fake_non_pilot)
    sha_np = sha256(raw_np).hexdigest()
    blobs[fake_non_pilot] = raw_np
    pkg_idx[fake_non_pilot] = "pkg-05"
    ledger_recs[fake_non_pilot] = {
        "pair_key": fake_non_pilot,
        "status": "COMPLETED",
        "reused_from_pilot": False,
        "output_sha256": sha_np,
    }
    entries.append(
        {
            "pair_key": fake_non_pilot,
            "package_id": "pkg-05",
            "manifest_sha256": sha_np,
            "drive_metadata_sha256": sha_np,
            "expected_byte_size": len(raw_np),
            "duplicate_remote_file_count": 1,
        }
    )

    fake_bad_hash = "Suomi-NPP_20210502T000000.000Z"
    raw_bh = _valid_coverage_payload(fake_bad_hash)
    blobs[fake_bad_hash] = raw_bh
    pkg_idx[fake_bad_hash] = "pkg-04"
    ledger_recs[fake_bad_hash] = {
        "pair_key": fake_bad_hash,
        "status": "COMPLETED",
        "reused_from_pilot": True,
        "output_sha256": "0" * 64,
    }
    entries.append(
        {
            "pair_key": fake_bad_hash,
            "package_id": "pkg-04",
            "manifest_sha256": "0" * 64,
            "drive_metadata_sha256": "0" * 64,
            "expected_byte_size": len(raw_bh),
            "duplicate_remote_file_count": 1,
        }
    )

    recs, _ = audit_archive_files(
        manifest_entries=entries,
        commit_journal_keys=set(),  # none in original journal
        package_index_by_pair=pkg_idx,
        chunk_provider=lambda e: [blobs[e["pair_key"]]],
        archive_root_label="TEST",
        execution_environment="LOCAL_OFFLINE_TEST",
    )
    art = reconcile_legacy_pilot_reuse_records(
        audit_records=recs,
        ledger_pair_records=ledger_recs,
        package_index_by_pair=pkg_idx,
    )
    assert art.original_commit_journal_modified is False
    assert art.fabricated_pair_committed_events == 0
    assert art.reconciled_count == 5
    assert {r.pair_key for r in art.records} == set(LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS)
    assert all(
        r.reconciled_status == "VERIFIED_LEGACY_PILOT_REUSE"
        and r.original_audit_qc_status == "FAIL"
        for r in art.records
    )
    rejected_keys = {c["pair_key"] for c in art.rejected_candidates}
    assert rejected_keys == {fake_non_pilot, fake_bad_hash}

    # Verify applying reconciliation to a checkpoint unlocks exact set equality ONLY for valid 5 keys
    from afet360_api.wildfire_archive.contracts import ArchiveAuditCheckpoint

    base_ckpt = ArchiveAuditCheckpoint(
        checkpoint_version=34,
        session_id="test_r2",
        updated_at_utc=datetime.now(UTC),
        manifest_fingerprint="a" * 64,
        source_bundle_sha256="b" * 64,
        stage="AUDIT_IN_PROGRESS",
        completed_pair_keys=(),
        failed_pair_results={
            pk: {"qc_status": "FAIL"} for pk in LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS
        },
        pending_pair_keys=(),
    )
    updated_ckpt = apply_legacy_pilot_reconciliation_to_checkpoint(
        checkpoint=base_ckpt,
        reconciliation_artifact=art,
        manifest_pair_keys=list(LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS),
    )
    assert updated_ckpt.stage == "AUDIT_COMPLETE"
    ok_eq, eq_reasons = verify_audit_completion_set_equality(
        updated_ckpt,
        list(LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS),
        allow_verified_legacy_pilot_reuse=True,
    )
    assert ok_eq and not eq_reasons
    ok_strict, _ = verify_audit_completion_set_equality(
        updated_ckpt,
        list(LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS),
        allow_verified_legacy_pilot_reuse=False,
    )
    assert not ok_strict


def test_checkpoint_v34_migration_evidence_reuse_and_14_pair_proof(
    tmp_path: Path,
) -> None:
    """Verify Checkpoint v34 bundle-upgrade migration, 0B evidence reuse, and 14-pair counter proof."""
    drive = InMemoryMockDrive()
    out_id = drive.ensure_ml_dataset_output_folder(drive.root_id)
    ckpt_folder = drive.ensure_output_subfolder(out_id, "checkpoints")

    prior_bundle_sha = next(iter(APPROVED_PRIOR_BUNDLE_SHA256S))
    new_bundle_sha = "e" * 64
    p1_raw = _valid_coverage_payload("p1")
    p1_sha = sha256(p1_raw).hexdigest()
    p2_raw = _valid_coverage_payload("p2")
    p2_sha = sha256(p2_raw).hexdigest()
    manifest_keys = ["p1", "p2"]
    fp = compute_manifest_fingerprint(
        manifest_pair_keys=manifest_keys,
        package_index_by_pair={"p1": "pkg-04", "p2": "pkg-04"},
        ledger_pair_records={
            "p1": {"output_sha256": p1_sha},
            "p2": {"output_sha256": p2_sha},
        },
    )

    # Session 1 on prior PR #69 bundle writes checkpoint v34 with p1 PASS
    mgr_old = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "old",
        session_id="old_sess",
        manifest_fingerprint=fp,
        source_bundle_sha256=prior_bundle_sha,
    )
    ckpt = mgr_old.load_latest_checkpoint(manifest_pair_keys=manifest_keys)
    recs1, _ = audit_archive_files(
        manifest_entries=[
            {
                "pair_key": "p1",
                "package_id": "pkg-04",
                "manifest_sha256": p1_sha,
                "drive_metadata_sha256": p1_sha,
                "expected_byte_size": len(p1_raw),
            }
        ],
        commit_journal_keys={"p1"},
        package_index_by_pair={"p1": "pkg-04"},
        chunk_provider=lambda _e: [p1_raw],
        archive_root_label="TEST",
        execution_environment="LOCAL_OFFLINE_TEST",
    )
    ckpt = merge_audit_records_into_checkpoint(
        checkpoint=ckpt.model_copy(update={"checkpoint_version": 33}),
        records=recs1,
        manifest_pair_keys=manifest_keys,
        drive_scientific_bytes_read=len(p1_raw),
        wall_seconds_elapsed=10.0,
    )
    pub = mgr_old.publish_checkpoint(ckpt)
    assert pub["checkpoint"].checkpoint_version == 34

    # Session 2 on new R2 bundle migrates v34 checkpoint cleanly without losing p1 evidence!
    mgr_new = DriveCheckpointManager(
        drive=drive,
        checkpoints_folder_id=ckpt_folder,
        local_work_dir=tmp_path / "new",
        session_id="new_sess",
        manifest_fingerprint=fp,
        source_bundle_sha256=new_bundle_sha,
    )
    migrated = mgr_new.load_latest_checkpoint(
        manifest_pair_keys=manifest_keys, strict_compatibility=True
    )
    assert migrated.migrated_from_checkpoint_version == 34
    assert migrated.previous_source_bundle_sha256 == prior_bundle_sha
    assert migrated.source_bundle_sha256 == new_bundle_sha
    assert migrated.completed_pair_keys == ("p1",)

    # Verify audit evidence reuse: p1 reused (0 B re-read), p2 needs re-audit
    reuse = verify_and_reuse_audit_evidence(
        checkpoint=migrated,
        audit_entries=[
            {
                "pair_key": "p1",
                "manifest_sha256": p1_sha,
                "drive_metadata_sha256": p1_sha,
                "expected_byte_size": len(p1_raw),
                "duplicate_remote_file_count": 1,
            },
            {
                "pair_key": "p2",
                "manifest_sha256": p2_sha,
                "drive_metadata_sha256": p2_sha,
                "expected_byte_size": len(p2_raw),
                "duplicate_remote_file_count": 1,
            },
        ],
    )
    assert reuse["reused_pair_keys"] == ("p1",)
    assert reuse["pairs_requiring_reaudit"] == ("p2",)

    # Tampered saved audit artifact SHA-256 forces full re-audit (fail-closed)
    tampered = verify_and_reuse_audit_evidence(
        checkpoint=migrated,
        audit_entries=[
            {
                "pair_key": "p1",
                "manifest_sha256": p1_sha,
                "drive_metadata_sha256": p1_sha,
                "expected_byte_size": len(p1_raw),
                "duplicate_remote_file_count": 1,
            }
        ],
        expected_audit_records_sha256="a" * 64,
        actual_audit_records_sha256="b" * 64,
    )
    assert tampered["reused_pair_count"] == 0
    assert tampered["pairs_requiring_reaudit"] == ("p1",)

    # 14-pair canonical proof: 14/14 overlap with manifest -> canonical 8189 vs cumulative 8203 separated
    assert len(LOCAL_JUL2021_BLOCK_14_PAIR_KEYS) == 14
    manifest_sim = list(LOCAL_JUL2021_BLOCK_14_PAIR_KEYS) + [
        f"pair_{i:04d}" for i in range(8189 - 14)
    ]
    rep = reconcile_archive_counts(
        reference_baseline_count=8193,
        manifest_pair_keys=manifest_sim,
        drive_processed_pair_keys=manifest_sim,
        ledger_completed_pair_keys=manifest_sim,
        journal_committed_pair_keys=manifest_sim,
        cumulative_viirs_counter_reported=8203,
        overflow_pair_keys=["ov1", "ov2", "ov3", "ov4"],
        local_historical_block_pair_keys=list(LOCAL_JUL2021_BLOCK_14_PAIR_KEYS),
        drive_audit_executed=True,
    )
    assert rep.canonical_archive_integrity_status == "VERIFIED_CANONICAL_8189_COMPLETE"
    assert (
        rep.historical_cumulative_counter_status
        == "EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK"
    )
    assert len(rep.local_historical_overlap_with_manifest) == 14
    assert len(rep.local_historical_outside_manifest) == 0


def test_feature_store_real_temporal_matching_and_multi_session_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify strict temporal alignment in WildfireFeatureStore and multi-session chunked resume."""
    zpath, zsha = _make_mini_feature_bundle_zip(tmp_path)
    store = WildfireFeatureStore.from_verified_zip(
        zip_path=zpath, expected_sha256=zsha, extract_dir=tmp_path / "feat_ext"
    )
    ym, m_end = prior_completed_calendar_month(datetime(2023, 7, 15, 0, 0, tzinfo=UTC))
    assert ym == "2023-06" and m_end == datetime(2023, 6, 30, 23, 59, 59, tzinfo=UTC)

    # Cutoff on 2023-07-05 MUST use 2023-06 drought (-1.25), NOT 2023-07 (-2.80),
    # and MUST use 2023-06-25 VNP13A1 (0.54), NOT 2023-07-19 (0.11)!
    feats, meta = store.lookup_features_with_metadata(
        "r001_c001", datetime(2023, 7, 5, 0, 0, tzinfo=UTC)
    )
    assert feats["drought_features"]["drought_spi_3"] == -1.25
    assert feats["vegetation_features"]["veg_ndvi_16d"] == 0.54
    assert feats["vegetation_features"]["veg_vci"] is None
    assert feats["terrain_features"]["terrain_elevation_m"] == 420.5
    assert any(m.get("data_class") == "RETROSPECTIVE_REANALYSIS" for m in meta)

    # Multi-session chunked resume: 2 months (2023-06 and 2023-07); stop after month 1, then resume!
    payloads: dict[str, dict[str, Any]] = {}
    for ym_str in ("202306", "202307"):
        for hour in (1, 13):
            pk = f"NOAA-20_{ym_str}02T{hour:02d}0000.000Z"
            payloads[pk] = json.loads(
                _valid_coverage_payload(
                    pk, acq_ts=f"{ym_str[:4]}-{ym_str[4:6]}-02T{hour:02d}:00:00.000Z"
                )
            )

    committed_log: list[str] = []
    calls = {"n": 0}

    def _stop_after_first_partition() -> bool:
        return len(committed_log) >= 1

    res1 = run_batch_dataset_production(
        verified_pair_keys=list(payloads.keys()),
        payload_provider=lambda k: payloads.get(k),
        output_dir=tmp_path / "b_resume",
        feature_metadata_lookup=store.lookup_features_with_metadata,
        on_partition_committed=lambda b: committed_log.append(str(b["partition_key"])),
        wall_clock_check=_stop_after_first_partition,
        is_synthetic=True,
    )
    assert res1["stopped_wall_clock"] is True
    assert res1["all_partitions_complete"] is False
    assert committed_log == ["2023-06"]

    # Session 2 resumes skipping 2023-06 and completing 2023-07!
    res2 = run_batch_dataset_production(
        verified_pair_keys=list(payloads.keys()),
        payload_provider=lambda k: payloads.get(k),
        output_dir=tmp_path / "b_resume",
        feature_metadata_lookup=store.lookup_features_with_metadata,
        already_committed_partitions=set(committed_log),
        on_partition_committed=lambda b: committed_log.append(str(b["partition_key"])),
        is_synthetic=True,
    )
    assert res2["stopped_wall_clock"] is False
    assert res2["all_partitions_complete"] is True
    assert res2["skipped_partitions"] == ["2023-06"]
    assert committed_log == ["2023-06", "2023-07"]

    # Also verify split-secret credential resolution (3 separate secrets without GDRIVE_OAUTH_JSON)
    monkeypatch.delenv("GDRIVE_OAUTH_JSON", raising=False)
    monkeypatch.setenv("GDRIVE_CLIENT_ID", "unit-cid.apps.googleusercontent.com")
    monkeypatch.setenv("GDRIVE_CLIENT_SECRET", "GOCSPX" + "-split-secret-test")
    monkeypatch.setenv("GDRIVE_REFRESH_TOKEN", "1//" + "0gSplitRefreshTokenTest")
    cfg = resolve_gdrive_credentials(allow_kaggle=False)
    assert cfg.client_id == "unit-cid.apps.googleusercontent.com"
    assert cfg.source_label == "ENV:GDRIVE_REFRESH_TOKEN"
    _ = calls


def test_security_readonly_drive_and_redaction() -> None:
    with pytest.raises(ArchiveReadOnlyError):
        assert_zero_raw_viirs_download(
            url="https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/VNP14IMG.002/x.nc"
        )
    fake_secret = "GOCSPX" + "-unit-test-placeholder"
    fake_refresh = "1//" + "0gUnitTestPlaceholder"
    fake_access = "ya29." + "UnitTestPlaceholder"
    raw_log = (
        f"Authorization: Bearer {fake_access} secret={fake_secret} rt={fake_refresh}"
    )
    redacted = redact_secret_text(raw_log, extra_secrets=(fake_secret, fake_refresh))
    assert fake_secret not in redacted
    assert "ya29." not in redacted
    assert fake_refresh not in redacted


def test_spatial_resume_regression_v34_and_prehotfix_r2_never_reports_complete_or_fabricates(
    tmp_path: Path,
) -> None:
    """Verify v34 empty spatial state and R2 pre-hotfix 5-pair v1 state are NEVER reported complete."""
    from afet360_api.wildfire_archive.contracts import ArchiveAuditCheckpoint

    # PR #69 v34, R2 pre-hotfix, and R2 spatial-resume hotfix bundle hashes must be approved for safe migration
    assert (
        "49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a"
        in APPROVED_PRIOR_BUNDLE_SHA256S
    )
    assert (
        "dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7"
        in APPROVED_PRIOR_BUNDLE_SHA256S
    )
    assert (
        "c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f"
        in APPROVED_PRIOR_BUNDLE_SHA256S
    )

    manifest_keys = [f"NOAA-20_202107{d:02d}T100000.000Z" for d in range(1, 11)] + list(
        LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS
    )

    # Case A: v34 checkpoint with empty spatial_coverage_state (only aggregate counts in completed_pair_results)
    ckpt_v34 = ArchiveAuditCheckpoint(
        schema_version="afet360.wildfire.archive_audit_checkpoint.v2",
        checkpoint_version=34,
        session_id="v34_sess",
        updated_at_utc=datetime.now(UTC),
        manifest_fingerprint="a" * 64,
        source_bundle_sha256="49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a",
        stage="AUDIT_IN_PROGRESS",
        completed_pair_keys=tuple(manifest_keys[:10]),
        completed_pair_results={
            pk: {
                "pair_key": pk,
                "qc_status": "PASS",
                "computed_streaming_sha256": "c" * 64,
                "primary_cells_observed": 199,
                "sensitivity_cells_observed": 651,
            }
            for pk in manifest_keys[:10]
        },
        spatial_coverage_state={},
    )
    assess_v34 = assess_checkpoint_spatial_completeness(
        checkpoint=ckpt_v34, manifest_pair_keys=manifest_keys
    )
    assert assess_v34["spatial_coverage_complete"] is False
    assert assess_v34["can_reconstruct_from_audit_artifacts"] is False
    assert assess_v34["requires_dataset_stream_reconstruction"] is True
    assert assess_v34["missing_spatial_pair_count"] == len(manifest_keys)

    acc_v34 = SpatialCoverageAccumulator.from_state_dict(
        ckpt_v34.spatial_coverage_state
    )
    sum_v34 = acc_v34.build_summary(expected_pair_keys=manifest_keys)
    assert sum_v34.spatial_coverage_complete is False
    assert sum_v34.coverage_completeness_status == "EMPTY_NOT_COMPUTED"
    assert (
        sum_v34.observed_primary_cells_with_valid_passes == 0
    )  # NEVER fabricated from aggregate 199!
    assert sum_v34.primary_cells_with_fire_detected == 0
    assert sum_v34.mean_overpasses_per_day is None

    # Case B: R2 pre-hotfix checkpoint with legacy v1 spatial state containing ONLY 5 legacy pilot pairs
    legacy_v1_state = {
        "schema_version": "afet360.wildfire.spatial_accumulator_state.v1",
        "overpass_count": 5,
        "primary_valid_cells": ["r001_c001", "r001_c002"],
        "primary_fire_cells": [],
        "sensitivity_valid_cells": ["s001_c001"],
        "sensitivity_fire_cells": [],
        "min_timestamp_utc": "2021-05-01T00:30:00+00:00",
        "max_timestamp_utc": "2021-05-01T23:18:00+00:00",
    }
    ckpt_r2_pre = ckpt_v34.model_copy(
        update={
            "schema_version": "afet360.wildfire.archive_audit_checkpoint.v3",
            "checkpoint_version": 35,
            "source_bundle_sha256": "dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7",
            "spatial_coverage_state": legacy_v1_state,
        }
    )
    assess_r2 = assess_checkpoint_spatial_completeness(
        checkpoint=ckpt_r2_pre, manifest_pair_keys=manifest_keys
    )
    assert assess_r2["spatial_coverage_complete"] is False
    assert assess_r2["state_has_exact_pair_tracking"] is False
    assert assess_r2["accumulated_pair_count"] == 5
    assert assess_r2["missing_spatial_pair_count"] == len(manifest_keys) - 5

    acc_r2 = SpatialCoverageAccumulator.from_state_dict(
        ckpt_r2_pre.spatial_coverage_state
    )
    sum_r2 = acc_r2.build_summary(expected_pair_keys=manifest_keys)
    assert sum_r2.spatial_coverage_complete is False
    assert sum_r2.coverage_completeness_status == "PARTIAL_RESUMED_STATE_INCOMPLETE"
    assert sum_r2.accumulated_pair_count == 5
    assert sum_r2.expected_total_pairs == len(manifest_keys)
    assert sum_r2.missing_spatial_pair_count == len(manifest_keys) - 5
    assert (
        sum_r2.mean_overpasses_per_day is None
    )  # Never report misleading 5.0 from 1-day subset!

    # Contract fail-closed guard: incomplete spatial summary can NEVER be marked complete
    with pytest.raises(ValueError, match="can NEVER be marked as complete"):
        SpatialCoverageSummary(
            aoi_name="Mugla Pilot AOI v1",
            aoi_reference_sha256=MUGLA_AOI_REFERENCE_SHA256,
            provinces_covered_count=1,
            is_national_coverage=False,
            observed_primary_cells_with_valid_passes=2,
            observed_sensitivity_cells_with_valid_passes=1,
            spatial_coverage_complete=True,
            coverage_completeness_status="COMPLETE_ALL_VERIFIED_PAIRS",
            accumulated_pair_count=5,
            expected_total_pairs=8189,
            missing_spatial_pair_count=8184,
        )
    _ = tmp_path


def test_spatial_resume_preserves_fire_cells_time_span_and_pair_ids_across_sessions() -> (
    None
):
    """Verify monotonic union preserves fire cells, temporal span, and observation IDs on resume."""
    from afet360_api.wildfire_archive.contracts import ArchiveAuditCheckpoint

    # Session 1: prior PASS pairs with fire detections spanning 2021-02-15 .. 2025-10-31
    acc1 = SpatialCoverageAccumulator()
    p_early = json.loads(
        _valid_coverage_payload(
            "NOAA-20_20210215T100000.000Z",
            acq_ts="2021-02-15T10:00:00.000Z",
            primary_cell_records=[
                {
                    "cell_key": "r010_c010",
                    "class_counts": {"clear_land": 90, "high_confidence_fire": 3},
                },
            ],
            sensitivity_cell_records=[
                {
                    "cell_key": "s010_c010",
                    "class_counts": {"clear_land": 40, "high_confidence_fire": 2},
                },
            ],
        )
    )
    p_late = json.loads(
        _valid_coverage_payload(
            "NOAA-20_20251031T220000.000Z",
            acq_ts="2025-10-31T22:00:00.000Z",
            primary_cell_records=[
                {
                    "cell_key": "r011_c011",
                    "class_counts": {"clear_land": 100, "nominal_confidence_fire": 0},
                },
            ],
            sensitivity_cell_records=[
                {
                    "cell_key": "s011_c011",
                    "class_counts": {"clear_land": 50, "nominal_confidence_fire": 0},
                },
            ],
        )
    )
    assert acc1.update_from_payload(p_early, source="AUDIT_STREAM_FULL") is True
    assert acc1.update_from_payload(p_late, source="AUDIT_STREAM_FULL") is True
    # Idempotency: re-adding p_early must NOT double-count overpass_count
    assert acc1.update_from_payload(p_early, source="AUDIT_STREAM_FULL") is False
    assert acc1.overpass_count == 2

    state1 = acc1.to_state_dict()

    # Session 2: resumes and processes ONLY 5 legacy pilot pairs from 2021-05-01 (0 fire)
    acc2_only_pilot = SpatialCoverageAccumulator()
    pilot_keys = list(LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS)
    for i, pk in enumerate(pilot_keys):
        p_pilot = json.loads(
            _valid_coverage_payload(
                pk,
                platform=pk.split("_")[0],
                acq_ts=f"2021-05-01T0{i}:30:00.000Z",
                primary_cell_records=[
                    {
                        "cell_key": "r012_c012",
                        "class_counts": {
                            "clear_land": 80,
                            "nominal_confidence_fire": 0,
                        },
                    },
                ],
                sensitivity_cell_records=[
                    {
                        "cell_key": "s012_c012",
                        "class_counts": {
                            "clear_land": 45,
                            "nominal_confidence_fire": 0,
                        },
                    },
                ],
            )
        )
        acc2_only_pilot.update_from_payload(p_pilot, source="AUDIT_STREAM_FULL")

    # Monotonic merge via merge_spatial_coverage_states AND merge_audit_records_into_checkpoint
    merged_state = merge_spatial_coverage_states(
        state1, acc2_only_pilot.to_state_dict()
    )
    merged_acc = SpatialCoverageAccumulator.from_state_dict(merged_state)

    all_keys = [
        "NOAA-20_20210215T100000.000Z",
        "NOAA-20_20251031T220000.000Z",
        *pilot_keys,
    ]
    summary = merged_acc.build_summary(expected_pair_keys=all_keys)
    assert summary.spatial_coverage_complete is True
    assert summary.coverage_completeness_status == "COMPLETE_ALL_VERIFIED_PAIRS"
    assert summary.accumulated_pair_count == 7
    assert summary.missing_spatial_pair_count == 0
    # Prior fire cells preserved!
    assert summary.primary_cells_with_fire_detected == 1
    assert summary.sensitivity_cells_with_fire_detected == 1
    # Union of valid cells preserved (r010_c010, r011_c011, r012_c012)
    assert summary.observed_primary_cells_with_valid_passes == 3
    assert summary.observed_sensitivity_cells_with_valid_passes == 3
    # Full 2021-02-15 .. 2025-10-31 temporal span preserved (NOT collapsed to 2021-05-01)!
    assert summary.temporal_span_start_utc == datetime(2021, 2, 15, 10, 0, tzinfo=UTC)
    assert summary.temporal_span_end_utc == datetime(2025, 10, 31, 22, 0, tzinfo=UTC)
    assert merged_acc.accumulated_pair_keys == set(all_keys)

    # Also verify merge_audit_records_into_checkpoint never overwrites prior spatial state
    ckpt = ArchiveAuditCheckpoint(
        checkpoint_version=1,
        session_id="s1",
        updated_at_utc=datetime.now(UTC),
        manifest_fingerprint="a" * 64,
        source_bundle_sha256="b" * 64,
        stage="AUDIT_IN_PROGRESS",
        spatial_coverage_state=state1,
    )
    ckpt2 = merge_audit_records_into_checkpoint(
        checkpoint=ckpt,
        records=[],
        manifest_pair_keys=all_keys,
        drive_scientific_bytes_read=100,
        wall_seconds_elapsed=1.0,
        spatial_coverage_state=acc2_only_pilot.to_state_dict(),
    )
    restored = SpatialCoverageAccumulator.from_state_dict(ckpt2.spatial_coverage_state)
    assert "r010_c010" in restored.primary_fire_cells
    assert restored.accumulated_pair_keys == set(all_keys)


def test_dataset_production_labeling_immune_to_spatial_resume_bug_and_reconstructs_full_spatial(
    tmp_path: Path,
) -> None:
    """Verify model labeling is immune to partial spatial state AND dataset streaming reconstructs full spatial coverage."""
    # Build 2 months: 2021-05 (2 legacy pilot passes without fire + 2 PASS passes with fire)
    # and 2023-07 (2 PASS passes with fire on a different cell).
    payloads: dict[str, dict[str, Any]] = {}
    may_keys = [
        "Suomi-NPP_20210501T003000.000Z",  # legacy pilot (no fire)
        "NOAA-20_20210501T110000.000Z",  # legacy pilot (no fire)
        "NOAA-20_20210515T010000.000Z",  # PASS (fire on r001_c001)
        "NOAA-20_20210515T130000.000Z",  # PASS (no fire)
    ]
    jul_keys = [
        "NOAA-20_20230702T010000.000Z",  # PASS (fire on r001_c002)
        "NOAA-20_20230702T130000.000Z",  # PASS (no fire)
    ]
    for pk in may_keys:
        day = pk.split("_")[1][:8]
        hh = pk.split("T")[1][:2]
        has_fire_c1 = pk == "NOAA-20_20210515T010000.000Z"
        payloads[pk] = json.loads(
            _valid_coverage_payload(
                pk,
                platform=pk.split("_")[0],
                acq_ts=f"{day[:4]}-{day[4:6]}-{day[6:8]}T{hh}:00:00.000Z",
                primary_cell_records=[
                    {
                        "cell_key": "r001_c001",
                        "class_counts": {
                            "clear_land": 100,
                            "clouds": 5,
                            "high_confidence_fire": 3 if has_fire_c1 else 0,
                        },
                    },
                    {
                        "cell_key": "r001_c002",
                        "class_counts": {
                            "clear_land": 110,
                            "clouds": 4,
                            "nominal_confidence_fire": 0,
                        },
                    },
                ],
                sensitivity_cell_records=[
                    {
                        "cell_key": "s001_c001",
                        "class_counts": {
                            "clear_land": 50,
                            "high_confidence_fire": 2 if has_fire_c1 else 0,
                        },
                    },
                ],
            )
        )
    for pk in jul_keys:
        hh = pk.split("T")[1][:2]
        has_fire_c2 = pk == "NOAA-20_20230702T010000.000Z"
        payloads[pk] = json.loads(
            _valid_coverage_payload(
                pk,
                acq_ts=f"2023-07-02T{hh}:00:00.000Z",
                primary_cell_records=[
                    {
                        "cell_key": "r001_c001",
                        "class_counts": {
                            "clear_land": 100,
                            "clouds": 5,
                            "nominal_confidence_fire": 0,
                        },
                    },
                    {
                        "cell_key": "r001_c002",
                        "class_counts": {
                            "clear_land": 110,
                            "clouds": 4,
                            "high_confidence_fire": 4 if has_fire_c2 else 0,
                        },
                    },
                ],
                sensitivity_cell_records=[
                    {
                        "cell_key": "s001_c002",
                        "class_counts": {
                            "clear_land": 60,
                            "high_confidence_fire": 3 if has_fire_c2 else 0,
                        },
                    },
                ],
            )
        )

    all_verified_keys = may_keys + jul_keys
    read_counter = {"reads": 0}

    def _provider(pk: str) -> dict[str, Any] | None:
        read_counter["reads"] += 1
        return payloads.get(pk)

    # Session 1: starts clean spatial accumulator, commits 2021-05, stops at wall-clock limit
    committed_batches: list[dict[str, Any]] = []
    acc_sess1 = SpatialCoverageAccumulator()
    res1 = run_batch_dataset_production(
        verified_pair_keys=all_verified_keys,
        payload_provider=_provider,
        output_dir=tmp_path / "ds_hotfix",
        on_partition_committed=lambda b: committed_batches.append(b),
        spatial_accumulator=acc_sess1,
        wall_clock_check=lambda: len(committed_batches) >= 1,
        is_synthetic=True,
    )
    assert res1["stopped_wall_clock"] is True
    assert res1["all_partitions_complete"] is False
    assert [b["partition_key"] for b in committed_batches] == ["2021-05"]
    # Session 1 checkpoint spatial state is partial (4/6 pairs) and NOT marked complete!
    s1_summary = acc_sess1.build_summary(expected_pair_keys=all_verified_keys)
    assert s1_summary.spatial_coverage_complete is False
    assert s1_summary.accumulated_pair_count == 4
    assert s1_summary.primary_cells_with_fire_detected == 1

    # Session 2: resumes from serialized Session 1 spatial_coverage_state, commits 2023-07
    acc_sess2 = SpatialCoverageAccumulator.from_state_dict(
        res1["spatial_coverage_state"]
    )
    res2 = run_batch_dataset_production(
        verified_pair_keys=all_verified_keys,
        payload_provider=_provider,
        output_dir=tmp_path / "ds_hotfix",
        already_committed_partitions={
            str(b["partition_key"]) for b in committed_batches
        },
        on_partition_committed=lambda b: committed_batches.append(b),
        spatial_accumulator=acc_sess2,
        is_synthetic=True,
    )
    assert res2["stopped_wall_clock"] is False
    assert res2["all_partitions_complete"] is True
    # Zero extra reads: each of the 6 verified pairs was read EXACTLY ONCE across both sessions!
    assert read_counter["reads"] == len(all_verified_keys)

    # Full spatial coverage reconstructed across all 6 pairs (both months, both fire cells, full span)!
    final_spatial = acc_sess2.build_summary(expected_pair_keys=all_verified_keys)
    assert final_spatial.spatial_coverage_complete is True
    assert final_spatial.coverage_completeness_status == "COMPLETE_ALL_VERIFIED_PAIRS"
    assert final_spatial.reconstruction_source == "DATASET_PRODUCTION_STREAM"
    assert final_spatial.accumulated_pair_count == 6
    assert final_spatial.missing_spatial_pair_count == 0
    assert final_spatial.primary_cells_with_fire_detected == 2  # r001_c001 + r001_c002
    assert (
        final_spatial.sensitivity_cells_with_fire_detected == 2
    )  # s001_c001 + s001_c002
    assert final_spatial.observed_primary_cells_with_valid_passes == 2
    assert final_spatial.temporal_span_start_utc == datetime(
        2021, 5, 1, 0, 0, tzinfo=UTC
    )
    assert final_spatial.temporal_span_end_utc == datetime(
        2023, 7, 2, 13, 0, tzinfo=UTC
    )

    # Aggregate Dataset QA over BOTH sessions proves model labels are 100% intact (2 positives + 4 negatives)
    qa, _split = run_dataset_qa_and_split(
        batch_files=committed_batches,
        aoi_coverage_label="Mugla Pilot AOI v1 (TEST)",
        is_synthetic=True,
    )
    assert qa.total_unique_samples == 6
    assert qa.positive_labels == 2
    assert qa.valid_negative_labels == 4
    assert qa.unknown_or_excluded_labels == 0
    assert qa.independent_fire_events == 2
    assert qa.observed_unique_grid_cells == 2
    assert qa.temporal_span_start_utc == datetime(2021, 5, 2, 0, 0, tzinfo=UTC)
    assert qa.temporal_span_end_utc == datetime(2023, 7, 3, 0, 0, tzinfo=UTC)


def test_r3_kaggle_dependency_hardening_and_bundle_alignment() -> None:
    """Verify WF-DATASET-R3 pins patched pyarrow==27.0.0 consistently across builder & notebook."""
    from scripts.wildfire_archive_dataset import KAGGLE_REQUIREMENTS

    assert "httpx==0.28.1" in KAGGLE_REQUIREMENTS
    assert "pydantic==2.12.5" in KAGGLE_REQUIREMENTS
    assert "pyarrow==27.0.0" in KAGGLE_REQUIREMENTS
    assert "pyarrow==19.0.1" not in KAGGLE_REQUIREMENTS

    nb_path = (
        Path(__file__).resolve().parents[2]
        / "notebooks"
        / "AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb"
    )
    nb_text = nb_path.read_text(encoding="utf-8")
    assert (
        'PINNED_DEPS = (\\"httpx==0.28.1\\", \\"pydantic==2.12.5\\", \\"pyarrow==27.0.0\\")'
        in nb_text
    )
    assert "pyarrow==19.0.1" not in nb_text
    assert "4c7016ec10d867894e244195f5362230c9bf7892a8bb57977cc7816299030160" in nb_text
    assert "bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952" in nb_text
    assert "c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f" in nb_text
    assert (
        "c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f"
        in APPROVED_PRIOR_BUNDLE_SHA256S
    )
