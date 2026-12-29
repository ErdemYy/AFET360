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
    CheckpointCompatibilityError,
    DriveCheckpointManager,
    SessionLeaseConflictError,
    merge_audit_records_into_checkpoint,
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
    validate_oauth_token_uri,
)
from afet360_api.wildfire_archive.integrity_audit import (
    SpatialCoverageAccumulator,
    audit_archive_files,
)
from afet360_api.wildfire_archive.reconciliation import reconcile_archive_counts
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
    prim_recs = primary_cell_records if primary_cell_records is not None else [
        {
            "cell_key": "r001_c001",
            "class_counts": {"clear_land": 100, "clouds": 5, "nominal_confidence_fire": 2},
            "metrics": {"land_observation_opportunity": 0.953},
        },
        {
            "cell_key": "r001_c002",
            "class_counts": {"clear_land": 120, "clouds": 5, "nominal_confidence_fire": 0},
            "metrics": {"land_observation_opportunity": 0.96},
        },
    ]
    sens_recs = sensitivity_cell_records if sensitivity_cell_records is not None else [
        {
            "cell_key": "s001_c001",
            "class_counts": {"clear_land": 60, "clouds": 0, "high_confidence_fire": 1},
            "metrics": {"land_observation_opportunity": 1.0},
        }
    ]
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
        return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)] or [b""]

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


def test_drive_streaming_401_refresh_429_retry_range_resume_and_upload_integrity() -> None:
    # 1. OAuth token URI allowlist
    assert validate_oauth_token_uri("https://oauth2.googleapis.com/token").startswith("https://")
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
            return httpx.Response(200, json={"access_token": f"ya29.tok_{calls['token']}"})
        if request.url.path == "/drive/v3/files/file_stream_1":
            calls["stream"] += 1
            if calls["stream"] == 1:
                return httpx.Response(401, text="expired")
            if calls["stream"] == 2:
                return httpx.Response(429, headers={"Retry-After": "2"}, text="rate limited")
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
    cfg = DriveArchiveConfig(client_id="cid", client_secret=fake_secret, refresh_token=fake_refresh)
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
        [{"id": "1", "name": "a.json"}, {"id": "2", "name": "a.json"}, {"id": "3", "name": "b.json"}]
    )
    assert list(dupes.keys()) == ["a.json"]
    http_client.close()


