"""Comprehensive 19-scenario offline tests for WF-4A-CLOUD-PRODUCTION.

Covers: package start, multi-package/multi-shard progression, resume, prior pilot reuse,
interrupted download, interrupted processing, interrupted checkpoint (journal crash recovery),
corrupted output detection, runtime restart, session/package/global budgets, retry accounting,
token expiration, source revision conflict, concurrent session lease conflict, bundle export
(including interrupted/duplicate export), idempotent reconciliation, partial-window scientific
protection, and production notebook safety/audit.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any

import pytest

from afet360_api.science.common import DataOrigin
from afet360_api.wildfire.cloud_contracts import (
    DEFAULT_MAX_BUNDLE_BYTES,
    ExecutionMode,
)
from afet360_api.wildfire.cloud_production import (
    BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
    CLOUD_PILOT_DIAGNOSTIC_BYTES,
    CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES,
    DEFAULT_EXPORT_SHARD_MAX_UNCOMPRESSED_BYTES,
    HARD_MAX_EXPORT_SHARD_UNCOMPRESSED_BYTES,
    PRODUCTION_EXPORT_INDEX_SCHEMA_VERSION,
    ProductionBlockedError,
    ProductionCheckpointError,
    ProductionDriveStore,
    ProductionPackageInventory,
    ProductionSessionBudget,
    ProductionSessionConfig,
    ProductionSessionConflictError,
    ProgressionScope,
    SESSION_PRESET_DEFAULT_PAIRS,
    compute_remaining_inventory,
    estimate_pair_admission_bytes,
    export_production_bundle,
    export_production_sharded_bundles,
    reconcile_pilot_outputs,
    run_production_acquisition_session,
    sync_bundled_inventories,
    validate_and_import_sharded_export,
)
from afet360_api.wildfire.cloud_real_pilot import (
    EarthdataAuthPreflightResult,
    download_granule_with_accounting,
    load_real_pilot_plan,
    run_real_cloud_pilot,
)
from afet360_api.wildfire.earthdata_coverage import HDF5_MAGIC
from afet360_api.wildfire.cloud_security import (
    BundleSecurityError,
    audit_notebook_for_secret_leakage,
    validate_and_inspect_bundle_zip,
)
from tests.wildfire.test_wf_4a_cloud_real_pilot import (
    PILOT_PLAN_PATH,
    _find_mugla_aoi,
    _make_fake_token,
    _make_mock_downloader,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PROD_NOTEBOOK_PATH = (
    REPO_ROOT / "notebooks" / "AFET360_Wildfire_Production_Acquisition_Colab.ipynb"
)
VALIDATION_PLAN_PATH = (
    REPO_ROOT / "scripts" / "pilot_plans" / "pkg-04-validation-5gib.json"
)


def _make_inventory(
    package_id: str, pairs_slice: tuple[Any, ...], shard_id: str = "s001"
) -> ProductionPackageInventory:
    import afet360_api.wildfire.cloud_production as cp

    return ProductionPackageInventory(
        package_id=package_id,
        shard_id=f"{package_id}-{shard_id}",
        package_title=f"Production {package_id}",
        aoi_reference_sha256=cp.MUGLA_REFERENCE_SHA256,
        pairs=pairs_slice,
    )


def _ok_preflight() -> EarthdataAuthPreflightResult:
    return EarthdataAuthPreflightResult(
        verified=True,
        status="VERIFIED",
        auth_method="EARTHDATA_BEARER_TOKEN",
        error_class=None,
        token_metadata={"present": True, "format": "jwt"},
        diagnostic_transfer_bytes=128,
        elapsed_seconds=0.1,
        probes=(),
    )


# 1. Remaining inventory calculation prevents double counting
def test_01_remaining_inventory_no_double_counting() -> None:
    inv = compute_remaining_inventory()
    assert inv["viirs_total_pairs"] == 8_193
    assert inv["viirs_completed_local_jul2021"] == 14
    assert inv["viirs_completed_cloud_pilot_may2021"] == 5
    assert inv["viirs_completed_total"] == 19
    assert inv["viirs_remaining_total_pairs"] == 8_174
    assert inv["double_counting_prevented"] is True


# 2. Approval gate & dry-run safety (0 B real transfer by default)
def test_02_approval_gate_and_dry_run_safety(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])

    # Default DRY_RUN returns 0 B transfer
    cfg_dry = ProductionSessionConfig(mode=ExecutionMode.DRY_RUN)
    res_dry = run_production_acquisition_session(
        config=cfg_dry,
        inventories=(inv,),
        production_root=tmp_path / "prod_dry",
        temp_dir=tmp_path / "tmp_dry",
        aoi_path=aoi,
    )
    assert res_dry["status"] == "DRY_RUN_PLANNED"
    assert res_dry["real_external_transfer_bytes"] == 0
    assert res_dry["negative_label_generation_blocked"] is True

    # APPROVED_REAL_PRODUCTION without user_approved_production=True is BLOCKED
    cfg_unapproved = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=False,
    )
    with pytest.raises(ProductionBlockedError):
        run_production_acquisition_session(
            config=cfg_unapproved,
            inventories=(inv,),
            production_root=tmp_path / "prod_blk",
            temp_dir=tmp_path / "tmp_blk",
            aoi_path=aoi,
            bearer_token=_make_fake_token(),
        )


# 3. Package start, multi-package progression, live progress, and partial-window protection
def test_03_multi_package_progression_and_partial_window_protection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv4 = _make_inventory("pkg-04", plan.pairs[:2])
    inv5 = _make_inventory("pkg-05", plan.pairs[2:4])
    events: list[dict[str, Any]] = []

    cfg = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
        progression_scope=ProgressionScope.SELECTED_PACKAGES,
        selected_package_ids=("pkg-04", "pkg-05"),
    )
    res = run_production_acquisition_session(
        config=cfg,
        inventories=(inv4, inv5),
        production_root=tmp_path / "prod_multi",
        temp_dir=tmp_path / "tmp_multi",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
        progress_callback=events.append,
    )
    assert res["status"] == "COMPLETED"
    assert res["package_statuses"] == {"pkg-04": "COMPLETED", "pkg-05": "COMPLETED"}
    assert res["session_processed_pairs"] == 4
    assert res["temp_raw_files_remaining"] == 0
    assert res["negative_label_generation_blocked"] is True
    assert res["outcome_window_completeness"] == "INCOMPLETE_PARTIAL_BLOCK"
    assert res["full_archive_eta_guaranteed"] is False
    assert len(events) == 4
    assert events[-1]["checkpoint_status"] == "COMMITTED"
    assert (tmp_path / "prod_multi" / "manifests" / "progress_summary.json").is_file()


# 4. Prior pilot reuse, idempotent reconciliation, and source revision conflict
def test_04_pilot_reuse_idempotency_and_revision_conflict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    pilot_plan = plan.model_copy(
        update={"pairs": plan.pairs[:2], "expected_pair_count": 2}
    )
    pilot_dir = tmp_path / "pilot_dir"
    run_real_cloud_pilot(
        plan=pilot_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=pilot_dir,
        temp_dir=tmp_path / "tmp_p",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )
    # Snapshot pilot files to ensure pilot artifacts are NEVER modified
    pilot_ck_sha_before = sha256(
        (pilot_dir / "real_pilot_checkpoint.json").read_bytes()
    ).hexdigest()

    # Production inventory has 2 pilot pairs + 1 new pair
    inv = _make_inventory("pkg-04", plan.pairs[:3])
    prod_root = tmp_path / "prod_reuse"
    cfg = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
        selected_package_ids=("pkg-04",),
    )
    res = run_production_acquisition_session(
        config=cfg,
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_prod",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        pilot_storage_dir=pilot_dir,
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res["status"] == "COMPLETED"
    assert len(res["reconciliation"]["pkg-04"]["reused_pair_keys"]) == 2
    assert res["session_skipped_resumed"] == 2
    assert res["session_processed_pairs"] == 1  # Only the 3rd pair downloaded!
    assert (
        sha256((pilot_dir / "real_pilot_checkpoint.json").read_bytes()).hexdigest()
        == pilot_ck_sha_before
    )

    # Idempotent reconciliation re-run produces 0 conflicts
    store = ProductionDriveStore(prod_root)
    rec2 = reconcile_pilot_outputs(
        store=store, inventory=inv, pilot_storage_dir=pilot_dir
    )
    assert len(rec2.reused_pair_keys) == 2
    assert len(rec2.conflict_pair_keys) == 0

    # Source revision conflict is explicitly flagged (never silently overwritten)
    conflicting_pair = plan.pairs[0].model_copy(
        update={"source_revision": "collection_002_CONFLICT_REV"}
    )
    inv_conflict = _make_inventory("pkg-04", (conflicting_pair,))
    rec_conflict = reconcile_pilot_outputs(
        store=store, inventory=inv_conflict, pilot_storage_dir=pilot_dir
    )
    assert plan.pairs[0].pair_key in rec_conflict.conflict_pair_keys


# 5. Interrupted download, interrupted processing, retry accounting, and resume
def test_05_interrupted_download_processing_retry_and_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    prod_root = tmp_path / "prod_resume"
    cfg = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
    )

    # Run 1: pair 1 succeeds, pair 2 download fails with retry bytes
    res1 = run_production_acquisition_session(
        config=cfg,
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_r1",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(fail_on_call=3, extra_retry_bytes=2048),
    )
    assert res1["status"] == "PARTIAL"
    assert res1["session_processed_pairs"] == 1
    assert res1["session_failed_pairs"] == 1
    assert res1["session_retries"] >= 2

    # Run 2: simulated processing failure on pair 2
    def _boom_proc(*_a: Any, **_kw: Any) -> dict[str, Any]:
        raise RuntimeError("Simulated processing crash")

    res2 = run_production_acquisition_session(
        config=cfg.model_copy(update={"session_id": "prod-run2"}),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_r2",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
        processor=_boom_proc,
    )
    assert res2["status"] == "PARTIAL"
    assert res2["session_skipped_resumed"] == 1
    assert res2["session_failed_pairs"] == 1

    # Run 3: clean resume completes pair 2
    res3 = run_production_acquisition_session(
        config=cfg.model_copy(update={"session_id": "prod-run3"}),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_r3",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res3["status"] == "COMPLETED"
    assert res3["session_skipped_resumed"] == 1
    assert res3["session_processed_pairs"] == 1


# 6. Interrupted checkpoint crash recovery (journal replay) & corrupted output detection
def test_06_journal_crash_recovery_and_corrupted_output_detection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:1])
    prod_root = tmp_path / "prod_crash"
    cfg = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
    )
    run_production_acquisition_session(
        config=cfg,
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_c",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )

    # Simulate crash BEFORE ledger flush: wipe pair_records in ledger while journal + output remain
    store = ProductionDriveStore(prod_root)
    ledger = json.loads(store.ledger_path.read_text(encoding="utf-8"))
    out_rel = ledger["packages"]["pkg-04"]["pair_records"][plan.pairs[0].pair_key][
        "output_relative_path"
    ]
    ledger["packages"]["pkg-04"]["pair_records"] = {}
    store.save_ledger(ledger)

    recovered_ledger = store.load_or_init_ledger()
    rec = recovered_ledger["packages"]["pkg-04"]["pair_records"][plan.pairs[0].pair_key]
    assert rec["status"] == "COMPLETED"
    assert rec["recovered_from_journal"] is True

    # Now corrupt the output file on disk -> fail-closed ProductionCheckpointError!
    (prod_root / out_rel).write_text('{"tampered": true}', encoding="utf-8")
    with pytest.raises(ProductionCheckpointError):
        store.load_or_init_ledger()


# 7. Session budget, package budget overflow, global budget, token expiration, and concurrent lease
def test_07_budgets_token_expiration_and_concurrent_session_conflict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:3])

    # 7a. Session pair limit stops cleanly
    cfg_pair_cap = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
        budget=ProductionSessionBudget(session_max_granule_pairs=1),
    )
    res_cap = run_production_acquisition_session(
        config=cfg_pair_cap,
        inventories=(inv,),
        production_root=tmp_path / "prod_cap",
        temp_dir=tmp_path / "tmp_cap",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res_cap["status"] == "STOPPED_BUDGET"
    assert res_cap["stop_reason"] == "SESSION_PAIR_LIMIT_REACHED"
    assert res_cap["session_processed_pairs"] == 1

    # 7b. Package budget overflow marks OVERFLOW_REQUIRES_APPROVAL (never silently skips)
    cfg_pkg_cap = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
        budget=ProductionSessionBudget(package_max_transfer_bytes=10_000),
    )
    res_ovf = run_production_acquisition_session(
        config=cfg_pkg_cap,
        inventories=(inv,),
        production_root=tmp_path / "prod_ovf",
        temp_dir=tmp_path / "tmp_ovf",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(extra_retry_bytes=20_000),
    )
    assert res_ovf["status"] in {"STOPPED_BUDGET", "STOPPED_PACKAGE_OVERFLOW"}

    # 7c. Global budget reached stops cleanly
    prod_glob = tmp_path / "prod_glob"
    store_g = ProductionDriveStore(prod_glob)
    lg = store_g.load_or_init_ledger()
    lg["global_viirs_transfer_bytes"] = 1_500 * 1024**3
    store_g.save_ledger(lg)
    res_glob = run_production_acquisition_session(
        config=ProductionSessionConfig(
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
        ),
        inventories=(inv,),
        production_root=prod_glob,
        temp_dir=tmp_path / "tmp_glob",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res_glob["status"] == "STOPPED_BUDGET"
    assert res_glob["stop_reason"] == "GLOBAL_BUDGET_REACHED"

    # 7d. Token expiration / failed auth preflight stops with FAILED_AUTH
    exp_pf = EarthdataAuthPreflightResult(
        verified=False,
        status="FAILED_AUTH",
        auth_method="EARTHDATA_BEARER_TOKEN",
        error_class="EXPIRED_TOKEN",
        token_metadata={"present": True, "format": "jwt", "is_expired": True},
        diagnostic_transfer_bytes=25,
        elapsed_seconds=0.1,
        probes=(),
    )
    res_exp = run_production_acquisition_session(
        config=ProductionSessionConfig(
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
        ),
        inventories=(inv,),
        production_root=tmp_path / "prod_exp",
        temp_dir=tmp_path / "tmp_exp",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=exp_pf,
        downloader=_make_mock_downloader(),
    )
    assert res_exp["status"] == "FAILED_AUTH"
    assert res_exp["stop_reason"] == "EXPIRED_TOKEN"

    # 7e. Concurrent session lease conflict blocks second writer
    prod_lease = tmp_path / "prod_lease"
    store_l = ProductionDriveStore(prod_lease)
    store_l.acquire_session_lease(
        session_id="active-other-session", package_ids=("pkg-04",)
    )
    with pytest.raises(ProductionSessionConflictError):
        run_production_acquisition_session(
            config=ProductionSessionConfig(
                session_id="second-conflicting-session",
                mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
                user_approved_production=True,
            ),
            inventories=(inv,),
            production_root=prod_lease,
            temp_dir=tmp_path / "tmp_l",
            aoi_path=aoi,
            bearer_token=_make_fake_token(),
            auth_preflight=_ok_preflight(),
            downloader=_make_mock_downloader(),
        )


# 8. Bundle export, interrupted export recovery, duplicate export, and notebook safety audit
def test_08_bundle_export_recovery_and_production_notebook_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    prod_root = tmp_path / "prod_export"

    run_production_acquisition_session(
        config=ProductionSessionConfig(
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_e",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    store = ProductionDriveStore(prod_root)
    out_zip = prod_root / "exported_bundles" / "prod_pkg04.zip"
    # Simulate stale .tmp from a previously interrupted export
    out_zip.with_suffix(".zip.tmp").write_bytes(b"corrupt_partial_zip")

    z1, s1, m1 = export_production_bundle(
        store=store,
        package_id="pkg-04",
        shard_id="s001",
        output_zip=out_zip,
    )
    assert z1.is_file() and s1.is_file()
    assert not out_zip.with_suffix(".zip.tmp").exists()
    man, members = validate_and_inspect_bundle_zip(z1)
    assert man.item_count == 2
    assert man.data_origin == DataOrigin.OBSERVED
    assert "scientific_quality_summary.json" in members

    # Duplicate export overwrites atomically and remains valid
    z2, s2, m2 = export_production_bundle(
        store=store,
        package_id="pkg-04",
        shard_id="s001",
        output_zip=out_zip,
    )
    assert z2.is_file() and s2.is_file()
    assert m2.item_count == 2
    assert m2.data_origin == DataOrigin.OBSERVED

    # Production notebook audit: 0 secrets, 0 outputs, no files.upload() calls, default approval False
    audit = audit_notebook_for_secret_leakage(PROD_NOTEBOOK_PATH)
    assert audit["passed"] is True, audit
    nb_obj = json.loads(PROD_NOTEBOOK_PATH.read_text(encoding="utf-8"))
    exec_lines = [
        ln.strip()
        for cell in nb_obj["cells"]
        if cell.get("cell_type") == "code"
        for ln in cell.get("source", [])
        if ln.strip() and not ln.strip().startswith("#")
    ]
    assert not any("files.upload(" in ln for ln in exec_lines)
    assert any("APPROVE_REAL_PRODUCTION_SESSION = False" in ln for ln in exec_lines)

    # 5 GiB validation plan JSON is well-formed and disabled by default
    vplan = json.loads(VALIDATION_PLAN_PATH.read_text(encoding="utf-8"))
    assert vplan["package_id"] == "pkg-04"
    assert vplan["budget"]["session_max_transfer_bytes"] == 5 * 1024**3
    assert vplan["budget"]["session_max_granule_pairs"] == 30
    assert vplan["auto_start_disabled"] is True


# 9. Full pkg-04 inventory materialization, 5 GiB selection, and safe bundle sync
def test_09_pkg04_inventory_materialization_and_safe_sync(tmp_path: Path) -> None:
    pkg04_path = REPO_ROOT / "scripts" / "pilot_plans" / "pkg-04_inventory.json"
    assert pkg04_path.is_file()
    inv = ProductionPackageInventory.model_validate(
        json.loads(pkg04_path.read_text(encoding="utf-8"))
    )
    assert inv.package_id == "pkg-04"
    assert len(inv.pairs) == 292
    total_gib = sum(p.fire_size_mb + p.geo_size_mb for p in inv.pairs) / 1024.0
    assert total_gib <= 50.0

    pilot_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    pilot_keys = {p.pair_key for p in pilot_plan.pairs}
    inv_keys = {p.pair_key for p in inv.pairs}
    assert pilot_keys.issubset(inv_keys)
    new_eligible = [p for p in inv.pairs if p.pair_key not in pilot_keys]
    assert len(new_eligible) == 287

    # Safe inventory sync: installs once, idempotent second time, never overwrites mismatch
    prod_root = tmp_path / "prod_sync"
    r1 = sync_bundled_inventories(
        bundled_inventory_dir=REPO_ROOT / "scripts" / "pilot_plans",
        production_root=prod_root,
    )
    assert "pkg-04_inventory.json" in r1["installed"]
    assert r1["conflicts"] == []

    r2 = sync_bundled_inventories(
        bundled_inventory_dir=REPO_ROOT / "scripts" / "pilot_plans",
        production_root=prod_root,
    )
    assert "pkg-04_inventory.json" in r2["unchanged"]
    assert r2["conflicts"] == []

    # Modify Drive copy -> conflict reported, Drive copy NOT overwritten
    drive_copy = prod_root / "inventory" / "pkg-04_inventory.json"
    drive_copy.write_text('{"custom": true}', encoding="utf-8")
    r3 = sync_bundled_inventories(
        bundled_inventory_dir=REPO_ROOT / "scripts" / "pilot_plans",
        production_root=prod_root,
    )
    assert len(r3["conflicts"]) == 1
    assert r3["conflicts"][0]["action"] == "NOT_OVERWRITTEN"
    assert drive_copy.read_text(encoding="utf-8") == '{"custom": true}'


# 10. Exact unique pair progress, seasonal/control separation, and baseline global budget
def test_10_unique_progress_seasonal_control_and_baseline_budget(
    tmp_path: Path,
) -> None:
    # 10a. Initial baseline: 19 unique pairs (14 local + 5 pilot)
    inv0 = compute_remaining_inventory()
    assert inv0["viirs_completed_total"] == 19
    assert inv0["viirs_remaining_seasonal_pairs"] == 7_594
    assert inv0["viirs_remaining_control_pairs"] == 580

    # 10b. 5 pilot pairs reused in production ledger -> unique total STILL 19!
    inv_reused = compute_remaining_inventory(production_reused_from_pilot=5)
    assert inv_reused["viirs_completed_total"] == 19
    assert inv_reused["viirs_remaining_seasonal_pairs"] == 7_594

    # 10c. 10 new unique seasonal pairs -> total 29, seasonal remaining 7,584, control still 580
    inv_s10 = compute_remaining_inventory(
        production_reused_from_pilot=5,
        production_newly_acquired_seasonal=10,
    )
    assert inv_s10["viirs_completed_total"] == 29
    assert inv_s10["viirs_remaining_seasonal_pairs"] == 7_584
    assert inv_s10["viirs_remaining_control_pairs"] == 580

    # 10d. 1 new control pair (pkg-30) -> control remaining 579, seasonal remaining STILL 7,584!
    inv_c1 = compute_remaining_inventory(
        production_reused_from_pilot=5,
        production_newly_acquired_seasonal=10,
        production_newly_acquired_control=1,
    )
    assert inv_c1["viirs_completed_total"] == 30
    assert inv_c1["viirs_remaining_seasonal_pairs"] == 7_584
    assert inv_c1["viirs_remaining_control_pairs"] == 579

    # 10e. Store progress summary separates reused pilot, new seasonal, new control, and preserves baseline budget
    store = ProductionDriveStore(tmp_path / "prod_prog")
    ledger = store.load_or_init_ledger()
    ledger["diagnostic_transfer_bytes"] = 512
    ledger["failed_or_retry_transfer_bytes"] = 4096
    ledger["packages"]["pkg-04"] = {
        "package_id": "pkg-04",
        "status": "IN_PROGRESS",
        "cumulative_transfer_bytes": 1000,
        "pair_records": {
            f"pilot_{i}": {"status": "COMPLETED", "reused_from_pilot": True}
            for i in range(5)
        },
    }
    ledger["packages"]["pkg-30"] = {
        "package_id": "pkg-30",
        "status": "IN_PROGRESS",
        "cumulative_transfer_bytes": 500,
        "pair_records": {"ctrl_1": {"status": "COMPLETED", "reused_from_pilot": False}},
    }
    prog = store.write_progress_summary(
        ledger, session_status="PARTIAL", resume_eligible=True
    )
    assert prog["completed_granule_count_reused_pilot"] == 5
    assert prog["completed_granule_count_newly_acquired_seasonal"] == 0
    assert prog["completed_granule_count_newly_acquired_control"] == 1
    assert prog["completed_granule_count_total_viirs"] == 20  # 19 baseline + 1 control
    assert prog["remaining_granule_count_seasonal"] == 7_594
    assert prog["remaining_granule_count_control"] == 579
    assert (
        prog["baseline_historical_viirs_transfer_bytes"]
        == BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES
    )
    assert (
        prog["baseline_prior_auth_failure_bytes"]
        == CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES
    )
    assert prog["baseline_pilot_diagnostic_bytes"] == CLOUD_PILOT_DIAGNOSTIC_BYTES


# 11. Long-session lease heartbeat, ownership fencing, pilot path & fallback rejection
def test_11_long_session_lease_fencing_and_notebook_guards(tmp_path: Path) -> None:
    store = ProductionDriveStore(tmp_path / "prod_lease_fence")
    lease = store.acquire_session_lease(
        session_id="sess-long-1", package_ids=("pkg-04",)
    )
    assert lease["active"] is True
    assert store.has_active_lease() is True
    renewed = store.renew_session_lease("sess-long-1")
    assert renewed["session_id"] == "sess-long-1"

    # Simulate another process stealing/releasing lease -> ownership fencing blocks save_ledger!
    store.release_session_lease("sess-long-1")
    with pytest.raises(ProductionSessionConflictError):
        store.save_ledger({"packages": {}}, session_id="sess-long-1")

    # Missing pilot dir reports explicit diagnostic reason (not silent 0)
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    rec_missing = reconcile_pilot_outputs(
        store=store, inventory=inv, pilot_storage_dir=tmp_path / "nonexistent_pilot"
    )
    assert rec_missing.pilot_dir_found is False
    assert rec_missing.diagnostic_reason == "PILOT_DIR_MISSING"

    # Verify hardened notebook checks: all 8 ZIP limits, no pilot fallback, DRY_RUN skips Cell 5 export
    nb_src = PROD_NOTEBOOK_PATH.read_text(encoding="utf-8")
    assert "archive_bytes > MAX_ARCHIVE_BYTES" in nb_src
    assert "MAX_COMPRESSION_RATIO" in nb_src
    assert "PILOT_DIR = DRIVE_BASE / 'real_pilot'" in nb_src
    assert "pilot-only envanter üretim paketi olarak reddedildi" in nb_src
    assert "SESSION_CONFIG.mode == ExecutionMode.DRY_RUN" in nb_src


# 12. Export provenance origin derivation, mixed OBSERVED/SYNTHETIC rejection, and SESSION_ONLY scope
def test_12_export_provenance_origin_and_mixed_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    prod_root = tmp_path / "prod_origin"

    # Run 1 pair in OBSERVED mode
    run_production_acquisition_session(
        config=ProductionSessionConfig(
            session_id="sess-obs-1",
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
            budget=ProductionSessionBudget(session_max_granule_pairs=1),
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_o1",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    store = ProductionDriveStore(prod_root)
    z_sess, _, m_sess = export_production_bundle(
        store=store,
        package_id="pkg-04",
        shard_id="sess-obs-1",
        output_zip=prod_root / "exported_bundles" / "sess1.zip",
        export_scope="SESSION_ONLY",
        session_id_filter="sess-obs-1",
    )
    assert m_sess.data_origin == DataOrigin.OBSERVED
    assert m_sess.item_count == 1

    # Now add 2nd pair in SYNTHETIC mode -> mixed OBSERVED + SYNTHETIC export MUST FAIL CLOSED!
    run_production_acquisition_session(
        config=ProductionSessionConfig(
            session_id="sess-syn-2",
            mode=ExecutionMode.SYNTHETIC,
            budget=ProductionSessionBudget(session_max_granule_pairs=2),
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_o2",
        aoi_path=aoi,
        downloader=_make_mock_downloader(),
    )
    with pytest.raises(ValueError, match="mixed OBSERVED and SYNTHETIC"):
        export_production_bundle(
            store=store,
            package_id="pkg-04",
            shard_id="mixed",
            output_zip=prod_root / "exported_bundles" / "mixed.zip",
            export_scope="PACKAGE_CUMULATIVE",
        )


# 13. Pair-level pre-admission control: stops BEFORE starting pair that won't fit (0 failed pairs!)
def test_13_pair_pre_admission_stops_before_next_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    dl_calls = {"n": 0}

    def _counting_dl(*args: Any, **kwargs: Any) -> Any:
        dl_calls["n"] += 1
        return _make_mock_downloader()(*args, **kwargs)

    # Budget is smaller than pair 0's conservative estimated size (~179 MiB)
    est0 = estimate_pair_admission_bytes(plan.pairs[0])
    cfg = ProductionSessionConfig(
        mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
        user_approved_production=True,
        budget=ProductionSessionBudget(session_max_transfer_bytes=est0 - 1024),
    )
    res = run_production_acquisition_session(
        config=cfg,
        inventories=(inv,),
        production_root=tmp_path / "prod_preadmit",
        temp_dir=tmp_path / "tmp_preadmit",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_counting_dl,
    )
    assert res["status"] == "STOPPED_BUDGET"
    assert res["stop_reason"] == "STOPPED_BUDGET_BEFORE_NEXT_PAIR"
    assert res["session_failed_pairs"] == 0
    assert dl_calls["n"] == 0  # Pair download was NEVER started!


# 14. Streaming hard cap: Content-Length pre-check, unknown Content-Length, oversized chunk, exact boundary, 0 retries
def test_14_streaming_hard_cap_and_content_length_enforcement(tmp_path: Path) -> None:
    import httpx

    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    url = plan.pairs[0].fire_url
    token = _make_fake_token()

    # 14a. Content-Length exceeds remaining budget -> immediate BUDGET_EXCEEDED, 0 B read, 0 retries
    def _cl_too_big(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-length": "500000"},
            content=HDF5_MAGIC + b"\x00" * 499_992,
        )

    r_cl = download_granule_with_accounting(
        url,
        tmp_path / "cl_big.nc",
        token,
        remaining_budget_bytes=10_000,
        max_retries=2,
        transport=httpx.MockTransport(_cl_too_big),
    )
    assert r_cl.status == "BUDGET_EXCEEDED"
    assert r_cl.error_class == "CONTENT_LENGTH_EXCEEDS_BUDGET"
    assert r_cl.total_bytes_transferred == 0
    assert r_cl.retry_count == 0

    # 14b. Unknown Content-Length + oversized chunk -> strictly capped at <= remaining_budget_bytes, 0 retries
    big_payload = HDF5_MAGIC + b"\x00" * 50_000

    class _ChunkedStream(httpx.SyncByteStream):
        def __iter__(self):
            yield big_payload

    def _unknown_cl(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_ChunkedStream())

    r_stream = download_granule_with_accounting(
        url,
        tmp_path / "stream_cap.nc",
        token,
        remaining_budget_bytes=1_024,
        max_retries=2,
        transport=httpx.MockTransport(_unknown_cl),
    )
    assert r_stream.status == "BUDGET_EXCEEDED"
    assert r_stream.total_bytes_transferred == 1_024  # NEVER exceeds 1,024 B!
    assert r_stream.failed_or_retry_bytes == 1_024
    assert r_stream.retry_count == 0

    # 14c. Exact budget boundary succeeds cleanly
    exact_payload = HDF5_MAGIC + b"\x00" * 1016  # exactly 1,024 bytes

    def _exact_ok(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"content-length": "1024"}, content=exact_payload
        )

    r_exact = download_granule_with_accounting(
        url,
        tmp_path / "exact.nc",
        token,
        remaining_budget_bytes=1_024,
        max_retries=0,
        transport=httpx.MockTransport(_exact_ok),
    )
    assert r_exact.status == "DOWNLOADED"
    assert r_exact.total_bytes_transferred == 1_024


# 15. Historical overshoot preservation, failed pair resume, and 10/25 GiB preset alignment
def test_15_historical_overshoot_preservation_and_preset_alignment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    prod_root = tmp_path / "prod_hist_overshoot"

    # First run completes pair 0, then simulate historical 193,689 B overshoot + failed pair 1
    run_production_acquisition_session(
        config=ProductionSessionConfig(
            session_id="hist-s1",
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
            budget=ProductionSessionBudget(session_max_granule_pairs=1),
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_h1",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    store = ProductionDriveStore(prod_root)
    ledger = store.load_or_init_ledger()
    ledger["global_viirs_transfer_bytes"] = (
        5_368_902_809  # 5 GiB + 193,689 B historical
    )
    ledger["failed_or_retry_transfer_bytes"] = 39_059_492
    ledger["packages"]["pkg-04"]["pair_records"][plan.pairs[1].pair_key] = {
        "pair_key": plan.pairs[1].pair_key,
        "status": "BUDGET_EXCEEDED",
        "transfer_bytes": 39_059_456,
        "failed_or_retry_bytes": 39_059_456,
        "retry_count": 1,
    }
    store.save_ledger(ledger)

    # Resume: pair 0 is skipped, pair 1 is cleanly retried & completed, historical overshoot preserved!
    res = run_production_acquisition_session(
        config=ProductionSessionConfig(
            session_id="hist-s2",
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
            budget=ProductionSessionBudget(session_max_transfer_bytes=10 * 1024**3),
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_h2",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res["status"] == "COMPLETED"
    assert res["session_skipped_resumed"] == 1
    assert res["session_processed_pairs"] == 1
    assert res["global_viirs_transfer_bytes"] > 5_368_902_809  # never reset!
    assert SESSION_PRESET_DEFAULT_PAIRS["10_GIB_PRODUCTION"] == 65
    assert SESSION_PRESET_DEFAULT_PAIRS["25_GIB_PRODUCTION"] == 160


def _seed_completed_store(
    root: Path,
    *,
    package_id: str = "pkg-04",
    count: int = 10,
    payload_padding_bytes: int = 12_000,
    data_origin: DataOrigin = DataOrigin.OBSERVED,
    session_ids: list[str] | None = None,
) -> ProductionDriveStore:
    """Seed a ProductionDriveStore with deterministic synthetic/observed completed coverage outputs."""
    store = ProductionDriveStore(root)
    ledger = store.load_or_init_ledger()
    pkg_rec = ledger["packages"].setdefault(
        package_id,
        {
            "package_id": package_id,
            "status": "IN_PROGRESS",
            "cumulative_transfer_bytes": 1_000_000 * count,
            "failed_or_retry_transfer_bytes": 0,
            "total_retries": 0,
            "pair_records": {},
        },
    )
    # Build moderately compressible pseudo-random ASCII payload so compression ratio stays well under 100x
    pad_chunk = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_" * 16
    for i in range(count):
        pk = f"Suomi-NPP_202105{(i // 24) + 1:02d}T{i % 24:02d}3000.000Z"
        rel = f"processed/{package_id}/{pk}.coverage.json"
        out_path = root / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # Make each pair unique and non-trivial to compress (avoid >100x zip bomb ratio)
        reps = max(1, payload_padding_bytes // 64)
        rows = [
            f"{i:04d}-{r:05d}-{(i * 31 + r * 17) % 9973:04d}-{pad_chunk[(r * 7) % 64 : (r * 7) % 64 + 32]}"
            for r in range(reps)
        ]
        doc = {
            "pair_key": pk,
            "package_id": package_id,
            "data_origin": data_origin.value,
            "revision_id": "C2",
            "provenance_id": f"prov-{i:04d}",
            "processing_algorithm_version": "viirs_coverage_v1",
            "aoi_reference_sha256": "a" * 64,
            "grid_crs": "EPSG:32635",
            "negative_label_generation_blocked": True,
            "cells_blob": rows,
        }
        raw = (json.dumps(doc) + "\n").encode("utf-8")
        out_path.write_bytes(raw)
        sid = session_ids[i] if session_ids is not None else "sess-a"
        pkg_rec["pair_records"][pk] = {
            "pair_key": pk,
            "status": "COMPLETED",
            "session_id": sid,
            "reused_from_pilot": i < 5,
            "platform": "Suomi-NPP",
            "fire_granule_id": f"VNP14IMG.A2021121.{i:04d}.002.nc",
            "geo_granule_id": f"VNP03IMG.A2021121.{i:04d}.002.nc",
            "fire_sha256": sha256(f"fire-{i}".encode()).hexdigest(),
            "geo_sha256": sha256(f"geo-{i}".encode()).hexdigest(),
            "source_revision": "C2",
            "output_relative_path": rel,
            "output_sha256": sha256(raw).hexdigest(),
        }
    store.save_ledger(ledger)
    return store


# 16. Validate-before-publish blocks oversized monolithic ZIP (leaves no corrupt file)
def test_16_validate_before_publish_blocks_oversized_monolithic_zip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = _seed_completed_store(
        tmp_path / "store_over", count=6, payload_padding_bytes=20_000
    )
    out_zip = tmp_path / "exports" / "oversized_monolithic.zip"

    # Tighten validate_and_inspect_bundle_zip limit inside cloud_production to 50 KiB
    # to test fail-closed validate-before-publish without writing 105 MiB to disk
    from afet360_api.wildfire import cloud_production as cp

    orig_validate = cp.validate_and_inspect_bundle_zip

    def _tight_validate(zp: Path, expected_package_id: str | None = None) -> Any:
        return orig_validate(
            zp,
            max_bundle_bytes=50 * 1024,
            expected_package_id=expected_package_id,
        )

    monkeypatch.setattr(cp, "validate_and_inspect_bundle_zip", _tight_validate)

    with pytest.raises(BundleSecurityError, match="Zip bomb guard"):
        export_production_bundle(
            store=store,
            package_id="pkg-04",
            shard_id="s-over",
            output_zip=out_zip,
        )

    assert not out_zip.exists()
    assert not out_zip.with_suffix(".zip.tmp").exists()
    assert not out_zip.with_suffix(".zip.sha256").exists()


# 17. Sharded export scale tests: 121, 160, and 292 pairs under canonical 100 MiB guard
@pytest.mark.parametrize(
    ("pair_count", "payload_bytes", "shard_cap_bytes", "min_expected_shards"),
    [
        (121, 20_000, 1_200_000, 2),
        (160, 20_000, 1_200_000, 3),
        (292, 20_000, 1_500_000, 4),
    ],
)
def test_17_sharded_export_scalability_121_160_292_pairs(
    tmp_path: Path,
    pair_count: int,
    payload_bytes: int,
    shard_cap_bytes: int,
    min_expected_shards: int,
) -> None:
    store = _seed_completed_store(
        tmp_path / f"store_{pair_count}",
        count=pair_count,
        payload_padding_bytes=payload_bytes,
        data_origin=DataOrigin.OBSERVED,
    )
    out_dir = tmp_path / f"exports_{pair_count}"
    res = export_production_sharded_bundles(
        store=store,
        package_id="pkg-04",
        shard_id=f"scale-{pair_count}",
        output_dir=out_dir,
        export_scope="PACKAGE_CUMULATIVE",
        max_shard_uncompressed_bytes=shard_cap_bytes,
    )

    assert res.total_pairs == pair_count
    assert res.shard_count >= min_expected_shards
    assert res.data_origin == DataOrigin.OBSERVED
    assert res.index_path.is_file()
    assert res.index_sha256_path.is_file()
    assert len(res.shard_zip_paths) == res.shard_count
    assert len(res.shard_sha256_paths) == res.shard_count

    for zp, sp, man in zip(
        res.shard_zip_paths, res.shard_sha256_paths, res.shard_manifests, strict=True
    ):
        assert zp.is_file()
        assert sp.is_file()
        assert man.total_uncompressed_bytes <= DEFAULT_MAX_BUNDLE_BYTES
        # Independent canonical validation of every single shard
        v_man, _ = validate_and_inspect_bundle_zip(zp, expected_package_id="pkg-04")
        assert v_man.data_origin == DataOrigin.OBSERVED

    idx_doc = json.loads(res.index_path.read_text(encoding="utf-8"))
    assert idx_doc["schema_version"] == PRODUCTION_EXPORT_INDEX_SCHEMA_VERSION
    assert idx_doc["security_limit_bytes"] == DEFAULT_MAX_BUNDLE_BYTES
    assert idx_doc["total_pairs"] == pair_count

    # Full quarantine verification & idempotent re-run
    qdir = tmp_path / f"quarantine_{pair_count}"
    q1 = validate_and_import_sharded_export(res.index_path, qdir, commit=False)
    q2 = validate_and_import_sharded_export(res.index_path, qdir, commit=False)
    assert q1["status"] == "QUARANTINE_VERIFIED"
    assert q1["total_pairs"] == pair_count
    assert q1["shard_count"] == res.shard_count
    assert q2["total_pairs"] == pair_count


# 18. Sharded export rejects missing, corrupt, duplicate, mixed-origin, and unsafe limits
def test_18_sharded_export_fail_closed_security_checks(tmp_path: Path) -> None:
    store = _seed_completed_store(
        tmp_path / "store_sec", count=12, payload_padding_bytes=20_000
    )
    # Refuse shard cap above HARD_MAX_EXPORT_SHARD_UNCOMPRESSED_BYTES (95 MiB)
    with pytest.raises(ValueError, match="max_shard_uncompressed_bytes"):
        export_production_sharded_bundles(
            store=store,
            package_id="pkg-04",
            shard_id="bad-cap",
            output_dir=tmp_path / "out_bad_cap",
            max_shard_uncompressed_bytes=HARD_MAX_EXPORT_SHARD_UNCOMPRESSED_BYTES + 1,
        )

    out_dir = tmp_path / "out_sec"
    res = export_production_sharded_bundles(
        store=store,
        package_id="pkg-04",
        shard_id="sec-s1",
        output_dir=out_dir,
        max_shard_uncompressed_bytes=220_000,
    )
    assert res.shard_count >= 2

    # Reject commit=True
    with pytest.raises(ValueError, match="commit=False"):
        validate_and_import_sharded_export(
            res.index_path, tmp_path / "q_commit", commit=True
        )

    # Reject corrupted shard SHA-256
    corrupt_zip = res.shard_zip_paths[0]
    orig_bytes = corrupt_zip.read_bytes()
    corrupt_zip.write_bytes(orig_bytes + b"tamper")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_and_import_sharded_export(
            res.index_path, tmp_path / "q_corrupt", commit=False
        )
    corrupt_zip.write_bytes(orig_bytes)

    # Reject missing shard ZIP
    corrupt_zip.unlink()
    with pytest.raises(FileNotFoundError, match="Missing shard ZIP"):
        validate_and_import_sharded_export(
            res.index_path, tmp_path / "q_missing", commit=False
        )
    corrupt_zip.write_bytes(orig_bytes)

    # Reject duplicate pair_key across shards (tamper index + update index sha)
    idx_doc = json.loads(res.index_path.read_text(encoding="utf-8"))
    dup_key = idx_doc["shards"][0]["pair_keys"][0]
    idx_doc["shards"][1]["pair_keys"].append(dup_key)
    res.index_path.write_text(json.dumps(idx_doc, indent=2), encoding="utf-8")
    res.index_sha256_path.write_text(
        f"{sha256(res.index_path.read_bytes()).hexdigest()}  {res.index_path.name}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="pair_keys mismatch|Duplicate pair_key"):
        validate_and_import_sharded_export(
            res.index_path, tmp_path / "q_dup", commit=False
        )

    # Reject mixed OBSERVED + SYNTHETIC records in sharded export
    mixed_store = _seed_completed_store(
        tmp_path / "store_mixed", count=4, payload_padding_bytes=4_000
    )
    first_cov = next((tmp_path / "store_mixed" / "processed" / "pkg-04").glob("*.json"))
    parsed = json.loads(first_cov.read_text(encoding="utf-8"))
    parsed["data_origin"] = DataOrigin.SYNTHETIC.value
    new_raw = json.dumps(parsed).encode("utf-8")
    first_cov.write_bytes(new_raw)
    m_ledger = json.loads(mixed_store.ledger_path.read_text(encoding="utf-8"))
    # Re-sync output_sha256 so the store integrity check passes and mixed-origin guard triggers
    m_ledger["packages"]["pkg-04"]["pair_records"][parsed["pair_key"]][
        "output_sha256"
    ] = sha256(new_raw).hexdigest()
    mixed_store.save_ledger(m_ledger)
    with pytest.raises(ValueError, match="mixed OBSERVED and SYNTHETIC"):
        export_production_sharded_bundles(
            store=mixed_store,
            package_id="pkg-04",
            shard_id="mixed-s1",
            output_dir=tmp_path / "out_mixed",
        )


# 19. SESSION_ONLY delta export vs PACKAGE_CUMULATIVE & interrupted .tmp cleanup
def test_19_session_only_delta_export_and_tmp_cleanup(tmp_path: Path) -> None:
    sids = ["sess-1", "sess-1", "sess-1", "sess-2", "sess-2", "sess-2"]
    store = _seed_completed_store(
        tmp_path / "store_delta",
        count=6,
        payload_padding_bytes=5_000,
        session_ids=sids,
    )
    out_dir = tmp_path / "out_delta"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Simulate leftover .tmp from an interrupted previous export
    stale_tmp = out_dir / "delta_s2_part001of001.zip.tmp"
    stale_tmp.write_bytes(b"partial-corrupt-zip")

    res = export_production_sharded_bundles(
        store=store,
        package_id="pkg-04",
        shard_id="sess-2",
        output_dir=out_dir,
        export_prefix="delta_s2",
        export_scope="SESSION_ONLY",
        session_id_filter="sess-2",
        max_shard_uncompressed_bytes=DEFAULT_EXPORT_SHARD_MAX_UNCOMPRESSED_BYTES,
    )
    assert res.total_pairs == 3
    assert res.shard_count == 1
    assert not stale_tmp.exists()
    q = validate_and_import_sharded_export(
        res.index_path, tmp_path / "q_delta", commit=False
    )
    assert q["total_pairs"] == 3


# 20. Clean resume clears last_session_error while preserving last_historical_error
def test_20_last_session_error_cleared_while_historical_preserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    inv = _make_inventory("pkg-04", plan.pairs[:2])
    prod_root = tmp_path / "prod_err_sep"

    # Seed a historical error in ledger from an earlier session
    store = ProductionDriveStore(prod_root)
    ledger = store.load_or_init_ledger()
    ledger["last_error"] = "Transfer budget exceeded (historical)"
    ledger["last_session_error"] = "Transfer budget exceeded (historical)"
    ledger["last_historical_error"] = "Transfer budget exceeded (historical)"
    store.save_ledger(ledger)

    # Run a clean session with 0 errors
    res = run_production_acquisition_session(
        config=ProductionSessionConfig(
            session_id="clean-s2",
            mode=ExecutionMode.APPROVED_REAL_PRODUCTION,
            user_approved_production=True,
            budget=ProductionSessionBudget(session_max_granule_pairs=2),
        ),
        inventories=(inv,),
        production_root=prod_root,
        temp_dir=tmp_path / "tmp_clean",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        auth_preflight=_ok_preflight(),
        downloader=_make_mock_downloader(),
    )
    assert res["status"] == "COMPLETED"
    assert res["session_failed_pairs"] == 0
    ps = res["progress_summary"]
    assert ps["last_session_error"] is None
    assert ps["last_error"] is None
    assert ps["last_historical_error"] == "Transfer budget exceeded (historical)"


# 21. Production notebook includes sharded export, EXPORT_ONLY_RECOVER, and accurate ledger counts
def test_21_production_notebook_sharded_export_and_recovery_mode() -> None:
    nb_text = PROD_NOTEBOOK_PATH.read_text(encoding="utf-8")
    assert "EXPORT_ONLY_RECOVER = False" in nb_text
    assert "MAX_SHARD_UNCOMPRESSED_MIB = 80" in nb_text
    assert "export_production_sharded_bundles" in nb_text
    assert "already_completed_in_ledger" in nb_text
    assert "APPROVE_REAL_PRODUCTION_SESSION = False" in nb_text
    assert "ENABLE_REAL_CLOUD_ACQUISITION = False" in nb_text
    audit = audit_notebook_for_secret_leakage(PROD_NOTEBOOK_PATH)
    assert audit["passed"] is True, audit
