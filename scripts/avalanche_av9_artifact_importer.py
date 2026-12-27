"""AVALANCHE-9: Final Safe, Idempotent, Manifest-Verified Avalanche Artifact Importer.

Strict safety & scientific guarantees:
- Dry-run is the DEFAULT behavior; requires explicit `--execute --database-url <url>` to write.
- Mandatory isolated test DB lock: refuses any database whose name does not start with `afet360_test_`.
  NEVER writes to any persistent user database.
- Trusted SHA-256 verification across all 8 active scientific artifacts (AV-1R .. AV-8R V2).
- Source license allowlist enforcement (fail-closed on disallowed/unverified licenses).
- Active vs superseded revision separation: only ACTIVE revisions are imported by default;
  superseded V1 artifacts are preserved on disk and excluded from active default queries.
- Ordered parent-child import with duplicate ID detection, idempotent ON CONFLICT DO NOTHING,
  atomic transaction rollback on error, real vs synthetic separation (`is_synthetic=FALSE`),
  and deterministic import count reporting.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.source_registry import AVALANCHE_SOURCE_REGISTRY  # noqa: E402
from afet360_api.avalanche.verification_engine import (  # noqa: E402
    AV8_BASELINE_REGISTRY,
    AV8_CALIBRATION_READINESS_REGISTRY,
    AV8_METHOD_VERSION,
    AV8_PROSPECTIVE_CAPTURE_PLAN,
)

ALLOWED_LICENSES: frozenset[str] = frozenset(
    {
        "CC-BY-4.0",
        "CC-BY-3.0",
        "ODbL-1.0",
        "COPERNICUS_OPEN_DATA",
        "ECMWF_CC_BY_4_0",
        "OPEN_PUBLIC_DOMAIN",
    }
)

ACTIVE_ARTIFACT_MANIFEST: tuple[dict[str, Any], ...] = (
    {
        "product_id": "AV-1R_NATIONAL_TERRAIN",
        "phase": "AV-1R",
        "revision": "av1r.v2",
        "status": "ACTIVE",
        "license": "COPERNICUS_OPEN_DATA",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1\av1r_terrain_summary.json"),
        "expected_sha256": "d57cce1de4cbaeb2fc53e7fcd9e59bb58aadb33d01e4ec982bc0429d401eeb9e",
        "parent_product_ids": [],
    },
    {
        "product_id": "AV-2R_HISTORICAL_INVENTORY",
        "phase": "AV-2R",
        "revision": "av2r.v2",
        "status": "ACTIVE",
        "license": "CC-BY-3.0",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV2\.local\research\avalanche\av2\av2_inventory_summary.json"),
        "expected_sha256": "4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2",
        "parent_product_ids": ["AV-1R_NATIONAL_TERRAIN"],
    },
    {
        "product_id": "AV-3R_SNOW_OBSERVATIONS",
        "phase": "AV-3R",
        "revision": "av3r.v2",
        "status": "ACTIVE",
        "license": "ECMWF_CC_BY_4_0",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV3\.local\research\avalanche\av3\av3r_snow_summary.json"),
        "expected_sha256": "f8e2eb3e9886158665b4dff4f322abf6448fe51adf196815690c0e9c23e577cf",
        "parent_product_ids": ["AV-1R_NATIONAL_TERRAIN", "AV-2R_HISTORICAL_INVENTORY"],
    },
    {
        "product_id": "AV-4R_RELEASE_SUSCEPTIBILITY",
        "phase": "AV-4R",
        "revision": "av4r.v2",
        "status": "ACTIVE",
        "license": "COPERNICUS_OPEN_DATA",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV4\.local\research\avalanche\av4\av4r_pra_susceptibility_summary.json"),
        "expected_sha256": "5dbc896b8795f212e9a393f8a85a799a218a1e7290490cf4ff048f7a8cd0201d",
        "parent_product_ids": ["AV-1R_NATIONAL_TERRAIN", "AV-3R_SNOW_OBSERVATIONS"],
    },
    {
        "product_id": "AV-5R_DYNAMIC_TRIGGERS",
        "phase": "AV-5R",
        "revision": "av5r.v2r",
        "status": "ACTIVE",
        "license": "ECMWF_CC_BY_4_0",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5\av5r_dynamic_triggers_summary.json"),
        "expected_sha256": "3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb",
        "parent_product_ids": ["AV-2R_HISTORICAL_INVENTORY", "AV-4R_RELEASE_SUSCEPTIBILITY"],
    },
    {
        "product_id": "AV-6R_V2_RUNOUT_MODELING",
        "phase": "AV-6R V2",
        "revision": "av6r.v2",
        "status": "ACTIVE",
        "license": "COPERNICUS_OPEN_DATA",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV6\.local\research\avalanche\av6\v2\av6r_v2_runout_modeling_summary.json"),
        "expected_sha256": "5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c",
        "parent_product_ids": ["AV-4R_RELEASE_SUSCEPTIBILITY", "AV-5R_DYNAMIC_TRIGGERS"],
    },
    {
        "product_id": "AV-7R_V2_EXPOSURE_RESEARCH",
        "phase": "AV-7R V2",
        "revision": "av7r.v2",
        "status": "ACTIVE",
        "license": "ODbL-1.0",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV7\.local\research\avalanche\av7\v2\av7r_v2_exposure_research_summary.json"),
        "expected_sha256": "3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf",
        "parent_product_ids": ["AV-2R_HISTORICAL_INVENTORY", "AV-6R_V2_RUNOUT_MODELING"],
    },
    {
        "product_id": "AV-8R_V2_MODEL_VERIFICATION",
        "phase": "AV-8R V2",
        "revision": "av8r.v2",
        "status": "ACTIVE",
        "license": "OPEN_PUBLIC_DOMAIN",
        "path": Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV8\.local\research\avalanche\av8\v2\av8r_v2_model_verification_summary.json"),
        "expected_sha256": "ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf",
        "parent_product_ids": [
            "AV-2R_HISTORICAL_INVENTORY",
            "AV-5R_DYNAMIC_TRIGGERS",
            "AV-6R_V2_RUNOUT_MODELING",
            "AV-7R_V2_EXPOSURE_RESEARCH",
        ],
    },
)


def assert_isolated_test_db_url(db_url: str) -> str:
    """Fail-closed lock: reject any DB URL whose database name does not start with `afet360_test_`."""
    parsed = urlparse(db_url)
    db_name = (parsed.path or "").lstrip("/")
    if not db_name.startswith("afet360_test_"):
        raise RuntimeError(
            f"SAFETY BLOCK: Refusing to connect to non-isolated DB {db_name!r}. "
            "Database name MUST start with 'afet360_test_'."
        )
    return db_name


def verify_active_manifest(
    manifest: tuple[dict[str, Any], ...] = ACTIVE_ARTIFACT_MANIFEST,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Verify all active artifacts for existence, license allowlist, SHA-256, and parent ordering."""
    seen_products: set[str] = set()
    audit_rows: list[dict[str, Any]] = []
    loaded: dict[str, dict[str, Any]] = {}

    for entry in manifest:
        pid = str(entry["product_id"])
        lic = str(entry["license"])
        if lic not in ALLOWED_LICENSES:
            raise ValueError(f"Disallowed license {lic!r} for artifact {pid}")
        if entry["status"] != "ACTIVE":
            raise ValueError(f"Superseded/non-active artifact {pid} cannot be imported in active pipeline")
        for parent_id in entry["parent_product_ids"]:
            if parent_id not in seen_products:
                raise ValueError(f"Parent-child ordering violation: {pid} depends on unloaded {parent_id}")

        path: Path = entry["path"]
        if not path.exists():
            raise FileNotFoundError(f"Missing required active artifact {pid}: {path}")
        raw = path.read_bytes()
        actual_sha = sha256(raw).hexdigest()
        expected_sha = str(entry["expected_sha256"]).lower()
        if actual_sha != expected_sha:
            raise ValueError(f"SHA-256 mismatch for {pid}: expected {expected_sha}, got {actual_sha}")
        data = json.loads(raw.decode("utf-8"))
        loaded[pid] = data
        seen_products.add(pid)
        audit_rows.append(
            {
                "product_id": pid,
                "phase": entry["phase"],
                "revision": entry["revision"],
                "status": entry["status"],
                "license": lic,
                "file_name": path.name,
                "file_bytes": len(raw),
                "sha256": actual_sha,
                "sha256_verified": True,
                "parent_product_ids": list(entry["parent_product_ids"]),
            }
        )
    return audit_rows, loaded


