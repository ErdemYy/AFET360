"""Targeted unit & scientific contract tests for MODEL-01R National Shared Data Completion."""

from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from model01r_national_completion import (  # noqa: E402
    DEM_NEW_TRANSFER_CAP_BYTES,
    IMMUTABLE_MODEL01R_STATUS,
    WF_DATASET_R3_USER_EVIDENCE,
    acquire_missing_glo30_tiles,
    assign_dem_batch,
    build_eight_hazard_readiness_matrix,
    compute_province_coverage,
    compute_tile_terrain_features,
    copernicus_glo30_s3_url,
    copernicus_glo30_tile_name,
)


def test_immutable_model01r_scientific_and_security_boundaries() -> None:
    st = IMMUTABLE_MODEL01R_STATUS
    assert st["phase"] == "MODEL-01R"
    assert st["final_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    assert st["model_training_status"] == "MODEL_NOT_TRAINED"
    assert st["calibration_status"] == "NOT_CALIBRATED"
    assert st["forecast_active"] is False
    assert st["official_warning"] is False
    assert st["frontend_source_changes"] == 0
    assert st["main_merge_performed"] is False
    assert st["graphify_status"] == "NOT_RUN"
    assert st["model02_started"] is False
    assert st["wildfire_raw_viirs_redownload_bytes"] == 0
    assert st["gfs_new_archive_bytes"] == 0
    assert st["dem_new_transfer_cap_bytes"] == int(1.6 * 1024 * 1024 * 1024)
    assert st["dem_alone_sufficient_for_national_model_or_tsunami_inundation"] is False
    assert "DSM" in st["dem_surface_type"]
    assert "EGM2008" in st["dem_vertical_datum"]


def test_copernicus_glo30_url_and_batch_assignment() -> None:
    assert (
        copernicus_glo30_tile_name("N39E032")
        == "Copernicus_DSM_COG_10_N39_00_E032_00_DEM"
    )
    url = copernicus_glo30_s3_url("N39E032")
    assert url.startswith("https://copernicus-dem-30m.s3.amazonaws.com/")
    assert "COG_10_" in url
    assert "COG_30_" not in url  # Never silently fall back to GLO-90

    assert assign_dem_batch("N42E026") == "DEM-BATCH-1"
    assert assign_dem_batch("N39E031") == "DEM-BATCH-1"
    assert assign_dem_batch("N39E032") == "DEM-BATCH-2"
    assert assign_dem_batch("N40E035") == "DEM-BATCH-2"
    assert assign_dem_batch("N38E036") == "DEM-BATCH-3"
    assert assign_dem_batch("N37E039") == "DEM-BATCH-3"
    assert assign_dem_batch("N38E040") == "DEM-BATCH-4"
    assert assign_dem_batch("N40E044") == "DEM-BATCH-4"


def test_acquire_missing_dem_dry_run_is_zero_bytes(tmp_path: Path) -> None:
    res = acquire_missing_glo30_tiles(
        ["N39E032", "N40E044"],
        output_dir=tmp_path / "raw_glo30",
        ledger_path=tmp_path / "dem_ledger.json",
        approve_real_acquisition=False,
    )
    assert res["dry_run"] is True
    assert res["planned_tiles_count"] == 2
    assert res["ledger"]["total_new_transfer_bytes"] == 0
    assert res["ledger"]["glo90_fallback_allowed"] is False
    assert res["ledger"]["tls_verify_enforced"] is True
    assert res["ledger"]["max_new_transfer_bytes"] == DEM_NEW_TRANSFER_CAP_BYTES


def test_terrain_features_flat_and_tilted_planes() -> None:
    # 1. Perfectly flat surface -> slope=0, aspect=NaN, curvatures=NaN, TRI=0
    flat = np.full((12, 12), 500.0, dtype=np.float32)
    res_flat = compute_tile_terrain_features(flat, lat_center_deg=39.0)
    s_flat = res_flat["summary"]
    assert s_flat["slope_deg"]["max"] == 0.0
    assert s_flat["aspect_deg"]["valid_px"] == 0
    assert s_flat["profile_curvature_inv_m"]["valid_px"] == 0
    assert s_flat["plan_curvature_inv_m"]["valid_px"] == 0
    assert s_flat["tri_m"]["max"] == 0.0
    assert s_flat["seam_and_edge_qa"]["edge_nodata_pixels"] == 0

    # 2. Constant south-facing ramp: z increases northward (row 0 highest)
    dy = 111_132.92 / 3600.0
    rows = np.arange(20, dtype=np.float32)[:, None]
    # slope = 45 deg => dz/dy = 1.0 => elevation drops by dy per row going south
    ramp = (1000.0 - rows * dy) * np.ones((20, 20), dtype=np.float32)
    res_ramp = compute_tile_terrain_features(ramp, lat_center_deg=39.0)
    s_ramp = res_ramp["summary"]
    assert math.isclose(s_ramp["slope_deg"]["mean"], 45.0, abs_tol=0.1)
    assert s_ramp["tri_m"]["mean"] > 0.0
    assert s_ramp["twi_local_proxy"]["valid_px"] == 18 * 18


def test_province_coverage_recomputation() -> None:
    req = {
        "Ankara": ["N39E032", "N40E032"],
        "Konya": ["N37E032", "N38E032"],
        "Mardin": ["N37E040"],
    }
    cov_partial = compute_province_coverage(req, {"N39E032", "N40E032", "N37E032"})
    assert cov_partial["full_coverage_count"] == 1
    assert cov_partial["partial_coverage_count"] == 1
    assert cov_partial["no_coverage_count"] == 1

    cov_full = compute_province_coverage(
        req, {"N39E032", "N40E032", "N37E032", "N38E032", "N37E040"}
    )
    assert cov_full["full_coverage_count"] == 3
    assert cov_full["partial_coverage_count"] == 0
    assert cov_full["no_coverage_count"] == 0


def test_wildfire_r3_user_provided_evidence_invariants() -> None:
    ev = WF_DATASET_R3_USER_EVIDENCE
    assert ev["evidence_classification"] == "USER_PROVIDED_KAGGLE_EXECUTION_EVIDENCE"
    assert ev["drive_files_independently_verified"] is False
    assert ev["pr69_modified"] is False
    assert ev["drive_archive_modified"] is False
    assert ev["notebook_rerun"] is False
    assert ev["raw_viirs_redownload_bytes"] == 0
    assert ev["model_trained"] is False
    assert ev["readiness_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    assert ev["viirs_pairs_processed"] == 8189
    assert ev["partitions_completed"] == 36
    assert (
        ev["positive_labels"]
        + ev["valid_negative_labels"]
        + ev["ambiguous_or_excluded_labels"]
        == ev["unique_samples"]
        == 227168
    )
    splits = ev["split_counts"]
    assert (
        splits["train"]
        + splits["validation"]
        + splits["test"]
        + splits["spatial_holdout"]
        == 227168
    )
    assert all(v == 0 for v in ev["leakage_checks"].values())


def test_eight_hazard_readiness_matrix_scientific_separation() -> None:
    matrix = build_eight_hazard_readiness_matrix(
        era5_completed_packages=1,
        era5_total_packages=105,
        dem_verified_tiles=118,
        dem_total_tiles=118,
        dem_full_provinces=81,
    )
    hazards = {row["hazard"] for row in matrix}
    assert hazards == {
        "Deprem",
        "Sel ve Taşkın",
        "Heyelan",
        "Meteoroloji",
        "Kuraklık",
        "Çığ",
        "Tsunami",
        "Orman Yangını",
    }
    by_id = {row["product_id"]: row for row in matrix}
    # Earthquake exact prediction strictly excluded
    assert by_id["EQ-P5/P6"]["ready_for_training"] is False
    assert by_id["EQ-P5/P6"]["model_type"] == "SCIENTIFICALLY_UNSUPPORTED"
    # Tsunami inundation blocked even with 118/118 DEM
    assert by_id["TS-P3"]["ready_for_training"] is False
    # MET-P1 NOT ready until 105/105 ERA5 completed
    assert by_id["MET-P1"]["ready_for_training"] is False
    # Wildfire WF-P1 preserved as REVIEW_REQUIRED_WITH_LIMITATIONS (not auto-ready)
    assert by_id["WF-P1"]["ready_for_training"] is False
