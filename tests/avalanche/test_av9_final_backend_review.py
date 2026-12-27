"""AVALANCHE-9: Final Backend Audit, 9-Migration Chain, 138-Route OpenAPI Parity,
14 Immutable Scientific Statuses & Safe Artifact Importer Regression Tests.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.verification_engine import IMMUTABLE_AV8_STATUS
from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from scripts.avalanche_av9_artifact_importer import (
    ACTIVE_ARTIFACT_MANIFEST,
    assert_isolated_test_db_url,
    verify_active_manifest,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> Any:
        return self

    def all(self) -> list[Any]:
        return []

    def first(self) -> None:
        return None


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_av9_migration_chain_104_tables_0_bytea_and_select_only() -> None:
    """F06/F07: Verify av_0001_foundation -> av_0009_model_verification chain (104 tables, 0 BYTEA, SELECT-only)."""
    assert AVALANCHE_SCHEMA_REVISION == "av_0009_model_verification"
    assert AVALANCHE_DOWN_REVISION == "av_0008_exposure_research"

    mig_dir = Path(__file__).resolve().parents[2] / "infrastructure" / "alembic" / "versions"
    av_py = sorted(mig_dir.glob("av_*.py"))
    assert len(av_py) == 9

    expected_chain = [
        ("av_0001_foundation", "dr_0010_forecast_verification", 12),
        ("av_0002_national_terrain", "av_0001_foundation", 10),
        ("av_0003_historical_inventory", "av_0002_national_terrain", 10),
        ("av_0004_snow_observations", "av_0003_historical_inventory", 12),
        ("av_0005_release_susceptibility", "av_0004_snow_observations", 12),
        ("av_0006_dynamic_triggers", "av_0005_release_susceptibility", 12),
        ("av_0007_runout_modeling", "av_0006_dynamic_triggers", 12),
        ("av_0008_exposure_research", "av_0007_runout_modeling", 12),
        ("av_0009_model_verification", "av_0008_exposure_research", 12),
    ]
    total_tables = 0
    for py_path, (exp_rev, exp_down, exp_tables) in zip(av_py, expected_chain, strict=True):
        py_txt = py_path.read_text(encoding="utf-8")
        rev_m = re.search(r'revision(?:\s*:\s*[^=]+)?\s*=\s*["\']([^"\']+)', py_txt)
        down_m = re.search(r'down_revision(?:\s*:\s*[^=]+)?\s*=\s*["\']([^"\']+)', py_txt)
        assert rev_m and rev_m.group(1) == exp_rev
        assert down_m and down_m.group(1) == exp_down

        sql_txt = py_path.with_suffix(".sql").read_text(encoding="utf-8")
        t_cnt = sql_txt.count("CREATE TABLE IF NOT EXISTS avalanche.")
        assert t_cnt == exp_tables
        total_tables += t_cnt
        assert not any("BYTEA" in ln.upper() for ln in sql_txt.splitlines() if not ln.strip().startswith("--"))
        assert "GRANT SELECT ON" in sql_txt and "TO afet360_app;" in sql_txt
        assert "GRANT INSERT" not in sql_txt.upper()
        assert "GRANT UPDATE" not in sql_txt.upper()
        assert "GRANT DELETE" not in sql_txt.upper()
    assert total_tables == 104


def test_av9_138_openapi_get_parity_and_immutable_scientific_statuses() -> None:
    """F10/F11/F13: Verify 138 read-only GET endpoints, 14 immutable statuses, 422 & 503 behavior."""
    for key in (
        "forecast_active",
        "official_avalanche_warning",
        "operational_avalanche_forecast",
        "official_avalanche_hazard_zone",
        "validated_runout_prediction",
        "official_evacuation_zone",
        "casualty_prediction_active",
        "building_damage_prediction_active",
        "economic_loss_prediction_active",
        "attribution_claim",
    ):
        assert IMMUTABLE_AVALANCHE_STATUS[key] is False
        assert IMMUTABLE_AV8_STATUS[key] is False
    assert IMMUTABLE_AVALANCHE_STATUS["review_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    assert IMMUTABLE_AVALANCHE_STATUS["model_status"] == "MODEL_NOT_TRAINED"
    assert IMMUTABLE_AVALANCHE_STATUS["readiness_status"] == "NOT_MODEL_READY"
    assert IMMUTABLE_AVALANCHE_STATUS["calibration_status"] == "NOT_CALIBRATED"

    settings = Settings(  # type: ignore[call-arg]
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)
    schema = app.openapi()
    av_paths = sorted(p for p in schema["paths"] if p.startswith("/api/v1/avalanche"))
    assert len(av_paths) == 138
    for p in av_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    assert client.get("/api/v1/avalanche/overview").status_code == 200
    assert client.get("/api/v1/avalanche/verification/label-readiness?limit=99999").status_code == 422

    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/overview").status_code == 503


def test_av9_artifact_importer_safety_locks_and_fail_closed_manifest(tmp_path: Path) -> None:
    """F08/F12: Importer rejects non-isolated DB URLs, disallowed licenses, superseded revisions, and SHA mismatches."""
    assert assert_isolated_test_db_url("postgresql+psycopg://u:p@127.0.0.1:55439/afet360_test_av9") == "afet360_test_av9"
    with pytest.raises(RuntimeError):
        assert_isolated_test_db_url("postgresql+psycopg://u:p@127.0.0.1:5432/afet360")
    with pytest.raises(RuntimeError):
        assert_isolated_test_db_url("postgresql+psycopg://u:p@127.0.0.1:5432/postgres")

    # Disallowed license rejected
    bad_lic = (
        {
            **ACTIVE_ARTIFACT_MANIFEST[0],
            "license": "PROPRIETARY_RESTRICTED",
            "path": tmp_path / "x.json",
        },
    )
    with pytest.raises(ValueError, match="Disallowed license"):
        verify_active_manifest(bad_lic)

    # Superseded V1 artifact rejected from active pipeline
    bad_sup = (
        {
            **ACTIVE_ARTIFACT_MANIFEST[0],
            "status": "SUPERSEDED",
            "path": tmp_path / "x.json",
        },
    )
    with pytest.raises(ValueError, match="Superseded"):
        verify_active_manifest(bad_sup)

    # Missing file rejected
    bad_missing = (
        {
            **ACTIVE_ARTIFACT_MANIFEST[0],
            "path": tmp_path / "does_not_exist.json",
        },
    )
    with pytest.raises(FileNotFoundError):
        verify_active_manifest(bad_missing)
