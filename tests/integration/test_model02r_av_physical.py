"""Integration tests for MODEL-02R-AV (AV-P1 physical susceptibility & AV-6R V2 runout audit)
and the MODEL-02R-TS linear-scope wetting/drying benchmark classification.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.afet360_training.avalanche_physical import (
    audit_av6r_v2_runout_scenarios,
    run_av_p1_real_study,
    run_av_p1_synthetic_pra_benchmark,
)
from scripts.afet360_training.contracts import ExecutionMode
from scripts.afet360_training.tsunami_physical import (
    run_lswe_convergence_and_reflection_benchmarks,
)


def _write_synthetic_avalanche_archives(base_dir: Path) -> dict[str, Path]:
    """Create minimal offline AV-4R..AV-8R JSON archives for deterministic CI execution."""
    av4_root = base_dir / "av4"
    av5_root = base_dir / "av5"
    av6_root = base_dir / "av6"
    av7_root = base_dir / "av7"
    av8_root = base_dir / "av8"
    for root in (av4_root, av5_root, av6_root, av7_root, av8_root):
        root.mkdir(parents=True, exist_ok=True)

    av4_payload: dict[str, Any] = {
        "polygon_distribution": {
            "total_candidates": 643,
            "touches_pilot_aoi_boundary_count": 108,
            "touches_dem_tile_boundary_count": 0,
            "polygon_geodesic_area_total_km2": 233.3564,
        },
        "national_coverage_summary": {
            "full_input_coverage_pct": 14.48,
            "unassessed_pct": 85.52,
        },
    }
    av5_crosswalk: dict[str, Any] = {"pra_count": 643, "weather_source": "ERA5_MONTHLY"}
    av5_triggers: dict[str, Any] = {"daily_snowpack_stratigraphy_available": False}
    av6_payload: dict[str, Any] = {
        "starting_zone_integrity": {
            "total_pra_candidates": 643,
            "complete_interior_eligible_count": 535,
            "boundary_censored_sensitivity_only_count": 108,
        },
        "routing_summary": {
            "total_routed_tracks": 643,
            "total_scenario_envelopes": 2572,
            "monotonicity_violations": 0,
            "disconnected_envelope_count": 0,
            "track_boundary_censored_count": 0,
            "hit_dem_tile_boundary_count": 0,
            "beta_point_found_count": 632,
        },
        "national_scenario_totals_no_double_counting": {
            "ANGLE_28_RESEARCH": {
                "alpha_angle_deg": 28.0,
                "calibration_status": "UNCALIBRATED_RESEARCH_SCENARIO",
                "complete_interior_dissolved_union_km2": 7.9095,
                "all_dissolved_union_km2": 12.5294,
                "all_overlap_removed_km2": 0.0839,
            },
            "ANGLE_24_RESEARCH": {
                "alpha_angle_deg": 24.0,
                "calibration_status": "UNCALIBRATED_RESEARCH_SCENARIO",
                "complete_interior_dissolved_union_km2": 17.6066,
                "all_dissolved_union_km2": 25.4764,
                "all_overlap_removed_km2": 2.1264,
            },
            "ANGLE_20_RESEARCH": {
                "alpha_angle_deg": 20.0,
                "calibration_status": "UNCALIBRATED_RESEARCH_SCENARIO",
                "complete_interior_dissolved_union_km2": 28.5739,
                "all_dissolved_union_km2": 39.2412,
                "all_overlap_removed_km2": 10.177,
            },
            "ANGLE_18_RESEARCH": {
                "alpha_angle_deg": 18.0,
                "calibration_status": "UNCALIBRATED_RESEARCH_SCENARIO",
                "complete_interior_dissolved_union_km2": 34.1024,
                "all_dissolved_union_km2": 45.8189,
                "all_overlap_removed_km2": 17.1776,
            },
        },
        "dynamic_solver_feasibility": {
            "solver_status": "DYNAMIC_SOLVER_NOT_RUN",
            "solver": "AvaFrame com1DFA",
        },
    }
    av7_payload: dict[str, Any] = {"exposure_scope": "PILOT_RESEARCH_ONLY"}
    av8_payload: dict[str, Any] = {
        "trainable_historical_events": 0,
        "immutable_statuses": {
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_avalanche_warning": False,
            "validated_runout_prediction": False,
            "official_avalanche_hazard_zone": False,
            "official_evacuation_zone": False,
            "casualty_prediction_active": False,
        },
    }

    (av4_root / "av4r_pra_susceptibility_summary.json").write_text(
        json.dumps(av4_payload), encoding="utf-8"
    )
    (av5_root / "av5r_full_pra_weather_crosswalk.json").write_text(
        json.dumps(av5_crosswalk), encoding="utf-8"
    )
    (av5_root / "av5r_dynamic_triggers_summary.json").write_text(
        json.dumps(av5_triggers), encoding="utf-8"
    )
    (av6_root / "av6r_v2_runout_modeling_summary.json").write_text(
        json.dumps(av6_payload), encoding="utf-8"
    )
    (av7_root / "av7r_v2_exposure_research_summary.json").write_text(
        json.dumps(av7_payload), encoding="utf-8"
    )
    (av8_root / "av8r_v2_model_verification_summary.json").write_text(
        json.dumps(av8_payload), encoding="utf-8"
    )
    return {
        "av4_root": av4_root,
        "av5_root": av5_root,
        "av6_root": av6_root,
        "av7_root": av7_root,
        "av8_root": av8_root,
    }


def test_av_p1_synthetic_pra_benchmark_passes_all_physical_gates() -> None:
    bench = run_av_p1_synthetic_pra_benchmark()
    assert bench["benchmark_type"] == "SYNTHETIC_TOPOGRAPHIC_RIDGE_SEPARATE_FROM_REAL_PILOTS"
    assert bench["flat_and_cliff_gate_passed"] is True
    assert bench["forest_suppression_passed"] is True
    assert bench["threshold_monotonicity_passed"] is True
    assert bench["all_checks_passed"] is True


def test_av6r_v2_runout_audit_enforces_monotonicity_and_non_calibration(tmp_path: Path) -> None:
    roots = _write_synthetic_avalanche_archives(tmp_path)
    av6_payload = json.loads(
        (roots["av6_root"] / "av6r_v2_runout_modeling_summary.json").read_text(encoding="utf-8")
    )
    audit = audit_av6r_v2_runout_scenarios(av6_payload)
    assert audit["total_pra_candidates"] == 643
    assert audit["complete_interior_eligible_count"] == 535
    assert audit["boundary_censored_sensitivity_only_count"] == 108
    assert audit["strictly_monotonic_interior_area"] is True
    assert audit["strictly_monotonic_all_area"] is True
    assert audit["monotonicity_violations_reported"] == 0
    assert audit["disconnected_envelope_count"] == 0
    assert audit["dynamic_solver_status"] == "DYNAMIC_SOLVER_NOT_RUN"
    assert audit["foreign_alpha_beta_calibrated_for_turkiye"] is False


def test_av_p1_precheck_only_blocks_execution(tmp_path: Path) -> None:
    roots = _write_synthetic_avalanche_archives(tmp_path)
    res = run_av_p1_real_study(
        work_dir=tmp_path / "work",
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
        **roots,
    )
    assert res["status"] == "PRECHECK_ONLY_NO_EXECUTION"
    assert res["precheck"]["forecast_active"] is False
    assert res["precheck"]["official_warning"] is False
    assert res["precheck"]["lightgbm_blocked"] is True


def test_av_p1_training_approved_roundtrip_and_boundaries(tmp_path: Path) -> None:
    roots = _write_synthetic_avalanche_archives(tmp_path)
    res = run_av_p1_real_study(
        work_dir=tmp_path / "work",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
        **roots,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["classification"] == "PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT"
    assert len(res["artifact_sha256"]) == 64
    assert res["peak_rss_mib"] > 0.0

    sr = res["study_report"]
    assert sr["is_supervised_ml"] is False
    assert sr["roundtrip_max_abs_diff"] <= 1e-6
    assert sr["synthetic_benchmark"]["all_checks_passed"] is True

    bounds = sr["scientific_boundaries"]
    assert bounds["calibration_status"] == "NOT_CALIBRATED"
    assert bounds["forecast_active"] is False
    assert bounds["official_warning"] is False
    assert bounds["official_avalanche_warning"] is False
    assert bounds["validated_runout_prediction"] is False
    assert bounds["official_avalanche_hazard_zone"] is False
    assert bounds["official_evacuation_zone"] is False
    assert bounds["casualty_prediction_active"] is False
    assert bounds["negative_label_count"] == 0
    assert bounds["pra_is_observed_release_or_hazard_zone"] is False


def test_tsunami_wetting_drying_benchmark_classified_not_applicable_linear() -> None:
    """Verify the 8th nonlinear wetting/drying benchmark is honestly classified NOT_APPLICABLE (offline CI safe)."""
    bench = run_lswe_convergence_and_reflection_benchmarks()
    ts4 = bench["ts4_eight_benchmarks"]
    assert len(ts4) == 8
    classifications = [b["linear_scope_classification"] for b in ts4]
    assert "NOT_APPLICABLE_OUT_OF_LINEAR_SCOPE" in classifications
    assert classifications.count("APPLICABLE_LINEAR_SOLVER") == 7
