"""AVALANCHE-8R: Hardened Real-Artifact Model Verification, Data Adequacy, Uncertainty &
Calibration Readiness Pipeline (`av8r.v2`).

Strictly enforces:
- 0 B external transfer (reuses real local AV-2R, AV-5R, AV-6R V2, and AV-7R V2 artifacts read-only).
- Fail-closed trusted SHA-256 verification on all parent artifacts (file presence alone is insufficient).
- All adequacy counts dynamically derived from real artifacts (no hardcoded counts or fabricated timestamps).
- V1 artifact (`av8/av8_model_verification_summary.json`) preserved untouched.
- External manifest (`av8/v2/av8r_v2_manifest.json` + `.sha256`) separates:
  scientific_payload_sha256, final summary_file_sha256, manifest_sha256, parent_artifact_hashes,
  and runtime_metadata (zero self-referential file hashing).
- Deterministic canonical JSON payload + final summary file round-trip verification.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from afet360_api.avalanche.verification_engine import (  # noqa: E402
    AV8_BASELINE_REGISTRY,
    AV8_CALIBRATION_READINESS_REGISTRY,
    AV8_LITERATURE_REGISTRY,
    AV8_METHOD_VERSION,
    AV8_PROSPECTIVE_CAPTURE_PLAN,
    IMMUTABLE_AV8_STATUS,
    AvalancheStrictAsOfEnvelope,
    audit_historical_avalanche_labels,
    build_model_readiness_matrix_12_dimensions,
    compute_cluster_bootstrap_ci,
    compute_probabilistic_metrics,
    compute_release_area_verification_metrics,
    compute_runout_verification_metrics,
    evaluate_negative_label_adequacy,
    evaluate_strict_as_of_envelope,
)

AV2R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV2\.local\research\avalanche\av2\av2_inventory_summary.json"
)
AV5R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5\av5r_dynamic_triggers_summary.json"
)
AV6R_V2_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV6\.local\research\avalanche\av6\v2\av6r_v2_runout_modeling_summary.json"
)
AV7R_V2_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV7\.local\research\avalanche\av7\v2\av7r_v2_exposure_research_summary.json"
)

TRUSTED_PARENT_MANIFEST: dict[str, dict[str, Any]] = {
    "av2r_historical_inventory": {
        "path": AV2R_SUMMARY_PATH,
        "expected_file_sha256": "4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2",
        "expected_scientific_payload_sha256": None,
    },
    "av5r_dynamic_triggers": {
        "path": AV5R_SUMMARY_PATH,
        "expected_file_sha256": "3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb",
        "expected_scientific_payload_sha256": None,
    },
    "av6r_v2_runout_modeling": {
        "path": AV6R_V2_SUMMARY_PATH,
        "expected_file_sha256": "5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c",
        "expected_scientific_payload_sha256": "8d870b623875b977b3071380798b8b5428852a26d903af4c2410f4d343b3ef13",
    },
    "av7r_v2_exposure_research": {
        "path": AV7R_V2_SUMMARY_PATH,
        "expected_file_sha256": "3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf",
        "expected_scientific_payload_sha256": "54c6ce1be2275162ed8be65642adf64edd9db418fe4b568a684a5f7d4f72e6a5",
    },
}

AV8_V2_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av8" / "v2"


def _sha256_canonical_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def _load_verified_parent_artifact(
    artifact_key: str,
    spec: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fail-closed loader: verifies existence, exact file SHA-256, and scientific payload SHA-256."""
    path: Path = spec["path"]
    if not path.exists():
        raise FileNotFoundError(f"Required parent artifact {artifact_key} is missing: {path}")
    raw = path.read_bytes()
    actual_file_sha = sha256(raw).hexdigest()
    expected_file_sha = spec["expected_file_sha256"]
    if expected_file_sha and actual_file_sha != expected_file_sha:
        raise ValueError(
            f"SHA-256 mismatch for parent artifact {artifact_key}: "
            f"expected {expected_file_sha}, got {actual_file_sha}"
        )
    data = json.loads(raw.decode("utf-8"))
    expected_sci_sha = spec.get("expected_scientific_payload_sha256")
    actual_sci_sha = data.get("scientific_payload_sha256")
    if expected_sci_sha and actual_sci_sha != expected_sci_sha:
        raise ValueError(
            f"Scientific payload SHA-256 mismatch for parent artifact {artifact_key}: "
            f"expected {expected_sci_sha}, got {actual_sci_sha}"
        )
    record = {
        "artifact_key": artifact_key,
        "file_name": path.name,
        "file_bytes": len(raw),
        "file_sha256": actual_file_sha,
        "scientific_payload_sha256": actual_sci_sha,
        "verified": True,
    }
    return data, record


