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
