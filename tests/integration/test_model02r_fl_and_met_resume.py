"""Integration tests for MODEL-02R-FL (flood data audit, FL-P1..P4 blockers, separated
morphometric hydrological terrain research) and durable ERA5 resume worker lease/stop controls.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scripts.afet360_training.contracts import ExecutionMode, ModelLifecycleStatus
from scripts.afet360_training.flood_hydrology import (
    compute_basin_morphometric_index,
    run_fl_audit_and_hydrological_research,
)
from scripts.afet360_training.registry import evaluate_product_readiness
from scripts.meteorology_era5_acquisition import (
    _acquire_worker_lease,
    _atomic_write_json,
    _next_not_submitted_package_id,
    _run_durable_loop,
    build_parser,
)


def _write_synthetic_fl_archives(base_dir: Path) -> tuple[Path, Path, Path]:
    fl1 = base_dir / "fl1"
    fl2 = base_dir / "fl2"
    fl3 = base_dir / "fl3"
    fl1.mkdir(parents=True, exist_ok=True)
    (fl2 / "processed").mkdir(parents=True, exist_ok=True)
    fl3.mkdir(parents=True, exist_ok=True)

    (fl1 / "fl1_summary.json").write_text(
        json.dumps(
            {
                "province_count": 81,
                "hydrobasins_l6_count": 10,
                "hydrobasins_l8_count": 100,
                "hydrorivers_summary": {"total_river_reaches_turkey_bbox": 49900},
                "pilot_area_count": 1,
                "pilot_terrain_asset_count": 7,
            }
        ),
        encoding="utf-8",
    )
    items = [
        {
            "hybas_id": 2060000000 + i,
            "main_bas": 2060000000 + (i % 5),
            "sub_area_km2": 500.0 + i * 100.0,
            "up_area_km2": 500.0 + i * 400.0,
            "coast": 1 if i % 3 == 0 else 0,
            "endo": 1 if i == 9 else 0,
            "is_transboundary_context": i < 3,
        }
        for i in range(10)
    ]
    (fl1 / "hydrobasins_l6_index.json").write_text(
        json.dumps({"items": items}), encoding="utf-8"
    )
    (fl1 / "terrain_assets_manifest.json").write_text(
        json.dumps(
            {
                "assets": [
                    {
                        "pilot_id": "pilot-01-western-black-sea",
                        "horizontal_crs": "EPSG:32636",
                        "vertical_datum": "EGM2008",
                        "diagnostics": {
                            "valid_pixel_count": 206949,
                            "stream_cell_count": 4095,
                            "max_flow_accumulation_cells": 79974,
                            "hand_p50_m": 125.6,
                            "hand_max_m": 676.9,
                            "twi_p50": 5.96,
                            "twi_max": 22.58,
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (fl2 / "processed" / "fl2b_real_catalog_summary.json").write_text(
        json.dumps(
            {
                "counts": {
                    "source_record_count": 63,
                    "dfo_turkey_source_records": 61,
                    "dry_run_license_blocked": 61,
                    "cems_turkey_flood_activations": 2,
                    "unresolved_duplicate_count": 1,
                    "confirmed_independent_physical_event_count": None,
                }
            }
        ),
        encoding="utf-8",
    )
    (fl3 / "fl3r_analysis_output.json").write_text(
        json.dumps(
            {
                "adequacy": {
                    "supervised_training_permitted": False,
                    "unmet_reasons": [
                        "FL3-ADEQ-01",
                        "FL3-ADEQ-02",
                        "FL3-ADEQ-03",
                        "FL3-ADEQ-04",
                        "FL3-ADEQ-05",
                    ],
                }
            }
        ),
        encoding="utf-8",
    )
    return fl1, fl2, fl3


def test_fl_p1_remains_strictly_blocked_without_verified_labels() -> None:
    dec = evaluate_product_readiness("FL-P1", flood_labels_verified=False)
    assert dec.allowed_to_train is False
    assert dec.status == ModelLifecycleStatus.OPERATIONAL_BLOCKED


def test_fl_morphometric_research_roundtrip_and_boundaries(tmp_path: Path) -> None:
    fl1, fl2, fl3 = _write_synthetic_fl_archives(tmp_path)
    res = run_fl_audit_and_hydrological_research(
        work_dir=tmp_path / "work",
        fl1_root=fl1,
        fl2_root=fl2,
        fl3_root=fl3,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["fl_p1_gate"]["allowed_to_train"] is False
    assert len(res["artifact_sha256"]) == 64
    assert res["roundtrip_max_abs_diff"] <= 1e-6

    sr = res["study_report"]
    assert sr["classification"] == "FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT"
    assert sr["is_supervised_ml"] is False
    assert sr["is_fl_p1_ml_model"] is False
    bounds = sr["scientific_boundaries"]
    assert bounds["fl_p1_p4_ml_and_inundation_blocked"] is True
    assert bounds["negative_label_count"] == 0
    assert bounds["non_inventory_basins_labeled_negative"] is False
    assert bounds["dem_alone_is_inundation_ready"] is False
    assert bounds["calibration_status"] == "NOT_CALIBRATED"
    assert bounds["forecast_active"] is False
    assert bounds["official_warning"] is False
    assert bounds["validated_inundation_prediction"] is False
    assert bounds["lightgbm_blocked"] is True


def test_compute_basin_morphometric_index_grouped_folds() -> None:
    items: list[dict[str, Any]] = [
        {
            "hybas_id": 1,
            "main_bas": 100,
            "sub_area_km2": 100.0,
            "up_area_km2": 100.0,
            "coast": 0,
            "endo": 0,
        },
        {
            "hybas_id": 2,
            "main_bas": 100,
            "sub_area_km2": 100.0,
            "up_area_km2": 10000.0,
            "coast": 1,
            "endo": 0,
        },
    ]
    out = compute_basin_morphometric_index(items)
    assert out["basin_count"] == 2
    assert out["unique_main_basins_for_grouped_cv"] == 1
    assert out["score_max"] > out["score_min"]


def test_era5_durable_worker_lease_prevents_concurrent_workers(tmp_path: Path) -> None:
    lease = _acquire_worker_lease(tmp_path, force=False)
    assert lease.is_file()
    with pytest.raises(RuntimeError, match="Single-worker lease already active"):
        _acquire_worker_lease(tmp_path, force=False)
    lease.unlink()

    # Verify atomic JSON write and CLI parser supports run-loop and stop
    target = tmp_path / "checkpoint.json"
    _atomic_write_json(target, {"ok": True})
    assert json.loads(target.read_text(encoding="utf-8"))["ok"] is True

    parser = build_parser()
    args_loop = parser.parse_args(
        ["run-loop", "--poll-initial-seconds", "15", "--max-packages", "5"]
    )
    assert args_loop.command == "run-loop"
    assert args_loop.approve_real_acquisition is False  # dry-run default
    args_stop = parser.parse_args(["stop"])
    assert args_stop.command == "stop"


def test_era5_run_loop_uses_real_status_summary_contract_and_enforces_budget(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Regression test for KeyError('bytes_by_category'): exercise _run_durable_loop against
    a real Era5AcquisitionRunner status_summary() contract without any external CDS call.
    """
    from afet360_api.meteorology.climatology_acquisition import (
        CdsRequestState,
        Era5AcquisitionRunner,
    )

    runner = Era5AcquisitionRunner(tmp_path)
    for k, rec in list(runner.smoke_records.items()):
        runner.smoke_records[k] = rec.model_copy(
            update={
                "request_state": CdsRequestState.VERIFIED_COMPLETE,
                "verification_status": "VERIFIED_COMPLETE",
            }
        )
    runner.save_state()

    # Verify real status_summary() exposes used_by_category (not bytes_by_category)
    summary = runner.status_summary()
    assert "used_by_category" in summary["transfer_budget"]
    assert "era5_core" in summary["transfer_budget"]["used_by_category"]

    # 1) Test single-package progression with mocked submit_single_request (0 external calls)
    submitted_ids: list[str] = []

    def _fake_submit(
        package_id: str,
        *,
        is_smoke: bool = False,
        approve_real_acquisition: bool = False,
        wait_seconds: float = 0.0,
    ) -> dict[str, object]:
        submitted_ids.append(package_id)
        rec = runner.national_records[package_id]
        runner.national_records[package_id] = rec.model_copy(
            update={
                "request_state": CdsRequestState.VERIFIED_COMPLETE,
                "verification_status": "VERIFIED_COMPLETE",
                "cds_request_id": f"fake-cds-{package_id}",
            }
        )
        return {
            "package_id": package_id,
            "state": CdsRequestState.VERIFIED_COMPLETE.value,
        }

    runner.submit_single_request = _fake_submit  # type: ignore[method-assign]
    parser = build_parser()
    args = parser.parse_args(
        [
            "--work-dir",
            str(tmp_path),
            "run-loop",
            "--approve-real-acquisition",
            "--max-packages",
            "1",
            "--poll-initial-seconds",
            "5",
        ]
    )
    rc = _run_durable_loop(runner, args)
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["stop_reason"] == "MAX_PACKAGES_REACHED"
    assert out["verified_this_session"] == 1
    assert out["national_verified_complete"] == 1
    assert out["archive_complete"] is False
    assert submitted_ids == ["era5_tr_tmax_1991"]
    # Duplicate guard: next selected package must advance to era5_tr_tmin_1991
    assert _next_not_submitted_package_id(runner) == "era5_tr_tmin_1991"
    # Lease must be released cleanly on exit
    assert not (tmp_path / "era5_worker.lease.json").exists()

    # 2) Test 1 GiB ERA5 budget cap enforcement via real ledger
    runner.ledger.bytes_by_category["era5_core"] = runner.ledger.max_era5_core_bytes
    rc_cap = _run_durable_loop(runner, args)
    assert rc_cap == 0
    out_cap = json.loads(capsys.readouterr().out)
    assert out_cap["stop_reason"] == "ERA5_BUDGET_CAP_REACHED"
    assert out_cap["verified_this_session"] == 0
    assert not (tmp_path / "era5_worker.lease.json").exists()
