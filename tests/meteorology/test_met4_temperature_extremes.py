"""MET-4 / MET-4R Temperature Extremes, Heatwave, Cold-Wave, Frost/Ice, Tropical Night,
Compound Day/Night Heat, EHF/Heat-Stress Feasibility & Read-Only API Tests."""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.climatology_engine import IndexCompletenessStatus
from afet360_api.meteorology.temperature_extremes import (
    MET4_CONCEPT_REGISTRY,
    MET4_EPISODE_DEFINITIONS,
    EpisodeBoundaryStatus,
    TemperatureHazardConcept,
    compare_episode_definitions,
    compute_frost_and_ice_season_summary,
    detect_cold_wave_episodes,
    detect_compound_day_night_heat,
    detect_heatwave_episodes,
    evaluate_ehf_and_heat_stress_feasibility,
    validate_temperature_series_for_episodes,
)
from afet360_api.operational.routes import operational_connection


def _date_range(start: date, end: date) -> list[date]:
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def test_met4_concepts_heatwave_durations_and_missing_day_handling() -> None:
    assert len(MET4_CONCEPT_REGISTRY) == 13
    assert len(MET4_EPISODE_DEFINITIONS) == 10
    official = [c for c in MET4_CONCEPT_REGISTRY if c.is_official_warning]
    assert len(official) == 1
    assert official[0].concept_id == TemperatureHazardConcept.OFFICIAL_WARNING
    for d in MET4_EPISODE_DEFINITIONS:
        assert d.official_warning is False

    # 7-day hot spell (Jul 1..7), 4-day hot spell (Jul 10..13), and 2+gap+2 (Jul 16,17 + missing 18 + 19,20)
    dates = _date_range(date(2024, 7, 1), date(2024, 7, 17)) + _date_range(
        date(2024, 7, 19), date(2024, 7, 25)
    )
    vals = np.full(len(dates), 25.0)
    for i, d in enumerate(dates):
        if date(2024, 7, 1) <= d <= date(2024, 7, 7):
            vals[i] = 36.0
        elif date(2024, 7, 10) <= d <= date(2024, 7, 13):
            vals[i] = 34.0
        elif d in {
            date(2024, 7, 16),
            date(2024, 7, 17),
            date(2024, 7, 19),
            date(2024, 7, 20),
        }:
            vals[i] = 38.0

    th90 = {doy: 30.0 for doy in range(1, 366)}
    hw3 = detect_heatwave_episodes(
        "ghcn:TEST", dates, vals, tx90_thresholds=th90, min_duration_days=3
    )
    hw5 = detect_heatwave_episodes(
        "ghcn:TEST", dates, vals, tx90_thresholds=th90, min_duration_days=5
    )
    hw6 = detect_heatwave_episodes(
        "ghcn:TEST", dates, vals, tx90_thresholds=th90, min_duration_days=6
    )
    hw35 = detect_heatwave_episodes("ghcn:TEST", dates, vals, use_absolute_35c=True)

    # Gap on Jul 18 breaks 2+2 so it NEVER forms a 3-day episode
    assert len(hw3) == 2
    assert [e.duration_days for e in hw3] == [7, 4]
    assert hw3[0].peak_temperature_c == 36.0
    assert hw3[0].cumulative_exceedance_c == 42.0  # 7 * (36 - 30)
    assert hw3[0].start_boundary_status == EpisodeBoundaryStatus.LEFT_CENSORED
    assert hw3[0].end_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert hw3[0].continuity_unverified_by_missing_neighbor is True
    assert hw3[1].start_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert hw3[1].end_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert hw3[1].continuity_unverified_by_missing_neighbor is False
    assert len(hw5) == 1
    assert len(hw6) == 1
    assert len(hw35) == 1  # Jul 1..7 >= 35°C; Jul 10..13 is 34°C (<35)

    comp = compare_episode_definitions(
        {"hw_tx90p_3d": hw3, "hw_abs35c_3d": hw35},
        eligible_sample_count=1,
        missingness_fraction=0.05,
    )
    assert len(comp) == 2
    assert comp[0].high_episode_count_not_automatic_disaster_risk is True


