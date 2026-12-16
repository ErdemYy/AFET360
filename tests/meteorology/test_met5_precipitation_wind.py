"""MET-5 Extreme Precipitation, Multi-Duration Accumulation, Rainfall Episodes,
Wind/Gust QA, Circular Direction Statistics, Compound Wind-Rainfall, EVT Adequacy
& 15 Read-Only API Tests."""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.climatology_engine import IndexCompletenessStatus
from afet360_api.meteorology.precipitation_wind import (
    MET5_CONCEPT_REGISTRY,
    MET5_CROSS_HAZARD_HANDOFFS,
    MET5_PRECIPITATION_DEFINITIONS,
    MET5_WIND_DEFINITIONS,
    CompoundTemporalAlignment,
    analyze_station_wind_and_gusts,
    compute_circular_wind_direction_stats,
    compute_daily_precipitation_research_summary,
    compute_multi_duration_precipitation_windows,
    detect_compound_wind_rainfall_candidates,
    detect_daily_rainfall_episodes,
    evaluate_extreme_value_readiness,
    kmh_to_ms,
    ms_to_kmh,
    validate_daily_precipitation_observations,
)
from afet360_api.meteorology.station_normalization import (
    NormalizedStationObservation,
    ObservationQualityStatus,
)
from afet360_api.meteorology.temperature_extremes import EpisodeBoundaryStatus
from afet360_api.operational.routes import operational_connection


def _make_isd_obs(
    var_id: str,
    ts: datetime,
    val: float | None,
    *,
    unit: str = "m/s",
    interval_h: float | None = None,
    cond: str | None = None,
    eligible: bool = True,
) -> NormalizedStationObservation:
    ts_utc = ts.astimezone(UTC)
    istart = (ts_utc - timedelta(hours=interval_h)).isoformat() if interval_h else None
    iend = ts_utc.isoformat() if interval_h else None
    return NormalizedStationObservation(
        provider_station_id="17050099999",
        source_dataset_id="noaa_isd_global_hourly",
        variable_id=var_id,
        observation_date=ts_utc.date(),
        actual_observation_timestamp_utc=ts_utc.isoformat(),
        observation_interval_start_utc=istart,
        observation_interval_end_utc=iend,
        time_precision="EXACT_UTC",
        timezone_evidence="VERIFIED_UTC_SYNOP_METAR",
        value=val,
        unit=unit,
        interval_hours=interval_h,
        measurement_condition=cond,
        quality_status=ObservationQualityStatus.VALID
        if eligible
        else ObservationQualityStatus.SUSPECT,
        scientific_eligible=eligible,
        is_synthetic=True,
        quality_note="synthetic fixture",
    )


def test_met5_taxonomy_daily_precip_missingness_and_rainfall_episodes() -> None:
    assert len(MET5_CONCEPT_REGISTRY) == 17
    assert len(MET5_PRECIPITATION_DEFINITIONS) == 5
    assert len(MET5_WIND_DEFINITIONS) == 8
    assert len(MET5_CROSS_HAZARD_HANDOFFS) == 3
    assert all(
        d.official_warning_threshold is False for d in MET5_PRECIPITATION_DEFINITIONS
    )
    assert all(
        d.official_warning_threshold is False and d.beaufort_equated_to_gust is False
        for d in MET5_WIND_DEFINITIONS
    )

    # Partial year daily precipitation (missing days NEVER zero-filled; strict annual total is None)
    prcp_map = {
        date(2024, 1, 1): 0.0,
        date(2024, 1, 2): 12.0,
        date(2024, 1, 3): 28.0,
        date(2024, 1, 4): 55.0,
        date(2024, 1, 5): 0.2,  # dry day (<1.0mm) breaks wet spell
        # Jan 6 missing
        date(2024, 1, 7): 110.0,
    }
    summ = compute_daily_precipitation_research_summary("ghcn:TEST", 2024, prcp_map)
    assert summ.completeness_status == IndexCompletenessStatus.PARTIAL
    assert summ.strict_annual_total_mm is None
    assert summ.raw_exploratory_total_mm == 205.2
    assert summ.wet_day_count == 4
    assert summ.rx1day_mm == 110.0
    assert summ.rx5day_mm == 95.2  # Jan 1..5 consecutive
    assert (
        summ.max_consecutive_wet_accum_mm == 110.0
    )  # Jan 7 single day > Jan 2..4 (95.0)
    assert summ.exceedance_days_ge_10mm == 4
    assert summ.exceedance_days_ge_20mm == 3
    assert summ.exceedance_days_ge_25mm == 3
    assert summ.exceedance_days_ge_50mm == 2
    assert summ.exceedance_days_ge_100mm == 1

    # Rainfall episodes: Jan 2..4 (95mm, CONFIRMED both ends) and Jan 7 (110mm, interrupted/right-censored)
    eps = detect_daily_rainfall_episodes(
        "ghcn:TEST", prcp_map, min_total_mm=25.0, is_synthetic=True
    )
    assert len(eps) == 2
    assert eps[0].total_precipitation_mm == 95.0
    assert eps[0].peak_daily_accumulation_mm == 55.0
    assert eps[0].start_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert eps[0].end_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert (
        eps[1].start_boundary_status
        == EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
    )
    assert eps[1].end_boundary_status == EpisodeBoundaryStatus.RIGHT_CENSORED
    assert eps[1].verified_storm is False


