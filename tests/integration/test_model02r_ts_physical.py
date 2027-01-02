"""Physical modeling, convergence, mass/sponge, and boundary tests for MODEL-02R TS-P1/P2."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.registry import PRODUCT_REGISTRY  # noqa: E402
from afet360_training.tsunami_physical import (  # noqa: E402
    run_lswe_convergence_and_reflection_benchmarks,
    run_ts_p1_p2_real_study,
    run_ts_p1_source_study,
)


def test_ts_p1_source_study_analytical_moment_and_sensitivity() -> None:
    sample_scenarios = [
        {
            "scenario_id": "usgs_us7000c7y0_np1_nominal",
            "source_event_id": "usgs_us7000c7y0",
            "event_label": "2020-10-30 Samos-Izmir (Mw 7.0)",
            "nodal_plane": "NP1",
            "strike_deg": 275.93,
            "dip_deg": 29.48,
            "rake_deg": -87.78,
            "depth_top_km": 7.321,
            "fault_length_km": 48.978,
            "fault_width_km": 16.982,
            "uniform_slip_m": 1.5954,
        }
    ]
    res = run_ts_p1_source_study(sample_scenarios)
    assert res["classification"] == "PHYSICAL_MODEL_RESEARCH_ARTIFACT"
    assert len(res["synthetic_analytical_benchmarks"]) >= 5
    assert all(
        str(b.get("status", "")).upper() == "PASS" or bool(b.get("passed"))
        for b in res["synthetic_analytical_benchmarks"]
    )
    sc = res["historical_source_scenarios"][0]
    assert sc["all_finite"] is True
    assert sc["mw_abs_diff"] < 0.01
    # Normal fault (rake ~ -88 deg) produces dominant subsidence (min < 0) and uplift shoulder (max > 0)
    assert sc["seabed_max_subsidence_m"] < 0.0
    assert sc["seabed_max_uplift_m"] > 0.0
    # Kajiura filter attenuates peak extrema
    assert abs(sc["kajiura_eta0_min_m"]) <= abs(sc["seabed_max_subsidence_m"]) + 1e-6
    assert len(res["parameter_sensitivity_samos_np1"]) == 7
    assert len(res["resolution_sensitivity_samos_np1"]) == 3


def test_ts_p2_convergence_mass_conservation_and_sponge_attenuation() -> None:
    bench = run_lswe_convergence_and_reflection_benchmarks()
    conv = bench["grid_and_dt_convergence"]
    assert len(conv) == 4
    for row in conv:
        assert row["termination_status"] == "CONVERGED_STABLE"
        assert float(row["cfl_actual"]) < 0.5
        assert float(row["relative_mass_error"]) < 1e-6

    sponge = bench["boundary_sponge_check"]
    assert sponge["sponge_reduces_artificial_reflection"] is True
    assert float(sponge["sponge_energy_attenuation_pct"]) > 30.0


def test_ts_p1_p2_precheck_only_and_ls_p1_limitations_recorded(tmp_path: Path) -> None:
    pre = run_ts_p1_p2_real_study(
        work_dir=tmp_path / "work_pre",
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_SIMULATION"
    assert pre["precheck"]["forecast_active"] is False
    assert pre["precheck"]["official_warning"] is False

    # Verify LS-P1 5-positive-block & insufficient spatial holdout limitation is registered
    ls_lims = " ".join(PRODUCT_REGISTRY["LS-P1"].limitations)
    assert "5 positive 5 km spatial blocks" in ls_lims
    assert "INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS" in ls_lims
