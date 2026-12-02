"""Comprehensive offline tests for WF-4A-CLOUD-PREP Portable Cloud Acquisition & Safe Bundle Import."""

from __future__ import annotations

import json
from pathlib import Path
import stat
import subprocess
import sys
import zipfile

import pytest

from afet360_api.wildfire.cloud_contracts import (
    CloudPlatform,
    ExecutionMode,
    GranuleCompletionStatus,
    ShardBudget,
)
from afet360_api.wildfire.cloud_runner import (
    AssignmentConflictError,
    CloudCheckpointStore,
    GoogleDriveAdapter,
    KaggleOutputAdapter,
    LocalFilesystemAdapter,
    PackageAssignmentLedger,
    RealCloudAcquisitionBlockedError,
    assert_real_cloud_acquisition_allowed,
    compute_portable_scientific_coverage_record,
    export_shard_bundle,
    generate_synthetic_cloud_fixture,
    import_bundle_to_archive,
    plan_package_shards,
    run_cloud_shard,
)
from afet360_api.wildfire.cloud_security import (
    BundleSecurityError,
    audit_notebook_for_secret_leakage,
    redact_secrets,
    resolve_cloud_secrets,
    validate_and_inspect_bundle_zip,
)


def test_package_shard_planning_preserves_31_packages_and_budget() -> None:
    """All 31 logical packages partition cleanly into versioned shards respecting <=1 GiB & <=10 pairs."""
    shards = plan_package_shards("pkg-04", budget=ShardBudget())
    assert len(shards) >= 30
    assert shards[0].package_id == "pkg-04"
    assert shards[0].shard_id == "pkg-04-s001"
    assert shards[0].domain == "viirs_coverage"
    assert len(shards[0].item_ids) <= 10
    assert shards[0].estimated_transfer_bytes <= 1 * 1024**3
    total_items = sum(len(s.item_ids) for s in shards)
    assert total_items == 293

    with pytest.raises(ValueError, match="Unknown Phase 4A package_id"):
        plan_package_shards("pkg-99")


def test_real_cloud_acquisition_fails_closed_without_approval_and_cli_exit_code() -> (
    None
):
    """Real cloud acquisition is strictly blocked by default and via CLI (exit code 2)."""
    with pytest.raises(RealCloudAcquisitionBlockedError):
        assert_real_cloud_acquisition_allowed(
            mode=ExecutionMode.APPROVED_REAL_PILOT,
            user_approved=False,
            budget=ShardBudget(),
        )
    with pytest.raises(RealCloudAcquisitionBlockedError):
        assert_real_cloud_acquisition_allowed(
            mode=ExecutionMode.APPROVED_REAL_PILOT,
            user_approved=True,
            budget=ShardBudget(max_transfer_bytes=5 * 1024**3, max_granule_pairs=20),
        )

    repo_root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts" / "wildfire_cloud_acquire.py"),
            "run-shard",
            "--mode",
            "APPROVED_REAL_PILOT",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 2
    payload = json.loads(proc.stdout)
    assert payload["status"] == "BLOCKED"