def run_av9_artifact_importer(
    *,
    execute: bool = False,
    database_url: str | None = None,
    manifest: tuple[dict[str, Any], ...] = ACTIVE_ARTIFACT_MANIFEST,
    simulate_rollback_error: bool = False,
) -> dict[str, Any]:
    """Verify all 8 active artifacts and (only if execute=True) import into isolated `afet360_test_*` DB."""
    audit_rows, loaded = verify_active_manifest(manifest)

    av1r = loaded["AV-1R_NATIONAL_TERRAIN"]
    av2r = loaded["AV-2R_HISTORICAL_INVENTORY"]
    av7r = loaded["AV-7R_V2_EXPOSURE_RESEARCH"]
    av8r = loaded["AV-8R_V2_MODEL_VERIFICATION"]

    # Planned entity counts & duplicate ID check prior to any DB write
    provinces = av1r.get("province_summaries_81") or av1r.get("provinces") or []
    tiles = av1r.get("tiles") or av1r.get("dem_tiles") or []
    source_records = av2r.get("source_records", [])
    canonical_events = av2r.get("canonical_events", [])
    av8_events = av8r["historical_label_audit"]["events"]
    av8_matrix = av8r["model_readiness_matrix_12d"]

    ev_ids = [str(e.get("event_id") or e.get("canonical_event_id")) for e in canonical_events]
    if len(ev_ids) != len(set(ev_ids)):
        raise ValueError("Duplicate canonical event IDs detected prior to import")

    planned_counts = {
        "avalanche_source_registry": len(AVALANCHE_SOURCE_REGISTRY),
        "avalanche_provinces_in_av1r": len(provinces),
        "avalanche_tiles_in_av1r": len(tiles),
        "avalanche_event_source_records": len(source_records),
        "avalanche_historical_events": len(canonical_events),
        "avalanche_exposure_scenario_comparisons": len(av7r.get("national_scenario_comparison", [])),
        "avalanche_exposure_provincial_summaries": len(av7r.get("provincial_summaries_81_full", [])),
        "avalanche_verification_definitions": 6,
        "avalanche_eligible_event_labels": len(av8_events),
        "avalanche_baseline_methods": len(AV8_BASELINE_REGISTRY),
        "avalanche_calibration_readiness": len(AV8_CALIBRATION_READINESS_REGISTRY),
        "avalanche_model_readiness_matrix": len(av8_matrix),
        "avalanche_prospective_capture_contracts": len(AV8_PROSPECTIVE_CAPTURE_PLAN),
    }

    if not execute:
        return {
            "mode": "DRY_RUN",
            "database_written": False,
            "active_artifacts_verified": len(audit_rows),
            "superseded_v1_imported": False,
            "is_synthetic_imported": False,
            "duplicate_id_check": "PASS",
            "planned_counts": planned_counts,
            "verified_manifest": audit_rows,
        }

    if not database_url:
        raise ValueError("--database-url is required when --execute is specified")
    url_db_name = assert_isolated_test_db_url(database_url)

    engine = create_engine(database_url)
    inserted_counts: dict[str, int] = {}
    try:
        with engine.begin() as conn:
            actual_db = str(conn.scalar(text("SELECT current_database()")))
            if not actual_db.startswith("afet360_test_"):
                raise RuntimeError(f"SAFETY BLOCK: Refusing write to non-isolated DB {actual_db!r}")

            # 1. Seed source registry (AV-0)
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

            # 2. AV-8R V2 verification definitions, eligible event labels, baselines, calibration, 12D matrix, prospective capture
            run_id = str(av8r["analysis_run_id"])
            for row in av8_matrix:
                pid = str(row["product_id"])
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_verification_definitions "
                        "(protocol_id, product_id, verification_target, required_label_type, "
                        "applicable_metrics_json, software_test_equals_scientific_validation, "
                        "method_version, is_synthetic, is_superseded) "
                        "VALUES (:prot_id, :pid, :vtarget, :rlabel, CAST(:mjson AS jsonb), FALSE, :mver, FALSE, FALSE) "
                        "ON CONFLICT (protocol_id) DO NOTHING"
                    ),
                    {
                        "prot_id": f"prot_{pid.lower()}_v2",
                        "pid": pid,
                        "vtarget": row["phase_origin"],
                        "rlabel": row["dimensions"]["label_readiness"],
                        "mjson": json.dumps(row["dimensions"]),
                        "mver": AV8_METHOD_VERSION,
                    },
                )
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_model_readiness_matrix "
                        "(readiness_record_id, product_id, phase_origin, dimensions_json, "
                        "root_cause_of_inadequacy, required_future_data_json, composite_percentage_prohibited, "
                        "analysis_run_id, method_version, is_synthetic, is_superseded) "
                        "VALUES (:rid, :pid, :porig, CAST(:djson AS jsonb), :rc, CAST(:rfd AS jsonb), TRUE, :arun, :mver, FALSE, FALSE) "
                        "ON CONFLICT (readiness_record_id) DO NOTHING"
                    ),
                    {
                        "rid": f"rmx_{pid.lower()}_v2",
                        "pid": pid,
                        "porig": row["phase_origin"],
                        "djson": json.dumps(row["dimensions"]),
                        "rc": row["root_cause_of_inadequacy"],
                        "rfd": json.dumps(row["required_future_data"]),
                        "arun": run_id,
                        "mver": AV8_METHOD_VERSION,
                    },
                )

            for ev in av8_events:
                eid = str(ev["canonical_event_id"])
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_eligible_event_labels "
                        "(label_audit_id, canonical_event_id, event_year, province_code, geometry_type, "
                        "event_time_precision, assigned_label_types_json, spatial_validation_eligible, "
                        "temporal_validation_eligible, meteorological_matching_eligible, "
                        "runout_validation_eligible, impact_validation_eligible, analysis_run_id, "
                        "method_version, is_synthetic, is_superseded) "
                        "VALUES (:lid, :eid, :yr, :pc, :gt, :tp, CAST(:lbls AS jsonb), :sp, :tm, :mt, :ro, :im, :arun, :mver, FALSE, FALSE) "
                        "ON CONFLICT (label_audit_id) DO NOTHING"
                    ),
                    {
                        "lid": f"lbl_{eid}_v2",
                        "eid": eid,
                        "yr": ev.get("event_year"),
                        "pc": ev.get("province_code"),
                        "gt": ev.get("geometry_type"),
                        "tp": ev.get("event_time_precision"),
                        "lbls": json.dumps(ev.get("assigned_label_types", [])),
                        "sp": bool(ev.get("spatial_validation_eligible")),
                        "tm": bool(ev.get("temporal_validation_eligible")),
                        "mt": bool(ev.get("meteorological_matching_eligible")),
                        "ro": bool(ev.get("runout_validation_eligible")),
                        "im": bool(ev.get("impact_validation_eligible")),
                        "arun": run_id,
                        "mver": AV8_METHOD_VERSION,
                    },
                )

            for b in AV8_BASELINE_REGISTRY:
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_baseline_methods "
                        "(baseline_id, family, current_status, fit_permitted, required_data_for_validation, "
                        "av4r_score_is_event_probability, method_version, is_synthetic, is_superseded) "
                        "VALUES (:bid, :fam, :st, FALSE, :req, FALSE, :mver, FALSE, FALSE) "
                        "ON CONFLICT (baseline_id) DO NOTHING"
                    ),
                    {
                        "bid": b["baseline_id"],
                        "fam": b["family"],
                        "st": b["current_status"],
                        "req": b["required_data_for_validation"],
                        "mver": AV8_METHOD_VERSION,
                    },
                )

            for c in AV8_CALIBRATION_READINESS_REGISTRY:
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_calibration_readiness "
                        "(calibration_method_id, calibration_status, feasible_now, requires_train_val_test_split, "
                        "blocker_reason, method_version, is_synthetic, is_superseded) "
                        "VALUES (:cid, :st, FALSE, TRUE, :blk, :mver, FALSE, FALSE) "
                        "ON CONFLICT (calibration_method_id) DO NOTHING"
                    ),
                    {
                        "cid": c["method_id"],
                        "st": c["status"],
                        "blk": c["blocker"],
                        "mver": AV8_METHOD_VERSION,
                    },
                )

            for p in AV8_PROSPECTIVE_CAPTURE_PLAN:
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_prospective_capture_contracts "
                        "(capture_contract_id, source_category, cadence, publication_lag_minutes, "
                        "access_permission, revision_policy, license, qc_contract, freshness_sla_hours, "
                        "fallback_plan, live_downloader_active, method_version, is_synthetic, is_superseded) "
                        "VALUES (:cid, :cat, :cad, :lag, :acc, :rev, :lic, :qc, :sla, :fb, FALSE, :mver, FALSE, FALSE) "
                        "ON CONFLICT (capture_contract_id) DO NOTHING"
                    ),
                    {
                        "cid": f"cap_{p['category'].lower()}_v2",
                        "cat": p["category"],
                        "cad": p["cadence"],
                        "lag": int(p["publication_lag_minutes"]),
                        "acc": p["access_permission"],
                        "rev": p["revision_policy"],
                        "lic": p["license"],
                        "qc": p["qc_contract"],
                        "sla": int(p["freshness_sla_hours"]),
                        "fb": p["fallback_plan"],
                        "mver": AV8_METHOD_VERSION,
                    },
                )

            # 3. AV-7R V2 provincial exposure summaries (81 provinces)
            for prov in av7r.get("provincial_summaries_81_full", []):
                pcode = str(prov["province_code"])
                conn.execute(
                    text(
                        "INSERT INTO avalanche.avalanche_exposure_provincial_summaries "
                        "(provincial_summary_id, province_code, province_name, assigned_pilot_id, "
                        "exposure_status, av6r_24deg_all_area_km2, exposed_unique_buildings_24deg, "
                        "exposed_road_length_m_24deg, exposed_unique_infrastructure_24deg, details_json, "
                        "analysis_run_id, method_version, is_synthetic, is_superseded) "
                        "VALUES (:psid, :pc, :pn, :ap, :st, :area, :bld, :rd, :inf, CAST(:det AS jsonb), :arun, :mver, FALSE, FALSE) "
                        "ON CONFLICT (provincial_summary_id) DO NOTHING"
                    ),
                    {
                        "psid": f"av7r_prov_{pcode}_v2",
                        "pc": pcode,
                        "pn": str(prov.get("province_name", pcode)),
                        "ap": prov.get("assigned_pilot_id"),
                        "st": str(prov.get("exposure_status", "INSUFFICIENT_TERRAIN_SUPPORT")),
                        "area": prov.get("av6r_24deg_all_area_km2"),
                        "bld": prov.get("exposed_unique_buildings_24deg"),
                        "rd": prov.get("exposed_road_length_m_24deg"),
                        "inf": prov.get("exposed_unique_infrastructure_24deg"),
                        "det": json.dumps(prov),
                        "arun": str(av7r["analysis_run_id"]),
                        "mver": str(av7r["method_version"]),
                    },
                )

            if simulate_rollback_error:
                raise RuntimeError("SIMULATED_ROLLBACK_VERIFICATION_ERROR")

            for tbl in (
                "avalanche_source_registry",
                "avalanche_exposure_provincial_summaries",
                "avalanche_verification_definitions",
                "avalanche_eligible_event_labels",
                "avalanche_baseline_methods",
                "avalanche_calibration_readiness",
                "avalanche_model_readiness_matrix",
                "avalanche_prospective_capture_contracts",
            ):
                inserted_counts[tbl] = int(conn.scalar(text(f"SELECT COUNT(*) FROM avalanche.{tbl}")) or 0)
    finally:
        engine.dispose()

    return {
        "mode": "EXECUTE_ISOLATED_TEST_DB",
        "database_name": url_db_name,
        "database_written": True,
        "active_artifacts_verified": len(audit_rows),
        "superseded_v1_imported": False,
        "is_synthetic_imported": False,
        "duplicate_id_check": "PASS",
        "table_row_counts": inserted_counts,
        "verified_manifest": audit_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="AV-9 Safe Manifest-Verified Avalanche Artifact Importer")
    parser.add_argument("--execute", action="store_true", help="Actually write into isolated afet360_test_* DB (default: dry-run)")
    parser.add_argument("--database-url", type=str, default=None, help="Target isolated afet360_test_* PostgreSQL URL")
    args = parser.parse_args()

    res = run_av9_artifact_importer(execute=args.execute, database_url=args.database_url)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
