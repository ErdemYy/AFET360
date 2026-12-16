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


def test_met3r_baseline_bounds_duplicates_sorting_entity_and_qc_guards() -> None:
    from afet360_api.meteorology.climatology_engine import (
        assert_no_evaluation_leakage_in_baseline,
        validate_baseline_series,
    )

    # Pre-1991 rejected
    with pytest.raises(ValueError, match="before 1991-01-01"):
        assert_no_evaluation_leakage_in_baseline([date(1990, 12, 31), date(1991, 1, 1)])

    # Post-2020 rejected
    with pytest.raises(ValueError, match="leakage"):
        assert_no_evaluation_leakage_in_baseline([date(2020, 12, 31), date(2021, 1, 1)])

    # Duplicate dates rejected
    with pytest.raises(ValueError, match="Duplicate"):
        assert_no_evaluation_leakage_in_baseline([date(2000, 5, 1), date(2000, 5, 1)])

    # Unsorted dates rejected
    with pytest.raises(ValueError, match="Unsorted"):
        assert_no_evaluation_leakage_in_baseline([date(2000, 5, 2), date(2000, 5, 1)])

    # Conflicting duplicate values rejected
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        validate_baseline_series(
            [date(2000, 5, 1), date(2000, 5, 1)],
            np.array([20.0, 25.0]),
        )

    # Mixed station/grid identities rejected
    with pytest.raises(ValueError, match="Mixed station/grid"):
        validate_baseline_series(
            [date(2000, 5, 1), date(2000, 5, 2)],
            np.array([20.0, 21.0]),
            entity_ids=["ghcn:A", "ghcn:B"],
        )

    # Invalid source QC rejected
    with pytest.raises(ValueError, match="Invalid source QC"):
        validate_baseline_series(
            [date(2000, 5, 1), date(2000, 5, 2)],
            np.array([20.0, 21.0]),
            qc_eligible_mask=[True, False],
        )