def test_streaming_processing_interrupted_download_processing_resume_and_temp_cleanup(
    tmp_path: Path,
) -> None:
    """Interrupted download/processing never marks COMPLETED; resume skips completed and cleans temp files."""
    shard, base_items = generate_synthetic_cloud_fixture()
    # Inject interrupted download on item 2 and interrupted processing on item 3
    faulty_items = [
        base_items[0],
        base_items[1].__class__(
            **{**base_items[1].__dict__, "fault_mode": "INTERRUPTED_DOWNLOAD"}
        ),
        base_items[2].__class__(
            **{**base_items[2].__dict__, "fault_mode": "INTERRUPTED_PROCESSING"}
        ),
        *base_items[3:],
    ]
    storage = LocalFilesystemAdapter(tmp_path / "persist")
    ckpt = CloudCheckpointStore(storage)
    temp_dir = tmp_path / "ephemeral_scratch"

    # Run 1: Item 1 succeeds, Item 2 fails download -> stops cleanly
    res1 = run_cloud_shard(
        shard=shard,
        items=faulty_items,
        storage=storage,
        temp_dir=temp_dir,
        checkpoint_store=ckpt,
        mode=ExecutionMode.SYNTHETIC,
    )
    assert res1["processed_count"] == 1
    assert res1["stopped_reason"] == "INTERRUPTED_DOWNLOAD"
    assert res1["auto_started_next_shard"] is False
    assert res1["auto_started_next_package"] is False
    assert ckpt.is_completed(base_items[0].granule_identity) is True
    assert ckpt.is_completed(base_items[1].granule_identity) is False
    assert ckpt.get(base_items[1].granule_identity) is not None
    assert (
        ckpt.get(base_items[1].granule_identity).completion_status  # type: ignore[union-attr]
        == GranuleCompletionStatus.FAILED_DOWNLOAD
    )

    # Simulate runtime restart + ephemeral scratch wipe; reload persistent checkpoint
    ckpt_restarted = CloudCheckpointStore(storage)
    new_temp_dir = tmp_path / "ephemeral_scratch_after_restart"
    res2 = run_cloud_shard(
        shard=shard,
        items=base_items,
        storage=storage,
        temp_dir=new_temp_dir,
        checkpoint_store=ckpt_restarted,
        mode=ExecutionMode.SYNTHETIC,
    )
    assert res2["skipped_already_done"] == 1
    assert res2["processed_count"] == len(base_items) - 1
    assert res2["temp_files_remaining"] == 0
    assert res2["real_external_transfer_bytes"] == 0

    # Interrupted processing must NOT delete temp raw file before verified output
    storage_p = GoogleDriveAdapter(tmp_path / "persist_proc")
    ckpt_p = CloudCheckpointStore(storage_p)
    temp_p = tmp_path / "temp_proc"
    res_p = run_cloud_shard(
        shard=shard,
        items=[faulty_items[2]],
        storage=storage_p,
        temp_dir=temp_p,
        checkpoint_store=ckpt_p,
        mode=ExecutionMode.SYNTHETIC,
    )
    assert res_p["stopped_reason"] == "INTERRUPTED_PROCESSING"
    assert res_p["temp_files_remaining"] == 1
    assert ckpt_p.is_completed(faulty_items[2].granule_identity) is False


def test_budget_enforcement_shard_package_and_temp_disk_exhaustion(
    tmp_path: Path,
) -> None:
    """Shard transfer/pair cap, 50 GiB package cap, and temp disk exhaustion stop before exceeding budget."""
    shard, items = generate_synthetic_cloud_fixture()

    # 1. Shard transfer cap (250 MiB allows 2 x 120 MiB = 240 MiB, stops before 3rd)
    small_shard = shard.model_copy(
        update={
            "budget": ShardBudget(
                max_transfer_bytes=250 * 1024 * 1024, max_granule_pairs=10
            )
        }
    )
    st1 = KaggleOutputAdapter(tmp_path / "k1")
    res1 = run_cloud_shard(
        shard=small_shard,
        items=items,
        storage=st1,
        temp_dir=tmp_path / "t1",
        checkpoint_store=CloudCheckpointStore(st1),
        mode=ExecutionMode.SYNTHETIC,
    )
    assert res1["processed_count"] == 2
    assert res1["stopped_reason"] == "SHARD_TRANSFER_BUDGET_REACHED"

    # 2. Package hard cap reached
    st2 = LocalFilesystemAdapter(tmp_path / "k2")
    res2 = run_cloud_shard(
        shard=shard,
        items=items,
        storage=st2,
        temp_dir=tmp_path / "t2",
        checkpoint_store=CloudCheckpointStore(st2),
        mode=ExecutionMode.SYNTHETIC,
        package_cumulative_bytes_before=int(50.0 * (1024**3)) - 10 * 1024 * 1024,
    )
    assert res2["processed_count"] == 0
    assert res2["stopped_reason"] == "PACKAGE_HARD_CAP_REACHED"

    # 3. Temp disk exhaustion
    st3 = LocalFilesystemAdapter(tmp_path / "k3")
    res3 = run_cloud_shard(
        shard=shard,
        items=items,
        storage=st3,
        temp_dir=tmp_path / "t3",
        checkpoint_store=CloudCheckpointStore(st3),
        mode=ExecutionMode.SYNTHETIC,
        simulated_temp_disk_limit_bytes=50 * 1024 * 1024,
    )
    assert res3["processed_count"] == 0
    assert res3["stopped_reason"] == "TEMP_DISK_EXHAUSTION"


