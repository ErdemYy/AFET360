"""Narrow MODEL-02R-FINAL acceptance tests: 17-col WF-R3 adapter, fail-closed hashes, DR-P1 NPZ, Drive root, and sklearn guard."""

from __future__ import annotations

import base64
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
    extract_partition_contracts_from_checkpoint,
    resolve_latest_checkpoint_pointer,
    resolve_unique_split_manifest_candidate,
)
from afet360_training.wildfire_trainer import run_wfp1_training  # noqa: E402


def _make_17col_record(
    sample_id: str,
    fire_target: int | None,
    event_id: str | None,
    fwi: float,
    *,
    grid_id: str = "mugla_001",
    cutoff_time: str = "2021-08-01T00:00:00Z",
    obs_time: str = "2021-08-01T12:00:00Z",
) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "grid_id": grid_id,
        "observation_time": obs_time,
        "information_cutoff_time": cutoff_time,
        "forecast_horizon": "24h",
        "fire_target": fire_target,
        "observation_status": "CLEAR" if fire_target is not None else "CLOUD_MASKED",
        "label_quality": "HIGH" if fire_target is not None else "UNCERTAIN",
        "independent_event_id": event_id,
        "source_revision": "rev1",
        "is_synthetic": False,
        "spatial_support_json": json.dumps({"block": "B1"}),
        "meteorological_features_json": json.dumps(
            {
                "met_temp_2m_c": 34.0 if fire_target == 1 else 24.0,
                "met_rh_2m_pct": 22.0 if fire_target == 1 else 58.0,
                "met_wind_10m_ms": 8.5 if fire_target == 1 else 2.5,
                "met_precip_24h_mm": 0.0 if fire_target == 1 else 4.2,
                "met_fwi_noon_temp_c": fwi,
            }
        ),
        "drought_features_json": json.dumps({"drought_spi_3": -1.4 if fire_target == 1 else 0.2, "drought_spei_3": -1.2}),
        "vegetation_features_json": json.dumps(
            {
                "veg_ndvi_16d": 0.45,
                "veg_evi_16d": 0.31,
                "veg_vci": None,
                "veg_vhi": None,
                "veg_worldcover_forest_frac": 0.62,
            }
        ),
        "terrain_features_json": json.dumps(
            {
                "terrain_elevation_m": 420.0,
                "terrain_slope_deg": 18.0,
                "terrain_aspect_sin": 0.5,
                "terrain_aspect_cos": 0.866,
            }
        ),
        "provenance_json": json.dumps(
            {
                "source": "era5",
                "feature_metadata": [
                    {"feature_id": "drought_era5_land_v2_monthly", "revision_availability": "2021-07-31T23:59:59Z"}
                ],
            }
        ),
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
        ("TRAIN", 6, 20, 5, "mugla_001", "2021-08-01T00:00:00Z", "2021-08-01T12:00:00Z"),
        ("VALIDATION", 3, 10, 2, "mugla_001", "2022-08-01T00:00:00Z", "2022-08-01T12:00:00Z"),
        ("TEST", 3, 10, 2, "mugla_001", "2023-08-01T00:00:00Z", "2023-08-01T12:00:00Z"),
        ("SPATIAL_HOLDOUT_TEST", 3, 10, 1, "mugla_holdout_001", "2021-08-01T00:00:00Z", "2021-08-01T12:00:00Z"),
        ("EMBARGO_PURGED", 0, 0, 2, "mugla_001", "2021-12-31T00:00:00Z", "2021-12-31T12:00:00Z"),
    ]
    idx = 0
    for sp_name, n_pos, n_neg, n_null, gid, t_cut, t_obs in spec:
        for _ in range(n_pos):
            sid = f"s_{idx}"
            records.append(
                _make_17col_record(sid, 1, f"ev_{sp_name}_{idx}", fwi=45.0, grid_id=gid, cutoff_time=t_cut, obs_time=t_obs)
            )
            assignments[sid] = sp_name
            idx += 1
        for _ in range(n_neg):
            sid = f"s_{idx}"
            records.append(
                _make_17col_record(sid, 0, None, fwi=12.0, grid_id=gid, cutoff_time=t_cut, obs_time=t_obs)
            )
            assignments[sid] = sp_name
            idx += 1
        for _ in range(n_null):
            sid = f"s_{idx}"
            records.append(
                _make_17col_record(sid, None, None, fwi=20.0, grid_id=gid, cutoff_time=t_cut, obs_time=t_obs)
            )
            assignments[sid] = sp_name
            idx += 1

    assert set(records[0].keys()) == set(WF_R3_REQUIRED_COLUMNS)
    split_manifest = {
        "schema_version": "afet360.wildfire.training_split_manifest.v1",
        "effective_embargo_hours": 72,
        "train_end_utc": "2022-01-01T00:00:00+00:00",
        "val_end_utc": "2023-01-01T00:00:00+00:00",
        "assignments": assignments,
    }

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
    assert "veg_vci" in res["dropped_empty_features"]
    assert "veg_vhi" in res["dropped_empty_features"]
    assert "met_temp_2m_c" in res["active_feature_names"]
    for algo_res in res["algorithms"].values():
        assert algo_res["test_metrics"]["spatial_holdout_rows"] == 13.0  # 3 pos + 10 neg (1 NULL excluded)
        assert algo_res["spatial_holdout"]["status"] == "EVALUATED"
        assert "tp" in algo_res["test_metrics"]
        assert "ece" in algo_res["test_metrics"]
        assert "validation_selected_threshold" in algo_res