def test_met3r_distinct_year_percentiles_quantile_methods_leap_day_and_bootstrap() -> (
    None
):
    from afet360_api.meteorology.climatology_engine import (
        BootstrapStatus,
        EtccdiParityStatus,
        IndexCompletenessStatus,
        PercentileAssessmentMode,
        compare_quantile_estimators,
        compute_calendar_day_percentiles_detailed,
        compute_in_base_zhang2005_bootstrap,
        compute_temperature_indices_detailed,
        evaluate_percentile_assessment_mode,
        evaluate_station_climatology_readiness,
    )

    # Registry must NOT claim unproven ETCCDI_EXACT or ETCCDI_BOOTSTRAP_PARITY
    for entry in MET3_ETCCDI_INDEX_REGISTRY:
        assert entry.parity_status not in {
            EtccdiParityStatus.ETCCDI_EXACT,
            EtccdiParityStatus.ETCCDI_BOOTSTRAP_PARITY,
        }

    # 8 years * 5 days = 40 pooled samples >= 30, BUT distinct_baseline_years = 8 < 24 -> MUST NOT BE ELIGIBLE
    short_dates = _date_range(date(2000, 1, 1), date(2007, 12, 31))
    short_vals = np.full(len(short_dates), 20.0)
    suite_short = compute_calendar_day_percentiles_detailed(
        short_dates, short_vals, 90.0, min_distinct_years=24
    )
    assert suite_short.eligible_doy_count == 0
    assert suite_short.details[15].pooled_sample_count == 40
    assert suite_short.details[15].distinct_baseline_years == 8
    assert suite_short.details[15].eligible is False
    assert suite_short.thresholds[15] is None

    # Quantile estimator comparison (Hyndman-Fan R7 vs R8 vs R6)
    cmp = compare_quantile_estimators(
        np.array([1.0, 2.0, 3.0, 4.0, 10.0, 20.0, 30.0]), 90.0
    )
    assert cmp["linear_r7"] is not None
    assert cmp["median_unbiased_r8"] is not None
    assert cmp["weibull_r6"] is not None
    assert cmp["median_unbiased_r8"] != cmp["linear_r7"]

    # Leap-day policy v2 excludes Feb 29 from baseline pool vs v1 pools Feb 29 into DOY 59
    full_dates = _date_range(date(1991, 1, 1), date(2020, 12, 31))
    rng = np.random.default_rng(42)
    full_vals = rng.normal(loc=15.0, scale=4.0, size=len(full_dates))
    s_v2 = compute_calendar_day_percentiles_detailed(
        full_dates, full_vals, 90.0, leap_day_policy="exclude_feb29_from_pool"
    )
    s_v1 = compute_calendar_day_percentiles_detailed(
        full_dates, full_vals, 90.0, leap_day_policy="pool_feb29_into_doy59"
    )
    assert s_v2.eligible_doy_count == 365
    assert s_v2.details[59].pooled_sample_count == 150
    assert s_v1.details[59].pooled_sample_count == 158
    assert s_v2.leap_day_method_version != s_v1.leap_day_method_version

    # Assessment mode & bootstrap status separation
    assert evaluate_percentile_assessment_mode(2024, bootstrap_applied=False) == (
        PercentileAssessmentMode.OUT_OF_BASE_BASELINE_THRESHOLD,
        BootstrapStatus.NOT_APPLICABLE_OUT_OF_BASE,
    )
    assert evaluate_percentile_assessment_mode(2010, bootstrap_applied=False) == (
        PercentileAssessmentMode.IN_BASE_NON_BOOTSTRAP_EXPLORATORY,
        BootstrapStatus.BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED,
    )
    assert evaluate_percentile_assessment_mode(2010, bootstrap_applied=True) == (
        PercentileAssessmentMode.IN_BASE_ZHANG2005_BOOTSTRAP,
        BootstrapStatus.ZHANG2005_BOOTSTRAP_APPLIED,
    )

    # Zhang et al. (2005) leave-one-year-out bootstrap numerical test on stationary synthetic data
    boot_res = compute_in_base_zhang2005_bootstrap(
        full_dates, full_vals, 90.0, direction="ABOVE"
    )
    assert len(boot_res) == 30
    mean_boot = float(
        np.mean(
            [
                r.bootstrapped_exceedance_pct
                for r in boot_res.values()
                if r.bootstrapped_exceedance_pct is not None
            ]
        )
    )
    mean_non_boot = float(
        np.mean(
            [
                r.non_bootstrap_exceedance_pct
                for r in boot_res.values()
                if r.non_bootstrap_exceedance_pct is not None
            ]
        )
    )
    # Zhang et al. (2005): bootstrap removes the in-base downward bias (~9.5% -> ~10.0%)
    assert mean_boot > mean_non_boot
    assert 9.5 <= mean_boot <= 10.6

    # Missingness enforcement & date-gap spell breaking
    d2024 = _date_range(date(2024, 1, 1), date(2024, 12, 31))
    # Drop 20 days in July -> violates both >15/yr and >3/mo
    d2024_partial = [d for d in d2024 if not (d.month == 7 and d.day <= 20)]
    tx_partial = np.full(len(d2024_partial), 35.0)
    tn_partial = np.full(len(d2024_partial), 15.0)
    det = compute_temperature_indices_detailed(
        2024, d2024_partial, tx_partial, tn_partial, enforce_completeness=True
    )
    assert det["TXx"].completeness_status == IndexCompletenessStatus.PARTIAL
    assert det["TXx"].value is None
    assert det["TXx"].raw_exploratory_value == 35.0
    assert det["TXx"].missing_days == 20
    assert det["TXx"].max_monthly_missing_days == 20

    # Date gap inside a hot spell must BREAK the spell (3 days + gap + 3 days != 6-day WSDI)
    gap_dates = [
        date(2024, 7, 1),
        date(2024, 7, 2),
        date(2024, 7, 3),
        # July 4 missing from dates list
        date(2024, 7, 5),
        date(2024, 7, 6),
        date(2024, 7, 7),
    ]
    res_gap = compute_temperature_indices_for_year(
        gap_dates,
        np.full(6, 40.0),
        np.full(6, 20.0),
        tx90_thresholds={doy: 30.0 for doy in range(1, 366)},
    )
    assert res_gap["WSDI"] == 0

    # Variable-aware WMO readiness: 1 missing day/month passes TMAX (11/5 rule) but FAILS PRCP (0-missing rule)
    dates_missing_1_per_mo = [d for d in full_dates if d.day != 15]
    r_tmax = evaluate_station_climatology_readiness(
        "ghcn:TEST", "TMAX", full_dates, eligible_dates=dates_missing_1_per_mo
    )
    r_prcp = evaluate_station_climatology_readiness(
        "ghcn:TEST", "PRCP", full_dates, eligible_dates=dates_missing_1_per_mo
    )
    assert r_tmax.valid_day_count > r_tmax.eligible_day_count
    assert r_tmax.wmo_no1203_eligible is True
    assert r_tmax.monthly_rule_applied == "WMO_NO1203_TEMP_11_5_RULE"
    assert r_tmax.readiness_criteria_label == "WMO_INSPIRED_RESEARCH_CRITERIA"
    assert r_prcp.wmo_no1203_eligible is False
    assert r_prcp.monthly_rule_applied == "WMO_NO1203_PRCP_ZERO_MISSING_RULE"