def test_single_authority_package_assignment_blocks_concurrent_overlap(
    tmp_path: Path,
) -> None:
    """Concurrent assignment of the same shard/items across local and cloud raises AssignmentConflictError."""
    shard, _ = generate_synthetic_cloud_fixture()
    ledger = PackageAssignmentLedger(tmp_path / "assignments.json")
    rec = ledger.claim_shard(
        shard=shard,
        owner_runtime=CloudPlatform.COLAB_FREE,
        owner_session_id="colab-sess-01",
    )
    assert rec.status == "ASSIGNED"

    with pytest.raises(AssignmentConflictError, match="Concurrent assignment conflict"):
        ledger.claim_shard(
            shard=shard,
            owner_runtime=CloudPlatform.LOCAL_WINDOWS,
            owner_session_id="win-sess-02",
        )

    ledger.complete_assignment(rec.assignment_id)
    # After completion, a new shard assignment does not conflict
    rec2 = ledger.claim_shard(
        shard=shard,
        owner_runtime=CloudPlatform.KAGGLE_NOTEBOOK,
        owner_session_id="kaggle-sess-03",
    )
    assert rec2.owner_runtime == CloudPlatform.KAGGLE_NOTEBOOK


def test_bundle_export_security_validation_dry_run_idempotent_import_and_conflict(
    tmp_path: Path,
) -> None:
    """Exported ZIP validates SHA-256, rejects tampering/traversal/symlink/raw-ext, supports idempotent import & conflict block."""
    shard, items = generate_synthetic_cloud_fixture()
    storage = LocalFilesystemAdapter(tmp_path / "cloud_persist")
    ckpt = CloudCheckpointStore(storage)
    run_cloud_shard(
        shard=shard,
        items=items[:3],
        storage=storage,
        temp_dir=tmp_path / "tmp",
        checkpoint_store=ckpt,
        mode=ExecutionMode.SYNTHETIC,
    )
    bundle_zip, manifest = export_shard_bundle(
        shard=shard,
        storage=storage,
        checkpoint_store=ckpt,
        bundle_output_path=tmp_path / "exports" / "shard1.zip",
    )
    assert manifest.item_count == 3
    assert manifest.negative_label_generation_blocked is True
    assert manifest.contains_raw_hdf5_or_netcdf is False

    # Validate clean bundle
    v_man, _ = validate_and_inspect_bundle_zip(bundle_zip)
    assert v_man.bundle_id == manifest.bundle_id

    # Dry-run import
    target_archive = tmp_path / "synthetic_local_archive"
    dry_rep = import_bundle_to_archive(
        bundle_path=bundle_zip, target_archive_dir=target_archive, dry_run=True
    )
    assert dry_rep.status == "DRY_RUN_VALID"
    assert dry_rep.imported_items == 3
    assert not (
        target_archive / "checkpoints" / "local_imported_checkpoint.json"
    ).exists()

    # Commit import
    imp_rep = import_bundle_to_archive(
        bundle_path=bundle_zip, target_archive_dir=target_archive, dry_run=False
    )
    assert imp_rep.status == "IMPORTED"
    assert imp_rep.imported_items == 3

    # Second identical import -> IDEMPOTENT_NOOP
    dup_rep = import_bundle_to_archive(
        bundle_path=bundle_zip, target_archive_dir=target_archive, dry_run=False
    )
    assert dup_rep.status == "IDEMPOTENT_NOOP"
    assert dup_rep.skipped_duplicate_items == 3

    # Conflicting source_revision -> CONFLICT_BLOCKED (never silently overwrites!)
    storage_conflict = LocalFilesystemAdapter(tmp_path / "cloud_conflict")
    ckpt_conflict = CloudCheckpointStore(storage_conflict)
    conflicting_item = items[0].__class__(
        **{**items[0].__dict__, "source_revision": "rev-viirs-CONFLICTING-999"}
    )
    run_cloud_shard(
        shard=shard,
        items=[conflicting_item],
        storage=storage_conflict,
        temp_dir=tmp_path / "tmp_conf",
        checkpoint_store=ckpt_conflict,
        mode=ExecutionMode.SYNTHETIC,
    )
    conflict_zip, _ = export_shard_bundle(
        shard=shard,
        storage=storage_conflict,
        checkpoint_store=ckpt_conflict,
        bundle_output_path=tmp_path / "exports" / "conflict.zip",
    )
    conf_rep = import_bundle_to_archive(
        bundle_path=conflict_zip, target_archive_dir=target_archive, dry_run=False
    )
    assert conf_rep.status == "CONFLICT_BLOCKED"
    assert len(conf_rep.conflicting_items) == 1

    # Security threat 1: Path traversal
    trav_zip = tmp_path / "bad_trav.zip"
    with zipfile.ZipFile(trav_zip, "w") as zf:
        zf.writestr("../escape.json", b"{}")
    with pytest.raises(BundleSecurityError, match="Path traversal"):
        validate_and_inspect_bundle_zip(trav_zip)

    # Security threat 2: Symlink escape
    sym_zip = tmp_path / "bad_sym.zip"
    with zipfile.ZipFile(sym_zip, "w") as zf:
        zi = zipfile.ZipInfo("link.json")
        zi.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(zi, b"/etc/passwd")
    with pytest.raises(BundleSecurityError, match="Symlink"):
        validate_and_inspect_bundle_zip(sym_zip)

    # Security threat 3: Forbidden raw HDF5 extension
    h5_zip = tmp_path / "bad_h5.zip"
    with zipfile.ZipFile(h5_zip, "w") as zf:
        zf.writestr("raw/VJ114IMG.h5", b"fake-hdf5")
    with pytest.raises(
        BundleSecurityError, match="Unexpected or forbidden file extension"
    ):
        validate_and_inspect_bundle_zip(h5_zip)

    # Security threat 4: Tampered content (SHA-256 mismatch)
    tampered_zip = tmp_path / "tampered.zip"
    with (
        zipfile.ZipFile(bundle_zip, "r") as zin,
        zipfile.ZipFile(tampered_zip, "w") as zout,
    ):
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename == "package_identity.json":
                data = data + b" "
            zout.writestr(info, data)
    with pytest.raises(BundleSecurityError, match="SHA-256 mismatch"):
        validate_and_inspect_bundle_zip(tampered_zip)

    # Security threat 5: Secret material inside bundle
    sec_zip = tmp_path / "secret_leak.zip"
    with zipfile.ZipFile(sec_zip, "w") as zf:
        zf.writestr(
            "redacted_run_log.json", b'{"log": "EARTHDATA_TOKEN=supersecretvalue12345"}'
        )
    with pytest.raises(BundleSecurityError, match="Secret/credential pattern"):
        validate_and_inspect_bundle_zip(sec_zip)


