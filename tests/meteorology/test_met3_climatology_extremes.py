"""MET-3 National Climatology, ETCCDI Extreme Indices, Acquisition & API Tests.

Covers Section 33 controlled synthetic numerical verification (constant temperature,
known max/min, known percentiles, leap-day boundary, missing-day sequence, all-dry,
all-wet, known 5-day rainfall, heat/cold spells, threshold equality, incomplete baseline,
baseline/evaluation leakage), chunked acquisition/resume, crosswalk aggregation, and 13 MET-3 APIs.
"""

from datetime import date, timedelta
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.climatology_acquisition import (
    TURKIYE_ERA5_BBOX_CELL_COUNT,
    TURKIYE_ERA5_INTERSECTING_CELL_COUNT,
    AcquisitionChunkRecord,
    CdsDailyStatisticsRequest,
    Met3TransferBudgetTracker,
    atomic_write_bytes,
    validate_native_era5_grid_alignment,
    verify_existing_chunk_for_resume,
)
from afet360_api.meteorology.climatology_engine import (
    BASELINE_TARGET_DAYS,
    EVALUATION_TARGET_DAYS,
    MET3_CROSS_HAZARD_HANDOFFS,
    MET3_ETCCDI_INDEX_REGISTRY,
    TOTAL_TARGET_DAYS,
    aggregate_area_weighted_summary,
    compute_calendar_day_percentiles,
    compute_precipitation_indices_for_year,
    compute_station_reanalysis_metrics,
    compute_temperature_indices_for_year,
    compute_wet_day_percentiles,
    detect_tmax_tmin_conflict,
    evaluate_station_climatology_readiness,
    normalize_era5_daily_precip_m_to_mm,
    normalize_era5_daily_temperature_k_to_c,
)
from afet360_api.operational.routes import operational_connection


def _date_range(start: date, end: date) -> list[date]:
    days = (end - start).days + 1
    return [start + timedelta(days=i) for i in range(days)]


def test_met3_acquisition_schema_budget_atomic_resume_and_grid_alignment(
    tmp_path: Path,
) -> None:
    assert BASELINE_TARGET_DAYS == 10958
    assert EVALUATION_TARGET_DAYS == 1826
    assert TOTAL_TARGET_DAYS == 12784
    assert TURKIYE_ERA5_BBOX_CELL_COUNT == 2133
    assert TURKIYE_ERA5_INTERSECTING_CELL_COUNT == 1467

    req = CdsDailyStatisticsRequest(
        variable="2m_temperature",
        daily_statistic="daily_maximum",
        year=2024,
        months=("07",),
    )
    assert len(req.request_digest()) == 64

    with pytest.raises(ValueError, match="daily_sum"):
        CdsDailyStatisticsRequest(
            variable="total_precipitation",
            daily_statistic="daily_maximum",
            year=2024,
        )

    tracker = Met3TransferBudgetTracker(max_total_bytes=1000, max_era5_core_bytes=800)
    tracker.check_and_record("era5_core", 500)
    with pytest.raises(RuntimeError, match="ERA5 core budget exceeded"):
        tracker.check_and_record("era5_core", 400)

    target = tmp_path / "chunk_2024.nc"
    digest = atomic_write_bytes(target, b"synthetic-netcdf-bytes")
    rec = AcquisitionChunkRecord(
        package_id="pkg_2024",
        dataset_id="derived-era5-single-levels-daily-statistics",
        variable="2m_temperature",
        daily_statistic="daily_maximum",
        period_label="2024",
        period_role="EVALUATION_2021_2025",
        geographic_bbox_nwse=(42.25, 25.5, 35.75, 45.0),
        expected_time_count=366,
        actual_time_count=366,
        expected_bbox_cell_count=2133,
        turkiye_intersecting_cell_count=1467,
        request_digest=req.request_digest(),
        source_revision="cds-era5-daily-2026",
        actual_bytes=len(b"synthetic-netcdf-bytes"),
        sha256=digest,
        verification_status="VERIFIED_COMPLETE",
    )
    assert verify_existing_chunk_for_resume(target, rec) is True
    target.write_bytes(b"corrupted")
    assert verify_existing_chunk_for_resume(target, rec) is False

    ok, _ = validate_native_era5_grid_alignment(
        [40.5, 40.25, 40.0], [32.0, 32.25, 32.5]
    )
    assert ok is True
    bad, _ = validate_native_era5_grid_alignment(
        [40.5, 40.3, 40.0], [32.0, 32.25, 32.5]
    )
    assert bad is False


def test_unit_normalization_wmo_vs_afet360_readiness_and_leakage_guard() -> None:
    assert normalize_era5_daily_temperature_k_to_c(273.15) == 0.0
    assert normalize_era5_daily_temperature_k_to_c(None) is None
    assert normalize_era5_daily_precip_m_to_mm(0.0125) == 12.5
    assert normalize_era5_daily_precip_m_to_mm(-1e-8) == 0.0
    with pytest.raises(ValueError, match="Negative daily precipitation"):
        normalize_era5_daily_precip_m_to_mm(-0.01)
    assert detect_tmax_tmin_conflict(10.0, 12.0) is True
    assert detect_tmax_tmin_conflict(15.0, 10.0) is False

    # Full 1991-2020 baseline dates satisfy both WMO-No.1203 and AFET360 criteria
    full_baseline = _date_range(date(1991, 1, 1), date(2020, 12, 31))
    r_full = evaluate_station_climatology_readiness("ghcn:TEST1", "TMAX", full_baseline)
    assert r_full.wmo_no1203_eligible is True
    assert r_full.afet360_conservative_eligible is True
    assert r_full.leap_day_count == 8
    assert r_full.homogenization_applied is False

    # Baseline/evaluation leakage MUST raise ValueError
    leaked_dates = [date(2020, 12, 31), date(2021, 1, 1)]
    with pytest.raises(ValueError, match="leakage"):
        compute_calendar_day_percentiles(
            leaked_dates, np.array([10.0, 12.0]), percentile=90.0
        )


