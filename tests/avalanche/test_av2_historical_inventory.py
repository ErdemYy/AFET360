"""AVALANCHE-2: Historical Inventory, Reconciliation, Temporal/Spatial Uncertainty,
Terrain Matching, Migration av_0003 & 39-Route Read-Only API Regression Tests."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
)
from afet360_api.avalanche.contracts import DocumentedAvalancheImpactContract
from afet360_api.avalanche.historical_inventory import (
    EventTerrainMatchContract,
    ReconciliationCandidateContract,
    build_canonical_event_from_fields,
    deterministic_av2_id,
    evaluate_all_training_targets,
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


def test_av2_deterministic_ids_and_reconciliation_guards() -> None:
    id1 = deterministic_av2_id("av2ev", "tr69_uzengili_1993")
    id2 = deterministic_av2_id("av2ev", "TR69_UZENGILI_1993 ")
    assert id1 == id2 and id1.startswith("av2ev_")

    # Ambiguous duplicate MUST NEVER auto-merge
    with pytest.raises(ValidationError, match="Ambiguous duplicate"):
        ReconciliationCandidateContract(
            reconciliation_id="r1",
            source_record_id_a="sr1",
            source_record_id_b="sr2",
            decision="AMBIGUOUS_MANUAL_REVIEW_REQUIRED",
            auto_merged=True,
            reconciliation_evidence="Ambiguous date",
        )

    # Sequential pair MUST NEVER auto-merge
    with pytest.raises(ValidationError, match="Separate sequential"):
        ReconciliationCandidateContract(
            reconciliation_id="r2",
            source_record_id_a="sr1",
            source_record_id_b="sr2",
            decision="KEPT_SEPARATE_SEQUENTIAL_PAIR",
            auto_merged=True,
            reconciliation_evidence="Two slides minutes apart",
        )


def test_av2_terrain_match_forbids_release_slope_from_settlement_or_impact() -> None:
    with pytest.raises(ValidationError, match="Release terrain features MUST be NULL"):
        EventTerrainMatchContract(
            match_id="tm1",
            event_id="ev1",
            coverage_status="MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE",
            dem_tile_id="N40E040",
            release_terrain_eligible=False,
            site_elevation_m=2028.47,
            release_slope_deg=34.5,
            spatial_support_note="Forbidden release slope on settlement centroid",
        )

    ok = EventTerrainMatchContract(
        match_id="tm2",
        event_id="ev1",
        coverage_status="MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE",
        dem_tile_id="N40E040",
        release_terrain_eligible=False,
        site_elevation_m=2028.47,
        site_local_slope_deg=10.96,
        release_slope_deg=None,
        spatial_support_note="Site context only",
    )
    assert ok.release_slope_deg is None


def test_av2_target_specific_training_eligibility_and_temporal_spatial_guards() -> None:
    ev = build_canonical_event_from_fields(
        event_id="av2ev_test_uzengili",
        source_record_id="av2sr_test_1",
        source_revision="nhess_14_1145_2014_cc_by_3_0",
        source_license_cleared_for_training=True,
        event_time_utc=datetime(1993, 1, 18, 5, 30, tzinfo=timezone.utc),
        event_time_precision="EXACT_MINUTE",
        event_year=1993,
        event_month=1,
        event_season_label=None,
        geometry_type="SETTLEMENT_CENTROID",
        latitude_deg=40.491667,
        longitude_deg=40.383333,
        uncertainty_radius_m=500.0,
        uncertainty_band="M_50_TO_500",
        coordinate_basis="Village centroid (NOT release zone)",
        avalanche_type="DRY_SLAB",
        trigger_type="NATURAL",
        impacts=DocumentedAvalancheImpactContract(fatalities_count=59, impact_verified=True),
        evidence_status="CORROBORATED_MULTI_SOURCE",
        province_code="TR-69",
    )
    evals = evaluate_all_training_targets(ev)
    assert set(evals.keys()) == {
        "RELEASE_ZONE_SUSCEPTIBILITY",
        "DYNAMIC_HAZARD_TIMING",
        "IMPACT_EXPOSURE_RUNOUT",
    }
    # Settlement centroid MUST be excluded from all 3 targets
    assert evals["RELEASE_ZONE_SUSCEPTIBILITY"]["eligible"] is False
    assert evals["DYNAMIC_HAZARD_TIMING"]["eligible"] is False
    assert evals["IMPACT_EXPOSURE_RUNOUT"]["eligible"] is False


def test_av2_39_read_only_api_endpoints_empty_bbox_and_503() -> None:
    settings = Settings(
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)

    async def _empty_dep():
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://127.0.0.1")

    av2_new_routes = [
        "/api/v1/avalanche/events",
        "/api/v1/avalanche/events/{event_id}",
        "/api/v1/avalanche/events/{event_id}/evidence",
        "/api/v1/avalanche/events/{event_id}/geometry",
        "/api/v1/avalanche/events/sources",
        "/api/v1/avalanche/events/statistics",
        "/api/v1/avalanche/events/coverage",
        "/api/v1/avalanche/events/temporal-distribution",
        "/api/v1/avalanche/events/province-summaries",
        "/api/v1/avalanche/events/terrain-matches",
        "/api/v1/avalanche/events/impacts",
        "/api/v1/avalanche/events/reconciliation",
        "/api/v1/avalanche/events/label-readiness",
        "/api/v1/avalanche/events/data-quality",
    ]

    schema = app.openapi()
    av_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/avalanche") and "get" in ops
    ]
    assert len(av_get_paths) >= 39
    for path in av2_new_routes:
        assert path in av_get_paths
        assert set(schema["paths"][path].keys()) == {"get"}

    # Empty DB honesty: zero hardcoded statistics
    for path in av2_new_routes:
        concrete = path.replace("{event_id}", "av2ev_test")
        resp = client.get(concrete)
        assert resp.status_code == 200, f"{concrete} -> {resp.status_code}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"

    lr = client.get("/api/v1/avalanche/events/label-readiness").json()
    assert lr["negative_label_count"] == 0
    assert lr["absence_of_record_is_negative_sample"] is False
    assert lr["model_status"] == "MODEL_NOT_TRAINED"

    # Invalid bbox rejected with 422
    assert client.get("/api/v1/avalanche/events?bbox=invalid").status_code == 422

    # DB unavailable -> HTTP 503
    async def _broken_dep():
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    for path in av2_new_routes:
        concrete = path.replace("{event_id}", "av2ev_test")
        assert client.get(concrete).status_code == 503


def test_av2_migration_av0003_chain_and_sql_guardrails() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "av_0003_historical_inventory.py"
    )
    mig_sql = mig_py.with_suffix(".sql")
    assert mig_py.exists() and mig_sql.exists()

    py_text = mig_py.read_text(encoding="utf-8")
    assert 'revision = "av_0003_historical_inventory"' in py_text
    assert 'down_revision = "av_0002_national_terrain"' in py_text
    assert AVALANCHE_PHASE in {"AVALANCHE-2", "AVALANCHE-3", "AVALANCHE-4", "AVALANCHE-5", "AVALANCHE-6", "AVALANCHE-7", "AVALANCHE-8"}
    assert len(AVALANCHE_SCHEMA_REVISION) <= 32

    sql_text = mig_sql.read_text(encoding="utf-8")
    non_comment_sql = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in sql_text
    assert "TO afet360_app;" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
    assert "chk_av2_recon_no_ambiguous_automerge" in sql_text
    assert "chk_av2_tm_release_guard" in sql_text
    assert "chk_av2_lr_no_fake_negatives" in sql_text
