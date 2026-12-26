"""AVALANCHE-1: Isolated Disposable PostGIS Importer & Live API Verification Script.

STRICT SAFETY: Refuses to run against any database whose name does not start with
'afet360_test_'. Never touches the persistent user database.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.source_registry import AVALANCHE_SOURCE_REGISTRY  # noqa: E402

GEOBOUNDARIES_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)


def import_av1_into_isolated_db(
    admin_db_url: str, summary_path: Path
) -> dict[str, int]:
    """Import verified AV-1 artifacts into an isolated disposable PostGIS test DB."""
    engine = create_engine(admin_db_url)
    with engine.begin() as conn:
        db_name = str(conn.scalar(text("SELECT current_database()")))
        if not db_name.startswith("afet360_test_"):
            raise RuntimeError(
                f"SAFETY BLOCK: Refusing to import into non-isolated DB {db_name!r}"
            )

        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        xwalk = json.loads(
            summary_path.with_name("av1_province_tile_crosswalk.json").read_text(
                encoding="utf-8"
            )
        )
        gb_json = json.loads(GEOBOUNDARIES_PATH.read_text(encoding="utf-8"))
        geom_by_name = {
            f["properties"]["shapeName"]: json.dumps(f["geometry"])
            for f in gb_json["features"]
        }

        # 1. Seed source registry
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

        # 2. Import 81 provinces
        prov_meta = {p["province_id"]: p for p in summary["province_summaries"]}
        for feat in gb_json["features"]:
            name = feat["properties"]["shapeName"]
            # match by name
            ps = next(
                x for x in summary["province_summaries"] if x["province_name"] == name
            )
            g_str = geom_by_name[name]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_provinces "
                    "(province_id, province_code, province_name, region_tr, region_en, "
                    "geodesic_area_km2, geometry_valid, geometry_sha256, "
                    "bbox_min_lon, bbox_min_lat, bbox_max_lon, bbox_max_lat, geom, "
                    "source_id, source_revision) "
                    "VALUES (:pid, :code, :name, :rtr, :ren, :area, TRUE, :sha, "
                    "ST_XMin(ST_SetSRID(ST_GeomFromGeoJSON(:g),4326)), "
                    "ST_YMin(ST_SetSRID(ST_GeomFromGeoJSON(:g),4326)), "
                    "ST_XMax(ST_SetSRID(ST_GeomFromGeoJSON(:g),4326)), "
                    "ST_YMax(ST_SetSRID(ST_GeomFromGeoJSON(:g),4326)), "
                    "ST_Multi(ST_MakeValid(ST_SetSRID(ST_GeomFromGeoJSON(:g),4326))), "
                    "'geoboundaries_tur_adm1_81_provinces', :rev) "
                    "ON CONFLICT (province_id) DO NOTHING"
                ),
                {
                    "pid": ps["province_id"],
                    "code": ps["province_code"],
                    "name": name,
                    "rtr": ps["region_tr"],
                    "ren": ps["region_tr"],
                    "area": ps["total_target_area_km2"],
                    "sha": summary["geoboundaries"]["sha256"],
                    "g": g_str,
                    "rev": summary["geoboundaries"]["source_revision"],
                },
            )

        # 3. Mountain domains
        for d in summary["mountain_domains"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_mountain_domains "
                    "(domain_id, name_tr, name_en, research_priority, representative_provinces_json, "
                    "total_domain_provinces_area_km2, dem_covered_area_km2, valid_dem_area_km2, "
                    "candidate_terrain_area_km2, coverage_fraction, scientific_rationale, "
                    "snow_climatology_context, source_revision) "
                    "VALUES (:domain_id, :name_tr, :name_en, :research_priority, CAST(:provs AS jsonb), "
                    ":total_domain_provinces_area_km2, :dem_covered_area_km2, :valid_dem_area_km2, "
                    ":candidate_terrain_area_km2, :coverage_fraction, :scientific_rationale, "
                    ":snow_climatology_context, :source_revision) "
                    "ON CONFLICT (domain_id) DO NOTHING"
                ),
                {**d, "provs": json.dumps(d["representative_provinces"])},
            )

        # 4. Terrain tiles (19 available)
        for t in summary["tile_qc"]:
            lat = int(t["tile_id"][1:3])
            lon = int(t["tile_id"][4:7])
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_terrain_tiles "
                    "(tile_id, source_id, source_revision, acquisition_origin, lat_sw, lon_sw, "
                    "turkey_intersection_km2, file_bytes, new_transfer_bytes, file_sha256, "
                    "raster_width, raster_height, valid_pixel_fraction, min_elevation_m, "
                    "max_elevation_m, mean_elevation_m, qc_status) "
                    "VALUES (:tile_id, 'copernicus_dem_glo30', 'copernicus_dem_glo30_public_2024', "
                    ":origin, :lat, :lon, 0.0, :file_bytes, :new_transfer_bytes, :sha256, "
                    ":w, :h, :vpf, :mine, :maxe, :meane, :qc_status) "
                    "ON CONFLICT (tile_id) DO NOTHING"
                ),
                {
                    **t,
                    "lat": lat,
                    "lon": lon,
                    "h": t["shape"][0],
                    "w": t["shape"][1],
                    "vpf": t["valid_pixel_fraction"],
                    "mine": t["min_elevation_m"],
                    "maxe": t["max_elevation_m"],
                    "meane": t["mean_elevation_m"],
                },
            )

        # 5. Derivatives
        for d in summary["tile_derivatives"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_terrain_derivatives "
                    "(derivative_id, tile_id, method_version, valid_interior_pixels, "
                    "flat_aspect_null_pixels, slope_mean_deg, slope_p90_deg, slope_max_deg, "
                    "tri_mean_m, tri_p90_m, relief_mean_m, profile_curv_p10, profile_curv_p90, "
                    "plan_curv_p10, plan_curv_p90, candidate_28_55_area_km2, "
                    "candidate_25_60_area_km2, candidate_30_50_area_km2) "
                    "VALUES (:derivative_id, :tile_id, :method_version, :valid_interior_pixels, "
                    ":flat_aspect_null_pixels, :slope_mean_deg, :slope_p90_deg, :slope_max_deg, "
                    ":tri_mean_m, :tri_p90_m, :relief_mean_m, :profile_curv_p10, :profile_curv_p90, "
                    ":plan_curv_p10, :plan_curv_p90, :candidate_28_55_area_km2, "
                    ":candidate_25_60_area_km2, :candidate_30_50_area_km2) "
                    "ON CONFLICT (derivative_id) DO NOTHING"
                ),
                d,
            )

        # 6. Province terrain summaries
        for ps in summary["province_summaries"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_province_terrain_summaries "
                    "(summary_id, province_id, total_target_area_km2, dem_covered_area_km2, "
                    "valid_dem_area_km2, unassessed_area_km2, land_cover_covered_area_km2, "
                    "candidate_terrain_area_km2, candidate_broad_25_60_km2, candidate_core_30_50_km2, "
                    "candidate_fraction_of_total_area, candidate_fraction_of_valid_area, "
                    "coverage_fraction, mean_elevation_m, max_elevation_m, mean_slope_deg, "
                    "tree_cover_fraction_in_valid, source_revision, assessment_status) "
                    "VALUES (:summary_id, :province_id, :total_target_area_km2, :dem_covered_area_km2, "
                    ":valid_dem_area_km2, :unassessed_area_km2, :land_cover_covered_area_km2, "
                    ":candidate_terrain_area_km2, :candidate_broad_25_60_km2, :candidate_core_30_50_km2, "
                    ":candidate_fraction_of_total_area, :candidate_fraction_of_valid_area, "
                    ":coverage_fraction, :mean_elevation_m, :max_elevation_m, :mean_slope_deg, "
                    ":tree_cover_fraction_in_valid, :source_revision, :assessment_status) "
                    "ON CONFLICT (summary_id) DO NOTHING"
                ),
                ps,
            )

        # 7. Land cover summaries
        for lc in summary["land_cover_summaries"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_land_cover_summaries "
                    "(summary_id, entity_type, entity_id, source_id, source_revision, "
                    "covered_area_km2, valid_pixel_count, tree_cover_fraction, shrubland_fraction, "
                    "grassland_fraction, bare_sparse_fraction, snow_ice_fraction, water_fraction, "
                    "other_classes_fraction) "
                    "VALUES (:summary_id, :entity_type, :entity_id, :source_id, :source_revision, "
                    ":covered_area_km2, :valid_pixel_count, :tree_cover_fraction, :shrubland_fraction, "
                    ":grassland_fraction, :bare_sparse_fraction, :snow_ice_fraction, :water_fraction, "
                    ":other_classes_fraction) "
                    "ON CONFLICT (summary_id) DO NOTHING"
                ),
                lc,
            )

        # 8. Artifacts provenance
        for art in summary["artifacts_manifest"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_artifact_provenance "
                    "(artifact_id, source_id, source_revision, parent_artifact_ids_json, "
                    "input_manifest_sha256, processing_method_version, output_sha256, "
                    "storage_uri, file_bytes, native_crs, native_resolution, valid_coverage, "
                    "scientific_limitations) "
                    "VALUES (:artifact_id, :source_id, :source_revision, CAST(:parents AS jsonb), "
                    ":input_manifest_sha256, :processing_method_version, :output_sha256, "
                    ":storage_uri, :file_bytes, :native_crs, :native_resolution, :valid_coverage, "
                    ":scientific_limitations) "
                    "ON CONFLICT (artifact_id) DO NOTHING"
                ),
                {**art, "parents": json.dumps(art["parent_artifact_ids"])},
            )

        # 9. National coverage assessment & QA run
        nc = summary["national_coverage"]
        conn.execute(
            text(
                "INSERT INTO avalanche.avalanche_coverage_assessments "
                "(assessment_id, scope_level, scope_id, total_area_km2, dem_covered_area_km2, "
                "valid_dem_area_km2, unassessed_area_km2, worldcover_covered_area_km2, "
                "acquired_tile_count, reused_tile_count, missing_tile_count, coverage_fraction, "
                "source_revision, limitations_note) "
                "VALUES ('av1_national_turkiye', 'NATIONAL', 'TUR', :tot, :dem, :vdem, :unass, :wc, "
                ":acq, :reused, :miss, :cov, 'av1_national_terrain_v1', "
                "'Partial national mountain coverage within 700 MiB AV-1 budget; missing tiles are DATA_INSUFFICIENT_UNASSESSED.') "
                "ON CONFLICT (assessment_id) DO NOTHING"
            ),
            {
                "tot": nc["total_turkey_area_km2"],
                "dem": nc["dem_covered_area_km2"],
                "vdem": nc["valid_dem_area_km2"],
                "unass": nc["unassessed_area_km2"],
                "wc": nc["worldcover_covered_area_km2"],
                "acq": nc["newly_acquired_dem_tiles_count"],
                "reused": nc["reused_dem_tiles_count"],
                "miss": nc["missing_dem_tiles_count"],
                "cov": nc["coverage_fraction"],
            },
        )

        conn.execute(
            text(
                "INSERT INTO avalanche.avalanche_terrain_qa_runs "
                "(qa_run_id, method_version, analytical_tests_passed, external_gdal_comparison_status, "
                "seam_pairs_checked, seam_max_abs_diff_m, peak_os_rss_mib, total_new_transfer_bytes, "
                "retry_and_failed_bytes, within_all_budgets) "
                "VALUES ('av1_qa_run_v1', :mv, :ap, :gdal, :sp, :smax, :rss, :xfer, :retry, :wb) "
                "ON CONFLICT (qa_run_id) DO NOTHING"
            ),
            {
                "mv": summary["method_version"],
                "ap": summary["numerical_validation"]["all_passed"],
                "gdal": summary["numerical_validation"][
                    "external_gdaldem_cli_comparison"
                ],
                "sp": summary["seam_qa"]["seam_pairs_checked"],
                "smax": summary["seam_qa"]["overall_max_abs_diff_m"],
                "rss": summary["peak_os_rss_mib"],
                "xfer": summary["acquisition_totals"]["total_new_transfer_bytes"],
                "retry": summary["acquisition_totals"]["retry_and_failed_bytes"],
                "wb": summary["acquisition_totals"]["within_all_budgets"],
            },
        )

        counts = {
            "provinces": len(prov_meta),
            "tiles": len(summary["tile_qc"]),
            "derivatives": len(summary["tile_derivatives"]),
            "land_cover": len(summary["land_cover_summaries"]),
            "artifacts": len(summary["artifacts_manifest"]),
            "crosswalk_records_computed": len(xwalk),
        }
    engine.dispose()
    return counts


if __name__ == "__main__":
    db_url = os.environ["AFET360_ISOLATED_ADMIN_DATABASE_URL"]
    summary_file = REPO_ROOT / ".local/research/avalanche/av1/av1_terrain_summary.json"
    print(json.dumps(import_av1_into_isolated_db(db_url, summary_file), indent=2))
