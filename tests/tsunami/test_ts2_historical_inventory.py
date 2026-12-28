"""TSUNAMI-2: Historical Tsunami Inventory, BCE/CE Temporal Precision, Turkey Impact Evidence,
Event Reconciliation, Open-License Field Surveys, Sea-Level QC & 32-GET API Tests.
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.historical_inventory import (
    CURATED_ACADEMIC_FIELD_SURVEYS,
    RESTRICTED_SEA_LEVEL_NETWORKS,
    SeaLevelObservationPoint,
    evaluate_sea_level_series_qc,
    format_temporal_fields,
    normalize_noaa_event,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> _EmptyResult:
        return self

    def all(self) -> list[dict[str, Any]]:
        return []


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def _make_client(conn_override: Any) -> TestClient:
    settings = Settings.model_validate(
        {
            "env": "development",
            "database_url": SecretStr(
                "postgresql+psycopg://afet360_app:test_pass@127.0.0.1:5432/afet360"
            ),
            "cors_origins": ["http://127.0.0.1:3000"],
        }
    )
    app = create_app(settings)

    async def _dep() -> Any:
        yield conn_override

    app.dependency_overrides[operational_connection] = _dep
    return TestClient(app, base_url="http://127.0.0.1")


def test_ts2_ancient_bce_and_coarse_temporal_precision_no_fabrication() -> None:
    era, cal, prec, ts = format_temporal_fields(-1610, None, None, None, None, None)
    assert era == "BCE"
    assert cal == "PROLEPTIC_HISTORICAL_BCE"
    assert prec == "YEAR_ONLY"
    assert ts is None  # NEVER fabricate 00:00:00Z!

    era2, cal2, prec2, ts2 = format_temporal_fields(365, 7, 21, None, None, None)
    assert era2 == "CE"
    assert cal2 == "JULIAN_HISTORICAL_PRE_1582"
    assert prec2 == "DAY_PRECISION"
    assert ts2 is None

    era3, cal3, prec3, ts3 = format_temporal_fields(2020, 10, 30, 11, 51, 27.0)
    assert era3 == "CE"
    assert cal3 == "GREGORIAN_CE"
    assert prec3 == "EXACT_UTC_TIMESTAMP"
    assert ts3 == "2020-10-30T11:51:27Z"


def test_ts2_turkey_impact_never_claimed_from_external_coords_alone() -> None:
    raw = {
        "id": 99999,
        "year": 1956,
        "month": 7,
        "day": 9,
        "hour": 3,
        "minute": 11,
        "latitude": 36.64,
        "longitude": 25.96,
        "country": "GREECE",
        "locationName": "AMORGOS",
        "eventValidity": 4,
        "causeCode": 1,
        "eqMagnitude": 7.7,
        "maxWaterHeight": 25.0,
    }
    ev_no_tr = normalize_noaa_event(raw, runup_count_total=15, turkey_runup_count=0)
    assert ev_no_tr.turkey_coastal_impact_verified is False
    assert ev_no_tr.auto_merged is False

    ev_with_tr = normalize_noaa_event(raw, runup_count_total=15, turkey_runup_count=3)
    assert ev_with_tr.turkey_coastal_impact_verified is True


def test_ts2_academic_license_discipline_and_fail_closed_networks() -> None:
    for rec in CURATED_ACADEMIC_FIELD_SURVEYS:
        assert rec.digitized_from_figure is False
        if not rec.license_allows_data_extraction:
            assert rec.extraction_level == "METADATA_REFERENCE_ONLY"
            assert rec.runup_m is None

    restricted_ids = {n["source_id"] for n in RESTRICTED_SEA_LEVEL_NETWORKS}
    assert "hgm_tudes_turkish_tide_gauges" in restricted_ids
    assert all(n["access_status"] == "BLOCKED_PERMISSION_REQUIRED" for n in RESTRICTED_SEA_LEVEL_NETWORKS)


def test_ts2_sea_level_qc_preserves_negative_withdrawal_and_blocks_monthly_tsunami() -> None:
    pts = [
        SeaLevelObservationPoint(
            timestamp_utc="2020-10-30T12:00:00Z",
            raw_sea_level_m=0.10,
            predicted_astronomical_tide_m=0.12,
            residual_sea_level_anomaly_m=-0.45,  # Negative wave withdrawal!
            quality_flag="GOOD",
        ),
        SeaLevelObservationPoint(
            timestamp_utc="2020-10-30T12:05:00Z",
            raw_sea_level_m=0.95,
            predicted_astronomical_tide_m=0.12,
            residual_sea_level_anomaly_m=0.83,
            quality_flag="GOOD",
        ),
    ]
    hf_qc = evaluate_sea_level_series_qc(pts, sampling_interval_s=60.0, station_id="ioc_test")
    assert hf_qc["sampling_resolution_sufficient_for_tsunami"] is True
    assert hf_qc["min_negative_withdrawal_m"] == -0.45
    assert hf_qc["has_observed_negative_withdrawal"] is True
    assert hf_qc["derived_tsunami_wave_height_m"] == 1.28

    # Monthly PSMSL archive MUST NOT fabricate tsunami wave height or arrival time
    monthly_qc = evaluate_sea_level_series_qc(
        pts, sampling_interval_s=2592000.0, station_id="psmsl_test"
    )
    assert monthly_qc["sampling_resolution_sufficient_for_tsunami"] is False
    assert monthly_qc["derived_tsunami_wave_height_m"] is None
    assert monthly_qc["derived_arrival_time_utc"] is None


def test_ts2_api_32_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/history/events",
        "/api/v1/tsunami/history/runups",
        "/api/v1/tsunami/history/reconciliation",
        "/api/v1/tsunami/history/field-surveys",
        "/api/v1/tsunami/history/atlas-summary",
        "/api/v1/tsunami/sea-level/stations",
        "/api/v1/tsunami/sea-level/observations",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"
        assert body["official_tsunami_warning"] is False
        assert body["model_status"] == "MODEL_NOT_TRAINED"

    # 503 on DB unavailable
    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    # OpenAPI parity: 32 read-only GET endpoints, 0 write routes
    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) == 32
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}, f"Non-GET method on {p}: {ops.keys()}"