def test_met3r_era5_acquisition_runner_ledger_recovery_grid_and_colab_dry_run(
    tmp_path: Path,
) -> None:
    import json
    from unittest.mock import MagicMock

    from afet360_api.meteorology.climatology_acquisition import (
        MET3_PRIOR_TOTAL_BYTES,
        ArtifactFileFormat,
        CdsRequestState,
        Era5AcquisitionRunner,
        PersistentTransferLedger,
        build_national_35yr_plan,
        compute_file_sha256_streaming,
        detect_artifact_format,
    )

    # Persistent ledger inherits MET-3 prior checkpoint (75,273,766 B) and never resets across reloads
    ledger_path = tmp_path / "ledger.json"
    led1 = PersistentTransferLedger(ledger_path, seed_met3_checkpoint=True)
    assert led1.total_bytes == MET3_PRIOR_TOTAL_BYTES
    led1.record_event(
        category="metadata_probes",
        transfer_kind="METADATA",
        bytes_transferred=1024,
        package_id="probe_1",
    )
    led2 = PersistentTransferLedger(ledger_path, seed_met3_checkpoint=True)
    assert led2.total_bytes == MET3_PRIOR_TOTAL_BYTES + 1024

    # Logical vs physical decoupling: 105 logical yearly packages, 420 quarterly physical requests
    logical, phys = build_national_35yr_plan(months_per_physical_request=3)
    assert len(logical) == 105
    assert len(phys) == 420
    assert sum(1 for p in logical if p.period_role == "BASELINE_1991_2020") == 90
    assert sum(1 for p in logical if p.period_role == "EVALUATION_2021_2025") == 15

    # Grid identity: non-monotonic, NaN, and wrong extent rejected
    assert (
        validate_native_era5_grid_alignment([40.5, 40.25, 40.5], [32.0, 32.25])[0]
        is False
    )
    assert (
        validate_native_era5_grid_alignment([40.5, float("nan")], [32.0, 32.25])[0]
        is False
    )
    assert (
        validate_native_era5_grid_alignment(
            [40.5, 40.25, 40.0],
            [32.0, 32.25, 32.5],
            expected_bbox_nwse=(41.0, 32.0, 40.0, 32.5),
        )[0]
        is False
    )

    # Format detection & streaming SHA-256
    f_grib = tmp_path / "sample.grib"
    f_grib.write_bytes(b"GRIB\x00\x00\x00\x02payload")
    assert detect_artifact_format(f_grib) == ArtifactFileFormat.GRIB
    assert len(compute_file_sha256_streaming(f_grib, chunk_size=4)) == 64

    # Runner: dry-run default, smoke gate blocks national submit, official get_remote recovery
    runner = Era5AcquisitionRunner(tmp_path / "work")
    blocked = runner.submit_single_request(
        "era5_tr_tmax_2024", is_smoke=False, approve_real_acquisition=False
    )
    assert blocked["action"] == "BLOCKED_SMOKE_GATE"

    mock_client = MagicMock()
    mock_remote = MagicMock()
    mock_remote.status = "accepted"
    mock_remote.results_ready = False
    mock_client.client.get_remote.return_value = mock_remote
    rec = runner.recover_or_poll_request(
        runner.smoke_records["smoke_tmin_2024_07"],
        runner.smoke_requests["smoke_tmin_2024_07"],
        is_smoke=True,
        approve_real_acquisition=False,
        client=mock_client,
    )
    assert rec.request_state == CdsRequestState.QUEUED

    # Colab notebook dry-run safety verification (APPROVE_REAL_ACQUISITION=False default, zero secrets)
    nb_path = (
        Path(__file__).resolve().parents[2]
        / "notebooks"
        / "AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb"
    )
    assert nb_path.exists()
    nb_data = json.loads(nb_path.read_text(encoding="utf-8"))
    all_src = "\n".join("".join(c.get("source", [])) for c in nb_data["cells"])
    assert "APPROVE_REAL_ACQUISITION = False" in all_src
    assert "AFET360_Meteorology_Outputs" in all_src
    assert "AFET360_Cloud_Outputs" not in "".join(
        "".join(c.get("source", []))
        for c in nb_data["cells"]
        if c["cell_type"] == "code"
    )
