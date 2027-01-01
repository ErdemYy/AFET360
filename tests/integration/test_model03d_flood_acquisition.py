"""Integration tests for MODEL-03D Flood Data Acquisition, Label Contract, and GloFAS Pilot."""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.flood_data_acquisition import (  # noqa: E402
    SMOKE_TRANSFER_CAP_BYTES,
    TOTAL_TRANSFER_CAP_BYTES,
    FloodLabelClass,
    TransferBudgetLedger,
    evaluate_fl3_adequacy_gates_v2,
    run_glofas_discharge_research_pilot,
    run_model03d_flood_pipeline,
)
from afet360_training.security import SafeArtifactStore  # noqa: E402


def test_transfer_budget_ledger_enforces_smoke_and_total_caps() -> None:
    ledger = TransferBudgetLedger(smoke_cap_bytes=1000, total_cap_bytes=2500)
    assert SMOKE_TRANSFER_CAP_BYTES == 10 * 1024 * 1024
    assert TOTAL_TRANSFER_CAP_BYTES == 50 * 1024 * 1024

    ledger.record(
        source="test_smoke",
        url="https://example.org/smoke",
        size_bytes=600,
        sha256="a" * 64,
        license_name="CC-BY-4.0",
        status="HTTP_200",
        is_smoke=True,
    )
    with pytest.raises(RuntimeError, match="Transfer budget exceeded"):
        ledger.record(
            source="test_smoke_overflow",
            url="https://example.org/smoke2",
            size_bytes=500,
            sha256="b" * 64,
            license_name="CC-BY-4.0",
            status="HTTP_200",
            is_smoke=True,
        )

    ledger.record(
        source="test_pilot",
        url="https://example.org/pilot",
        size_bytes=1800,
        sha256="c" * 64,
        license_name="Copernicus EMS Open",
        status="VERIFIED_DOWNLOAD",
        is_smoke=False,
    )
    with pytest.raises(RuntimeError, match="Transfer budget exceeded"):
        ledger.record(
            source="test_total_overflow",
            url="https://example.org/overflow",
            size_bytes=200,
            sha256="d" * 64,
            license_name="Copernicus EMS Open",
            status="VERIFIED_DOWNLOAD",
            is_smoke=False,
        )

    d = ledger.to_dict()
    assert d["viirs_bytes_downloaded"] == 0
    assert d["dem_bytes_downloaded"] == 0
    assert d["gfs_bytes_downloaded"] == 0
    assert d["total_bytes_used"] == 2400


def test_five_class_flood_label_contract_and_precheck_default(tmp_path: Path) -> None:
    classes = {c.value for c in FloodLabelClass}
    assert classes == {
        "FLOOD_OBSERVED",
        "OBSERVED_NO_FLOOD",
        "OUTSIDE_OBSERVATION_COVERAGE",
        "UNCERTAIN_CLOUD_OR_QUALITY",
        "MODEL_HYDROLOGICAL_THRESHOLD_EXCEEDANCE",
    }
    res = run_model03d_flood_pipeline(work_dir=tmp_path, execution_mode=ExecutionMode.PRECHECK_ONLY)
    assert res["status"] == "PRECHECK_ONLY_NO_EXECUTION"


def test_fl3_adequacy_gates_keep_fl_p1_to_p4_blocked() -> None:
    readiness = evaluate_fl3_adequacy_gates_v2(
        cems_result={
            "acquired_vector_packages": [
                {
                    "layers": {
                        "observedEventA": {"feature_count": 175},
                        "areaOfInterestA": {"geodesic_area_km2": 891.1874},
                    }
                }
            ]
        },
        glofas_result={"pilots": [{"pilot_id": "p1"}, {"pilot_id": "p2"}]},
        ewds_probe={"auth_status": "POLICY_ACCEPTANCE_REQUIRED"},
    )
    assert readiness["supervised_training_permitted"] is False
    assert readiness["national_operational_readiness"] == "BLOCKED"
    assert all(not c["passed"] for c in readiness["criteria"])
    for prod_key in (
        "FL-P1_static_flood_susceptibility_ml",
        "FL-P2_dynamic_flood_occurrence_ml",
        "FL-P3_streamflow_discharge_model",
        "FL-P4_hydraulic_inundation_simulation",
    ):
        assert readiness["products"][prod_key]["status"] == "OPERATIONAL_BLOCKED"


def test_glofas_discharge_pilot_handles_leading_nans_and_roundtrip_parity(tmp_path: Path) -> None:
    # Build synthetic daily series 1995-01-01..2025-12-31 with leading NaNs in 1995-1996
    start = dt.date(1995, 1, 1)
    end = dt.date(2025, 12, 31)
    n_days = (end - start).days + 1
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(n_days)]

    rng = np.random.default_rng(42)
    t_arr = np.arange(n_days, dtype=np.float64)
    seasonal = 20.0 + 10.0 * np.sin(2.0 * np.pi * t_arr / 365.25)
    ar_series = np.zeros(n_days, dtype=np.float64)
    ar_series[0] = seasonal[0]
    for i in range(1, n_days):
        ar_series[i] = max(0.1, 0.85 * ar_series[i - 1] + 0.15 * seasonal[i] + rng.normal(0.0, 1.5))
    # Inject leading NaNs for 1995-1996 (like real Open-Meteo GloFAS v4 archive)
    ar_series[:730] = np.nan

    npz_in = tmp_path / "fixture_glofas.npz"
    SafeArtifactStore.save_npz(
        {
            "pilot_ids": np.array(["pilot-fixture-01"], dtype="U64"),
            "dates_iso": np.array(dates, dtype="U10"),
            "river_discharge_m3s": ar_series.reshape(1, -1),
        },
        npz_in,
    )

    out = run_glofas_discharge_research_pilot(
        glofas_npz_path=npz_in,
        work_dir=tmp_path,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert out["product_class"] == "FL_GLOFAS_PILOT_RESEARCH_ARTIFACT"
    assert out["not_operational_fl_p3"] is True
    assert out["glofas_is_model_reanalysis_not_gauge"] is True
    assert out["calibration_status"] == "NOT_CALIBRATED"
    assert out["forecast_active"] is False
    assert out["official_warning"] is False
    assert out["validated_inundation_prediction"] is False
    assert out["artifact"]["pickle_free"] is True
    assert out["artifact"]["roundtrip_max_abs_diff"] <= 1e-6
    assert len(out["pilot_metrics"]) == 2
    for row in out["pilot_metrics"]:
        assert np.isfinite(row["test_ar_ridge"]["rmse_m3s"])
        assert np.isfinite(row["test_ar_ridge"]["nse"])
