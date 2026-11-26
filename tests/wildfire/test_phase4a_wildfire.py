"""Deterministic offline tests for AFET360 Phase 4A wildfire data acquisition & scientific invariants."""

from __future__ import annotations

from datetime import UTC, date, datetime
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
    deaccumulate_era5_land_daily_reset,
    relative_humidity_from_t_td_c,
    validate_and_extract_netcdf,
)
from afet360_api.wildfire.coverage_streaming import (
    StreamingGranuleLedger,
    compute_coverage_metrics,
    safe_cleanup_temp_file,
)
from afet360_api.wildfire.earthdata_coverage import (
    TRUSTED_EARTHDATA_AUTH_HOSTS,
    VIIRS_14IMG_FIRE_MASK_CLASSES,
    analyze_viirs_14img_fire_mask,
    analyze_vnp13a1_ndvi_pilot,
)
from afet360_api.wildfire.gfs_pilot import (
    compute_effective_lead_hours,
    parse_grib2_idx,
    select_wildfire_grib_ranges,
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
