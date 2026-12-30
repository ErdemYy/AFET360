"""Narrow MODEL-02R-FINAL acceptance tests: 17-col WF-R3 adapter, fail-closed hashes, DR-P1 NPZ, Drive root, and sklearn guard."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.drive_client import Model02DriveClient, load_drive_credentials  # noqa: E402
from afet360_training.drought_trainer import run_drp1_training  # noqa: E402
from afet360_training.security import compute_sha256  # noqa: E402
from afet360_training.wf_r3_adapter import (  # noqa: E402
    WF_R3_REQUIRED_COLUMNS,
    adapt_wf_r3_records,
    extract_expected_hashes_from_commit_journal,
)
from afet360_training.wildfire_trainer import run_wfp1_training  # noqa: E402


def _make_17col_record(
    sample_id: str,
    fire_target: int | None,
    event_id: str | None,
    fwi: float,
) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "grid_id": "mugla_001",
        "observation_time": "2021-08-01T12:00:00Z",
        "information_cutoff_time": "2021-08-01T00:00:00Z",
        "forecast_horizon": "24h",
        "fire_target": fire_target,
        "observation_status": "CLEAR" if fire_target is not None else "CLOUD_MASKED",
        "label_quality": "HIGH" if fire_target is not None else "UNCERTAIN",
        "independent_event_id": event_id,
        "source_revision": "rev1",
        "is_synthetic": False,
        "spatial_support_json": json.dumps({"block": "B1"}),
        "meteorological_features_json": json.dumps({"temperature_2m_c": 34.0, "fwi": fwi}),
        "drought_features_json": json.dumps({"spi_3": -1.2}),
        "vegetation_features_json": json.dumps({"ndvi": 0.45}),
        "terrain_features_json": json.dumps({"elevation_m": 420.0, "slope_deg": 18.0}),
        "provenance_json": json.dumps({"source": "era5"}),
    }


def test_wf_r3_17col_adapter_split_manifest_spatial_holdout_and_fail_closed_hash(tmp_path: Path) -> None:
    """Real 17-column schema, NULL target preservation, independent SPATIAL_HOLDOUT_TEST, and fail-closed missing hash."""
    part_file = tmp_path / "batch_001.parquet"
    part_file.write_bytes(b"mock-parquet-bytes-for-sha256")
    part_sha = compute_sha256(part_file)

    journal = {"batches": [{"filename": "batch_001.parquet", "sha256": part_sha}]}
    expected_hashes = extract_expected_hashes_from_commit_journal(journal)
    assert expected_hashes == {"batch_001.parquet": part_sha}

    records: list[dict[str, Any]] = []
    assignments: dict[str, str] = {}
    spec = [
        ("TRAIN", 6, 1, 20, 0, 5, None),
        ("VALIDATION", 3, 1, 10, 0, 2, None),
        ("TEST", 3, 1, 10, 0, 2, None),
        ("SPATIAL_HOLDOUT_TEST", 3, 1, 10, 0, 1, None),
        ("EMBARGO_PURGED", 0, 1, 0, 0, 2, None),
    ]
    idx = 0
    for sp_name, n_pos, _, n_neg, _, n_null, _ in spec:
        for _ in range(n_pos):
            sid = f"s_{idx}"
            records.append(_make_17col_record(sid, 1, f"ev_{sp_name}_{idx}", fwi=45.0))
            assignments[sid] = sp_name
            idx += 1
        for _ in range(n_neg):
            sid = f"s_{idx}"
            records.append(_make_17col_record(sid, 0, None, fwi=12.0))
            assignments[sid] = sp_name
            idx += 1
        for _ in range(n_null):
            sid = f"s_{idx}"
            records.append(_make_17col_record(sid, None, None, fwi=20.0))
            assignments[sid] = sp_name
            idx += 1

    assert set(records[0].keys()) == set(WF_R3_REQUIRED_COLUMNS)
    split_manifest = {"schema_version": "afet360.wildfire.training_split_manifest.v1", "assignments": assignments}

    # 1. Fail-closed when expected hash map is empty
    unverified = adapt_wf_r3_records(
        records=records,
        split_manifest=split_manifest,
        partition_files=[part_file],
        expected_partition_sha256={},
    )
    assert unverified.verified is False
    assert any("Missing expected SHA-256" in r for r in unverified.reasons)

    # 2. Verified with real expected hash from commit journal
    adapted = adapt_wf_r3_records(
        records=records,
        split_manifest=split_manifest,
        partition_files=[part_file],
        expected_partition_sha256=expected_hashes,
    )
    assert adapted.verified is True
    assert adapted.positives == 15
    assert adapted.valid_negatives == 50
    assert adapted.excluded_uncertain == 12  # NULL never converted to 0!
    assert adapted.spatial_holdout_rows == 14
    assert adapted.embargo_purged_rows == 2
    assert adapted.leakage_count == 0
    # Ensure no metadata/target leakage in feature names
    assert all(k not in adapted.feature_names for k in ("sample_id", "fire_target", "observation_status"))

    # 3. Independent spatial holdout evaluation in run_wfp1_training
    res = run_wfp1_training(
        work_dir=tmp_path / "wf_work",
        features=adapted.features,
        feature_names=adapted.feature_names,
        labels=adapted.labels,
        splits=adapted.splits,
        event_groups=adapted.event_groups,
        input_manifest_id="wf_r3_17col_fixture",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        expected_contract={
            "partitions": 1,
            "total_rows": adapted.total_rows,
            "positives": adapted.positives,
            "valid_negatives": adapted.valid_negatives,
            "excluded_uncertain": adapted.excluded_uncertain,
            "event_groups": adapted.event_group_count,
            "leakage": 0,
        },
        partition_files=[part_file],
        expected_partition_sha256=expected_hashes,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["manifest_path"].endswith(".model.npz")
    for algo_res in res["algorithms"].values():
        assert algo_res["test_metrics"]["spatial_holdout_rows"] == 13.0  # 3 pos + 10 neg (1 NULL excluded)


def test_real_drought_compact_npz_compatibility_and_manifest_path(tmp_path: Path) -> None:
    """Verify real generated drp1_compact_timeseries_v1.npz matches notebook keys and manifest points to full model."""
    real_pkg = REPO_ROOT / ".local" / "model02_packages" / "drp1_compact_timeseries_v1.npz"
    if not real_pkg.is_file():
        pytest.skip("Local DR-P1 compact package not present in CI environment.")

    with np.load(str(real_pkg), allow_pickle=False) as d:
        assert {"years", "months", "spi3_national"}.issubset(set(d.files))
        years, months, series = d["years"], d["months"], d["spi3_national"]

    res = run_drp1_training(
        work_dir=tmp_path / "dr_real",
        years=years,
        months=months,
        series=series,
        input_manifest_id="drp1_compact_timeseries_v1",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        horizons=(1, 3),
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["horizons"]["lead_1m"]["manifest_path"].endswith(".model.npz")


def test_production_mode_forbids_silent_sklearn_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """In production (is_test_fixture=False), missing scikit-learn must fail closed."""
    import afet360_training.wildfire_trainer as wt

    monkeypatch.setattr(wt, "_SklearnLR", None)
    x = np.ones((20, 2), dtype=np.float64)
    y = np.array([1, 0] * 10, dtype=np.int64)
    sp = np.array(["TRAIN"] * 12 + ["VALIDATION"] * 4 + ["TEST"] * 4)
    grp = np.array([f"g_{s}_{i}" for i, s in enumerate(sp)])
    with pytest.raises(RuntimeError, match="scikit-learn is required for production"):
        run_wfp1_training(
            work_dir=tmp_path / "prod_fail",
            features=x,
            feature_names=("f1", "f2"),
            labels=y,
            splits=sp,
            event_groups=grp,
            input_manifest_id="prod_test",
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            expected_contract={
                "partitions": 0,
                "total_rows": 20,
                "positives": 10,
                "valid_negatives": 10,
                "excluded_uncertain": 0,
                "event_groups": 20,
                "leakage": 0,
            },
            is_test_fixture=False,
        )


def test_drive_canonical_root_resolver_prevents_duplicate_nesting() -> None:
    """resolve_archive_root_folder_id handles direct AFET360_Cloud_Outputs ID and MyDrive auto-discovery."""
    creds = load_drive_credentials(
        env={
            "GDRIVE_CLIENT_ID": "cid_1234567890",
            "GDRIVE_CLIENT_SECRET": "GOCSPX-secretvalue123",
            "GDRIVE_REFRESH_TOKEN": "1//refreshtoken12345",
        }
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if "oauth2.googleapis.com/token" in str(request.url):
            return httpx.Response(200, json={"access_token": "ya29.tok", "expires_in": 3600})
        if request.url.path == "/drive/v3/files/direct_id":
            return httpx.Response(200, json={"id": "direct_id", "name": "AFET360_Cloud_Outputs", "mimeType": "application/vnd.google-apps.folder"})
        if request.url.path == "/drive/v3/files":
            return httpx.Response(200, json={"files": [{"id": "auto_id", "name": "AFET360_Cloud_Outputs", "mimeType": "application/vnd.google-apps.folder"}]})
        return httpx.Response(404)

    client = Model02DriveClient(creds, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert client.resolve_archive_root_folder_id("direct_id") == "direct_id"
    assert client.resolve_archive_root_folder_id(None) == "auto_id"
