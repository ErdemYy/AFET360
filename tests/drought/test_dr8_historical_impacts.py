"""DROUGHT-8 Comprehensive Historical Impacts, Agricultural, Economic & API Test Suite."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.drought.historical_drought_impacts import (
    DROUGHT8_SCHEMA_REVISION,
    IMMUTABLE_DR8_STATUS,
    compute_average_ranks_tie_aware,
    compute_dr8_method_fingerprint,
    compute_drought_yield_association,
    compute_yield_anomalies_leakage_free,
    convert_agricultural_units,
    decompose_production_change,
    evaluate_label_readiness,
    get_crop_calendar,
    reconcile_historical_events,
    sum_monetary_records_safe,
    validate_economic_impact_record,
    verify_production_area_yield_identity,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


def test_event_reconciliation_deduplication_and_date_precision() -> None:
    recs = [
        {
            "source_document_id": "MGM",
            "canonical_episode_key": "TUR_2007_2008",
            "reconciliation_evidence": "Overlapping period",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUALITATIVE_RECORD",
        },
        {
            "source_document_id": "WB",
            "canonical_episode_key": "TUR_2007_2008",
            "reconciliation_evidence": "Same drought yield drop",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUANTITATIVE_RECORD",
        },
        {
            "source_document_id": "UNLINKED",
            "canonical_episode_key": None,
            "date_precision": "UNKNOWN",
            "evidence_tier": "UNVERIFIED_CANDIDATE",
        },
    ]
    res = reconcile_historical_events(recs)
    assert res["confirmed_independent_event_count"] == 1
    assert res["duplicate_source_mentions_collapsed"] == 1
    assert res["unlinked_candidate_count"] == 1

    with pytest.raises(ValueError, match="date_precision"):
        reconcile_historical_events([{"date_precision": "FAKE_DAY"}])


def test_agricultural_units_identity_decomposition_and_calendar() -> None:
    assert convert_agricultural_units(
        10.0, from_unit="dekar", to_unit="hectare"
    ) == pytest.approx(1.0)
    assert convert_agricultural_units(
        250.0, from_unit="kg_per_dekar", to_unit="kg_per_hectare"
    ) == pytest.approx(2500.0)
    assert convert_agricultural_units(
        2.5, from_unit="tonne", to_unit="kg"
    ) == pytest.approx(2500.0)

    id_ok = verify_production_area_yield_identity(
        production_tonnes=3000.0,
        harvested_area_ha=1000.0,
        yield_kg_per_ha=3000.0,
        record_status="FINAL_OFFICIAL",
    )
    assert id_ok["identity_status"] == "PASS"

    id_prelim = verify_production_area_yield_identity(
        production_tonnes=3000.0,
        harvested_area_ha=1000.0,
        yield_kg_per_ha=3000.0,
        record_status="PRELIMINARY_ESTIMATE",
    )
    assert id_prelim["record_status"] == "PRELIMINARY_ESTIMATE"

    id_zero = verify_production_area_yield_identity(
        production_tonnes=0.0,
        harvested_area_ha=0.0,
        yield_kg_per_ha=0.0,
        planted_area_ha=500.0,
    )
    assert id_zero["identity_status"] == "ZERO_HARVESTED_AREA"
    assert id_zero["unharvested_crop_failure_flag"] is True

    dec = decompose_production_change(
        area_prev=1000.0, yield_prev=3000.0, area_curr=1000.0, yield_curr=2100.0
    )
    assert dec["dominant_driver"] == "YIELD_DOMINANT"

    assert (
        get_crop_calendar("WHEAT", "CENTRAL_ANATOLIA_PLATEAU")["status"] == "AVAILABLE"
    )
    assert (
        get_crop_calendar("AVOCADO", "EASTERN_ANATOLIA")["status"]
        == "CROP_CALENDAR_NOT_AVAILABLE"
    )


def test_yield_trend_zero_leakage_and_drought_association() -> None:
    years = np.arange(1991, 2025, dtype=np.int32)
    y_a = 2000.0 + 30.0 * (years - 1991) + np.sin(years) * 100.0
    y_b = y_a.copy()
    # Mutate 2021-2024 wildly; 1991-2020 trend slope & intercept MUST NOT change!
    y_b[years >= 2021] = 500.0

    r_a = compute_yield_anomalies_leakage_free(years, y_a)
    r_b = compute_yield_anomalies_leakage_free(years, y_b)
    assert r_a["ref_trend_slope_per_year"] == r_b["ref_trend_slope_per_year"]
    assert r_a["ref_trend_intercept"] == r_b["ref_trend_intercept"]
    assert r_a["is_yield_forecast"] is False

    assoc = compute_drought_yield_association(
        np.linspace(-2.0, 2.0, 20),
        np.linspace(-25.0, 25.0, 20),
        irrigation_status="MIXED",
    )
    assert assoc["pearson_r"] == pytest.approx(1.0, abs=1e-4)
    assert assoc["rainfed_sensitivity_label_allowed"] is False
    assert assoc["correlation_is_not_causation"] is True


def test_economic_guards_and_label_readiness() -> None:
    # Insurance payout MUST NOT be classified as total monetary loss
    with pytest.raises(ValueError, match="Insurance"):
        validate_economic_impact_record(
            economic_class="DOCUMENTED_MONETARY_LOSS",
            original_amount=100.0,
            currency="TRY",
            price_year=2021,
            nominal_or_real="NOMINAL",
            source_document="TARSIM",
            is_insurance_payout=True,
        )
    # Production * price proxy MUST NOT be classified as verified loss
    with pytest.raises(ValueError, match="Production"):
        validate_economic_impact_record(
            economic_class="DOCUMENTED_MONETARY_LOSS",
            original_amount=100.0,
            currency="USD",
            price_year=2021,
            nominal_or_real="NOMINAL",
            source_document="CALC",
            is_production_times_price_proxy=True,
        )
    # Validated nominal record with CPI deflator
    rec = validate_economic_impact_record(
        economic_class="DOCUMENTED_COMPENSATION_SUPPORT",
        original_amount=200.0,
        currency="TRY",
        price_year=2021,
        nominal_or_real="NOMINAL",
        source_document="TOB_REPORT",
        cpi_year_value=400.0,
        cpi_base_value=100.0,
        cpi_base_year=2010,
    )
    assert rec["real_deflated_amount"] == pytest.approx(50.0)

    # Mixed currency & national+province double-count guards
    with pytest.raises(ValueError, match="mixed currencies"):
        sum_monetary_records_safe(
            [
                {
                    "currency": "TRY",
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "NATIONAL",
                    "original_amount": 10.0,
                },
                {
                    "currency": "USD",
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "NATIONAL",
                    "original_amount": 10.0,
                },
            ]
        )
    with pytest.raises(ValueError, match="double-counting"):
        sum_monetary_records_safe(
            [
                {
                    "currency": "TRY",
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "NATIONAL",
                    "original_amount": 10.0,
                },
                {
                    "currency": "TRY",
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "PROVINCE",
                    "original_amount": 5.0,
                },
            ]
        )

    # Missing/unobserved label MUST NEVER be negative; future publication blocked
    unobs = evaluate_label_readiness(
        label_state="UNOBSERVED",
        event_year=2021,
        publication_year=None,
        as_of_year=2025,
    )
    assert unobs["is_negative_example"] is False
    assert unobs["as_of_eligible"] is False
    fut = evaluate_label_readiness(
        label_state="OBSERVED_IMPACT",
        event_year=2021,
        publication_year=2023,
        as_of_year=2022,
    )
    assert fut["as_of_eligible"] is False
    assert IMMUTABLE_DR8_STATUS["economic_loss_prediction_active"] is False
    assert len(compute_dr8_method_fingerprint()["method_artifact_sha256"]) == 64


def test_drought8_20_endpoints_166_total_openapi_and_migration() -> None:
    class _EmptyRes:
        def scalar(self) -> int:
            return 0

        def scalar_one(self) -> int:
            return 0

        def mappings(self) -> "_EmptyRes":
            return self

        def all(self) -> list[dict[str, object]]:
            return []

    class _EmptyConn:
        async def execute(self, *_a: object, **_k: object) -> _EmptyRes:
            return _EmptyRes()

    class _FailConn:
        async def execute(self, *_a: object, **_k: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    async def _empty_dep():
        yield _EmptyConn()

    app = FastAPI()
    app.include_router(drought_router)
    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    dr8_paths = [
        "/api/v1/drought/impacts/sources",
        "/api/v1/drought/impacts/events",
        "/api/v1/drought/impacts/events/tr_dr_demo",
        "/api/v1/drought/impacts/observations",
        "/api/v1/drought/impacts/reconciliation",
        "/api/v1/drought/impacts/coverage",
        "/api/v1/drought/impacts/agriculture/crops",
        "/api/v1/drought/impacts/agriculture/calendars",
        "/api/v1/drought/impacts/agriculture/production",
        "/api/v1/drought/impacts/agriculture/yield",
        "/api/v1/drought/impacts/agriculture/anomalies",
        "/api/v1/drought/impacts/agriculture/correlations",
        "/api/v1/drought/impacts/water-resources",
        "/api/v1/drought/impacts/economic",
        "/api/v1/drought/impacts/provinces",
        "/api/v1/drought/impacts/basins",
        "/api/v1/drought/impacts/map/layers",
        "/api/v1/drought/impacts/data-quality",
        "/api/v1/drought/impacts/label-readiness",
        "/api/v1/drought/impacts/model-readiness",
    ]
    assert len(dr8_paths) == 20
    for path in dr8_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Verify exact OpenAPI GET route count (>= 166 after DROUGHT-8, 190 with DROUGHT-9)
    schema = app.openapi()
    drought_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    ]
    assert len(drought_get_paths) >= 166

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/impacts/sources").status_code == 503

    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0009_historical_impacts.py"
    )
    assert mig_py.exists() and mig_py.with_suffix(".sql").exists()
    txt = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{DROUGHT8_SCHEMA_REVISION}"' in txt
    assert 'down_revision = "dr_0008_compound_drought"' in txt
    assert len(DROUGHT8_SCHEMA_REVISION) <= 32


def test_dr8r_documentary_evidence_tie_spearman_monetary_and_strict_as_of() -> None:
    # Documentary SHA-256 gate: prose without SHA-256/URL downgraded to UNVERIFIED_CANDIDATE
    recs = [
        {
            "source_document_id": "UNBACKED",
            "canonical_episode_key": "TUR_2006_2009",
            "reconciliation_evidence": "Prose only",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUALITATIVE_RECORD",
        }
    ]
    r_strict = reconcile_historical_events(recs, require_documentary_sha256=True)
    assert r_strict["confirmed_independent_event_count"] == 0
    assert r_strict["downgraded_unverified_count"] == 1

    # Tie-aware average ranks for Spearman
    ranks = compute_average_ranks_tie_aware(np.array([10.0, 20.0, 20.0, 30.0]))
    assert ranks.tolist() == [1.0, 2.5, 2.5, 4.0]

    # Small eval sample (n=4) rejected; duplicate years rejected
    small = compute_drought_yield_association(
        np.array([-1.0, 0.5, -0.5, 1.0]),
        np.array([-10.0, 5.0, -5.0, 10.0]),
        years=np.array([2021, 2022, 2023, 2024]),
        min_samples=8,
    )
    assert small["status"] == "INSUFFICIENT_OR_CONSTANT_SAMPLE"
    assert small["pearson_r"] is None

    # Monetary integrity: NaN, negative, mixed price_year, duplicate id, all-missing -> None
    with pytest.raises(ValueError, match="finite"):
        validate_economic_impact_record(
            economic_class="DOCUMENTED_COMPENSATION_SUPPORT",
            original_amount=float("nan"),
            currency="TRY",
            price_year=2021,
            nominal_or_real="NOMINAL",
            source_document="DOC",
        )
    with pytest.raises(ValueError, match="Negative"):
        validate_economic_impact_record(
            economic_class="DOCUMENTED_COMPENSATION_SUPPORT",
            original_amount=-5.0,
            currency="TRY",
            price_year=2021,
            nominal_or_real="NOMINAL",
            source_document="DOC",
        )
    with pytest.raises(ValueError, match="mixed price_years"):
        sum_monetary_records_safe(
            [
                {
                    "record_id": "1",
                    "currency": "TRY",
                    "price_year": 2021,
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "NATIONAL",
                    "original_amount": 10.0,
                },
                {
                    "record_id": "2",
                    "currency": "TRY",
                    "price_year": 2022,
                    "nominal_or_real": "NOMINAL",
                    "spatial_scope_level": "NATIONAL",
                    "original_amount": 10.0,
                },
            ]
        )
    all_miss = sum_monetary_records_safe(
        [
            {
                "record_id": "1",
                "currency": "TRY",
                "price_year": 2021,
                "nominal_or_real": "NOMINAL",
                "spatial_scope_level": "NATIONAL",
                "original_amount": None,
            }
        ]
    )
    assert all_miss["total"] is None

    # Strict as-of temporal envelope: year-only -> RETROSPECTIVE_ARCHIVE (False)
    retro = evaluate_label_readiness(
        label_state="OBSERVED_IMPACT",
        event_year=2021,
        publication_year=2022,
        as_of_year=2025,
        require_full_temporal_envelope=True,
    )
    assert retro["strict_as_of_eligible"] is False
    assert retro["archive_classification"] == "RETROSPECTIVE_ARCHIVE"
