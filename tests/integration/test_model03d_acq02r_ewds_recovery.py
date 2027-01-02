"""Targeted HTTP fixture regression tests for MODEL-03D-ACQ-02R EWDS 403 Asset Recovery."""

from __future__ import annotations

import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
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
)


def _setup_runner_with_2005_job(tmp_path: Path) -> tuple[EwdsGlofasAcquisitionRunner, Path]:
    rc_path = tmp_path / ".ewdsapirc_fixture"
    rc_path.write_text(
        "url: https://ewds.climate.copernicus.eu/api\nkey: secret-test-key-never-leak\n",
        encoding="utf-8",
    )
    runner = EwdsGlofasAcquisitionRunner(
        work_dir=tmp_path / "glofas_v5",
        rc_path=rc_path,
        total_cap_bytes=EWDS_NATIONAL_CAP_BYTES,
    )
    ckpt = runner.load_checkpoint()
    # Mark 1980..2004 (25 packets) as VERIFIED_COMPLETE with real dummy files
    for y in range(1980, 2005):
        pid = f"glofas_v5_tr_dis24_{y}"
        fp = runner.data_dir / f"{pid}.zip"
        fp.write_bytes(b"PK\x03\x04verified")
        ckpt["packets"][pid]["status"] = "VERIFIED_COMPLETE"
        ckpt["packets"][pid]["request_id"] = f"job-{y}"
        ckpt["packets"][pid]["local_file"] = str(fp)
        ckpt["packets"][pid]["compressed_bytes"] = len(b"PK\x03\x04verified")
        ckpt["packets"][pid]["qa_passed"] = True

    ckpt["packets"]["glofas_v5_tr_dis24_2005"]["request_id"] = "558df7d5-e612-4ec3-b55e-18933d248d7b"
    ckpt["packets"]["glofas_v5_tr_dis24_2005"]["status"] = "SUCCESSFUL"
    ckpt["total_transfer_bytes"] = 665_985_404
    runner.save_checkpoint(ckpt)
    return runner, rc_path


def _make_valid_zip_bytes(tmp_path: Path) -> bytes:
    zp = tmp_path / "fixture_2005.zip"
    with zipfile.ZipFile(zp, "w") as zf:
        zf.writestr("data.nc", b"DUMMY_NC_CONTENT_2005")
    return zp.read_bytes()


