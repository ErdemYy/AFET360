"""Deterministic offline tests for AFET360 Phase 4A wildfire data acquisition & scientific invariants."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon  # type: ignore[import-untyped]

from afet360_api.operational.firms_catalog import PILOT_BBOXES
from afet360_api.operational.nasa_firms import parse_firms_csv, parse_acq_utc, redact_firms_url
from afet360_api.wildfire.catalog import (
    ALLOWED_WILDFIRE_HOSTS,
    PHASE_4A_BUDGET,
    WILDFIRE_DATA_SOURCES,
    WORLDCOVER_CLASSES,
    celsius_to_kelvin,
    deaccumulate_precipitation,
    kelvin_to_celsius,
    kmh_to_ms,
    meters_to_millimeters,
    ms_to_kmh,
    wind_components_from_speed_dir,
)
from afet360_api.wildfire.cds_client import (
    ERA5_LAND_VAR_GROUPS,
    deaccumulate_era5_land_daily_reset,
    deaccumulate_era5_land_series,
    expected_hours_in_month,
    get_process_rss_bytes,
    plan_era5_land_monthly_chunks,
    relative_humidity_from_t_td_c,
    validate_and_extract_netcdf,
    validate_era5_land_monthly_netcdf,
)
from afet360_api.wildfire.coverage_streaming import (
    COVERAGE_QUALIFICATION_PROTOCOL,
    StreamingGranuleLedger,
    VIIRS_COVERAGE_PAIRS,
    compute_coverage_metrics,
    evaluate_outcome_window_continuity,
    pair_fire_and_geo_entries,
    safe_cleanup_temp_file,
)
from afet360_api.wildfire.earthdata_coverage import (
    TRUSTED_EARTHDATA_AUTH_HOSTS,
    VIIRS_14IMG_FIRE_MASK_CLASSES,
    analyze_viirs_14img_fire_mask,
    analyze_vnp13a1_ndvi_pilot,
)
from afet360_api.wildfire.gfs_pilot import (
    CANDIDATE_06Z_ISSUE_LEADS,
    compute_effective_lead_hours,
    parse_apcp_accumulation_interval,
    parse_grib2_idx,
    select_wildfire_grib_ranges,
)
from afet360_api.wildfire.vegetation_aoi import (
    VNP13A1_FILL_VALUES,
    VNP13A1_PIXEL_RELIABILITY_MAP,
    decode_vnp13a1_vi_quality_bits,
)
from afet360_api.wildfire.package_runner import (
    GIB,
    PROJECT_TRANSFER_CAPS_GIB,
    GracefulStopController,
    build_gfs_g1_target_dates,
    build_package_plan,
    can_accept_transfer,
    compute_runner_status,
)
from afet360_api.wildfire.grid import GridCell, MuglaSpatialContext, _build_square_grid
from afet360_api.wildfire.land_cover import (
    LandCoverError,
    build_land_sea_mask_candidate,
    summarize_categorical_grid,
    validate_tiff_magic,
)
from afet360_api.wildfire.manifests import (
    AcquisitionManifest,
    CheckpointLedger,
    canonical_sha256,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    redact_url_and_params,
    write_atomic_bytes,
    write_atomic_json,
)
from afet360_api.wildfire.meteorology_archive import (
    build_native_era5_mapping,
    haversine_km,
    snap_to_era5_grid,
)
from afet360_api.wildfire.readiness import evaluate_phase4a_readiness
from afet360_api.wildfire.thermal_archive import (
    build_five_day_windows,
    compute_thermal_inventory,
)


def _synthetic_spatial_context() -> MuglaSpatialContext:
    from pyproj import Transformer
    from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]

    poly_wgs84 = Polygon([(28.0, 36.8), (28.6, 36.8), (28.6, 37.3), (28.0, 37.3), (28.0, 36.8)])
    to_32635 = Transformer.from_crs("EPSG:4326", "EPSG:32635", always_xy=True)
    to_4326 = Transformer.from_crs("EPSG:32635", "EPSG:4326", always_xy=True)
    poly_32635 = shapely_transform(to_32635.transform, poly_wgs84)
    primary = _build_square_grid(poly_32635, 10_000, to_4326)
    sensitivity = _build_square_grid(poly_32635, 5_000, to_4326)
    return MuglaSpatialContext(
        aoi_wgs84=poly_wgs84,
        aoi_32635=poly_32635,
        bounds_wgs84=(28.0, 36.8, 28.6, 37.3),
        primary_cells=primary,
        sensitivity_cells=sensitivity,
        to_32635=to_32635,
        to_4326=to_4326,
    )


def test_firms_archive_parsing_utc_and_deduplication() -> None:
    csv_body = (
        "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight,type\n"
        "37.10,28.30,335.4,0.4,0.38,2022-06-22,0035,N20,VIIRS,n,2,295.1,12.4,N,0\n"
        "37.10,28.30,335.4,0.4,0.38,2022-06-22,0035,N20,VIIRS,n,2,295.1,12.4,N,0\n"
        "37.11,28.31,340.0,0.4,0.38,2022-06-22,1135,N20,VIIRS,h,2,298.0,25.0,D,0\n"
        "99.00,28.31,340.0,0.4,0.38,2022-06-22,1135,N20,VIIRS,h,2,298.0,25.0,D,0\n"
    ).encode("utf-8")
    batch = parse_firms_csv(
        csv_body,
        source_id="VIIRS_NOAA20_SP",
        bbox=PILOT_BBOXES["mugla-pilot-bbox"],
        retrieved_at=datetime(2026, 11, 26, 12, 0, tzinfo=UTC),
    )
    assert batch.accepted_count == 2
    assert batch.duplicate_count == 1
    assert batch.rejected_count == 1
    assert batch.hotspots[0].observed_at == datetime(2022, 6, 22, 0, 35, tzinfo=UTC)
    assert batch.hotspots[0].frp_mw == 12.4
    assert parse_acq_utc("2022-06-22", "5") == datetime(2022, 6, 22, 0, 5, tzinfo=UTC)


def test_five_day_windows_cover_exact_date_span() -> None:
    windows = build_five_day_windows("VIIRS_SNPP_SP", date(2022, 1, 1), date(2022, 1, 12))
    assert len(windows) == 3
    assert [(w.start_date.isoformat(), w.day_range) for w in windows] == [
        ("2022-01-01", 5),
        ("2022-01-06", 5),
        ("2022-01-11", 2),
    ]


def test_unit_conversions_and_precipitation_deaccumulation() -> None:
    assert kelvin_to_celsius(300.15) == pytest.approx(27.0)
    assert celsius_to_kelvin(27.0) == pytest.approx(300.15)
    assert meters_to_millimeters(0.0125) == pytest.approx(12.5)
    assert kmh_to_ms(36.0) == pytest.approx(10.0)
    assert ms_to_kmh(10.0) == pytest.approx(36.0)
    u, v = wind_components_from_speed_dir(10.0, 90.0)  # Wind from East blows West (u=-10, v=0)
    assert u == pytest.approx(-10.0)
    assert v == pytest.approx(0.0, abs=1e-5)
    assert deaccumulate_precipitation([0.0, 1.2, 3.5, 3.5, 5.0]) == [0.0, 1.2, 2.3, 0.0, 1.5]
    with pytest.raises(ValueError):
        deaccumulate_precipitation([2.0, 1.0])


def test_aoi_membership_and_grid_assignment() -> None:
    ctx = _synthetic_spatial_context()
    inside, cell_10 = ctx.assign_cell(28.3, 37.05, 10_000)
    assert inside is True
    assert cell_10 is not None
    assert cell_10.resolution_m == 10_000

    # Point outside AOI geometry must NEVER be assigned a research cell
    outside, cell_out = ctx.assign_cell(27.5, 36.5, 10_000)
    assert outside is False
    assert cell_out is None


def test_native_era5_grid_mapping_tracks_shared_pixels() -> None:
    ctx = _synthetic_spatial_context()
    assert snap_to_era5_grid(37.216, 28.365) == (37.25, 28.25)
    assert haversine_km(37.0, 28.0, 37.0, 28.0) == pytest.approx(0.0)
    points, mapping = build_native_era5_mapping(ctx)
    assert len(points) < len(ctx.primary_cells)
    assert mapping["max_primary_cells_per_native_pixel"] >= 1
    assert mapping["max_sensitivity_cells_per_native_pixel"] >= mapping["max_primary_cells_per_native_pixel"]


def test_manifest_invariants_reanalysis_as_of_and_redaction(tmp_path: Path) -> None:
    dummy_val = "demo_" + "value_" + "0123456789"
    raw_url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{dummy_val}/VIIRS_NOAA20_SP/27.1,36.2,29.8,37.65/5/2022-06-22"
    clean_url, clean_params = redact_url_and_params(
        raw_url,
        {"MAP_KEY": dummy_val, "days": 5},
        secrets=(dummy_val,),
    )
    assert dummy_val not in clean_url
    assert "/[REDACTED]/" in clean_url
    assert clean_params["MAP_KEY"] == "[REDACTED]"
    assert redact_firms_url(raw_url) == clean_url

    digest = canonical_sha256({"ok": True})
    rev_id = deterministic_revision_id("ds", "prod", "2022", digest)
    prov_id = deterministic_provenance_id(rev_id, "step")

    # Reanalysis CANNOT be as_of_eligible=True
    with pytest.raises(ValueError, match="REANALYSIS"):
        AcquisitionManifest(
            dataset_id="era5_test",
            provider="open_meteo",
            product="era5",
            product_version="0.25",
            data_origin="REANALYSIS",
            source_url_redacted="https://archive-api.open-meteo.com/v1/archive",
            requested_temporal_coverage={"start": "2022-01-01", "end": "2022-12-31"},
            returned_temporal_coverage={"start": "2022-01-01", "end": "2022-12-31"},
            retrieved_at=datetime.now(UTC),
            publication_evidence="VERIFIED_ARCHIVE_METADATA",
            as_of_eligible=True,
            coverage_status="UNKNOWN",
            record_count=10,
            accepted_count=10,
            rejected_count=0,
            duplicate_count=0,
            missing_count=0,
            file_size_bytes=100,
            sha256=digest,
            license_ref="https://creativecommons.org/licenses/by/4.0/",
            attribution="Open-Meteo",
            source_revision_id=rev_id,
            provenance_record_id=prov_id,
            acquisition_status="COMPLETED",
        )

    # Unverified publication evidence CANNOT set as_of_eligible=True
    with pytest.raises(ValueError, match="verified publication evidence"):
        AcquisitionManifest(
            dataset_id="hf_test",
            provider="open_meteo",
            product="historical-forecast",
            product_version="v1",
            data_origin="FORECAST",
            source_url_redacted="https://historical-forecast-api.open-meteo.com/v1/forecast",
            requested_temporal_coverage={"start": "2022-01-01", "end": "2022-01-02"},
            returned_temporal_coverage={"start": "2022-01-01", "end": "2022-01-02"},
            retrieved_at=datetime.now(UTC),
            publication_evidence="UNKNOWN",
            as_of_eligible=True,
            coverage_status="UNKNOWN",
            record_count=10,
            accepted_count=10,
            rejected_count=0,
            duplicate_count=0,
            missing_count=0,
            file_size_bytes=100,
            sha256=digest,
            license_ref="https://creativecommons.org/licenses/by/4.0/",
            attribution="Open-Meteo",
            source_revision_id=rev_id,
            provenance_record_id=prov_id,
            acquisition_status="COMPLETED",
        )

    # Valid manifest persists atomically & verifies checksum
    valid_m = AcquisitionManifest(
        dataset_id="firms_test",
        provider="nasa_firms",
        product="VIIRS_NOAA20_SP",
        product_version="C2",
        data_origin="OBSERVED",
        source_url_redacted=clean_url,
        requested_temporal_coverage={"start": "2022-06-22", "end": "2022-06-22"},
        returned_temporal_coverage={"start": "2022-06-22", "end": "2022-06-22"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="UNKNOWN",
        record_count=0,
        accepted_count=0,
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=50,
        sha256=digest,
        license_ref="https://science.nasa.gov/researchers/science-information-policy/",
        attribution="NASA FIRMS",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="EMPTY_VALID",
    )
    out = valid_m.save(tmp_path / "m.json")
    assert out.is_file()
    assert len(file_sha256(out)) == 64


def test_checkpoint_ledger_interrupted_recovery_and_idempotent_replay(tmp_path: Path) -> None:
    ledger_path = tmp_path / "checkpoint.json"
    ledger = CheckpointLedger(ledger_path)
    ledger.mark_done("chunk_1", {"accepted": 5})
    ledger.mark_failed("chunk_2", "timeout")

    reloaded = CheckpointLedger(ledger_path)
    assert reloaded.is_done("chunk_1") is True
    assert reloaded.is_done("chunk_2") is False
    reloaded.mark_done("chunk_2", {"accepted": 3})
    assert "chunk_2" not in reloaded.failed
    assert reloaded.is_done("chunk_2") is True


def test_invalid_raster_detection_and_categorical_land_sea_mask(tmp_path: Path) -> None:
    html_fake = tmp_path / "fake.tif"
    write_atomic_bytes(html_fake, b"<html><body>403 Forbidden</body></html>")
    with pytest.raises(LandCoverError, match="not a valid TIFF"):
        validate_tiff_magic(html_fake)

    # Create tiny valid categorical uint8 GeoTIFF in EPSG:32635
    tif = tmp_path / "wc.tif"
    arr = np.array(
        [
            [10, 10, 80, 0],
            [20, 40, 80, 0],
            [50, 60, 80, 0],
            [10, 10, 80, 0],
        ],
        dtype=np.uint8,
    )
    transform = from_origin(600_000.0, 4_100_000.0, 100.0, 100.0)
    with rasterio.open(
        tif,
        "w",
        driver="GTiff",
        height=4,
        width=4,
        count=1,
        dtype="uint8",
        crs="EPSG:32635",
        transform=transform,
        nodata=0,
    ) as dst:
        dst.write(arr, 1)

    mask_tif = tmp_path / "mask.tif"
    meta = build_land_sea_mask_candidate(warped_land_cover_tif=tif, out_mask_tif=mask_tif)
    assert meta["land_pixels"] == 8
    assert meta["water_pixels"] == 4
    assert meta["nodata_pixels"] == 4  # NoData NEVER classified as water!
    assert meta["nodata_never_classified_as_water"] is True

    # Verify categorical grid summary preserves exact fractions
    cell_poly = Polygon(
        [
            (600_000.0, 4_099_600.0),
            (600_400.0, 4_099_600.0),
            (600_400.0, 4_100_000.0),
            (600_000.0, 4_100_000.0),
            (600_000.0, 4_099_600.0),
        ]
    )
    cell = GridCell("test_c", 10_000, 0, 0, cell_poly, 28.3, 37.0, 160_000.0, 1.0)
    summaries = summarize_categorical_grid(tif, {(0, 0): cell})
    assert len(summaries) == 1
    assert summaries[0]["valid_pixels"] == 12
    assert summaries[0]["forest_fraction"] == pytest.approx(4 / 12, abs=1e-5)
    assert summaries[0]["water_fraction"] == pytest.approx(4 / 12, abs=1e-5)


def test_readiness_never_marks_training_ready_when_coverage_or_as_of_blocked(tmp_path: Path) -> None:
    inv = compute_thermal_inventory(
        [
            {
                "acq_date": f"{yr}-07-15",
                "satellite": "N20",
                "product": "VIIRS_NOAA20_SP",
                "confidence": "HIGH",
                "daynight": "D",
                "aoi_membership": "INSIDE_AOI",
                "primary_cell_key": "g10km_r1_c1",
                "sensitivity_cell_key": "g5km_r2_c2",
            }
            for yr in range(2018, 2026)
        ]
    )
    report = evaluate_phase4a_readiness(
        thermal_inventory=inv,
        era5_summary={"years_covered": list(range(2018, 2026)), "overall_completeness_pct": 100.0},
        historical_forecast_pilot={
            "historical_forecast_stitched_2021_2025": {"2024": {}},
            "previous_runs_24_48_72h_2024_2025": {"2024": {}},
            "as_of_eligible_count": 0,
        },
        coverage_pilot={"pixel_level_cloud_mask_acquired": False, "total_cmr_granules_matched": 21, "ndvi_evi_feasibility": {"VNP13A1": {}}},
        effis_pilot={"status": "COMPLETED", "feature_count": 5},
        worldcover_summary={"primary_grid_count": 229, "sensitivity_grid_count": 813, "land_sea_mask_candidate": {"land_pixels": 100}},
        earthdata_pilot={"earthdata_auth_verified": True},
        output_path=tmp_path / "readiness.json",
    )
    assert report["software_pipeline_readiness"] == "READY"
    assert len(report["readiness_flags"]) == 10
    assert report["readiness_flags"]["MULTI_YEAR_COVERAGE_READY"] != "READY"
    assert report["readiness_flags"]["STRICT_AS_OF_READY"] == "BLOCKED"
    assert report["scientific_training_readiness"] != "TRAINING_READY"
    assert report["strict_as_of_supervised_training_readiness"] == "BLOCKED"
    assert report["sufficiency_metrics"]["negative_training_labels_generated"] == 0
    assert report["sufficiency_metrics"]["fwi_computed"] is False
    assert report["sufficiency_metrics"]["models_trained"] == 0


def test_catalog_and_resource_budget_guardrails() -> None:
    assert PHASE_4A_BUDGET.max_additional_disk_bytes == 20 * 1024**3
    assert PHASE_4A_BUDGET.max_process_ram_bytes <= 15 * 1024**3
    assert len(WILDFIRE_DATA_SOURCES) >= 8
    assert 80 in WORLDCOVER_CLASSES
    assert "firms.modaps.eosdis.nasa.gov" in ALLOWED_WILDFIRE_HOSTS
    # Ensure atomic json roundtrip works
    p = Path(".local/phase-4a/test_tmp_unit_check.json")
    write_atomic_json(p, {"id": str(uuid4())})
    assert json.loads(p.read_text(encoding="utf-8"))["id"]
    p.unlink(missing_ok=True)


def test_cds_rh_derivation_era5_land_deaccumulation_and_netcdf_validation(tmp_path: Path) -> None:
    import h5py

    # Equal temperature and dewpoint -> 100% RH
    assert relative_humidity_from_t_td_c(25.0, 25.0) == pytest.approx(100.0)
    # Hot dry Muğla summer (35 C, 10 C dewpoint) -> ~21.7% RH
    rh = relative_humidity_from_t_td_c(35.0, 10.0)
    assert 20.0 <= rh <= 24.0

    # ERA5-Land daily reset at index 0 and 24
    cum = [0.2, 0.5, 0.5] + [0.5] * 21 + [0.1, 0.4]
    hourly = deaccumulate_era5_land_daily_reset(cum)
    assert hourly[0] == pytest.approx(0.2)
    assert hourly[1] == pytest.approx(0.3)
    assert hourly[2] == pytest.approx(0.0)
    assert hourly[24] == pytest.approx(0.1)
    assert hourly[25] == pytest.approx(0.3)

    # HTML error rejected; valid HDF5/NetCDF-4 accepted
    bad = tmp_path / "err.nc"
    bad.write_bytes(b"<html>502 Bad Gateway</html>")
    with pytest.raises(ValueError, match="not valid NetCDF"):
        validate_and_extract_netcdf(bad, tmp_path / "out")

    good = tmp_path / "valid.nc"
    with h5py.File(good, "w") as f:
        f.create_dataset("t2m", data=np.array([[[300.15]]], dtype=np.float32))
    assert validate_and_extract_netcdf(good, tmp_path / "out") == [good]


def test_earthdata_host_allowlist_viirs_fire_mask_and_ndvi_decoding(tmp_path: Path) -> None:
    import h5py

    assert "data.lpdaac.earthdatacloud.nasa.gov" in TRUSTED_EARTHDATA_AUTH_HOSTS
    assert "d1nklfio7vscoe.cloudfront.net" not in TRUSTED_EARTHDATA_AUTH_HOSTS
    assert VIIRS_14IMG_FIRE_MASK_CLASSES[4] == "clouds"
    assert VIIRS_14IMG_FIRE_MASK_CLASSES[5] == "clear_land"
    assert VIIRS_14IMG_FIRE_MASK_CLASSES[9] == "high_confidence_fire"

    # Synthetic VIIRS 14IMG + 03IMG pair
    ctx = _synthetic_spatial_context()
    fm_path = tmp_path / "VJ114IMG_syn.nc"
    geo_path = tmp_path / "VJ103IMG_syn.nc"
    fm_arr = np.array([[5, 5, 4, 8], [1, 3, 5, 9]], dtype=np.uint8)
    lat_arr = np.full((2, 4), 37.05, dtype=np.float64)
    lon_arr = np.full((2, 4), 28.30, dtype=np.float64)
    with h5py.File(fm_path, "w") as f:
        f.create_dataset("fire mask", data=fm_arr)
        f.create_dataset("FP_latitude", data=np.array([37.05, 37.05]))
        f.create_dataset("FP_longitude", data=np.array([28.30, 28.30]))
    with h5py.File(geo_path, "w") as gf:
        g = gf.create_group("geolocation_data")
        g.create_dataset("latitude", data=lat_arr)
        g.create_dataset("longitude", data=lon_arr)

    res = analyze_viirs_14img_fire_mask(fire_mask_nc=fm_path, geolocation_nc=geo_path, ctx=ctx)
    cov = res["aoi_pixel_coverage"]
    assert cov["geolocation_matched"] is True
    assert cov["aoi_class_counts"]["clear_land"] == 3
    assert cov["aoi_class_counts"]["clouds"] == 1
    assert cov["aoi_class_counts"]["high_confidence_fire"] == 1
    assert cov["aoi_clear_observation_opportunity_fraction"] == pytest.approx(5 / 6, abs=1e-5)

    # Synthetic VNP13A1 NDVI/EVI HDF5 with scale factor 0.0001 and fill -15000
    ndvi_h5 = tmp_path / "VNP13A1_syn.h5"
    with h5py.File(ndvi_h5, "w") as nf:
        df = nf.create_group("HDFEOS/GRIDS/VIIRS_Grid_16Day_VI_500m/Data Fields")
        df.create_dataset("500 m 16 days NDVI", data=np.array([[4000, 6000], [-15000, 2000]], dtype=np.int32))
        df.create_dataset("500 m 16 days EVI", data=np.array([[2500, 3500], [-15000, 1000]], dtype=np.int32))
        df.create_dataset("500 m 16 days pixel reliability", data=np.array([[0, 0], [-1, 3]], dtype=np.int16))

    ndvi_res = analyze_vnp13a1_ndvi_pilot(ndvi_h5)
    assert ndvi_res["good_quality_ndvi_stats"]["count"] == 2
    assert ndvi_res["good_quality_ndvi_stats"]["mean"] == pytest.approx(0.5)
    assert ndvi_res["pixel_reliability_counts"]["cloudy"] == 1
    assert ndvi_res["pixel_reliability_counts"]["fill_nodata"] == 1


def test_coverage_9_metrics_denominators_separate_water_bowtie_and_clouds() -> None:
    # Reproduce the 2022-06-22 NOAA-20 pilot counts: 0 clouds, 23,530 bow-tie, 24,446 water
    counts = {
        "clear_land": 46306,
        "low_confidence_fire": 1,
        "nominal_confidence_fire": 49,
        "high_confidence_fire": 0,
        "clouds": 0,
        "water": 24446,
        "bow_tie_deletion": 23530,
        "not_processed": 0,
        "sun_glint": 0,
        "unclassified": 0,
    }
    m = compute_coverage_metrics(counts)
    assert m["total_aoi_swath_pixels"] == 94332
    assert m["non_water_pixels"] == 69886
    assert m["land_sky_denominator"] == 46356
    assert m["land_observation_opportunity"] == pytest.approx(1.0)
    # Non-water and total fractions MUST be strictly < 1.0 due to bow-tie and water
    assert m["clear_valid_land_fraction_of_non_water"] == pytest.approx(46356 / 69886, abs=1e-5)
    assert m["clear_valid_land_fraction_of_total"] == pytest.approx(46356 / 94332, abs=1e-5)
    assert m["bow_tie_deleted_fraction_of_total"] == pytest.approx(23530 / 94332, abs=1e-5)
    assert m["water_fraction_of_total"] == pytest.approx(24446 / 94332, abs=1e-5)
    assert m["cloud_obscured_fraction_of_land_sky"] == 0.0

    # Winter cloudy pass with 25% land-sky cloud cover
    cloudy = compute_coverage_metrics(
        {"clear_land": 750, "clouds": 250, "water": 500, "bow_tie_deletion": 0}
    )
    assert cloudy["land_observation_opportunity"] == pytest.approx(0.75)
    assert cloudy["cloud_obscured_fraction_of_land_sky"] == pytest.approx(0.25)
    assert cloudy["cloud_obscured_fraction_of_total"] == pytest.approx(250 / 1500, abs=1e-5)


def test_streaming_granule_ledger_states_and_safe_temp_cleanup(tmp_path: Path) -> None:
    ledger_path = tmp_path / "streaming_ledger.json"
    ledger = StreamingGranuleLedger(ledger_path)
    gid = "VJ114IMG.A2023015.1100"
    ledger.transition(gid, "PLANNED", platform="NOAA-20")
    ledger.transition(gid, "DOWNLOADED", bytes=1024)
    ledger.transition(gid, "TEMP_CLEANED", output_sha256="abc")

    reloaded = StreamingGranuleLedger(ledger_path)
    assert reloaded.state(gid) == "TEMP_CLEANED"
    assert reloaded.entries[gid]["bytes"] == 1024

    # Safe cleanup deletes inside temp_root, refuses outside temp_root
    temp_root = tmp_path / "streaming_temp"
    temp_root.mkdir()
    inside_file = temp_root / "granule.nc"
    inside_file.write_bytes(b"temp")
    assert safe_cleanup_temp_file(inside_file, temp_root) is True
    assert not inside_file.exists()

    outside_file = tmp_path / "protected_pilot.nc"
    outside_file.write_bytes(b"keep")
    with pytest.raises(ValueError, match="outside temp root"):
        safe_cleanup_temp_file(outside_file, temp_root)
    assert outside_file.exists()


def test_noaa_gfs_idx_parsing_range_selection_and_effective_lead() -> None:
    sample_idx = "\n".join(
        [
            "1:0:d=2022062200:PRMSL:mean sea level:24 hour fcst:",
            "581:310000000:d=2022062200:TMP:2 m above ground:24 hour fcst:",
            "582:310650000:d=2022062200:SPFH:2 m above ground:24 hour fcst:",
            "584:311900000:d=2022062200:RH:2 m above ground:24 hour fcst:",
            "585:312400000:d=2022062200:UGRD:10 m above ground:24 hour fcst:",
            "586:313100000:d=2022062200:VGRD:10 m above ground:24 hour fcst:",
            "596:319000000:d=2022062200:APCP:surface:18-24 hour acc fcst:",
            "597:319500000:d=2022062200:ACPCP:surface:18-24 hour acc fcst:",
        ]
    )
    records = parse_grib2_idx(sample_idx)
    assert len(records) == 8
    selected = select_wildfire_grib_ranges(records)
    assert set(selected.keys()) == {"t2m", "rh2m", "u10", "v10", "apcp"}
    assert selected["t2m"]["start_byte"] == 310000000
    assert selected["t2m"]["end_byte"] == 310649999
    assert selected["apcp"]["start_byte"] == 319000000
    assert selected["apcp"]["end_byte"] == 319499999

    init_dt = datetime(2022, 6, 22, 0, 0, tzinfo=UTC)
    avail_dt = datetime(2022, 6, 22, 3, 47, 17, tzinfo=UTC)
    assert compute_effective_lead_hours(init_dt, 24, avail_dt) == pytest.approx(20.21, abs=0.01)
    assert compute_effective_lead_hours(init_dt, 72, avail_dt) == pytest.approx(68.21, abs=0.01)


def test_cds_era5_land_leap_year_deaccumulation_and_monthly_netcdf_validation(tmp_path: Path) -> None:
    import h5py

    # Leap-year completeness check
    assert expected_hours_in_month(2020, 2) == 696
    assert expected_hours_in_month(2024, 2) == 696
    assert expected_hours_in_month(2021, 2) == 672
    assert len(plan_era5_land_monthly_chunks(2018, 2025)) == 96
    assert len(ERA5_LAND_VAR_GROUPS) == 5

    # Verify 00:00 UTC carries previous day's 24h total and 01:00 UTC resets
    start_dt = datetime(2020, 2, 1, 0, tzinfo=UTC)
    ts_list = [start_dt + timedelta(hours=h) for h in range(48)]
    # Synthetic cumulative ssrd (J/m2): 00:00 = 10e6 (prev day), 01:00 = 0.5e6 (reset), ..., 00:00 next day = 12e6
    vals = np.zeros((48, 2, 2), dtype=np.float64)
    vals[0] = 10_000_000.0
    for h in range(1, 25):
        vals[h] = h * 500_000.0
    for h in range(25, 48):
        vals[h] = (h - 24) * 400_000.0
    deacc, audit = deaccumulate_era5_land_series(vals, ts_list, unit_scale=1e-6)
    assert audit["first_step_00_utc_masked_for_boundary"] is True
    assert np.isnan(deacc[0, 0, 0])
    assert deacc[1, 0, 0] == pytest.approx(0.5)  # 01:00 UTC reset
    assert deacc[2, 0, 0] == pytest.approx(0.5)  # 02:00 UTC diff
    assert deacc[24, 0, 0] == pytest.approx(0.5)  # next day 00:00 UTC diff from 23:00
    assert deacc[25, 0, 0] == pytest.approx(0.4)  # next day 01:00 UTC reset
    assert audit["verified_00_to_01_reset_transitions"] == 2

    # Build a synthetic leap-year 2020-02 NetCDF-4 file (696 hours, 2x2 grid with 1 sea NaN cell)
    nc_path = tmp_path / "era5_land_2020_02.nc"
    n_h = 696
    t_epoch = [int((datetime(2020, 2, 1, 0, tzinfo=UTC) + timedelta(hours=h)).timestamp()) for h in range(n_h)]
    with h5py.File(nc_path, "w") as f:
        f.create_dataset("latitude", data=np.array([37.0, 36.9]))
        f.create_dataset("longitude", data=np.array([28.0, 28.1]))
        t_ds = f.create_dataset("valid_time", data=np.array(t_epoch, dtype=np.int64))
        t_ds.attrs["units"] = b"seconds since 1970-01-01"
        t2m = np.full((n_h, 2, 2), 290.15, dtype=np.float32)
        t2m[:, 1, 1] = np.nan  # 1 sea cell
        ds_t = f.create_dataset("t2m", data=t2m)
        ds_t.attrs["units"] = b"K"
        tp = np.zeros((n_h, 2, 2), dtype=np.float32)
        tp[:, 1, 1] = np.nan
        f.create_dataset("tp", data=tp).attrs["units"] = b"m"
        ssrd = np.zeros((n_h, 2, 2), dtype=np.float32)
        ssrd[:, 1, 1] = np.nan
        f.create_dataset("ssrd", data=ssrd).attrs["units"] = b"J m**-2"

    res = validate_era5_land_monthly_netcdf(nc_path, tmp_path / "ext", year=2020, month=2)
    assert res["is_leap_year"] is True
    assert res["as_of_eligible"] is False
    assert res["data_origin"] == "REANALYSIS"
    assert res["temporal"]["expected_hours"] == 696
    assert res["temporal"]["actual_hours"] == 696
    assert res["temporal"]["missing_hours"] == 0
    assert res["temporal"]["duplicate_timestamps"] == 0
    assert res["temporal"]["complete"] is True
    assert res["native_grid"]["valid_land_cells"] == 3
    assert res["native_grid"]["missing_sea_cells"] == 1
    assert res["unit_conversion_checks"]["t2m_c"]["mean"] == pytest.approx(17.0, abs=0.05)


def test_gfs_apcp_accumulation_interval_and_06z_issue_leads() -> None:
    assert CANDIDATE_06Z_ISSUE_LEADS == (12, 30, 54, 78)
    init_dt = datetime(2021, 7, 15, 0, 0, tzinfo=UTC)
    acc = parse_apcp_accumulation_interval("24-30 hour acc fcst", init_dt)
    assert acc["acc_start_hour"] == 24
    assert acc["acc_end_hour"] == 30
    assert acc["acc_duration_hours"] == 6
    assert acc["acc_start_utc"] == "2021-07-16T00:00:00+00:00"
    assert acc["acc_end_utc"] == "2021-07-16T06:00:00+00:00"

    # Verify 06:00 UTC issue time + 24/48/72h maps exactly to f030/f054/f078
    issue_dt = datetime(2021, 7, 15, 6, 0, tzinfo=UTC)
    for lead, expected_h in ((30, 24), (54, 48), (78, 72)):
        valid_dt = init_dt + timedelta(hours=lead)
        assert (valid_dt - issue_dt).total_seconds() / 3600.0 == expected_h


def test_vnp13a1_official_v002_qa_rank_keys_and_vi_quality_bitfield() -> None:
    # Verify official VNP13A1 v002 rank keys (NOT MODIS MOD13A1!)
    assert VNP13A1_PIXEL_RELIABILITY_MAP[0] == "excellent"
    assert VNP13A1_PIXEL_RELIABILITY_MAP[1] == "good"
    assert VNP13A1_PIXEL_RELIABILITY_MAP[2] == "acceptable"  # NOT snow_ice!
    assert VNP13A1_PIXEL_RELIABILITY_MAP[8] == "snow_ice"
    assert VNP13A1_PIXEL_RELIABILITY_MAP[9] == "cloud"
    assert VNP13A1_PIXEL_RELIABILITY_MAP[-4] == "water"
    assert -15000 in VNP13A1_FILL_VALUES and -13000 in VNP13A1_FILL_VALUES

    # Decode 16-bit VI Quality bitfield:
    # 0b0000_1000_0000_0000 -> land_water=001 (land), modland=00 (good), snow=0, shadow=0
    land_good = 0b0000_1000_0000_0000
    # bit 14 = 1 (possible snow/ice), modland=01
    snow_flag = (1 << 14) | 0b01
    qa_arr = np.array([land_good, snow_flag, 65535], dtype=np.uint16)
    decoded = decode_vnp13a1_vi_quality_bits(qa_arr)
    assert decoded["total_pixels"] == 3
    assert decoded["fill_65535"] == 1
    assert decoded["modland_00_good"] == 1
    assert decoded["land_only_flag_001"] == 1
    assert decoded["possible_snow_ice_bit14_yes"] == 1


def test_viirs_granule_pairing_detects_missing_duplicates_and_invalid_footprints() -> None:
    # Minimal spatial context with Muğla-like polygon
    aoi = Polygon([(27.2, 36.3), (29.7, 36.3), (29.7, 37.5), (27.2, 37.5), (27.2, 36.3)])

    class _DummyCtx:
        aoi_wgs84 = aoi

    valid_poly = [["36.0 27.0 36.0 30.0 38.0 30.0 38.0 27.0 36.0 27.0"]]
    fire_entries = [
        {
            "id": "F1",
            "title": "VNP14IMG.A2021196.1100.002",
            "time_start": "2021-07-15T11:00:00Z",
            "time_end": "2021-07-15T11:06:00Z",
            "day_night_flag": "DAY",
            "granule_size": "1.2",
            "polygons": valid_poly,
            "links": [{"rel": "http://esipfed.org/ns/fedsearch/1.1/data#", "href": "https://example.org/f1.nc"}],
        },
        {
            # Duplicate fire timestamp
            "id": "F1_DUP",
            "title": "VNP14IMG.A2021196.1100.002",
            "time_start": "2021-07-15T11:00:00Z",
            "granule_size": "1.2",
            "polygons": valid_poly,
            "links": [],
        },
        {
            # Missing geo counterpart
            "id": "F2_ORPHAN",
            "title": "VNP14IMG.A2021196.2300.002",
            "time_start": "2021-07-15T23:00:00Z",
            "granule_size": "1.0",
            "polygons": valid_poly,
            "links": [],
        },
        {
            # Invalid footprint
            "id": "F3_BADPOLY",
            "title": "VNP14IMG.A2021196.1200.002",
            "time_start": "2021-07-15T12:00:00Z",
            "granule_size": "1.0",
            "polygons": [],
            "links": [],
        },
    ]
    geo_entries = [
        {
            "id": "G1",
            "title": "VNP03IMG.A2021196.1100.002",
            "time_start": "2021-07-15T11:00:00Z",
            "granule_size": "170.0",
            "links": [{"rel": "http://esipfed.org/ns/fedsearch/1.1/data#", "href": "https://example.org/g1.nc"}],
        },
        {
            "id": "G3",
            "title": "VNP03IMG.A2021196.1200.002",
            "time_start": "2021-07-15T12:00:00Z",
            "granule_size": "170.0",
            "links": [],
        },
        {
            # Missing fire counterpart
            "id": "G4_ORPHAN",
            "title": "VNP03IMG.A2021196.0100.002",
            "time_start": "2021-07-15T01:00:00Z",
            "granule_size": "170.0",
            "links": [],
        },
    ]
    res = pair_fire_and_geo_entries(
        fire_entries,
        geo_entries,
        ctx=_DummyCtx(),  # type: ignore[arg-type]
        pair_spec=VIIRS_COVERAGE_PAIRS[0],
    )
    assert res["matched_pairs_aoi"] == 1
    assert res["duplicate_fire_timestamps"] == 1
    assert res["missing_geo_counterpart"] == 1
    assert res["missing_fire_counterpart"] == 1
    assert res["invalid_or_missing_footprints"] == 1


def test_outcome_window_continuity_rejects_single_pixel_and_preserves_unknown() -> None:
    issue_dt = datetime(2021, 7, 15, 6, 0, tzinfo=UTC)
    cells = ["c1", "c2", "c3"]
    # c1 has 2 qualifying passes in 24h; c2 has only 1 single-pixel intersection (must be rejected!); c3 is unobserved
    records = [
        {
            "cell_key": "c1",
            "platform": "Suomi-NPP",
            "acquisition_utc": "2021-07-15T11:00:00Z",
            "metrics": {"land_sky_denominator": 45, "land_observation_opportunity": 0.95},
        },
        {
            "cell_key": "c1",
            "platform": "NOAA-20",
            "acquisition_utc": "2021-07-15T23:30:00Z",
            "metrics": {"land_sky_denominator": 50, "land_observation_opportunity": 0.90},
        },
        {
            "cell_key": "c2",
            "platform": "Suomi-NPP",
            "acquisition_utc": "2021-07-15T11:00:00Z",
            "metrics": {"land_sky_denominator": 1, "land_observation_opportunity": 1.0},  # 1 pixel only!
        },
    ]
    res = evaluate_outcome_window_continuity(
        pass_cell_records=records,
        candidate_issue_utc=issue_dt,
        all_primary_cell_keys=cells,
        protocol=COVERAGE_QUALIFICATION_PROTOCOL,
    )
    w24 = res["windows"]["24h"]
    assert w24["qualifying_observation_opportunity_cells"] == 1
    assert w24["low_pixel_intersection_rejected_cells"] == 1
    assert w24["unobserved_cells_kept_unknown"] == 1
    assert w24["multi_granule_overlap_cells"] == 1
    assert w24["window_temporal_completeness"] == "UNKNOWN_BLOCK_COMPLETENESS"
    assert w24["negative_label_generation_blocked"] is True
    assert w24["negative_training_labels_generated"] == 0
    assert get_process_rss_bytes() > 0

    # Verify partial block explicitly marks INCOMPLETE_PARTIAL_BLOCK and blocks negative labels
    partial_res = evaluate_outcome_window_continuity(
        pass_cell_records=records,
        candidate_issue_utc=issue_dt,
        all_primary_cell_keys=cells,
        protocol=COVERAGE_QUALIFICATION_PROTOCOL,
        planned_pairs_in_block=28,
        completed_pairs_in_block=14,
    )
    assert partial_res["windows"]["72h"]["window_temporal_completeness"] == "INCOMPLETE_PARTIAL_BLOCK"
    assert partial_res["windows"]["72h"]["negative_label_generation_blocked"] is True


def test_31_package_plan_caps_gfs_g1_days_and_graceful_stop_recovery(tmp_path: Path) -> None:
    plan = build_package_plan()
    assert len(plan) == 31
    assert plan[0].package_id == "pkg-01"
    assert plan[1].package_id == "pkg-02"
    assert plan[2].package_id == "pkg-03"
    assert plan[-1].package_id == "pkg-31"
    assert sum(p.target_items for p in plan if p.source_type == "viirs_seasonal") == 7613
    assert sum(p.target_items for p in plan if p.source_type == "viirs_offseason_control") == 580
    assert all(p.hard_cap_gib <= 50.0 for p in plan if p.source_type.startswith("viirs_"))

    # Verify GFS Option G1 target blocks sum to exactly 990 days (920 May-Oct + 70 Feb 15-28)
    g1_blocks = build_gfs_g1_target_dates()
    total_g1_days = sum((ed - sd).days + 1 for sd, ed in g1_blocks)
    assert total_g1_days == 990

    # Verify pre-flight transfer budget guard rejects over-50 GiB package and over-1540 GiB project
    ok_within, _ = can_accept_transfer(
        package_bytes_used=49 * GIB,
        next_item_est_bytes=int(0.2 * GIB),
        package_cap_bytes=50 * GIB,
        source_total_bytes_used=100 * GIB,
        source_cap_bytes=1500 * GIB,
        project_total_bytes_used=120 * GIB,
    )
    assert ok_within is True

    ok_over_pkg, msg_pkg = can_accept_transfer(
        package_bytes_used=int(49.9 * GIB),
        next_item_est_bytes=int(0.2 * GIB),
        package_cap_bytes=50 * GIB,
        source_total_bytes_used=100 * GIB,
        source_cap_bytes=1500 * GIB,
        project_total_bytes_used=120 * GIB,
    )
    assert ok_over_pkg is False
    assert "Package hard cap" in msg_pkg

    ok_over_proj, msg_proj = can_accept_transfer(
        package_bytes_used=1 * GIB,
        next_item_est_bytes=2 * GIB,
        package_cap_bytes=50 * GIB,
        source_total_bytes_used=1490 * GIB,
        source_cap_bytes=1500 * GIB,
        project_total_bytes_used=int(PROJECT_TRANSFER_CAPS_GIB["project_total"] * GIB) - 1,
    )
    assert ok_over_proj is False
    assert "Project hard cap" in msg_proj

    # Verify graceful stop sentinel creation, detection, and clean clear on resume
    stop_file = tmp_path / "runner/STOP_REQUESTED"
    ctrl = GracefulStopController(stop_file)
    assert ctrl.should_stop() is False
    ctrl.request_stop("test shutdown")
    assert ctrl.should_stop() is True
    assert stop_file.is_file()
    ctrl.clear()
    assert ctrl.should_stop() is False
    assert not stop_file.is_file()

    # Verify live status computation on isolated empty base_dir reports honest 0% progress
    st = compute_runner_status(tmp_path)
    assert st["total_planned_packages"] == 31
    assert st["completed_packages"] == 0
    assert st["total_downloaded_gib"] == 0.0


def test_recovery_package_allowlist_blocks_viirs_auto_start() -> None:
    from afet360_api.wildfire.package_runner import (
        RECOVERY_ALLOWED_PACKAGES,
        validate_recovery_package_allowlist,
    )

    assert RECOVERY_ALLOWED_PACKAGES == ("pkg-01", "pkg-02", "pkg-03")
    assert validate_recovery_package_allowlist(["pkg-01", "pkg-02"]) == ["pkg-01", "pkg-02"]
    for blocked in ("pkg-04", "pkg-09", "pkg-31", "all"):
        with pytest.raises(ValueError, match="outside WF-4A local recovery allowlist"):
            validate_recovery_package_allowlist([blocked])


def test_stale_pid_liveness_check_and_cds_prioritized_chunk_order() -> None:
    import os
    from afet360_api.wildfire.cds_client import (
        get_available_ram_gib,
        prioritized_era5_land_monthly_chunks,
    )
    from afet360_api.wildfire.package_runner import is_pid_alive

    assert is_pid_alive(os.getpid()) is True
    assert is_pid_alive(None) is False
    assert is_pid_alive(-1) is False
    assert is_pid_alive(999_999_999) is False
    assert get_available_ram_gib() >= 0.0

    chunks = prioritized_era5_land_monthly_chunks(2018, 2025)
    assert len(chunks) == 96
    assert chunks[0] == (2018, 9)
    assert chunks[1] == (2021, 1)
    assert chunks[60] == (2025, 12)
    assert chunks[61] == (2018, 1)


def test_gfs_range_response_validation_rejects_full_object_http_200() -> None:
    from afet360_api.wildfire.gfs_pilot import (
        MAX_SINGLE_GRIB_MESSAGE_BYTES,
        validate_gfs_range_response,
    )

    valid_payload = b"GRIB" + b"\x00" * 96
    ok, msg = validate_gfs_range_response(
        status_code=206,
        headers={"Content-Range": "bytes 100-199/5000"},
        content=valid_payload,
        start_byte=100,
        end_byte=199,
    )
    assert ok is True and msg == "OK"

    # Unexpected HTTP 200 full-object response (>5 MiB) MUST be rejected to protect transfer budget
    huge_payload = b"GRIB" + b"\x00" * (MAX_SINGLE_GRIB_MESSAGE_BYTES + 10)
    ok_200, reason_200 = validate_gfs_range_response(
        status_code=200,
        headers={},
        content=huge_payload,
        start_byte=100,
        end_byte=199,
    )
    assert ok_200 is False
    assert "HTTP 200" in reason_200

    # Bad magic header MUST be rejected
    ok_bad, _ = validate_gfs_range_response(
        status_code=206,
        headers={},
        content=b"HTML" + b"\x00" * 96,
        start_byte=100,
        end_byte=199,
    )
    assert ok_bad is False


def test_appeears_scientific_parity_contract_and_empty_token_redaction() -> None:
    from afet360_api.wildfire.vegetation_aoi import (
        APPEEARS_VNP13A1_REQUIRED_LAYERS,
        check_appeears_auth_status,
        evaluate_appeears_scientific_parity,
    )

    assert len(APPEEARS_VNP13A1_REQUIRED_LAYERS) == 4
    assert "500_m_16_days_NDVI" in APPEEARS_VNP13A1_REQUIRED_LAYERS
    assert check_appeears_auth_status("")["authenticated"] is False

    ref = {
        "composite_start_utc": "2021-05-01T00:00:00.000Z",
        "composite_end_utc": "2021-05-16T23:59:59.000Z",
        "aoi_hq_ndvi_mean": 0.5450,
        "aoi_hq_evi_mean": 0.3120,
        "aoi_hq_ndvi_count": 78210,
    }
    good = {**ref, "projection": "native", "resampling": "none"}
    assert evaluate_appeears_scientific_parity(reference_summary=ref, candidate_summary=good)["parity_passed"] is True

    resampled_bad = {**ref, "projection": "geographic", "resampling": "bilinear"}
    assert (
        evaluate_appeears_scientific_parity(reference_summary=ref, candidate_summary=resampled_bad)["parity_passed"]
        is False
    )


def test_parallel_recovery_dry_run_enforces_caps_and_allowlist(tmp_path: Path) -> None:
    from afet360_api.wildfire.package_runner import run_parallel_recovery

    res = run_parallel_recovery(
        packages=["pkg-01", "pkg-02"],
        base_dir=tmp_path,
        cds_workers=3,
        gfs_workers=4,
        dry_run=True,
    )
    assert res["dry_run"] is True
    assert res["packages"] == ["pkg-01", "pkg-02"]
    assert res["viirs_auto_start_blocked"] is True
    assert res["max_wall_seconds"] == 43200.0


def test_appeears_area_task_payload_uses_native_sinusoidal_and_4_layers(tmp_path: Path) -> None:
    from afet360_api.wildfire.appeears_client import (
        _extract_doy_tag,
        _match_layer_key,
        build_mugla_appeears_area_task_payload,
        run_appeears_ndvi_production,
    )

    ctx = _synthetic_spatial_context()
    payload = build_mugla_appeears_area_task_payload(
        task_name="AFET360_test",
        start_date_mmddyyyy="05-01-2021",
        end_date_mmddyyyy="06-25-2021",
        ctx=ctx,
    )
    assert payload["task_type"] == "area"
    assert payload["params"]["output"]["projection"] == "native"
    assert payload["params"]["output"]["format"]["type"] == "geotiff"
    layers = [x["layer"] for x in payload["params"]["layers"]]
    assert layers == [
        "500_m_16_days_NDVI",
        "500_m_16_days_EVI",
        "500_m_16_days_pixel_reliability",
        "500_m_16_days_VI_Quality",
    ]
    assert _match_layer_key("VNP13A1.002__500_m_16_days_NDVI_doy2021121_aid0001.tif") == "ndvi"
    assert _match_layer_key("VNP13A1.002__500_m_16_days_EVI_doy2021121_aid0001.tif") == "evi"
    assert _match_layer_key("VNP13A1.002__500_m_16_days_EVI2_doy2021121_aid0001.tif") is None
    assert _match_layer_key("VNP13A1.002__500_m_16_days_pixel_reliability_doy2021121_aid0001.tif") == "pixel_reliability"
    assert _extract_doy_tag("VNP13A1.002__500_m_16_days_NDVI_doy2021121_aid0001.tif") == "2021121"

    # Production MUST refuse to start if pilot scientific parity has not passed yet
    with pytest.raises(RuntimeError, match="pilot scientific parity has not passed"):
        run_appeears_ndvi_production(ctx=ctx, base_dir=tmp_path)