def test_scientific_parity_partial_window_unknown_coverage_and_secret_redaction(
    tmp_path: Path,
) -> None:
    """Portable coverage preserves 229/813 grid, partial-window guard, UNKNOWN coverage, and secret redaction."""
    _, items = generate_synthetic_cloud_fixture()
    rec_ok = compute_portable_scientific_coverage_record(items[0])
    assert rec_ok["crs"] == "EPSG:32635"
    assert rec_ok["primary_grid_cells"] == 229
    assert rec_ok["sensitivity_grid_cells"] == 813
    assert rec_ok["horizons_hours"] == [24, 48, 72]
    assert rec_ok["negative_label_generation_blocked"] is True
    w24 = rec_ok["outcome_window_continuity"]["windows"]["24h"]
    assert w24["window_temporal_completeness"] == "INCOMPLETE_PARTIAL_BLOCK"
    assert w24["negative_label_generation_blocked"] is True
    assert w24["negative_training_labels_generated"] == 0

    # Unknown coverage item stays UNKNOWN
    rec_unk = compute_portable_scientific_coverage_record(items[2])
    assert rec_unk["coverage_status"] == "UNKNOWN"

    # Low-pixel coastal item rejected
    rec_low = compute_portable_scientific_coverage_record(items[3])
    assert rec_low["low_pixel_coastal_rejected"] is True
    assert rec_low["coverage_status"] == "INSUFFICIENT"

    # Secret resolution from local secret file & redaction
    sec_file = tmp_path / "user_secrets.json"
    sec_file.write_text(
        json.dumps({"EARTHDATA_TOKEN": "edl_fake_token_9876543210"}),
        encoding="utf-8",
    )
    resolved, status = resolve_cloud_secrets(
        ("EARTHDATA_TOKEN", "CDSAPI_KEY"),
        secret_file=sec_file,
        allow_colab=False,
        allow_kaggle=False,
    )
    assert status.available["EARTHDATA_TOKEN"] is True
    assert status.sources["EARTHDATA_TOKEN"] == "USER_SECRET_FILE"
    redacted = redact_secrets(
        "Authorization: Bearer edl_fake_token_9876543210", known_secrets=resolved
    )
    assert "edl_fake_token_9876543210" not in redacted


def test_colab_and_kaggle_notebooks_have_zero_outputs_no_secrets_and_execution_guard() -> (
    None
):
    """Both cloud notebooks must have cleared outputs, zero secrets, and real execution disabled by default."""
    repo_root = Path(__file__).resolve().parents[2]
    for name in (
        "AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb",
        "AFET360_Wildfire_Cloud_Acquisition_Kaggle.ipynb",
    ):
        nb_path = repo_root / "notebooks" / name
        assert nb_path.is_file(), name
        audit = audit_notebook_for_secret_leakage(nb_path)
        assert audit["passed"] is True, audit
        assert audit["non_empty_code_outputs"] == 0
        assert audit["secret_pattern_hits"] == []
        assert audit["has_real_execution_guard"] is True
