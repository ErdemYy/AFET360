"""Targeted regression tests for MODEL-03E-ACQ-01 multi-region landslide acquisition."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.landslide_multi_region_acquisition import (  # noqa: E402
    PILOT_TRANSFER_CAP_BYTES,
    TOTAL_TRANSFER_CAP_BYTES,
    LandslideRecordClass,
    LandslideTransferLedger,
    safe_extract_zip,
)


def test_transfer_ledger_enforces_pilot_and_total_caps() -> None:
    ledger = LandslideTransferLedger()
    assert ledger.pilot_cap_bytes == 5 * 1024 * 1024
    assert ledger.total_cap_bytes == 60 * 1024 * 1024

    # Pilot cap violation (> 5 MiB)
    with pytest.raises(RuntimeError, match="Pilot 5 MiB transfer cap exceeded"):
        ledger.assert_can_spend(PILOT_TRANSFER_CAP_BYTES + 1, is_pilot=True)

    # Valid pilot record
    ledger.record(
        source_id="pilot_pkg",
        doi="10.5281/zenodo.25707955",
        filename="pilot.zip",
        url="https://example.org/pilot.zip",
        license_id="cc-by-4.0",
        size_bytes=73_495,
        sha256="a" * 64,
        md5_verified=True,
        is_pilot=True,
        local_path="pilot.zip",
    )

    # Total cap violation (> 60 MiB)
    with pytest.raises(RuntimeError, match="Total 60 MiB transfer cap exceeded"):
        ledger.assert_can_spend(TOTAL_TRANSFER_CAP_BYTES, is_pilot=False)

    summary = ledger.to_dict()
    assert summary["pilot_bytes_used"] == 73_495
    assert summary["total_bytes_used"] == 73_495
    assert summary["viirs_dem_gfs_soilgrids_sentinel_bytes"] == 0


def test_transfer_ledger_blocks_unlicensed_or_restricted_sources() -> None:
    ledger = LandslideTransferLedger()
    for bad_license in ("", "none", "proprietary", "restricted-mta", "all-rights-reserved"):
        with pytest.raises(PermissionError, match="Disallowed or missing license"):
            ledger.record(
                source_id="bad_src",
                doi="10.5281/zenodo.18532071",
                filename="x.zip",
                url="https://example.org/x.zip",
                license_id=bad_license,
                size_bytes=1024,
                sha256="b" * 64,
                md5_verified=True,
                is_pilot=False,
                local_path="x.zip",
            )


def test_safe_extract_zip_blocks_zipslip_and_extracts_valid_files(tmp_path: Path) -> None:
    good_zip = tmp_path / "good.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("nested/hello.txt", "ok")

    out_good = tmp_path / "out_good"
    extracted = safe_extract_zip(good_zip, out_good)
    assert len(extracted) == 1
    assert extracted[0].read_text(encoding="utf-8") == "ok"

    evil_zip = tmp_path / "evil.zip"
    with zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../escape.txt", "pwned")

    with pytest.raises(RuntimeError, match="Unsafe ZipSlip entry blocked"):
        safe_extract_zip(evil_zip, tmp_path / "out_evil")


def test_landslide_record_classes_strictly_separated() -> None:
    classes = {c.value for c in LandslideRecordClass}
    assert "VERIFIED_LANDSLIDE_POLYGON" in classes
    assert "SUBBASIN_ANNUAL_AGGREGATED_RECORD" in classes
    assert "LANDSLIDE_POINT" in classes
    assert "APPROXIMATE_REPORT_LOCATION" in classes
    assert "OUTSIDE_OBSERVATION_COVERAGE" in classes
    assert "VERIFIED_NEGATIVE" in classes
    assert "UNLABELED" in classes
    assert len(classes) == 7