def test_met5_multi_duration_windows_no_disaggregation_and_overlap_guard() -> None:
    t0 = datetime(2024, 5, 1, 0, 0, tzinfo=UTC)
    # Only 6-hour non-overlapping intervals -> 1h and 3h MUST be NOT_AVAILABLE (never divide 6h by 6!)
    obs_6h = [
        _make_isd_obs(
            "precipitation", t0 + timedelta(hours=6), 10.0, unit="mm", interval_h=6.0
        ),
        _make_isd_obs(
            "precipitation", t0 + timedelta(hours=12), 20.0, unit="mm", interval_h=6.0
        ),
        _make_isd_obs(
            "precipitation", t0 + timedelta(hours=18), 5.0, unit="mm", interval_h=6.0
        ),
        _make_isd_obs(
            "precipitation", t0 + timedelta(hours=24), 15.0, unit="mm", interval_h=6.0
        ),
    ]
    wins = {
        w.duration_hours: w
        for w in compute_multi_duration_precipitation_windows("isd:TEST", obs_6h)
    }
    assert wins[1].window_completeness == "NOT_AVAILABLE"
    assert wins[1].strict_complete_max_mm is None
    assert wins[3].window_completeness == "NOT_AVAILABLE"
    assert wins[6].window_completeness == "COMPLETE"
    assert wins[6].strict_complete_max_mm == 20.0
    assert wins[12].window_completeness == "COMPLETE"
    assert wins[12].strict_complete_max_mm == 30.0
    assert wins[24].window_completeness == "COMPLETE"
    assert wins[24].strict_complete_max_mm == 50.0
    assert wins[48].window_completeness == "PARTIAL"
    assert wins[48].strict_complete_max_mm is None


