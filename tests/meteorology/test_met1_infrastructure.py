"""Comprehensive deterministic & PostGIS test suite for AFET360 MET-1 National Infrastructure."""

from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import pytest
from shapely.geometry import Polygon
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
    ObservationQualityStatus,
    StationGridCollocationRecord,
    StationRegistryRecord,
    audit_station_observations_quality,
    evaluate_climatology_baseline_readiness,
    normalize_ghcn_station_csv_stream,
    normalize_isd_global_hourly_csv_stream,
    parse_ghcnd_inventory_stream,
    parse_ghcnd_stations_stream,
    parse_isd_history_stream,
    reconcile_ghcn_and_isd_stations,
)
from afet360_api.operational.routes import operational_connection


def _synthetic_national_geography() -> LoadedNationalGeography:
    poly = Polygon([(32.5, 39.6), (33.2, 39.6), (33.2, 40.2), (32.5, 40.2)])
    from shapely.geometry import MultiPolygon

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
    # Sum of intersection areas against fixture province matches province geodesic area within 0.5%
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


def test_ghcn_metadata_and_observation_normalization_flags() -> None:
    station_lines = [
        "TUM00017130  39.9500   32.8830  891.0    ANKARA CENTRAL                         17130",
        "USW00094728  40.7789  -73.9692   42.7 NY NEW YORK CNTRL PK TWR                  72506",
    ]
    stations = parse_ghcnd_stations_stream(station_lines, country_prefix="TU")
    assert len(stations) == 1
    assert stations[0].provider_station_id == "TUM00017130"
    assert stations[0].wmo_id == "17130"

    inv = parse_ghcnd_inventory_stream(
        ["TUM00017130  39.9500   32.8830 TMAX 1973 2025"],
        station_ids={"TUM00017130"},
    )
    assert inv["TUM00017130"]["TMAX"] == (1973, 2025)

    csv_lines = [
        "TUM00017130,20240715,TMAX,385,,,S,",
        "TUM00017130,20240715,TMAX,385,,,S,",  # duplicate -> deduplicated
        "TUM00017130,20240715,TMIN,210,,,S,",
        "TUM00017130,20240715,PRCP,0,T,,S,",  # trace != true zero
        "TUM00017130,20240716,PRCP,120,A,,S,",  # multi-day accumulation -> SUSPECT
        "TUM00017130,20240717,TMAX,400,,X,S,",  # provider Q_FLAG -> REJECTED (quarantined)
        "TUM00017130,20240718,PRCP,-9999,,,S,",  # missing sentinel -> UNASSESSED, value=None
    ]
    obs = normalize_ghcn_station_csv_stream(csv_lines, is_synthetic=True)
    assert len(obs) == 6
    assert all(o.is_synthetic is True for o in obs)
    by_key = {(o.observation_date.isoformat(), o.variable_id): o for o in obs}
    assert by_key[("2024-07-15", "daily_tmax")].value == 38.5
    assert by_key[("2024-07-15", "precipitation")].is_trace is True
    assert by_key[("2024-07-16", "precipitation")].is_multi_day_accumulation is True
    assert (
        by_key[("2024-07-16", "precipitation")].quality_status
        == ObservationQualityStatus.SUSPECT
    )
    assert (
        by_key[("2024-07-17", "daily_tmax")].quality_status
        == ObservationQualityStatus.REJECTED
    )
    assert by_key[("2024-07-17", "daily_tmax")].scientific_eligible is False
    assert by_key[("2024-07-18", "precipitation")].value is None
    assert (
        by_key[("2024-07-18", "precipitation")].quality_status
        == ObservationQualityStatus.UNASSESSED
    )

    qa = audit_station_observations_quality(obs)
    assert qa.valid_count == 3
    assert qa.suspect_count == 1
    assert qa.rejected_count == 1
    assert qa.unassessed_count == 1
    assert qa.trace_count == 1
    assert qa.multiday_count == 1


def test_isd_metadata_normalization_intervals_sentinels_and_calm_wind() -> None:
    hist_lines = [
        '"USAF","WBAN","STATION NAME","CTRY","STATE","ICAO","LAT","LON","ELEV(M)","BEGIN","END"',
        '"171300","99999","ANKARA CENTRAL","TU","","LTAC","+39.950","+032.883","+0891.0","19730101","20251201"',
    ]
    isd_st = parse_isd_history_stream(hist_lines, country_code="TU")
    assert len(isd_st) == 1
    assert isd_st[0].wmo_id == "17130"
    assert isd_st[0].icao_id == "LTAC"

    isd_csv = [
        "STATION,DATE,REPORT_TYPE,TMP,DEW,WND,SLP,VIS,AA1,OC1",
        '17130099999,2024-07-15T12:00:00,FM-12,"+0342,1","+0120,1","999,9,C,0000,1","10112,1","010000,1,N,1","06,0045,9,1","0145,1"',
        '17130099999,2024-07-15T15:00:00,FM-15,"+9999,9","+9999,9","270,1,N,0055,2","99999,9","999999,9,9,9","01,0010,2,1","9999,9"',
    ]
    obs = normalize_isd_global_hourly_csv_stream(isd_csv, is_synthetic=True)
    by_key = {(o.observation_time_utc[:16], o.variable_id): o for o in obs}
    assert by_key[("2024-07-15T12:00", "temperature_2m")].value == 34.2
    assert by_key[("2024-07-15T12:00", "wind_direction_10m")].value is None  # calm wind
    assert by_key[("2024-07-15T12:00", "precipitation")].interval_hours == 6.0
    assert by_key[("2024-07-15T12:00", "precipitation")].value == 4.5
    assert by_key[("2024-07-15T12:00", "wind_gust_10m")].value == 14.5
    assert (
        by_key[("2024-07-15T15:00", "temperature_2m")].value is None
    )  # +9999 sentinel
    assert (
        by_key[("2024-07-15T15:00", "wind_speed_10m")].quality_status
        == ObservationQualityStatus.SUSPECT
    )
    assert by_key[("2024-07-15T15:00", "precipitation")].interval_hours == 1.0
    assert by_key[("2024-07-15T15:00", "precipitation")].is_trace is True


def test_station_alias_reconciliation_no_auto_merge_and_climatology_readiness() -> None:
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
        observation_type="HOURLY_SYNOP_METAR",
        license="Public Domain",
        attribution="NOAA",
    )
    aliases = reconcile_ghcn_and_isd_stations([g], [i])
    assert len(aliases) == 1
    assert aliases[0].auto_merged is False
    assert aliases[0].reconciliation_status == "CANDIDATE_ALIAS_UNMERGED"

    # Climatology baseline readiness (does not freeze baseline)
    dates = [date(y, 1, 1) for y in range(1991, 2021)] + [date(2020, 2, 29)]
    clim = evaluate_climatology_baseline_readiness("TUM00017130", "daily_tmax", dates)
    assert clim.available_years == 30
    assert clim.complete_years == 0
    assert clim.leap_day_count == 1
    assert clim.baseline_frozen is False
    assert clim.met3_candidate_eligible is False

    # Station-grid collocation contract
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

    # 1. Database unavailable -> 503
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

    # 2. Invalid bbox & >366d observation range -> 422
    assert client.get("/api/v1/meteorology/stations?bbox=bad").status_code == 422
    assert (
        client.get(
            "/api/v1/meteorology/stations/s1/observations"
            "?start=2020-01-01T00:00:00Z&end=2025-01-01T00:00:00Z"
        ).status_code
        == 422
    )
    app.dependency_overrides.clear()
