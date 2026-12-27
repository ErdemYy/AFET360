"""AVALANCHE-3: Isolated Disposable PostGIS Importer for Snow Observations & Climatology.

STRICT SAFETY: Refuses to run against any database whose name does not start with
'afet360_test_'. Never touches the persistent user database.
Supports SHA-256 verification and idempotent second import across all 12 AV-3 tables.
"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.source_registry import AVALANCHE_SOURCE_REGISTRY  # noqa: E402


def import_av3_into_isolated_db(
    admin_db_url: str,
    av3_summary_path: Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Import verified AV-3 snow observations into an isolated disposable PostGIS test DB."""
    raw = av3_summary_path.read_bytes()
    actual_sha = sha256(raw).hexdigest()
    if expected_sha256 is not None and actual_sha != expected_sha256.lower():
        raise ValueError(
            f"AV-3 summary SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}"
        )
    summary: dict[str, Any] = json.loads(raw.decode("utf-8"))
    sat = summary["satellite_results"]
    era5 = summary["era5_land_reuse"]

    engine = create_engine(admin_db_url)
    with engine.begin() as conn:
        db_name = str(conn.scalar(text("SELECT current_database()")))
        if not db_name.startswith("afet360_test_"):
            raise RuntimeError(
                f"SAFETY BLOCK: Refusing to import into non-isolated DB {db_name!r}"
            )

        # Ensure source registry seeded
        for s in AVALANCHE_SOURCE_REGISTRY:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_source_registry "
                    "(source_id, category, official_provider, product_name, reference_url_or_doi, "
                    "data_license, license_status, access_terms, acquisition_permission, "
                    "redistribution_permission, authentication_status, terms_acceptance_status, "
                    "temporal_coverage, spatial_resolution, observation_latency, acquisition_status, "
                    "production_ingestion_eligible, reused_from_afet360_module, scientific_limitations) "
                    "VALUES (:source_id, :category, :official_provider, :product_name, :reference_url_or_doi, "
                    ":data_license, :license_status, :access_terms, :acquisition_permission, "
                    ":redistribution_permission, :authentication_status, :terms_acceptance_status, "
                    ":temporal_coverage, :spatial_resolution, :observation_latency, :acquisition_status, "
                    ":production_ingestion_eligible, :reused_from_afet360_module, :scientific_limitations) "
                    "ON CONFLICT (source_id) DO NOTHING"
                ),
                s.model_dump(mode="json"),
            )

        # 1. Snow source products
        products = [
            {
                "product_record_id": "av3_prod_era5_land_monthly",
                "source_id": "era5_land_reanalysis",
                "provider": "ECMWF Copernicus CDS (DROUGHT-6R Reuse)",
                "exact_product_id": "reanalysis-era5-land-monthly-means",
                "collection_id": "era5-land-monthly",
                "product_version": "DROUGHT-6R_00UTC_REPAIRED",
                "native_resolution": "0.10 deg (~9 km) monthly",
                "acquisition_permission": "PERMITTED_REUSED_LOCAL_ARCHIVE",
                "redistribution_permission": "DERIVED_RESEARCH_SUMMARIES_WITH_ATTRIBUTION",
                "authentication_status": "REUSED_ZERO_TRANSFER",
                "license": "Copernicus C3S License",
                "terms_acceptance": "ACCEPTED_IN_DROUGHT_1_6",
                "acquisition_status": "REUSED_VERIFIED_444_MONTHS",
            },
            {
                "product_record_id": "av3_prod_modis_terra_aqua",
                "source_id": "modis_snow_cover_mod10a1",
                "provider": "NASA NSIDC via Microsoft Planetary Computer STAC",
                "exact_product_id": "MOD10A1.061 / MYD10A1.061",
                "collection_id": "modis-10A1-061",
                "product_version": "061",
                "native_resolution": "~500 m Sinusoidal daily",
                "acquisition_permission": "OPEN_STAC_ANONYMOUS_SAS",
                "redistribution_permission": "NASA_OPEN_DATA_WITH_ATTRIBUTION",
                "authentication_status": "MPC_OPEN_SAS_NO_EARTHDATA_KEY",
                "license": "NASA Open Data / MPC",
                "terms_acceptance": "VERIFIED",
                "acquisition_status": "PILOT_ACQUIRED_VERIFIED",
            },
            {
                "product_record_id": "av3_prod_sentinel2_l2a",
                "source_id": "sentinel_2_optical_l2a",
                "provider": "ESA Copernicus via Microsoft Planetary Computer STAC",
                "exact_product_id": "S2A/S2B L2A",
                "collection_id": "sentinel-2-l2a",
                "product_version": "PB_05_10",
                "native_resolution": "10m Green (B03) / 20m SWIR (B11) & SCL",
                "acquisition_permission": "OPEN_STAC_ANONYMOUS_SAS",
                "redistribution_permission": "COPERNICUS_OPEN_DATA",
                "authentication_status": "MPC_OPEN_SAS_NO_CDSE_KEY",
                "license": "Copernicus Open Data",
                "terms_acceptance": "VERIFIED",
                "acquisition_status": "PILOT_ACQUIRED_VERIFIED",
            },
            {
                "product_record_id": "av3_prod_sentinel1_grd",
                "source_id": "sentinel_1_sar_grd",
                "provider": "ESA Copernicus via Microsoft Planetary Computer STAC",
                "exact_product_id": "S1A IW GRD",
                "collection_id": "sentinel-1-grd",
                "product_version": "L1_GRD",
                "native_resolution": "10m IW GRD (uncalibrated metadata)",
                "acquisition_permission": "OPEN_STAC_METADATA_ONLY",
                "redistribution_permission": "COPERNICUS_OPEN_DATA",
                "authentication_status": "MPC_STAC_METADATA_VERIFIED",
                "license": "Copernicus Open Data",
                "terms_acceptance": "VERIFIED",
                "acquisition_status": "WET_SNOW_PROCESSING_NOT_READY",
            },
        ]
        for prod in products:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_source_products "
                    "(product_record_id, source_id, provider, exact_product_id, collection_id, "
                    "product_version, native_resolution, acquisition_permission, redistribution_permission, "
                    "authentication_status, license, terms_acceptance, acquisition_status) "
                    "VALUES (:product_record_id, :source_id, :provider, :exact_product_id, :collection_id, "
                    ":product_version, :native_resolution, :acquisition_permission, :redistribution_permission, "
                    ":authentication_status, :license, :terms_acceptance, :acquisition_status) "
                    "ON CONFLICT (product_record_id) DO NOTHING"
                ),
                prod,
            )

        # 2. Satellite scenes
        for sc in sat["scenes"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_satellite_scenes "
                    "(scene_id, pilot_id, season_tag, sensor, platform, collection_id, "
                    "acquisition_time_utc, observation_date, native_resolution_text, "
                    "processing_resolution_m, processing_baseline, cloud_cover_metadata_pct, license) "
                    "VALUES (:scene_id, :pilot_id, :season_tag, :sensor, :platform, :collection_id, "
                    ":acquisition_time_utc, :observation_date, :native_res, :processing_resolution_m, "
                    ":pb, :cc, :license) ON CONFLICT (scene_id) DO NOTHING"
                ),
                {
                    **sc,
                    "acquisition_time_utc": (
                        None
                        if sc.get("acquisition_time_utc") in (None, "None", "")
                        else sc["acquisition_time_utc"]
                    ),
                    "native_res": str(sc["native_resolution_m"]),
                    "pb": sc.get("processing_baseline"),
                    "cc": sc.get("cloud_cover_metadata_pct"),
                },
            )

        # 3. Observation assets
        for art in sat["artifacts"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_observation_assets "
                    "(artifact_id, source_id, stac_item_id, product_id, acquisition_time_utc, "
                    "retrieval_time_utc, native_resolution, processing_resolution, crs, shape_json, "
                    "processing_method_version, parent_artifact_hashes_json, output_sha256, "
                    "output_bytes, license, scientific_limitations) "
                    "VALUES (:artifact_id, :source_id, :stac_item_id, :product_id, :acquisition_time_utc, "
                    ":retrieval_time_utc, :native_resolution, :processing_resolution, :crs, CAST(:sh AS jsonb), "
                    ":processing_method_version, CAST(:ph AS jsonb), :output_sha256, :output_bytes, "
                    ":license, :scientific_limitations) ON CONFLICT (artifact_id) DO NOTHING"
                ),
                {
                    **art,
                    "acquisition_time_utc": (
                        None
                        if art.get("acquisition_time_utc") in (None, "None", "")
                        else art["acquisition_time_utc"]
                    ),
                    "sh": json.dumps(art["shape"]),
                    "ph": json.dumps(art["parent_artifact_hashes"]),
                },
            )

        # 4. Snow-cover summaries
        for cov in sat["snow_cover_summaries"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_cover_summaries "
                    "(summary_id, pilot_id, season_tag, sensor, scene_id, observation_date, "
                    "total_target_area_km2, source_footprint_area_km2, valid_observation_area_km2, "
                    "classified_area_km2, snow_covered_area_km2, snow_free_area_km2, "
                    "cloud_obscured_area_km2, water_excluded_area_km2, invalid_area_km2, "
                    "unobserved_area_km2, snow_fraction_of_target_area, "
                    "snow_fraction_of_valid_observed_area, mean_ndsi_valid, "
                    "sensitivity_by_threshold_json, area_accounting_method) "
                    "VALUES (:summary_id, :pilot_id, :season_tag, :sensor, :scene_id, :observation_date, "
                    ":total_target_area_km2, :source_footprint_area_km2, :valid_observation_area_km2, "
                    ":classified_area_km2, :snow_covered_area_km2, :snow_free_area_km2, "
                    ":cloud_obscured_area_km2, :water_excluded_area_km2, :invalid_area_km2, "
                    ":unobserved_area_km2, :snow_fraction_of_target_area, "
                    ":snow_fraction_of_valid_observed_area, :mean_ndsi_valid, "
                    "CAST(:sens AS jsonb), :area_accounting_method) "
                    "ON CONFLICT (summary_id) DO NOTHING"
                ),
                {
                    **cov,
                    "sens": json.dumps(cov.get("sensitivity_by_threshold") or {}),
                },
            )

        # 5. ERA5-Land monthly climatology (12 national months)
        rev_tag = str(summary.get("revision") or "era5_land_drought6r_00utc_repaired")
        id_prefix = "av3r" if rev_tag.startswith("av3r") else "av3"
        for mc in era5["monthly_climatology"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_climatology "
                    "(climatology_id, scope_level, scope_id, month_number, "
                    "ref_1991_2020_swe_mm_mean, eval_2021_2025_swe_mm_mean, swe_anomaly_2021_2025_mm, "
                    "swe_anomaly_pct, ref_1991_2020_sde_m_mean, eval_2021_2025_sde_m_mean, "
                    "ref_1991_2020_rsn_kg_m3_mean, ref_1991_2020_snowfall_mm_day, "
                    "ref_1991_2020_snowmelt_mm_day, ref_1991_2020_snow_presence_frac, "
                    "eval_2021_2025_snow_presence_frac, source_revision) "
                    "VALUES (:cid, 'NATIONAL', 'TUR', :month, :ref_1991_2020_swe_mm_mean, "
                    ":eval_2021_2025_swe_mm_mean, :swe_anomaly_2021_2025_mm, :swe_anomaly_pct, "
                    ":ref_1991_2020_sde_m_mean, :eval_2021_2025_sde_m_mean, "
                    ":ref_1991_2020_rsn_kg_m3_mean, :ref_1991_2020_snowfall_mm_day_equiv, "
                    ":ref_1991_2020_snowmelt_mm_day_equiv, :ref_1991_2020_monthly_snow_presence_frac, "
                    ":eval_2021_2025_monthly_snow_presence_frac, :rev_tag) "
                    "ON CONFLICT (climatology_id) DO NOTHING"
                ),
                {**mc, "cid": f"{id_prefix}_clim_tur_m{mc['month']:02d}", "rev_tag": rev_tag},
            )

        # 6. SWE summaries (national + 6 pilots)
        seas = era5["seasonal_summary"]
        phys = era5.get("physical_consistency_feb2024") or era5["swe_physical_consistency_qa"][
            "feb_2024_snow_ge_5mm_turkiye_cells"
        ]
        conn.execute(
            text(
                "INSERT INTO avalanche.avalanche_snow_swe_summaries "
                "(swe_summary_id, scope_level, scope_id, ref_1991_2020_jfm_swe_mm, "
                "eval_2021_2025_jfm_swe_mm, jfm_swe_anomaly_pct, feb_2024_swe_mm, "
                "feb_2024_sde_m, feb_2024_rsn_kg_m3, source_revision) "
                "VALUES (:sid, 'NATIONAL', 'TUR', :rj, :ej, :ap, :f_swe, :f_sde, :f_rsn, "
                ":rev_tag) ON CONFLICT (swe_summary_id) DO NOTHING"
            ),
            {
                "sid": f"{id_prefix}_swe_national_tur",
                "rj": seas["jfm_ref_1991_2020_swe_mm"],
                "ej": seas["jfm_eval_2021_2025_swe_mm"],
                "ap": seas["jfm_anomaly_pct"],
                "f_swe": phys.get("swe_mm", phys.get("mean_swe_mm")),
                "f_sde": phys.get("physical_depth_m", phys.get("mean_snow_depth_m")),
                "f_rsn": phys.get("density_kg_m3", phys.get("mean_snow_density_kg_m3")),
                "rev_tag": rev_tag,
            },
        )
        for pid, pctx in era5["pilot_era5_context"].items():
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_swe_summaries "
                    "(swe_summary_id, scope_level, scope_id, ref_1991_2020_jfm_swe_mm, "
                    "eval_2021_2025_jfm_swe_mm, jfm_swe_anomaly_pct, feb_2024_swe_mm, "
                    "feb_2024_sde_m, feb_2024_rsn_kg_m3, source_revision) "
                    "VALUES (:sid, 'PILOT', :pid, :ref_1991_2020_jfm_swe_mm, "
                    ":eval_2021_2025_jfm_swe_mm, :jfm_swe_anomaly_pct, :feb_2024_swe_mm, "
                    ":feb_2024_sde_m, :feb_2024_rsn_kg_m3, :rev_tag) "
                    "ON CONFLICT (swe_summary_id) DO NOTHING"
                ),
                {**pctx, "sid": f"{id_prefix}_swe_pilot_{pid}", "pid": pid, "rev_tag": rev_tag},
            )

        # 7 & 8. Snowline estimates & elevation bands
        band_cnt = 0
        for sl in sat["snowline_results"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snowline_estimates "
                    "(snowline_id, pilot_id, season_tag, sensor, scene_id, observation_date, "
                    "dem_tile_id, support_status, snowline_elevation_m, transition_band_low_m, "
                    "transition_band_high_m, lowest_snow_pixel_is_snowline, reason) "
                    "VALUES (:snowline_id, :pilot_id, :season_tag, :sensor, :scene_id, :observation_date, "
                    ":dem_tile_id, :status, :snowline_elevation_m, :transition_band_low_m, "
                    ":transition_band_high_m, :lowest_snow_pixel_is_snowline, :reason) "
                    "ON CONFLICT (snowline_id) DO NOTHING"
                ),
                sl,
            )
            for idx, b in enumerate(sl["bands"]):
                band_cnt += 1
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_snow_elevation_bands "
                        "(band_id, snowline_id, pilot_id, observation_date, sensor, "
                        "elev_min_m, elev_max_m, total_pixels, valid_pixels, snow_pixels, "
                        "snow_fraction_of_valid, sufficient_support) "
                        "VALUES (:bid, :slid, :pid, :od, :sensor, :elev_min_m, :elev_max_m, "
                        ":total_pixels, :valid_pixels, :snow_pixels, :snow_fraction_of_valid, "
                        ":sufficient_support) ON CONFLICT (band_id) DO NOTHING"
                    ),
                    {
                        **b,
                        "bid": f"{sl['snowline_id']}_b{idx:02d}",
                        "slid": sl["snowline_id"],
                        "pid": sl["pilot_id"],
                        "od": sl["observation_date"],
                        "sensor": sl["sensor"],
                    },
                )

        # 9. Sentinel-1 wet-snow feasibility
        for wf in sat["sentinel1_feasibility"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_wet_snow_feasibility "
                    "(feasibility_id, pilot_id, winter_scene_id, reference_scene_id, "
                    "has_compatible_reference, same_orbit_geometry_verified, "
                    "polarization_parity_verified, radiometric_calibration_ready, "
                    "terrain_correction_ready, layover_mask_ready, radar_shadow_mask_ready, "
                    "feasibility_status, missing_requirements_json, wet_snow_map_generated, "
                    "sar_proves_avalanche_debris) "
                    "VALUES (:fid, :pilot_id, :winter_scene_id, :reference_scene_id, "
                    ":has_compatible_reference_acquisition, :same_orbit_geometry_verified, "
                    ":polarization_parity_verified, :radiometric_calibration_ready, "
                    ":terrain_correction_ready, :layover_mask_ready, :radar_shadow_mask_ready, "
                    ":feasibility_status, CAST(:mr AS jsonb), :wet_snow_map_generated, "
                    ":sar_proves_avalanche_debris) ON CONFLICT (feasibility_id) DO NOTHING"
                ),
                {
                    **wf,
                    "fid": f"av3_s1_feas_{wf['pilot_id']}",
                    "mr": json.dumps(wf["missing_requirements"]),
                },
            )

        # 10. Cross-source comparisons
        for cmp in sat["cross_source_comparisons"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_source_comparisons "
                    "(comparison_id, pilot_id, season_tag, source_a, source_b, observation_date, "
                    "common_valid_count, bias, mae, categorical_agreement, "
                    "physical_equivalence_note, is_ground_truth_accuracy) "
                    "VALUES (:comparison_id, :pilot_id, :season_tag, :source_a, :source_b, "
                    ":observation_date, :common_valid_count, :bias, :mae, :categorical_agreement, "
                    ":physical_equivalence_note, :is_ground_truth_accuracy) "
                    "ON CONFLICT (comparison_id) DO NOTHING"
                ),
                {
                    **cmp,
                    "bias": cmp.get("bias"),
                    "mae": cmp.get("mae"),
                    "categorical_agreement": cmp.get("categorical_agreement"),
                },
            )

        # 11. 81-province snow data quality matrix
        for pq in summary["province_sufficiency_matrix"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_data_quality "
                    "(quality_id, province_id, province_code, province_name, "
                    "administrative_group_label, era5_land_monthly_status, av1r_dem_footprint_km2, "
                    "valid_terrain_derivative_status, modis_pilot_status, sentinel2_pilot_status, "
                    "sentinel1_pilot_status, high_altitude_station_status, snowpack_stratigraphy_status) "
                    "VALUES (:qid, :province_id, :province_code, :province_name, "
                    ":administrative_group_label, :era5_land_monthly_snow_climatology, "
                    ":av1r_dem_footprint_km2, :valid_terrain_derivative_support, "
                    ":modis_pilot_coverage, :sentinel2_pilot_coverage, :sentinel1_pilot_coverage, "
                    ":high_altitude_station_observations, :snowpack_stratigraphy_and_weak_layers) "
                    "ON CONFLICT (quality_id) DO NOTHING"
                ),
                {**pq, "qid": f"av3_dq_{pq['province_id']}"},
            )

        # 12. Historical matches (only for events present in avalanche_historical_events)
        hm_inserted = 0
        for hm in summary["historical_event_matches"]:
            exists = conn.scalar(
                text(
                    "SELECT 1 FROM avalanche.avalanche_historical_events WHERE event_id = :eid"
                ),
                {"eid": hm["event_id"]},
            )
            if not exists:
                continue
            hm_inserted += 1
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_snow_historical_matches "
                    "(match_id, event_id, event_date_local, event_year, event_time_precision, "
                    "geometry_type, dem_tile_id, modis_terra_archive_era, modis_aqua_archive_era, "
                    "sentinel2_archive_era, sentinel1_archive_era, era5_land_monthly_archive_era, "
                    "satellite_observation_date, observation_time_diff_days, snow_match_status, "
                    "settlement_context_is_release_snow, reason) "
                    "VALUES (:mid, :event_id, :event_date_local, :event_year, :event_time_precision, "
                    ":geometry_type, :dem_tile_id, :modis_terra_archive_era, :modis_aqua_archive_era, "
                    ":sentinel2_archive_era, :sentinel1_archive_era, :era5_land_monthly_archive_era, "
                    ":satellite_observation_date, :observation_time_diff_days, :snow_match_status, "
                    ":settlement_context_is_release_snow, :reason) ON CONFLICT (match_id) DO NOTHING"
                ),
                {**hm, "mid": f"av3_hm_{hm['event_id']}"},
            )

        counts = {
            "summary_sha256": actual_sha,
            "source_products": len(products),
            "scenes": len(sat["scenes"]),
            "artifacts": len(sat["artifacts"]),
            "snow_cover_summaries": len(sat["snow_cover_summaries"]),
            "climatology_months": len(era5["monthly_climatology"]),
            "swe_summaries": 1 + len(era5["pilot_era5_context"]),
            "snowline_estimates": len(sat["snowline_results"]),
            "elevation_bands": band_cnt,
            "wet_snow_feasibility": len(sat["sentinel1_feasibility"]),
            "cross_source_comparisons": len(sat["cross_source_comparisons"]),
            "province_data_quality": len(summary["province_sufficiency_matrix"]),
            "historical_matches": hm_inserted,
        }
    engine.dispose()
    return counts


if __name__ == "__main__":
    db_url = os.environ["AFET360_ISOLATED_ADMIN_DATABASE_URL"]
    summary_file = REPO_ROOT / ".local/research/avalanche/av3/av3r_snow_summary.json"
    if not summary_file.exists():
        summary_file = REPO_ROOT / ".local/research/avalanche/av3/av3_snow_summary.json"
    print(json.dumps(import_av3_into_isolated_db(db_url, summary_file), indent=2))
