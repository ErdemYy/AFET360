"""AVALANCHE-5: Isolated Disposable PostGIS Importer for Dynamic Meteorological Triggers.

STRICT SAFETY: Refuses to run against any database whose name does not start with
'afet360_test_'. Never touches the persistent user database.
Supports SHA-256 verification and idempotent second import across all 12 AV-5 tables.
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


def import_av5_into_isolated_db(
    admin_db_url: str,
    av5_summary_path: Path,
    *,
    expected_sha256: str | None = None,
    crosswalk_artifact_path: Path | None = None,
    expected_crosswalk_sha256: str | None = None,
) -> dict[str, Any]:
    raw = av5_summary_path.read_bytes()
    actual_sha = sha256(raw).hexdigest()
    if expected_sha256 is not None and actual_sha != expected_sha256.lower():
        raise ValueError(f"AV-5 summary SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")
    summary: dict[str, Any] = json.loads(raw.decode("utf-8"))
    mv = summary["method_version"]

    full_crosswalk_rows: list[dict[str, Any]] | None = None
    if crosswalk_artifact_path is not None:
        cw_raw = crosswalk_artifact_path.read_bytes()
        cw_sha = sha256(cw_raw).hexdigest()
        if expected_crosswalk_sha256 is not None and cw_sha != expected_crosswalk_sha256.lower():
            raise ValueError(
                f"AV-5R crosswalk SHA-256 mismatch: expected {expected_crosswalk_sha256}, got {cw_sha}"
            )
        full_crosswalk_rows = json.loads(cw_raw.decode("utf-8")).get("rows", [])

    engine = create_engine(admin_db_url)
    with engine.begin() as conn:
        db_name = str(conn.scalar(text("SELECT current_database()")))
        if not db_name.startswith("afet360_test_"):
            raise RuntimeError(f"SAFETY BLOCK: Refusing to import into non-isolated DB {db_name!r}")

        # 1. Source revisions
        for sr in summary["cds_source_revisions"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_source_revisions "
                    "(source_revision_id, source_id, source_class, dataset_name, doi, provider_request_id, "
                    "acquisition_status, downloaded_bytes, artifact_sha256, grid_fingerprint, "
                    "temporal_start_utc, temporal_end_utc, retrieved_at_utc, method_version, scientific_limitations) "
                    "VALUES (:source_revision_id, :source_id, :source_class, :dataset_name, :doi, :provider_request_id, "
                    ":acquisition_status, :downloaded_bytes, :artifact_sha256, :grid_fingerprint, "
                    ":temporal_start_utc, :temporal_end_utc, :retrieved_at_utc, :method_version, :scientific_limitations) "
                    "ON CONFLICT (source_revision_id) DO NOTHING"
                ),
                sr,
            )

        # 2..9 Per processed episode (deterministic pilot-scoped IDs; zero multi-pilot collisions!)
        for ep in summary["processed_episodes"]:
            rk = ep["request_key"]
            pid = ep["pilot_id"]
            eid = ep["episode_id"]
            det_ids = ep.get("deterministic_record_ids") or {}

            for obs in ep["sample_hourly_records"]:
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_trigger_hourly_observations "
                        "(observation_id, pilot_id, episode_id, source_revision_id, valid_time_utc, grid_cell_id, "
                        "t2m_c, d2m_c, u10_ms, v10_ms, tp_hourly_mm, sf_we_hourly_mm, swe_mm, snow_depth_cm, "
                        "snow_density_kg_m3, smlt_hourly_mm, snow_cover_pct, surface_pressure_pa, "
                        "deaccumulation_status, is_downscaling_model, native_resolution_preserved) "
                        "VALUES (:observation_id, :pilot_id, :episode_id, :source_revision_id, :valid_time_utc, :grid_cell_id, "
                        ":t2m_c, :d2m_c, :u10_ms, :v10_ms, :tp_hourly_mm, :sf_we_hourly_mm, :swe_mm, :snow_depth_cm, "
                        ":snow_density_kg_m3, :smlt_hourly_mm, :snow_cover_pct, :surface_pressure_pa, "
                        ":deaccumulation_status, FALSE, TRUE) "
                        "ON CONFLICT (observation_id) DO NOTHING"
                    ),
                    obs,
                )

            sf = ep["snowfall_we_summary"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_snowfall_windows "
                    "(window_record_id, pilot_id, episode_id, source_revision_id, window_end_utc, "
                    "sf_we_6h_mm, sf_we_12h_mm, sf_we_24h_mm, sf_we_48h_mm, sf_we_72h_mm, "
                    "hn_24h_cm, hn_readiness_status, fixed_slr_used, completeness_status, method_version) "
                    "VALUES (:wid, :pid, :eid, :rk, :tend, :s6, :s12, :s24, :s48, :s72, NULL, :hnr, FALSE, 'VALID_COMPLETE_WINDOW', :mv) "
                    "ON CONFLICT (window_record_id) DO NOTHING"
                ),
                {
                    "wid": det_ids.get("window_record_id", f"av5r_sf_{rk}_{pid}"),
                    "pid": pid,
                    "eid": eid,
                    "rk": rk,
                    "tend": ep["temporal_qa"]["end_utc"],
                    "s6": sf["SF_WE_6H"]["max_mm_we"],
                    "s12": sf["SF_WE_12H"]["max_mm_we"],
                    "s24": sf["SF_WE_24H"]["max_mm_we"],
                    "s48": sf["SF_WE_48H"]["max_mm_we"],
                    "s72": sf["SF_WE_72H"]["max_mm_we"],
                    "hnr": ep["hn_measurement_readiness"],
                    "mv": mv,
                },
            )

            tf = ep["warming_and_freeze_thaw_summary"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_temperature_transitions "
                    "(transition_id, pilot_id, episode_id, source_revision_id, t2m_min_c, t2m_max_c, "
                    "max_dt_6h_c, max_dt_12h_c, max_dt_24h_c, rapid_warming_24h_hours, zero_c_crossing_count, "
                    "freeze_thaw_transition_count, positive_degree_hours_c_h, negative_degree_hours_c_h, "
                    "max_warm_spell_hours, max_sustained_subzero_hours, t2m_is_not_snow_surface_temp, method_version) "
                    "VALUES (:tid, :pid, :eid, :rk, :t2m_min_c, :t2m_max_c, :max_dt_6h_c, :max_dt_12h_c, :max_dt_24h_c, "
                    ":rapid_warming_24h_hours, :zero_c_crossing_count, :freeze_thaw_transition_count, "
                    ":positive_degree_hours_c_h, :negative_degree_hours_c_h, :max_warm_spell_hours, "
                    ":max_sustained_subzero_hours, TRUE, :mv) "
                    "ON CONFLICT (transition_id) DO NOTHING"
                ),
                {**tf, "tid": det_ids.get("transition_id", f"av5r_tt_{rk}_{pid}"), "pid": pid, "eid": eid, "rk": rk, "mv": mv},
            )

            wd = ep["wind_summary"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_wind_observations "
                    "(wind_summary_id, pilot_id, episode_id, source_revision_id, valid_hour_count, calm_hour_count, "
                    "mean_wind_speed_ms, max_hourly_wind_speed_ms, hours_ge_high_wind_threshold, "
                    "max_sustained_high_wind_hours, circular_mean_wind_from_deg, circular_direction_variability, "
                    "grid_wind_is_not_local_slope_wind, method_version) "
                    "VALUES (:wid, :pid, :eid, :rk, :valid_hour_count, :calm_hour_count, :mean_wind_speed_ms, "
                    ":max_hourly_wind_speed_ms, :hours_ge_high_wind_threshold, :max_sustained_high_wind_hours, "
                    ":circular_mean_wind_from_deg, :circular_direction_variability, TRUE, :mv) "
                    "ON CONFLICT (wind_summary_id) DO NOTHING"
                ),
                {**wd, "wid": det_ids.get("wind_summary_id", f"av5r_wd_{rk}_{pid}"), "pid": pid, "eid": eid, "rk": rk, "mv": mv},
            )

            ws = ep["wind_snow_transport"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_wind_snow_indicators "
                    "(wind_snow_id, pilot_id, episode_id, source_revision_id, indicator_status, indicator_score_0_1, "
                    "matched_sx_azimuth_key, azimuth_mismatch_deg, sx_mean_deg, actual_wind_loading_status, "
                    "actual_wind_loading_validated, method_version) "
                    "VALUES (:wsid, :pid, :eid, :rk, :st, :sc, :az, :diff, :sx, 'ACTUAL_WIND_LOADING_NOT_VALIDATED', FALSE, :mv) "
                    "ON CONFLICT (wind_snow_id) DO NOTHING"
                ),
                {
                    "wsid": det_ids.get("wind_snow_id", f"av5r_ws_{rk}_{pid}"),
                    "pid": pid,
                    "eid": eid,
                    "rk": rk,
                    "st": ws["status"],
                    "sc": ws["indicator_score_0_1"],
                    "az": ws.get("matched_sx_azimuth_key"),
                    "diff": ws.get("azimuth_mismatch_deg"),
                    "sx": ws.get("sx_mean_deg"),
                    "mv": mv,
                },
            )

            ros = ep["rain_on_snow_summary"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_rain_on_snow_episodes "
                    "(ros_id, pilot_id, episode_id, source_revision_id, ros_status, ros_episode_hours, "
                    "max_hourly_rain_proxy_mm, total_rain_proxy_mm, pre_interval_swe_mm, "
                    "physical_inconsistency_count, ros_is_not_avalanche_proof, method_version) "
                    "VALUES (:rid, :pid, :eid, :rk, :ros_status, :ros_episode_hours, :max_hourly_rain_proxy_mm, "
                    ":total_rain_proxy_mm, :pre_interval_swe_mm, :physical_inconsistency_count, TRUE, :mv) "
                    "ON CONFLICT (ros_id) DO NOTHING"
                ),
                {**ros, "rid": det_ids.get("ros_id", f"av5r_ros_{rk}_{pid}"), "pid": pid, "eid": eid, "rk": rk, "mv": mv},
            )

            cmp = ep["compound_dynamic_indicators"]
            cs = cmp["components"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_dynamic_indicators "
                    "(indicator_id, pilot_id, episode_id, source_revision_id, new_snow_loading_score, "
                    "wind_snow_transport_score, rapid_warming_score, freeze_thaw_score, rain_on_snow_score, "
                    "snowmelt_score, compound_status, compound_research_score_0_1, missing_components_json, "
                    "silent_weight_redistribution, calibration_status, is_event_probability, method_version) "
                    "VALUES (:iid, :pid, :eid, :rk, :c1, :c2, :c3, :c4, :c5, :c6, :cst, :csc, CAST(:mc AS jsonb), "
                    "FALSE, 'RESEARCH_PARAMETER_SET_NOT_CALIBRATED', FALSE, :mv) "
                    "ON CONFLICT (indicator_id) DO NOTHING"
                ),
                {
                    "iid": det_ids.get("indicator_id", f"av5r_ind_{rk}_{pid}"),
                    "pid": pid,
                    "eid": eid,
                    "rk": rk,
                    "c1": cs.get("NEW_SNOW_LOADING_CONTEXT"),
                    "c2": cs.get("WIND_SNOW_TRANSPORT_ENVIRONMENT"),
                    "c3": cs.get("RAPID_WARMING_CONTEXT"),
                    "c4": cs.get("FREEZE_THAW_CONTEXT"),
                    "c5": cs.get("RAIN_ON_SNOW_CONTEXT"),
                    "c6": cs.get("SNOWMELT_CONTEXT"),
                    "cst": cmp["compound_status"],
                    "csc": cmp["compound_research_score_0_1"],
                    "mc": json.dumps(cmp["missing_components"]),
                    "mv": mv,
                },
            )

            asof = ep["strict_as_of_envelope"]
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_temporal_provenance "
                    "(provenance_id, source_id, source_class, observation_time_utc, valid_start_utc, "
                    "valid_end_utc, publication_time_utc, revision_available_time_utc, retrieval_time_utc, "
                    "information_cutoff_utc, data_vintage_id, temporal_leakage_detected, "
                    "strict_as_of_eligible, eligibility_reason) "
                    "VALUES (:prid, :source_id, :source_class, :observation_time_utc, :valid_start_utc, "
                    ":valid_end_utc, :publication_time_utc, :revision_available_time_utc, :retrieval_time_utc, "
                    ":information_cutoff_utc, :data_vintage_id, :temporal_leakage_detected, "
                    ":strict_as_of_eligible, :eligibility_reason) "
                    "ON CONFLICT (provenance_id) DO NOTHING"
                ),
                {**asof, "prid": det_ids.get("provenance_id", f"av5r_prov_{rk}_{pid}")},
            )

        # Full crosswalk import (from full artifact when provided, else fallback to embedded rows)
        cw_rows_to_import = (
            full_crosswalk_rows
            if full_crosswalk_rows is not None
            else [cw for ep in summary["processed_episodes"] for cw in ep.get("pra_weather_crosswalk_sample", [])]
        )
        for cw in cw_rows_to_import:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_pra_weather_crosswalk "
                    "(crosswalk_id, pra_candidate_id, pilot_id, meteo_grid_id, intersecting_area_m2, "
                    "native_meteo_resolution_deg, source_timestamp_utc, static_pra_revision, "
                    "dynamic_trigger_revision, is_downscaling_model, native_resolution_preserved) "
                    "VALUES (:crosswalk_id, :pra_candidate_id, :pilot_id, :meteo_grid_id, :intersecting_area_m2, "
                    ":native_meteo_resolution_deg, :source_timestamp_utc, :static_pra_revision, "
                    ":dynamic_trigger_revision, FALSE, TRUE) "
                    "ON CONFLICT (crosswalk_id) DO NOTHING"
                ),
                cw,
            )

        # 10. Historical matches
        for hm in summary["historical_event_matching"]["matches"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_historical_matches "
                    "(match_id, canonical_event_id, event_name, province_code, geometry_type, temporal_precision, "
                    "event_time_start_utc, matched_episode_id, pre_event_only_enforced, post_event_leakage_used, "
                    "validation_support_status, strict_as_of_eligible, negative_label_count, reason) "
                    "VALUES (:match_id, :canonical_event_id, :event_name, :province_code, :geometry_type, :temporal_precision, "
                    ":event_time_start_utc, :matched_episode_id, TRUE, FALSE, :validation_support_status, FALSE, 0, :reason) "
                    "ON CONFLICT (match_id) DO NOTHING"
                ),
                hm,
            )

        # 12. 81-province data quality
        for dq in summary["province_sufficiency_81"]:
            conn.execute(
                text(
                    "INSERT INTO avalanche.avalanche_trigger_data_quality "
                    "(quality_id, scope_level, scope_id, province_code, province_name, dem_coverage_pct, "
                    "pra_coverage_pct, monthly_snow_context_available, hourly_t2m_available, hourly_sf_we_available, "
                    "hourly_wind_available, rain_on_snow_support_available, direct_high_elevation_obs_available, "
                    "snowpack_stratigraphy_available, dynamic_trigger_eligibility, method_version) "
                    "VALUES (:quality_id, :scope_level, :scope_id, :province_code, :province_name, :dem_coverage_pct, "
                    ":pra_coverage_pct, :monthly_snow_context_available, :hourly_t2m_available, :hourly_sf_we_available, "
                    ":hourly_wind_available, :rain_on_snow_support_available, :direct_high_elevation_obs_available, "
                    ":snowpack_stratigraphy_available, :dynamic_trigger_eligibility, :method_version) "
                    "ON CONFLICT (quality_id) DO NOTHING"
                ),
                dq,
            )

    return {"database": db_name, "summary_sha256": actual_sha, "status": "IMPORTED_IDEMPOTENT"}


if __name__ == "__main__":
    url = os.environ["AFET360_TEST_ADMIN_DB_URL"]
    path = Path(sys.argv[1])
    print(json.dumps(import_av5_into_isolated_db(url, path), indent=2))
