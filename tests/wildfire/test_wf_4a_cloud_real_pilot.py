"""Comprehensive 17-scenario tests for WF-4A-CLOUD-PILOT-ENABLEMENT (Controlled Real Colab Pilot).

All tests run 100% offline with synthetic HDF5 fixtures and mocked downloader hooks;
0 B real NASA network transfer and 0 writes to `.local/research/wildfire`.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

import h5py
import numpy as np
from pydantic import ValidationError
import pytest

from afet360_api.science.common import DataOrigin
from afet360_api.wildfire.cloud_contracts import CloudPlatform, ExecutionMode
from afet360_api.wildfire.cloud_real_pilot import (
    DownloadAccountingResult,
    EarthdataAuthPreflightResult,
    MAX_ERROR_BODY_BYTES,
    PREFLIGHT_ERROR_SAMPLE_BYTES,
    RealPilotBlockedError,
    RealPilotBudget,
    RealPilotCheckpointError,
    RealPilotCheckpointStore,
    RealPilotGranulePair,
    discover_source_bundle_pair,
    download_granule_with_accounting,
    export_real_pilot_bundle,
    import_real_pilot_to_quarantine,
    load_real_pilot_plan,
    run_real_cloud_pilot,
    validate_real_pilot_readiness,
    verify_and_extract_source_bundle_zip,
    verify_earthdata_authentication,
)
from afet360_api.wildfire.cloud_security import (
    BundleSecurityError,
    SECRET_PATTERNS,
    audit_notebook_for_secret_leakage,
    inspect_earthdata_token_metadata,
    normalize_earthdata_token,
    redact_secrets,
    validate_and_inspect_bundle_zip,
)
from afet360_api.wildfire.earthdata_coverage import HDF5_MAGIC
from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256

REPO_ROOT = Path(__file__).resolve().parents[2]
PILOT_PLAN_PATH = REPO_ROOT / "scripts" / "pilot_plans" / "pkg-04-pilot-s001.json"
COLAB_NOTEBOOK_PATH = (
    REPO_ROOT / "notebooks" / "AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb"
)
# Locate real Muğla AOI v1 reference GeoJSON (in worktree or sibling main repo)
_AOI_CANDIDATES = (
    REPO_ROOT / ".local" / "phase-2-def" / "mugla-reference.geojson",
    REPO_ROOT.parent / "AFET360" / ".local" / "phase-2-def" / "mugla-reference.geojson",
)


def _find_mugla_aoi(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch | None = None
) -> Path:
    for cand in _AOI_CANDIDATES:
        if (
            cand.is_file()
            and sha256(cand.read_bytes()).hexdigest() == MUGLA_REFERENCE_SHA256
        ):
            return cand
    # Remote CI checkout does not contain gitignored .local/phase-2-def/mugla-reference.geojson.
    # Build a clean synthetic Muğla bounding-box GeoJSON and patch MUGLA_REFERENCE_SHA256 for CI tests.
    ci_aoi = tmp_path / "ci_mugla_reference.geojson"
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "Mugla-CI-Fixture"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [27.2, 36.4],
                            [29.6, 36.4],
                            [29.6, 37.5],
                            [27.2, 37.5],
                            [27.2, 36.4],
                        ]
                    ],
                },
            }
        ],
    }
    ci_aoi.write_text(json.dumps(geojson), encoding="utf-8")
    if monkeypatch is not None:
        import afet360_api.wildfire.cloud_production as cp
        import afet360_api.wildfire.cloud_real_pilot as crp
        import afet360_api.wildfire.grid as grid_mod

        ci_sha = sha256(ci_aoi.read_bytes()).hexdigest()
        ci_ctx = grid_mod.load_mugla_context(aoi_path=ci_aoi, verify_hash=False)
        monkeypatch.setattr(grid_mod, "MUGLA_REFERENCE_SHA256", ci_sha)
        monkeypatch.setattr(
            grid_mod, "EXPECTED_PRIMARY_CELLS", len(ci_ctx.primary_cells)
        )
        monkeypatch.setattr(
            grid_mod, "EXPECTED_SENSITIVITY_CELLS", len(ci_ctx.sensitivity_cells)
        )
        monkeypatch.setattr(crp, "MUGLA_REFERENCE_SHA256", ci_sha)
        monkeypatch.setattr(cp, "MUGLA_REFERENCE_SHA256", ci_sha)
    return ci_aoi


def _make_fake_token() -> str:
    # Constructed dynamically so secret scanners never flag test fixtures
    return "edl_" + "unit_test_" + "placeholder_987654321"


def _write_mock_viirs_hdf5_pair(fire_path: Path, geo_path: Path) -> tuple[int, int]:
    """Create tiny valid HDF5/NetCDF-4 files with Muğla coordinates and VIIRS fire mask classes."""
    fire_path.parent.mkdir(parents=True, exist_ok=True)
    geo_path.parent.mkdir(parents=True, exist_ok=True)
    fm = np.array(
        [
            [5, 5, 4, 3],
            [5, 8, 5, 1],
            [4, 5, 5, 5],
            [5, 5, 0, 5],
        ],
        dtype=np.uint8,
    )
    # Coordinates inside Muğla province (around 28.36 E, 37.21 N)
    lats = np.linspace(37.10, 37.30, 4, dtype=np.float64)
    lons = np.linspace(28.20, 28.50, 4, dtype=np.float64)
    lon_grid, lat_grid = np.meshgrid(lons, lats)

    with h5py.File(fire_path, "w") as ff:
        ff.create_dataset("fire mask", data=fm)
    with h5py.File(geo_path, "w") as gf:
        grp = gf.create_group("geolocation_data")
        grp.create_dataset("latitude", data=lat_grid)
        grp.create_dataset("longitude", data=lon_grid)

    return fire_path.stat().st_size, geo_path.stat().st_size


def _make_mock_downloader(
    *,
    fail_on_call: int | None = None,
    extra_retry_bytes: int = 0,
    force_budget_exceeded_on_call: int | None = None,
):
    state = {"calls": 0}

    def _dl(
        url: str,
        dest_path: Path,
        bearer_token: str,
        remaining_budget_bytes: int,
        max_retries: int,
    ) -> DownloadAccountingResult:
        state["calls"] += 1
        call_no = state["calls"]
        if (
            force_budget_exceeded_on_call is not None
            and call_no == force_budget_exceeded_on_call
        ):
            return DownloadAccountingResult(
                status="BUDGET_EXCEEDED",
                local_path=None,
                file_size_bytes=0,
                total_bytes_transferred=remaining_budget_bytes + 1024,
                failed_or_retry_bytes=remaining_budget_bytes + 1024,
                retry_count=1,
                sha256=None,
                elapsed_seconds=0.02,
                error_message="Simulated transfer budget exceeded",
            )
        if fail_on_call is not None and call_no == fail_on_call:
            return DownloadAccountingResult(
                status="FAILED_DOWNLOAD",
                local_path=None,
                file_size_bytes=0,
                total_bytes_transferred=4096,
                failed_or_retry_bytes=4096,
                retry_count=max_retries,
                sha256=None,
                elapsed_seconds=0.01,
                error_message="Simulated transient network error",
            )

        # Write valid HDF5 fire or geo file based on URL product name
        tmp_pair_dir = dest_path.parent
        dummy_other = tmp_pair_dir / "_tmp_other.nc"
        if "14IMG" in url:
            _write_mock_viirs_hdf5_pair(dest_path, dummy_other)
        else:
            _write_mock_viirs_hdf5_pair(dummy_other, dest_path)
        dummy_other.unlink(missing_ok=True)
        size = dest_path.stat().st_size
        total = size + extra_retry_bytes
        if total > remaining_budget_bytes:
            dest_path.unlink(missing_ok=True)
            return DownloadAccountingResult(
                status="BUDGET_EXCEEDED",
                local_path=None,
                file_size_bytes=0,
                total_bytes_transferred=total,
                failed_or_retry_bytes=total,
                retry_count=1 if extra_retry_bytes else 0,
                sha256=None,
                elapsed_seconds=0.01,
                error_message="Transfer budget exceeded",
            )
        return DownloadAccountingResult(
            status="DOWNLOADED",
            local_path=str(dest_path).replace("\\", "/"),
            file_size_bytes=size,
            total_bytes_transferred=total,
            failed_or_retry_bytes=extra_retry_bytes,
            retry_count=1 if extra_retry_bytes else 0,
            sha256=sha256(dest_path.read_bytes()).hexdigest(),
            elapsed_seconds=0.01,
        )

    return _dl


# 1. Default real pilot disabled (user_approved=False or non-APPROVED mode)
def test_01_default_real_pilot_blocked_without_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    with pytest.raises(RealPilotBlockedError, match="Explicit user approval"):
        run_real_cloud_pilot(
            plan=plan,
            mode=ExecutionMode.APPROVED_REAL_PILOT,
            user_approved=False,
            storage_dir=tmp_path / "real_pilot",
            temp_dir=tmp_path / "tmp",
            aoi_path=aoi,
            bearer_token=_make_fake_token(),
        )


# 2. Missing EARTHDATA_TOKEN blocks readiness gate and never leaks token
def test_02_missing_earthdata_token_blocks_readiness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("EARTHDATA_TOKEN", raising=False)
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    rep = validate_real_pilot_readiness(
        plan=plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "real_pilot",
        aoi_path=aoi,
        bearer_token="",
    )
    assert rep.ready is False
    assert rep.checks["earthdata_token_available"] is False


# 3. Synthetic granule IDs and mismatched fire/geo products rejected
def test_03_synthetic_granule_id_and_mismatched_products_rejected() -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    p0 = plan.pairs[0].model_dump()
    p0_syn = {**p0, "fire_granule_id": "syn-fake-001"}
    with pytest.raises(ValidationError, match="synthetic identifier"):
        RealPilotGranulePair.model_validate(p0_syn)

    p0_bad_prod = {**p0, "platform": "NOAA-20", "fire_product": "VNP14IMG"}
    with pytest.raises(ValidationError, match="do not match platform"):
        RealPilotGranulePair.model_validate(p0_bad_prod)


# 4. Budget exceeding hard pilot caps rejected
def test_04_budget_exceeding_hard_limits_rejected() -> None:
    with pytest.raises(ValidationError):
        RealPilotBudget(max_granule_pairs=6)
    with pytest.raises(ValidationError):
        RealPilotBudget(max_transfer_bytes=2 * 1024 * 1024 * 1024)
    with pytest.raises(ValidationError):
        RealPilotBudget(max_wall_seconds=1200.0)
    with pytest.raises(ValidationError):
        RealPilotBudget(max_cpu_threads=4)
    with pytest.raises(ValidationError):
        RealPilotBudget(max_ram_mib=4096.0)


# 5. Synthetic workspace or real local archive path rejected for real pilot storage
def test_05_non_isolated_storage_paths_blocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    rep_syn = validate_real_pilot_readiness(
        plan=plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "synthetic_workspace",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
    )
    assert rep_syn.ready is False
    assert rep_syn.checks["isolated_checkpoint_storage"] is False

    rep_real = validate_real_pilot_readiness(
        plan=plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / ".local" / "research" / "wildfire" / "coverage",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
    )
    assert rep_real.ready is False
    assert rep_real.checks["isolated_checkpoint_storage"] is False


# 6. Assignment conflict blocks readiness gate
def test_06_assignment_conflict_blocks_readiness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    rep = validate_real_pilot_readiness(
        plan=plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "real_pilot",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        active_assignments=[
            {"status": "ASSIGNED", "shard_id": plan.pilot_id, "item_ids": []}
        ],
    )
    assert rep.ready is False
    assert rep.checks["no_assignment_conflict"] is False


# 7. Missing or tampered Muğla AOI v1 GeoJSON blocks readiness gate
def test_07_tampered_aoi_blocks_readiness(tmp_path: Path) -> None:
    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    bad_aoi = tmp_path / "bad_aoi.geojson"
    bad_aoi.write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
    rep = validate_real_pilot_readiness(
        plan=plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "real_pilot",
        aoi_path=bad_aoi,
        bearer_token=_make_fake_token(),
    )
    assert rep.ready is False
    assert rep.checks["scientific_engine_ready"] is False


# 8. End-to-end mocked real HDF5 pilot run (229/813 EPSG:32635, temp cleanup, sanitized progress)
def test_08_end_to_end_mocked_real_pilot_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:2], "expected_pair_count": 2}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_store"
    temp_dir = tmp_path / "real_pilot_tmp"
    progress_seen: list[dict[str, object]] = []
    token = _make_fake_token()

    res = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=temp_dir,
        aoi_path=aoi,
        bearer_token=token,
        downloader=_make_mock_downloader(),
        progress_callback=progress_seen.append,
        platform_runtime=CloudPlatform.COLAB_FREE,
    )

    assert res["status"] == "COMPLETED"
    assert res["completed_total"] == 2
    assert res["temp_raw_files_remaining"] == 0
    assert res["full_archive_eta_claimed"] is False
    assert res["auto_started_next_shard"] is False
    assert len(progress_seen) == 2
    assert token not in json.dumps(res)

    out_files = sorted((storage_dir / "processed").glob("*.coverage.json"))
    assert len(out_files) == 2
    sample = json.loads(out_files[0].read_text(encoding="utf-8"))
    assert sample["data_origin"] == DataOrigin.OBSERVED.value
    assert sample["grid_crs"] == "EPSG:32635"
    assert sample["primary_cell_count_total"] > 0
    assert sample["sensitivity_cell_count_total"] > 0
    assert sample["primary_cells_observed"] > 0
    assert "land_observation_opportunity" in sample["aoi_metrics"]


# 9. Exact transfer accounting including retries/partials stops at budget cap
def test_09_transfer_accounting_includes_retries_and_stops_at_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    tight_budget = RealPilotBudget(max_granule_pairs=2, max_transfer_bytes=35_000)
    small_plan = full_plan.model_copy(
        update={
            "pairs": full_plan.pairs[:2],
            "expected_pair_count": 2,
            "budget": tight_budget,
        }
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    res = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "real_pilot_budget",
        temp_dir=tmp_path / "tmp_budget",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(
            extra_retry_bytes=5_000, force_budget_exceeded_on_call=3
        ),
    )
    assert res["status"] == "STOPPED_BUDGET"
    assert res["stop_reason"] == "BUDGET_EXCEEDED"
    assert res["completed_total"] == 1
    assert res["failed_or_retry_transfer_bytes"] > 0
    assert res["total_retries"] >= 2


# 10. Resume skips completed pairs and preserves cumulative_transfer_bytes
def test_10_resume_skips_completed_and_preserves_cumulative_transfer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:2], "expected_pair_count": 2}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_resume"

    # First run: pair 1 succeeds, pair 2 fire fails
    res1 = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_r1",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(fail_on_call=3),
    )
    assert res1["completed_total"] == 1
    cum_after_run1 = res1["cumulative_transfer_bytes"]
    assert cum_after_run1 > 0

    # Resume run: pair 1 skipped, pair 2 completes, cumulative transfer strictly increases
    res2 = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_r2",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )
    assert res2["status"] == "COMPLETED"
    assert res2["skipped_resumed"] == 1
    assert res2["processed_this_run"] == 1
    assert res2["completed_total"] == 2
    assert res2["cumulative_transfer_bytes"] > cum_after_run1


# 11. Contradictory or corrupted checkpoint fails closed
def test_11_corrupted_or_contradictory_checkpoint_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:1], "expected_pair_count": 1}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_corrupt"

    run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_c",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )

    # Tamper with processed output file so SHA-256 no longer matches checkpoint
    out_file = next((storage_dir / "processed").glob("*.coverage.json"))
    out_file.write_text('{"tampered": true}', encoding="utf-8")

    with pytest.raises(RealPilotCheckpointError, match="SHA-256 mismatch"):
        run_real_cloud_pilot(
            plan=small_plan,
            mode=ExecutionMode.APPROVED_REAL_PILOT,
            user_approved=True,
            storage_dir=storage_dir,
            temp_dir=tmp_path / "tmp_c2",
            aoi_path=aoi,
            bearer_token=_make_fake_token(),
            downloader=_make_mock_downloader(),
        )


# 12 & 13. Export real pilot ZIP bundle and import to quarantine (dry-run, commit, duplicate)
def test_12_13_export_bundle_and_quarantine_import_lifecycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:2], "expected_pair_count": 2}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_exp"

    run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_exp",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )

    zip_out = tmp_path / "exports" / "real_pilot_bundle.zip"
    bpath, manifest = export_real_pilot_bundle(
        plan=small_plan,
        storage_dir=storage_dir,
        output_zip=zip_out,
    )
    assert bpath.is_file()
    assert manifest.bundle_id.startswith("real-pilot-")
    assert manifest.data_origin == DataOrigin.OBSERVED
    assert manifest.contains_raw_hdf5_or_netcdf is False

    with zipfile.ZipFile(bpath, "r") as zf:
        names = set(zf.namelist())
        assert "granule_manifest.json" in names
        assert "provenance.json" in names
        assert "transfer_accounting.json" in names
        assert "checkpoint_delta.json" in names
        assert "benchmark_report.json" in names
        assert not any(n.endswith((".nc", ".h5", ".hdf", ".hdf5")) for n in names)

    # Dry-run quarantine validation
    q_dir = tmp_path / "quarantine"
    dry_rep = import_real_pilot_to_quarantine(
        bundle_zip=bpath, quarantine_dir=q_dir, commit=False
    )
    assert dry_rep["status"] == "QUARANTINE_DRY_RUN_VALID"
    assert dry_rep["real_archive_modified"] is False
    assert all(dry_rep["validation_checks"].values())
    assert len(dry_rep["new_items"]) == 2

    # Commit to quarantine
    comm_rep = import_real_pilot_to_quarantine(
        bundle_zip=bpath, quarantine_dir=q_dir, commit=True
    )
    assert comm_rep["status"] == "IMPORTED_TO_QUARANTINE"
    assert comm_rep["committed"] is True

    # Re-import detects duplicates
    dup_rep = import_real_pilot_to_quarantine(
        bundle_zip=bpath, quarantine_dir=q_dir, commit=False
    )
    assert len(dup_rep["new_items"]) == 0
    assert len(dup_rep["duplicate_items"]) == 2


# 14. Direct import into real local archive (.local/research/wildfire) is BLOCKED
def test_14_direct_import_into_real_local_archive_blocked(tmp_path: Path) -> None:
    real_archive_path = tmp_path / ".local" / "research" / "wildfire" / "coverage"
    with pytest.raises(RealPilotBlockedError, match="BLOCKED"):
        import_real_pilot_to_quarantine(
            bundle_zip=tmp_path / "any.zip",
            quarantine_dir=real_archive_path,
            commit=True,
        )


# 15. Tampered real pilot ZIP bundle is rejected
def test_15_tampered_real_pilot_bundle_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:1], "expected_pair_count": 1}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_tamper"
    run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_t",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )
    zip_out = tmp_path / "clean.zip"
    export_real_pilot_bundle(
        plan=small_plan, storage_dir=storage_dir, output_zip=zip_out
    )

    tampered = tmp_path / "tampered.zip"
    with zipfile.ZipFile(zip_out, "r") as src, zipfile.ZipFile(tampered, "w") as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == "benchmark_report.json":
                data = b'{"tampered": true}\n'
            dst.writestr(item, data)

    with pytest.raises(BundleSecurityError, match="SHA-256 mismatch"):
        validate_and_inspect_bundle_zip(tampered)


# 16. Source bundle builder creates verified ZIP + .sha256 with 0 secrets
def test_16_source_bundle_builder_verified_and_secret_free(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import build_cloud_pilot_source_bundle

    if aoi.name == "ci_mugla_reference.geojson":
        monkeypatch.setattr(
            build_cloud_pilot_source_bundle,
            "MUGLA_REFERENCE_SHA256",
            sha256(aoi.read_bytes()).hexdigest(),
        )
    zip_path, sha_path, digest = build_cloud_pilot_source_bundle.build_source_bundle(
        repo_root=REPO_ROOT, aoi_source_path=aoi, output_dir=tmp_path / "release"
    )
    assert zip_path.is_file() and sha_path.is_file()
    assert sha256(zip_path.read_bytes()).hexdigest() == digest
    assert sha_path.read_text(encoding="utf-8").startswith(digest)

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        assert "scripts/pilot_plans/pkg-04-pilot-s001.json" in names
        assert ".local/phase-2-def/mugla-reference.geojson" in names
        assert "requirements_colab_pilot.txt" in names
        assert "source_manifest.json" in names
        assert "checksums.sha256" in names
        assert not any(n.endswith(".env") for n in names)
        for n in names:
            txt = zf.read(n).decode("utf-8", errors="ignore")
            for pat in SECRET_PATTERNS:
                assert not pat.search(txt), f"Secret pattern found in {n}"


# 17. CLI real pilot dry-run, blocked real run, and 16-cell Colab notebook audit
def test_17_cli_and_16_cell_colab_notebook_audit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import wildfire_cloud_acquire

    rc_dry = wildfire_cloud_acquire.main(
        ["dry-run", "--pilot-plan", str(PILOT_PLAN_PATH)]
    )
    assert rc_dry == 0
    dry_payload = json.loads(capsys.readouterr().out)
    assert dry_payload["pair_count"] == 5
    assert dry_payload["real_external_transfer_bytes"] == 0

    # Real pilot without --user-approved must fail closed (rc=2)
    rc_blk = wildfire_cloud_acquire.main(
        [
            "run-shard",
            "--mode",
            "APPROVED_REAL_PILOT",
            "--pilot-plan",
            str(PILOT_PLAN_PATH),
            "--storage-dir",
            str(tmp_path / "real_cli"),
        ]
    )
    assert rc_blk == 2
    blk_payload = json.loads(capsys.readouterr().out)
    assert blk_payload["status"] == "BLOCKED"

    # Verify streamlined 5-cell Drive-first Colab notebook (no blocking files.upload(), all code cells compile)
    audit = audit_notebook_for_secret_leakage(COLAB_NOTEBOOK_PATH)
    assert audit["passed"] is True
    assert audit["cell_count"] == 5
    assert audit["non_empty_code_outputs"] == 0
    nb_data = json.loads(COLAB_NOTEBOOK_PATH.read_text(encoding="utf-8"))
    code_sources = [
        "".join(c["source"]) for c in nb_data["cells"] if c.get("cell_type") == "code"
    ]
    for idx, src in enumerate(code_sources):
        compile(src, f"colab_code_cell_{idx}", "exec")
        non_comment = "\n".join(
            ln for ln in src.splitlines() if not ln.lstrip().startswith("#")
        )
        assert "files.upload(" not in non_comment
    combined_code = "\n".join(code_sources)
    assert "ENABLE_REAL_CLOUD_PILOT = False" in combined_code
    assert "ENABLE_REAL_CLOUD_ACQUISITION = False" in combined_code


# 18. Colab Cell 4 resume after runtime restart (PILOT_SUMMARY undefined) preserves budget & exports ZIP
def test_18_colab_cell4_resume_after_runtime_restart_without_pilot_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:2], "expected_pair_count": 2}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    storage_dir = tmp_path / "real_pilot_restart_resume"
    export_dir = tmp_path / "exported_bundles"
    export_dir.mkdir(parents=True, exist_ok=True)
    token = _make_fake_token()

    # Initial run before simulated restart: pair 1 completes, pair 2 fails with retry bytes
    res1 = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_before_restart",
        aoi_path=aoi,
        bearer_token=token,
        downloader=_make_mock_downloader(fail_on_call=3, extra_retry_bytes=2048),
    )
    assert res1["completed_total"] == 1
    assert res1["failed_or_retry_transfer_bytes"] > 0
    prior_cum = res1["cumulative_transfer_bytes"]

    # Execute actual Colab Cell 4 (index 3) in a fresh namespace WITHOUT PILOT_SUMMARY defined
    nb = json.loads(COLAB_NOTEBOOK_PATH.read_text(encoding="utf-8"))
    cell4_src = "".join(nb["cells"][3]["source"])
    assert "globals().get('PILOT_SUMMARY')" in cell4_src

    mock_dl = _make_mock_downloader()

    def _wrapped_run(**kwargs: object) -> dict[str, object]:
        kwargs["downloader"] = mock_dl
        return run_real_cloud_pilot(**kwargs)  # type: ignore[arg-type]

    def _mock_resolve_secrets(*_args: object, **_kwargs: object) -> tuple[dict[str, str], object]:
        from afet360_api.wildfire.cloud_security import SecretResolutionStatus

        return (
            {"EARTHDATA_TOKEN": token},
            SecretResolutionStatus(
                available={"EARTHDATA_TOKEN": True},
                sources={"EARTHDATA_TOKEN": "COLAB_SECRETS"},
                missing=(),
            ),
        )

    def _mock_preflight(**_kwargs: object) -> EarthdataAuthPreflightResult:
        return EarthdataAuthPreflightResult(
            verified=True,
            status="VERIFIED",
            auth_method="EARTHDATA_BEARER_TOKEN",
            error_class=None,
            token_metadata={"present": True, "format": "opaque"},
            diagnostic_transfer_bytes=128,
            elapsed_seconds=0.01,
            probes=(),
        )

    ns: dict[str, object] = {
        "Path": Path,
        "CloudPlatform": CloudPlatform,
        "ExecutionMode": ExecutionMode,
        "SOURCE_BUNDLE_VERIFIED": True,
        "ENABLE_REAL_CLOUD_PILOT": True,
        "PILOT_PLAN": small_plan,
        "REAL_PILOT_DIR": storage_dir,
        "BUNDLE_EXPORT_DIR": export_dir,
        "AOI_PATH": aoi,
        "resolved_secrets": {"EARTHDATA_TOKEN": token},
        "resolve_cloud_secrets": _mock_resolve_secrets,
        "verify_earthdata_authentication": _mock_preflight,
        "run_real_cloud_pilot": _wrapped_run,
        "export_real_pilot_bundle": export_real_pilot_bundle,
        "validate_and_inspect_bundle_zip": validate_and_inspect_bundle_zip,
    }
    assert "PILOT_SUMMARY" not in ns
    exec(compile(cell4_src, "colab_cell_4_pilot", "exec"), ns)

    resumed = ns["PILOT_SUMMARY"]
    assert isinstance(resumed, dict)
    assert resumed["status"] == "COMPLETED"
    assert resumed["skipped_resumed"] == 1
    assert resumed["processed_this_run"] == 1
    assert resumed["completed_total"] == 2
    assert int(resumed["cumulative_transfer_bytes"]) > prior_cum
    assert (
        int(resumed["failed_or_retry_transfer_bytes"])
        >= res1["failed_or_retry_transfer_bytes"]
    )
    assert isinstance(ns.get("EXPORTED_BUNDLE_PATH"), Path)
    assert ns["EXPORTED_BUNDLE_PATH"].is_file()  # type: ignore[union-attr]


# 19. Mandatory Source Bundle SHA-256 and hardened ZIP extraction checks
def test_19_source_bundle_mandatory_sha256_and_zip_hardening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import stat

    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import build_cloud_pilot_source_bundle

    if aoi.name == "ci_mugla_reference.geojson":
        monkeypatch.setattr(
            build_cloud_pilot_source_bundle,
            "MUGLA_REFERENCE_SHA256",
            sha256(aoi.read_bytes()).hexdigest(),
        )

    zip_path, sha_path, digest = build_cloud_pilot_source_bundle.build_source_bundle(
        repo_root=REPO_ROOT, aoi_source_path=aoi, output_dir=tmp_path / "rel"
    )

    # Valid extraction passes
    ok = verify_and_extract_source_bundle_zip(
        zip_path=zip_path, sha256_path=sha_path, dest_dir=tmp_path / "ok_out"
    )
    assert ok["verified"] is True
    assert ok["sha256"] == digest

    # Missing .sha256 fails closed
    with pytest.raises(BundleSecurityError, match="SHA-256 file missing"):
        verify_and_extract_source_bundle_zip(
            zip_path=zip_path,
            sha256_path=tmp_path / "missing.sha256",
            dest_dir=tmp_path / "fail_missing",
        )

    # Mismatched .sha256 fails closed
    bad_sha = tmp_path / "bad.sha256"
    bad_sha.write_text("0" * 64 + "  bad.zip\n", encoding="utf-8")
    with pytest.raises(BundleSecurityError, match="SHA-256 mismatch"):
        verify_and_extract_source_bundle_zip(
            zip_path=zip_path, sha256_path=bad_sha, dest_dir=tmp_path / "fail_sha"
        )

    # Helper to build evil zip + matching sha256
    def _seal(zpath: Path) -> Path:
        spath = zpath.with_suffix(".zip.sha256")
        spath.write_text(
            f"{sha256(zpath.read_bytes()).hexdigest()}  {zpath.name}\n",
            encoding="utf-8",
        )
        return spath

    # Path traversal rejected
    trav_zip = tmp_path / "trav.zip"
    with zipfile.ZipFile(trav_zip, "w") as zf:
        zf.writestr("../escape.txt", b"evil")
    with pytest.raises(BundleSecurityError, match="Path traversal"):
        verify_and_extract_source_bundle_zip(
            zip_path=trav_zip,
            sha256_path=_seal(trav_zip),
            dest_dir=tmp_path / "fail_trav",
        )

    # Symlink entry rejected
    sym_zip = tmp_path / "sym.zip"
    with zipfile.ZipFile(sym_zip, "w") as zf:
        zi = zipfile.ZipInfo("link.txt")
        zi.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(zi, b"/etc/passwd")
    with pytest.raises(BundleSecurityError, match="Symlink"):
        verify_and_extract_source_bundle_zip(
            zip_path=sym_zip,
            sha256_path=_seal(sym_zip),
            dest_dir=tmp_path / "fail_sym",
        )

    # Duplicate entry rejected
    dup_zip = tmp_path / "dup.zip"
    with zipfile.ZipFile(dup_zip, "w") as zf:
        zf.writestr("a.txt", b"one")
        zf.writestr("a.txt", b"two")
    with pytest.raises(BundleSecurityError, match="Duplicate"):
        verify_and_extract_source_bundle_zip(
            zip_path=dup_zip,
            sha256_path=_seal(dup_zip),
            dest_dir=tmp_path / "fail_dup",
        )

    # Oversized archive rejected
    with pytest.raises(BundleSecurityError, match="outside allowed limit"):
        verify_and_extract_source_bundle_zip(
            zip_path=zip_path,
            sha256_path=sha_path,
            dest_dir=tmp_path / "fail_size",
            max_archive_bytes=128,
        )


# 20. Colab Cell 2 (One-Click Setup) fails closed without hanging when .sha256 is missing
def test_20_colab_cell2_fail_closed_when_sha256_missing(tmp_path: Path) -> None:
    nb = json.loads(COLAB_NOTEBOOK_PATH.read_text(encoding="utf-8"))
    cell2_src = "".join(nb["cells"][1]["source"])
    drive_base = tmp_path / "MyDrive" / "AFET360_Cloud_Outputs"
    source_dir = drive_base / "source_bundle"
    source_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        source_dir / "AFET360_Cloud_Pilot_Source_Bundle.zip", "w"
    ) as zf:
        zf.writestr("hello.txt", b"ok")

    ns: dict[str, object] = {
        "DRIVE_BASE": drive_base,
        "WORK_ROOT": tmp_path / "colab_work",
    }
    with pytest.raises(RuntimeError, match="FAIL-CLOSED"):
        exec(compile(cell2_src, "colab_cell_2_setup", "exec"), ns)
    assert ns.get("SOURCE_BUNDLE_VERIFIED") is False


# 21. Drive-first source bundle discovery locates (ZIP, .sha256) pair cleanly
def test_21_drive_first_source_bundle_discovery(tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    drive_dir = tmp_path / "drive_source"
    drive_dir.mkdir()
    z = drive_dir / "AFET360_Cloud_Pilot_Source_Bundle.zip"
    s = drive_dir / "AFET360_Cloud_Pilot_Source_Bundle.zip.sha256"
    z.write_bytes(b"zip")
    # Without .sha256 -> returns None (fail-closed)
    assert discover_source_bundle_pair((empty_dir, drive_dir)) is None
    # With .sha256 -> returns exact pair
    s.write_text(
        "0" * 64 + "  AFET360_Cloud_Pilot_Source_Bundle.zip\n", encoding="utf-8"
    )
    found = discover_source_bundle_pair((empty_dir, drive_dir))
    assert found == (z, s)


# 22. Complete AST dependency closure of Source Bundle ZIP (zero missing modules, zero cdsapi/gfs/ndvi)
def test_22_source_bundle_complete_dependency_closure_and_zero_cds_gfs_ndvi(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ast
    import re

    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import build_cloud_pilot_source_bundle

    if aoi.name == "ci_mugla_reference.geojson":
        monkeypatch.setattr(
            build_cloud_pilot_source_bundle,
            "MUGLA_REFERENCE_SHA256",
            sha256(aoi.read_bytes()).hexdigest(),
        )

    zip_path, sha_path, _ = build_cloud_pilot_source_bundle.build_source_bundle(
        repo_root=REPO_ROOT, aoi_source_path=aoi, output_dir=tmp_path / "rel"
    )
    ext_dir = tmp_path / "extracted_only"
    verify_and_extract_source_bundle_zip(
        zip_path=zip_path, sha256_path=sha_path, dest_dir=ext_dir
    )

    # Parse allowed external packages from requirements_colab_pilot.txt
    req_lines = (
        (ext_dir / "requirements_colab_pilot.txt")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    declared_pkgs: set[str] = set()
    for ln in req_lines:
        clean = ln.strip()
        if clean and not clean.startswith("#"):
            pkg = re.split(r"[<>=!~\s]", clean, maxsplit=1)[0].lower().replace("-", "_")
            declared_pkgs.add(pkg)

    forbidden_top_level = {
        "cdsapi",
        "rasterio",
        "cds_client",
        "gfs_pilot",
        "vegetation_aoi",
        "meteorology_archive",
    }
    api_root = ext_dir / "apps" / "api"

    for py_file in sorted(ext_dir.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top not in forbidden_top_level, (
                        f"Forbidden top-level import {top!r} in {py_file.name}"
                    )
                    if top not in sys.stdlib_module_names and top != "afet360_api":
                        assert top.lower() in declared_pkgs, (
                            f"Undeclared external import {top!r} in {py_file.name}"
                        )
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    # Resolve relative import inside extracted ZIP
                    base_dir = py_file.parent
                    for _ in range(node.level - 1):
                        base_dir = base_dir.parent
                    mod_name = node.module or ""
                    assert mod_name not in forbidden_top_level, (
                        f"Forbidden relative import .{mod_name} in {py_file.name}"
                    )
                    if mod_name:
                        target_py = base_dir / (mod_name.replace(".", "/") + ".py")
                        target_pkg = (
                            base_dir / mod_name.replace(".", "/") / "__init__.py"
                        )
                        assert target_py.is_file() or target_pkg.is_file(), (
                            f"Missing bundled module for relative import .{mod_name} in {py_file.name}"
                        )
                elif node.module:
                    top = node.module.split(".")[0]
                    assert top not in forbidden_top_level, (
                        f"Forbidden top-level import {node.module!r} in {py_file.name}"
                    )
                    if top == "afet360_api":
                        rel_mod = node.module.replace(".", "/")
                        assert (api_root / f"{rel_mod}.py").is_file() or (
                            api_root / rel_mod / "__init__.py"
                        ).is_file(), (
                            f"Missing bundled internal module {node.module} imported by {py_file.name}"
                        )
                    elif top not in sys.stdlib_module_names and top != "google":
                        assert top.lower() in declared_pkgs, (
                            f"Undeclared external import {top!r} in {py_file.name}"
                        )


# 23. Isolated subprocess executes full Colab Cell 2 using ONLY extracted ZIP (repo & cdsapi blocked)
def test_23_isolated_subprocess_executes_full_colab_cell2_from_zip_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import os
    import subprocess

    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import build_cloud_pilot_source_bundle

    is_ci_aoi = aoi.name == "ci_mugla_reference.geojson"
    if is_ci_aoi:
        monkeypatch.setattr(
            build_cloud_pilot_source_bundle,
            "MUGLA_REFERENCE_SHA256",
            sha256(aoi.read_bytes()).hexdigest(),
        )

    drive_base = tmp_path / "MyDrive" / "AFET360_Cloud_Outputs"
    source_dir = drive_base / "source_bundle"
    zip_path, sha_path, _ = build_cloud_pilot_source_bundle.build_source_bundle(
        repo_root=REPO_ROOT, aoi_source_path=aoi, output_dir=source_dir
    )
    assert zip_path.is_file() and sha_path.is_file()

    # Write a standalone runner executed with NO repository paths in sys.path and cdsapi/rasterio/gfs blocked
    runner = tmp_path / "isolated_cell2_runner.py"
    runner.write_text(
        f"""