def test_wf_r3_checkpoint_journal_row_count_split_ambiguity_provenance_and_base64(tmp_path: Path) -> None:
    """Verify checkpoint_latest -> batch_commit_journal, r2_* split ambiguity, provenance leakage, and Base64 bundle."""
    # 1. checkpoint_latest.json pointer validation
    ckpt_sha = "a" * 64
    fname, sha = resolve_latest_checkpoint_pointer(
        {"checkpoint_filename": "checkpoint_v0042.json", "checkpoint_sha256": ckpt_sha}
    )
    assert fname == "checkpoint_v0042.json"
    assert sha == ckpt_sha
    with pytest.raises(ValueError, match="checkpoint_filename"):
        resolve_latest_checkpoint_pointer({"checkpoint_filename": "", "checkpoint_sha256": "short"})

    # 2. batch_commit_journal deduplication (latest entry per partition_key wins) + row_count check
    part_file = tmp_path / "wildfire_dataset_2021-08.parquet"
    part_file.write_bytes(b"parquet-payload-v2")
    real_sha = compute_sha256(part_file)
    ckpt_payload = {
        "batch_commit_journal": [
            {"partition_key": "2021-08", "parquet_name": part_file.name, "parquet_sha256": "0" * 64, "row_count": 999},
            {"partition_key": "2021-08", "parquet_name": part_file.name, "parquet_sha256": real_sha, "row_count": 1},
        ]
    }
    contracts = extract_partition_contracts_from_checkpoint(ckpt_payload)
    assert contracts[part_file.name]["sha256"] == real_sha
    assert contracts[part_file.name]["row_count"] == 1

    # Row-count mismatch must fail closed
    rec = _make_17col_record("s_0", 1, "ev_0", fwi=40.0)
    bad_rows = adapt_wf_r3_records(
        records=[rec],
        split_manifest={"assignments": {"s_0": "TRAIN"}},
        partition_files=[part_file],
        expected_partition_sha256={part_file.name: real_sha},
        expected_partition_row_counts={part_file.name: 1},
        actual_partition_row_counts={part_file.name: 2},
    )
    assert bad_rows.verified is False
    assert any("Row count mismatch" in r for r in bad_rows.reasons)

    # 3. r2_*_training_split_manifest.json unique resolution & fail-closed ambiguity
    assert (
        resolve_unique_split_manifest_candidate(["summary.json", "r2_sess_20261229_training_split_manifest.json"])
        == "r2_sess_20261229_training_split_manifest.json"
    )
    with pytest.raises(RuntimeError, match="Ambiguous"):
        resolve_unique_split_manifest_candidate(
            ["r2_a_training_split_manifest.json", "r2_b_training_split_manifest.json"]
        )
    with pytest.raises(FileNotFoundError):
        resolve_unique_split_manifest_candidate(["other.json"])

    # 4. Provenance temporal leakage rejection
    leaky_rec = _make_17col_record("s_leak", 1, "ev_leak", fwi=40.0)
    leaky_rec["provenance_json"] = json.dumps(
        {"feature_metadata": [{"feature_id": "era5", "revision_availability": "2021-08-05T00:00:00Z"}]}
    )
    leaky = adapt_wf_r3_records(
        records=[leaky_rec],
        split_manifest={"assignments": {"s_leak": "TRAIN"}},
        partition_files=[part_file],
        expected_partition_sha256={part_file.name: real_sha},
    )
    assert leaky.verified is False
    assert leaky.temporal_leakage_count == 1
    assert any("Provenance temporal leakage" in r for r in leaky.reasons)

    # 5. Base64 bundle transport matches exact ZIP bytes and SHA-256
    zip_path = REPO_ROOT / "notebooks" / "model02" / "afet360_model02_source_bundle.zip"
    b64_path = REPO_ROOT / "notebooks" / "model02" / "model02_bundle_base64.txt"
    assert zip_path.is_file() and b64_path.is_file()
    decoded = base64.b64decode(b64_path.read_text(encoding="utf-8").strip())
    assert decoded == zip_path.read_bytes()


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
