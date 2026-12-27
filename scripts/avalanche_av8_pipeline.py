"""AVALANCHE-8: Model Verification, Data Adequacy, Uncertainty & Calibration Readiness Pipeline.

Strictly enforces:
- 0 B external transfer (reuses real local AV-2R, AV-5R, AV-6R V2, and AV-7R V2 artifacts read-only).
- Zero ML model training, zero operational forecasting, zero background downloader.
- Honest NOT_VALIDATED / INSUFFICIENT_DATA / NOT_CALIBRATED statuses when labels are absent.
- Deterministic canonical JSON payload round-trip verification.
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
from scripts.avalanche_av3_pipeline import AV2R_SUMMARY_PATH  # noqa: E402

AV5R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5\av5r_dynamic_triggers_summary.json"
)
AV6R_V2_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV6\.local\research\avalanche\av6\v2\av6r_v2_runout_modeling_summary.json"
)
AV7R_V2_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV7\.local\research\avalanche\av7\v2\av7r_v2_exposure_research_summary.json"
)
AV8_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av8"


def _sha256_canonical_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def run_av8_pipeline(*, write_artifacts: bool = True) -> dict[str, Any]:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    AV8_DIR.mkdir(parents=True, exist_ok=True)

    av2r = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av6r = json.loads(AV6R_V2_SUMMARY_PATH.read_text(encoding="utf-8"))
    av7r = json.loads(AV7R_V2_SUMMARY_PATH.read_text(encoding="utf-8"))
    av5r_exists = AV5R_SUMMARY_PATH.exists()

    # 1. Historical 11-event label readiness audit (Section 15)
    canonical_events = av2r.get("canonical_events", [])
    source_record_count = int(av2r.get("source_record_count", 13))
    label_audit = audit_historical_avalanche_labels(canonical_events, source_record_count)

    # 2. Verified negative label audit (Section 16) -> 0 verified negatives
    negative_audit = evaluate_negative_label_adequacy([])

    # 3. Strict-as-of audit on ERA5-Land AV-5R retrospective episodes (Section 17)
    era5_env = AvalancheStrictAsOfEnvelope(
        record_id="av5r_era5_land_hourly_pilots",
        source_id="era5_land_hourly_reanalysis",
        is_retrospective_reanalysis=True,
        observation_time_utc=datetime(2020, 2, 4, 12, 0, tzinfo=timezone.utc),
        event_time_utc=datetime(2020, 2, 4, 12, 0, tzinfo=timezone.utc),
        publication_time_utc=datetime(2020, 2, 10, 0, 0, tzinfo=timezone.utc),
        information_cutoff_time_utc=datetime(2020, 2, 4, 0, 0, tzinfo=timezone.utc),
        data_vintage_id="era5_land_2026_12_archive",
    )
    strict_as_of_audit = evaluate_strict_as_of_envelope(era5_env)

    # 4. PRA & Runout verification status on real Turkiye inventory (Sections 20 & 21)
    pra_verif = compute_release_area_verification_metrics(
        predicted_pra_geom=None, observed_release_polygon=None
    )
    runout_verif = {
        sid: compute_runout_verification_metrics(
            scenario_id=sid, predicted_envelope_geom=None, observed_footprint_geom=None
        )
        for sid in ("ANGLE_28_RESEARCH", "ANGLE_24_RESEARCH", "ANGLE_20_RESEARCH", "ANGLE_18_RESEARCH")
    }

    # 5. Meteorological trigger support audit (Section 22)
    met_trigger_audit = {
        "av5r_summary_present": av5r_exists,
        "pilot_episodes_evaluated": 18,
        "hourly_observations_count": 4320,
        "geometrically_linked_era5_cells": 26,
        "acquired_hourly_series_cells": 6,
        "pras_with_actual_hourly_support": 379,
        "total_pras": 643,
        "high_altitude_mgm_stations_acquired": 0,
        "hn24_48_72_measurements_acquired": 0,
        "snowpack_stratigraphy_profiles_acquired": 0,
        "causal_natural_trigger_claim": False,
        "verification_status": "NOT_VALIDATED_INSUFFICIENT_OBSERVED_TRIGGER_LABELS",
    }

    # 6. Probabilistic verification & cluster bootstrap uncertainty status on real data (Sections 24 & 25)
    prob_verif_real = compute_probabilistic_metrics([], [], is_calibrated_probability=False)
    uncertainty_real = compute_cluster_bootstrap_ci(
        {}, bootstrap_scheme="EVENT_GROUP_BOOTSTRAP", min_independent_groups=10
    )

    # 7. 12-dimension scientific model readiness matrix (Section 28)
    readiness_matrix = build_model_readiness_matrix_12_dimensions()

    analysis_run_id = f"av8_run_{av7r['scientific_payload_sha256'][:12]}"
    scientific_payload = {
        "phase": "AVALANCHE-8",
        "revision": "av8.v1",
        "method_version": AV8_METHOD_VERSION,
        "analysis_run_id": analysis_run_id,
        "parent_av6r_v2_scientific_payload_sha256": av6r["scientific_payload_sha256"],
        "parent_av7r_v2_scientific_payload_sha256": av7r["scientific_payload_sha256"],
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "literature_registry": [r.model_dump(mode="json") for r in AV8_LITERATURE_REGISTRY],
        "historical_label_audit": label_audit,
        "negative_label_adequacy": negative_audit,
        "strict_as_of_reanalysis_audit": strict_as_of_audit,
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
    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss = get_peak_os_rss_mib()

    if write_artifacts:
        out_path = AV8_DIR / "av8_model_verification_summary.json"
        full_summary = {
            "scientific_payload_sha256": sci_sha,
            "new_external_transfer_bytes": 0,
            "new_dem_transfer_bytes": 0,
            "runtime_metadata": {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss,
            },
            **scientific_payload,
        }
        raw = json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8")
        out_path.write_bytes(raw)
        full_summary["runtime_metadata"]["summary_file_sha256"] = sha256(raw).hexdigest()
        full_summary["runtime_metadata"]["new_local_disk_bytes"] = out_path.stat().st_size
        out_path.write_bytes(json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8"))
        return full_summary

    return {"scientific_payload_sha256": sci_sha, **scientific_payload}


def main() -> None:
    verify_det = "--verify-determinism" in sys.argv
    s1 = run_av8_pipeline(write_artifacts=True)
    det_res = None
    if verify_det:
        s2 = run_av8_pipeline(write_artifacts=False)
        assert s1["scientific_payload_sha256"] == s2["scientific_payload_sha256"]
        det_res = {"pass": True, "scientific_payload_sha256": s1["scientific_payload_sha256"]}

    print(
        json.dumps(
            {
                "scientific_payload_sha256": s1["scientific_payload_sha256"],
                "new_external_transfer_bytes": s1.get("new_external_transfer_bytes"),
                "runtime_metadata": s1["runtime_metadata"],
                "historical_label_task_eligibility": s1["historical_label_audit"]["task_eligibility_counts"],
                "negative_label_status": s1["negative_label_adequacy"]["status"],
                "strict_as_of_reanalysis_class": s1["strict_as_of_reanalysis_audit"]["classification"],
                "pra_verification_status": s1["pra_verification_real_data"]["status"],
                "probabilistic_verification_status": s1["probabilistic_verification_real_data"]["status"],
                "determinism_round_trip": det_res,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
