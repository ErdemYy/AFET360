"""TSUNAMI-0: Scientific Contracts, Vertical Datum, Fail-Closed Sources, Historical Integrity, API & Migration Tests."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami import (
    IMMUTABLE_TSUNAMI_STATUS,
    TSUNAMI_DOWN_REVISION,
    TSUNAMI_PHASE,
    TSUNAMI_SCHEMA_REVISION,
)
from afet360_api.tsunami.contracts import (
    CanonicalHistoricalTsunamiEvent,
    TsunamiEventLocation,
    TsunamiEventProvenance,
    TsunamiUncertaintyMetadata,
    VerticalDatumTransformationEvidence,
    validate_canonical_unit,
    validate_finite_float,
    validate_sequence_finite,
    validate_vertical_datum_compatibility,
    validate_wave_metric_physical_consistency,
    validate_wgs84_coordinates,
)
from afet360_api.tsunami.method_registry import (
    TSUNAMI_METHOD_MAP,
    TSUNAMI_METHOD_REGISTRY,
)
from afet360_api.tsunami.readiness import (
    TURKIYE_COASTAL_PROVINCE_CODES,
    build_tsunami_geography_overview,
)
from afet360_api.tsunami.source_registry import (
    TSUNAMI_SOURCE_MAP,
    TSUNAMI_SOURCE_REGISTRY,
    is_tsunami_source_eligible_for_acquisition,
)
from afet360_api.tsunami.taxonomy import (
    TSUNAMI_CROSS_HAZARD_HANDOFFS,
    TSUNAMI_PRODUCT_SEPARATION_REGISTRY,
    TSUNAMI_TAXONOMY_MAP,
    TSUNAMI_TAXONOMY_REGISTRY,
)
from afet360_api.tsunami.variable_registry import (
    TSUNAMI_VARIABLE_MAP,
    TSUNAMI_VARIABLE_REGISTRY,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0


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


def test_ts0_immutable_scientific_boundaries_and_taxonomy() -> None:
    assert TSUNAMI_PHASE == "TSUNAMI-1"
    assert TSUNAMI_SCHEMA_REVISION == "ts_0003_ts1_coastal_bathymetry"
    assert TSUNAMI_DOWN_REVISION == "ts_0002_ts0r_hardening"

    assert (
        IMMUTABLE_TSUNAMI_STATUS["review_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    )
    assert IMMUTABLE_TSUNAMI_STATUS["model_status"] == "MODEL_NOT_TRAINED"
    assert IMMUTABLE_TSUNAMI_STATUS["readiness_status"] == "NOT_MODEL_READY"
    assert IMMUTABLE_TSUNAMI_STATUS["calibration_status"] == "NOT_CALIBRATED"
    assert (
        IMMUTABLE_TSUNAMI_STATUS["tsunami_1_status"]
        == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    )

    for false_flag in (
        "forecast_active",
        "operational_tsunami_forecast",
        "official_tsunami_warning",
        "official_tsunami_hazard_zone",
        "official_evacuation_zone",
        "validated_wave_propagation",
        "validated_arrival_time_prediction",
        "validated_inundation_prediction",
        "casualty_prediction_active",
        "building_damage_prediction_active",
        "economic_loss_prediction_active",
        "background_downloader_active",
        "is_calibrated_probability",
        "earthquake_exact_prediction_claimed",
    ):
        assert IMMUTABLE_TSUNAMI_STATUS[false_flag] is False

    # 26 canonical scientific concepts
    assert len(TSUNAMI_TAXONOMY_REGISTRY) == 26
    required_concepts = {
        "tsunami_source",
        "historical_tsunami_event",
        "submarine_earthquake",
        "tsunamigenic_earthquake",
        "submarine_landslide",
        "volcanic_tsunami",
        "meteotsunami",
        "initial_sea_surface_displacement",
        "bathymetry",
        "coastal_topography",
        "wave_propagation",
        "wave_arrival_time",
        "wave_amplitude",
        "wave_period",
        "maximum_water_elevation",
        "runup_height",
        "inundation_depth",
        "inundation_extent",
        "flow_velocity",
        "coastal_exposure",
        "coastal_vulnerability",
        "tsunami_hazard",
        "tsunami_risk",
        "tide_gauge_observation",
        "scenario_based_simulation",
        "official_tsunami_bulletin",
    }
    assert set(TSUNAMI_TAXONOMY_MAP) == required_concepts
    for concept in TSUNAMI_TAXONOMY_REGISTRY:
        assert len(concept.cannot_directly_prove) >= 1

    # 8 strictly separated product classes
    assert len(TSUNAMI_PRODUCT_SEPARATION_REGISTRY) == 8
    product_classes = {p.product_class for p in TSUNAMI_PRODUCT_SEPARATION_REGISTRY}
    assert product_classes == {
        "HISTORICAL_EVENT_AND_OBSERVATION",
        "STATIC_COASTAL_SUSCEPTIBILITY",
        "PHYSICS_BASED_RESEARCH_SCENARIO",
        "REALTIME_EVENT_DETECTION",
        "OBSERVATIONAL_WAVE_CONFIRMATION",
        "CALIBRATED_PROBABILISTIC_FORECAST",
        "OFFICIAL_AUTHORITY_WARNING",
        "EXPOSURE_RESEARCH",
    }
    assert all(not p.active_in_ts0 for p in TSUNAMI_PRODUCT_SEPARATION_REGISTRY)
    assert all(
        not p.official_warning_allowed for p in TSUNAMI_PRODUCT_SEPARATION_REGISTRY
    )

    # 4 read-only cross-hazard handoffs (zero runtime modification)
    assert len(TSUNAMI_CROSS_HAZARD_HANDOFFS) == 4
    assert {h.source_module for h in TSUNAMI_CROSS_HAZARD_HANDOFFS} == {
        "earthquake",
        "landslide",
        "flood",
        "meteorology",
    }
    assert all(
        not h.runtime_modification_to_source for h in TSUNAMI_CROSS_HAZARD_HANDOFFS
    )


def test_ts0_units_coordinates_and_vertical_datum_separation() -> None:
    assert validate_finite_float(None, "x") is None
    assert validate_finite_float(3.25, "x") == 3.25
    assert validate_sequence_finite([0.0, None, 12.5], "seq") == [0.0, None, 12.5]

    with pytest.raises(ValueError, match="Non-finite"):
        validate_finite_float(math.nan, "nan_val")
    with pytest.raises(ValueError, match="Non-finite"):
        validate_finite_float(math.inf, "inf_val")

    # Coordinate validation
    validate_wgs84_coordinates(38.2, 26.8)
    validate_wgs84_coordinates(None, None)
    with pytest.raises(ValueError, match="both be provided or both NULL"):
        validate_wgs84_coordinates(38.2, None)
    with pytest.raises(ValueError, match="latitude_deg out of WGS84"):
        validate_wgs84_coordinates(95.0, 26.8)
    with pytest.raises(ValueError, match="longitude_deg out of WGS84"):
        validate_wgs84_coordinates(38.2, 181.0)

    # Unit validation
    assert validate_canonical_unit("m") == "m"
    assert validate_canonical_unit("Mw") == "Mw"
    with pytest.raises(ValueError, match="Unsupported physical unit"):
        validate_canonical_unit("fathoms")

    # Vertical datum strict separation
    ok_same, msg_same = validate_vertical_datum_compatibility(
        "MEAN_SEA_LEVEL_MSL", "MEAN_SEA_LEVEL_MSL"
    )
    assert ok_same is True
    assert "IDENTICAL" in msg_same

    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "MEAN_SEA_LEVEL_MSL", "EGM2008_ORTHOMETRIC"
        )
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "EGM2008_ORTHOMETRIC", "WGS84_ELLIPSOIDAL"
        )
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "CHART_DATUM_LAT", "TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99"
        )

    verified_evidence = VerticalDatumTransformationEvidence(
        source_vertical_datum="MEAN_SEA_LEVEL_MSL",
        target_vertical_datum="EGM2008_ORTHOMETRIC",
        datum_realization="IHO-MSL-2020 -> EGM2008",
        reference_epoch="2020.0",
        geographical_applicability="Aegean Sea Test Domain",
        transformation_method="MDT_CNES_CLS22 + EGM2008 Geoid Grid",
        transformation_authority="CNES/AVISO + NGA",
        transformation_grid_or_model_version="MDT-CNES-CLS22-v1",
        transformation_artifact_sha256="a" * 64,
        estimated_transformation_uncertainty_m=0.12,
        verification_status="VERIFIED",
        provenance="Synthetic unit-test verification fixture",
    )
    ok_tx, msg_tx = validate_vertical_datum_compatibility(
        "MEAN_SEA_LEVEL_MSL",
        "EGM2008_ORTHOMETRIC",
        transformation_evidence=verified_evidence,
    )
    assert ok_tx is True
    assert "COMPATIBLE_VERIFIED_TRANSFORM" in msg_tx

    # Wave metric physical consistency
    validate_wave_metric_physical_consistency(
        wave_amplitude_m=1.2,
        wave_height_m=2.3,
        runup_elevation_m=3.1,
        inundation_depth_m=0.8,
    )
    with pytest.raises(ValueError, match="non-negative"):
        validate_wave_metric_physical_consistency(runup_elevation_m=-0.5)
    with pytest.raises(ValueError, match="Physically incompatible"):
        validate_wave_metric_physical_consistency(
            wave_amplitude_m=2.5, wave_height_m=1.2
        )

    # All 28 variables registered with canonical units and vertical datum metadata
    assert len(TSUNAMI_VARIABLE_REGISTRY) == 28
    for var in TSUNAMI_VARIABLE_REGISTRY:
        validate_canonical_unit(var.canonical_unit)
        assert var.vertical_datum is not None
        assert len(var.non_equivalence_guard) > 10
    assert (
        TSUNAMI_VARIABLE_MAP["coastal_elevation_m"].vertical_datum
        == "EGM2008_ORTHOMETRIC"
    )
    assert (
        TSUNAMI_VARIABLE_MAP["inundation_depth_m"].vertical_datum
        == "RELATIVE_LOCAL_GROUND"
    )
    assert (
        TSUNAMI_VARIABLE_MAP["runup_elevation_m"].vertical_datum == "MEAN_SEA_LEVEL_MSL"
    )


def test_ts0_fail_closed_sources_and_methods_registry() -> None:
    assert len(TSUNAMI_SOURCE_REGISTRY) == 23

    # Fail-closed blocked sources
    for blocked_id in (
        "koeri_bdtim_tsunami_research",
        "afad_tsunami_and_disaster_portal",
        "afad_earthquake_catalog_api",
        "academic_turkiye_med_tsunami_catalogs",
        "hgm_tudes_turkish_tide_gauges",
        "copernicus_marine_service",
        "noaa_dart_tsunameter_network",
    ):
        ok, reason = is_tsunami_source_eligible_for_acquisition(
            TSUNAMI_SOURCE_MAP[blocked_id]
        )
        assert ok is False, f"{blocked_id} must fail closed"
        assert "BLOCKED" in reason

    # Open verified sources
    ok_noaa, _ = is_tsunami_source_eligible_for_acquisition(
        TSUNAMI_SOURCE_MAP["noaa_ncei_global_historical_tsunami_db"]
    )
    assert ok_noaa is True

    # OSM open access vs ODbL Share-Alike redistribution
    osm = TSUNAMI_SOURCE_MAP["openstreetmap_coastal_exposure"]
    assert osm.license_status == "OPEN_WITH_SHAREALIKE"
    assert osm.redistribution_permission == "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE"
    ok_osm, reason_osm = is_tsunami_source_eligible_for_acquisition(osm)
    assert ok_osm is True
    assert "ODBL" in reason_osm

    # All 13 physical/numerical methods and solvers documented & not executed
    assert len(TSUNAMI_METHOD_REGISTRY) == 13
    for required_method in (
        "okada_elastic_dislocation",
        "seafloor_deformation_composite",
        "initial_sea_surface_displacement_kajiura",
        "linear_shallow_water_equations",
        "nonlinear_shallow_water_equations",
        "bathymetry_travel_time_approximation",
        "finite_difference_and_finite_volume",
        "wetting_and_drying_schemes",
        "coastal_grid_nesting_and_amr",
        "solver_comcot",
        "solver_geoclaw",
        "solver_tsunawi",
        "solver_most",
    ):
        method = TSUNAMI_METHOD_MAP[required_method]
        assert method.official_warning_allowed is False
        assert method.early_warning_substitution_prohibited is True
        assert method.turkiye_calibration_status == "NOT_CALIBRATED"


def test_ts0_historical_event_integrity_invariants() -> None:
    base_uncertainty = TsunamiUncertaintyMetadata(
        temporal_uncertainty_note="Synthetic test fixture only",
        vertical_datum="MEAN_SEA_LEVEL_MSL",
        reliability_note="Unit test contract verification",
    )
    base_provenance = TsunamiEventProvenance(is_synthetic=True)

    # Valid year-only synthetic test fixture (event_time_utc=None, missing obs stay NULL)
    ev_valid = CanonicalHistoricalTsunamiEvent(
        event_id="syn_ts_test_001",
        source_record_ids=("SYN-001",),
        event_time_utc=None,
        temporal_precision="YEAR_ONLY",
        event_year=1509,
        calendar_system="JULIAN",
        location=TsunamiEventLocation(
            latitude_deg=40.9,
            longitude_deg=28.9,
            sea_basin="MARMARA_SEA",
            coastal_province_code="TR-34",
        ),
        spatial_precision="BASIN_OR_PROVINCE_COARSE",
        source_mechanism="SUBMARINE_EARTHQUAKE",
        earthquake_magnitude=7.2,
        magnitude_type="Mw",
        verification_status="PROBABLE_HISTORICAL",
        observed_wave_height_m=None,
        observed_runup_m=None,
        inundation_distance_m=None,
        observation_station_id=None,
        evidence_reference="Synthetic unit-test fixture",
        source_dataset_id="noaa_ncei_global_historical_tsunami_db",
        dataset_revision="syn-v1",
        uncertainty_metadata=base_uncertainty,
        provenance=base_provenance,
    )
    assert ev_valid.observed_wave_height_m is None
    assert (
        ev_valid.provenance.earthquake_without_tsunami_record_is_negative_label is False
    )

    # 1. Year-only precision MUST reject fabricated day/hour UTC
    with pytest.raises(ValidationError, match="Fabricated event_time_utc prohibited"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_ts_bad_year_utc",
            source_record_ids=("SYN-002",),
            event_time_utc=datetime(1509, 1, 1, 0, 0, tzinfo=timezone.utc),
            temporal_precision="YEAR_ONLY",
            event_year=1509,
            calendar_system="JULIAN",
            location=TsunamiEventLocation(sea_basin="MARMARA_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Synthetic test",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v1",
            uncertainty_metadata=base_uncertainty,
            provenance=base_provenance,
        )

    # 2. Earthquake magnitude alone CANNOT justify VERIFIED_* tsunami status
    with pytest.raises(
        ValidationError, match="requires structured verification_evidence"
    ):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_ts_eq_only",
            source_record_ids=("SYN-003",),
            event_time_utc=datetime(2020, 10, 30, 11, 51, tzinfo=timezone.utc),
            temporal_precision="EXACT_MINUTE",
            location=TsunamiEventLocation(
                latitude_deg=37.9, longitude_deg=26.8, sea_basin="AEGEAN_SEA"
            ),
            spatial_precision="COASTAL_SEGMENT_SUB_1KM",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            associated_earthquake_id="us7000c7y0",
            earthquake_magnitude=7.0,
            magnitude_type="Mw",
            verification_status="VERIFIED_INSTRUMENTAL_TIDE_GAUGE",
            observed_wave_height_m=None,
            observed_runup_m=None,
            inundation_distance_m=None,
            observation_station_id=None,
            has_non_earthquake_wave_evidence=False,
            evidence_reference="Earthquake only without wave evidence",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v1",
            uncertainty_metadata=base_uncertainty,
            provenance=base_provenance,
        )

    # 3. Multiple source_record_ids MUST NOT silently use SINGLE_SOURCE_RECORD
    with pytest.raises(ValidationError, match="silent auto-merge is prohibited"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_ts_automerge",
            source_record_ids=("NOAA-1", "EMTC-2"),
            event_time_utc=None,
            temporal_precision="YEAR_ONLY",
            event_year=1999,
            location=TsunamiEventLocation(sea_basin="AEGEAN_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Multi-source without reconciliation",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v1",
            uncertainty_metadata=base_uncertainty,
            provenance=TsunamiEventProvenance(
                is_synthetic=True,
                multi_source_reconciliation_status="SINGLE_SOURCE_RECORD",
            ),
        )

    # 4. Meteotsunami must not be linked as seismic associated_earthquake_id
    with pytest.raises(ValidationError, match="METEOTSUNAMI"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_ts_meteo_eq",
            source_record_ids=("SYN-004",),
            event_time_utc=None,
            temporal_precision="UNKNOWN",
            location=TsunamiEventLocation(sea_basin="AEGEAN_SEA"),
            spatial_precision="UNKNOWN",
            source_mechanism="METEOTSUNAMI",
            associated_earthquake_id="eq_999",
            verification_status="UNVERIFIED_REPORT",
            evidence_reference="Synthetic test",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v1",
            uncertainty_metadata=base_uncertainty,
            provenance=base_provenance,
        )


def test_ts0_geography_81_provinces_and_no_zero_risk_interior() -> None:
    geo = build_tsunami_geography_overview()
    assert geo["admin_provinces_total"] == 81
    assert geo["coastal_provinces_count"] == 28
    assert geo["interior_provinces_count"] == 53
    assert len(set(TURKIYE_COASTAL_PROVINCE_CODES)) == 28
    assert geo["interior_provinces_assigned_zero_risk_or_safe"] is False
    systems = geo["coastal_and_source_systems"]
    assert isinstance(systems, list)
    assert len(systems) == 7


def test_ts0_api_endpoints_empty_503_422_and_openapi_parity() -> None:
    expected_paths = [
        "/api/v1/tsunami/overview",
        "/api/v1/tsunami/capabilities",
        "/api/v1/tsunami/sources",
        "/api/v1/tsunami/methods",
        "/api/v1/tsunami/variables",
        "/api/v1/tsunami/geography",
        "/api/v1/tsunami/events/readiness",
        "/api/v1/tsunami/model-readiness",
        "/api/v1/tsunami/data-quality",
        "/api/v1/tsunami/limitations",
        "/api/v1/tsunami/cross-hazard-handoffs",
    ]

    # 1. CONNECTED_EMPTY across all 11 GET routes
    with _make_client(_EmptyDbConn()) as client:
        for path in expected_paths:
            resp = client.get(path)
            assert resp.status_code == 200, f"{path} returned {resp.status_code}"
            body = resp.json()
            assert body["database_status"] == "CONNECTED_EMPTY"
            assert body["model_status"] == "MODEL_NOT_TRAINED"
            assert body["official_tsunami_warning"] is False

        # 422 validation checks
        assert (
            client.get("/api/v1/tsunami/sources?category=INVALID_CAT").status_code
            == 422
        )
        assert (
            client.get("/api/v1/tsunami/methods?category=INVALID_CAT").status_code
            == 422
        )
        assert (
            client.get("/api/v1/tsunami/variables?category=INVALID_CAT").status_code
            == 422
        )
        assert client.get("/api/v1/tsunami/sources?limit=500").status_code == 422
        assert client.get("/api/v1/tsunami/sources?offset=-1").status_code == 422

        # OpenAPI parity check: all 11 TS0 routes preserved + 14 TS1 routes = 25 GET routes, 0 write routes
        schema = client.get("/openapi.json").json()
        tsunami_paths = {
            p: list(methods.keys())
            for p, methods in schema["paths"].items()
            if p.startswith("/api/v1/tsunami/")
        }
        assert set(expected_paths).issubset(set(tsunami_paths.keys()))
        assert len(tsunami_paths) >= 25
        assert all(methods == ["get"] for methods in tsunami_paths.values())

    # 2. HTTP 503 when DB is unavailable
    with _make_client(_BrokenDbConn()) as broken_client:
        for path in expected_paths:
            resp = broken_client.get(path)
            assert resp.status_code == 503, f"{path} expected 503 on DB error"


def test_ts0_migration_sql_integrity_no_bytea_select_only() -> None:
    root = Path(__file__).resolve().parents[2]
    py_path = root / "infrastructure" / "alembic" / "versions" / "ts_0001_foundation.py"
    sql_path = (
        root / "infrastructure" / "alembic" / "versions" / "ts_0001_foundation.sql"
    )
    py_text = py_path.read_text(encoding="utf-8")
    sql_text = sql_path.read_text(encoding="utf-8")

    assert 'revision = "ts_0001_foundation"' in py_text
    assert 'down_revision = "av_0009_model_verification"' in py_text
    assert "afet360_test_" in py_text
    sql_non_comment = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert sql_text.count("CREATE TABLE IF NOT EXISTS tsunami.") == 13
    assert "GRANT USAGE ON SCHEMA tsunami TO afet360_app;" in sql_text
    assert "GRANT SELECT ON" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
