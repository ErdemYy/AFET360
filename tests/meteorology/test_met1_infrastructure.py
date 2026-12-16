"""Comprehensive deterministic test suite for AFET360 MET-1 + MET-1R Station Scientific Integrity."""

from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import pytest
from shapely.geometry import MultiPolygon, Polygon
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.acquisition import TransferBudgetTracker
from afet360_api.meteorology.geography import (
    GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256,
    CrossHazardGridAdapterContract,
    LoadedNationalGeography,
    ProvinceReferenceRecord,
    build_native_era5_grid_and_crosswalk,
    build_provisional_10km_research_grid_and_crosswalk,
    compute_geodesic_area_km2,
    load_geoboundaries_tur_adm1,
)
from afet360_api.meteorology.station_normalization import (
    ObservationConflictType,
    ObservationQualityStatus,
    PrecipitationAggregationStatus,
    StationGridCollocationRecord,
    StationRegistryRecord,
    aggregate_precipitation_intervals,
    audit_station_observations_quality,
    evaluate_climatology_baseline_readiness,
    interpret_isd_quality_code,
    normalize_ghcn_station_csv_with_accounting,
    normalize_isd_global_hourly_csv_with_accounting,
    parse_ghcnd_inventory_stream,
    parse_ghcnd_stations_stream,
    parse_isd_history_stream,
    reconcile_ghcn_and_isd_stations,
)
from afet360_api.operational.routes import operational_connection


def _synthetic_national_geography() -> LoadedNationalGeography:
    poly = Polygon([(32.5, 39.6), (33.2, 39.6), (33.2, 40.2), (32.5, 40.2)])
    mp = MultiPolygon([poly])
    area = compute_geodesic_area_km2(mp)
    rec = ProvinceReferenceRecord(
        province_id="tr_ankara_fixture",
        shape_iso="TR-06",
        name_tr="Ankara Fixture",
        name_en="Ankara Fixture",
        region_tr="İç Anadolu",
        region_en="Central Anatolia",
        geometry_sha256="a" * 64,
        bbox_wgs84=(32.5, 39.6, 33.2, 40.2),
        representative_lon=32.85,
        representative_lat=39.9,
        geodesic_area_km2=area,
    )
    return LoadedNationalGeography(
        source_path=Path("fixture.geojson"),
        source_sha256="b" * 64,
        provinces=(rec,),
        province_geometries={"tr_ankara_fixture": mp},
    )


def test_native_grid_identity_10km_provisional_and_crosswalk_area_integrity() -> None:
    geo = _synthetic_national_geography()
    era5_def, era5_cells, era5_geoms, era5_prov_cw = (
        build_native_era5_grid_and_crosswalk(geo)
    )
    assert era5_def.is_native_meteorological_grid is True
    assert era5_def.crs == "EPSG:4326"
    assert era5_def.cell_count == len(era5_cells) > 0
    total_cw_area = sum(c.intersection_area_km2 for c in era5_prov_cw)
    prov_area = geo.provinces[0].geodesic_area_km2
    assert abs(total_cw_area - prov_area) / prov_area < 0.005
    assert all(c.is_downscaling_model is False for c in era5_prov_cw)

    g10_def, g10_cells, era5_g10_cw = (
        build_provisional_10km_research_grid_and_crosswalk(geo, era5_geoms)
    )
    assert g10_def.provisional is True
    assert g10_def.crs == "EPSG:3035"
    assert g10_def.is_native_meteorological_grid is False
    assert len(g10_cells) > 0
    assert len(era5_g10_cw) > 0
    assert all(c.is_downscaling_model is False for c in era5_g10_cw)

    adapter = CrossHazardGridAdapterContract()
    assert adapter.utm35n_forced_nationally is False
    assert adapter.resampling_creates_new_measurement is False


def test_81_province_real_geoboundaries_if_present() -> None:
    real_path = Path(
        r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
    )
    if not real_path.exists():
        pytest.skip("Local read-only geoBoundaries artifact not present in CI runner")
    geo = load_geoboundaries_tur_adm1(
        real_path, expected_sha256=GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256
    )
    assert len(geo.provinces) == 81
    assert geo.source_sha256 == GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256


