"""MET-8 Türkiye Numerical Weather Prediction (NWP) & Ensemble Research Tests.

Separates synthetic analytical & GRIB2-index/budget tests from API contract & readiness tests.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.nwp_acquisition import (
    MET8_MAX_TRANSFER_BYTES,
    Met8TransferBudgetTracker,
    parse_grib2_idx,
)
from afet360_api.meteorology.nwp_ensemble import (
    MET8_CROSS_HAZARD_HANDOFFS,
    MET8_NATIVE_GRID_REGISTRY,
    MET8_NWP_CONCEPT_REGISTRY,
    MET8_NWP_SOURCE_REGISTRY,
    PublicationEvidenceType,
    build_forecast_temporal_envelope,
    compute_ensemble_statistics,
    compute_interval_precip_from_cumulative,
    compute_raw_exceedance_fraction,
    evaluate_ensemble_completeness,
    evaluate_nwp_scientific_readiness,
)
from afet360_api.operational.routes import operational_connection


def test_met8_taxonomy_registry_temporal_invariants_and_strict_as_of() -> None:
    assert len(MET8_NWP_CONCEPT_REGISTRY) == 24
    assert len(MET8_NWP_SOURCE_REGISTRY) == 8
    assert len(MET8_NATIVE_GRID_REGISTRY) == 5
    assert len(MET8_CROSS_HAZARD_HANDOFFS) == 5
    assert len(evaluate_nwp_scientific_readiness()) == 15

    init_t = datetime(2026, 12, 15, 0, 0, tzinfo=timezone.utc)
    valid_t = datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc)
    pub_t = datetime(2026, 12, 15, 3, 40, tzinfo=timezone.utc)
    retr_t = datetime(2026, 12, 16, 17, 0, tzinfo=timezone.utc)
    cutoff_ok = datetime(2026, 12, 15, 6, 0, tzinfo=timezone.utc)
    cutoff_early = datetime(2026, 12, 15, 2, 0, tzinfo=timezone.utc)

    # 1. S3 Last-Modified alone NEVER grants strict_as_of_eligible=True!
    env_lm = build_forecast_temporal_envelope(
        forecast_run_id="gfs_20261215_00z",
        model_id="NOAA_GFS",
        initialization_time_utc=init_t,
        valid_time_utc=valid_t,
        lead_hours=24.0,
        retrieved_at_utc=retr_t,
        publication_time_utc=pub_t,
        publication_evidence_type=PublicationEvidenceType.OBJECT_REVISION_LAST_MODIFIED,
        publication_evidence_source="s3_last_modified",
        decision_cutoff_utc=cutoff_ok,
    )
    assert env_lm.strict_as_of_eligible is False
    assert env_lm.availability_status == "BLOCKED_UNVERIFIED_PUBLICATION_EVIDENCE"

    # 2. Verified provider first-publication <= cutoff -> STRICT_AS_OF_ELIGIBLE
    env_ok = build_forecast_temporal_envelope(
        forecast_run_id="gfs_20261215_00z",
        model_id="NOAA_GFS",
        initialization_time_utc=init_t,
        valid_time_utc=valid_t,
        lead_hours=24.0,
        retrieved_at_utc=retr_t,
        publication_time_utc=pub_t,
        publication_evidence_type=PublicationEvidenceType.VERIFIED_PROVIDER_FIRST_PUBLICATION,
        publication_evidence_source="provider_pub_log",
        decision_cutoff_utc=cutoff_ok,
    )
    assert env_ok.strict_as_of_eligible is True
    assert env_ok.availability_status == "STRICT_AS_OF_ELIGIBLE"

    # 3. Published AFTER cutoff -> BLOCKED_AFTER_CUTOFF (no future leakage!)
    env_leak = build_forecast_temporal_envelope(
        forecast_run_id="gfs_20261215_00z",
        model_id="NOAA_GFS",
        initialization_time_utc=init_t,
        valid_time_utc=valid_t,
        lead_hours=24.0,
        retrieved_at_utc=retr_t,
        publication_time_utc=pub_t,
        publication_evidence_type=PublicationEvidenceType.OBSERVED_AVAILABLE_AT,
        publication_evidence_source="prospective_watcher",
        decision_cutoff_utc=cutoff_early,
    )
    assert env_leak.strict_as_of_eligible is False
    assert env_leak.availability_status == "BLOCKED_AFTER_CUTOFF"

    # 4. init + lead != valid_time MUST raise ValueError
    with pytest.raises(ValueError, match="Temporal mismatch"):
        build_forecast_temporal_envelope(
            forecast_run_id="gfs_bad",
            model_id="NOAA_GFS",
            initialization_time_utc=init_t,
            valid_time_utc=valid_t,
            lead_hours=12.0,
            retrieved_at_utc=retr_t,
            publication_evidence_type=PublicationEvidenceType.UNKNOWN_PUBLICATION_EVIDENCE,
            publication_evidence_source="none",
        )


def test_met8_grib2_idx_budget_accumulation_and_ensemble_statistics() -> None:
    # 1. GRIB2 .idx parsing
    idx_sample = (
        "1:0:d=2026121500:TMP:2 m above ground:24 hour fcst:\n"
        "2:850000:d=2026121500:UGRD:10 m above ground:24 hour fcst:\n"
        "3:1750000:d=2026121500:APCP:surface:18-24 hour acc fcst:\n"
    )
    entries = parse_grib2_idx(idx_sample)
    assert len(entries) == 3
    assert entries[0].start_byte == 0 and entries[0].end_byte == 849999
    assert entries[1].start_byte == 850000 and entries[1].end_byte == 1749999
    assert entries[2].end_byte is None

    # 2. 50 MiB budget guard (separate from MET-3 ERA5 ledger)
    tracker = Met8TransferBudgetTracker()
    assert tracker.separate_from_met3_era5_ledger is True
    with pytest.raises(ValueError, match="budget exceeded"):
        tracker.record_transfer(MET8_MAX_TRANSFER_BYTES + 1, category="gfs")

    # 3. Accumulation cross-run diff & reset boundary guard
    with pytest.raises(ValueError, match="cross-run"):
        compute_interval_precip_from_cumulative(
            run_id_prev="run_00z",
            run_id_curr="run_06z",
            step_prev_h=6.0,
            step_curr_h=12.0,
            cum_prev_mm=5.0,
            cum_curr_mm=10.0,
        )
    with pytest.raises(ValueError, match="reset boundary"):
        compute_interval_precip_from_cumulative(
            run_id_prev="run_00z",
            run_id_curr="run_00z",
            step_prev_h=6.0,
            step_curr_h=12.0,
            cum_prev_mm=12.0,
            cum_curr_mm=4.0,
        )
    step = compute_interval_precip_from_cumulative(
        run_id_prev="run_00z",
        run_id_curr="run_00z",
        step_prev_h=6.0,
        step_curr_h=12.0,
        cum_prev_mm=5.0,
        cum_curr_mm=14.5,
    )
    assert step.value_mm == 9.5 and step.interval_duration_hours == 6.0

    # 4. Ensemble completeness: 8/31 MUST NOT be FULL_ENSEMBLE
    expected = ("gec00",) + tuple(f"gep{i:02d}" for i in range(1, 31))
    comp = evaluate_ensemble_completeness(
        forecast_run_id="gefs_20261215_00z",
        variable_id="t2m",
        lead_hours=24.0,
        expected_member_ids=expected,
        decoded_member_ids=[
            "gec00",
            "gep01",
            "gep02",
            "gep03",
            "gep04",
            "gep05",
            "gep06",
            "gep07",
        ],
    )
    assert comp.completeness_status == "PARTIAL_SUBSET_EXPLORATORY"
    assert comp.valid_member_count == 8
    assert comp.control_member_available is True
    assert len(comp.missing_member_ids) == 23

    # 5. Ensemble statistics: missing values excluded (NOT zero-filled!), quantiles & std verified
    stats = compute_ensemble_statistics(
        forecast_run_id="gefs_syn",
        variable_id="t2m",
        units="degC",
        lead_hours=24.0,
        member_values=[10.0, 20.0, 30.0, 40.0, None],
        expected_member_count=31,
    )
    assert stats.valid_member_count == 4
    assert stats.ensemble_mean == 25.0
    assert stats.ensemble_median == 25.0
    assert stats.p50 == 25.0
    assert stats.distribution_scope == "EXPLORATORY_SMALL_SUBSET"
    assert stats.calibration_status == "NOT_CALIBRATED"
    assert stats.p10_p90_is_80pct_ci is False

    # 6. Raw exceedance fraction: precipitation without duration MUST raise ValueError
    with pytest.raises(ValueError, match="accumulation duration"):
        compute_raw_exceedance_fraction(
            forecast_run_id="gefs_syn",
            variable_id="total_precipitation",
            units="mm",
            threshold_operator=">=",
            threshold_value=50.0,
            member_values=[10.0, 60.0],
            expected_member_count=31,
            accumulation_or_averaging_duration_hours=None,
        )
    exc = compute_raw_exceedance_fraction(
        forecast_run_id="gefs_syn",
        variable_id="total_precipitation",
        units="mm",
        threshold_operator=">=",
        threshold_value=50.0,
        member_values=[10.0, 60.0, 55.0, None],
        expected_member_count=31,
        accumulation_or_averaging_duration_hours=24.0,
    )
    assert exc.exceeding_member_count == 2
    assert exc.valid_member_denominator == 3
    assert exc.raw_exceedance_fraction == round(2 / 3, 4)
    assert exc.is_calibrated_probability is False


def test_met8_16_readonly_api_endpoints_and_empty_db_honesty() -> None:
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db() -> object:
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")

    models = client.get("/api/v1/meteorology/forecasts/models")
    assert models.status_code == 200
    assert models.json()["concept_count"] == 24
    assert models.json()["forecast_active"] is False
    assert models.json()["official_warning"] is False

    db_paths = (
        "/api/v1/meteorology/forecasts/overview",
        "/api/v1/meteorology/forecasts/runs",
        "/api/v1/meteorology/forecasts/runs/run_01",
        "/api/v1/meteorology/forecasts/assets",
        "/api/v1/meteorology/forecasts/assets/asset_01",
        "/api/v1/meteorology/forecasts/availability",
        "/api/v1/meteorology/forecasts/strict-as-of",
        "/api/v1/meteorology/forecasts/deterministic",
        "/api/v1/meteorology/forecasts/ensemble/members",
        "/api/v1/meteorology/forecasts/ensemble/statistics",
        "/api/v1/meteorology/forecasts/ensemble/exceedance",
        "/api/v1/meteorology/forecasts/uncertainty",
        "/api/v1/meteorology/forecasts/coverage",
        "/api/v1/meteorology/forecasts/quality",
        "/api/v1/meteorology/forecasts/readiness",
    )
    for path in db_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )

    async def _empty_db() -> object:
        mock_conn = AsyncMock()
        scalar_res = MagicMock()
        scalar_res.scalar_one.return_value = 0
        mock_conn.execute.return_value = scalar_res
        yield mock_conn

    app.dependency_overrides[operational_connection] = _empty_db
    ov = client.get("/api/v1/meteorology/forecasts/overview")
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["database_status"] == "CONNECTED_EMPTY"
    assert ov_data["persisted_forecast_runs"] == 0
    assert ov_data["model_status"] == "MODEL_NOT_TRAINED"
    assert ov_data["calibration_status"] == "NOT_CALIBRATED"
    assert ov_data["forecast_active"] is False
    assert ov_data["official_warning"] is False

    sao = client.get("/api/v1/meteorology/forecasts/strict-as-of")
    assert sao.status_code == 200
    assert sao.json()["fail_closed_policy"] is True
    assert sao.json()["last_modified_alone_eligible"] is False


def test_met8r_scientific_qa_roster_single_member_std_bucket_reset_and_area_weighting() -> (
    None
):
    from afet360_api.meteorology.nwp_ensemble import (
        EnsembleMemberObservation,
        compute_spatial_ensemble_spread_comparison,
        validate_ensemble_member_observations,
    )

    init_t = datetime(2026, 12, 15, 0, 0, tzinfo=timezone.utc)
    valid_t = datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc)
    roster = ("gec00", "gep01", "gep02")

    # 1. Mixed run rejected; duplicate & unexpected member quarantined
    obs_ok = EnsembleMemberObservation(
        member_id="gec00",
        member_role="CONTROL",
        model_id="NOAA_GEFS",
        forecast_run_id="r1",
        initialization_time_utc=init_t,
        lead_hours=24.0,
        valid_time_utc=valid_t,
        variable_id="t2m",
        units="degC",
        level_desc="2m",
        grid_id="gefs_0p50",
        source_revision="v1",
        source_asset_id="a1",
        value=2.5,
    )
    obs_dup = obs_ok.model_copy(update={"source_asset_id": "a2", "value": 2.6})
    obs_unexp = obs_ok.model_copy(
        update={"member_id": "gep99", "member_role": "PERTURBED"}
    )
    elig, dups, unexp = validate_ensemble_member_observations(
        [obs_ok, obs_dup, obs_unexp], expected_member_roster=roster
    )
    assert len(elig) == 1
    assert dups == ["gec00"]
    assert unexp == ["gep99"]

    obs_mixed = obs_ok.model_copy(
        update={"forecast_run_id": "r2", "member_id": "gep01"}
    )
    with pytest.raises(ValueError, match="Mixed ensemble scope"):
        validate_ensemble_member_observations(
            [obs_ok, obs_mixed], expected_member_roster=roster
        )

    # 2. Completeness conflict guard & explicit provider control member
    comp_conflict = evaluate_ensemble_completeness(
        forecast_run_id="r1",
        variable_id="t2m",
        lead_hours=24.0,
        expected_member_ids=roster,
        decoded_member_ids=["gec00", "gep01", "gep02", "gep99"],
        provider_key="noaa_gefs",
    )
    assert comp_conflict.completeness_status == "ROSTER_CONFLICT"
    assert comp_conflict.unexpected_member_ids == ("gep99",)

    # 3. Single-member sample std (ddof=1) MUST be None (NOT 0.0!) & n > expected rejected
    st1 = compute_ensemble_statistics(
        forecast_run_id="r1",
        variable_id="t2m",
        units="degC",
        lead_hours=24.0,
        member_values=[5.0],
        expected_member_count=3,
    )
    assert st1.ensemble_std is None
    assert st1.distribution_scope == "INSUFFICIENT_MEMBERS"
    with pytest.raises(ValueError, match="exceeds expected_member_count"):
        compute_ensemble_statistics(
            forecast_run_id="r1",
            variable_id="t2m",
            units="degC",
            lead_hours=24.0,
            member_values=[1.0, 2.0, 3.0, 4.0],
            expected_member_count=3,
        )

    # 4. Bucket reset caught via accumulation_origin change even when new > old!
    with pytest.raises(ValueError, match="accumulation origin changed"):
        compute_interval_precip_from_cumulative(
            run_id_prev="r1",
            run_id_curr="r1",
            step_prev_h=6.0,
            step_curr_h=12.0,
            cum_prev_mm=2.0,
            cum_curr_mm=5.0,
            accumulation_origin_prev_h=0.0,
            accumulation_origin_curr_h=6.0,
        )

    # 5. Spatial cos(lat) area-weighted mean vs cell-level spread vs regional-mean spread
    sp = compute_spatial_ensemble_spread_comparison(
        forecast_run_id="r1",
        variable_id="t2m",
        units="degC",
        member_grids=[[[0.0, 10.0], [10.0, 0.0]], [[10.0, 0.0], [0.0, 10.0]]],
        latitudes_deg=[42.0, 36.0],
    )
    assert sp.spread_across_member_regional_means == 0.0
    assert sp.spatial_mean_of_cell_level_spread > 5.0
    assert sp.is_exact_turkiye_polygon_masked is False