def test_met5_wind_units_circular_direction_calm_irregular_and_compound_evt() -> None:
    assert ms_to_kmh(15.0) == 54.0
    assert kmh_to_ms(72.0) == 20.0

    # Circular wind direction: 359° and 1° MUST average to 0° (NOT 180°!), calm NEVER assigned North
    circ = compute_circular_wind_direction_stats(
        "isd:TEST",
        [
            (10.0, 359.0, "N"),
            (10.0, 1.0, "N"),
            (0.0, None, "C"),
            (5.0, None, "V"),
            (8.0, None, None),
        ],
    )
    assert circ.valid_direction_count == 2
    assert circ.calm_count == 1
    assert circ.variable_direction_count == 1
    assert circ.unknown_direction_count == 1
    assert circ.unit_circular_mean_deg is not None
    assert circ.unit_circular_mean_deg < 0.5 or circ.unit_circular_mean_deg > 359.5
    assert circ.calm_assigned_fake_north is False
    # MET-5R: all_valid_scalar_mean_speed_ms includes all 5 valid speed obs (6.6 m/s),
    # while direction_paired_scalar_mean_speed_ms is strictly the 2 direction-paired obs (10.0 m/s)
    assert circ.scalar_mean_speed_ms == 6.6
    assert circ.all_valid_scalar_mean_speed_ms == 6.6
    assert circ.direction_paired_scalar_mean_speed_ms == 10.0
    assert (
        circ.vector_mean_speed_ms is not None
        and circ.vector_mean_speed_ms <= circ.direction_paired_scalar_mean_speed_ms
    )

    # MET-5R: Balanced opposite directions (0° and 180°) -> resultant length ~0 -> mean direction UNDEFINED (None)
    balanced = compute_circular_wind_direction_stats(
        "isd:BALANCED",
        [(10.0, 0.0, "N"), (10.0, 180.0, "N")],
    )
    assert balanced.resultant_vector_length_r is not None
    assert balanced.resultant_vector_length_r < 1e-3
    assert balanced.unit_circular_mean_deg is None
    assert balanced.vector_mean_direction_deg is None
    assert balanced.circular_mean_defined is False

    # Wind + gust conflict detection + irregular reporting gap + compound temporal alignment
    t0 = datetime(2024, 11, 10, 6, 0, tzinfo=UTC)
    obs = [
        _make_isd_obs("wind_speed_10m", t0, 16.0),
        _make_isd_obs("wind_direction_10m", t0, 220.0, unit="deg"),
        _make_isd_obs("wind_gust_10m", t0, 24.0),
        # 1 hour later -> point SYNOP/METAR reports CANNOT prove continuous exceedance!
        _make_isd_obs("wind_speed_10m", t0 + timedelta(hours=1), 18.0),
        _make_isd_obs(
            "wind_gust_10m", t0 + timedelta(hours=1), 15.0
        ),  # gust < sustained conflict
        # 6 hours later -> isolated irregular exceedance
        _make_isd_obs("wind_speed_10m", t0 + timedelta(hours=7), 21.0),
        # Sub-daily 6h rainfall covering (t0-3h, t0+3h] -> contains point obs t0 and t0+1h
        _make_isd_obs(
            "precipitation", t0 + timedelta(hours=3), 22.5, unit="mm", interval_h=6.0
        ),
    ]
    w_sum = analyze_station_wind_and_gusts("isd:TEST", obs)
    assert w_sum.max_observed_wind_ms == 21.0
    assert w_sum.max_observed_gust_ms == 24.0
    assert w_sum.gust_lt_sustained_conflict_count == 1
    # MET-5R: Point SYNOP/METAR observations NEVER produce VERIFIED_CONTINUOUS_INTERVAL
    assert w_sum.verified_continuous_wind_episodes_ge_15ms == 0
    assert w_sum.continuity_unknown_sequences_ge_15ms == 1
    assert w_sum.irregular_wind_sequences_ge_15ms == 1

    cands = detect_compound_wind_rainfall_candidates(
        "isd:TEST", obs, min_precip_mm=10.0, min_wind_or_gust_ms=15.0
    )
    assert len(cands) == 1
    # MET-5R: Point wind inside accumulation window is NOT verified simultaneous overlap
    assert (
        cands[0].temporal_alignment_class
        == CompoundTemporalAlignment.POINT_OBSERVATION_WITHIN_ACCUMULATION_WINDOW
    )
    assert cands[0].verified_simultaneous_overlap_hours is None
    assert cands[0].max_overlapping_gust_ms == 24.0
    assert cands[0].verified_storm is False

    # EVT adequacy gate: 2 years ISD -> INSUFFICIENT_DATA, explicit AFET360 candidate criteria
    evt_isd = evaluate_extreme_value_readiness(
        "isd:TEST",
        "wind_speed_10m",
        method="GEV_BLOCK_MAXIMA",
        complete_eligible_years=2,
    )
    assert evt_isd.readiness_status == "INSUFFICIENT_DATA"
    assert evt_isd.return_levels_computed is False
    assert evt_isd.criteria_classification == "AFET360_CANDIDATE_RESEARCH_CRITERIA"
    evt_syn = evaluate_extreme_value_readiness(
        "syn:TEST",
        "precipitation",
        method="GPD_PEAKS_OVER_THRESHOLD",
        complete_eligible_years=30,
        declustered_exceedance_count=50,
        is_synthetic_fixture=True,
    )
    assert evt_syn.readiness_status == "ADEQUATE_SYNTHETIC_ONLY"


def test_met5_readonly_api_endpoints_and_empty_db_honesty() -> None:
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

    p_defs = client.get("/api/v1/meteorology/precipitation/definitions")
    assert p_defs.status_code == 200
    assert p_defs.json()["definition_count"] == 5

    w_defs = client.get("/api/v1/meteorology/wind/definitions")
    assert w_defs.status_code == 200
    assert w_defs.json()["definition_count"] == 8

    db_paths = (
        "/api/v1/meteorology/precipitation/overview",
        "/api/v1/meteorology/precipitation/extremes",
        "/api/v1/meteorology/precipitation/windows",
        "/api/v1/meteorology/precipitation/episodes",
        "/api/v1/meteorology/precipitation/coverage",
        "/api/v1/meteorology/wind/overview",
        "/api/v1/meteorology/wind/extremes",
        "/api/v1/meteorology/wind/gusts",
        "/api/v1/meteorology/wind/direction",
        "/api/v1/meteorology/wind/coverage",
        "/api/v1/meteorology/analysis/compound-weather",
        "/api/v1/meteorology/analysis/extreme-value-readiness",
        "/api/v1/meteorology/analysis/precipitation-wind-quality",
    )
    for path in db_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )

    async def _empty_db():
        mock_conn = AsyncMock()
        scalar_res = MagicMock()
        scalar_res.scalar_one.return_value = 0
        mock_conn.execute.return_value = scalar_res
        yield mock_conn

    app.dependency_overrides[operational_connection] = _empty_db
    ov = client.get("/api/v1/meteorology/wind/overview")
    assert ov.status_code == 200
    assert ov.json()["database_status"] == "CONNECTED_EMPTY"
    assert ov.json()["era5_wind_in_core_manifest"] is False
    assert ov.json()["official_warning"] is False
    app.dependency_overrides.clear()