def test_met4r_input_integrity_censoring_threshold_interruption_and_stable_ids() -> (
    None
):
    # Conflicting duplicate date MUST raise ValueError (no silent overwrite)
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        validate_temperature_series_for_episodes(
            "ghcn:TEST",
            [date(2024, 7, 1), date(2024, 7, 1)],
            np.array([35.0, 38.0]),
        )

    # Exact duplicate date is accounted without error
    clean, rep = validate_temperature_series_for_episodes(
        "ghcn:TEST",
        [date(2024, 7, 1), date(2024, 7, 1), date(2024, 7, 2)],
        np.array([35.0, 35.0, 36.0]),
    )
    assert rep.exact_duplicate_days == 1
    assert rep.unique_valid_days == 2
    assert len(clean) == 2

    # Source revision conflict, mixed entity IDs, invalid QC, unsorted dates rejected
    with pytest.raises(ValueError, match="Source revision conflict"):
        validate_temperature_series_for_episodes(
            "ghcn:TEST",
            [date(2024, 7, 1), date(2024, 7, 2)],
            np.array([35.0, 36.0]),
            source_revisions=["rev1", "rev2"],
        )
    with pytest.raises(ValueError, match="Mixed entity"):
        validate_temperature_series_for_episodes(
            "ghcn:TEST",
            [date(2024, 7, 1), date(2024, 7, 2)],
            np.array([35.0, 36.0]),
            entity_ids=["ghcn:A", "ghcn:B"],
        )
    with pytest.raises(ValueError, match="Invalid source QC"):
        validate_temperature_series_for_episodes(
            "ghcn:TEST",
            [date(2024, 7, 1), date(2024, 7, 2)],
            np.array([35.0, 36.0]),
            qc_eligible_mask=[True, False],
        )
    with pytest.raises(ValueError, match="Unsorted dates"):
        validate_temperature_series_for_episodes(
            "ghcn:TEST",
            [date(2024, 7, 2), date(2024, 7, 1)],
            np.array([36.0, 35.0]),
        )

    # Interrupted by MISSING_THRESHOLD vs RIGHT_CENSORED
    dates = _date_range(date(2024, 7, 1), date(2024, 7, 5))
    vals = np.array([25.0, 38.0, 39.0, 40.0, 41.0])
    th90: dict[int, float | None] = {doy: 30.0 for doy in range(1, 366)}
    # Remove threshold for Jul 5 (DOY 186 in non-leap 2001 calendar)
    doy_jul5 = (date(2001, 7, 5) - date(2001, 1, 1)).days + 1
    th90[doy_jul5] = None
    eps = detect_heatwave_episodes(
        "era5:cell_1",
        dates,
        vals,
        tx90_thresholds=th90,
        min_duration_days=3,
        entity_type="ERA5_NATIVE_CELL",
    )
    assert len(eps) == 1
    assert eps[0].start_boundary_status == EpisodeBoundaryStatus.CONFIRMED
    assert (
        eps[0].end_boundary_status
        == EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_THRESHOLD
    )
    # ERA5 entity MUST NOT inherit noaa_ghcn_daily default provenance
    assert eps[0].source_dataset_id == "derived-era5-single-levels-daily-statistics"

    # Stable composite episode_id MUST differ across threshold_version / cross_year_policy
    eps_v2 = detect_heatwave_episodes(
        "era5:cell_1",
        dates,
        vals,
        tx90_thresholds=th90,
        min_duration_days=3,
        entity_type="ERA5_NATIVE_CELL",
        threshold_version="1991_2020_linear_v1",
    )
    assert eps[0].episode_id != eps_v2[0].episode_id


def test_met4_cold_wave_cross_year_policy_and_frost_equality() -> None:
    # 6-day cold wave crossing Dec 29, 2023 -> Jan 3, 2024
    dates = _date_range(date(2023, 12, 26), date(2024, 1, 8))
    tmin = np.full(len(dates), 5.0)
    for i, d in enumerate(dates):
        if date(2023, 12, 29) <= d <= date(2024, 1, 3):
            tmin[i] = -6.0
    th10 = {doy: -2.0 for doy in range(1, 366)}

    cw_cross = detect_cold_wave_episodes(
        "ghcn:TEST",
        dates,
        tmin,
        tn10_thresholds=th10,
        min_duration_days=5,
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
    )
    cw_split = detect_cold_wave_episodes(
        "ghcn:TEST",
        dates,
        tmin,
        tn10_thresholds=th10,
        min_duration_days=5,
        cross_year_policy="SPLIT_AT_CALENDAR_YEAR",
    )
    assert len(cw_cross) == 1
    assert cw_cross[0].duration_days == 6
    assert cw_cross[0].crosses_calendar_year is True
    assert cw_cross[0].assigned_year == 2023
    assert cw_cross[0].peak_temperature_c == -6.0
    assert cw_cross[0].cumulative_exceedance_c == 24.0
    assert len(cw_split) == 0

    # Frost/Ice/TR strict inequality & MET-3R completeness alignment
    tx_map = {
        date(2024, 1, 10): 0.0,  # NOT ID (exact 0.0)
        date(2024, 1, 11): -0.1,  # ID
        date(2024, 4, 15): 12.0,
        date(2024, 7, 20): 35.0,
        date(2024, 11, 5): 8.0,
    }
    tn_map = {
        date(2024, 1, 10): 0.0,  # NOT FD (exact 0.0)
        date(2024, 1, 11): -2.5,  # FD
        date(2024, 4, 15): -0.5,  # Last spring frost
        date(2024, 7, 20): 20.0,  # NOT TR (exact 20.0)
        date(2024, 7, 21): 20.1,  # TR
        date(2024, 11, 5): -1.0,  # First autumn frost
    }
    fs = compute_frost_and_ice_season_summary("ghcn:TEST", 2024, tx_map, tn_map)
    assert fs.completeness_status_tmin == IndexCompletenessStatus.PARTIAL
    assert fs.frost_days_fd is None  # Strict annual withheld on partial year
    assert fs.ice_days_id is None
    assert fs.tropical_nights_tr is None
    assert fs.raw_exploratory_fd == 3
    assert fs.raw_exploratory_id == 1
    assert fs.raw_exploratory_tr == 1
    assert fs.last_spring_frost_date == date(2024, 4, 15)
    assert fs.first_autumn_frost_date == date(2024, 11, 5)
    assert fs.frost_free_span_verified is False
    assert fs.frost_free_span_days is None  # Missing days inside span -> unverified
    assert fs.surface_crop_damage_claim is False


