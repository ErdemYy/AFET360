"""Targeted unit tests for AFET360 MODEL-01 shared data completion & baseline preparation."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.model01_shared_data_prep import (  # noqa: E402
    IMMUTABLE_MODEL01_STATUS,
    build_cross_hazard_era5_feature_spec,
    check_disk_guard,
    normalize_tile_id,
    run_baseline_readiness_prep,
)

MANDATORY_MODEL01_REPORTS = (
    "MODEL_01_ERA5_ACQUISITION_REPORT.md",
    "MODEL_01_ERA5_SCIENTIFIC_QA_REPORT.md",
    "MODEL_01_SHARED_FEATURE_INVENTORY.md",
    "MODEL_01_NATIONAL_DEM_PLAN.md",
    "MODEL_01_RESEARCH_BASELINE_READINESS.md",
    "MODEL_01_REMAINING_DATA_GAPS.md",
    "MODEL_01_TRANSFER_AND_COMPUTE_REPORT.md",
    "MODEL_01_ACCEPTANCE_MATRIX.md",
    "MODEL_02_TRAINING_HANDOFF.md",
)


def test_immutable_scientific_and_safety_boundaries() -> None:
    assert IMMUTABLE_MODEL01_STATUS["phase"] == "MODEL-01"
    assert (
        IMMUTABLE_MODEL01_STATUS["final_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    )
    assert IMMUTABLE_MODEL01_STATUS["model_training_status"] == "MODEL_NOT_TRAINED"
    assert IMMUTABLE_MODEL01_STATUS["calibration_status"] == "NOT_CALIBRATED"
    assert IMMUTABLE_MODEL01_STATUS["forecast_active"] is False
    assert IMMUTABLE_MODEL01_STATUS["official_warning"] is False
    assert IMMUTABLE_MODEL01_STATUS["frontend_source_changes"] == 0
    assert IMMUTABLE_MODEL01_STATUS["new_migrations"] == 0
    assert IMMUTABLE_MODEL01_STATUS["main_merge_performed"] is False
    assert IMMUTABLE_MODEL01_STATUS["wildfire_raw_viirs_redownload_bytes"] == 0
    assert IMMUTABLE_MODEL01_STATUS["dem_new_download_bytes"] == 0


def test_cross_hazard_era5_feature_spec_enforces_no_fabrication_and_as_of() -> None:
    spec = build_cross_hazard_era5_feature_spec()
    assert spec["native_grid_resolution_deg"] == 0.25
    assert spec["turkiye_intersecting_cells"] == 1467
    assert (
        spec["strict_as_of_policy"]["reanalysis_is_operational_forecast_input"] is False
    )

    expected_hazards = {
        "meteorology",
        "drought",
        "flood",
        "landslide",
        "avalanche",
        "wildfire",
    }
    assert set(spec["hazard_feature_bindings"].keys()) == expected_hazards

    prohibited_joined = " ".join(spec["prohibited_fabricated_variables"]).lower()
    for forbidden_var in ("humidity", "wind", "swe", "soil", "et0", "fwi"):
        assert forbidden_var in prohibited_joined


def test_normalize_tile_id_handles_copernicus_and_short_formats() -> None:
    assert (
        normalize_tile_id("Copernicus_DSM_COG_10_N37_00_E028_00_DEM.tif") == "N37E028"
    )
    assert (
        normalize_tile_id("Copernicus_DSM_COG_30_N41_00_E040_00_DEM.tif") == "N41E040"
    )
    assert normalize_tile_id("N38E035_slope.tif") == "N38E035"
    assert normalize_tile_id("random_file.tif") is None


def test_baseline_readiness_prep_enforces_no_training_and_embargo_math() -> None:
    prep = run_baseline_readiness_prep()
    assert prep["training_executed"] is False
    assert prep["DR_P1"]["forecast_horizons_months"] == [1, 2, 3, 6]

    embargo = prep["DR_P1"]["embargo_months_by_scale_lead"]
    for scale in (1, 3, 6, 12):
        for lead in (1, 2, 3, 6):
            assert embargo[f"scale_{scale}_lead_{lead}"] == max(lead, scale - 1)

    assert prep["LS_P1"]["verified_negative_labels"] == 0
    assert prep["AV_P1"]["trainable_observed_events"] == 0
    assert prep["WF_P1_ISOLATION"]["readiness_status"] == "PENDING_WILDFIRE_DATASET"
    assert prep["WF_P1_ISOLATION"]["raw_viirs_redownload_bytes"] == 0
    assert prep["WF_P1_ISOLATION"]["pr69_drive_audit_untouched"] is True


def test_disk_guard_returns_valid_metrics() -> None:
    disk = check_disk_guard(REPO_ROOT)
    assert disk["total_gib"] > 0
    assert disk["min_required_gib"] == 5.0
    assert isinstance(disk["guard_passed"], bool)


def test_mandatory_model01_reports_exist() -> None:
    reports_dir = REPO_ROOT / "docs" / "reports"
    for filename in MANDATORY_MODEL01_REPORTS:
        p = reports_dir / filename
        assert p.is_file(), f"Missing mandatory MODEL-01 report: {filename}"
        text = p.read_text(encoding="utf-8")
        assert len(text.strip()) > 200
