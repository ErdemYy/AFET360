"""Integration tests for MODEL-02R-MET: ERA5 105-package audit, MET-P1 fail-closed gate,
and separated GHCN station-pilot research study (offline CI safe).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
from pathlib import Path

from scripts.afet360_training.contracts import ExecutionMode, ModelLifecycleStatus
from scripts.afet360_training.meteorology_study import (
    audit_era5_105_archive,
    run_met_readiness_and_station_pilot_study,
)
from scripts.afet360_training.registry import evaluate_product_readiness


def _write_synthetic_met_workspace(base_dir: Path) -> tuple[Path, Path, Path]:
    met1_root = base_dir / "met1"
    met3_root = base_dir / "met3"
    met9_root = base_dir / "met9"
    (met1_root / "raw" / "ghcn").mkdir(parents=True, exist_ok=True)
    (met3_root / "ghcn" / "raw").mkdir(parents=True, exist_ok=True)
    met9_root.mkdir(parents=True, exist_ok=True)

    # Synthetic 105-package ERA5 checkpoint matching 3 verified + 1 queued + 101 not submitted
    nat_records = {}
    for yr in range(1991, 2026):
        for var in ("tmax", "tmin", "prcp"):
            pkg_id = f"era5_tr_{var}_{yr}"
            if yr == 1991:
                st = "VERIFIED_COMPLETE"
                req_id = f"req-{var}-1991"
            elif pkg_id == "era5_tr_tmax_1992":
                st = "QUEUED"
                req_id = "a0481472-0bab-40ed-890d-50aa2a7edd5e"
            else:
                st = "NOT_SUBMITTED"
                req_id = None
            nat_records[pkg_id] = {
                "package_id": pkg_id,
                "variable": var,
                "period_label": str(yr),
                "cds_request_id": req_id,
                "request_state": st,
                "actual_bytes": 1_500_000 if st == "VERIFIED_COMPLETE" else 0,
                "expected_time_count": 365,
                "actual_time_count": 365 if st == "VERIFIED_COMPLETE" else 0,
            }
    (met3_root / "era5_acquisition_state.json").write_text(
        json.dumps(
            {
                "smoke_records": {
                    "smoke_tmax": {"request_state": "VERIFIED_COMPLETE"},
                    "smoke_tmin": {"request_state": "VERIFIED_COMPLETE"},
                    "smoke_prcp": {"request_state": "VERIFIED_COMPLETE"},
                },
                "national_records": nat_records,
            }
        ),
        encoding="utf-8",
    )
    (met3_root / "era5_transfer_ledger.json").write_text(
        json.dumps(
            {
                "bytes_by_category": {"era5_core": 4_287_271},
                "max_era5_core_bytes": 1_073_741_824,
            }
        ),
        encoding="utf-8",
    )

    # Synthetic GHCN station CSV covering 1991..2025 with deliberate QC anomalies
    csv_path = met3_root / "ghcn" / "raw" / "TUM00099999.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "STATION",
                "DATE",
                "LATITUDE",
                "LONGITUDE",
                "ELEVATION",
                "NAME",
                "PRCP",
                "PRCP_ATTRIBUTES",
                "TMAX",
                "TMAX_ATTRIBUTES",
                "TMIN",
                "TMIN_ATTRIBUTES",
            ]
        )
        cur = dt.date(1991, 1, 1)
        end = dt.date(2025, 12, 31)
        idx = 0
        while cur <= end:
            doy = cur.timetuple().tm_yday
            seas = 15.0 + 12.0 * math.sin(2.0 * math.pi * (doy - 105) / 365.25)
            tmax_tenths = int(round((seas + 5.0 + (idx % 5) * 0.4) * 10))
            tmin_tenths = int(round((seas - 4.0 + (idx % 3) * 0.3) * 10))
            prcp_tenths = 45 if (idx % 7 == 0) else 0
            # Inject 1 TMIN > TMAX violation and 1 negative PRCP violation to test quarantine
            if cur == dt.date(2000, 6, 15):
                tmin_tenths = tmax_tenths + 50
            if cur == dt.date(2001, 6, 15):
                prcp_tenths = -10
            w.writerow(
                [
                    "TUM00099999",
                    cur.isoformat(),
                    "39.93",
                    "32.85",
                    "890.0",
                    "SYNTH_ANKARA_TEST",
                    str(prcp_tenths),
                    ",,S",
                    str(tmax_tenths),
                    ",,S",
                    str(tmin_tenths),
                    ",,S",
                ]
            )
            cur += dt.timedelta(days=1)
            idx += 1

    return met1_root, met3_root, met9_root


def test_met_p1_national_gate_stays_blocked_at_3_of_105() -> None:
    dec = evaluate_product_readiness("MET-P1", era5_daily_completed=3, era5_daily_required=105)
    assert dec.allowed_to_train is False
    assert dec.status == ModelLifecycleStatus.NOT_READY


def test_era5_105_archive_audit_counts_and_not_ready(tmp_path: Path) -> None:
    _, met3_root, _ = _write_synthetic_met_workspace(tmp_path)
    audit = audit_era5_105_archive(met3_root)
    assert audit["verified_complete_count"] == 3
    assert audit["queued_count"] == 1
    assert audit["not_submitted_count"] == 101
    assert audit["total_national_packages"] == 105
    assert audit["national_met_p1_ready"] is False
    assert audit["archive_status"] == "PARTIAL_IN_PROGRESS_PROVIDER_QUEUE"


def test_met_station_pilot_precheck_only_stops_cleanly(tmp_path: Path) -> None:
    met1_root, met3_root, met9_root = _write_synthetic_met_workspace(tmp_path)
    res = run_met_readiness_and_station_pilot_study(
        work_dir=tmp_path / "work",
        met1_root=met1_root,
        met3_root=met3_root,
        met9_root=met9_root,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert res["status"] == "PRECHECK_ONLY_NO_EXECUTION"
    assert res["met_p1_national_gate"]["allowed_to_train"] is False


def test_met_station_pilot_end_to_end_qc_roundtrip_and_boundaries(tmp_path: Path) -> None:
    met1_root, met3_root, met9_root = _write_synthetic_met_workspace(tmp_path)
    res = run_met_readiness_and_station_pilot_study(
        work_dir=tmp_path / "work",
        met1_root=met1_root,
        met3_root=met3_root,
        met9_root=met9_root,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["met_p1_national_gate"]["allowed_to_train"] is False
    assert len(res["artifact_sha256"]) == 64
    assert res["roundtrip_max_abs_diff"] <= 1e-6
    assert res["peak_rss_mib"] > 0.0

    sr = res["study_report"]
    qa = sr["province_and_station_readiness"]
    assert qa["ghcn_quarantined_tmin_gt_tmax"] == 1
    assert qa["ghcn_quarantined_neg_prcp"] == 1
    assert qa["ghcn_leap_feb29_records"] >= 8
    assert len(sr["temperature_tmax_contract"]) == 1
    assert len(sr["temperature_tmin_contract"]) == 1
    assert len(sr["precipitation_prcp_contract"]) == 1
    assert "wet_day_ge_1mm" in sr["precipitation_prcp_contract"][0]["precipitation_event_test_metrics"]

    bounds = sr["scientific_boundaries"]
    assert bounds["met_p1_national_blocked"] is True
    assert bounds["calibration_status"] == "NOT_CALIBRATED"
    assert bounds["forecast_active"] is False
    assert bounds["official_warning"] is False
    assert bounds["lightgbm_blocked"] is True
    assert bounds["reanalysis_is_operational_nwp"] is False
