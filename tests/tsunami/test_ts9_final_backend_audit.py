"""TSUNAMI-9: Final Backend Audit, 60-GET OpenAPI Parity, Immutable Scientific Boundaries &
18-Document Codex TS-FE-01 Handoff Completeness Tests.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection

ROOT = Path(__file__).resolve().parents[2]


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


def test_ts9_openapi_exact_60_readonly_get_endpoints() -> None:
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
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _dep
    with TestClient(app, base_url="http://127.0.0.1") as client:
        schema = client.get("/openapi.json").json()
        ts_paths = {
            p: ops
            for p, ops in schema["paths"].items()
            if p.startswith("/api/v1/tsunami/")
        }
        assert len(ts_paths) == 60
        for p, ops in ts_paths.items():
            assert set(ops.keys()) == {"get"}, f"Non-GET method on {p}"


def test_ts9_all_18_mandatory_final_and_codex_handoff_docs_exist() -> None:
    mandatory_docs = [
        "docs/reports/TSUNAMI_BACKEND_FINAL_REVIEW_REPORT.md",
        "docs/reports/TSUNAMI_FINAL_MODULE_INVENTORY.md",
        "docs/reports/TSUNAMI_FINAL_ARTIFACT_VALIDATION_REPORT.md",
        "docs/reports/TSUNAMI_FINAL_DATA_QUALITY_REPORT.md",
        "docs/reports/TSUNAMI_FINAL_MODEL_READINESS_MATRIX.md",
        "docs/reports/TSUNAMI_FINAL_SCIENTIFIC_VERIFICATION_REPORT.md",
        "docs/reports/TSUNAMI_MASTER_ACCEPTANCE_MATRIX.md",
        "docs/tsunami/TSUNAMI_FINAL_LIMITATIONS_REGISTER.md",
        "docs/tsunami/TSUNAMI_PROSPECTIVE_CAPTURE_PLAN.md",
        "docs/tsunami/TSUNAMI_LIVE_DATA_INTEGRATION_PLAN.md",
        "docs/tsunami/TSUNAMI_CROSS_HAZARD_HANDOFF.md",
        "docs/tsunami/TSUNAMI_FRONTEND_HANDOFF.md",
        "docs/tsunami/TSUNAMI_FRONTEND_ROUTE_MATRIX.md",
        "docs/tsunami/TSUNAMI_FRONTEND_API_PARITY_MATRIX.md",
        "docs/tsunami/TSUNAMI_FRONTEND_DATA_STATE_MATRIX.md",
        "docs/tsunami/TSUNAMI_FRONTEND_MAP_LAYER_CONTRACT.md",
        "docs/tsunami/TSUNAMI_FRONTEND_CHART_CONTRACT.md",
        "docs/tsunami/TSUNAMI_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md",
    ]
    for rel in mandatory_docs:
        p = ROOT / rel
        assert p.exists() and p.stat().st_size > 100, f"Missing or empty doc: {rel}"
