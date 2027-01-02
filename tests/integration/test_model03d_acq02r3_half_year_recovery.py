"""Targeted regression tests for MODEL-03D-ACQ-02R3 GloFAS 2005 Half-Year Recovery."""

from __future__ import annotations

import importlib
import importlib.util
import sys
import zipfile
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training import ewds_glofas_acquisition as ewds_mod  # noqa: E402
from afet360_training.ewds_glofas_acquisition import (  # noqa: E402
    EWDS_NATIONAL_CAP_BYTES,
    EwdsAssetDownloadError,
    EwdsGlofasAcquisitionRunner,
    merge_glofas_half_year_zips,
)

HAS_XARRAY_H5 = (
    importlib.util.find_spec("xarray") is not None
    and importlib.util.find_spec("h5netcdf") is not None
)


def _setup_runner_with_25_verified_and_blocked_2005(tmp_path: Path) -> EwdsGlofasAcquisitionRunner:
    rc_path = tmp_path / ".ewdsapirc_fixture"
    rc_path.write_text(
        "url: https://ewds.climate.copernicus.eu/api\nkey: test-secret-never-log\n",
        encoding="utf-8",
    )
    runner = EwdsGlofasAcquisitionRunner(
        work_dir=tmp_path / "glofas_v5",
        rc_path=rc_path,
        total_cap_bytes=EWDS_NATIONAL_CAP_BYTES,
    )
    ckpt = runner.load_checkpoint()
    for y in range(1980, 2005):
        pid = f"glofas_v5_tr_dis24_{y}"
        fp = runner.data_dir / f"{pid}.zip"
        fp.write_bytes(b"PK\x03\x04verified")
        ckpt["packets"][pid]["status"] = "VERIFIED_COMPLETE"
        ckpt["packets"][pid]["request_id"] = f"job-{y}"
        ckpt["packets"][pid]["local_file"] = str(fp)
        ckpt["packets"][pid]["qa_passed"] = True

    p2005 = ckpt["packets"]["glofas_v5_tr_dis24_2005"]
    p2005["request_id"] = "c5c7defa-1197-41f7-bb74-b7bc22c23d4b"
    p2005["status"] = "SUCCESSFUL"
    p2005["last_error_code"] = "PERSISTENT_ASSET_403"
    p2005["last_error_http_status"] = 403
    p2005["requires_new_request_approval"] = True
    p2005["superseded_request_ids"] = [{"previous_request_id": "558df7d5-e612-4ec3-b55e-18933d248d7b"}]
    ckpt["total_transfer_bytes"] = 665_985_404
    runner.save_checkpoint(ckpt)
    return runner


