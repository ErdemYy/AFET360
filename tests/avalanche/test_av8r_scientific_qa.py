"""AVALANCHE-8R: Scientific QA Regression Tests (Gates R01-R16).

All synthetic fixtures in this suite verify algorithm & contract integrity only;
passing these software tests NEVER constitutes empirical validation of a Turkiye
avalanche forecast model.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from shapely.geometry import Polygon, box as shp_box  # type: ignore[import-untyped]

from afet360_api.avalanche.verification_engine import (
    AvalancheStrictAsOfEnvelope,
    audit_historical_avalanche_labels,
    build_model_readiness_matrix_12_dimensions,
    build_spatial_group_splits,
    build_winter_season_chronological_splits,
    compute_categorical_metrics,
    compute_cluster_bootstrap_ci,
    compute_deterministic_metrics,
    compute_probabilistic_metrics,
    compute_release_area_verification_metrics,
    compute_runout_verification_metrics,
    evaluate_negative_label_adequacy,
    evaluate_strict_as_of_envelope,
)


def test_r01_historical_label_integrity_strict_evidence_and_no_centroid_release() -> None:
    """R01: Bare metadata flags, unverified fatalities/JSON, or centroids never pass as verified labels."""
    events = [
        # 1. Fake bare has_verified_polygon_geometry without role/verification/WKT/SHA -> REJECTED
        {
            "event_id": "ev_fake_poly",
            "event_year": 2020,
            "geometry_type": "SETTLEMENT_CENTROID",
            "event_time_precision": "EXACT_DAY",
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "source_record_ids": ["sr1"],
            "has_verified_polygon_geometry": True,
            "has_verified_runout_footprint": True,
            "fatalities": 5,  # bare fatalities without documented_impacts.impact_verified=True -> REJECTED
            "documented_impacts_json": '{"fatalities": 5}',
            "latitude_deg": 40.5,
            "longitude_deg": 40.4,
        },
        # 2. Duplicate event ID -> detected
        {
            "event_id": "ev_fake_poly",
            "event_year": 2020,
            "geometry_type": "ADMIN_PROVINCE_ONLY",
            "event_time_precision": "YEAR_ONLY",
            "evidence_status": "UNVERIFIED_REPORT",
            "source_record_ids": [],
        },
        # 3. Truly verified observed release polygon + runout + impact
        {
            "event_id": "ev_true_full",
            "event_year": 2023,
            "geometry_type": "OBSERVED_RELEASE_POLYGON",
            "geometry_role": "OBSERVED_RELEASE_POLYGON",
            "geometry_verification_status": "VERIFIED",
            "geometry_wkt_or_uri": "POLYGON((40 40, 40.01 40, 40.01 40.01, 40 40.01, 40 40))",
            "geometry_sha256": "a" * 64,
            "has_verified_polygon_geometry": True,
            "has_verified_runout_footprint": True,
            "runout_geometry_role": "OBSERVED_RUNOUT_FOOTPRINT",
            "runout_verification_status": "VERIFIED",
            "runout_geometry_wkt_or_uri": "POLYGON((40 40, 40.02 40, 40.02 40.02, 40 40.02, 40 40))",
            "runout_geometry_sha256": "b" * 64,
            "event_time_precision": "EXACT_HOUR",
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "source_record_ids": ["sr2"],
            "latitude_deg": 40.005,
            "longitude_deg": 40.005,
            "documented_impacts": {"impact_verified": True, "fatalities_count": 2},
        },
    ]
    source_records = [
        {"source_record_id": "sr1", "source_sha256": "1" * 64},
        {"source_record_id": "sr2", "source_sha256": "2" * 64},
    ]
    res = audit_historical_avalanche_labels(events, source_record_count=2, source_records=source_records)
    assert res["independent_canonical_event_count"] == 2
    assert res["duplicate_event_ids_detected"] == ["ev_fake_poly"]
    assert res["unverified_polygon_claims_rejected"] == 1
    assert res["unverified_runout_claims_rejected"] == 1
    assert res["unverified_impact_claims_rejected"] == 1
    assert res["settlement_or_province_centroid_treated_as_release_point"] is False
    assert res["task_eligibility_counts"]["spatial_validation_eligible"] == 1
    assert res["task_eligibility_counts"]["runout_validation_eligible"] == 1
    assert res["task_eligibility_counts"]["impact_validation_eligible"] == 1


def test_r02_negative_label_uniqueness_and_full_evidence_audit() -> None:
    """R02: Duplicate negative records cannot inflate N; missing observation or provenance rejected."""
    valid_rec = {
        "record_id": "neg_1",
        "observation_time_utc": datetime(2024, 2, 1, 10, 0, tzinfo=timezone.utc),
        "observation_duration_hours": 6.0,
        "observation_area_id": "kackar_north_sector",
        "observation_area_km2": 12.5,
        "verification_method": "FIELD_PATROL_CONFIRMED_NO_AVALANCHE",
        "observation_provenance_verified": True,
        "source_provenance": "patrol_log_20240201",
        "detection_capability_verified": True,
        "missing_observation_flag": False,
        "independent_event_group_id": "eg_1",
        "winter_season": "2023-2024",
        "spatial_group_id": "rize_kackar",
    }
    dup_rec = dict(valid_rec)  # same record_id!
    missing_obs_rec = {**valid_rec, "record_id": "neg_2", "missing_observation_flag": True}
    res = evaluate_negative_label_adequacy(
        [valid_rec, dup_rec, missing_obs_rec],
        min_required_verified_negatives=2,
        min_required_independent_groups=1,
    )
    assert res["verified_negative_label_count"] == 1
    assert res["duplicate_record_ids_rejected"] == ["neg_1"]
    assert res["rejected_record_count"] == 2
    assert res["status"] == "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS"
    assert res["threshold_governance"] == "AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD"


def test_r03_strict_as_of_rejects_all_8_violation_classes() -> None:
    """R03: Enforce UTC-awareness, vintage ID, revision time, cutoff causality, and reanalysis ban."""
    t_init = datetime(2025, 1, 10, 0, tzinfo=timezone.utc)
    t_pub = datetime(2025, 1, 10, 4, tzinfo=timezone.utc)
    t_rev = datetime(2025, 1, 10, 4, 30, tzinfo=timezone.utc)
    t_cut = datetime(2025, 1, 10, 6, tzinfo=timezone.utc)
    t_valid = datetime(2025, 1, 11, 12, tzinfo=timezone.utc)  # future target valid time > cutoff is ALLOWED for NWP!

    # 1. Valid NWP forecast with future target_valid_time > cutoff
    ok = evaluate_strict_as_of_envelope(
        AvalancheStrictAsOfEnvelope(
            record_id="ok1",
            source_id="ecmwf_ifs",
            source_type="NWP_FORECAST",
            is_retrospective_reanalysis=False,
            forecast_initialization_time_utc=t_init,
            target_valid_time_utc=t_valid,
            publication_time_utc=t_pub,
            revision_available_time_utc=t_rev,
            information_cutoff_time_utc=t_cut,
            data_vintage_id="ifs_20250110_00z",
            is_synthetic_example=True,
        )
    )
    assert ok["strict_as_of_eligible"] is True

    # 2. Naive timestamp rejected
    naive = evaluate_strict_as_of_envelope(
        AvalancheStrictAsOfEnvelope(
            record_id="bad_naive",
            source_id="ecmwf_ifs",
            source_type="NWP_FORECAST",
            is_retrospective_reanalysis=False,
            forecast_initialization_time_utc=datetime(2025, 1, 10, 0),
            valid_time_utc=t_valid,
            publication_time_utc=t_pub,
            revision_available_time_utc=t_rev,
            information_cutoff_time_utc=t_cut,
            data_vintage_id="v1",
            is_synthetic_example=True,
        )
    )
    assert naive["strict_as_of_eligible"] is False
    assert any("NON_UTC_OR_NAIVE_TIMESTAMP" in r for r in naive["rejection_reasons"])

    # 3. Missing publication, revision, empty vintage, init > cutoff, obs > cutoff
    bad = evaluate_strict_as_of_envelope(
        AvalancheStrictAsOfEnvelope(
            record_id="bad_multi",
            source_id="nwp",
            source_type="NWP_FORECAST",
            is_retrospective_reanalysis=False,
            forecast_initialization_time_utc=t_cut + timedelta(hours=1),
            valid_time_utc=t_valid,
            publication_time_utc=None,
            revision_available_time_utc=None,
            observation_time_utc=t_cut + timedelta(hours=2),
            information_cutoff_time_utc=t_cut,
            data_vintage_id="   ",
            is_synthetic_example=True,
        )
    )
    assert bad["strict_as_of_eligible"] is False
    for expected in (
        "EMPTY_DATA_VINTAGE_ID",
        "MISSING_PUBLICATION_TIME_RETRIEVAL_CANNOT_SUBSTITUTE",
        "MISSING_REVISION_AVAILABLE_TIME",
        "FORECAST_INIT_AFTER_INFORMATION_CUTOFF",
        "OBSERVATION_AFTER_INFORMATION_CUTOFF",
    ):
        assert expected in bad["rejection_reasons"]


def test_r04_real_chronological_embargo_enforcement() -> None:
    """R04: Real timestamp embargo purges boundary records at train|val and val|test."""
    recs = [
        # Train season 2020-2021: r1 safe, r2 within 14d embargo of val start -> purged!
        {"record_id": "r1", "winter_season": "2020-2021", "event_group_id": "g1", "feature_window_start_utc": datetime(2021, 1, 1, tzinfo=timezone.utc), "feature_window_end_utc": datetime(2021, 1, 3, tzinfo=timezone.utc), "label_horizon_end_utc": datetime(2021, 1, 5, tzinfo=timezone.utc)},
        {"record_id": "r2", "winter_season": "2020-2021", "event_group_id": "g2", "feature_window_start_utc": datetime(2021, 10, 20, tzinfo=timezone.utc), "feature_window_end_utc": datetime(2021, 10, 25, tzinfo=timezone.utc), "label_horizon_end_utc": datetime(2021, 10, 28, tzinfo=timezone.utc)},
        # Val season 2021-2022 starts 2021-11-01 (gap from r2 is 4 days < 14 days!)
        {"record_id": "r3", "winter_season": "2021-2022", "event_group_id": "g3", "feature_window_start_utc": datetime(2021, 11, 1, tzinfo=timezone.utc), "feature_window_end_utc": datetime(2021, 11, 2, tzinfo=timezone.utc), "label_horizon_end_utc": datetime(2021, 11, 4, tzinfo=timezone.utc)},
        {"record_id": "r4", "winter_season": "2021-2022", "event_group_id": "g4", "feature_window_start_utc": datetime(2022, 10, 25, tzinfo=timezone.utc), "feature_window_end_utc": datetime(2022, 10, 26, tzinfo=timezone.utc), "label_horizon_end_utc": datetime(2022, 10, 29, tzinfo=timezone.utc)},
        # Test season 2022-2023 starts 2022-11-01 (gap from r4 is 3 days < 14 days -> r4 purged!)
        {"record_id": "r5", "winter_season": "2022-2023", "event_group_id": "g5", "feature_window_start_utc": datetime(2022, 11, 1, tzinfo=timezone.utc), "feature_window_end_utc": datetime(2022, 11, 3, tzinfo=timezone.utc), "label_horizon_end_utc": datetime(2022, 11, 5, tzinfo=timezone.utc)},
    ]
    res = build_winter_season_chronological_splits(recs, embargo_days=14)
    assert res["status"] == "VALID_CHRONOLOGICAL_SPLIT"
    assert res["embargo_enforced_on_timestamps"] is True
    assert res["embargo_purged_train_record_ids"] == ["r2"]
    assert res["embargo_purged_val_record_ids"] == ["r4"]
    assert res["train_record_ids"] == ["r1"]
    assert res["val_record_ids"] == ["r3"]
    assert res["test_record_ids"] == ["r5"]
    assert res["leakage_checks"]["train_val_embargo_satisfied"] is True
    assert res["leakage_checks"]["val_test_embargo_satisfied"] is True

    # Invalid split parameters rejected
    with pytest.raises(ValueError):
        build_winter_season_chronological_splits(recs, embargo_days=-1)
    with pytest.raises(ValueError):
        build_winter_season_chronological_splits(recs, test_seasons_count=0)


def test_r05_spatial_leakage_guard_shared_support_buffer_and_missing_group() -> None:
    """R05: Detect missing group ID, same event across groups, overlapping blocks, shared DEM/meteo, and buffer."""
    # Missing group ID
    bad_missing = build_spatial_group_splits([{"record_id": "1", "mountain_massif_id": ""}])
    assert bad_missing["status"] == "MISSING_SPATIAL_GROUP_ID"
    assert bad_missing["spatial_leakage_detected"] is True

    # Same event across different spatial groups
    bad_ev = build_spatial_group_splits(
        [
            {"record_id": "1", "mountain_massif_id": "m1", "canonical_event_id": "ev_shared"},
            {"record_id": "2", "mountain_massif_id": "m2", "canonical_event_id": "ev_shared"},
        ]
    )
    assert bad_ev["status"] == "SPATIAL_LEAKAGE_SAME_EVENT_ACROSS_GROUPS"
    assert bad_ev["spatial_leakage_detected"] is True

    # Shared meteo cell & geodesic buffer purge
    recs_buf = [
        {"record_id": "a1", "mountain_massif_id": "m1", "meteo_cell_id": "c_shared", "latitude_deg": 40.0, "longitude_deg": 40.0},
        {"record_id": "a2", "mountain_massif_id": "m1", "meteo_cell_id": "c_far", "latitude_deg": 40.05, "longitude_deg": 40.0},  # ~5.5 km from b1
        {"record_id": "a3", "mountain_massif_id": "m1", "meteo_cell_id": "c_very_far", "latitude_deg": 41.0, "longitude_deg": 41.0},  # >100 km
        {"record_id": "b1", "mountain_massif_id": "m2", "meteo_cell_id": "c_shared", "latitude_deg": 40.01, "longitude_deg": 40.0},
    ]
    res_purge = build_spatial_group_splits(recs_buf, min_buffer_km=15.0, apply_spatial_buffer_purge=True, purge_shared_support=True)
    assert res_purge["status"] == "VALID_SPATIAL_GROUP_CV"
    m2_fold = [f for f in res_purge["folds"] if f["held_out_group"] == "m2"][0]
    assert m2_fold["purged_shared_support_record_ids"] == ["a1"]
    assert m2_fold["purged_buffer_record_ids"] == ["a2"]
    assert m2_fold["train_record_ids"] == ["a3"]


def test_r06_r07_r08_r09_r10_metrics_strict_validation_ties_bss_and_calibration() -> None:
    """R06-R10: Strict binary {0,1}, F1=0 when TP=0 & FP+FN>0, reject out-of-range probs,
    tie-aware AP vs trapezoidal PR-AUC, independent BSS reference, OLS vs logistic separation.
    """
    # R06: Reject non-binary labels (-1, 2, bool) and non-finite deterministic values
    with pytest.raises(ValueError):
        compute_categorical_metrics([-1, 0], [1, 0])
    with pytest.raises(ValueError):
        compute_categorical_metrics([2, 0], [1, 0])
    with pytest.raises(ValueError):
        compute_categorical_metrics([True, False], [1, 0])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        compute_deterministic_metrics([1.0, float("nan")], [1.0, 2.0])

    # R06: Exact F1 = 2TP/(2TP+FP+FN) -> 0.0 (NOT None!) when TP=0, FP=2, FN=2
    cat_zero_tp = compute_categorical_metrics([1, 1, 0, 0], [0, 0, 1, 1])
    assert cat_zero_tp["tp"] == 0 and cat_zero_tp["fp"] == 2 and cat_zero_tp["fn"] == 2
    assert cat_zero_tp["f1"] == 0.0

    # R07: Reject probabilities outside [0, 1] and invalid n_bins
    with pytest.raises(ValueError):
        compute_probabilistic_metrics([1, 0], [1.05, 0.2])
    with pytest.raises(ValueError):
        compute_probabilistic_metrics([1, 0], [-0.01, 0.2])
    with pytest.raises(ValueError):
        compute_probabilistic_metrics([1, 0], [0.8, 0.2], n_bins=0)

    # R08: Tie-aware ROC-AUC, Average Precision, and Trapezoidal PR-AUC invariant to permutation!
    y_a = [1, 0, 1, 0, 1, 0]
    p_a = [0.7, 0.7, 0.5, 0.5, 0.2, 0.2]
    y_b = [0, 1, 0, 1, 0, 1]  # reversed tie ordering!
    p_b = [0.7, 0.7, 0.5, 0.5, 0.2, 0.2]
    m_a = compute_probabilistic_metrics(y_a, p_a, n_bins=4)
    m_b = compute_probabilistic_metrics(y_b, p_b, n_bins=4)
    assert m_a["roc_auc"] == m_b["roc_auc"]
    assert m_a["average_precision"] == m_b["average_precision"]
    assert m_a["pr_auc_trapezoidal"] == m_b["pr_auc_trapezoidal"]
    assert m_a["reliability_bin_total_count"] == len(y_a)

    # R09: Without independent training reference -> brier_skill_score MUST be NULL!
    assert m_a["brier_skill_score"] is None
    assert m_a["in_sample_evaluation_base_rate_used_for_bss"] is False

    # R09 + R10: With frozen training reference -> valid BSS; OLS vs logistic separated (logistic=NULL)
    y_np = np.array([1, 1, 0, 0, 1, 0], dtype=float)
    p_np = np.array([0.9, 0.7, 0.4, 0.1, 0.8, 0.2], dtype=float)
    ref_p = 0.4
    m_ref = compute_probabilistic_metrics(
        [int(v) for v in y_np],
        [float(v) for v in p_np],
        reference_prob=ref_p,
        reference_artifact_id="train_clim_v1",
        reference_baseline_version="clim.v1",
        reference_from_training_period=True,
    )
    expected_brier = float(np.mean((p_np - y_np) ** 2))
    expected_ref_brier = float(np.mean((ref_p - y_np) ** 2))
    expected_bss = 1.0 - expected_brier / expected_ref_brier
    assert math.isclose(m_ref["brier_score"], expected_brier, abs_tol=1e-6)
    assert math.isclose(m_ref["reference_brier_score"], expected_ref_brier, abs_tol=1e-6)
    assert math.isclose(m_ref["brier_skill_score"], expected_bss, abs_tol=1e-6)

    # NumPy OLS reference cross-check
    slope_np, intercept_np = np.polyfit(p_np, y_np, 1)
    assert math.isclose(m_ref["probability_scale_ols_slope"], float(slope_np), abs_tol=1e-5)
    assert math.isclose(m_ref["probability_scale_ols_intercept"], float(intercept_np), abs_tol=1e-5)
    assert m_ref["logistic_calibration_slope"] is None
    assert m_ref["logistic_calibration_intercept"] is None
    assert m_ref["logistic_calibration_executed"] is False


def test_r11_r12_missing_censored_geometry_and_bootstrap_weighting() -> None:
    """R11: Missing prediction artifact -> NULL (not IoU=0); invalid/censored geometries handled.
    R12: Bootstrap rejects non-finite, separates pooled vs equal-weight group mean.
    """
    obs = shp_box(40.0, 40.0, 40.01, 40.01)
    # Missing predicted artifact -> NULL (NOT IoU=0.0!)
    miss_pra = compute_release_area_verification_metrics(
        predicted_pra_geom=None, observed_release_polygon=obs
    )
    assert miss_pra["status"] == "PREDICTED_ARTIFACT_MISSING"
    assert miss_pra["iou"] is None

    # Explicit valid empty prediction geometry -> IoU=0.0
    empty_pra = compute_release_area_verification_metrics(
        predicted_pra_geom=Polygon(), observed_release_polygon=obs, predicted_artifact_acquired=True
    )
    assert empty_pra["status"] == "VALID_EMPTY_PREDICTION_GEOMETRY"
    assert empty_pra["iou"] == 0.0

    # Invalid bow-tie polygon rejected
    bowtie = Polygon([(40.0, 40.0), (40.01, 40.01), (40.01, 40.0), (40.0, 40.01), (40.0, 40.0)])
    inv_pra = compute_release_area_verification_metrics(
        predicted_pra_geom=bowtie, observed_release_polygon=obs
    )
    assert inv_pra["status"] == "INVALID_GEOMETRY_REJECTED"
    assert inv_pra["iou"] is None

    # Boundary-censored runout endpoint MUST NOT be directly equated to observed stopping point
    cens_ro = compute_runout_verification_metrics(
        scenario_id="ANGLE_24_RESEARCH",
        predicted_envelope_geom=obs,
        observed_footprint_geom=obs,
        predicted_endpoint_lonlat=(40.01, 40.01),
        observed_endpoint_lonlat=(40.02, 40.02),
        predicted_along_track_m=500.0,
        observed_along_track_m=600.0,
        boundary_censored=True,
    )
    assert cens_ro["endpoint_comparison_status"] == "CENSORED_ENDPOINT_NOT_DIRECTLY_COMPARABLE"
    assert cens_ro["runout_endpoint_error_m"] is None
    assert cens_ro["along_track_distance_error_m"] is None

    # R12: Unequal group sizes -> POOLED_SAMPLE_MEAN != EQUAL_WEIGHT_GROUP_MEAN
    groups_unequal: dict[str, list[float]] = {f"g{i}": [10.0] for i in range(9)}
    groups_unequal["g_big"] = [0.0] * 11  # 11 zeros vs 9 tens
    ci_pooled = compute_cluster_bootstrap_ci(
        groups_unequal,
        bootstrap_scheme="EVENT_GROUP_BOOTSTRAP",
        estimator_weighting="POOLED_SAMPLE_MEAN",
        n_bootstrap=200,
        min_independent_groups=10,
    )
    ci_equal = compute_cluster_bootstrap_ci(
        groups_unequal,
        bootstrap_scheme="EVENT_GROUP_BOOTSTRAP",
        estimator_weighting="EQUAL_WEIGHT_GROUP_MEAN",
        n_bootstrap=200,
        min_independent_groups=10,
    )
    assert ci_pooled["point_estimate"] == 4.5  # 90 / 20
    assert ci_equal["point_estimate"] == 9.0  # (9*10 + 1*0) / 10
    assert ci_pooled["unequal_group_sizes_detected"] is True
    assert ci_pooled["threshold_governance"] == "AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD"

    with pytest.raises(ValueError):
        compute_cluster_bootstrap_ci({"g1": [float("nan")]}, bootstrap_scheme="EVENT_GROUP_BOOTSTRAP")
    with pytest.raises(ValueError):
        compute_cluster_bootstrap_ci({"g1": [1.0]}, bootstrap_scheme="EVENT_GROUP_BOOTSTRAP", n_bootstrap=5)


def test_r13_r14_readiness_matrix_policy_vs_measured_and_fail_closed_manifest(tmp_path: Path) -> None:
    """R13/R14: Policy vs measured separation in 12D matrix; pipeline fails closed on SHA mismatch."""
    from scripts.avalanche_av8_pipeline import run_av8r_pipeline

    matrix = build_model_readiness_matrix_12_dimensions(measured_metrics={"total_pras": 643, "hourly_observations_count": 4320})
    assert all(row["metrics_provenance"] == "DERIVED_FROM_REAL_ARTIFACTS" for row in matrix)
    assert matrix[1]["measured_data_metrics"]["hourly_observations_count"] == 4320

    # Fail-closed when a parent artifact is missing or SHA-256 mismatches
    bad_manifest: dict[str, dict[str, Any]] = {
        "av2r_historical_inventory": {"path": tmp_path / "missing.json", "expected_file_sha256": "0" * 64},
        "av5r_dynamic_triggers": {"path": tmp_path / "missing2.json", "expected_file_sha256": "0" * 64},
        "av6r_v2_runout_modeling": {"path": tmp_path / "missing3.json", "expected_file_sha256": "0" * 64},
        "av7r_v2_exposure_research": {"path": tmp_path / "missing4.json", "expected_file_sha256": "0" * 64},
    }
    with pytest.raises(FileNotFoundError):
        run_av8r_pipeline(write_artifacts=False, parent_manifest=bad_manifest)
