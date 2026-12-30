"""End-to-end executable pipeline, round-trip parity, Drive client, and failure-mode tests for MODEL-02R."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import httpx
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.drive_client import (  # noqa: E402
    DriveCheckpointOwnershipError,
    DriveDuplicateConflictError,
    DriveReadOnlyViolationError,
    Model02DriveClient,
    load_drive_credentials,
)
from afet360_training.drought_trainer import run_drp1_training  # noqa: E402
from afet360_training.hazard_entrypoints import (  # noqa: E402
    run_av_p1_pra_sensitivity,
    run_eq_p1_p2_study,
    run_ls_p1_pu_training,
    run_ts_p1_p2_simulation,
)
from afet360_training.security import compute_sha256, safe_extract_zip  # noqa: E402
from afet360_training.serialization import (  # noqa: E402
    ModelParityError,
    load_verified_model,
    save_and_verify_model_roundtrip,
)
from afet360_training.wildfire_trainer import run_wfp1_training, verify_wf_dataset_evidence  # noqa: E402


def test_drp1_end_to_end_training_and_roundtrip_parity(tmp_path: Path) -> None:
    """DR-P1 runs real fit/predict/serialize/reload/parity across 1/2/3/6-month horizons."""
    rng = np.random.default_rng(42)
    years = np.repeat(np.arange(1991, 2026), 12)
    months = np.tile(np.arange(1, 13), 35)
    # Autoregressive drought-like monthly series
    series = np.zeros(len(years), dtype=np.float64)
    for i in range(1, len(series)):
        series[i] = 0.72 * series[i - 1] + 0.25 * np.sin(2 * np.pi * months[i] / 12.0) + rng.normal(0.0, 0.5)

    # PRECHECK_ONLY must not train
    pre = run_drp1_training(
        work_dir=tmp_path / "pre",
        years=years,
        months=months,
        series=series,
        input_manifest_id="fixture_drp1",
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_TRAINING"
    assert pre["horizons"] == {}

    # TRAINING_APPROVED runs full pipeline in isolated test_fixtures/
    res = run_drp1_training(
        work_dir=tmp_path / "run",
        years=years,
        months=months,
        series=series,
        input_manifest_id="fixture_drp1",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        horizons=(1, 2, 3, 6),
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert set(res["horizons"].keys()) == {"lead_1m", "lead_2m", "lead_3m", "lead_6m"}
    for lead_key, hres in res["horizons"].items():
        assert hres["n_train"] > 0 and hres["n_val"] > 0 and hres["n_test"] > 0
        for algo_name in ("persistence", "seasonal_climatology", "damped_anomaly_persistence", "ar_arima", "hist_gradient_boosting_safe"):
            assert algo_name in hres["algorithms"], f"Missing {algo_name} in {lead_key}"
            assert hres["algorithms"][algo_name]["roundtrip"]["parity_passed"] is True
            assert hres["algorithms"][algo_name]["roundtrip"]["max_abs_diff"] <= 1e-6


def test_wfp1_end_to_end_verification_training_and_leakage_rejection(tmp_path: Path) -> None:
    """WF-P1 verifies data independently, trains all 4 algorithms, and rejects leakage."""
    rng = np.random.default_rng(7)
    n_total = 150
    x = rng.normal(0.0, 1.0, size=(n_total, 4))
    # 20 positives, 100 valid negatives, 30 excluded/uncertain (-1)
    y = np.array([1] * 20 + [0] * 100 + [-1] * 30, dtype=np.int64)
    # Signal in feature 0 for positives
    x[y == 1, 0] += 2.2
    splits = np.array(
        ["train"] * 12 + ["val"] * 4 + ["test"] * 4
        + ["train"] * 60 + ["val"] * 20 + ["test"] * 20
        + ["train"] * 18 + ["val"] * 6 + ["test"] * 6
    )
    # Disjoint event groups per split
    groups = np.array([f"g_{s}_{i % 5}" for i, s in enumerate(splits)])
    spatial = np.array([f"blk_{i % 3}" for i in range(n_total)])
    contract = {
        "partitions": 0,
        "total_rows": 150,
        "positives": 20,
        "valid_negatives": 100,
        "excluded_uncertain": 30,
        "event_groups": 15,
        "leakage": 0,
    }

    res = run_wfp1_training(
        work_dir=tmp_path / "wf_run",
        features=x,
        feature_names=("fwi", "temp", "wind", "slope"),
        labels=y,
        splits=splits,
        event_groups=groups,
        spatial_blocks=spatial,
        input_manifest_id="fixture_wf_r3",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        expected_contract=contract,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["verification_evidence"]["verified"] is True
    for algo in ("climatological_prevalence", "logistic_regression", "random_forest", "hist_gradient_boosting"):
        assert algo in res["algorithms"]
        assert res["algorithms"][algo]["roundtrip"]["parity_passed"] is True
        assert "pr_auc" in res["algorithms"][algo]["test_metrics"]
        assert "event_level_hit_rate" in res["algorithms"][algo]["test_metrics"]

    # Leakage must cause verification to fail (DRIVE_MANIFEST_VERIFIED == False)
    leaked_groups = groups.copy()
    leaked_groups[splits == "val"] = leaked_groups[splits == "train"][0]
    ev_bad = verify_wf_dataset_evidence(
        labels=y,
        splits=splits,
        event_groups=leaked_groups,
        features=x,
        feature_names=("fwi", "temp", "wind", "slope"),
        expected_contract=contract,
    )
    assert ev_bad.verified is False
    assert ev_bad.leakage_count > 0


def test_eq_ls_ts_av_executable_entrypoints(tmp_path: Path) -> None:
    """EQ-P1/P2, LS-P1, TS-P1/P2, and AV-P1 execute real statistical/ML/physical computations."""
    rng = np.random.default_rng(123)

    # EQ-P1/P2
    mags = 2.0 + rng.exponential(scale=0.45, size=200)
    aftershocks = np.sort(rng.power(0.3, size=80) * 30.0)
    eq_res = run_eq_p1_p2_study(
        work_dir=tmp_path / "eq",
        magnitudes=mags,
        aftershock_days=aftershocks,
        cutoff_day=10.0,
        horizon_days=20.0,
        input_manifest_id="fixture_eq",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        is_test_fixture=True,
    )
    assert eq_res["status"] == "COMPLETED_TEST_FIXTURE"
    assert eq_res["metrics"]["b_value_mle"] > 0.0

    # LS-P1
    n_ls = 120
    ls_x = rng.normal(0.0, 1.0, size=(n_ls, 3))
    ls_pos = np.zeros(n_ls, dtype=np.int64)
    ls_pos[:24] = 1
    ls_x[:24, 0] += 1.8
    ls_res = run_ls_p1_pu_training(
        work_dir=tmp_path / "ls",
        features=ls_x,
        feature_names=("slope", "twi", "curvature"),
        positive_mask=ls_pos,
        x_coords_m=rng.uniform(0.0, 25000.0, size=n_ls),
        y_coords_m=rng.uniform(0.0, 25000.0, size=n_ls),
        input_manifest_id="fixture_ls",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        is_test_fixture=True,
    )
    assert ls_res["status"] == "COMPLETED_TEST_FIXTURE"
    assert ls_res["negative_label_count"] == 0
    for algo in ("frequency_ratio", "pu_logistic_regression", "pu_random_forest"):
        assert ls_res["algorithms"][algo]["roundtrip"]["parity_passed"] is True

    # TS-P1/P2
    bathy = np.full((24, 24), 500.0, dtype=np.float64)
    ts_res = run_ts_p1_p2_simulation(
        work_dir=tmp_path / "ts",
        bathymetry_depth_m=bathy,
        dx_m=1000.0,
        dt_s=2.0,
        n_steps=40,
        source_center=(12, 8),
        source_amplitude_m=0.5,
        gauge_cell=(12, 16),
        observed_arrival_s=60.0,
        input_manifest_id="fixture_ts",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        is_test_fixture=True,
    )
    assert ts_res["status"] == "COMPLETED_TEST_FIXTURE"
    assert ts_res["metrics"]["cfl_stability_number"] < 0.5

    # CFL violation must raise ValueError
    with pytest.raises(ValueError, match="CFL stability violated"):
        run_ts_p1_p2_simulation(
            work_dir=tmp_path / "ts_bad",
            bathymetry_depth_m=bathy,
            dx_m=100.0,
            dt_s=5.0,
            n_steps=10,
            source_center=(12, 8),
            source_amplitude_m=0.5,
            gauge_cell=(12, 16),
            observed_arrival_s=60.0,
            input_manifest_id="fixture_ts",
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            is_test_fixture=True,
        )

    # AV-P1
    av_res = run_av_p1_pra_sensitivity(
        work_dir=tmp_path / "av",
        slope_deg=rng.uniform(20.0, 60.0, size=(20, 20)),
        ruggedness=rng.uniform(0.0, 0.2, size=(20, 20)),
        forest_fraction=rng.uniform(0.0, 0.6, size=(20, 20)),
        input_manifest_id="fixture_av",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        is_test_fixture=True,
    )
    assert av_res["status"] == "COMPLETED_TEST_FIXTURE"
    assert 0.0 <= av_res["metrics"]["pra_area_jaccard"] <= 1.0


def test_security_zip_and_serialization_failure_modes(tmp_path: Path) -> None:
    """Safe ZIP extraction blocks hash mismatch and zip-slip; parity check catches divergence."""
    good_zip = tmp_path / "good.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("afet360_training/hello.txt", "ok")
    good_sha = compute_sha256(good_zip)
    extracted = safe_extract_zip(good_zip, tmp_path / "out", expected_sha256=good_sha)
    assert len(extracted) == 1

    with pytest.raises(ValueError, match="SHA-256 verification FAILED"):
        safe_extract_zip(good_zip, tmp_path / "out2", expected_sha256="0" * 64)

    bad_zip = tmp_path / "slip.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.txt", "nope")
    with pytest.raises(ValueError, match="Unsafe path traversal"):
        safe_extract_zip(bad_zip, tmp_path / "out3", expected_sha256=compute_sha256(bad_zip))

    # Parity check failure
    with pytest.raises(ModelParityError):
        save_and_verify_model_roundtrip(
            algorithm_name="broken",
            metadata={"model_type": "prevalence_baseline"},
            arrays={"prevalence": np.array([0.2])},
            x_check=np.zeros((5, 2)),
            original_predictions=np.full(5, 0.9),
            target_dir=tmp_path / "bad_model",
            tolerance=1e-6,
        )

    # Tampered model artifact fails SHA-256 on reload
    rec = save_and_verify_model_roundtrip(
        algorithm_name="good_prev",
        metadata={"model_type": "prevalence_baseline"},
        arrays={"prevalence": np.array([0.25])},
        x_check=np.zeros((3, 2)),
        original_predictions=np.full(3, 0.25),
        target_dir=tmp_path / "good_model",
    )
    Path(rec.npz_path).write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_verified_model(Path(rec.meta_path))


def test_drive_client_oauth_boundaries_duplicates_and_checkpoint_ownership(tmp_path: Path) -> None:
    """Mocked Drive v3 tests OAuth refresh, write prohibitions, duplicate guard, and remote ownership."""
    creds = load_drive_credentials(
        env={
            "GDRIVE_CLIENT_ID": "cid_1234567890",
            "GDRIVE_CLIENT_SECRET": "GOCSPX-secretvalue123",
            "GDRIVE_REFRESH_TOKEN": "1//refreshtoken12345",
            "GDRIVE_ROOT_FOLDER_ID": "root_folder_1",
        }
    )
    assert creds.root_folder_id == "root_folder_1"

    remote_files: dict[str, bytes] = {}
    calls: dict[str, int] = {"token": 0, "list": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "oauth2.googleapis.com/token" in url:
            calls["token"] += 1
            return httpx.Response(200, json={"access_token": "ya29.mocktoken123", "expires_in": 3600})
        if request.method == "GET" and request.url.path == "/drive/v3/files":
            calls["list"] += 1
            q_param = request.url.params.get("q", "")
            if "dup.bin" in q_param:
                return httpx.Response(
                    200,
                    json={
                        "files": [
                            {"id": "f1", "name": "dup.bin", "mimeType": "application/octet-stream"},
                            {"id": "f2", "name": "dup.bin", "mimeType": "application/octet-stream"},
                        ]
                    },
                )
            if "dr-p1_session_ownership.json" in q_param and "lock_id" in remote_files:
                return httpx.Response(
                    200,
                    json={"files": [{"id": "lock_id", "name": "dr-p1_session_ownership.json", "mimeType": "application/json"}]},
                )
            return httpx.Response(200, json={"files": []})
        if request.method == "GET" and "/drive/v3/files/lock_id" in url:
            return httpx.Response(200, content=remote_files["lock_id"])
        if request.method == "POST" and "upload/drive/v3/files" in url:
            body = request.content
            # Extract payload after second \r\n\r\n
            parts = body.split(b"\r\n\r\n")
            payload = parts[2].rsplit(b"\r\n--afet360_model02_boundary--", 1)[0]
            remote_files["uploaded_1"] = payload
            return httpx.Response(
                200,
                json={
                    "id": "uploaded_1",
                    "name": "artifact.json",
                    "size": str(len(payload)),
                    "md5Checksum": hashlib.md5(payload).hexdigest(),
                },
            )
        if request.method == "GET" and "/drive/v3/files/uploaded_1" in url:
            return httpx.Response(200, content=remote_files["uploaded_1"])
        return httpx.Response(404, json={"error": "not_found"})

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client = Model02DriveClient(creds, http_client=mock_http, sleep_fn=lambda _: None)

    # Read-only write prohibitions
    with pytest.raises(DriveReadOnlyViolationError):
        client.assert_write_authorized("AFET360_Cloud_Outputs/production/foo.parquet")
    with pytest.raises(DriveReadOnlyViolationError):
        client.assert_write_authorized("AFET360_Cloud_Outputs/ml_dataset/v1/part.parquet")
    with pytest.raises(DriveReadOnlyViolationError):
        client.assert_write_authorized("AFET360_Cloud_Outputs/other/file.txt")
    client.assert_write_authorized("AFET360_Cloud_Outputs/model_training/v1/models/drought/run1")

    # Duplicate conflict error
    with pytest.raises(DriveDuplicateConflictError):
        client.resolve_unique_child("root_folder_1", "dup.bin")

    # Verified upload + readback SHA-256
    local_art = tmp_path / "artifact.json"
    local_art.write_bytes(b'{"ok": true}\n')
    up = client.upload_file_verified(
        local_art,
        "folder_1",
        "AFET360_Cloud_Outputs/model_training/v1/models/drought/artifact.json",
        verify_readback=True,
    )
    assert up["verified_readback"] is True
    assert up["size_bytes"] == local_art.stat().st_size

    # Remote checkpoint ownership conflict when another active session owns lock
    remote_files["lock_id"] = json.dumps(
        {"product_id": "DR-P1", "session_id": "other-kaggle-session", "status": "IN_PROGRESS", "updated_epoch": 9999999999.0}
    ).encode("utf-8")
    with pytest.raises(DriveCheckpointOwnershipError):
        client.acquire_remote_checkpoint_ownership(
            "ckpt_folder",
            "AFET360_Cloud_Outputs/model_training/v1/checkpoints/drought",
            product_id="DR-P1",
            session_id="my-kaggle-session",
            work_dir=tmp_path,
        )