def test_met4_compound_heat_alignment_and_ehf_heat_stress_feasibility() -> None:
    tx_map = {
        date(2024, 7, 1): 38.0,
        date(2024, 7, 2): 39.0,
        date(2024, 7, 3): 40.0,
        date(2024, 7, 4): 41.0,  # Unmatched TX-only day
        date(2024, 7, 6): 18.0,  # Physical conflict (Tmax < Tmin=25)
    }
    tn_map = {
        date(2024, 7, 1): 24.0,
        date(2024, 7, 2): 25.0,
        date(2024, 7, 3): 26.0,
        date(2024, 7, 5): 23.0,  # Unmatched TN-only day
        date(2024, 7, 6): 25.0,  # Physical conflict
    }
    th_tx = {doy: 35.0 for doy in range(1, 366)}
    th_tn = {doy: 22.0 for doy in range(1, 366)}

    with pytest.raises(ValueError, match="min_duration_days=3"):
        detect_compound_day_night_heat("ghcn:TEST", tx_map, tn_map, min_duration_days=5)

    comp = detect_compound_day_night_heat(
        "ghcn:TEST", tx_map, tn_map, tx90_thresholds=th_tx, tn90_thresholds=th_tn
    )
    assert comp.matched_valid_days == 3
    assert comp.tmax_lt_tmin_conflict_days == 1
    assert comp.unmatched_tx_only_days == 1
    assert comp.unmatched_tn_only_days == 1
    assert comp.compound_tx90p_tn90p_days == 3
    assert comp.compound_tx90p_tr20_days == 3
    assert len(comp.episodes_tx90p_tn90p) == 1
    ep = comp.episodes_tx90p_tn90p[0]
    assert ep.duration_days == 3
    assert ep.cumulative_exceedance_c == 12.0  # (3+4+5) daytime TX exceedance
    assert (
        ep.secondary_cumulative_exceedance_c == 9.0
    )  # (2+3+4) nighttime TN exceedance
    assert comp.health_impact_or_mortality_claim is False

    feas = evaluate_ehf_and_heat_stress_feasibility(
        baseline_distinct_years_tmean=10, has_30d_prior_acclimatization=False
    )
    by_id = {f.metric_id: f for f in feas}
    assert by_id["EHF"].validation_status == "NOT_VALIDATED"
    assert by_id["HEAT_INDEX"].validation_status == "NOT_AVAILABLE_MISSING_VARIABLES"
    assert (
        by_id["APPARENT_TEMPERATURE"].validation_status
        == "NOT_AVAILABLE_MISSING_VARIABLES"
    )
    assert by_id["UTCI"].validation_status == "NOT_AVAILABLE_MISSING_VARIABLES"
    assert all(f.health_risk_model_active is False for f in feas)


def test_met4_readonly_api_endpoints_and_empty_db_honesty() -> None:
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

    defs_resp = client.get("/api/v1/meteorology/temperature/definitions")
    assert defs_resp.status_code == 200
    defs_json = defs_resp.json()
    assert defs_json["definition_count"] == 10
    assert defs_json["official_warning"] is False

    db_paths = (
        "/api/v1/meteorology/temperature/overview",
        "/api/v1/meteorology/temperature/heatwaves",
        "/api/v1/meteorology/temperature/cold-waves",
        "/api/v1/meteorology/temperature/episodes/ep_demo_1",
        "/api/v1/meteorology/temperature/frost",
        "/api/v1/meteorology/temperature/tropical-nights",
        "/api/v1/meteorology/temperature/compound-heat",
        "/api/v1/meteorology/temperature/stations",
        "/api/v1/meteorology/temperature/coverage",
        "/api/v1/meteorology/temperature/quality",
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
    ov = client.get("/api/v1/meteorology/temperature/overview")
    assert ov.status_code == 200
    ov_j = ov.json()
    assert ov_j["database_status"] == "CONNECTED_EMPTY"
    assert ov_j["persisted_episodes"] == 0
    assert ov_j["era5_acquisition_status"] == "PARTIAL_PENDING_CDS_QUEUE"
    assert ov_j["offline_station_research_separate_from_live_db"] is True
    assert ov_j["official_warning"] is False
    app.dependency_overrides.clear()
