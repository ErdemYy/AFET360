"""AVALANCHE-4: Isolated Disposable PostGIS Importer for PRA & Static Susceptibility.

STRICT SAFETY: Refuses to run against any database whose name does not start with
'afet360_test_'. Never touches the persistent user database.
Supports SHA-256 verification and idempotent second import across all 12 AV-4 tables.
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


def import_av4_into_isolated_db(
    admin_db_url: str,
    av4_summary_path: Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Import verified AV-4 PRA & static susceptibility results into an isolated disposable PostGIS DB."""
    raw = av4_summary_path.read_bytes()
    actual_sha = sha256(raw).hexdigest()
    if expected_sha256 is not None and actual_sha != expected_sha256.lower():
        raise ValueError(
            f"AV-4 summary SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}"
        )
    summary: dict[str, Any] = json.loads(raw.decode("utf-8"))
    mv = summary["method_version"]

    engine = create_engine(admin_db_url)
    with engine.begin() as conn:
        db_name = str(conn.scalar(text("SELECT current_database()")))
        if not db_name.startswith("afet360_test_"):
            raise RuntimeError(
                f"SAFETY BLOCK: Refusing to import into non-isolated DB {db_name!r}"
            )

        # 1. Method & Literature registry
        for ref in summary["literature_registry"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_method_registry "
                    "(method_id, method_version, display_name, literature_ref_id, doi, "
                    "scope_description, calibration_status, validated_for_turkiye) "
                    "VALUES (:mid, :mv, :title, :ref_id, :doi, :scope, "
                    "'RESEARCH_PARAMETER_SET_NOT_CALIBRATED', FALSE) "
                    "ON CONFLICT (method_id) DO NOTHING"
                ),
                {
                    "mid": f"av4_lit_{ref['ref_id']}",
                    "mv": mv,
                    "title": ref["title"][:256],
                    "ref_id": ref["ref_id"],
                    "doi": ref["doi"],
                    "scope": ref["scope_used_in_av4"],
                },
            )

        # 2. Parameter sets
        for p in summary["parameter_sets"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_parameter_sets "
                    "(param_set_id, parameter_family, label, method_version, parameters_json) "
                    "VALUES (:pid, 'SLOPE_MEMBERSHIP', :label, :mv, CAST(:pj AS jsonb)) "
                    "ON CONFLICT (param_set_id) DO NOTHING"
                ),
                {
                    "pid": p["param_set_id"],
                    "label": p["label"],
                    "mv": mv,
                    "pj": json.dumps(p),
                },
            )

        # 3. Scenarios
        for s in summary["scenarios"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_scenarios "
                    "(scenario_id, scenario_code, product_category, required_variables_json, "
                    "optional_variables_json, weights_json, combination_rule, pra_candidate_threshold, "
                    "missingness_policy, calibration_status, method_version, scientific_rationale) "
                    "VALUES (:scenario_id, :scenario_code, :product_category, CAST(:rv AS jsonb), "
                    "CAST(:ov AS jsonb), CAST(:wj AS jsonb), :combination_rule, :pra_candidate_threshold, "
                    ":missingness_policy, :calibration_status, :method_version, :scientific_rationale) "
                    "ON CONFLICT (scenario_id) DO NOTHING"
                ),
                {
                    **s,
                    "rv": json.dumps(s["required_variables"]),
                    "ov": json.dumps(s["optional_variables"]),
                    "wj": json.dumps(s["weights"]),
                },
            )

        # 4. Terrain features
        for tf in summary["terrain_features"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_terrain_features "
                    "(feature_assessment_id, tile_id, feature_name, method_version, units, "
                    "native_resolution_m, neighborhood_support, valid_pixel_count, mean_value, "
                    "p50_value, p95_value, max_value, processing_status, is_current_wind_loading) "
                    "VALUES (:feature_assessment_id, :tile_id, :feature_name, :method_version, :units, "
                    ":native_resolution_m, :neighborhood_support, :valid_pixel_count, :mean_value, "
                    ":p50_value, :p95_value, :max_value, :processing_status, :is_current_wind_loading) "
                    "ON CONFLICT (feature_assessment_id) DO NOTHING"
                ),
                tf,
            )

        # 5. Tile input coverage
        for tc in summary["tile_coverage"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_input_coverage "
                    "(coverage_id, tile_id, av1r_persistence_class, dem_valid_area_km2, "
                    "worldcover_supported_area_km2, snow_context_supported_area_km2, "
                    "full_input_supported_area_km2, unassessed_area_km2, av4_rasters_persisted, method_version) "
                    "VALUES (:coverage_id, :tile_id, :av1r_persistence_class, :dem_valid_area_km2, "
                    ":worldcover_supported_area_km2, :snow_context_supported_area_km2, "
                    ":full_input_supported_area_km2, :unassessed_area_km2, :av4_rasters_persisted, :method_version) "
                    "ON CONFLICT (coverage_id) DO NOTHING"
                ),
                tc,
            )

        # 6. Release candidates
        for c in summary["release_candidates"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_release_candidates "
                    "(candidate_id, record_type, tile_id, province_code, mountain_domain, scenario_id, "
                    "method_version, source_raster_revision, connectivity, min_patch_area_m2, pixel_count, "
                    "planimetric_area_m2, surface_area_m2, mean_susceptibility_score, max_susceptibility_score, "
                    "mean_slope_deg, mean_elevation_m, max_elevation_m, centroid_lon, centroid_lat, "
                    "touches_tile_boundary, geometry_valid, geometry_sha256, geometry_geojson, "
                    "is_historical_release_polygon, is_calibrated_probability) "
                    "VALUES (:candidate_id, :record_type, :tile_id, :province_code, :mountain_domain, :scenario_id, "
                    ":method_version, :source_raster_revision, :connectivity, :min_patch_area_m2, :pixel_count, "
                    ":planimetric_area_m2, :surface_area_m2, :mean_susceptibility_score, :max_susceptibility_score, "
                    ":mean_slope_deg, :mean_elevation_m, :max_elevation_m, :centroid_lon, :centroid_lat, "
                    ":touches_tile_boundary, :geometry_valid, :geometry_sha256, CAST(:gj AS jsonb), FALSE, FALSE) "
                    "ON CONFLICT (candidate_id) DO NOTHING"
                ),
                {**c, "gj": json.dumps(c["geometry_geojson"])},
            )

        # 7. Susceptibility summaries
        for ss in summary["tile_scenario_summaries"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_susceptibility_summaries "
                    "(summary_id, scope_level, scope_id, scenario_id, method_version, evaluated_area_km2, "
                    "pra_candidate_area_km2, very_low_area_km2, low_area_km2, moderate_area_km2, "
                    "high_area_km2, very_high_area_km2, unassessed_area_km2, mean_research_score) "
                    "VALUES (:summary_id, :scope_level, :scope_id, :scenario_id, :method_version, :evaluated_area_km2, "
                    ":pra_candidate_area_km2, :very_low_area_km2, :low_area_km2, :moderate_area_km2, "
                    ":high_area_km2, :very_high_area_km2, :unassessed_area_km2, :mean_research_score) "
                    "ON CONFLICT (summary_id) DO NOTHING"
                ),
                ss,
            )

        # 8. 81-province summaries
        for pr in summary["province_summaries"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_province_summaries "
                    "(province_summary_id, scope_level, province_id, province_code, province_name, "
                    "administrative_group_label, target_area_km2, dem_covered_area_km2, valid_derivative_area_km2, "
                    "terrain_candidate_area_km2, worldcover_supported_area_km2, snow_context_supported_area_km2, "
                    "full_input_supported_area_km2, pra_candidate_area_km2, unassessed_area_km2, "
                    "pra_pct_of_province_total, pra_pct_of_valid_dem, pra_pct_of_full_support, method_version) "
                    "VALUES (:province_summary_id, :scope_level, :province_id, :province_code, :province_name, "
                    ":administrative_group_label, :target_area_km2, :dem_covered_area_km2, :valid_derivative_area_km2, "
                    ":terrain_candidate_area_km2, :worldcover_supported_area_km2, :snow_context_supported_area_km2, "
                    ":full_input_supported_area_km2, :pra_candidate_area_km2, :unassessed_area_km2, "
                    ":pra_pct_of_province_total, :pra_pct_of_valid_dem, :pra_pct_of_full_support, :method_version) "
                    "ON CONFLICT (province_summary_id) DO NOTHING"
                ),
                pr,
            )

        # 9. Sensitivity analysis
        for sa in summary["sensitivity_analysis"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_sensitivity_analysis "
                    "(sensitivity_id, dimension, variant_label, baseline_label, scope_id, "
                    "variant_candidate_area_km2, baseline_candidate_area_km2, area_delta_km2, "
                    "area_delta_pct, spatial_agreement_iou, method_version) "
                    "VALUES (:sensitivity_id, :dimension, :variant_label, :baseline_label, :scope_id, "
                    ":variant_candidate_area_km2, :baseline_candidate_area_km2, :area_delta_km2, "
                    ":area_delta_pct, :spatial_agreement_iou, :method_version) "
                    "ON CONFLICT (sensitivity_id) DO NOTHING"
                ),
                sa,
            )

        # 10. Scientific validation
        ev = summary["empirical_validation_readiness"]
        conn.execute(
            text(
                "INSERT INTO avalanche.avalanche_pra_scientific_validation "
                "(validation_id, validation_type, validation_status, verified_release_polygon_count, "
                "total_events_evaluated, roc_auc, accuracy, f1_score, settlement_coords_used_as_release, "
                "details_json, reason, method_version) "
                "VALUES ('av4_val_empirical_readiness', 'EMPIRICAL_RELEASE_POLYGON_READINESS', "
                ":validation_status, :verified_release_polygon_count, :total_events_evaluated, "
                ":roc_auc, :accuracy, :f1_score, FALSE, CAST(:dj AS jsonb), :reason, :mv) "
                "ON CONFLICT (validation_id) DO NOTHING"
            ),
            {**ev, "dj": json.dumps(ev), "mv": mv},
        )

        # 11. Artifacts
        for art in summary["artifacts"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_artifacts "
                    "(artifact_id, tile_id, artifact_type, scenario_id, source_revision, method_version, "
                    "grid_fingerprint, parent_hashes_json, output_sha256, output_bytes, native_support, "
                    "valid_coverage_fraction, scientific_limitations) "
                    "VALUES (:artifact_id, :tile_id, :artifact_type, :scenario_id, :source_revision, :method_version, "
                    ":grid_fingerprint, CAST(:ph AS jsonb), :output_sha256, :output_bytes, :native_support, "
                    ":valid_coverage_fraction, :scientific_limitations) "
                    "ON CONFLICT (artifact_id) DO NOTHING"
                ),
                {**art, "ph": json.dumps(art["parent_hashes"])},
            )

        # 12. Limitations
        lims = [
            ("av4_lim_01", "CALIBRATION", "HIGH", "Uncalibrated foreign research parameters", "Fuzzy PRA thresholds and weights are uncalibrated for Turkiye (RESEARCH_PARAMETER_SET_NOT_CALIBRATED)."),
            ("av4_lim_02", "EMPIRICAL_VALIDATION", "HIGH", "Zero verified release polygons", "RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE; settlement centroids are never used as release labels."),
            ("av4_lim_03", "COVERAGE", "HIGH", "Partial national DEM & WorldCover coverage", "19 DEM tiles (~17.8% of Turkiye) evaluated; remaining areas remain INSUFFICIENT_DATA_UNASSESSED."),
            ("av4_lim_04", "PHYSICS", "MEDIUM", "Static susceptibility != dynamic hazard or runout", "PRA candidates are static topographic/climatological zones, NOT active avalanche probability or runout simulation."),
        ]
        for lid, cat, sev, title, desc in lims:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_pra_limitations "
                    "(limitation_id, category, severity, title, description, method_version) "
                    "VALUES (:lid, :cat, :sev, :title, :desc, :mv) ON CONFLICT (limitation_id) DO NOTHING"
                ),
                {"lid": lid, "cat": cat, "sev": sev, "title": title, "desc": desc, "mv": mv},
            )

        counts = {
            "summary_sha256": actual_sha,
            "methods": len(summary["literature_registry"]),
            "parameter_sets": len(summary["parameter_sets"]),
            "scenarios": len(summary["scenarios"]),
            "terrain_features": len(summary["terrain_features"]),
            "tile_coverage": len(summary["tile_coverage"]),
            "release_candidates": len(summary["release_candidates"]),
            "susceptibility_summaries": len(summary["tile_scenario_summaries"]),
            "province_summaries": len(summary["province_summaries"]),
            "sensitivity_analysis": len(summary["sensitivity_analysis"]),
            "artifacts": len(summary["artifacts"]),
            "limitations": len(lims),
        }
    engine.dispose()
    return counts


if __name__ == "__main__":
    db_url = os.environ["AFET360_ISOLATED_ADMIN_DATABASE_URL"]
    summary_file = REPO_ROOT / ".local/research/avalanche/av4/av4_pra_susceptibility_summary.json"
    print(json.dumps(import_av4_into_isolated_db(db_url, summary_file), indent=2))
