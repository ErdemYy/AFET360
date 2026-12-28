"""EQ-BE1 Persistent Scientific Archive & Atomic/Idempotent Recovery Protocol.

Strict scientific and operational guarantees:
- Separates VERIFIED_ARCHIVE_SUMMARY_ONLY from full restorable scientific payloads.
- Enforces schema version, SHA-256 payload checksum, run identity, snapshot identity,
  and source-rights (ISC LOCAL_RESEARCH_ONLY / PUBLIC_SERVING_FAIL_CLOSED_REQUIRED)
  before any database persistence.
- Fail-closed on identity conflicts (same run_id with different checksum): NEVER
  silently overwrites existing persisted scientific records.
- Supports dependency-ordered, atomic, idempotent import and interrupted-import resume.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import Field, StrictBool, StrictStr
from sqlalchemy import Connection, text

from afet360_api.science.common import Contract

RECOVERY_BUNDLE_SCHEMA_VERSION = "eq_be1.scientific_archive_bundle.v1"

ALLOWED_LOCAL_RESEARCH_RIGHTS = frozenset(
    {
        "LOCAL_RESEARCH_ONLY",
        "OPEN_CC_BY_4_0",
        "OPEN_CC_BY_SA_4_0",
        "PUBLIC_DOMAIN_USGS_AUTHORED",
        "METADATA_VERIFIED_CC_BY_4_0",
    }
)

DEPENDENCY_STAGE_ORDER: dict[str, int] = {
    "ANALYSIS_RUN": 10,
    "CLUSTERING_RUN": 20,
    "CLUSTER_STABILITY": 30,
    "DENSITY_RUN": 40,
    "SPATIAL_STUDY": 50,
    "SEQUENCE": 60,
    "DECLUSTERING_RUN": 70,
    "AFTERSHOCK_MODEL": 80,
    "MODEL_EVALUATION": 90,
    "HAZARD_RECORD": 100,
}

# Mapping from artifact_type to (table_name, id_column, checksum_column) for conflict checks
_ARTIFACT_DB_IDENTITY: dict[str, tuple[str, str, str]] = {
    "ANALYSIS_RUN": ("earthquake_analysis_runs", "id", "output_checksum"),
    "CLUSTERING_RUN": ("earthquake_clustering_runs", "id", "output_checksum"),
    "CLUSTER_STABILITY": (
        "earthquake_cluster_stability_results",
        "id",
        "reference_run_id::text",
    ),
    "DENSITY_RUN": ("earthquake_density_runs", "id", "output_checksum"),
    "SPATIAL_STUDY": (
        "earthquake_spatial_statistics_studies",
        "id",
        "input_checksum",
    ),
    "SEQUENCE": ("earthquake_sequences", "id", "input_checksum"),
    "DECLUSTERING_RUN": ("earthquake_declustering_runs", "id", "output_checksum"),
    "AFTERSHOCK_MODEL": ("earthquake_aftershock_model_runs", "id", "input_checksum"),
    "MODEL_EVALUATION": ("earthquake_model_evaluations", "id", "input_checksum"),
    "HAZARD_RECORD": ("earthquake_hazard_research_records", "id", "input_checksum"),
}


class RecoveryClassification(StrEnum):
    EXACT_PAYLOAD_AVAILABLE = "EXACT_PAYLOAD_AVAILABLE"
    VERIFIED_ARCHIVE_SUMMARY_ONLY = "VERIFIED_ARCHIVE_SUMMARY_ONLY"
    REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT = "REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT"
    INCOMPATIBLE_SCHEMA = "INCOMPATIBLE_SCHEMA"
    IDENTITY_MISMATCH = "IDENTITY_MISMATCH"
    MISSING_ARTIFACT = "MISSING_ARTIFACT"
    SOURCE_RIGHTS_BLOCKED = "SOURCE_RIGHTS_BLOCKED"


class RecoveryProtocolError(ValueError):
    """Base fail-closed error for scientific archive recovery."""


class IncompatibleSchemaError(RecoveryProtocolError):
    """Raised when an artifact or bundle schema version is incompatible."""


class ScientificChecksumMismatchError(RecoveryProtocolError):
    """Raised when payload SHA-256 or scientific checksum does not match."""


class RunIdentityMismatchError(RecoveryProtocolError):
    """Raised when envelope run_id disagrees with embedded payload run identity."""


class SnapshotMismatchError(RecoveryProtocolError):
    """Raised when envelope snapshot_label disagrees with payload or expected snapshot."""


class MissingScientificPayloadError(RecoveryProtocolError):
    """Raised when an artifact is summary-only or missing required payload fields."""


class SourceRightsBlockedError(RecoveryProtocolError):
    """Raised when an artifact violates ISC fail-closed or public-serving restrictions."""


class IdentityConflictError(RecoveryProtocolError):
    """Raised when a DB record shares an ID with a different scientific checksum."""


ArtifactType = Literal[
    "ANALYSIS_RUN",
    "CLUSTERING_RUN",
    "CLUSTER_STABILITY",
    "DENSITY_RUN",
    "SPATIAL_STUDY",
    "SEQUENCE",
    "DECLUSTERING_RUN",
    "AFTERSHOCK_MODEL",
    "MODEL_EVALUATION",
    "HAZARD_RECORD",
]


class ScientificArtifactMetadata(Contract):
    artifact_id: UUID
    artifact_type: ArtifactType
    run_id: UUID
    method_version: StrictStr
    snapshot_label: StrictStr
    aoi_code: StrictStr
    exact_input_identities: tuple[StrictStr, ...] = ()
    parameters: dict[str, Any] = Field(default_factory=dict)
    output_checksum: StrictStr
    source_rights: StrictStr = "LOCAL_RESEARCH_ONLY"
    public_serving_policy: Literal[
        "PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "OPEN_WITH_ATTRIBUTION",
    ] = "PUBLIC_SERVING_FAIL_CLOSED_REQUIRED"
    isc_derived: StrictBool = True
    schema_version: StrictStr = RECOVERY_BUNDLE_SCHEMA_VERSION
    recovery_mode: Literal[
        "EXACT_ARTIFACT_RECOVERY",
        "REPRODUCIBLE_LOCAL_RECOMPUTATION",
    ] = "REPRODUCIBLE_LOCAL_RECOMPUTATION"
    provenance: StrictStr
    created_at: datetime


class RestorableArtifactEnvelope(Contract):
    metadata: ScientificArtifactMetadata
    is_summary_only: StrictBool = False
    payload: dict[str, Any]
    payload_sha256: StrictStr


class ScientificArchiveBundle(Contract):
    schema_version: StrictStr = RECOVERY_BUNDLE_SCHEMA_VERSION
    bundle_id: UUID
    generated_at: datetime
    git_head: StrictStr
    source_rights_policy: StrictStr = (
        "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED"
    )
    artifacts: tuple[RestorableArtifactEnvelope, ...]
    bundle_sha256: StrictStr


def compute_canonical_sha256(obj: Any) -> str:
    """Compute deterministic canonical JSON SHA-256 hex digest."""
    encoded = json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return sha256(encoded).hexdigest()


def build_artifact_envelope(
    *,
    artifact_type: ArtifactType,
    run_id: UUID,
    method_version: str,
    snapshot_label: str,
    aoi_code: str,
    exact_input_identities: tuple[str, ...],
    parameters: dict[str, Any],
    output_checksum: str,
    payload: dict[str, Any],
    provenance: str,
    recovery_mode: Literal[
        "EXACT_ARTIFACT_RECOVERY",
        "REPRODUCIBLE_LOCAL_RECOMPUTATION",
    ] = "REPRODUCIBLE_LOCAL_RECOMPUTATION",
    source_rights: str = "LOCAL_RESEARCH_ONLY",
    public_serving_policy: Literal[
        "PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "OPEN_WITH_ATTRIBUTION",
    ] = "PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    isc_derived: bool = True,
    is_summary_only: bool = False,
) -> RestorableArtifactEnvelope:
    payload_sha = compute_canonical_sha256(payload)
    artifact_id = uuid5(
        NAMESPACE_URL, f"afet360:eq_be1:{artifact_type}:{run_id}:{payload_sha[:16]}"
    )
    meta = ScientificArtifactMetadata(
        artifact_id=artifact_id,
        artifact_type=artifact_type,
        run_id=run_id,
        method_version=method_version,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        exact_input_identities=exact_input_identities,
        parameters=parameters,
        output_checksum=output_checksum,
        source_rights=source_rights,
        public_serving_policy=public_serving_policy,
        isc_derived=isc_derived,
        schema_version=RECOVERY_BUNDLE_SCHEMA_VERSION,
        recovery_mode=recovery_mode,
        provenance=provenance,
        created_at=datetime.now(UTC),
    )
    return RestorableArtifactEnvelope(
        metadata=meta,
        is_summary_only=is_summary_only,
        payload=payload,
        payload_sha256=payload_sha,
    )


def _extract_payload_run_id(artifact_type: str, payload: dict[str, Any]) -> str | None:
    if artifact_type == "ANALYSIS_RUN":
        run = payload.get("run", payload)
        return str(run.get("run_id")) if run.get("run_id") is not None else None
    if artifact_type == "CLUSTERING_RUN":
        return str(payload.get("run_id")) if payload.get("run_id") is not None else None
    if artifact_type == "CLUSTER_STABILITY":
        return (
            str(payload.get("stability_id"))
            if payload.get("stability_id") is not None
            else None
        )
    if artifact_type == "DENSITY_RUN":
        return str(payload.get("run_id")) if payload.get("run_id") is not None else None
    if artifact_type == "SPATIAL_STUDY":
        val = payload.get("study_id") or payload.get("run_id")
        return str(val) if val is not None else None
    if artifact_type == "SEQUENCE":
        return (
            str(payload.get("sequence_id"))
            if payload.get("sequence_id") is not None
            else None
        )
    if artifact_type == "DECLUSTERING_RUN":
        return str(payload.get("run_id")) if payload.get("run_id") is not None else None
    if artifact_type == "AFTERSHOCK_MODEL":
        val = payload.get("run_id") or payload.get("result_id")
        return str(val) if val is not None else None
    if artifact_type == "MODEL_EVALUATION":
        return (
            str(payload.get("evaluation_id"))
            if payload.get("evaluation_id") is not None
            else None
        )
    if artifact_type == "HAZARD_RECORD":
        val = (
            payload.get("scenario_id")
            or payload.get("dataset_id")
            or payload.get("curve_id")
        )
        return str(val) if val is not None else None
    return None


def _extract_payload_snapshot(
    artifact_type: str, payload: dict[str, Any]
) -> str | None:
    if artifact_type == "ANALYSIS_RUN":
        run = payload.get("run", payload)
        cohort = run.get("cohort", {})
        val = cohort.get("snapshot_label")
        return str(val) if val is not None else None
    if artifact_type == "SPATIAL_STUDY":
        val = payload.get("snapshot_label") or payload.get("catalogue_snapshot_label")
        return str(val) if val is not None else None
    if artifact_type == "HAZARD_RECORD":
        val = payload.get("source_provenance") or payload.get("dataset_key")
        return str(val) if val is not None else None
    val = payload.get("snapshot_label")
    return str(val) if val is not None else None


def validate_artifact_envelope(
    envelope: RestorableArtifactEnvelope,
    *,
    expected_snapshot: str | None = None,
    allow_public_serving: bool = False,
) -> None:
    """Fail-closed validation of schema, checksum, identity, rights, and domain semantics."""
    meta = envelope.metadata

    # 1. Schema version check
    if meta.schema_version != RECOVERY_BUNDLE_SCHEMA_VERSION:
        raise IncompatibleSchemaError(
            f"Incompatible artifact schema_version={meta.schema_version!r}; "
            f"expected {RECOVERY_BUNDLE_SCHEMA_VERSION!r}"
        )

    # 2. Summary-only / missing payload check
    if envelope.is_summary_only or not envelope.payload:
        raise MissingScientificPayloadError(
            f"Artifact {meta.artifact_type}/{meta.run_id} is summary-only or has empty payload"
        )

    # 3. Source rights & ISC fail-closed check
    if meta.source_rights not in ALLOWED_LOCAL_RESEARCH_RIGHTS:
        raise SourceRightsBlockedError(
            f"Source rights {meta.source_rights!r} blocked for artifact {meta.run_id}"
        )
    if (
        meta.isc_derived
        and meta.public_serving_policy != "PUBLIC_SERVING_FAIL_CLOSED_REQUIRED"
    ):
        raise SourceRightsBlockedError(
            f"ISC-derived artifact {meta.run_id} must declare PUBLIC_SERVING_FAIL_CLOSED_REQUIRED"
        )
    if allow_public_serving and meta.isc_derived:
        raise SourceRightsBlockedError(
            f"Refusing public serving of ISC-derived artifact {meta.run_id} (LOCAL_RESEARCH_ONLY)"
        )

    # 4. Payload SHA-256 verification
    actual_sha = compute_canonical_sha256(envelope.payload)
    if actual_sha != envelope.payload_sha256:
        raise ScientificChecksumMismatchError(
            f"Payload SHA-256 mismatch for {meta.artifact_type}/{meta.run_id}: "
            f"expected {envelope.payload_sha256}, computed {actual_sha}"
        )

    # 5. Run identity verification
    payload_run_id = _extract_payload_run_id(meta.artifact_type, envelope.payload)
    if payload_run_id is None or payload_run_id != str(meta.run_id):
        raise RunIdentityMismatchError(
            f"Run identity mismatch for {meta.artifact_type}: "
            f"metadata.run_id={meta.run_id} != payload={payload_run_id}"
        )

    # 6. Snapshot identity verification
    payload_snap = _extract_payload_snapshot(meta.artifact_type, envelope.payload)
    if (
        meta.artifact_type not in {"CLUSTER_STABILITY", "HAZARD_RECORD"}
        and payload_snap is not None
        and payload_snap != meta.snapshot_label
    ):
        raise SnapshotMismatchError(
            f"Snapshot mismatch for {meta.artifact_type}/{meta.run_id}: "
            f"metadata={meta.snapshot_label!r} != payload={payload_snap!r}"
        )
    if expected_snapshot is not None and meta.snapshot_label != expected_snapshot:
        raise SnapshotMismatchError(
            f"Snapshot mismatch for {meta.artifact_type}/{meta.run_id}: "
            f"expected={expected_snapshot!r} != metadata={meta.snapshot_label!r}"
        )

    # 7. Domain-specific scientific contract checks
    if meta.artifact_type == "CLUSTERING_RUN":
        clusters = envelope.payload.get("clusters", [])
        memberships = envelope.payload.get("memberships", [])
        event_count = envelope.payload.get("event_count")
        noise_count = envelope.payload.get("noise_count")
        cluster_count = envelope.payload.get("cluster_count")
        if cluster_count != len(clusters):
            raise MissingScientificPayloadError(
                f"Clustering run {meta.run_id} cluster_count={cluster_count} != len(clusters)={len(clusters)}"
            )
        if event_count != len(memberships):
            raise MissingScientificPayloadError(
                f"Clustering run {meta.run_id} event_count={event_count} != len(memberships)={len(memberships)}"
            )
        seen_events: set[str] = set()
        actual_noise = 0
        for m in memberships:
            ev_id = str(m.get("event_id", ""))
            if ev_id in seen_events:
                raise IdentityConflictError(
                    f"Duplicate cluster membership for event_id={ev_id} in run {meta.run_id}"
                )
            seen_events.add(ev_id)
            if m.get("is_noise") is True:
                actual_noise += 1
        if noise_count != actual_noise:
            raise ScientificChecksumMismatchError(
                f"Clustering run {meta.run_id} noise_count={noise_count} != actual_noise={actual_noise}"
            )

    if meta.artifact_type == "MODEL_EVALUATION":
        if (
            envelope.payload.get("etas_evaluation_semantics")
            != "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"
        ):
            raise IncompatibleSchemaError(
                f"Evaluation {meta.run_id} missing required etas_evaluation_semantics="
                "'CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD'"
            )
        if envelope.payload.get("fixed_origin_multistep_forecast") is not False:
            raise IncompatibleSchemaError(
                f"Evaluation {meta.run_id} must declare fixed_origin_multistep_forecast=False"
            )
        if envelope.payload.get("as_of_eligible") is not False:
            raise IncompatibleSchemaError(
                f"Evaluation {meta.run_id} must declare as_of_eligible=False"
            )
        tr = envelope.payload.get("train_window_days")
        ev = envelope.payload.get("eval_window_days")
        if not (
            isinstance(tr, list)
            and len(tr) == 2
            and isinstance(ev, list)
            and len(ev) == 2
        ):
            raise MissingScientificPayloadError(
                f"Evaluation {meta.run_id} missing train_window_days or eval_window_days"
            )
        if float(tr[1]) > float(ev[0]) + 1e-12:
            raise ScientificChecksumMismatchError(
                f"Chronological leakage: train_end={tr[1]} > eval_start={ev[0]}"
            )

    if meta.artifact_type == "HAZARD_RECORD" and "scenario_id" in envelope.payload:
        if envelope.payload.get("distance_metric_required") != "R_JB_KM":
            raise IncompatibleSchemaError(
                f"GMM scenario {meta.run_id} must require R_JB_KM"
            )
        if "is_illustrative_parametric_distances" not in envelope.payload:
            raise IncompatibleSchemaError(
                f"GMM scenario {meta.run_id} missing is_illustrative_parametric_distances"
            )
        for est in envelope.payload.get("estimates", []):
            if (
                est.get("distance_metric") != "R_JB_KM"
                and est.get("applicability_status") == "APPLICABLE"
            ):
                raise IncompatibleSchemaError(
                    f"GMM scenario {meta.run_id} illegally marked {est.get('distance_metric')} as APPLICABLE"
                )


def build_archive_bundle(
    artifacts: list[RestorableArtifactEnvelope],
    *,
    git_head: str,
) -> ScientificArchiveBundle:
    ordered = sorted(
        artifacts,
        key=lambda a: (
            DEPENDENCY_STAGE_ORDER[a.metadata.artifact_type],
            str(a.metadata.run_id),
        ),
    )
    bundle_sha = compute_canonical_sha256([a.payload_sha256 for a in ordered])
    bundle_id = uuid5(NAMESPACE_URL, f"afet360:eq_be1:bundle:{bundle_sha[:24]}")
    return ScientificArchiveBundle(
        schema_version=RECOVERY_BUNDLE_SCHEMA_VERSION,
        bundle_id=bundle_id,
        generated_at=datetime.now(UTC),
        git_head=git_head,
        artifacts=tuple(ordered),
        bundle_sha256=bundle_sha,
    )


def validate_archive_bundle(bundle: ScientificArchiveBundle) -> None:
    """Validate bundle schema, integrity digest, uniqueness, and every artifact."""
    if bundle.schema_version != RECOVERY_BUNDLE_SCHEMA_VERSION:
        raise IncompatibleSchemaError(
            f"Incompatible bundle schema_version={bundle.schema_version!r}"
        )
    expected_sha = compute_canonical_sha256(
        [a.payload_sha256 for a in bundle.artifacts]
    )
    if expected_sha != bundle.bundle_sha256:
        raise ScientificChecksumMismatchError(
            f"Bundle SHA-256 mismatch: expected {bundle.bundle_sha256}, computed {expected_sha}"
        )
    seen_identities: dict[tuple[str, UUID], str] = {}
    for env in bundle.artifacts:
        validate_artifact_envelope(env)
        key = (env.metadata.artifact_type, env.metadata.run_id)
        if key in seen_identities and seen_identities[key] != env.payload_sha256:
            raise IdentityConflictError(
                f"Conflicting duplicate artifact in bundle for {key[0]}/{key[1]}"
            )
        seen_identities[key] = env.payload_sha256


def export_archive_bundle(bundle: ScientificArchiveBundle, path: Path) -> str:
    """Write validated bundle atomically to disk and return file SHA-256."""
    validate_archive_bundle(bundle)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    raw = bundle.model_dump_json(indent=2).encode("utf-8")
    tmp_path.write_bytes(raw)
    tmp_path.replace(path)
    return sha256(raw).hexdigest()


def load_archive_bundle(path: Path) -> ScientificArchiveBundle:
    """Load and strictly validate a restorable scientific archive bundle from disk."""
    if not path.exists():
        raise MissingScientificPayloadError(f"Bundle file not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("schema_version") != RECOVERY_BUNDLE_SCHEMA_VERSION:
        raise IncompatibleSchemaError(
            f"Incompatible bundle schema_version={raw.get('schema_version')!r}"
        )
    bundle = ScientificArchiveBundle.model_validate(raw)
    validate_archive_bundle(bundle)
    return bundle


def _check_existing_db_conflict(
    conn: Connection,
    envelope: RestorableArtifactEnvelope,
) -> bool:
    """Return True if exact matching record already exists; raise on checksum conflict."""
    tbl, id_col, chk_col = _ARTIFACT_DB_IDENTITY[envelope.metadata.artifact_type]
    row = conn.execute(
        text(f"SELECT {chk_col} FROM science.{tbl} WHERE {id_col} = :rid"),
        {"rid": envelope.metadata.run_id},
    ).first()
    if row is None:
        return False
    existing_chk = str(row[0]) if row[0] is not None else ""
    expected_chk = envelope.metadata.output_checksum
    if envelope.metadata.artifact_type == "CLUSTER_STABILITY":
        expected_chk = str(envelope.payload.get("reference_run_id", ""))
    elif envelope.metadata.artifact_type in {
        "SPATIAL_STUDY",
        "SEQUENCE",
        "AFTERSHOCK_MODEL",
        "MODEL_EVALUATION",
        "HAZARD_RECORD",
    }:
        expected_chk = str(
            envelope.payload.get("input_checksum") or envelope.metadata.output_checksum
        )
    if existing_chk != expected_chk:
        raise IdentityConflictError(
            f"Identity conflict in science.{tbl} for id={envelope.metadata.run_id}: "
            f"existing={existing_chk!r} != incoming={expected_chk!r}"
        )
    return True


def _persist_single_artifact(
    conn: Connection,
    envelope: RestorableArtifactEnvelope,
) -> dict[str, Any]:
    """Persist one validated restorable artifact into its canonical science.* tables."""
    from afet360_api.earthquake.aftershocks import (
        DeclusterRun,
        EarthquakeSequence,
        ScientificEvaluationRun,
    )
    from afet360_api.earthquake.clustering import (
        ClusterStabilityResult,
        EarthquakeClusteringRun,
        SeismicityDensityRun,
    )
    from afet360_api.earthquake.seismicity import (
        CatalogueCompletenessRun,
        SpatialCompletenessCell,
    )
    from afet360_api.earthquake.storage import (
        persist_aftershock_model_run,
        persist_cluster_stability,
        persist_clustering_run,
        persist_completeness_run,
        persist_decluster_run,
        persist_density_run,
        persist_earthquake_sequence,
        persist_hazard_research_record,
        persist_model_evaluation,
        persist_spatial_study,
    )

    atype = envelope.metadata.artifact_type
    payload = envelope.payload

    if atype == "ANALYSIS_RUN":
        run_obj = CatalogueCompletenessRun.model_validate(payload["run"])
        cells = [
            SpatialCompletenessCell.model_validate(c)
            for c in payload.get("spatial_cells", [])
        ]
        return persist_completeness_run(conn, run_obj, cells)

    if atype == "CLUSTERING_RUN":
        c_obj = EarthquakeClusteringRun.model_validate(payload)
        return persist_clustering_run(conn, c_obj)

    if atype == "CLUSTER_STABILITY":
        s_obj = ClusterStabilityResult.model_validate(payload)
        return persist_cluster_stability(conn, s_obj)

    if atype == "DENSITY_RUN":
        d_obj = SeismicityDensityRun.model_validate(payload)
        return persist_density_run(conn, d_obj)

    if atype == "SPATIAL_STUDY":
        study_type = str(envelope.metadata.parameters.get("study_type", "MORANS_I"))
        clustering_run_id_raw = envelope.metadata.parameters.get("clustering_run_id")
        return persist_spatial_study(
            conn,
            study_id=envelope.metadata.run_id,
            study_type=study_type,
            clustering_run_id=(
                UUID(clustering_run_id_raw) if clustering_run_id_raw else None
            ),
            snapshot_label=envelope.metadata.snapshot_label,
            aoi_code=envelope.metadata.aoi_code,
            scientific_status=str(
                payload.get("scientific_status")
                or payload.get("eq_h3_status")
                or "VALID"
            ),
            payload=payload,
            input_checksum=str(payload["input_checksum"]),
        )

    if atype == "SEQUENCE":
        seq_obj = EarthquakeSequence.model_validate(payload)
        return persist_earthquake_sequence(conn, seq_obj)

    if atype == "DECLUSTERING_RUN":
        dec_obj = DeclusterRun.model_validate(payload)
        return persist_decluster_run(conn, dec_obj)

    if atype == "AFTERSHOCK_MODEL":
        model_type = str(envelope.metadata.parameters["model_type"])
        return persist_aftershock_model_run(
            conn,
            run_id=envelope.metadata.run_id,
            model_type=model_type,
            sequence_key=str(payload["sequence_key"]),
            snapshot_label=str(payload["snapshot_label"]),
            algorithm_version=str(payload["algorithm_version"]),
            scientific_status=str(payload.get("scientific_status", "VALID")),
            payload=payload,
            input_checksum=str(
                payload.get("input_checksum") or envelope.metadata.output_checksum
            ),
        )

    if atype == "MODEL_EVALUATION":
        ev_obj = ScientificEvaluationRun.model_validate(payload)
        return persist_model_evaluation(conn, ev_obj)

    if atype == "HAZARD_RECORD":
        record_type = str(envelope.metadata.parameters["record_type"])
        record_key = str(envelope.metadata.parameters["record_key"])
        return persist_hazard_research_record(
            conn,
            record_id=envelope.metadata.run_id,
            record_type=record_type,
            record_key=record_key,
            scientific_status=str(
                payload.get("scientific_status")
                or payload.get("access_verification_status")
                or payload.get("data_status")
                or "VALID"
            ),
            payload=payload,
            input_checksum=str(
                payload.get("input_checksum") or envelope.metadata.output_checksum
            ),
        )

    raise IncompatibleSchemaError(f"Unsupported artifact_type={atype!r}")


def import_archive_bundle(
    conn: Connection,
    bundle: ScientificArchiveBundle,
    *,
    checkpoint_path: Path | None = None,
    interrupt_after_count: int | None = None,
) -> dict[str, Any]:
    """Dependency-ordered, atomic, idempotent, resumable import of a restorable bundle."""
    validate_archive_bundle(bundle)

    completed_ids: set[str] = set()
    if checkpoint_path is not None and checkpoint_path.exists():
        cp = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if cp.get("bundle_sha256") == bundle.bundle_sha256:
            completed_ids = set(cp.get("completed_artifact_ids", []))

    ordered = sorted(
        bundle.artifacts,
        key=lambda a: (
            DEPENDENCY_STAGE_ORDER[a.metadata.artifact_type],
            str(a.metadata.run_id),
        ),
    )

    inserted = 0
    replayed = 0
    processed = 0
    details: list[dict[str, Any]] = []

    for env in ordered:
        aid = str(env.metadata.artifact_id)
        if interrupt_after_count is not None and processed >= interrupt_after_count:
            raise RuntimeError(
                f"Simulated import interruption after {processed} artifacts"
            )

        with conn.begin_nested():
            already_exists = _check_existing_db_conflict(conn, env)
            if already_exists:
                replayed += 1
                res = {"id": str(env.metadata.run_id), "replayed": True}
            else:
                res = _persist_single_artifact(conn, env)
                if res.get("replayed"):
                    replayed += 1
                else:
                    inserted += 1

        completed_ids.add(aid)
        processed += 1
        details.append(
            {
                "artifact_type": env.metadata.artifact_type,
                "run_id": str(env.metadata.run_id),
                "replayed": bool(already_exists or res.get("replayed")),
            }
        )
        if checkpoint_path is not None:
            checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            checkpoint_path.write_text(
                json.dumps(
                    {
                        "bundle_id": str(bundle.bundle_id),
                        "bundle_sha256": bundle.bundle_sha256,
                        "completed_artifact_ids": sorted(completed_ids),
                        "updated_at": datetime.now(UTC).isoformat(),
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

    return {
        "bundle_id": str(bundle.bundle_id),
        "bundle_sha256": bundle.bundle_sha256,
        "total_artifacts": len(ordered),
        "inserted": inserted,
        "replayed": replayed,
        "details": details,
    }
