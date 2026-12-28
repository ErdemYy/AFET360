"""TSUNAMI-7: Live Adapter Contracts, Offline Sea-Level Signal Replay QC, Official Bulletin
Contract & 56-GET API Tests.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.monitoring_readiness import (
    LIVE_ADAPTER_CONTRACTS,
    LIVE_INTEGRATION_STATUS,
    OfficialTsunamiBulletinContract,
    analyze_sea_level_signal_replay,
    evaluate_bulletin_active_state,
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


def test_ts7_live_adapters_contract_only_not_active() -> None:
    assert LIVE_INTEGRATION_STATUS == "CONTRACT_ONLY_NOT_ACTIVE"
    assert len(LIVE_ADAPTER_CONTRACTS) == 6
    assert all(a["worker_running"] is False for a in LIVE_ADAPTER_CONTRACTS)
    assert all(a["live_activation_status"] == "CONTRACT_ONLY_NOT_ACTIVE" for a in LIVE_ADAPTER_CONTRACTS)


def test_ts7_official_bulletin_rejects_afet360_and_handles_expiry_and_cancellation() -> None:
    now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        OfficialTsunamiBulletinContract(
            issuing_authority="AFET360 Research System",
            message_id="msg-bad",
            issue_time_utc=now,
            event_time_utc=now,
            revision_version="1",
            update_or_cancellation="INITIAL",
            affected_region="Aegean",
            official_status="WARNING",
            source_provenance="internal",
            expiry_utc=now + timedelta(hours=2),
            ingestion_latency_s=1.0,
        )

    expired = OfficialTsunamiBulletinContract(
        issuing_authority="KOERI-RETMC",
        message_id="msg-exp",
        issue_time_utc=now - timedelta(hours=5),
        event_time_utc=now - timedelta(hours=5),
        revision_version="1",
        update_or_cancellation="INITIAL",
        affected_region="Aegean",
        official_status="ADVISORY",
        source_provenance="KOERI-RETMC",
        expiry_utc=now - timedelta(hours=1),
        ingestion_latency_s=2.0,
    )
    assert evaluate_bulletin_active_state(expired, now_utc=now) == "EXPIRED_NOT_ACTIVE"

    cancelled = OfficialTsunamiBulletinContract(
        issuing_authority="KOERI-RETMC",
        message_id="msg-can",
        issue_time_utc=now,
        event_time_utc=now - timedelta(hours=1),
        revision_version="2",
        update_or_cancellation="CANCELLATION",
        affected_region="Aegean",
        official_status="CANCELLED",
        source_provenance="KOERI-RETMC",
        expiry_utc=now + timedelta(hours=2),
        ingestion_latency_s=1.5,
    )
    assert evaluate_bulletin_active_state(cancelled, now_utc=now) == "CANCELLED_NOT_ACTIVE"


def test_ts7_signal_replay_detides_and_preserves_negative_withdrawal() -> None:
    # 6 hours of 1-minute samples: pure M2 tide + negative withdrawal (-0.30 m) + crest (+0.45 m)
    t_s = [float(i * 60) for i in range(360)]
    w_m2 = 2.0 * math.pi / (12.4206 * 3600.0)
    levels: list[float | None] = [0.25 * math.sin(w_m2 * ti) for ti in t_s]
    # Inject tsunami-like withdrawal then crest at minutes 200..215
    for i in range(200, 206):
        levels[i] = float(levels[i] or 0.0) - 0.30
    for i in range(206, 214):
        levels[i] = float(levels[i] or 0.0) + 0.45
    levels[50] = None  # missing observation

    qc = analyze_sea_level_signal_replay(t_s, levels)
    assert qc["status"] == "OFFLINE_REPLAY_QC_COMPLETE"
    assert qc["missing_count"] == 1
    assert qc["negative_withdrawals_preserved"] is True
    assert qc["min_negative_residual_m"] < -0.20
    assert qc["max_positive_residual_m"] > 0.30
    assert qc["wave_arrival_candidate_s"] is not None
    assert qc["algorithmic_candidate_is_confirmed_tsunami"] is False
    assert qc["false_alarm_rate_calibrated"] is False


def test_ts7_api_56_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/monitoring/adapters",
        "/api/v1/tsunami/monitoring/signal-replay",
        "/api/v1/tsunami/monitoring/bulletins",
        "/api/v1/tsunami/monitoring/readiness",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["official_tsunami_warning"] is False

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) >= 56
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}