def test_ghcn_temporal_semantics_duplicates_conflicts_and_flags() -> None:
    station_lines = [
        "TUM00017130  39.9500   32.8830  891.0    ANKARA CENTRAL                         17130",
        "USW00094728  40.7789  -73.9692   42.7 NY NEW YORK CNTRL PK TWR                  72506",
    ]
    stations = parse_ghcnd_stations_stream(station_lines, country_prefix="TU")
    assert len(stations) == 1
    assert stations[0].wmo_id == "17130"
    assert stations[0].wmo_id_derivation_method == "PROVIDER_EXPLICIT_WMO_COLUMN"
    assert stations[0].station_relocation_evidence == "NOT_AVAILABLE_IN_CATALOG"

    inv = parse_ghcnd_inventory_stream(
        ["TUM00017130  39.9500   32.8830 TMAX 1973 2025"],
        station_ids={"TUM00017130"},
    )
    assert inv["TUM00017130"]["TMAX"] == (1973, 2025)

    csv_lines = [
        "TUM00017130,20240715,TMAX,385,,,S,0700",
        "TUM00017130,20240715,TMAX,385,,,S,0700",  # exact duplicate
        "TUM00017130,20240715,TMAX,392,,,S,0700",  # conflicting value -> tracked, not silently lost
        "TUM00017130,20240715,TMIN,210,,,S,",
        "TUM00017130,20240715,PRCP,0,T,,S,",  # trace != true zero
        "TUM00017130,20240716,PRCP,120,A,,S,",  # multi-day accumulation -> SUSPECT
        "TUM00017130,20240717,TMAX,400,,X,S,",  # provider Q_FLAG -> REJECTED (quarantined)
        "TUM00017130,20240718,PRCP,-9999,,,S,",  # missing sentinel -> UNASSESSED
        "TUM00017130,20249999,TMAX,300,,,S,",  # malformed date -> accounted, no crash
    ]
    res = normalize_ghcn_station_csv_with_accounting(csv_lines, is_synthetic=True)
    assert res.exact_duplicate_count == 1
    assert len(res.conflicts) == 1
    assert res.conflicts[0].conflict_type == ObservationConflictType.CONFLICTING_VALUE
    assert res.malformed_row_count == 1
    assert len(res.observations) == 6

    by_key = {
        (o.observation_date.isoformat(), o.variable_id): o for o in res.observations
    }
    tmax_rec = by_key[("2024-07-15", "daily_tmax")]
    # Daily GHCN record MUST NOT fabricate 00:00 UTC timestamp!
    assert tmax_rec.actual_observation_timestamp_utc is None
    assert tmax_rec.time_precision == "DAILY_WITH_OBS_TIME_LOCAL"
    assert tmax_rec.obs_time_raw == "0700"
    assert (
        by_key[("2024-07-15", "daily_tmin")].time_precision
        == "DAILY_LOCAL_NO_TIMESTAMP"
    )

    qa = audit_station_observations_quality(res.observations)
    assert qa.valid_count == 3
    assert qa.suspect_count == 1
    assert qa.rejected_count == 1
    assert qa.unassessed_count == 1


def test_isd_field_specific_qc_conflicts_and_precip_aggregation() -> None:
    # QC code '9' MUST NOT be blindly VALID!
    st9, elig9, interp9 = interpret_isd_quality_code("TMP", "9", value_is_missing=False)
    assert st9 == ObservationQualityStatus.UNASSESSED
    assert elig9 is False
    assert "GROSS_LIMITS_ONLY" in interp9

    hist_lines = [
        '"USAF","WBAN","STATION NAME","CTRY","STATE","ICAO","LAT","LON","ELEV(M)","BEGIN","END"',
        '"171300","99999","ANKARA CENTRAL","TU","","LTAC","+39.950","+032.883","+0891.0","19730101","20251201"',
    ]
    isd_st = parse_isd_history_stream(hist_lines, country_code="TU")
    assert len(isd_st) == 1
    assert (
        isd_st[0].wmo_id_derivation_method
        == "DERIVED_CANDIDATE_FROM_USAF_PREFIX_UNVERIFIED"
    )

    isd_csv = [
        "STATION,DATE,REPORT_TYPE,TMP,DEW,WND,SLP,VIS,AA1,AA2,OC1",
        '17130099999,2024-07-15T06:00:00,FM-12,"+0250,1","+0120,1","999,9,C,0000,1","10112,1","010000,1,N,1","06,0040,9,1","","0145,1"',
        '17130099999,2024-07-15T12:00:00,FM-12,"+0342,9","+0120,1","270,1,N,0055,1","10112,1","010000,1,N,1","06,0060,9,1","","9999,9"',
        '17130099999,2024-07-15T12:00:00,FM-15,"+0350,1","+0120,1","270,1,N,0055,1","10112,1","010000,1,N,1","01,0015,9,1","","9999,9"',
        '17130099999,BAD_DATE,FM-12,"+0100,1","+0100,1","270,1,N,0055,1","10112,1","010000,1,N,1","","",""',
    ]
    res = normalize_isd_global_hourly_csv_with_accounting(isd_csv, is_synthetic=True)
    assert res.malformed_row_count == 1
    # Conflicting TMP at 12:00 between FM-12 and FM-15 must be tracked
    assert any(c.variable_id == "temperature_2m" for c in res.conflicts)

    # Adjacent non-overlapping 6h + 6h = 10.0 mm COMPLETE over 12h window
    non_overlap_obs = [
        o
        for o in res.observations
        if o.variable_id == "precipitation" and o.interval_hours == 6.0
    ]
    agg_ok = aggregate_precipitation_intervals(
        non_overlap_obs,
        window_start_utc=datetime(2024, 7, 15, 0, 0, tzinfo=UTC),
        window_end_utc=datetime(2024, 7, 15, 12, 0, tzinfo=UTC),
    )
    assert agg_ok.status == PrecipitationAggregationStatus.COMPLETE
    assert agg_ok.total_mm == 10.0

    # Partial 24h window with only 12h covered -> PARTIAL (missing 12h NOT zero-filled)
    agg_partial = aggregate_precipitation_intervals(
        non_overlap_obs,
        window_start_utc=datetime(2024, 7, 15, 0, 0, tzinfo=UTC),
        window_end_utc=datetime(2024, 7, 16, 0, 0, tzinfo=UTC),
    )
    assert agg_partial.status == PrecipitationAggregationStatus.PARTIAL
    assert agg_partial.coverage_hours == 12.0

    # Overlapping 6h + 1h ending at 12:00 -> CONFLICTING_OVERLAP, total_mm withheld (None)!
    all_precip = [o for o in res.observations if o.variable_id == "precipitation"]
    agg_conflict = aggregate_precipitation_intervals(
        all_precip,
        window_start_utc=datetime(2024, 7, 15, 0, 0, tzinfo=UTC),
        window_end_utc=datetime(2024, 7, 15, 12, 0, tzinfo=UTC),
    )
    assert agg_conflict.status == PrecipitationAggregationStatus.CONFLICTING_OVERLAP
    assert agg_conflict.total_mm is None
    assert agg_conflict.overlapping_conflicts_count == 1