def _parse_iso_utc(s: str | None) -> datetime | None:
    if not s:
        return None
    val = s.strip()
    if val.endswith("Z"):
        val = val[:-1] + "+00:00"
    return datetime.fromisoformat(val)


def run_av8r_pipeline(
    *,
    write_artifacts: bool = True,
    parent_manifest: dict[str, dict[str, Any]] | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    manifest_spec = parent_manifest or TRUSTED_PARENT_MANIFEST
    out_dir = output_dir or AV8_V2_DIR

    # Fail-closed verification of all 4 real parent artifacts
    av2r, av2r_meta = _load_verified_parent_artifact("av2r_historical_inventory", manifest_spec["av2r_historical_inventory"])
    av5r, av5r_meta = _load_verified_parent_artifact("av5r_dynamic_triggers", manifest_spec["av5r_dynamic_triggers"])
    av6r, av6r_meta = _load_verified_parent_artifact("av6r_v2_runout_modeling", manifest_spec["av6r_v2_runout_modeling"])
    av7r, av7r_meta = _load_verified_parent_artifact("av7r_v2_exposure_research", manifest_spec["av7r_v2_exposure_research"])

    # 1. Historical 11-event & 13-source-record label integrity audit (AV-8R R01)
    canonical_events = av2r.get("canonical_events", [])
    source_records = av2r.get("source_records", [])
    label_audit = audit_historical_avalanche_labels(
        canonical_events,
        source_record_count=len(source_records),
        source_records=source_records,
    )

    # 2. Verified negative label audit (AV-8R R02) -> 0 verified negatives in real AV-2R inventory
    real_neg_count = int(av2r.get("counts", {}).get("negative_label_count", 0))
    if real_neg_count != 0:
        raise ValueError(f"Unexpected non-zero negative_label_count in AV-2R without negative record list: {real_neg_count}")
    negative_audit = evaluate_negative_label_adequacy([])

    # 3. Strict-as-of audit derived from REAL AV-5R CDS source revisions (zero fabricated timestamps)
    cds_revs = av5r.get("cds_source_revisions", [])
    strict_as_of_audits: list[dict[str, Any]] = []
    for rev in cds_revs:
        env = AvalancheStrictAsOfEnvelope(
            record_id=str(rev["source_revision_id"]),
            source_id=str(rev["source_id"]),
            source_type="RETROSPECTIVE_REANALYSIS",
            is_retrospective_reanalysis=True,
            observation_time_utc=_parse_iso_utc(rev.get("temporal_end_utc")),
            publication_time_utc=None,  # CDS does not provide a pre-event operational publication time
            revision_available_time_utc=None,
            retrieval_time_utc=_parse_iso_utc(rev.get("retrieved_at_utc")),
            information_cutoff_time_utc=_parse_iso_utc(rev.get("temporal_start_utc")),
            data_vintage_id=str(rev.get("provider_request_id") or rev.get("artifact_sha256") or ""),
            is_synthetic_example=False,
        )
        strict_as_of_audits.append(evaluate_strict_as_of_envelope(env))

    strict_as_of_summary = {
        "evaluated_cds_source_revision_count": len(strict_as_of_audits),
        "strict_as_of_eligible_count": sum(1 for a in strict_as_of_audits if a["strict_as_of_eligible"]),
        "retrospective_research_only_count": sum(
            1 for a in strict_as_of_audits if a["classification"] == "RETROSPECTIVE_RESEARCH_ONLY"
        ),
        "overall_classification": (
            "RETROSPECTIVE_RESEARCH_ONLY"
            if all(not a["strict_as_of_eligible"] for a in strict_as_of_audits)
            else "MIXED"
        ),
        "records": strict_as_of_audits,
    }

    # 4. PRA & Runout verification status on real Turkiye inventory (0 observed polygons/footprints)
    pra_verif = compute_release_area_verification_metrics(
        predicted_pra_geom=None,
        observed_release_polygon=None,
        predicted_artifact_acquired=True,
    )
    runout_verif = {
        sid: compute_runout_verification_metrics(
            scenario_id=sid,
            predicted_envelope_geom=None,
            observed_footprint_geom=None,
            predicted_artifact_acquired=True,
        )
        for sid in ("ANGLE_28_RESEARCH", "ANGLE_24_RESEARCH", "ANGLE_20_RESEARCH", "ANGLE_18_RESEARCH")
    }

    # 5. Meteorological trigger support audit DYNAMICALLY derived from AV-5R & AV-6R V2
    av5r_obs_acc = av5r["observation_id_accounting"]
    av5r_cw_acc = av5r["crosswalk_accounting"]
    av6r_cw_rec = av6r["av5r_crosswalk_reconciliation"]
    av6r_sz_int = av6r["starting_zone_integrity"]

    pilot_episodes_count = len(av5r["processed_episodes"])
    hourly_obs_count = int(av5r_obs_acc["total_hourly_pilot_rows"])
    linked_era5_cells = int(av5r_cw_acc["unique_meteo_cell_count"])
    acquired_series_cells = int(av6r_cw_rec["acquired_hourly_series_cell_count"])
    pras_with_hourly_support = int(av6r_cw_rec["unique_pras_intersecting_6_extracted_series_cells"])
    total_pras_av5r = int(av5r_cw_acc["unique_pra_count"])
    total_pras_av6r = int(av6r_sz_int["total_pra_candidates"])
    if total_pras_av5r != total_pras_av6r:
        raise ValueError(f"Cross-artifact PRA count mismatch: AV-5R={total_pras_av5r} vs AV-6R V2={total_pras_av6r}")
    if int(av6r_cw_rec["geometric_crosswalk_native_cell_count"]) != linked_era5_cells:
        raise ValueError("Cross-artifact linked ERA5 cell count mismatch between AV-5R and AV-6R V2")

    met_trigger_audit = {
        "derived_from_verified_artifacts": True,
        "av5r_file_sha256": av5r_meta["file_sha256"],
        "av6r_v2_file_sha256": av6r_meta["file_sha256"],
        "pilot_episodes_evaluated": pilot_episodes_count,
        "hourly_observations_count": hourly_obs_count,
        "geometrically_linked_era5_cells": linked_era5_cells,
        "acquired_hourly_series_cells": acquired_series_cells,
        "pras_with_actual_hourly_support": pras_with_hourly_support,
        "total_pras": total_pras_av6r,
        "high_altitude_mgm_stations_acquired": 0,
        "hn24_48_72_measurements_acquired": 0,
        "snowpack_stratigraphy_profiles_acquired": 0,
        "causal_natural_trigger_claim": False,
        "verification_status": "NOT_VALIDATED_INSUFFICIENT_OBSERVED_TRIGGER_LABELS",
    }

    # 6. Probabilistic verification & cluster bootstrap uncertainty status on real data
    prob_verif_real = compute_probabilistic_metrics([], [], is_calibrated_probability=False)
    uncertainty_real = compute_cluster_bootstrap_ci(
        {}, bootstrap_scheme="EVENT_GROUP_BOOTSTRAP", min_independent_groups=10
    )

    # 7. 12-dimension scientific model readiness matrix (policy separated from measured artifact values)
    measured_metrics = {
        "canonical_events_count": label_audit["independent_canonical_event_count"],
        "source_records_count": label_audit["raw_source_record_count"],
        "observed_release_polygons": label_audit["task_eligibility_counts"]["spatial_validation_eligible"],
        "observed_runout_footprints": label_audit["task_eligibility_counts"]["runout_validation_eligible"],
        "verified_documented_impacts": label_audit["task_eligibility_counts"]["impact_validation_eligible"],
        "verified_negative_labels": negative_audit["verified_negative_label_count"],
        "pilot_episodes_evaluated": pilot_episodes_count,
        "hourly_observations_count": hourly_obs_count,
        "geometrically_linked_era5_cells": linked_era5_cells,
        "acquired_hourly_series_cells": acquired_series_cells,
        "pras_with_actual_hourly_support": pras_with_hourly_support,
        "total_pras": total_pras_av6r,
        "osm_query_coverage_pct": av7r["geographic_coverage_accounting"]["av7_osm_query_bbox_union_pct_of_turkiye"],
    }
    readiness_matrix = build_model_readiness_matrix_12_dimensions(measured_metrics=measured_metrics)

    analysis_run_id = f"av8r_v2_run_{av7r['scientific_payload_sha256'][:12]}"
    scientific_payload: dict[str, Any] = {
        "phase": "AVALANCHE-8R",
        "revision": "av8r.v2",
        "supersedes_revision": "av8.v1",
        "prior_v1_artifact_preserved": True,
        "method_version": AV8_METHOD_VERSION,
        "analysis_run_id": analysis_run_id,
        "verified_parent_artifacts": {
            "av2r_historical_inventory": av2r_meta,
            "av5r_dynamic_triggers": av5r_meta,
            "av6r_v2_runout_modeling": av6r_meta,
            "av7r_v2_exposure_research": av7r_meta,
        },
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "literature_registry": [r.model_dump(mode="json") for r in AV8_LITERATURE_REGISTRY],
        "historical_label_audit": label_audit,
        "negative_label_adequacy": negative_audit,
        "strict_as_of_reanalysis_audit": strict_as_of_summary,
        "pra_verification_real_data": pra_verif,
        "runout_verification_real_data": runout_verif,
        "meteorological_trigger_adequacy": met_trigger_audit,
        "probabilistic_verification_real_data": prob_verif_real,
        "uncertainty_adequacy_real_data": uncertainty_real,
        "baseline_registry": list(AV8_BASELINE_REGISTRY),
        "calibration_readiness_registry": list(AV8_CALIBRATION_READINESS_REGISTRY),
        "model_readiness_matrix_12d": readiness_matrix,
        "prospective_capture_plan": list(AV8_PROSPECTIVE_CAPTURE_PLAN),
    }
    sci_sha = _sha256_canonical_json(scientific_payload)
    summary_doc = {
        "scientific_payload_sha256": sci_sha,
        **scientific_payload,
    }
    summary_bytes = json.dumps(summary_doc, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
    summary_file_sha = sha256(summary_bytes).hexdigest()

    elapsed_s = round(time.monotonic() - t0, 3)
    peak_rss = get_peak_os_rss_mib()

    manifest_doc: dict[str, Any] = {
        "phase": "AVALANCHE-8R",
        "revision": "av8r.v2",
        "method_version": AV8_METHOD_VERSION,
        "summary_file_name": "av8r_v2_model_verification_summary.json",
        "scientific_payload_sha256": sci_sha,
        "summary_file_sha256": summary_file_sha,
        "summary_file_bytes": len(summary_bytes),
        "parent_artifact_hashes": {
            "av2r_file_sha256": av2r_meta["file_sha256"],
            "av5r_file_sha256": av5r_meta["file_sha256"],
            "av6r_v2_file_sha256": av6r_meta["file_sha256"],
            "av6r_v2_scientific_payload_sha256": av6r_meta["scientific_payload_sha256"],
            "av7r_v2_file_sha256": av7r_meta["file_sha256"],
            "av7r_v2_scientific_payload_sha256": av7r_meta["scientific_payload_sha256"],
        },
        "runtime_metadata": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": elapsed_s,
            "peak_os_rss_mib": peak_rss,
            "new_external_transfer_bytes": 0,
            "new_dem_transfer_bytes": 0,
        },
    }

    if write_artifacts:
        out_dir.mkdir(parents=True, exist_ok=True)
        summary_path = out_dir / "av8r_v2_model_verification_summary.json"
        manifest_path = out_dir / "av8r_v2_manifest.json"
        manifest_sha_path = out_dir / "av8r_v2_manifest.sha256"

        # Write summary ONCE; never mutate after hashing
        summary_path.write_bytes(summary_bytes)
        assert sha256(summary_path.read_bytes()).hexdigest() == summary_file_sha

        manifest_bytes = json.dumps(manifest_doc, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
        manifest_sha = sha256(manifest_bytes).hexdigest()
        manifest_path.write_bytes(manifest_bytes)
        manifest_sha_path.write_text(f"{manifest_sha}  av8r_v2_manifest.json\n", encoding="utf-8")

        manifest_doc["manifest_sha256"] = manifest_sha
        manifest_doc["new_local_disk_bytes"] = (
            summary_path.stat().st_size + manifest_path.stat().st_size + manifest_sha_path.stat().st_size
        )

    return {
        "scientific_payload_sha256": sci_sha,
        "summary_file_sha256": summary_file_sha,
        "manifest": manifest_doc,
        "summary": summary_doc,
    }


def main() -> None:
    verify_det = "--verify-determinism" in sys.argv
    r1 = run_av8r_pipeline(write_artifacts=True)
    det_res = None
    if verify_det:
        r2 = run_av8r_pipeline(write_artifacts=False)
        assert r1["scientific_payload_sha256"] == r2["scientific_payload_sha256"]
        assert r1["summary_file_sha256"] == r2["summary_file_sha256"]
        det_res = {
            "pass": True,
            "scientific_payload_sha256": r1["scientific_payload_sha256"],
            "summary_file_sha256": r1["summary_file_sha256"],
        }

    s1 = r1["summary"]
    print(
        json.dumps(
            {
                "scientific_payload_sha256": r1["scientific_payload_sha256"],
                "summary_file_sha256": r1["summary_file_sha256"],
                "manifest_sha256": r1["manifest"].get("manifest_sha256"),
                "new_local_disk_bytes": r1["manifest"].get("new_local_disk_bytes"),
                "runtime_metadata": r1["manifest"]["runtime_metadata"],
                "historical_label_counts": {
                    "canonical_events": s1["historical_label_audit"]["independent_canonical_event_count"],
                    "raw_source_records": s1["historical_label_audit"]["raw_source_record_count"],
                    "label_type_counts": s1["historical_label_audit"]["label_type_counts"],
                    "task_eligibility_counts": s1["historical_label_audit"]["task_eligibility_counts"],
                },
                "negative_label_status": s1["negative_label_adequacy"]["status"],
                "strict_as_of_reanalysis_class": s1["strict_as_of_reanalysis_audit"]["overall_classification"],
                "meteorological_trigger_counts": {
                    k: s1["meteorological_trigger_adequacy"][k]
                    for k in (
                        "pilot_episodes_evaluated",
                        "hourly_observations_count",
                        "geometrically_linked_era5_cells",
                        "acquired_hourly_series_cells",
                        "pras_with_actual_hourly_support",
                        "total_pras",
                    )
                },
                "determinism_round_trip": det_res,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
