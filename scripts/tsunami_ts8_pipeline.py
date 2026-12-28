"""TSUNAMI-8: Scientific Verification, 2020 Samos Arrival-Time Exploratory Matching &
11-Axis Uncertainty Pipeline (0 B external transfer; reuses TS2/TS3/TS4/TS5 artifacts).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    compute_file_sha256,
    configure_cpu_thread_limits,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.verification_engine import (  # noqa: E402
    ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION,
    ML_TRAINING_READINESS_MATRIX,
    NINE_CLASS_VERIFICATION_PROTOCOL,
    VERIFICATION_ENGINE_VERSION,
    compute_compatible_verification_metrics,
)

TS2_SURVEYS = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS2\.local\research\tsunami\ts2\artifacts\ts2_academic_field_surveys.json"
)
TS4_PILOTS = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS4\.local\research\tsunami\ts4\artifacts\ts4_pilot_propagation_runs.json"
)
TS4_TT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS4\.local\research\tsunami\ts4\artifacts\ts4_travel_time_runs.json"
)

TS8_DIR = ROOT / ".local" / "research" / "tsunami" / "ts8"
ART_DIR = TS8_DIR / "artifacts"


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    print("=== TSUNAMI-8: Scientific Verification & Uncertainty Pipeline ===", flush=True)

    surveys = json.loads(TS2_SURVEYS.read_text(encoding="utf-8"))
    pilots = json.loads(TS4_PILOTS.read_text(encoding="utf-8"))
    tt_runs = json.loads(TS4_TT.read_text(encoding="utf-8"))

    # Match 2020 Samos-Izmir NP1 virtual gauges vs Dogan et al. 2021 CC-BY-4.0 observed arrival minutes
    samos_np1 = next(p for p in pilots if p["pilot_id"] == "pilot_2020_samos_np1")
    samos_tt = next(t for t in tt_runs if t["pilot_id"] == "pilot_2020_samos_np1")
    vg_by_id = {g["gauge_id"]: g for g in samos_np1["virtual_gauges"]}
    tt_by_id = {g["gauge_id"]: g["kinematic_travel_time_min"] for g in samos_tt["gauge_travel_times"]}

    survey_to_gauge = {
        "nhess_2021_dogan_sigacik_kaleici": "sigacik_offshore",
        "nhess_2021_dogan_akarca": "akarca_offshore",
        "nhess_2021_dogan_zeytineli_alacati": "alacati_offshore",
    }

    arrival_pairs: list[dict[str, Any]] = []
    runup_incompatible_pairs: list[dict[str, Any]] = []

    for s in surveys:
        sid = s["survey_record_id"]
        gid = survey_to_gauge.get(sid)
        if not gid or gid not in vg_by_id:
            continue
        vg = vg_by_id[gid]
        obs_arr = s.get("observed_arrival_min")
        mod_arr = vg.get("first_arrival_1cm_threshold_min")
        kin_tt = tt_by_id.get(gid)
        arrival_pairs.append(
            {
                "pair_id": f"samos2020_arr_{gid}",
                "event_id": "us7000c7y0_2020_samos_izmir",
                "survey_record_id": sid,
                "gauge_id": gid,
                "observed": obs_arr,
                "modeled": mod_arr,
                "kinematic_travel_time_min": kin_tt,
                "measurement_type_compatible": True,  # Both arrival time in minutes (exploratory offshore-to-shoreline)
                "datum_compatible": True,  # Arrival time is datum-independent
                "sea_connectivity_verified": True,
                "uncertainty_note": "Eyewitness/CCTV coastal arrival vs offshore 1 cm LSWE threshold; shallow nearshore lag not resolved.",
            }
        )
        # Explicitly mark overland run-up vs offshore linear amplitude as INCOMPATIBLE!
        runup_incompatible_pairs.append(
            {
                "pair_id": f"samos2020_runup_{gid}",
                "observed": s.get("runup_m"),
                "modeled": vg.get("max_amplitude_m"),
                "measurement_type_compatible": False,  # Overland run-up != offshore linear amplitude!
                "datum_compatible": False,
                "sea_connectivity_verified": True,
            }
        )

    arrival_metrics = compute_compatible_verification_metrics(
        arrival_pairs, metric_domain="arrival_time_min_2020_samos_exploratory"
    )
    runup_metrics = compute_compatible_verification_metrics(
        runup_incompatible_pairs, metric_domain="runup_height_m_vs_offshore_lswe"
    )
    wave_height_metrics = compute_compatible_verification_metrics(
        [], metric_domain="independent_tide_gauge_wave_height_m"
    )
    inundation_iou_metrics = {
        "metric_domain": "inundation_extent_spatial_overlap_iou",
        "compatible_pair_count": 0,
        "status": "BLOCKED_INUNDATION_MODEL_BLOCKED_INPUTS",
        "iou": None,
        "spatial_overlap": None,
        "is_operational_validation": False,
    }

    verification_metrics = {
        "arrival_time_2020_samos_exploratory": arrival_metrics,
        "runup_validation": runup_metrics,
        "wave_height_validation": wave_height_metrics,
        "inundation_extent_iou": inundation_iou_metrics,
        "arrival_pairs_detail": arrival_pairs,
    }

    art_records = [
        _write_json(ART_DIR / "ts8_nine_class_verification.json", list(NINE_CLASS_VERIFICATION_PROTOCOL)),
        _write_json(ART_DIR / "ts8_verification_metrics.json", verification_metrics),
        _write_json(ART_DIR / "ts8_uncertainty_decomposition.json", list(ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION)),
        _write_json(ART_DIR / "ts8_ml_readiness_matrix.json", ML_TRAINING_READINESS_MATRIX),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts8.master_manifest.v1",
        "engine_version": VERIFICATION_ENGINE_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "external_transfer_bytes": 0,
        "arrival_time_exploratory_metrics": arrival_metrics,
        "runup_metrics_status": runup_metrics["status"],
        "inundation_iou_status": inundation_iou_metrics["status"],
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts8_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-8 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"2020 Samos arrival MAE={arrival_metrics['mae']} min (n={arrival_metrics['compatible_pair_count']}) | "
        f"Runup={runup_metrics['mae']} (NULL) | IoU={inundation_iou_metrics['iou']} (NULL) | "
        f"Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
