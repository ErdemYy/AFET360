"""TSUNAMI-8: 9-Class Scientific Verification, Compatibility-Gated Metrics, 11-Axis Uncertainty,
ML Readiness Matrix & 60-GET API Tests.
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.verification_engine import (
    ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION,
    ML_TRAINING_READINESS_MATRIX,
    NINE_CLASS_VERIFICATION_PROTOCOL,
    compute_compatible_verification_metrics,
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


def test_ts8_nine_classes_eleven_axes_and_ml_readiness() -> None:
    assert len(NINE_CLASS_VERIFICATION_PROTOCOL) == 9
    assert all(c["is_scientific_model_validation"] is False for c in NINE_CLASS_VERIFICATION_PROTOCOL)
    assert len(ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION) == 11
    assert ML_TRAINING_READINESS_MATRIX["model_status"] == "MODEL_NOT_TRAINED"
    assert ML_TRAINING_READINESS_MATRIX["calibration_status"] == "NOT_CALIBRATED"
    assert ML_TRAINING_READINESS_MATRIX["ml_training_executed_in_tsunami_master"] is False
    assert len(ML_TRAINING_READINESS_MATRIX["dimensions"]) == 8


def test_ts8_incompatible_pairs_return_null_and_compatible_pairs_compute_metrics() -> None:
    incompat = [
        {"observed": 3.8, "modeled": 1.2, "measurement_type_compatible": False, "datum_compatible": False, "sea_connectivity_verified": True},
        {"observed": 1.9, "modeled": 0.9, "measurement_type_compatible": False, "datum_compatible": False, "sea_connectivity_verified": True},
    ]
    res_in = compute_compatible_verification_metrics(incompat, metric_domain="runup_vs_offshore")
    assert res_in["bias"] is None and res_in["mae"] is None and res_in["rmse"] is None

    compat = [
        {"observed": 15.0, "modeled": 12.0, "measurement_type_compatible": True, "datum_compatible": True, "sea_connectivity_verified": True},
        {"observed": 14.0, "modeled": 12.0, "measurement_type_compatible": True, "datum_compatible": True, "sea_connectivity_verified": True},
    ]
    res_ok = compute_compatible_verification_metrics(compat, metric_domain="arrival_min")
    assert res_ok["compatible_pair_count"] == 2
    assert res_ok["bias"] == -2.5
    assert res_ok["mae"] == 2.5
    assert res_ok["is_operational_validation"] is False


def test_ts8_api_60_readonly_endpoints_empty_and_503() -> None:
    client = _make_client(_EmptyDbConn())
    new_paths = [
        "/api/v1/tsunami/verification/classes",
        "/api/v1/tsunami/verification/metrics",
        "/api/v1/tsunami/verification/uncertainty",
        "/api/v1/tsunami/verification/ml-readiness",
    ]
    for path in new_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["model_status"] == "MODEL_NOT_TRAINED"
        assert body["calibration_status"] == "NOT_CALIBRATED"

    broken = _make_client(_BrokenDbConn())
    for path in new_paths:
        assert broken.get(path).status_code == 503

    schema = client.get("/openapi.json").json()
    ts_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/v1/tsunami")}
    assert len(ts_paths) == 60
    for p, ops in ts_paths.items():
        assert set(ops.keys()) == {"get"}
