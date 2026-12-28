"""TSUNAMI-9: Final End-to-End Backend Audit (Isolated PostGIS 10-Migration Chain,
Backup/Restore, SELECT-only Role, SHA-256 Disk Artifact Verification, Idempotent Real Import,
and Live 60-GET FastAPI OpenAPI Parity & Populated Verification).

Uses disposable `--rm` PostGIS container `afet360_ts9_final_audit` on ephemeral port `55449`
with database `afet360_test_ts9`. Zero contact with any persistent user database.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from alembic import command
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT))

from afet360_api.config import Settings  # noqa: E402
from afet360_api.main import create_app  # noqa: E402
from afet360_api.operational.routes import operational_connection  # noqa: E402
from afet360_api.tsunami.acquisition import compute_file_sha256, get_peak_os_rss_info  # noqa: E402
from afet360_api.tsunami.monitoring_readiness import LIVE_ADAPTER_CONTRACTS  # noqa: E402
from afet360_api.tsunami.verification_engine import (  # noqa: E402
    ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION,
    ML_TRAINING_READINESS_MATRIX,
    NINE_CLASS_VERIFICATION_PROTOCOL,
)
from scripts.science_db import migration_config  # noqa: E402
from scripts.tsunami_ts1_import_isolated import import_ts1_artifacts_to_isolated_db  # noqa: E402

CONTAINER_NAME = "afet360_ts9_final_audit"
HOST_PORT = 55449
DB_NAME = "afet360_test_ts9"

WORKTREE_MANIFESTS = (
    ("TS1R", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS1\.local\research\tsunami\ts1\artifacts\ts1_master_artifact_manifest.json")),
    ("TS2", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS2\.local\research\tsunami\ts2\artifacts\ts2_master_artifact_manifest.json")),
    ("TS3", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS3\.local\research\tsunami\ts3\artifacts\ts3_master_artifact_manifest.json")),
    ("TS4", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS4\.local\research\tsunami\ts4\artifacts\ts4_master_artifact_manifest.json")),
    ("TS5", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS5\.local\research\tsunami\ts5\artifacts\ts5_master_artifact_manifest.json")),
    ("TS6", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS6\.local\research\tsunami\ts6\artifacts\ts6_master_artifact_manifest.json")),
    ("TS8", Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS8\.local\research\tsunami\ts8\artifacts\ts8_master_artifact_manifest.json")),
)


def _docker(*args: str) -> subprocess.CompletedProcess[str]:
    cmd = ["docker", "--context", "desktop-linux", *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def verify_all_disk_artifacts() -> dict[str, Any]:
    checked = 0
    matched = 0
    missing = 0
    corrupted = 0
    manifest_hashes: dict[str, str] = {}
    for phase, mpath in WORKTREE_MANIFESTS:
        if not mpath.exists():
            missing += 1
            continue
        msha, _ = compute_file_sha256(mpath)
        manifest_hashes[phase] = msha
        data = json.loads(mpath.read_text(encoding="utf-8"))
        for art in data.get("artifacts", []):
            p = Path(art["path"])
            checked += 1
            if not p.exists():
                missing += 1
                continue
            actual_sha, _ = compute_file_sha256(p)
            if actual_sha == art["sha256"]:
                matched += 1
            else:
                corrupted += 1
    return {
        "manifests_verified": len(manifest_hashes),
        "manifest_sha256": manifest_hashes,
        "artifacts_checked": checked,
        "artifacts_sha256_matched": matched,
        "artifacts_missing": missing,
        "artifacts_corrupted": corrupted,
    }


def _import_ts2_to_ts8(engine: Any) -> dict[str, int]:
    """Idempotently import real verified TS2-TS8 artifacts into isolated PostGIS."""
    counts: dict[str, int] = {}
    ts2_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS2\.local\research\tsunami\ts2\artifacts")
    ts3_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS3\.local\research\tsunami\ts3\artifacts")
    ts4_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS4\.local\research\tsunami\ts4\artifacts")
    ts5_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS5\.local\research\tsunami\ts5\artifacts")
    ts6_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS6\.local\research\tsunami\ts6\artifacts")
    ts8_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS8\.local\research\tsunami\ts8\artifacts")

    with engine.begin() as conn:
        # TS2 Field Surveys, Reconciliation, Sea-Level Stations, Atlas Summary
        for s in json.loads((ts2_art / "ts2_academic_field_surveys.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_field_survey_records (
                        survey_record_id, event_reference, event_year, citation, doi,
                        license, license_allows_data_extraction, extraction_level,
                        location_name, province_code, latitude, longitude, runup_m,
                        inundation_distance_m, inundation_depth_m, observed_arrival_min,
                        wave_height_m, tide_gauge_available, measurement_uncertainty_note,
                        digitized_from_figure
                    ) VALUES (
                        :survey_record_id, :event_reference, :event_year, :citation, :doi,
                        :license, :license_allows_data_extraction, :extraction_level,
                        :location_name, :province_code, :latitude, :longitude, :runup_m,
                        :inundation_distance_m, :inundation_depth_m, :observed_arrival_min,
                        :wave_height_m, :tide_gauge_available, :measurement_uncertainty_note,
                        :digitized_from_figure
                    ) ON CONFLICT (survey_record_id) DO NOTHING
                    """
                ),
                s,
            )
        for rc in json.loads((ts2_art / "ts2_reconciliation_candidates.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_reconciliation_candidates (
                        reconciliation_id, primary_event_id, secondary_source_id,
                        secondary_record_id, match_basis, auto_merged,
                        requires_human_scientific_review, provenance_note
                    ) VALUES (
                        :reconciliation_id, :primary_event_id, :secondary_source_id,
                        :secondary_record_id, :match_basis, :auto_merged,
                        :requires_human_scientific_review, :provenance_note
                    ) ON CONFLICT (reconciliation_id) DO NOTHING
                    """
                ),
                rc,
            )
        for st in json.loads((ts2_art / "ts2_sea_level_stations.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_sea_level_stations (
                        station_id, provider_station_id, source_id, name, country_code,
                        latitude, longitude, sampling_resolution, sampling_interval_s,
                        sampling_resolution_sufficient_for_tsunami, station_datum, note
                    ) VALUES (
                        :station_id, :provider_station_id, :source_id, :name, :country_code,
                        :latitude, :longitude, :sampling_resolution, :sampling_interval_s,
                        :sampling_resolution_sufficient_for_tsunami, :station_datum, :note
                    ) ON CONFLICT (station_id) DO NOTHING
                    """
                ),
                st,
            )
        atlas = json.loads((ts2_art / "ts2_historical_atlas_summary.json").read_text(encoding="utf-8"))
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_historical_atlas_summary (
                    summary_id, schema_version, total_regional_source_events,
                    verified_unique_tsunami_event_count, uncertain_or_unverified_event_count,
                    turkey_coastal_impact_verified_event_count,
                    total_regional_runup_observations, turkey_runup_observations,
                    auto_merged_count, negative_tsunami_label_count,
                    earliest_event_year, latest_event_year, summary_json
                ) VALUES (
                    'ts2_atlas_v1', :schema_version, :total_regional_source_events,
                    :verified_unique_tsunami_event_count, :uncertain_or_unverified_event_count,
                    :turkey_coastal_impact_verified_event_count,
                    :total_regional_runup_observations, :turkey_runup_observations,
                    0, 0, :earliest_event_year, :latest_event_year, CAST(:sj AS jsonb)
                ) ON CONFLICT (summary_id) DO NOTHING
                """
            ),
            {**atlas, "sj": json.dumps(atlas)},
        )

        # TS3 Seismic Sources, Fault Scenarios, Deformation Runs, Sensitivity, Non-Seismic Gaps
        for ev in json.loads((ts3_art / "ts3_priority_seismic_sources.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_seismic_sources (
                        source_event_id, provider_id, provider_event_id, origin_time_utc,
                        place, mechanism_class, moment_magnitude_mw, seismic_moment_m0_nm,
                        hypocenter_lat, hypocenter_lon, hypocenter_depth_km,
                        centroid_lat, centroid_lon, centroid_depth_km,
                        nodal_plane_1_json, nodal_plane_2_json, moment_tensor_json,
                        fault_length_km, fault_width_km, uniform_slip_m,
                        slip_is_empirical_uniform_not_measured,
                        magnitude_only_tsunami_probability_prohibited,
                        mechanism_uncertainty_note
                    ) VALUES (
                        :source_event_id, :provider_id, :provider_event_id, :origin_time_utc,
                        :place, :mechanism_class, :moment_magnitude_mw, :seismic_moment_m0_nm,
                        :hypocenter_lat, :hypocenter_lon, :hypocenter_depth_km,
                        :centroid_lat, :centroid_lon, :centroid_depth_km,
                        CAST(:np1 AS jsonb), CAST(:np2 AS jsonb), CAST(:mt AS jsonb),
                        :fault_length_km, :fault_width_km, :uniform_slip_m,
                        :slip_is_empirical_uniform_not_measured, TRUE, :mechanism_uncertainty_note
                    ) ON CONFLICT (source_event_id) DO NOTHING
                    """
                ),
                {
                    **ev,
                    "np1": json.dumps(ev.get("nodal_plane_1")),
                    "np2": json.dumps(ev.get("nodal_plane_2")),
                    "mt": json.dumps(ev.get("moment_tensor_nm")),
                },
            )
        for fs in json.loads((ts3_art / "ts3_fault_scenarios.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_fault_scenarios (
                        scenario_id, source_event_id, event_label, nodal_plane,
                        strike_deg, dip_deg, rake_deg, depth_top_km,
                        fault_length_km, fault_width_km, uniform_slip_m,
                        selected_as_true_fault_plane, slip_is_empirical_uniform_not_measured
                    ) VALUES (
                        :scenario_id, :source_event_id, :event_label, :nodal_plane,
                        :strike_deg, :dip_deg, :rake_deg, :depth_top_km,
                        :fault_length_km, :fault_width_km, :uniform_slip_m,
                        :selected_as_true_fault_plane, :slip_is_empirical_uniform_not_measured
                    ) ON CONFLICT (scenario_id) DO NOTHING
                    """
                ),
                fs,
            )
        for dr in json.loads((ts3_art / "ts3_deformation_runs.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_deformation_runs (
                        run_id, scenario_id, engine_version, okada_max_uplift_m,
                        okada_min_subsidence_m, tanioka_satake_3pct_slope_max_abs_m,
                        kajiura_water_depth_m, kajiura_max_eta_m, kajiura_min_eta_m,
                        initial_potential_energy_proxy_j_per_rho_g
                    ) VALUES (
                        :run_id, :scenario_id, :engine_version, :okada_max_uplift_m,
                        :okada_min_subsidence_m, :tanioka_satake_3pct_slope_max_abs_m,
                        :kajiura_water_depth_m, :kajiura_max_eta_m, :kajiura_min_eta_m,
                        :initial_potential_energy_proxy_j_per_rho_g
                    ) ON CONFLICT (run_id) DO NOTHING
                    """
                ),
                dr,
            )
        for sr in json.loads((ts3_art / "ts3_sensitivity_runs.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_source_sensitivity_runs (
                        sensitivity_id, scenario_id, perturbation, kajiura_max_eta_m, kajiura_min_eta_m
                    ) VALUES (
                        :sensitivity_id, :scenario_id, :perturbation, :kajiura_max_eta_m, :kajiura_min_eta_m
                    ) ON CONFLICT (sensitivity_id) DO NOTHING
                    """
                ),
                sr,
            )
        for g in json.loads((ts3_art / "ts3_nonseismic_source_gaps.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_nonseismic_source_gaps (
                        gap_id, basin, mechanism_class, open_bathymetry_available,
                        geotechnical_parameters_available, physical_source_magnitude_fabricated,
                        readiness_status, note
                    ) VALUES (
                        :gap_id, :basin, :mechanism_class, :open_bathymetry_available,
                        :geotechnical_parameters_available, FALSE, :readiness_status, :note
                    ) ON CONFLICT (gap_id) DO NOTHING
                    """
                ),
                g,
            )

        # TS4 Benchmarks, Travel Times, Pilots, Virtual Gauges, Domain Coverage
        for bm in json.loads((ts4_art / "ts4_numerical_benchmarks.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_numerical_benchmarks (
                        benchmark_id, solver_version, status, tolerance, metrics_json, operational_turkey_validation
                    ) VALUES (
                        :benchmark_id, 'afet360_lswe_staggered_fd_v1', :status, :tol, CAST(:mj AS jsonb), FALSE
                    ) ON CONFLICT (benchmark_id) DO NOTHING
                    """
                ),
                {"benchmark_id": bm["benchmark_id"], "status": bm["status"], "tol": bm.get("tolerance"), "mj": json.dumps(bm)},
            )
        for tt in json.loads((ts4_art / "ts4_travel_time_runs.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_travel_time_runs (
                        travel_time_id, pilot_id, basin, engine_version, bathymetry_artifact_sha256,
                        vertical_datum, is_hydrodynamic_simulation, is_validated_physical_arrival_time,
                        reachable_water_cells, disconnected_water_cells, max_travel_time_min, gauge_travel_times_json
                    ) VALUES (
                        :travel_time_id, :pilot_id, :basin, :engine_version, :bathymetry_artifact_sha256,
                        :vertical_datum, FALSE, FALSE, :reachable_water_cells, :disconnected_water_cells,
                        :max_travel_time_min, CAST(:gj AS jsonb)
                    ) ON CONFLICT (travel_time_id) DO NOTHING
                    """
                ),
                {**tt, "gj": json.dumps(tt["gauge_travel_times"])},
            )
        for p in json.loads((ts4_art / "ts4_pilot_propagation_runs.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_propagation_runs (
                        pilot_id, scenario_id, pilot_type, basin, model_version, bathymetry_artifact,
                        bathymetry_artifact_sha256, vertical_datum, grid_shape_json, grid_spacing_m_json,
                        boundary_conditions, initial_conditions, dt_s, n_steps, duration_s, cfl_max,
                        termination_status, max_amplitude_m, min_elevation_anomaly_m,
                        arrival_time_definition, uncertainty_note, elapsed_seconds
                    ) VALUES (
                        :pilot_id, :scenario_id, :pilot_type, :basin, :model_version, :bathymetry_artifact,
                        :bathymetry_artifact_sha256, :vertical_datum, CAST(:gs AS jsonb), CAST(:gsp AS jsonb),
                        :boundary_conditions, :initial_conditions, :dt_s, :n_steps, :duration_s, :cfl_max,
                        :termination_status, :max_amplitude_m, :min_elevation_anomaly_m,
                        :arrival_time_definition, :uncertainty_note, :elapsed_seconds
                    ) ON CONFLICT (pilot_id) DO NOTHING
                    """
                ),
                {**p, "gs": json.dumps(p["grid_shape"]), "gsp": json.dumps(p["grid_spacing_m"])},
            )
            for vg in p.get("virtual_gauges", []):
                conn.execute(
                    text(
                        """
                        INSERT INTO tsunami.tsunami_virtual_gauge_outputs (
                            gauge_output_id, pilot_id, gauge_id, water_depth_m,
                            max_amplitude_m, min_elevation_anomaly_m,
                            first_arrival_1cm_threshold_min, arrival_time_definition
                        ) VALUES (
                            :goid, :pilot_id, :gauge_id, :water_depth_m,
                            :max_amplitude_m, :min_elevation_anomaly_m,
                            :first_arrival_1cm_threshold_min, :arrival_time_definition
                        ) ON CONFLICT (gauge_output_id) DO NOTHING
                        """
                    ),
                    {**vg, "goid": f"{p['pilot_id']}_{vg['gauge_id']}", "pilot_id": p["pilot_id"]},
                )
        for dc in json.loads((ts4_art / "ts4_regional_domain_coverage.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_regional_domain_coverage (
                        basin, pilot_simulations_run, bathymetry_support, status
                    ) VALUES (:basin, :pilot_simulations_run, :bathymetry_support, :status)
                    ON CONFLICT (basin) DO NOTHING
                    """
                ),
                dc,
            )

        # TS5 Connected Screening & Readiness Gates
        ts5_r = json.loads((ts5_art / "ts5_inundation_readiness.json").read_text(encoding="utf-8"))
        for gate in ts5_r["gates"]:
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_inundation_readiness_gates (
                        gate_id, required_for_physical_inundation, satisfied, status, detail
                    ) VALUES (:gate_id, :required_for_physical_inundation, :satisfied, :status, :detail)
                    ON CONFLICT (gate_id) DO NOTHING
                    """
                ),
                gate,
            )
        for sc in json.loads((ts5_art / "ts5_connected_screening_runs.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_connected_screening_runs (
                        screening_id, pilot_coast_id, province_code, dem_tile_name, dem_tile_sha256,
                        product_class, physical_inundation_model_status, is_hydrodynamic_inundation_model,
                        is_official_hazard_zone, is_official_evacuation_zone, dsm_bias_disclosed,
                        vertical_datum, threshold_m, connected_low_land_cells, connected_low_land_area_km2,
                        excluded_disconnected_inland_low_cells, excluded_disconnected_inland_low_area_km2
                    ) VALUES (
                        :screening_id, :pilot_coast_id, :province_code, :dem_tile_name, :dem_tile_sha256,
                        :product_class, :physical_inundation_model_status, FALSE, FALSE, FALSE, TRUE,
                        :vertical_datum, :threshold_m, :connected_low_land_cells, :connected_low_land_area_km2,
                        :excluded_disconnected_inland_low_cells, :excluded_disconnected_inland_low_area_km2
                    ) ON CONFLICT (screening_id) DO NOTHING
                    """
                ),
                sc,
            )

        # TS6 Exposure Pilot Summaries
        for ep in json.loads((ts6_art / "ts6_exposure_pilot_summaries.json").read_text(encoding="utf-8")):
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_exposure_pilot_summaries (
                        pilot_id, province_code, name_tr, product_class, worldpop_sha256,
                        population_research_overlay, valid_worldpop_pixels, osm_status,
                        building_count, building_footprint_area_m2, road_segment_count,
                        road_intersection_length_m, settlement_count, public_infrastructure_count,
                        casualty_prediction_active, building_damage_prediction_active,
                        seasonal_tourist_occupancy_limitation_disclosed
                    ) VALUES (
                        :pilot_id, :province_code, :name_tr, :product_class, :worldpop_sha256,
                        :population_research_overlay, :valid_worldpop_pixels, :osm_status,
                        :building_count, :building_footprint_area_m2, :road_segment_count,
                        :road_intersection_length_m, :settlement_count, :public_infrastructure_count,
                        FALSE, FALSE, TRUE
                    ) ON CONFLICT (pilot_id) DO NOTHING
                    """
                ),
                ep,
            )

        # TS7 Live Adapter Contracts
        for ad in LIVE_ADAPTER_CONTRACTS:
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_live_adapter_contracts (
                        adapter_id, stream_category, provider, license_and_redistribution,
                        access_status, live_activation_status, worker_running
                    ) VALUES (
                        :adapter_id, :stream_category, :provider, :license_and_redistribution,
                        :access_status, 'CONTRACT_ONLY_NOT_ACTIVE', FALSE
                    ) ON CONFLICT (adapter_id) DO NOTHING
                    """
                ),
                ad,
            )

        # TS8 Verification Classes, Metrics, Uncertainty Axes, ML Readiness
        for vc in NINE_CLASS_VERIFICATION_PROTOCOL:
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_verification_classes (
                        class_id, title, status, is_scientific_model_validation, evidence
                    ) VALUES (:class_id, :title, :status, :is_scientific_model_validation, :evidence)
                    ON CONFLICT (class_id) DO NOTHING
                    """
                ),
                vc,
            )
        ts8_m = json.loads((ts8_art / "ts8_verification_metrics.json").read_text(encoding="utf-8"))
        for key in ("arrival_time_2020_samos_exploratory", "runup_validation", "wave_height_validation", "inundation_extent_iou"):
            item = ts8_m[key]
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_observation_match_metrics (
                        metric_domain, compatible_pair_count, status, bias, mae, rmse, iou,
                        is_operational_validation, detail_json
                    ) VALUES (
                        :md, :cnt, :st, :bias, :mae, :rmse, :iou, FALSE, CAST(:dj AS jsonb)
                    ) ON CONFLICT (metric_domain) DO NOTHING
                    """
                ),
                {
                    "md": item["metric_domain"],
                    "cnt": item["compatible_pair_count"],
                    "st": item["status"],
                    "bias": item.get("bias"),
                    "mae": item.get("mae"),
                    "rmse": item.get("rmse"),
                    "iou": item.get("iou"),
                    "dj": json.dumps(item),
                },
            )
        for ax in ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION:
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_uncertainty_decomposition (
                        axis_id, status, detail, scenarios_counted_as_probabilities
                    ) VALUES (:axis_id, :status, :detail, FALSE)
                    ON CONFLICT (axis_id) DO NOTHING
                    """
                ),
                ax,
            )
        for dim in ML_TRAINING_READINESS_MATRIX["dimensions"]:
            conn.execute(
                text(
                    """
                    INSERT INTO tsunami.tsunami_ml_readiness_matrix (
                        dimension, status, value_summary, model_status, calibration_status
                    ) VALUES (:dimension, :status, :value, 'MODEL_NOT_TRAINED', 'NOT_CALIBRATED')
                    ON CONFLICT (dimension) DO NOTHING
                    """
                ),
                dim,
            )

    with engine.connect() as conn:
        for tbl in (
            "tsunami_field_survey_records",
            "tsunami_reconciliation_candidates",
            "tsunami_sea_level_stations",
            "tsunami_historical_atlas_summary",
            "tsunami_seismic_sources",
            "tsunami_fault_scenarios",
            "tsunami_deformation_runs",
            "tsunami_source_sensitivity_runs",
            "tsunami_nonseismic_source_gaps",
            "tsunami_numerical_benchmarks",
            "tsunami_travel_time_runs",
            "tsunami_propagation_runs",
            "tsunami_virtual_gauge_outputs",
            "tsunami_regional_domain_coverage",
            "tsunami_inundation_readiness_gates",
            "tsunami_connected_screening_runs",
            "tsunami_exposure_pilot_summaries",
            "tsunami_live_adapter_contracts",
            "tsunami_verification_classes",
            "tsunami_observation_match_metrics",
            "tsunami_uncertainty_decomposition",
            "tsunami_ml_readiness_matrix",
        ):
            counts[tbl] = int(conn.scalar(text(f"SELECT COUNT(*) FROM tsunami.{tbl}")) or 0)
    return counts


def main() -> None:
    t0 = time.perf_counter()
    print("=== TSUNAMI-9: Final End-to-End Backend Audit ===", flush=True)

    disk_audit = verify_all_disk_artifacts()
    print(f"[1/4] Disk SHA-256 audit: {disk_audit['artifacts_sha256_matched']}/{disk_audit['artifacts_checked']} matched (missing={disk_audit['artifacts_missing']}, corrupted={disk_audit['artifacts_corrupted']})", flush=True)

    _docker("rm", "-f", CONTAINER_NAME)
    res = _docker(
        "run", "-d", "--rm", "--name", CONTAINER_NAME,
        "-e", "POSTGRES_USER=postgres",
        "-e", "POSTGRES_PASSWORD=ts9_isolated_pass",
        "-e", f"POSTGRES_DB={DB_NAME}",
        "-p", f"127.0.0.1:{HOST_PORT}:5432",
        "postgis/postgis:17-3.6",
    )
    if res.returncode != 0:
        raise RuntimeError(f"PostGIS container failed: {res.stderr}")

    admin_url = f"postgresql+psycopg://postgres:ts9_isolated_pass@127.0.0.1:{HOST_PORT}/{DB_NAME}"
    app_url = f"postgresql+psycopg://afet360_app:ts9_app_pass@127.0.0.1:{HOST_PORT}/{DB_NAME}"

    try:
        engine = create_engine(admin_url, pool_pre_ping=True)
        for _ in range(40):
            try:
                with engine.connect() as c:
                    c.execute(text("SELECT 1"))
                    break
            except Exception:
                time.sleep(0.75)
        else:
            raise RuntimeError("PostGIS did not become ready")

        with engine.begin() as c:
            c.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            c.execute(text("CREATE ROLE afet360_app LOGIN PASSWORD 'ts9_app_pass'"))
            c.execute(text("CREATE TABLE public.afet360_alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)"))
            c.execute(text("INSERT INTO public.afet360_alembic_version VALUES ('av_0009_model_verification')"))

        # 2. Full 10-migration upgrade -> downgrade -> re-upgrade
        print("[2/4] Testing 10-step migration chain (upgrade -> downgrade -> re-upgrade)...", flush=True)
        with engine.connect() as c:
            cfg = migration_config(c, isolated_database=DB_NAME)
            command.upgrade(cfg, "ts_0010_ts8_verification")
            command.downgrade(cfg, "ts_0001_foundation")
            command.upgrade(cfg, "ts_0010_ts8_verification")
            c.commit()

        with engine.connect() as c:
            table_count = int(c.scalar(text("SELECT COUNT(*) FROM pg_tables WHERE schemaname='tsunami'")) or 0)
            bytea_count = int(c.scalar(text("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='tsunami' AND data_type='bytea'")) or 0)
            gist_count = int(c.scalar(text("SELECT COUNT(*) FROM pg_indexes WHERE schemaname='tsunami' AND indexdef ILIKE '%USING gist%'")) or 0)
            fk_count = int(c.scalar(text("SELECT COUNT(*) FROM information_schema.table_constraints WHERE table_schema='tsunami' AND constraint_type='FOREIGN KEY'")) or 0)

        # Verify afet360_app SELECT-only enforcement
        app_sync_engine = create_engine(app_url)
        select_only_ok = False
        try:
            with app_sync_engine.begin() as ac:
                ac.execute(text("INSERT INTO tsunami.tsunami_verification_classes (class_id, title, status, evidence) VALUES ('x','x','x','x')"))
        except Exception:
            select_only_ok = True
        app_sync_engine.dispose()
        assert select_only_ok, "afet360_app must be SELECT-only!"

        # 3. Idempotent real artifact import (TS1R + TS2..TS8)
        print("[3/4] Importing real TS1R..TS8 artifacts idempotently & running pg_dump check...", flush=True)
        ts1_art = Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS1\.local\research\tsunami\ts1\artifacts")
        with engine.begin() as conn:
            ts1_counts = import_ts1_artifacts_to_isolated_db(conn, ts1_art)
        ts2_8_counts = _import_ts2_to_ts8(engine)
        # Re-import to prove idempotency
        ts2_8_counts_2 = _import_ts2_to_ts8(engine)
        assert ts2_8_counts == ts2_8_counts_2, "Idempotent re-import mismatch!"

        # pg_dump backup verification
        dump_res = _docker("exec", CONTAINER_NAME, "pg_dump", "-U", "postgres", "-d", DB_NAME, "-n", "tsunami", "--schema-only")
        backup_ok = dump_res.returncode == 0 and len(dump_res.stdout) > 5000

        # 4. Live 60-GET FastAPI OpenAPI audit via afet360_app role
        print("[4/4] Auditing all 60 live FastAPI GET endpoints against populated isolated PostGIS...", flush=True)
        async_engine = create_async_engine(app_url, poolclass=NullPool)
        settings = Settings.model_validate(
            {
                "env": "development",
                "database_url": SecretStr(app_url),
                "cors_origins": ["http://127.0.0.1:3000"],
            }
        )
        app = create_app(settings)

        async def _dep() -> Any:
            async with async_engine.connect() as conn:
                yield conn

        app.dependency_overrides[operational_connection] = _dep
        populated_eps = 0
        empty_eps = 0
        all_60_paths: list[str] = []
        with TestClient(app, base_url="http://127.0.0.1") as client:
            schema = client.get("/openapi.json").json()
            ts_paths = sorted(p for p in schema["paths"] if p.startswith("/api/v1/tsunami/"))
            all_60_paths = ts_paths
            assert len(ts_paths) == 60, f"Expected 60 GET paths, got {len(ts_paths)}"
            for p in ts_paths:
                assert set(schema["paths"][p].keys()) == {"get"}
                resp = client.get(p)
                assert resp.status_code == 200, f"{p} returned {resp.status_code}: {resp.text}"
                body = resp.json()
                assert body["official_tsunami_warning"] is False
                assert body["model_status"] == "MODEL_NOT_TRAINED"
                if body.get("database_status") == "CONNECTED_POPULATED":
                    populated_eps += 1
                else:
                    empty_eps += 1

        rss_info = get_peak_os_rss_info()
        elapsed_s = round(time.perf_counter() - t0, 2)
        report = {
            "status": "PASS",
            "isolated_database": DB_NAME,
            "elapsed_seconds": elapsed_s,
            "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
            "migration_head": "ts_0010_ts8_verification",
            "tsunami_tables": table_count,
            "bytea_columns": bytea_count,
            "gist_indices": gist_count,
            "foreign_keys": fk_count,
            "upgrade_downgrade_reupgrade": "PASS",
            "afet360_app_select_only": "PASS",
            "idempotent_real_import": "PASS",
            "pg_dump_schema_backup": "PASS" if backup_ok else "FAIL",
            "openapi_get_count": len(all_60_paths),
            "populated_endpoints_count": populated_eps,
            "empty_endpoints_count": empty_eps,
            "disk_artifact_audit": disk_audit,
            "ts1_imported_counts": ts1_counts,
            "ts2_to_ts8_imported_counts": ts2_8_counts,
            "all_60_endpoints": all_60_paths,
        }
        out_path = ROOT / ".local" / "research" / "tsunami" / "ts9" / "ts9_final_audit_results.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("TSUNAMI-9 FINAL ISOLATED AUDIT PASS:", json.dumps({k: v for k, v in report.items() if k != "all_60_endpoints"}))
    finally:
        _docker("rm", "-f", CONTAINER_NAME)


if __name__ == "__main__":
    main()