def _patch_fake_qa(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fake_qa(
        downloaded_path: Path,
        *,
        expected_days: int,
        glofas_v4_npz_path: Path | None = None,
    ) -> dict[str, Any]:
        _ = (downloaded_path, glofas_v4_npz_path)
        return {"qa_passed": True, "uncompressed_bytes": 1024, "days_actual": expected_days}

    monkeypatch.setattr(ewds_mod, "inspect_glofas_netcdf_qa", _fake_qa)


def test_transient_403_refreshes_url_and_recovers_without_leaking_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner, _ = _setup_runner_with_2005_job(tmp_path)
    _patch_fake_qa(monkeypatch)
    payload = _make_valid_zip_bytes(tmp_path)
    state = {"results_calls": 0, "asset_calls": 0, "token_sent_to_asset": False}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/retrieve/v1/jobs/558df7d5-e612-4ec3-b55e-18933d248d7b"):
            return httpx.Response(200, json={"status": "successful"})
        if url.endswith("/results"):
            state["results_calls"] += 1
            return httpx.Response(
                200,
                json={
                    "asset": {
                        "value": {
                            "href": f"https://object-store.example.test/cache/file_v{state['results_calls']}.zip"
                        }
                    }
                },
            )
        if "object-store.example.test" in url:
            if "private-token" in {k.lower() for k in request.headers}:
                state["token_sent_to_asset"] = True
            state["asset_calls"] += 1
            if state["asset_calls"] == 1:
                return httpx.Response(403, text="<Error><Code>AccessDenied</Code></Error>")
            return httpx.Response(200, content=payload, headers={"content-length": str(len(payload))})
        return httpx.Response(404)

    res = runner.run_packet(
        "glofas_v5_tr_dis24_2005",
        max_asset_attempts=3,
        asset_retry_base_seconds=0.0,
        http_transport=httpx.MockTransport(handler),
    )
    assert res["status"] == "VERIFIED_COMPLETE"
    assert res["request_id"] == "558df7d5-e612-4ec3-b55e-18933d248d7b"
    assert state["results_calls"] == 2
    assert state["asset_calls"] == 2
    assert state["token_sent_to_asset"] is False
    # Verify logs contain no API key
    log_text = runner.log_path.read_text(encoding="utf-8")
    assert "secret-test-key-never-leak" not in log_text


def test_persistent_403_fails_closed_preserves_request_id_and_25_completed(tmp_path: Path) -> None:
    runner, _ = _setup_runner_with_2005_job(tmp_path)
    calls = {"asset": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/retrieve/v1/jobs/558df7d5-e612-4ec3-b55e-18933d248d7b"):
            return httpx.Response(200, json={"status": "successful"})
        if url.endswith("/results"):
            return httpx.Response(
                200,
                json={"asset": {"value": {"href": "https://object-store.example.test/cache/stale.zip"}}},
            )
        calls["asset"] += 1
        return httpx.Response(403, text="<Error><Code>AccessDenied</Code></Error>")

    with pytest.raises(EwdsAssetDownloadError) as exc_info:
        runner.run_packet(
            "glofas_v5_tr_dis24_2005",
            max_asset_attempts=3,
            asset_retry_base_seconds=0.0,
            http_transport=httpx.MockTransport(handler),
        )
    assert exc_info.value.status_code == 403
    assert exc_info.value.reason_code == "PERSISTENT_ASSET_403"
    assert exc_info.value.requires_new_request_approval is True
    assert calls["asset"] == 3  # Bounded, never infinite

    ckpt = runner.load_checkpoint()
    assert ckpt["packets"]["glofas_v5_tr_dis24_2005"]["request_id"] == "558df7d5-e612-4ec3-b55e-18933d248d7b"
    assert ckpt["packets"]["glofas_v5_tr_dis24_2005"]["status"] == "SUCCESSFUL"
    assert ckpt["total_transfer_bytes"] == 665_985_404
    assert not (runner.data_dir / "glofas_v5_tr_dis24_2005.zip").exists()
    assert not (runner.data_dir / "glofas_v5_tr_dis24_2005.zip.part").exists()

    # Completed 1980..2004 packet returns immediately with ZERO HTTP calls
    def forbid_http(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Unexpected HTTP call for already-completed packet: {request.url}")

    done_1980 = runner.run_packet(
        "glofas_v5_tr_dis24_1980",
        http_transport=httpx.MockTransport(forbid_http),
    )
    assert done_1980["status"] == "VERIFIED_COMPLETE"


def test_429_retry_after_and_5xx_recovery(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    runner, _ = _setup_runner_with_2005_job(tmp_path)
    _patch_fake_qa(monkeypatch)
    payload = _make_valid_zip_bytes(tmp_path)
    seq = iter([429, 503, 200])

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/retrieve/v1/jobs/558df7d5-e612-4ec3-b55e-18933d248d7b"):
            return httpx.Response(200, json={"status": "successful"})
        if url.endswith("/results"):
            return httpx.Response(
                200,
                json={"asset": {"value": {"href": "https://object-store.example.test/cache/ok.zip"}}},
            )
        code = next(seq)
        if code == 429:
            return httpx.Response(429, headers={"Retry-After": "0"})
        if code == 503:
            return httpx.Response(503)
        return httpx.Response(200, content=payload, headers={"content-length": str(len(payload))})

    res = runner.run_packet(
        "glofas_v5_tr_dis24_2005",
        max_asset_attempts=3,
        asset_retry_base_seconds=0.0,
        http_transport=httpx.MockTransport(handler),
    )
    assert res["status"] == "VERIFIED_COMPLETE"
    assert res["recovery_summary"]["attempts"] == 3


def test_expired_410_fails_closed_immediately_and_partial_stream_accounts_bytes(tmp_path: Path) -> None:
    runner, _ = _setup_runner_with_2005_job(tmp_path)
    calls = {"results": 0}

    def handler_410(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/retrieve/v1/jobs/558df7d5-e612-4ec3-b55e-18933d248d7b"):
            return httpx.Response(200, json={"status": "successful"})
        calls["results"] += 1
        return httpx.Response(410, text="Gone")

    with pytest.raises(EwdsAssetDownloadError) as exc_info:
        runner.run_packet(
            "glofas_v5_tr_dis24_2005",
            max_asset_attempts=3,
            asset_retry_base_seconds=0.0,
            http_transport=httpx.MockTransport(handler_410),
        )
    assert exc_info.value.reason_code == "ASSET_EXPIRED_OR_MISSING"
    assert calls["results"] == 1  # Immediate fail-closed on 410

    # Partial stream failure must record failed bytes accurately and never mark verified
    class _BrokenStream(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"x" * 65536  # 64 KiB chunk transferred before network drop
            raise httpx.ReadError("simulated mid-stream disconnect")

    def handler_partial(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/retrieve/v1/jobs/558df7d5-e612-4ec3-b55e-18933d248d7b"):
            return httpx.Response(200, json={"status": "successful"})
        if url.endswith("/results"):
            return httpx.Response(
                200,
                json={"asset": {"value": {"href": "https://object-store.example.test/cache/drop.zip"}}},
            )
        return httpx.Response(200, stream=_BrokenStream())

    with pytest.raises(EwdsAssetDownloadError) as exc_part:
        runner.run_packet(
            "glofas_v5_tr_dis24_2005",
            max_asset_attempts=2,
            asset_retry_base_seconds=0.0,
            http_transport=httpx.MockTransport(handler_partial),
        )
    assert exc_part.value.failed_bytes == 131_072  # 2 attempts x 65536 partial bytes
    ckpt = runner.load_checkpoint()
    assert ckpt["failed_transfer_bytes"] == 131_072
    assert ckpt["total_transfer_bytes"] == 665_985_404 + 131_072
    assert not (runner.data_dir / "glofas_v5_tr_dis24_2005.zip").exists()
    assert not (runner.data_dir / "glofas_v5_tr_dis24_2005.zip.part").exists()


def test_authorize_packet_resubmit_preserves_audit_log_budget_and_25_completed(tmp_path: Path) -> None:
    runner, _ = _setup_runner_with_2005_job(tmp_path)

    # Cannot resubmit VERIFIED_COMPLETE packet
    with pytest.raises(RuntimeError, match="Refusing to reset VERIFIED_COMPLETE"):
        runner.authorize_packet_resubmit(
            "glofas_v5_tr_dis24_1980",
            approved_by="USER_TEST",
            reason="should fail",
        )

    # Cannot resubmit before requires_new_request_approval=True is set
    with pytest.raises(RuntimeError, match="requires_new_request_approval is not True"):
        runner.authorize_packet_resubmit(
            "glofas_v5_tr_dis24_2005",
            approved_by="USER_TEST",
            reason="premature",
        )

    # Mark 2005 as unrecoverable persistent 403
    ckpt = runner.load_checkpoint()
    ckpt["packets"]["glofas_v5_tr_dis24_2005"]["last_error_code"] = "PERSISTENT_ASSET_403"
    ckpt["packets"]["glofas_v5_tr_dis24_2005"]["last_error_http_status"] = 403
    ckpt["packets"]["glofas_v5_tr_dis24_2005"]["requires_new_request_approval"] = True
    runner.save_checkpoint(ckpt)

    audit = runner.authorize_packet_resubmit(
        "glofas_v5_tr_dis24_2005",
        approved_by="USER_MODEL_03D_ACQ02R2",
        reason="PERSISTENT_ASSET_403",
    )
    assert audit["previous_request_id"] == "558df7d5-e612-4ec3-b55e-18933d248d7b"
    assert audit["preserved_total_transfer_bytes"] == 665_985_404
    assert audit["preserved_total_cap_bytes"] == EWDS_NATIONAL_CAP_BYTES

    ckpt_after = runner.load_checkpoint()
    p2005 = ckpt_after["packets"]["glofas_v5_tr_dis24_2005"]
    assert p2005["request_id"] is None
    assert p2005["status"] == "NOT_SUBMITTED"
    assert p2005["requires_new_request_approval"] is False
    assert len(p2005["superseded_request_ids"]) == 1
    assert p2005["superseded_request_ids"][0]["previous_request_id"] == "558df7d5-e612-4ec3-b55e-18933d248d7b"
    assert len(ckpt_after["resubmit_audit_log"]) == 1
    assert ckpt_after["total_transfer_bytes"] == 665_985_404
    # All 25 completed packets (1980..2004) remain VERIFIED_COMPLETE
    verified_25 = sum(
        1 for y in range(1980, 2005) if ckpt_after["packets"][f"glofas_v5_tr_dis24_{y}"]["status"] == "VERIFIED_COMPLETE"
    )
    assert verified_25 == 25
