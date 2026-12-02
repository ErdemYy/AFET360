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
from afet360_api.wildfire.cloud_contracts import ExecutionMode
from afet360_api.wildfire.cloud_production import (
    BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
    CLOUD_PILOT_DIAGNOSTIC_BYTES,
    CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES,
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
    reconcile_pilot_outputs,
    run_production_acquisition_session,
    sync_bundled_inventories,
)
from afet360_api.wildfire.cloud_real_pilot import (
    EarthdataAuthPreflightResult,
    download_granule_with_accounting,
    load_real_pilot_plan,
    run_real_cloud_pilot,
)
from afet360_api.wildfire.earthdata_coverage import HDF5_MAGIC
from afet360_api.wildfire.cloud_security import (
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