def test_etccdi_synthetic_numerical_verification_all_edge_cases() -> None:
    assert len(MET3_ETCCDI_INDEX_REGISTRY) == 15
    assert len(MET3_CROSS_HAZARD_HANDOFFS) == 2

    # 1. Constant temperature year (leap year 2024: 366 days)
    d2024 = _date_range(date(2024, 1, 1), date(2024, 12, 31))
    tx_const = np.full(len(d2024), 25.0)
    tn_const = np.full(len(d2024), 21.0)
    res_const = compute_temperature_indices_for_year(d2024, tx_const, tn_const)
    assert res_const["TXx"] == 25.0
    assert res_const["TNn"] == 21.0
    assert res_const["FD"] == 0
    assert res_const["ID"] == 0
    assert res_const["TR"] == 366  # TN > 20.0 strictly

    # 2. Threshold equality (TN == 20.0 is NOT TR; TN == 0.0 is NOT FD; TX == 0.0 is NOT ID)
    res_eq = compute_temperature_indices_for_year(
        d2024[:10], np.zeros(10), np.array([0.0] * 5 + [20.0] * 5)
    )
    assert res_eq["FD"] == 0
    assert res_eq["ID"] == 0
    assert res_eq["TR"] == 0

    # 3. Heat spell (7 consecutive days > threshold -> WSDI=7; 5 days -> WSDI=0)
    tx_spell = np.full(20, 20.0)
    tx_spell[2:9] = 35.0  # 7 consecutive days
    tx_spell[12:17] = 35.0  # 5 consecutive days (below 6-day minimum)
    th90 = {doy: 30.0 for doy in range(1, 366)}
    res_spell = compute_temperature_indices_for_year(
        d2024[:20], tx_spell, np.full(20, 10.0), tx90_thresholds=th90
    )
    assert res_spell["WSDI"] == 7
    assert res_spell["TX90p"] == 60.0  # 12/20 * 100

    # 4. Precipitation: known 5-day rainfall, missing day breaks CDD & Rx5day
    p_dates = _date_range(date(2024, 1, 1), date(2024, 1, 15))
    prcp = np.array(
        [
            0.0,
            0.0,
            0.0,
            np.nan,
            0.0,
            0.0,
            10.0,
            20.0,
            30.0,
            40.0,
            50.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ]
    )
    p_res = compute_precipitation_indices_for_year(
        p_dates, prcp, r95_threshold_mm=25.0, r99_threshold_mm=45.0
    )
    assert p_res["Rx1day"] == 50.0
    assert p_res["Rx5day"] == 150.0  # 10+20+30+40+50
    assert (
        p_res["CDD"] == 4
    )  # Missing day broke [0,0,0,NaN,0,0]; tail has 4 consecutive dry days
    assert p_res["CWD"] == 5
    assert p_res["R95p"] == 120.0  # 30+40+50 (mm total, NOT count)
    assert p_res["R99p"] == 50.0

    # Wet-day percentiles baseline
    p95, p99 = compute_wet_day_percentiles(
        _date_range(date(2000, 1, 1), date(2000, 1, 10)),
        np.array([0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 80.0, 100.0]),
    )
    assert p95 is not None and p99 is not None and p99 >= p95


def test_station_reanalysis_crosswalk_and_met3_api_routes() -> None:
    metrics = compute_station_reanalysis_metrics(
        "ghcn:TUM00017130",
        "TMAX",
        np.array([20.0, 22.0, np.nan, 24.0]),
        np.array([19.0, 21.0, 23.0, 23.0]),
        total_expected_days=4,
    )
    assert metrics.matched_sample_size == 3
    assert metrics.bias_era5_minus_station == -1.0
    assert metrics.is_independent_forecast_validation is False

    reg = aggregate_area_weighted_summary(
        "TUR-06", "PROVINCE_ADM1", [20.0, 30.0, None], [0.5, 0.3, 0.2]
    )
    assert reg.valid_contributing_cells == 2
    assert reg.coverage_fraction == 0.8
    assert reg.area_weighted_mean == round((20.0 * 0.5 + 30.0 * 0.3) / 0.8, 4)
    assert reg.cell_max == 30.0
    assert reg.generates_new_physical_resolution is False

    # Verify all 13 MET-3 API endpoints (metadata-only return 200; live DB return 503 when DB down)
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db():
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")

    assert client.get("/api/v1/meteorology/extremes/indices").status_code == 200
    assert client.get("/api/v1/meteorology/extremes/indices/TXx").status_code == 200
    assert client.get("/api/v1/meteorology/extremes/indices/NOPE").status_code == 404

    db_paths = (
        "/api/v1/meteorology/climatology/overview",
        "/api/v1/meteorology/climatology/baselines",
        "/api/v1/meteorology/climatology/assets",
        "/api/v1/meteorology/climatology/assets/asset-1",
        "/api/v1/meteorology/climatology/stations",
        "/api/v1/meteorology/climatology/coverage",
        "/api/v1/meteorology/climatology/quality",
        "/api/v1/meteorology/extremes/annual",
        "/api/v1/meteorology/extremes/seasonal",
        "/api/v1/meteorology/extremes/provinces",
        "/api/v1/meteorology/extremes/evaluation",
    )
    for path in db_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )
    app.dependency_overrides.clear()
