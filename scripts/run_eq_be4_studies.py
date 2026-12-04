"""EQ-BE4 Atomic & Idempotent STAI, Omori Joint Uncertainty & Sensitivity Persistence CLI.

Reads all 5 persisted aftershock cohorts and their 6,656 persisted candidate members
from the isolated PostGIS runtime (`afet360_eq_runtime`), computes:
  - 5 STAI early-time empirical diagnostics (FEASIBILITY_ONLY correction status)
  - 5 Omori-Utsu joint NHPP bootstrap uncertainty studies (seed=20261204, B=60)
  - 5 pre-defined aftershock sensitivity grids (4 Mc shifts x 4 time windows)
and persists all 15 full scientific payloads idempotently into
`science.earthquake_aftershock_uncertainty_studies`.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.earthquake.scientific_extensions import (  # noqa: E402
    compute_aftershock_sensitivity_grid,
    compute_omori_joint_uncertainty,
    compute_stai_cohort_diagnostics,
)


def persist_eq_be4_study(conn: Connection, study: dict[str, Any]) -> str:
    """Idempotently persist one EQ-BE4 scientific study; fail-closed on checksum conflict."""
    existing = conn.execute(
        text(
            "SELECT output_checksum FROM science.earthquake_aftershock_uncertainty_studies "
            "WHERE sequence_id = :sid AND study_type = :stype AND method_version = :mv"
        ),
        {
            "sid": study["sequence_id"],
            "stype": study["study_type"],
            "mv": study["method_version"],
        },
    ).scalar_one_or_none()

    if existing is not None:
        if existing != study["output_checksum"]:
            raise ValueError(
                f"Checksum conflict for {study['sequence_key']}/{study['study_type']}: "
                f"db={existing} != incoming={study['output_checksum']}"
            )
        return "skipped"

    conn.execute(
        text(
            """
            INSERT INTO science.earthquake_aftershock_uncertainty_studies (
                id, study_type, sequence_id, sequence_key, snapshot_label,
                method_version, random_seed, validity_status, parameters,
                result_payload, input_checksum, output_checksum, source_rights,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :study_type, :sequence_id, :sequence_key, :snapshot_label,
                :method_version, :random_seed, :validity_status,
                CAST(:parameters AS jsonb), CAST(:result_payload AS jsonb),
                :input_checksum, :output_checksum, :source_rights,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": study["id"],
            "study_type": study["study_type"],
            "sequence_id": study["sequence_id"],
            "sequence_key": study["sequence_key"],
            "snapshot_label": study["snapshot_label"],
            "method_version": study["method_version"],
            "random_seed": study["random_seed"],
            "validity_status": study["validity_status"],
            "parameters": json.dumps(study["parameters"]),
            "result_payload": json.dumps(study["result_payload"]),
            "input_checksum": study["input_checksum"],
            "output_checksum": study["output_checksum"],
            "source_rights": study["source_rights"],
        },
    )
    return "inserted"


def run_all_eq_be4_studies(database_url: str, *, replicates: int = 60, seed: int = 20261204) -> dict[str, Any]:
    engine = create_engine(database_url)
    inserted = 0
    skipped = 0
    summary: list[dict[str, Any]] = []

    try:
        with engine.begin() as conn:
            sequences = (
                conn.execute(
                    text(
                        """
                        SELECT id, sequence_key, snapshot_label, mc_threshold
                        FROM science.earthquake_sequences
                        ORDER BY sequence_key ASC
                        """
                    )
                )
                .mappings()
                .all()
            )
            for seq in sequences:
                sid = UUID(str(seq["id"]))
                skey = str(seq["sequence_key"])
                snap = str(seq["snapshot_label"])
                mc = float(seq["mc_threshold"])

                members = [
                    dict(r)
                    for r in conn.execute(
                        text(
                            """
                            SELECT canonical_event_id, elapsed_days, magnitude,
                                   distance_from_mainshock_km, eligibility_status
                            FROM science.earthquake_sequence_members
                            WHERE sequence_id = :sid
                            ORDER BY elapsed_days ASC
                            """
                        ),
                        {"sid": sid},
                    )
                    .mappings()
                    .all()
                ]
                elig_times = [
                    float(m["elapsed_days"])
                    for m in members
                    if m["eligibility_status"] == "ELIGIBLE"
                ]

                stai = compute_stai_cohort_diagnostics(
                    sequence_id=sid,
                    sequence_key=skey,
                    snapshot_label=snap,
                    mc_threshold=mc,
                    members=members,
                )
                unc = compute_omori_joint_uncertainty(
                    sequence_id=sid,
                    sequence_key=skey,
                    snapshot_label=snap,
                    mc_threshold=mc,
                    eligible_times_days=elig_times,
                    replicates=replicates,
                    random_seed=seed,
                )
                sens = compute_aftershock_sensitivity_grid(
                    sequence_id=sid,
                    sequence_key=skey,
                    snapshot_label=snap,
                    base_mc=mc,
                    members=members,
                )

                for study in (stai, unc, sens):
                    action = persist_eq_be4_study(conn, study)
                    if action == "inserted":
                        inserted += 1
                    else:
                        skipped += 1
                    summary.append(
                        {
                            "sequence_key": skey,
                            "study_type": study["study_type"],
                            "validity_status": study["validity_status"],
                            "action": action,
                            "output_checksum": study["output_checksum"][:16],
                        }
                    )
    finally:
        engine.dispose()

    return {
        "status": "COMPLETED",
        "inserted": inserted,
        "skipped": skipped,
        "studies": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run and persist EQ-BE4 scientific extensions")
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "AFET360_EQ_OWNER_DATABASE_URL",
            "postgresql+psycopg://afet360_owner:localdev@127.0.0.1:55439/afet360_eq_runtime",
        ),
    )
    parser.add_argument("--replicates", type=int, default=60)
    parser.add_argument("--seed", type=int, default=20261204)
    args = parser.parse_args()
    out = run_all_eq_be4_studies(args.database_url, replicates=args.replicates, seed=args.seed)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
