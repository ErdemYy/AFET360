"""Integration tests for MODEL-03D-ACQ-01 independent EWDS GloFAS v5 acquisition engine."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.ewds_glofas_acquisition import (  # noqa: E402
    EWDS_SMOKE_CAP_BYTES,
    EWDS_TOTAL_CAP_BYTES,
    EwdsGlofasAcquisitionRunner,
    load_ewds_credentials,
)


def test_load_ewds_credentials_strictly_rejects_non_ewds_url(tmp_path: Path) -> None:
    bad_rc = tmp_path / ".ewdsapirc"
    bad_rc.write_text("url: https://cds.climate.copernicus.eu/api\nkey: dummy\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Refusing non-EWDS URL"):
        load_ewds_credentials(bad_rc)

    good_rc = tmp_path / ".ewdsapirc_ok"
    good_rc.write_text("url: https://ewds.climate.copernicus.eu/api\nkey: test-key-123\n", encoding="utf-8")
    creds = load_ewds_credentials(good_rc)
    assert creds.url == "https://ewds.climate.copernicus.eu/api"
    assert creds.key == "test-key-123"


def test_ewds_checkpoint_lease_stop_and_budget_constants(tmp_path: Path) -> None:
    assert EWDS_SMOKE_CAP_BYTES == 10 * 1024 * 1024
    assert EWDS_TOTAL_CAP_BYTES == 300 * 1024 * 1024

    runner = EwdsGlofasAcquisitionRunner(work_dir=tmp_path)
    summary = runner.status_summary()
    assert summary["system_version"] == "version_5_0"
    # 1 smoke + 46 yearly packets (1980-2025) = 47 packets
    assert summary["counts_by_status"]["NOT_SUBMITTED"] == 47
    assert summary["transfer_budget"]["total_cap_bytes"] == EWDS_TOTAL_CAP_BYTES
    assert summary["transfer_budget"]["total_used_bytes"] == 0
    assert summary["lease_active"] is False

    runner.acquire_lease()
    assert runner.lease_path.is_file()
    runner.release_lease()
    assert not runner.lease_path.is_file()

    stop_fp = runner.request_stop()
    assert stop_fp.is_file()
    assert runner.status_summary()["stop_flag_present"] is True


def test_ewds_single_active_request_guard(tmp_path: Path) -> None:
    good_rc = tmp_path / ".ewdsapirc"
    good_rc.write_text("url: https://ewds.climate.copernicus.eu/api\nkey: test-key-123\n", encoding="utf-8")
    runner = EwdsGlofasAcquisitionRunner(work_dir=tmp_path, rc_path=good_rc)
    ckpt = runner.load_checkpoint()
    ckpt["packets"]["smoke_2024_07"]["request_id"] = "job-active-1"
    ckpt["packets"]["smoke_2024_07"]["status"] = "QUEUED"
    runner.save_checkpoint(ckpt)

    with pytest.raises(RuntimeError, match="Single-active-request guard"):
        runner.run_packet("glofas_v5_tr_dis24_1980")


def test_ewds_budget_upgrade_preserves_cumulative_transfer_and_audit_log(tmp_path: Path) -> None:
    from afet360_training.ewds_glofas_acquisition import (
        EWDS_NATIONAL_CAP_BYTES,
        GLOFAS_V5_EXPECTED_TOTAL_DAYS,
    )

    assert GLOFAS_V5_EXPECTED_TOTAL_DAYS == 16802
    runner = EwdsGlofasAcquisitionRunner(work_dir=tmp_path)
    ckpt = runner.load_checkpoint()
    ckpt["smoke_transfer_bytes"] = 2123014
    ckpt["total_transfer_bytes"] = 2123014
    runner.save_checkpoint(ckpt)

    upgraded = runner.upgrade_budget_cap(
        EWDS_NATIONAL_CAP_BYTES, approved_by="USER_OPTION_A_MODEL_03D_ACQ02"
    )
    assert upgraded["total_cap_bytes"] == EWDS_NATIONAL_CAP_BYTES
    assert upgraded["total_transfer_bytes"] == 2123014
    assert upgraded["smoke_transfer_bytes"] == 2123014
    assert len(upgraded["budget_audit_log"]) == 1
    assert upgraded["budget_audit_log"][0]["previous_cap_bytes"] == EWDS_TOTAL_CAP_BYTES
    assert upgraded["budget_audit_log"][0]["preserved_total_transfer_bytes"] == 2123014

    summary = runner.status_summary()
    assert summary["archive_status"] == "INCOMPLETE"
    assert summary["yearly_packets_verified"] == 0
    assert summary["yearly_packets_expected"] == 46
    assert summary["transfer_budget"]["total_cap_gib"] == 1.2
    assert summary["transfer_budget"]["budget_audit_entries"] == 1


def test_ewds_single_worker_lease_conflict_and_duplicate_download_guard(tmp_path: Path) -> None:
    import json
    import time

    good_rc = tmp_path / ".ewdsapirc"
    good_rc.write_text("url: https://ewds.climate.copernicus.eu/api\nkey: test-key-123\n", encoding="utf-8")
    runner = EwdsGlofasAcquisitionRunner(work_dir=tmp_path, rc_path=good_rc)

    # Simulate another active worker PID holding the lease
    runner.lease_path.write_text(
        json.dumps({"pid": 999999, "heartbeat_epoch": time.time()}),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="Another EWDS worker holds active lease"):
        runner.acquire_lease()
    runner.release_lease()

    # Duplicate download guard: already VERIFIED_COMPLETE packet returns immediately without HTTP calls
    fake_zip = runner.data_dir / "smoke_2024_07.zip"
    fake_zip.write_bytes(b"already-downloaded")
    ckpt = runner.load_checkpoint()
    ckpt["packets"]["smoke_2024_07"]["status"] = "VERIFIED_COMPLETE"
    ckpt["packets"]["smoke_2024_07"]["local_file"] = str(fake_zip)
    runner.save_checkpoint(ckpt)
    res = runner.run_packet("smoke_2024_07")
    assert res["status"] == "VERIFIED_COMPLETE"


def test_ewds_verify_archive_and_invalid_zip_rejection(tmp_path: Path) -> None:
    import zipfile

    from afet360_training.ewds_glofas_acquisition import inspect_glofas_netcdf_qa

    runner = EwdsGlofasAcquisitionRunner(work_dir=tmp_path)
    ver = runner.verify_archive()
    assert ver["archive_status"] == "INCOMPLETE"
    assert ver["yearly_packets_verified_on_disk"] == 0
    assert ver["expected_total_days"] == 16802

    # Invalid ZIP without any .nc file must fail closed
    bad_zip = tmp_path / "empty.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("readme.txt", "no netcdf here")
    try:
        import xarray  # noqa: F401
    except ImportError:
        pytest.skip("xarray not installed in minimal CI venv")
    with pytest.raises(ValueError, match="No .nc file inside downloaded ZIP"):
        inspect_glofas_netcdf_qa(bad_zip, expected_days=365)
