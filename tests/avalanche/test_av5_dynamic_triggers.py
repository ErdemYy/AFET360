"""AVALANCHE-5: Dynamic Meteorological Trigger Research Engine, Migration av_0006 & 93-Route API Tests.

All synthetic time series in this file are strictly analytical unit-test fixtures and NEVER reported
as real Turkiye meteorological observations or avalanche accuracy.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.dynamic_triggers_engine import (
    AV5_LITERATURE_REGISTRY,
    AV5_METHOD_SPECS,
    AV5_METHOD_VERSION,
    IMMUTABLE_AV5_STATUS,
    build_strict_as_of_envelope,
    compute_hourly_wind_metrics,
    compute_rain_on_snow_context,
    compute_snow_storage_context,
    compute_snowfall_we_rolling_windows,
    compute_warming_and_freeze_thaw_metrics,
    compute_wind_snow_transport_context,
    deaccumulate_era5_land_variable,
    evaluate_compound_dynamic_triggers,
    match_historical_events_strict,
    validate_hourly_series_qa,
)
from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_av5_registries_and_immutable_statuses() -> None:
    assert AVALANCHE_PHASE == "AVALANCHE-5"
    assert AVALANCHE_SCHEMA_REVISION == "av_0006_dynamic_triggers"
    assert AVALANCHE_DOWN_REVISION == "av_0005_release_susceptibility"
    assert AV5_METHOD_VERSION == "av5.dynamic_triggers.v1"
    assert len(AV5_LITERATURE_REGISTRY) >= 8
    assert len(AV5_METHOD_SPECS) == 6
    assert IMMUTABLE_AV5_STATUS["official_avalanche_warning"] is False
    assert IMMUTABLE_AV5_STATUS["actual_wind_loading_validated"] is False
    assert IMMUTABLE_AV5_STATUS["dynamic_trigger_indicator_is_event_probability"] is False
    assert IMMUTABLE_AVALANCHE_STATUS["dynamic_trigger_indicator_is_event_probability"] is False


def test_av5_temporal_qa_deaccumulation_reset_negative_and_unit_mismatch() -> None:
    t0 = datetime(2020, 2, 1, 0, 0, tzinfo=UTC)
    ts = [t0 + timedelta(hours=h) for h in range(26)]
    qa = validate_hourly_series_qa(ts)
    assert qa["qa_status"] == "PASS"
    assert qa["duplicate_count"] == 0
    assert qa["missing_hour_count"] == 0

    # Duplicate timestamp & missing hour QA
    qa_dup = validate_hourly_series_qa([t0, t0, t0 + timedelta(hours=1)])
    assert qa_dup["qa_status"] == "FAIL_TEMPORAL_INTEGRITY"
    assert qa_dup["duplicate_count"] == 1

    qa_gap = validate_hourly_series_qa([t0, t0 + timedelta(hours=3)])
    assert qa_gap["qa_status"] == "PARTIAL_MISSING_HOURS"
    assert qa_gap["missing_hour_count"] == 2

    # ERA5-Land daily reset at 01:00 UTC + valid monotonic steps
    t_reset = [datetime(2020, 2, 1, 1, 0, tzinfo=UTC) + timedelta(hours=h) for h in range(4)]
    deacc_ok = deaccumulate_era5_land_variable(t_reset, [0.002, 0.005, 0.009, 0.011], variable_name="sf")
    assert deacc_ok["values_mm"][0] == pytest.approx(2.0)
    assert deacc_ok["values_mm"][1] == pytest.approx(3.0)
    assert deacc_ok["values_mm"][2] == pytest.approx(4.0)
    assert deacc_ok["values_mm"][3] == pytest.approx(2.0)

    # Non-monotonic negative delta MUST fail closed via MET-0R contract!
    with pytest.raises(ValueError, match="Non-monotonic"):
        deaccumulate_era5_land_variable(t_reset, [0.002, 0.005, 0.003, 0.006], variable_name="sf")

    # Unit mismatch MUST raise ValueError fail-closed
    with pytest.raises(ValueError, match="Unit mismatch"):
        deaccumulate_era5_land_variable(t_reset, [0.002, 0.005, 0.009, 0.011], variable_name="sf", expected_units="m", actual_units="mm")


def test_av5_snowfall_we_rolling_strict_completeness_and_no_10_to_1_hn() -> None:
    t0 = datetime(2020, 2, 1, 0, 0, tzinfo=UTC)
    ts = [t0 + timedelta(hours=h) for h in range(72)]
    hourly_sf = [1.0] * 72  # 1 mm WE/h -> 24h=24mm, 48h=48mm, 72h=72mm
    res = compute_snowfall_we_rolling_windows(ts, hourly_sf)
    assert res["windows"]["SF_WE_24H"][-1] == pytest.approx(24.0)
    assert res["windows"]["SF_WE_48H"][-1] == pytest.approx(48.0)
    assert res["windows"]["SF_WE_72H"][-1] == pytest.approx(72.0)
    assert res["hn24_cm"] is None
    assert res["fixed_10_to_1_slr_used"] is False

    # Missing hour inside 24h window MUST yield None + MEASUREMENT_SUPPORT_INSUFFICIENT!
    hourly_gap = list(hourly_sf)
    hourly_gap[60] = None
    res_g = compute_snowfall_we_rolling_windows(ts, hourly_gap)
    assert res_g["windows"]["SF_WE_24H"][-1] is None
    assert res_g["window_statuses"]["SF_WE_24H"][-1] == "MEASUREMENT_SUPPORT_INSUFFICIENT"


def test_av5_wind_calm_circular_wrap_and_sx_direction_mismatch() -> None:
    # Calm wind (u=0.1, v=0.1 -> speed ~0.14 < 0.5) -> dir MUST be None!
    # Circular wrap: 355 deg (u=+sin5, v=-cos5) & 5 deg (u=-sin5, v=-cos5) -> mean ~ 0 deg!
    u = [0.1, 0.8716, -0.8716]
    v = [0.1, -9.9619, -9.9619]
    wd = compute_hourly_wind_metrics(u, v)
    assert wd["is_calm"][0] is True
    assert wd["wind_dir_from_deg"][0] is None
    assert wd["summary"]["circular_mean_wind_from_deg"] in (0.0, 360.0) or (
        wd["summary"]["circular_mean_wind_from_deg"] < 1.0 or wd["summary"]["circular_mean_wind_from_deg"] > 359.0
    )
    assert wd["grid_wind_is_not_local_slope_wind"] is True

    sx_4 = {
        "W_270": {"azimuth_deg": 270.0, "mean_sx_deg": 4.2},
        "NW_315": {"azimuth_deg": 315.0, "mean_sx_deg": 3.1},
        "N_000": {"azimuth_deg": 0.0, "mean_sx_deg": 2.0},
        "SW_225": {"azimuth_deg": 225.0, "mean_sx_deg": 5.0},
    }
    # East wind (90 deg) has NO supported AV-4R Sx azimuth -> fail-closed!
    ws_unsup = compute_wind_snow_transport_context(10.0, 90.0, 80.0, 20.0, sx_4)
    assert ws_unsup["status"] == "SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION"
    assert ws_unsup["indicator_score_0_1"] is None
    assert ws_unsup["actual_wind_loading_validated"] is False

    # West wind (275 deg) matches W_270 (diff 5 deg <= 22.5)
    ws_ok = compute_wind_snow_transport_context(10.0, 275.0, 80.0, 20.0, sx_4)
    assert ws_ok["status"] == "COMPUTED_RESEARCH_INDICATOR_ONLY"
    assert ws_ok["matched_sx_azimuth_key"] == "W_270"
    assert ws_ok["actual_wind_loading_validated"] is False


def test_av5_warming_freeze_thaw_rain_on_snow_and_compound_missingness() -> None:
    t0 = datetime(2020, 2, 1, 0, 0, tzinfo=UTC)
    ts = [t0 + timedelta(hours=h) for h in range(25)]
    # Rises from -4 C to +4 C crossing 0 C once
    t2m = [-4.0 + (8.0 * h / 24.0) for h in range(25)]
    ft = compute_warming_and_freeze_thaw_metrics(ts, t2m)
    assert ft["summary"]["max_dt_24h_c"] == pytest.approx(8.0)
    assert ft["summary"]["zero_c_crossing_count"] == 1
    assert ft["t2m_is_not_snow_surface_temperature"] is True

    # Rain-on-Snow: positive case, no snow (SWE=0), missing SWE, negative rain proxy
    ros_pos = compute_rain_on_snow_context(12.0, 2.0, 50.0, 2.5)
    assert ros_pos["ros_research_flag"] is True
    assert ros_pos["rain_proxy_mm"] == pytest.approx(10.0)

    ros_no_snow = compute_rain_on_snow_context(12.0, 2.0, 0.0, 2.5)
    assert ros_no_snow["ros_research_flag"] is False
    assert ros_no_snow["status"] == "NO_SNOW_PACK_PRESENT"

    ros_miss = compute_rain_on_snow_context(12.0, 2.0, None, 2.5)
    assert ros_miss["status"] == "INSUFFICIENT_INPUTS"

    ros_neg = compute_rain_on_snow_context(2.0, 8.0, 50.0, 0.5)
    assert ros_neg["status"] == "PHYSICAL_INCONSISTENCY_NEGATIVE_RAIN_PROXY"
    assert ros_neg["rain_proxy_mm"] is None

    # Compound missingness: ZERO silent weight redistribution!
    cmp = evaluate_compound_dynamic_triggers(
        {
            "NEW_SNOW_LOADING_CONTEXT": 0.8,
            "WIND_SNOW_TRANSPORT_ENVIRONMENT": None,
            "RAPID_WARMING_CONTEXT": 0.4,
            "FREEZE_THAW_CONTEXT": 0.3,
            "RAIN_ON_SNOW_CONTEXT": 0.0,
            "SNOWMELT_CONTEXT": 0.2,
        }
    )
    assert cmp["compound_status"] == "COMPOUND_UNASSESSED_MISSING_COMPONENTS"
    assert cmp["compound_research_score_0_1"] is None
    assert cmp["silent_weight_redistribution_used"] is False
    assert cmp["dynamic_trigger_indicator_is_event_probability"] is False

    # Snow storage separation
    st = compute_snow_storage_context(ts, [100.0] * 25, [40.0] * 25, [250.0] * 25, [10.0] * 25, [0.0] * 25)
    assert st["swe_increase_is_not_pure_snowfall"] is True
    assert st["state_diff_separated_from_flux"] is True


def test_av5_strict_as_of_leakage_and_historical_event_matching() -> None:
    t0 = datetime(2020, 2, 1, 0, 0, tzinfo=UTC)
    t1 = datetime(2020, 2, 10, 23, 0, tzinfo=UTC)
    env = build_strict_as_of_envelope(
        source_id="ecmwf_era5_land_hourly_cds",
        source_class="RETROSPECTIVE_REANALYSIS",
        observation_time_utc=t1,
        valid_start_utc=t0,
        valid_end_utc=t1,
        retrieval_time_utc=datetime(2026, 12, 27, 11, 0, tzinfo=UTC),
        information_cutoff_utc=datetime(2020, 2, 5, 0, 0, tzinfo=UTC),
    )
    assert env["strict_as_of_eligible"] is False
    assert env["temporal_leakage_detected"] is True

    hm = match_historical_events_strict(
        [{"canonical_event_id": "ev1", "geometry_type": "SETTLEMENT_CENTROID", "temporal_precision": "EXACT_DAY"}],
        [{"episode_id": "ep_2020_02", "status": "VERIFIED_COMPLETE", "year_month": "2020-02"}],
    )
    assert hm["insufficient_event_support_count"] == 1
    assert hm["negative_label_count"] == 0


def test_av5_93_read_only_api_endpoints_and_migration_av0006_parity() -> None:
    settings = Settings(
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)
    schema = app.openapi()
    av_get_paths = sorted(
        p for p, ops in schema["paths"].items() if p.startswith("/api/v1/avalanche") and "get" in ops
    )
    assert len(av_get_paths) == 93
    for p in av_get_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/avalanche/triggers/overview",
        "/api/v1/avalanche/triggers/sources",
        "/api/v1/avalanche/triggers/methods",
        "/api/v1/avalanche/triggers/coverage",
        "/api/v1/avalanche/triggers/observations",
        "/api/v1/avalanche/triggers/snowfall",
        "/api/v1/avalanche/triggers/snow-storage",
        "/api/v1/avalanche/triggers/wind",
        "/api/v1/avalanche/triggers/wind-snow-transport",
        "/api/v1/avalanche/triggers/warming",
        "/api/v1/avalanche/triggers/freeze-thaw",
        "/api/v1/avalanche/triggers/rain-on-snow",
        "/api/v1/avalanche/triggers/snowmelt",
        "/api/v1/avalanche/triggers/compound",
        "/api/v1/avalanche/triggers/episodes",
        "/api/v1/avalanche/triggers/pra-matches",
        "/api/v1/avalanche/triggers/historical-matches",
        "/api/v1/avalanche/triggers/temporal-readiness",
        "/api/v1/avalanche/triggers/data-quality",
        "/api/v1/avalanche/triggers/artifacts",
    ):
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/triggers/overview").status_code == 503

    # Verify av_0006 SQL has 0 BYTEA and grants SELECT-only to afet360_app
    sql_path = Path(__file__).resolve().parents[2] / "infrastructure" / "alembic" / "versions" / "av_0006_dynamic_triggers.sql"
    sql_txt = sql_path.read_text(encoding="utf-8")
    sql_non_comment = "\n".join(
        line for line in sql_txt.splitlines() if not line.strip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert "GRANT SELECT ON" in sql_txt
    assert "TO afet360_app;" in sql_txt