def test_pr9_schema_adapters_and_audit_defects_never_pass() -> None:
    # PR #9 commit journal uses PAIR_COMMITTED
    journal_txt = "\n".join(
        [
            json.dumps({"event": "PAIR_COMMITTED", "pair_key": "K_OK", "package_id": "pkg-04"}),
            json.dumps({"event": "PAIR_COMMITTED", "pair_key": "K_DRIVE_HASH_BAD", "package_id": "pkg-04"}),
            json.dumps({"event": "PAIR_COMMITTED", "pair_key": "K_SIZE_BAD", "package_id": "pkg-04"}),
            json.dumps({"event": "PAIR_COMMITTED", "pair_key": "K_REMOTE_DUP", "package_id": "pkg-04"}),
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
                {"id": "f1", "name": "K_OK.coverage.json", "size": str(len(p_ok)), "sha256Checksum": p_ok_sha},
                {"id": "f2", "name": "K_DRIVE_HASH_BAD.coverage.json", "size": str(len(p_drv)), "sha256Checksum": "f" * 64},
                {"id": "f3", "name": "K_SIZE_BAD.coverage.json", "size": str(len(p_sz) + 10), "sha256Checksum": p_sz_sha},
                {"id": "f4a", "name": "K_REMOTE_DUP.coverage.json", "size": str(len(p_dup)), "sha256Checksum": p_dup_sha},
                {"id": "f4b", "name": "K_REMOTE_DUP.coverage.json", "size": str(len(p_dup)), "sha256Checksum": p_dup_sha},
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
                        "K_OK": {"pair_key": "K_OK", "status": "COMPLETED", "output_sha256": p_ok_sha},
                        "K_DRIVE_HASH_BAD": {"pair_key": "K_DRIVE_HASH_BAD", "status": "COMPLETED", "output_sha256": p_drv_sha},
                        "K_SIZE_BAD": {"pair_key": "K_SIZE_BAD", "status": "COMPLETED", "output_sha256": p_sz_sha},
                        "K_REMOTE_DUP": {"pair_key": "K_REMOTE_DUP", "status": "COMPLETED", "output_sha256": p_dup_sha},
                    }
                }
            },
        }
    )
    assert led.schema_valid
    prog_ok, _ = validate_progress_summary(
        {"schema_version": "afet360.wildfire.production_progress_summary.v1", "completed_granule_count_total_viirs": 4}
    )
    assert prog_ok

    entries = build_audit_entries_from_archive(inventories=inv, ledger=led, remote_index=remote_idx)
    blobs = {"f1": p_ok, "f2": p_drv, "f3": p_sz, "f4a": p_dup}
    acc = SpatialCoverageAccumulator()
    seen_across: set[str] = set()
    records, summary = audit_archive_files(
        manifest_entries=entries,
        commit_journal_keys=pj.committed_pair_keys,
        package_index_by_pair=inv.package_index_by_pair,
        chunk_provider=lambda e: [blobs[e["file_id"]]] if e.get("file_id") in blobs else None,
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


def test_drive_versioned_checkpoint_cross_session_resume_and_lease(tmp_path: Path) -> None:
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
        manifest_entries=[{"pair_key": "p1", "package_id": "pkg-04", "manifest_sha256": p1_sha}],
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
        fire_pixel_count=3, pass_count=2, valid_pixel_count=120, fire_mask_valid=True,
        cloud_fraction=0.05, spatial_coverage_fraction=0.95,
        temporal_completeness_verified=True, acquisition_complete=True,
    )
    assert (st, gr, tgt) == (WildfireObservationStatus.FIRE_DETECTED, LabelQualityGrade.HIGH_VERIFIED, 1)

    st, gr, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0, pass_count=2, valid_pixel_count=120, fire_mask_valid=True,
        cloud_fraction=0.10, spatial_coverage_fraction=0.90,
        temporal_completeness_verified=True, acquisition_complete=True,
    )
    assert (st, gr, tgt) == (WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED, LabelQualityGrade.HIGH_VERIFIED, 0)

    for kwargs, exp_status in (
        ({"pass_count": 0, "valid_pixel_count": 0, "fire_mask_valid": True, "cloud_fraction": 0.0, "spatial_coverage_fraction": 0.0, "temporal_completeness_verified": True}, WildfireObservationStatus.NOT_OBSERVED),
        ({"pass_count": 2, "valid_pixel_count": 120, "fire_mask_valid": True, "cloud_fraction": 0.60, "spatial_coverage_fraction": 0.90, "temporal_completeness_verified": True}, WildfireObservationStatus.CLOUD_OBSCURED),
        ({"pass_count": 1, "valid_pixel_count": 120, "fire_mask_valid": False, "cloud_fraction": 0.0, "spatial_coverage_fraction": 0.95, "temporal_completeness_verified": True}, WildfireObservationStatus.INVALID_OBSERVATION),
        ({"pass_count": 2, "valid_pixel_count": 12, "fire_mask_valid": True, "cloud_fraction": 0.0, "spatial_coverage_fraction": 0.95, "temporal_completeness_verified": True}, WildfireObservationStatus.INSUFFICIENT_COVERAGE),
        ({"pass_count": 2, "valid_pixel_count": 120, "fire_mask_valid": True, "cloud_fraction": 0.05, "spatial_coverage_fraction": 0.95, "temporal_completeness_verified": False}, WildfireObservationStatus.UNKNOWN),
    ):
        st2, _, tgt2, _ = classify_cell_observation_status(fire_pixel_count=0, acquisition_complete=True, **kwargs)  # type: ignore[arg-type]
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
                    "class_counts": {"clear_land": 100, "clouds": 5, "nominal_confidence_fire": 2 if day_i in (1, 5) else 0},
                    "metrics": {"land_observation_opportunity": 0.95},
                },
                {
                    "cell_key": "r001_c002",
                    "class_counts": {"clear_land": 10, "clouds": 90, "nominal_confidence_fire": 0},
                    "metrics": {"land_observation_opportunity": 0.10},
                },
            ]
            payloads[pk] = json.loads(
                _valid_coverage_payload(pk, acq_ts=f"2023-07-0{day_i}T{hour:02d}:00:00.000Z", primary_cell_records=prim_recs)
            )

    uploaded: dict[str, bytes] = {}

    def _upload(fname: str, data: bytes, _mime: str) -> dict[str, Any]:
        uploaded[fname] = data
        return {"id": f"up_{fname}", "name": fname, "local_sha256": sha256(data).hexdigest()}

    res = run_batch_dataset_production(
        verified_pair_keys=list(payloads.keys()),
        payload_provider=lambda k: payloads.get(k),
        output_dir=tmp_path / "batches",
        upload_fn=_upload,
        feature_lookup=lambda gid, _cut: {"terrain_features": {"terrain_elevation_m": 420.0}},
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
        qa_inputs.append({"jsonl_gz_path": str(p), "jsonl_gz_sha256": b["jsonl_gz_sha256"]})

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
    assert qa.feature_missingness["met_temp_2m_c"] == 1.0  # Missing features NEVER fabricated!
    assert qa.event_group_leakage_violations == 0
    assert qa.spatial_leakage_violations == 0
    assert qa.temporal_leakage_violations == 0
    assert qa.split_manifest_sha256 == split_manifest["manifest_sha256"]
    assert qa.readiness_status == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT


def test_leakage_auditor_catches_tampered_split() -> None:
    base = datetime(2023, 7, 1, 0, 0, tzinfo=UTC)
    s1 = DatasetSampleRecord(
        sample_id="s1", grid_id="g1", spatial_support={"crs": "EPSG:32635"},
        observation_time=base + timedelta(hours=24), information_cutoff_time=base,
        forecast_horizon=24, meteorological_features={}, drought_features={},
        vegetation_features={}, terrain_features={}, fire_target=1,
        observation_status=WildfireObservationStatus.FIRE_DETECTED,
        label_quality=LabelQualityGrade.HIGH_VERIFIED, independent_event_id="evt_leak",
        source_revision="v1", provenance={}, is_synthetic=True,
    )
    s2 = s1.model_copy(update={"sample_id": "s2", "information_cutoff_time": base + timedelta(days=10), "observation_time": base + timedelta(days=11)})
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
        safe_extract_source_bundle_zip(zip_path=bad_zip, expected_sha256=bad_sha, dest_dir=tmp_path / "out_bad")

    # 2. Build real source bundle, safely extract, and import in clean isolated Python subprocess
    from scripts.wildfire_archive_dataset import build_kaggle_dataset_source_bundle

    zpath, _, digest = build_kaggle_dataset_source_bundle(tmp_path / "rel")
    extract_dir = tmp_path / "extracted"
    res = safe_extract_source_bundle_zip(zip_path=zpath, expected_sha256=digest, dest_dir=extract_dir)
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


def test_full_notebook_sequential_offline_execution_with_synthetic_fixtures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Execute ALL 11 code cells of the Kaggle notebook sequentially against clearly labeled synthetic fixtures."""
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
    assert "APPROVE_REAL_DATASET_PRODUCTION = False" in nb_raw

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
                    "class_counts": {"clear_land": 100, "clouds": 5, "nominal_confidence_fire": 2 if day_i == 2 else 0},
                    "metrics": {"land_observation_opportunity": 0.95},
                },
                {
                    "cell_key": "r001_c002",
                    "class_counts": {"clear_land": 110, "clouds": 4, "nominal_confidence_fire": 0},
                    "metrics": {"land_observation_opportunity": 0.96},
                },
            ]
            blob = _valid_coverage_payload(pk, acq_ts=f"2023-07-0{day_i}T{hour:02d}:00:00.000Z", primary_cell_records=prim_recs)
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
                json.dumps({"event": "PAIR_COMMITTED", "pair_key": pk, "package_id": "pkg-04", "output_sha256": bsha})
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
    mock_drive.seed_file(ck_id, "commit_journal.jsonl", ("\n".join(journal_lines) + "\n").encode("utf-8"))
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
    monkeypatch.setenv("AFET360_APPROVE_OFFLINE_FIXTURE", "1")
    monkeypatch.setenv("AFET360_ALLOW_NO_PYARROW", "1")
    monkeypatch.setenv("AFET360_WORK_DIR", str(tmp_path / "nb_work"))
    monkeypatch.setenv("AFET360_BUNDLE_DIR", str(Path(__file__).resolve().parents[2]))
    monkeypatch.setenv("AFET360_REF_BASELINE_COUNT", str(len(pairs_spec)))
    monkeypatch.setenv("AFET360_SESSION_ID", "offline_nb_test_sess_1")

    ns: dict[str, Any] = {"drive": mock_drive}
    for idx, cell in enumerate(code_cells, start=1):
        src = "".join(cell["source"])
        exec(compile(src, f"<cell-{idx:02d}>", "exec"), ns)

    assert ns["final_summary"]["raw_viirs_bytes_downloaded"] == 0
    assert ns["final_summary"]["model_training_started"] is False
    assert ns["final_summary"]["is_national_coverage"] is False
    assert ns["final_summary"]["independent_sha256_passed"] == len(pairs_spec)
    assert ns["final_summary"]["batches_produced"] >= 1
    assert ns["qa_report"].total_unique_samples == 8
    assert ns["qa_report"].positive_labels == 1
    assert ns["qa_report"].valid_negative_labels == 7
    assert ns["qa_report"].readiness_status == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT
    assert ns["spatial_summary"].observed_primary_cells_with_valid_passes == 2
    assert ns["spatial_summary"].primary_cells_with_fire_detected == 1
    assert ns["spatial_summary"].primary_cells_valid_no_fire == 1
    assert ns["spatial_summary"].missing_or_invalid_primary_cells == 227

    # Verify Drive reports and checkpoints were written strictly under ml_dataset/v1/
    report_names = {f["name"] for f in mock_drive.list_children(ns["ML_REPORTS_ID"])}
    assert {
        "wf_archive_dataset_summary.json",
        "count_reconciliation_report.json",
        "spatial_coverage_summary.json",
        "dataset_quality_report.json",
        "training_split_manifest.json",
        "archive_audit_records.jsonl.gz",
        "archive_integrity_summary.json",
    }.issubset(report_names)
    ckpt_names = {f["name"] for f in mock_drive.list_children(ns["ML_CHECKPOINTS_ID"])}
    assert "checkpoint_latest.json" in ckpt_names
    assert "active_session_lease.json" in ckpt_names


def test_security_readonly_drive_and_redaction() -> None:
    with pytest.raises(ArchiveReadOnlyError):
        assert_zero_raw_viirs_download(
            url="https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/VNP14IMG.002/x.nc"
        )
    fake_secret = "GOCSPX" + "-unit-test-placeholder"
    fake_refresh = "1//" + "0gUnitTestPlaceholder"
    fake_access = "ya29." + "UnitTestPlaceholder"
    raw_log = f"Authorization: Bearer {fake_access} secret={fake_secret} rt={fake_refresh}"
    redacted = redact_secret_text(raw_log, extra_secrets=(fake_secret, fake_refresh))
    assert fake_secret not in redacted
    assert "ya29." not in redacted
    assert fake_refresh not in redacted
