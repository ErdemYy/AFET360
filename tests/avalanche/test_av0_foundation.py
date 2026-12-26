"""AVALANCHE-0: Comprehensive Scientific Foundation, Contract, Registry, API & Migration Tests."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.contracts import (
    AVALANCHE_PRODUCT_SEPARATION_REGISTRY,
    CanonicalAvalancheEventContract,
    DocumentedAvalancheImpactContract,
    LocationUncertaintyContract,
    evaluate_event_training_eligibility,
    validate_sequence_finite,
)
from afet360_api.avalanche.method_registry import (
    AVALANCHE_METHOD_MAP,
    AVALANCHE_METHOD_REGISTRY,
)
from afet360_api.avalanche.readiness import (
    build_avalanche_data_quality,
    build_avalanche_events_readiness,
    build_avalanche_geography_overview,
    build_avalanche_limitations,
    build_avalanche_model_readiness,
    build_avalanche_overview,
)
from afet360_api.avalanche.source_registry import (
    AVALANCHE_SOURCE_MAP,
    AVALANCHE_SOURCE_REGISTRY,
    is_avalanche_source_eligible_for_acquisition,
)
from afet360_api.avalanche.taxonomy import (
    AVALANCHE_CROSS_HAZARD_HANDOFFS,
    AVALANCHE_TAXONOMY_MAP,
    AVALANCHE_TAXONOMY_REGISTRY,
)
from afet360_api.avalanche.variable_registry import (
    AVALANCHE_VARIABLE_MAP,
    AVALANCHE_VARIABLE_REGISTRY,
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


def test_av0_17_scientific_concepts_and_product_separation() -> None:
    assert len(AVALANCHE_TAXONOMY_REGISTRY) == 17
    required_concepts = {
        "avalanche_release_area",
        "snow_cover",
        "snow_water_equivalent",
        "snow_depth",
        "new_snow_accumulation",
        "wind_transported_snow",
        "snowpack_stability",
        "temperature_freeze_thaw_cycle",
        "rain_on_snow_interaction",
        "terrain_slope",
        "terrain_aspect",
        "terrain_elevation",
        "avalanche_dynamics_runout",
        "historical_avalanche_events",
        "human_infrastructure_exposure",
        "avalanche_susceptibility",
        "dynamic_avalanche_hazard",
    }
    assert set(AVALANCHE_TAXONOMY_MAP) == required_concepts
    for concept in AVALANCHE_TAXONOMY_REGISTRY:
        assert len(concept.cannot_directly_prove) >= 1

    # Product separation: susceptibility, dynamic hazard, active probability, observed detection, official warning
    product_classes = {p.product_class for p in AVALANCHE_PRODUCT_SEPARATION_REGISTRY}
    assert product_classes == {
        "STATIC_AVALANCHE_SUSCEPTIBILITY",
        "DYNAMIC_AVALANCHE_HAZARD",
        "ACTIVE_AVALANCHE_PROBABILITY",
        "OBSERVED_EVENT_DETECTION",
        "OFFICIAL_AVALANCHE_WARNING",
    }
    assert all(not p.active_in_av0 for p in AVALANCHE_PRODUCT_SEPARATION_REGISTRY)
    assert all(
        not p.official_warning_allowed for p in AVALANCHE_PRODUCT_SEPARATION_REGISTRY
    )


def test_av0_fail_closed_sources_and_open_access_vs_redistribution() -> None:
    assert len(AVALANCHE_SOURCE_REGISTRY) == 14
    for blocked_id in (
        "afad_tabb_avalanche_inventory",
        "mgm_snow_temp_wind_stations",
        "academic_turkiye_avalanche_inventories",
    ):
        ok, reason = is_avalanche_source_eligible_for_acquisition(
            AVALANCHE_SOURCE_MAP[blocked_id]
        )
        assert ok is False
        assert "BLOCKED" in reason

    # OSM explicitly separates open access from ODbL redistribution
    osm = AVALANCHE_SOURCE_MAP["openstreetmap_infrastructure"]
    assert osm.license_status == "OPEN_WITH_SHAREALIKE"
    assert osm.redistribution_permission == "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE"
    ok_osm, reason_osm = is_avalanche_source_eligible_for_acquisition(osm)
    assert ok_osm is True
    assert "ODBL" in reason_osm

    # Monthly ERA5-Land SWE explicitly guarded against daily stability misuse
    swe_var = AVALANCHE_VARIABLE_MAP["snow_water_equivalent_mm"]
    assert "NEVER daily snowpack stability" in swe_var.non_equivalence_guard
    assert len(AVALANCHE_VARIABLE_REGISTRY) >= 24

    # Foreign thresholds prohibited as official Turkish warning thresholds
    assert len(AVALANCHE_METHOD_REGISTRY) == 7
    eaws = AVALANCHE_METHOD_MAP["eaws_scientific_reference_framework"]
    assert eaws.foreign_threshold_prohibited_as_official_tr is True
    assert eaws.official_warning_allowed is False
    assert eaws.turkiye_calibration_status == "NOT_CALIBRATED"


def test_av0_canonical_historical_event_invariants() -> None:
    validate_sequence_finite([0.0, 35.5, None, -4.2], "valid")
    with pytest.raises(ValueError, match="Non-finite"):
        validate_sequence_finite([1.0, math.nan], "nan")

    # Unverified event CANNOT be training_label_eligible
    with pytest.raises(ValidationError):
        CanonicalAvalancheEventContract(
            event_id="av_ev_unverified_1",
            source_record_id="rec_001",
            source_revision="v1",
            event_time_utc=datetime(2020, 2, 5, 9, 0, tzinfo=timezone.utc),
            event_time_precision="EXACT_HOUR",
            geometry_type="ROAD_CORRIDOR_SEGMENT",
            latitude_deg=38.12,
            longitude_deg=42.80,
            location_uncertainty=LocationUncertaintyContract(
                uncertainty_radius_m=500.0,
                uncertainty_band="M_50_TO_500",
                coordinate_basis="road_pass_marker",
            ),
            documented_impacts=DocumentedAvalancheImpactContract(impact_verified=False),
            evidence_status="UNVERIFIED_REPORT",
            training_label_eligible=True,
        )

    # Fabricated timestamp when precision=UNKNOWN MUST fail
    with pytest.raises(ValidationError):
        CanonicalAvalancheEventContract(
            event_id="av_ev_bad_time",
            source_record_id="rec_002",
            source_revision="v1",
            event_time_utc=datetime(2020, 2, 5, 0, 0, tzinfo=timezone.utc),
            event_time_precision="UNKNOWN",
            geometry_type="UNKNOWN",
            location_uncertainty=LocationUncertaintyContract(
                coordinate_basis="unrecorded"
            ),
            documented_impacts=DocumentedAvalancheImpactContract(),
            evidence_status="METADATA_ONLY_UNACQUIRED",
        )

    # Naive datetime rejected
    with pytest.raises(ValidationError):
        CanonicalAvalancheEventContract(
            event_id="av_ev_naive_time",
            source_record_id="rec_003",
            source_revision="v1",
            event_time_utc=datetime(2020, 2, 5, 12, 0),
            event_time_precision="EXACT_HOUR",
            geometry_type="POINT_IMPACT",
            latitude_deg=38.12,
            longitude_deg=42.80,
            location_uncertainty=LocationUncertaintyContract(
                coordinate_basis="field_gps"
            ),
            documented_impacts=DocumentedAvalancheImpactContract(),
            evidence_status="VERIFIED_PEER_REVIEWED",
        )

    # Valid verified peer-reviewed event with explicit polygon geometry & license clearance
    valid_ev = CanonicalAvalancheEventContract(
        event_id="av_ev_verified_1",
        source_record_id="nhess_2014_uzengili",
        source_revision="aydin_et_al_2014",
        source_license_cleared_for_training=True,
        event_time_utc=datetime(1993, 1, 18, 0, 0, tzinfo=timezone.utc),
        event_time_precision="EXACT_DAY",
        geometry_type="PATH_POLYGON",
        latitude_deg=40.35,
        longitude_deg=40.15,
        has_verified_polygon_geometry=True,
        geometry_wkt_or_uri="internal://avalanche/polygons/uzengili_1993.geojson",
        geometry_sha256="a" * 64,
        location_uncertainty=LocationUncertaintyContract(
            uncertainty_radius_m=250.0,
            uncertainty_band="M_50_TO_500",
            coordinate_basis="peer_reviewed_back_calculation",
        ),
        avalanche_type="DRY_SLAB",
        trigger_type="NATURAL",
        documented_impacts=DocumentedAvalancheImpactContract(
            impact_verified=True,
            affected_infrastructure=("settlement_buildings",),
        ),
        evidence_status="VERIFIED_PEER_REVIEWED",
        training_target_problem="DYNAMIC_HAZARD_TIMING",
        training_label_eligible=True,
        is_synthetic=False,
    )
    assert valid_ev.absence_of_record_is_negative_sample is False
    ok_train, reason_train = evaluate_event_training_eligibility(valid_ev)
    assert ok_train is True
    assert reason_train == "ELIGIBLE_VERIFIED_POSITIVE_CANDIDATE:DYNAMIC_HAZARD_TIMING"


def test_av0_geography_readiness_and_immutable_statuses() -> None:
    geo = build_avalanche_geography_overview()
    assert geo["admin_provinces_reused_readonly"] == 81
    assert geo["uniform_national_hazard_assumed"] is False
    assert geo["low_risk_separated_from_no_data"] is True

    mr = build_avalanche_model_readiness()
    assert mr["review_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    assert mr["model_status"] == "MODEL_NOT_TRAINED"
    assert mr["readiness_status"] == "NOT_MODEL_READY"
    assert mr["calibration_status"] == "NOT_CALIBRATED"
    assert mr["official_avalanche_warning"] is False
    assert mr["operational_avalanche_forecast"] is False
    assert mr["forecast_active"] is False

    ev_r = build_avalanche_events_readiness()
    assert ev_r["persisted_verified_events_count"] == 0
    assert ev_r["strict_invariants"]["absence_of_record_is_negative_sample"] is False

    dq = build_avalanche_data_quality()
    assert all(not item.suitable_for_daily_snowpack_stability for item in dq)

    lims = build_avalanche_limitations()
    assert len(lims) >= 7
    assert build_avalanche_overview()["phase"] == AVALANCHE_PHASE
    assert len(AVALANCHE_CROSS_HAZARD_HANDOFFS) == 6
    assert all(
        h.zero_runtime_change_in_source_module for h in AVALANCHE_CROSS_HAZARD_HANDOFFS
    )


def test_av0_read_only_api_endpoints_empty_db_and_503() -> None:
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

    expected_routes = [
        "/api/v1/avalanche/overview",
        "/api/v1/avalanche/capabilities",
        "/api/v1/avalanche/sources",
        "/api/v1/avalanche/methods",
        "/api/v1/avalanche/variables",
        "/api/v1/avalanche/geography",
        "/api/v1/avalanche/events/readiness",
        "/api/v1/avalanche/model-readiness",
        "/api/v1/avalanche/data-quality",
        "/api/v1/avalanche/limitations",
        "/api/v1/avalanche/cross-hazard-handoffs",
    ]

    schema = app.openapi()
    av_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/avalanche") and "get" in ops
    ]
    assert sorted(av_get_paths) == sorted(expected_routes)
    # Strictly GET-only: zero POST/PUT/PATCH/DELETE
    for path in expected_routes:
        assert set(schema["paths"][path].keys()) == {"get"}

    for route in expected_routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"{route} returned {resp.status_code}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"

    # Check immutable statuses on overview and model-readiness
    ov = client.get("/api/v1/avalanche/overview").json()
    for key, val in IMMUTABLE_AVALANCHE_STATUS.items():
        assert ov[key] == val

    # Check bounded pagination validation
    assert client.get("/api/v1/avalanche/sources?limit=500").status_code == 422
    assert client.get("/api/v1/avalanche/sources?offset=-1").status_code == 422

    # Check DB unavailable -> HTTP 503
    async def _broken_dep():
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    for route in expected_routes:
        assert client.get(route).status_code == 503


def test_av0_migration_chain_and_sql_guardrails() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root / "infrastructure" / "alembic" / "versions" / "av_0001_foundation.py"
    )
    mig_sql = mig_py.with_suffix(".sql")
    assert mig_py.exists() and mig_sql.exists()

    py_text = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{AVALANCHE_SCHEMA_REVISION}"' in py_text
    assert f'down_revision = "{AVALANCHE_DOWN_REVISION}"' in py_text
    assert len(AVALANCHE_SCHEMA_REVISION) <= 32

    sql_text = mig_sql.read_text(encoding="utf-8")
    assert "CREATE SCHEMA IF NOT EXISTS avalanche;" in sql_text
    non_comment_sql = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in sql_text
    assert "TO afet360_app;" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
    assert "chk_av_event_verified_for_training" in sql_text
    assert "chk_av_readiness_no_official_warning" in sql_text