def test_station_alias_reconciliation_and_climatology_readiness() -> None:
    g = StationRegistryRecord(
        provider_station_id="TUM00017130",
        source_dataset_id="noaa_ghcn_daily",
        source_revision="v1",
        station_name="ANKARA",
        country_code="TU",
        latitude=39.95,
        longitude=32.883,
        elevation_m=891.0,
        wmo_id="17130",
        wmo_id_derivation_method="PROVIDER_EXPLICIT_WMO_COLUMN",
        observation_type="DAILY_STATION",
        license="CC0",
        attribution="NOAA",
    )
    i = StationRegistryRecord(
        provider_station_id="17130099999",
        source_dataset_id="noaa_isd_global_hourly",
        source_revision="v1",
        station_name="ANKARA CENTRAL",
        country_code="TU",
        latitude=39.951,
        longitude=32.884,
        elevation_m=895.0,
        wmo_id="17130",
        wmo_id_derivation_method="DERIVED_CANDIDATE_FROM_USAF_PREFIX_UNVERIFIED",
        observation_type="HOURLY_SYNOP_METAR",
        license="Public Domain",
        attribution="NOAA",
    )
    aliases = reconcile_ghcn_and_isd_stations([g], [i])
    assert len(aliases) == 1
    assert aliases[0].auto_merged is False

    dates = [date(y, 1, 1) for y in range(1991, 2021)] + [date(2020, 2, 29)]
    clim = evaluate_climatology_baseline_readiness("TUM00017130", "daily_tmax", dates)
    assert clim.available_years == 30
    assert clim.max_consecutive_missing_years == 0
    assert clim.homogenization_applied is False
    assert clim.baseline_frozen is False
    assert clim.af360_conservative_rule_met is False

    col = StationGridCollocationRecord(
        provider_station_id="TUM00017130",
        native_cell_id="era5_025_40.00N_33.00E",
        nearest_cell_distance_km=11.4,
        station_elevation_m=891.0,
        model_grid_elevation_m=950.0,
        elevation_difference_m=-59.0,
        temporal_overlap_days=366,
        coverage_fraction=0.98,
    )
    assert col.is_independent_forecast_validation is False


def test_transfer_budget_guard_and_db_unavailable_vs_empty_api() -> None:
    tracker = TransferBudgetTracker(max_total_bytes=1000)
    with pytest.raises(RuntimeError, match="Total MET-1 transfer budget exceeded"):
        tracker.check_budget("metadata", 1001)

    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db():
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")
    assert client.get("/api/v1/meteorology/geography/provinces").status_code == 503
    assert client.get("/api/v1/meteorology/stations/statistics").status_code == 503
    assert client.get("/api/v1/meteorology/stations?bbox=bad").status_code == 422
    app.dependency_overrides.clear()