def test_met5r_scientific_qa_hardening() -> None:
    import pytest

    # 1. Rx1day on isolated island surrounded by missing days -> NOT in any valid 5-day window
    # Explains why observed rx1day (156.0) can exceed max complete 5-day window (95.2) without error!
    island_map = {
        date(2023, 1, 1): 10.0,
        date(2023, 1, 2): 20.0,
        date(2023, 1, 3): 30.0,
        date(2023, 1, 4): 25.2,
        date(2023, 1, 5): 10.0,  # 5-day sum = 95.2
        # Sept 3 isolated island (no 5 consecutive days contain Sept 3)
        date(2023, 9, 3): 156.0,
        date(2023, 9, 4): 0.8,
        date(2023, 9, 5): 0.0,
    }
    summ_island = compute_daily_precipitation_research_summary(
        "ghcn:ISLAND", 2023, island_map
    )
    assert summ_island.rx1day_mm == 156.0
    assert summ_island.rx5day_mm == 95.2
    assert summ_island.daily_max_included_in_valid_five_day_window is False
    assert summ_island.valid_five_day_window_count == 1
    assert summ_island.expected_five_day_window_count == 361
    assert summ_island.fully_observed_annual_total_mm is None
    assert summ_island.etccdi_eligible_research_total_mm is None
    assert summ_island.wmo_compliant_climatological_total_mm is None

    # 2. Cross-year DJF winter (Dec 2023 + Jan/Feb 2024) vs incomplete year
    full_2024: dict[date, float] = {}
    d = date(2023, 12, 1)
    while d <= date(2024, 12, 31):
        full_2024[d] = 1.0
        d += timedelta(days=1)
    summ_full = compute_daily_precipitation_research_summary(
        "ghcn:FULL", 2024, full_2024
    )
    assert summ_full.fully_observed_annual_total_mm == 366.0
    assert summ_full.etccdi_eligible_research_total_mm == 366.0
    assert (
        summ_full.seasonal_raw_totals_mm["DJF_cross_year"] == 91.0
    )  # Dec 2023 (31) + Jan (31) + Feb 2024 (29)
    assert summ_full.daily_max_included_in_valid_five_day_window is True

    # 3. Input integrity validator: conflicting duplicate, mixed station, negative value
    def _d_obs(sid: str, dt: date, val: float | None) -> NormalizedStationObservation:
        return NormalizedStationObservation(
            provider_station_id=sid,
            source_dataset_id="noaa_ghcn_daily",
            variable_id="precipitation",
            observation_date=dt,
            time_precision="DAILY_LOCAL_NO_TIMESTAMP",
            timezone_evidence="UNKNOWN_OBSERVING_DAY_BOUNDARY",
            value=val,
            unit="mm",
            quality_status=ObservationQualityStatus.VALID,
            scientific_eligible=True,
            is_synthetic=True,
            quality_note="synthetic fixture",
        )

    with pytest.raises(ValueError, match="Conflicting duplicate"):
        validate_daily_precipitation_observations(
            "ghcn:S1",
            [
                _d_obs("S1", date(2024, 1, 1), 10.0),
                _d_obs("S1", date(2024, 1, 1), 12.0),
            ],
        )
    with pytest.raises(ValueError, match="Mixed station"):
        validate_daily_precipitation_observations(
            "ghcn:S1",
            [_d_obs("S1", date(2024, 1, 1), 10.0), _d_obs("S2", date(2024, 1, 2), 5.0)],
        )
    with pytest.raises(ValueError, match="negative"):
        validate_daily_precipitation_observations(
            "ghcn:S1",
            [_d_obs("S1", date(2024, 1, 1), -1.0)],
        )

    # 4. Multi-duration rejects mixed station identities
    t0 = datetime(2024, 5, 1, 6, 0, tzinfo=UTC)
    obs_a = _make_isd_obs("precipitation", t0, 10.0, unit="mm", interval_h=6.0)
    obs_b = obs_a.model_copy(update={"provider_station_id": "99999999999"})
    with pytest.raises(ValueError, match="Mixed station"):
        compute_multi_duration_precipitation_windows("isd:TEST", [obs_a, obs_b])