def test_half_year_registration_sequential_h1_then_h2_resume_and_audit_preservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = _setup_runner_with_25_verified_and_blocked_2005(tmp_path)

    reg = runner.register_half_year_recovery_packets(year=2005, approved_by="USER_OPTION_A_R3")
    assert reg["h1_expected_days"] == 181
    assert reg["h2_expected_days"] == 184

    ckpt = runner.load_checkpoint()
    p2005 = ckpt["packets"]["glofas_v5_tr_dis24_2005"]
    assert p2005["status"] == "HALF_YEAR_RECOVERY_IN_PROGRESS"
    # Both prior failed yearly request IDs preserved in immutable audit history
    ids = [e["previous_request_id"] for e in p2005["superseded_request_ids"]]
    assert "558df7d5-e612-4ec3-b55e-18933d248d7b" in ids
    assert "c5c7defa-1197-41f7-bb74-b7bc22c23d4b" in ids

    # Single active request guard: if H1 is RUNNING, H2 cannot be submitted
    ckpt["packets"]["glofas_v5_tr_dis24_2005_h1"]["request_id"] = "job-h1-running"
    ckpt["packets"]["glofas_v5_tr_dis24_2005_h1"]["status"] = "RUNNING"
    runner.save_checkpoint(ckpt)
    with pytest.raises(RuntimeError, match="Single-active-request guard"):
        runner.run_packet("glofas_v5_tr_dis24_2005_h2")

    # Complete H1 via HTTP fixture (and verify H2 stays NOT_SUBMITTED until resumed)
    def _fake_qa(
        downloaded_path: Path, *, expected_days: int, glofas_v4_npz_path: Path | None = None
    ) -> dict[str, Any]:
        _ = (downloaded_path, glofas_v4_npz_path)
        return {"qa_passed": True, "uncompressed_bytes": 2048, "days_actual": expected_days}

    monkeypatch.setattr(ewds_mod, "inspect_glofas_netcdf_qa", _fake_qa)
    dummy_zip = tmp_path / "dummy.zip"
    with zipfile.ZipFile(dummy_zip, "w") as zf:
        zf.writestr("data.nc", b"DUMMY")
    zbytes = dummy_zip.read_bytes()

    def h1_handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if u.endswith("/retrieve/v1/jobs/job-h1-running"):
            return httpx.Response(200, json={"status": "successful"})
        if u.endswith("/results"):
            return httpx.Response(200, json={"asset": {"value": {"href": "https://obj.test/h1.zip"}}})
        return httpx.Response(200, content=zbytes, headers={"content-length": str(len(zbytes))})

    res_h1 = runner.run_packet(
        "glofas_v5_tr_dis24_2005_h1",
        http_transport=httpx.MockTransport(h1_handler),
    )
    assert res_h1["status"] == "VERIFIED_COMPLETE"
    assert res_h1["qa_summary"]["days_actual"] == 181

    # Duplicate download guard on completed H1: zero HTTP calls
    def forbid_http(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Unexpected HTTP call: {request.url}")

    assert runner.run_packet("glofas_v5_tr_dis24_2005_h1", http_transport=httpx.MockTransport(forbid_http))["status"] == "VERIFIED_COMPLETE"
    # Existing 25 packets untouched
    assert runner.run_packet("glofas_v5_tr_dis24_1980", http_transport=httpx.MockTransport(forbid_http))["status"] == "VERIFIED_COMPLETE"

    # Resume on H2 hitting persistent 403 -> fail-closed
    def h2_403_handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if u.endswith("/execution"):
            return httpx.Response(201, json={"jobID": "job-h2-403"})
        if u.endswith("/retrieve/v1/jobs/job-h2-403"):
            return httpx.Response(200, json={"status": "successful"})
        if u.endswith("/results"):
            return httpx.Response(200, json={"asset": {"value": {"href": "https://obj.test/h2.zip"}}})
        return httpx.Response(403, text="AccessDenied")

    with pytest.raises(EwdsAssetDownloadError) as exc_h2:
        runner.run_packet(
            "glofas_v5_tr_dis24_2005_h2",
            max_asset_attempts=2,
            asset_retry_base_seconds=0.0,
            http_transport=httpx.MockTransport(h2_403_handler),
        )
    assert exc_h2.value.reason_code == "PERSISTENT_ASSET_403"


def _write_synthetic_glofas_zip(
    path: Path,
    dates: np.ndarray,
    *,
    lats: np.ndarray | None = None,
    lons: np.ndarray | None = None,
    centre: str = "ecmf",
) -> None:
    xr: Any = importlib.import_module("xarray")

    lat_arr = lats if lats is not None else np.array([34.025, 34.075], dtype=np.float64)
    lon_arr = lons if lons is not None else np.array([23.025, 23.075], dtype=np.float64)
    data = np.ones((len(dates), len(lat_arr), len(lon_arr)), dtype=np.float32) * 12.5
    ds = xr.Dataset(
        {"avg_dis": (("valid_time", "latitude", "longitude"), data, {"units": "m**3 s**-1"})},
        coords={"valid_time": dates, "latitude": lat_arr, "longitude": lon_arr},
        attrs={"GRIB_centre": centre},
    )
    nc_tmp = path.with_suffix(".nc")
    ds.to_netcdf(nc_tmp, engine="h5netcdf")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(nc_tmp, arcname="data.nc")
    nc_tmp.unlink()


@pytest.mark.skipif(not HAS_XARRAY_H5, reason="xarray/h5netcdf not installed in minimal CI venv")
def test_merge_glofas_half_year_zips_181_plus_184_and_rejects_defects(tmp_path: Path) -> None:
    d_h1 = np.arange(np.datetime64("2005-01-01"), np.datetime64("2005-07-01"), dtype="datetime64[D]")
    d_h2 = np.arange(np.datetime64("2005-07-01"), np.datetime64("2006-01-01"), dtype="datetime64[D]")
    assert len(d_h1) == 181
    assert len(d_h2) == 184

    h1_z = tmp_path / "h1.zip"
    h2_z = tmp_path / "h2.zip"
    out_z = tmp_path / "merged_2005.zip"
    _write_synthetic_glofas_zip(h1_z, d_h1)
    _write_synthetic_glofas_zip(h2_z, d_h2)

    info = merge_glofas_half_year_zips(h1_zip=h1_z, h2_zip=h2_z, dest_zip=out_z, year=2005)
    assert info["merged_unique_days"] == 365
    assert out_z.is_file()

    # Reject missing day
    h1_missing = tmp_path / "h1_missing.zip"
    _write_synthetic_glofas_zip(h1_missing, d_h1[:-1])
    with pytest.raises(ValueError, match="Unexpected half-year day counts"):
        merge_glofas_half_year_zips(h1_zip=h1_missing, h2_zip=h2_z, dest_zip=tmp_path / "bad1.zip", year=2005)

    # Reject duplicate timestamp overlap (H2 starts on 2005-06-30, drop last day to keep len 184)
    d_h2_dup = np.concatenate([[np.datetime64("2005-06-30", "D")], d_h2[:-1]])
    h2_dup = tmp_path / "h2_dup.zip"
    _write_synthetic_glofas_zip(h2_dup, d_h2_dup)
    with pytest.raises(ValueError, match="Duplicate timestamps detected"):
        merge_glofas_half_year_zips(h1_zip=h1_z, h2_zip=h2_dup, dest_zip=tmp_path / "bad2.zip", year=2005)

    # Reject grid mismatch
    h2_badgrid = tmp_path / "h2_badgrid.zip"
    _write_synthetic_glofas_zip(h2_badgrid, d_h2, lats=np.array([35.025, 35.075], dtype=np.float64))
    with pytest.raises(ValueError, match="Grid coordinate mismatch"):
        merge_glofas_half_year_zips(h1_zip=h1_z, h2_zip=h2_badgrid, dest_zip=tmp_path / "bad3.zip", year=2005)

    # Reject centre/version attribute mismatch
    h2_badver = tmp_path / "h2_badver.zip"
    _write_synthetic_glofas_zip(h2_badver, d_h2, centre="other_centre")
    with pytest.raises(ValueError, match="Dataset attribute mismatch"):
        merge_glofas_half_year_zips(h1_zip=h1_z, h2_zip=h2_badver, dest_zip=tmp_path / "bad4.zip", year=2005)
