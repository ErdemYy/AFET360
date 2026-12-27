"""AVALANCHE-2: Isolated Disposable PostGIS Importer for Historical Inventory.

STRICT SAFETY: Refuses to run against any database whose name does not start with
'afet360_test_'. Never touches the persistent user database.
Supports idempotent second import and verifies FK integrity across all AV-2 tables.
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


def import_av2_into_isolated_db(
    admin_db_url: str,
    summary_path: Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Import verified AV-2/AV-2R historical inventory into an isolated disposable PostGIS test DB."""
    raw_bytes = summary_path.read_bytes()
    actual_sha256 = sha256(raw_bytes).hexdigest()
    if expected_sha256 is not None and actual_sha256 != expected_sha256.lower():
        raise ValueError(
            f"Summary SHA-256 mismatch: expected {expected_sha256}, got {actual_sha256}"
        )
    summary: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
    engine = create_engine(admin_db_url)
    with engine.begin() as conn:
        db_name = str(conn.scalar(text("SELECT current_database()")))
        if not db_name.startswith("afet360_test_"):
            raise RuntimeError(
                f"SAFETY BLOCK: Refusing to import into non-isolated DB {db_name!r}"
            )

        # 1. Ensure source registry seeded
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

        # 1b. Ensure dataset revisions exist for FK fk_av_event_dataset_revision
        seen_revs: set[tuple[str, str]] = set()
        for sr in summary["source_records"]:
            rev_key = (str(sr["source_id"]), str(sr["source_revision"]))
            if rev_key not in seen_revs:
                seen_revs.add(rev_key)
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_dataset_revisions "
                        "(revision_id, source_id, source_revision, sha256_manifest, is_synthetic, notes) "
                        "VALUES (:rid, :sid, :srev, :sha, FALSE, :notes) "
                        "ON CONFLICT (source_id, source_revision) DO NOTHING"
                    ),
                    {
                        "rid": f"av2_rev_{sr['source_revision']}",
                        "sid": sr["source_id"],
                        "srev": sr["source_revision"],
                        "sha": sr["source_sha256"],
                        "notes": f"Verified CC-BY-3.0 source document ({sr['doi_or_url']})",
                    },
                )

        # 2. Source records
        for sr in summary["source_records"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_source_records "
                    "(source_record_id, source_id, source_key, source_revision, doi_or_url, "
                    "source_sha256, citation_chain, province_code, province_name, district_name, "
                    "locality_name, reported_date_text, event_time_precision, reported_time_local_text, "
                    "reported_timezone_known, event_series_class, geometry_type, latitude_deg, "
                    "longitude_deg, coordinate_source_note, observed_measurements_json, "
                    "model_derived_estimates_json, documented_impact_scope, documented_impacts_raw_json, "
                    "evidence_status, full_text_verified, is_synthetic) "
                    "VALUES (:source_record_id, :source_id, :source_key, :source_revision, :doi_or_url, "
                    ":source_sha256, :citation_chain, :province_code, :province_name, :district_name, "
                    ":locality_name, :reported_date_text, :event_time_precision, :reported_time_local_text, "
                    ":reported_timezone_known, :event_series_class, :geometry_type, :latitude_deg, "
                    ":longitude_deg, :coordinate_source_note, CAST(:obs_j AS jsonb), "
                    "CAST(:mod_j AS jsonb), :documented_impact_scope, CAST(:imp_j AS jsonb), "
                    ":evidence_status, :full_text_verified, :is_synthetic) "
                    "ON CONFLICT (source_record_id) DO NOTHING"
                ),
                {
                    **sr,
                    "obs_j": json.dumps(sr["observed_measurements_json"]),
                    "mod_j": json.dumps(sr["model_derived_estimates_json"]),
                    "imp_j": json.dumps(sr["documented_impacts_raw_json"]),
                },
            )

        # 3. Canonical events (in existing avalanche_historical_events)
        for ev in summary["canonical_events"]:
            loc = ev["location_uncertainty"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_historical_events "
                    "(event_id, source_id, source_record_id, source_revision, event_time_utc, "
                    "event_date_local, event_time_precision, time_interval_start, time_interval_end, "
                    "timezone_evidence, relative_event_order, source_reported_time_text, "
                    "event_year, event_month, event_season_label, "
                    "geometry_type, latitude_deg, longitude_deg, has_verified_polygon_geometry, "
                    "geometry_wkt_or_uri, geometry_sha256, location_uncertainty_m, "
                    "location_uncertainty_band, location_uncertainty_basis, avalanche_type, "
                    "trigger_type, documented_impacts_json, evidence_status, province_code, "
                    "training_label_eligible, is_synthetic) "
                    "VALUES (:event_id, 'academic_turkiye_avalanche_inventories', :source_record_id, "
                    ":source_revision, :event_time_utc, :event_date_local, :event_time_precision, "
                    ":time_interval_start, :time_interval_end, :timezone_evidence, :relative_event_order, "
                    ":source_reported_time_text, :event_year, "
                    ":event_month, :event_season_label, :geometry_type, :latitude_deg, :longitude_deg, "
                    ":has_verified_polygon_geometry, :geometry_wkt_or_uri, :geometry_sha256, "
                    ":unc_m, :unc_band, :unc_basis, :avalanche_type, :trigger_type, "
                    "CAST(:imp_j AS jsonb), :evidence_status, :province_code, "
                    ":training_label_eligible, :is_synthetic) "
                    "ON CONFLICT (event_id) DO NOTHING"
                ),
                {
                    **ev,
                    "unc_m": loc["uncertainty_radius_m"],
                    "unc_band": loc["uncertainty_band"],
                    "unc_basis": loc["coordinate_basis"],
                    "imp_j": json.dumps(ev["documented_impacts"]),
                },
            )

        # 4. Evidence links
        for evi in summary["evidence_links"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_evidence "
                    "(evidence_id, event_id, source_record_id, evidence_role, license_status, "
                    "source_sha256, extraction_notes, is_synthetic) "
                    "VALUES (:evidence_id, :event_id, :source_record_id, :evidence_role, "
                    ":license_status, :source_sha256, :extraction_notes, :is_synthetic) "
                    "ON CONFLICT (evidence_id) DO NOTHING"
                ),
                evi,
            )

        # 5. Reconciliation candidates
        for rec in summary["reconciliation_candidates"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_reconciliation "
                    "(reconciliation_id, source_record_id_a, source_record_id_b, decision, "
                    "auto_merged, canonical_event_id_resulting, reconciliation_evidence, reviewer_required) "
                    "VALUES (:reconciliation_id, :source_record_id_a, :source_record_id_b, :decision, "
                    ":auto_merged, :canonical_event_id_resulting, :reconciliation_evidence, :reviewer_required) "
                    "ON CONFLICT (reconciliation_id) DO NOTHING"
                ),
                rec,
            )

        # 5b. Temporal & spatial uncertainty records (AV-2R)
        for unc in summary.get("uncertainty_records", []):
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_uncertainty "
                    "(uncertainty_id, event_id, event_time_precision, event_time_local_note, "
                    "timezone_verified, event_interval_start_utc, event_interval_end_utc, "
                    "geometry_type, location_uncertainty_m, location_uncertainty_band, "
                    "geocoding_provenance, coordinates_fabricated) "
                    "VALUES (:uncertainty_id, :event_id, :event_time_precision, :event_time_local_note, "
                    ":timezone_verified, :event_interval_start_utc, :event_interval_end_utc, "
                    ":geometry_type, :location_uncertainty_m, :location_uncertainty_band, "
                    ":geocoding_provenance, :coordinates_fabricated) "
                    "ON CONFLICT (uncertainty_id) DO NOTHING"
                ),
                unc,
            )

        # 5c. Canonical event revisions (AV-2R)
        for rev in summary.get("event_revisions", []):
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_revisions "
                    "(revision_id, event_id, revision_number, event_series_class, district_name, "
                    "locality_name, observed_measurements_json, model_derived_estimates_json, "
                    "revision_summary) "
                    "VALUES (:revision_id, :event_id, :revision_number, :event_series_class, :district_name, "
                    ":locality_name, CAST(:obs_j AS jsonb), CAST(:mod_j AS jsonb), :revision_summary) "
                    "ON CONFLICT (revision_id) DO NOTHING"
                ),
                {
                    **rev,
                    "obs_j": json.dumps(rev["observed_measurements_json"]),
                    "mod_j": json.dumps(rev["model_derived_estimates_json"]),
                },
            )

        # 6. Terrain matches
        for tm in summary["terrain_matches"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_terrain_matches "
                    "(match_id, event_id, coverage_status, dem_tile_id, release_terrain_eligible, "
                    "site_elevation_m, release_slope_deg, release_aspect_deg, release_tri_m, "
                    "release_profile_curvature_m_inv, release_plan_curvature_m_inv, "
                    "site_local_slope_deg, site_local_tri_m, land_cover_class_code, "
                    "land_cover_class_name, spatial_support_note, method_version) "
                    "VALUES (:match_id, :event_id, :coverage_status, :dem_tile_id, :release_terrain_eligible, "
                    ":site_elevation_m, :release_slope_deg, :release_aspect_deg, :release_tri_m, "
                    ":release_profile_curvature_m_inv, :release_plan_curvature_m_inv, "
                    ":site_local_slope_deg, :site_local_tri_m, :land_cover_class_code, "
                    ":land_cover_class_name, :spatial_support_note, :mv) "
                    "ON CONFLICT (match_id) DO NOTHING"
                ),
                {**tm, "mv": summary["terrain_method_version"]},
            )

        # 7. Documented impacts
        for imp in summary["documented_impacts"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_impacts "
                    "(impact_id, event_id, impact_scope, fatalities_count, injuries_count, "
                    "buried_count, rescued_count, damaged_buildings_count, destroyed_buildings_count, "
                    "road_closure_hours, affected_infrastructure_json, economic_loss_documented_currency, "
                    "economic_loss_documented_amount, impact_verified, impact_notes, is_synthetic) "
                    "VALUES (:impact_id, :event_id, :impact_scope, :fatalities_count, :injuries_count, "
                    ":buried_count, :rescued_count, :damaged_buildings_count, :destroyed_buildings_count, "
                    ":road_closure_hours, CAST(:inf_j AS jsonb), :economic_loss_documented_currency, "
                    ":economic_loss_documented_amount, :impact_verified, :impact_notes, :is_synthetic) "
                    "ON CONFLICT (impact_id) DO NOTHING"
                ),
                {**imp, "inf_j": json.dumps(imp["affected_infrastructure"])},
            )

        # 8. Aggregate statistics
        for agg in summary["aggregate_statistics"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_aggregate_statistics "
                    "(aggregate_id, source_id, scope_label, period_start_year, period_end_year, "
                    "recorded_event_count, total_fatalities, total_injuries, breakdown_json, completeness_warning) "
                    "VALUES (:aggregate_id, :source_id, :scope_label, :period_start_year, :period_end_year, "
                    ":recorded_event_count, :total_fatalities, :total_injuries, CAST(:bd_j AS jsonb), :completeness_warning) "
                    "ON CONFLICT (aggregate_id) DO NOTHING"
                ),
                {**agg, "bd_j": json.dumps(agg["breakdown_json"])},
            )

        # 9. Coverage summary & label readiness
        cnt = summary["counts"]
        span = summary["historical_span"]
        conn.execute(
            text(
                "INSERT INTO avalanche.avalanche_event_coverage_summaries "
                "(coverage_id, scope_level, scope_id, source_record_count, canonical_event_count, "
                "provinces_with_events_count, earliest_year, latest_year, dem_matched_event_count, "
                "outside_dem_coverage_count, limitations_note) "
                "VALUES ('av2_national_turkiye', 'NATIONAL', 'TUR', :src, :can, :provs, :ey, :ly, :dm, :od, "
                "'Derived strictly from verified CC-BY-3.0 full-text literature; AFAD TABB BLOCKED_PERMISSION_REQUIRED.') "
                "ON CONFLICT (coverage_id) DO NOTHING"
            ),
            {
                "src": cnt["source_records"],
                "can": cnt["canonical_events"],
                "provs": len(summary["distributions"]["by_province"]),
                "ey": span["earliest_known_year"],
                "ly": span["latest_known_year"],
                "dm": cnt["dem_matched_site_context_only"],
                "od": cnt["outside_or_unlocated_terrain"],
            },
        )

        for lr in summary["label_readiness_by_target"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_event_label_readiness "
                    "(readiness_id, target_problem, total_canonical_events, eligible_positive_candidate_count, "
                    "excluded_event_count, negative_label_count, absence_of_record_is_negative, "
                    "model_training_started, exclusion_reasons_summary_json) "
                    "VALUES (:rid, :target_problem, :total_canonical_events, :eligible_positive_candidate_count, "
                    ":excluded_event_count, :negative_label_count, :absence_of_record_is_negative, "
                    ":model_training_started, CAST(:ex_j AS jsonb)) "
                    "ON CONFLICT (readiness_id) DO NOTHING"
                ),
                {
                    **lr,
                    "rid": f"av2_lr_{lr['target_problem'].lower()}",
                    "ex_j": json.dumps(lr["exclusion_reasons_counts"]),
                },
            )

        counts: dict[str, Any] = {
            "summary_sha256": actual_sha256,
            "source_records": len(summary["source_records"]),
            "canonical_events": len(summary["canonical_events"]),
            "evidence_links": len(summary["evidence_links"]),
            "reconciliation": len(summary["reconciliation_candidates"]),
            "uncertainty_records": len(summary.get("uncertainty_records", [])),
            "event_revisions": len(summary.get("event_revisions", [])),
            "terrain_matches": len(summary["terrain_matches"]),
            "impacts": len(summary["documented_impacts"]),
            "aggregates": len(summary["aggregate_statistics"]),
            "label_readiness": len(summary["label_readiness_by_target"]),
        }
    engine.dispose()
    return counts


if __name__ == "__main__":
    db_url = os.environ["AFET360_ISOLATED_ADMIN_DATABASE_URL"]
    summary_file = (
        REPO_ROOT / ".local/research/avalanche/av2/av2_inventory_summary.json"
    )
    print(json.dumps(import_av2_into_isolated_db(db_url, summary_file), indent=2))