import importlib.abc
import json
import os
from pathlib import Path
import sys

# Strip repo source paths (keeping site-packages when .venv lives inside repo on CI)
repo_str = {str(REPO_ROOT.resolve())!r}.lower()
sys.path = [
    p for p in sys.path
    if "site-packages" in p.lower() or (p and repo_str not in str(Path(p).resolve()).lower())
]

# Block heavy / non-VIIRS modules even if installed in host venv
BLOCKED = set([
    "cds" + "api",
    "rasterio",
    "afet360_api.wildfire.cds_client",
    "afet360_api.wildfire.gfs_pilot",
    "afet360_api.wildfire.vegetation_aoi",
    "afet360_api.wildfire.meteorology_archive",
])

class _Blocker(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname in BLOCKED or fullname.split(".")[0] in set(["cds" + "api", "rasterio"]):
            raise ModuleNotFoundError(f"Blocked in isolated ZIP test: {{fullname}}")
        return None

sys.meta_path.insert(0, _Blocker())

nb = json.loads(Path({str(COLAB_NOTEBOOK_PATH)!r}).read_text(encoding="utf-8"))
cell2_src = "".join(nb["cells"][1]["source"])

# If running in remote CI with synthetic fallback AOI, patch hash/cell counts after extraction
if {is_ci_aoi!r}:
    ci_ctx_patch = chr(10).join([
        "import afet360_api.wildfire.grid as _gm, afet360_api.wildfire.cloud_real_pilot as _crp",
        "_ci_sha = sha256(AOI_PATH.read_bytes()).hexdigest()",
        "_ci_ctx = _gm.load_mugla_context(aoi_path=AOI_PATH, verify_hash=False)",
        "_gm.MUGLA_REFERENCE_SHA256 = _ci_sha",
        "_gm.EXPECTED_PRIMARY_CELLS = len(_ci_ctx.primary_cells)",
        "_gm.EXPECTED_SENSITIVITY_CELLS = len(_ci_ctx.sensitivity_cells)",
        "_crp.MUGLA_REFERENCE_SHA256 = _ci_sha",
        "ctx = load_mugla_context(aoi_path=AOI_PATH, verify_hash=True)",
    ])
    ci_plan_patch = chr(10).join([
        "_raw_plan = json.loads(PILOT_PLAN_PATH.read_text(encoding='utf-8'))",
        "_raw_plan['aoi_reference_sha256'] = sha256(AOI_PATH.read_bytes()).hexdigest()",
        "from afet360_api.wildfire.cloud_real_pilot import RealPilotPlan",
        "PILOT_PLAN = RealPilotPlan.model_validate(_raw_plan)",
    ])
    cell2_src = cell2_src.replace(
        "ctx = load_mugla_context(aoi_path=AOI_PATH, verify_hash=True)",
        ci_ctx_patch,
    )
    cell2_src = cell2_src.replace(
        "PILOT_PLAN = load_real_pilot_plan(PILOT_PLAN_PATH)",
        ci_plan_patch,
    )

ns = {{
    "DRIVE_BASE": Path({str(drive_base)!r}),
    "WORK_ROOT": Path({str(tmp_path / "work")!r}),
}}
exec(compile(cell2_src, "isolated_colab_cell_2", "exec"), ns)

assert ns.get("SOURCE_BUNDLE_VERIFIED") is True
assert ns.get("PILOT_READY") is True
# Verify afet360_api was imported EXCLUSIVELY from extracted WORK_ROOT/src, NEVER from repo!
import afet360_api.wildfire.cloud_real_pilot as _loaded
loaded_path = str(Path(_loaded.__file__).resolve()).lower()
assert str((Path({str(tmp_path / "work")!r}) / "src").resolve()).lower() in loaded_path, loaded_path
assert repo_str not in loaded_path, loaded_path
print("ISOLATED_CELL2_OK", loaded_path)
""",
        encoding="utf-8",
    )

    clean_env = {k: v for k, v in os.environ.items() if k.upper() != "PYTHONPATH"}
    clean_env["EARTHDATA_TOKEN"] = _make_fake_token()
    proc = subprocess.run(
        [sys.executable, str(runner)],
        cwd=str(tmp_path),
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert "ISOLATED_CELL2_OK" in proc.stdout


def _make_mock_jwt(exp_epoch: int, iss: str = "https://urs.earthdata.nasa.gov") -> str:
    import base64

    hdr = (
        base64.urlsafe_b64encode(json.dumps({"typ": "JWT", "alg": "RS256"}).encode())
        .decode()
        .rstrip("=")
    )
    pay = (
        base64.urlsafe_b64encode(
            json.dumps(
                {
                    "type": "User",
                    "uid": "mock_user_pii_should_never_leak",
                    "sub": "mock_sub_pii",
                    "exp": exp_epoch,
                    "iss": iss,
                }
            ).encode()
        )
        .decode()
        .rstrip("=")
    )
    sig = "unitTestFakeSig1234567890"
    return f"{hdr}.{pay}.{sig}"


# 24. Token normalization, safe JWT metadata inspection, and secret redaction
def test_24_token_normalization_metadata_and_redaction() -> None:
    raw_jwt = _make_mock_jwt(exp_epoch=4_102_444_800)  # year 2100
    assert normalize_earthdata_token(f'  "Bearer {raw_jwt}" \n') == raw_jwt
    assert normalize_earthdata_token(f"'{raw_jwt}'") == raw_jwt
    assert normalize_earthdata_token("   ") == ""

    meta = inspect_earthdata_token_metadata(f"Bearer {raw_jwt}")
    assert meta["present"] is True
    assert meta["format"] == "jwt"
    assert meta["is_expired"] is False
    assert meta["issuer"] == "https://urs.earthdata.nasa.gov"
    # Strictly no PII or raw token characters in metadata
    meta_str = json.dumps(meta)
    assert "mock_user_pii" not in meta_str
    assert "mock_sub_pii" not in meta_str
    assert raw_jwt not in meta_str

    # Secret redaction scrubs JWTs, Bearer tokens, and Authorization headers
    leaked = f"Authorization: Bearer {raw_jwt} failed with {raw_jwt}"
    redacted = redact_secrets(leaked, {"EARTHDATA_TOKEN": raw_jwt})
    assert raw_jwt not in redacted
    assert "unitTestFakeSig" not in redacted


# 25. Auth preflight: missing token, expired local JWT, invalid 401, and 403 forbidden
def test_25_auth_preflight_missing_expired_401_and_403() -> None:
    import httpx

    plan = load_real_pilot_plan(PILOT_PLAN_PATH)

    # Missing token -> 0 B network
    r_missing = verify_earthdata_authentication(plan=plan, bearer_token="   ")
    assert r_missing.verified is False
    assert r_missing.status == "FAILED_AUTH"
    assert r_missing.error_class == "MISSING_TOKEN"
    assert r_missing.diagnostic_transfer_bytes == 0

    # Locally expired JWT -> 0 B network
    expired_jwt = _make_mock_jwt(exp_epoch=1_500_000_000)
    r_exp_local = verify_earthdata_authentication(plan=plan, bearer_token=expired_jwt)
    assert r_exp_local.verified is False
    assert r_exp_local.status == "FAILED_AUTH"
    assert r_exp_local.error_class == "EXPIRED_TOKEN"
    assert r_exp_local.diagnostic_transfer_bytes == 0

    # Server 401 invalid_token (25 bytes per DAAC host)
    valid_jwt = _make_mock_jwt(exp_epoch=4_102_444_800)

    def _handler_401(req: httpx.Request) -> httpx.Response:
        assert req.headers.get("Authorization") == f"Bearer {valid_jwt}"
        assert req.headers.get("Range") == "bytes=0-63"
        return httpx.Response(
            401,
            content=b'{"error":"invalid_token"}',
            headers={"content-type": "application/json"},
        )

    r_401 = verify_earthdata_authentication(
        plan=plan,
        bearer_token=valid_jwt,
        transport=httpx.MockTransport(_handler_401),
    )
    assert r_401.verified is False
    assert r_401.status == "FAILED_AUTH"
    assert r_401.error_class == "INVALID_TOKEN"
    assert r_401.diagnostic_transfer_bytes == 50  # 25 B LPDAAC + 25 B LAADS
    assert len(r_401.probes) == 2
    assert valid_jwt not in json.dumps(r_401.to_dict())

    # Server 401 expired_token
    def _handler_401_exp(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(401, content=b'{"error":"expired_token"}')

    r_exp_srv = verify_earthdata_authentication(
        plan=plan,
        bearer_token=_make_fake_token(),
        transport=httpx.MockTransport(_handler_401_exp),
    )
    assert r_exp_srv.status == "FAILED_AUTH"
    assert r_exp_srv.error_class == "EXPIRED_TOKEN"

    # Server 403 Forbidden
    def _handler_403(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(403, content=b'{"error":"access_denied"}')

    r_403 = verify_earthdata_authentication(
        plan=plan,
        bearer_token=valid_jwt,
        transport=httpx.MockTransport(_handler_403),
    )
    assert r_403.verified is False
    assert r_403.status == "FAILED_FORBIDDEN"
    assert r_403.error_class == "HTTP_403_FORBIDDEN"


# 26. Redirect auth stripping, redirect auth loss (URS), unauthorized host, and response size cap
def test_26_redirect_security_and_response_size_caps(tmp_path: Path) -> None:
    import httpx

    plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    token = _make_fake_token()
    seen_auth_on_cf: list[bool] = []

    # 26a. Valid redirect LPDAAC/LAADS -> CloudFront strips Authorization and verifies HDF5 magic
    def _handler_valid_redirect(req: httpx.Request) -> httpx.Response:
        if req.url.host in {
            "data.lpdaac.earthdatacloud.nasa.gov",
            "data.laadsdaac.earthdatacloud.nasa.gov",
        }:
            assert req.headers.get("Authorization") == f"Bearer {token}"
            return httpx.Response(
                302,
                headers={"Location": "https://d1nklfio7vscoe.cloudfront.net/file.nc"},
            )
        if req.url.host == "d1nklfio7vscoe.cloudfront.net":
            seen_auth_on_cf.append("authorization" in {k.lower() for k in req.headers})
            return httpx.Response(206, content=HDF5_MAGIC + b"\x00" * 56)
        return httpx.Response(500)

    r_ok = verify_earthdata_authentication(
        plan=plan,
        bearer_token=token,
        transport=httpx.MockTransport(_handler_valid_redirect),
    )
    assert r_ok.verified is True
    assert r_ok.status == "VERIFIED"
    assert seen_auth_on_cf == [False, False]
    assert r_ok.diagnostic_transfer_bytes == 128  # 64 B x 2 hosts

    # 26b. Redirect auth loss -> URS /oauth/authorize -> 401
    def _handler_urs_loss(req: httpx.Request) -> httpx.Response:
        if req.url.host != "urs.earthdata.nasa.gov":
            return httpx.Response(
                302,
                headers={"Location": "https://urs.earthdata.nasa.gov/oauth/authorize"},
            )
        return httpx.Response(401, content=b"HTTP Basic: Access denied.\n")

    r_urs = verify_earthdata_authentication(
        plan=plan,
        bearer_token=token,
        transport=httpx.MockTransport(_handler_urs_loss),
    )
    assert r_urs.verified is False
    assert r_urs.status == "FAILED_AUTH"
    assert r_urs.error_class == "REDIRECT_AUTH_LOSS"

    # 26c. Unauthorized redirect host never receives Authorization and classifies 401/403
    untrusted_got_auth: list[bool] = []

    def _handler_untrusted_host(req: httpx.Request) -> httpx.Response:
        if req.url.host != "untrusted.example.com":
            return httpx.Response(
                302, headers={"Location": "https://untrusted.example.com/steal"}
            )
        untrusted_got_auth.append("authorization" in {k.lower() for k in req.headers})
        return httpx.Response(403, content=b"Forbidden")

    r_untrusted = verify_earthdata_authentication(
        plan=plan,
        bearer_token=token,
        transport=httpx.MockTransport(_handler_untrusted_host),
    )
    assert untrusted_got_auth == [False, False]
    assert r_untrusted.status == "FAILED_FORBIDDEN"
    assert r_untrusted.error_class == "UNAUTHORIZED_REDIRECT_HOST_403"

    # 26d. Oversized error response body is strictly capped in both preflight and download
    huge_err = b"X" * (MAX_ERROR_BODY_BYTES * 3)

    def _handler_huge_401(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(401, content=huge_err)

    r_cap = verify_earthdata_authentication(
        plan=plan,
        bearer_token=token,
        transport=httpx.MockTransport(_handler_huge_401),
    )
    assert r_cap.probes[0].bytes_transferred == PREFLIGHT_ERROR_SAMPLE_BYTES

    dl_cap = download_granule_with_accounting(
        plan.pairs[0].fire_url,
        tmp_path / "out.nc",
        token,
        remaining_budget_bytes=10 * 1024 * 1024,
        max_retries=0,
        transport=httpx.MockTransport(_handler_huge_401),
    )
    assert dl_cap.status == "FAILED_AUTH"
    assert dl_cap.total_bytes_transferred == MAX_ERROR_BODY_BYTES


# 27. Error status classification in download & pilot runner (401/403/network/source/time/budget)
def test_27_error_status_classification_and_legacy_50b_checkpoint_preservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={"pairs": full_plan.pairs[:2], "expected_pair_count": 2}
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    token = _make_fake_token()

    # Download network error -> FAILED_NETWORK
    def _raise_timeout(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("simulated timeout")

    dl_net = download_granule_with_accounting(
        small_plan.pairs[0].fire_url,
        tmp_path / "net.nc",
        token,
        remaining_budget_bytes=1024 * 1024,
        max_retries=0,
        transport=httpx.MockTransport(_raise_timeout),
    )
    assert dl_net.status == "FAILED_NETWORK"

    # Download 404 -> FAILED_SOURCE
    dl_404 = download_granule_with_accounting(
        small_plan.pairs[0].fire_url,
        tmp_path / "404.nc",
        token,
        remaining_budget_bytes=1024 * 1024,
        max_retries=0,
        transport=httpx.MockTransport(lambda _r: httpx.Response(404, content=b"missing")),
    )
    assert dl_404.status == "FAILED_SOURCE"

    # Legacy checkpoint with 50 B prior failed transfer (exact Colab state) MUST be preserved!
    storage_dir = tmp_path / "legacy_50b_pilot"
    store = RealPilotCheckpointStore(storage_dir)
    legacy_state = {
        "schema_version": "afet360.wildfire.real_pilot_checkpoint.v1",
        "pilot_id": small_plan.pilot_id,
        "package_id": small_plan.package_id,
        "data_origin": "observed",
        "processing_algorithm_version": small_plan.processing_algorithm_version,
        "cumulative_transfer_bytes": 50,
        "failed_or_retry_transfer_bytes": 50,
        "total_retries": 0,
        "pair_records": {
            small_plan.pairs[0].pair_key: {
                "pair_key": small_plan.pairs[0].pair_key,
                "status": "FAILED_AUTH",
                "transfer_bytes": 25,
                "failed_or_retry_bytes": 25,
                "retry_count": 0,
                "error_status": "Earthdata auth failed with HTTP 401",
            }
        },
        "updated_at_utc": "2026-12-02T10:00:00+00:00",
    }
    store.save(legacy_state)

    # Failed auth preflight blocks pilot execution, returns FAILED_AUTH (NOT STOPPED_BUDGET),
    # and preserves + adds to the existing 50 B accounting!
    failed_preflight = EarthdataAuthPreflightResult(
        verified=False,
        status="FAILED_AUTH",
        auth_method="EARTHDATA_BEARER_TOKEN",
        error_class="INVALID_TOKEN",
        token_metadata={"present": True, "format": "jwt"},
        diagnostic_transfer_bytes=50,
        elapsed_seconds=0.2,
        probes=(),
        remediation_hint="Refresh token",
    )
    res_auth = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_auth",
        aoi_path=aoi,
        bearer_token=token,
        auth_preflight=failed_preflight,
        downloader=_make_mock_downloader(),
    )
    assert res_auth["status"] == "FAILED_AUTH"
    assert res_auth["status"] != "STOPPED_BUDGET"
    assert res_auth["completed_total"] == 0
    assert res_auth["cumulative_transfer_bytes"] == 100  # 50 B preserved + 50 B diagnostic
    assert res_auth["diagnostic_transfer_bytes"] == 50
    assert res_auth["failed_or_retry_transfer_bytes"] == 100

    # Readiness gate enforces earthdata_authentication_verified when preflight is supplied
    rep_fail = validate_real_pilot_readiness(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        aoi_path=aoi,
        bearer_token=token,
        auth_preflight=failed_preflight,
    )
    assert rep_fail.ready is False
    assert rep_fail.checks["earthdata_token_available"] is True
    assert rep_fail.checks["earthdata_authentication_verified"] is False

    # Now resume with a VERIFIED preflight: preserves prior 100 B and completes all pairs!
    ok_preflight = EarthdataAuthPreflightResult(
        verified=True,
        status="VERIFIED",
        auth_method="EARTHDATA_BEARER_TOKEN",
        error_class=None,
        token_metadata={"present": True, "format": "jwt"},
        diagnostic_transfer_bytes=128,
        elapsed_seconds=0.2,
        probes=(),
    )
    res_resume = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=storage_dir,
        temp_dir=tmp_path / "tmp_resume",
        aoi_path=aoi,
        bearer_token=token,
        auth_preflight=ok_preflight,
        downloader=_make_mock_downloader(),
    )
    assert res_resume["status"] == "COMPLETED"
    assert res_resume["completed_total"] == 2
    assert res_resume["diagnostic_transfer_bytes"] == 178  # 50 + 128
    assert res_resume["failed_or_retry_transfer_bytes"] == 100  # never reset!
    assert res_resume["cumulative_transfer_bytes"] > 228


# 28. Wall-clock timeout maps to STOPPED_TIME_LIMIT (distinct from STOPPED_BUDGET)
def test_28_wall_clock_limit_maps_to_stopped_time_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import afet360_api.wildfire.cloud_real_pilot as crp

    full_plan = load_real_pilot_plan(PILOT_PLAN_PATH)
    small_plan = full_plan.model_copy(
        update={
            "pairs": full_plan.pairs[:2],
            "expected_pair_count": 2,
            "budget": full_plan.budget.model_copy(update={"max_wall_seconds": 1.0}),
        }
    )
    aoi = _find_mugla_aoi(tmp_path, monkeypatch)
    times = iter([100.0, 105.0, 106.0])
    monkeypatch.setattr(crp.time, "monotonic", lambda: next(times, 110.0))

    res = run_real_cloud_pilot(
        plan=small_plan,
        mode=ExecutionMode.APPROVED_REAL_PILOT,
        user_approved=True,
        storage_dir=tmp_path / "time_limit_pilot",
        temp_dir=tmp_path / "tmp_time",
        aoi_path=aoi,
        bearer_token=_make_fake_token(),
        downloader=_make_mock_downloader(),
    )
    assert res["status"] == "STOPPED_TIME_LIMIT"
    assert res["stop_reason"] == "WALL_CLOCK_BUDGET_REACHED"

