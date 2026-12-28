"""Common Multi-Hazard Data Importer Orchestration Engine (INTEGRATION-01R).

Provides unified dry-run, streaming SHA-256 verification (separating manifest-verified
hashes from newly discovered hashes), fail-closed license allowlist enforcement,
active-vs-superseded revision checks, real-vs-synthetic separation, explicit
dataset-to-table contracts, real column & scientific payload validation, duplicate
protection, strict distinction between empty loader output and true duplicate
idempotency, atomic savepoint transactions with rollback on loader exception,
fail-closed audit journal writing, and persistent quarantine logging in
integration.import_audit_journal and integration.import_quarantine.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
import math
from typing import Any

from sqlalchemy import Connection, text

from .artifact_registry import (
    ALLOWED_ARTIFACT_CLASSES,
    ArtifactSpec,
    VerifiedArtifactRecord,
    is_license_allowed,
    verify_artifact,
)

# DB CHECK constraint in int_0002_permissions_and_audit.sql allows these values in
# integration.import_audit_journal.license_status. Any unknown status is normalized
# to UNVERIFIED for DB persistence while preserving the raw value in details_json.
_DB_AUDIT_LICENSE_STATUSES: frozenset[str] = frozenset(
    {"APPROVED_OPEN", "RESEARCH_ONLY", "BLOCKED", "UNVERIFIED"}
)


class AuditWriteError(RuntimeError):
    """Raised fail-closed when writing to integration.import_audit_journal fails."""


@dataclass(frozen=True)
class DatasetTableContract:
    """Explicit scientific contract binding a dataset_id to its canonical table."""

    dataset_id: str
    hazard_module: str
    target_table: str  # schema.table
    allowed_artifact_classes: frozenset[str]
    required_db_columns: tuple[str, ...]
    expected_units: tuple[str, ...] = ()
    requires_coordinates: bool = False
    requires_temporal_field: bool = False


# Canonical dataset-to-table contracts preventing scientific misrouting
# (e.g. SPI results can NEVER be routed to drought.drought_satellite_products).
DATASET_TABLE_CONTRACTS: dict[str, DatasetTableContract] = {
    "drought_spi_national_v2": DatasetTableContract(
        dataset_id="drought_spi_national_v2",
        hazard_module="drought",
        target_table="drought.drought_spi_grid_assets",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("asset_id", "baseline_id", "method_version", "sha256_hex", "is_synthetic"),
        expected_units=("z_score", "dimensionless"),
        requires_temporal_field=True,
    ),
    "drought_spi_national_v2_params_npz": DatasetTableContract(
        dataset_id="drought_spi_national_v2_params_npz",
        hazard_module="drought",
        target_table="drought.drought_spi_fit_parameters",
        allowed_artifact_classes=frozenset({"FITTED_PARAMETER"}),
        required_db_columns=("fit_param_id", "baseline_id", "entity_id", "window_months", "calendar_month"),
    ),
    "drought_spei_national_v2": DatasetTableContract(
        dataset_id="drought_spei_national_v2",
        hazard_module="drought",
        target_table="drought.drought_spei_results",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("spei_result_id", "spei_baseline_id", "window_months", "eligible_cells", "successful_fits"),
        expected_units=("z_score", "dimensionless"),
        requires_temporal_field=True,
    ),
    "drought_ssmi_national_v2": DatasetTableContract(
        dataset_id="drought_ssmi_national_v2",
        hazard_module="drought",
        target_table="drought.drought_soil_moisture_monthly",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT", "OBSERVATION"}),
        required_db_columns=("sm_monthly_id", "layer_id", "entity_type", "entity_id", "ym", "volumetric_m3_m3"),
        requires_temporal_field=True,
    ),
    "drought_dr5_modis_vegetation_summary": DatasetTableContract(
        dataset_id="drought_dr5_modis_vegetation_summary",
        hazard_module="drought",
        target_table="drought.drought_satellite_products",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT", "OBSERVATION", "METADATA"}),
        required_db_columns=("product_id", "provider", "sensor_platform", "license"),
    ),
    "drought_sri_national_v3": DatasetTableContract(
        dataset_id="drought_sri_national_v3",
        hazard_module="drought",
        target_table="drought.drought_sri_results",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("id", "baseline_id", "entity_type", "entity_id", "window_months", "obs_year", "obs_month", "sri_value"),
        requires_temporal_field=True,
    ),
    "drought_compound_v2": DatasetTableContract(
        dataset_id="drought_compound_v2",
        hazard_module="drought",
        target_table="drought.drought_compound_state_series",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("record_id", "entity_type", "entity_id", "ym", "window_months", "compound_state"),
        requires_temporal_field=True,
    ),
    "drought_dr8_historical_agri_ledger": DatasetTableContract(
        dataset_id="drought_dr8_historical_agri_ledger",
        hazard_module="drought",
        target_table="drought.drought_agricultural_statistics",
        allowed_artifact_classes=frozenset({"OBSERVATION"}),
        required_db_columns=("stat_id", "entity_type", "entity_id", "crop_id", "observation_year", "production_tonnes"),
        requires_temporal_field=True,
    ),
    "avalanche_av1r_terrain_summary": DatasetTableContract(
        dataset_id="avalanche_av1r_terrain_summary",
        hazard_module="avalanche",
        target_table="avalanche.avalanche_coverage_assessments",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT", "METADATA"}),
        required_db_columns=("assessment_id", "scope_level", "scope_id", "coverage_fraction"),
    ),
    "avalanche_av2r_historical_inventory": DatasetTableContract(
        dataset_id="avalanche_av2r_historical_inventory",
        hazard_module="avalanche",
        target_table="avalanche.avalanche_historical_events",
        allowed_artifact_classes=frozenset({"OBSERVATION"}),
        required_db_columns=("event_id", "source_id", "event_time_precision", "latitude_deg", "longitude_deg"),
    ),
    "avalanche_av7r_v2_exposure_summary": DatasetTableContract(
        dataset_id="avalanche_av7r_v2_exposure_summary",
        hazard_module="avalanche",
        target_table="avalanche.avalanche_exposure_provincial_summaries",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("provincial_summary_id", "province_code", "exposure_status"),
    ),
    "avalanche_av8r_v2_model_verification": DatasetTableContract(
        dataset_id="avalanche_av8r_v2_model_verification",
        hazard_module="avalanche",
        target_table="avalanche.avalanche_model_readiness_matrix",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT", "METADATA"}),
        required_db_columns=("readiness_record_id", "product_id", "phase_origin"),
    ),
    "tsunami_ts1r_hardening_summary": DatasetTableContract(
        dataset_id="tsunami_ts1r_hardening_summary",
        hazard_module="tsunami",
        target_table="tsunami.tsunami_coastal_units",
        allowed_artifact_classes=frozenset({"METADATA", "GEOMETRY"}),
        required_db_columns=("unit_id", "unit_type", "province_code", "sea_basin"),
    ),
    "tsunami_ts2_sea_level_stations": DatasetTableContract(
        dataset_id="tsunami_ts2_sea_level_stations",
        hazard_module="tsunami",
        target_table="tsunami.tsunami_sea_level_stations",
        allowed_artifact_classes=frozenset({"OBSERVATION"}),
        required_db_columns=("station_id", "provider_station_id", "latitude", "longitude"),
        requires_coordinates=True,
    ),
    "tsunami_ts3_fault_scenarios": DatasetTableContract(
        dataset_id="tsunami_ts3_fault_scenarios",
        hazard_module="tsunami",
        target_table="tsunami.tsunami_fault_scenarios",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("scenario_id", "source_event_id", "strike_deg", "dip_deg"),
    ),
    "tsunami_ts4_pilot_propagation_runs": DatasetTableContract(
        dataset_id="tsunami_ts4_pilot_propagation_runs",
        hazard_module="tsunami",
        target_table="tsunami.tsunami_propagation_runs",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("pilot_id", "scenario_id", "basin", "model_version"),
    ),
    "meteorology_met1_pilot_summary": DatasetTableContract(
        dataset_id="meteorology_met1_pilot_summary",
        hazard_module="meteorology",
        target_table="meteorology.meteorology_stations",
        allowed_artifact_classes=frozenset({"METADATA", "OBSERVATION"}),
        required_db_columns=("station_uid", "provider_station_id", "latitude", "longitude"),
        requires_coordinates=True,
    ),
    "meteorology_met3r_ghcn_qa_audit": DatasetTableContract(
        dataset_id="meteorology_met3r_ghcn_qa_audit",
        hazard_module="meteorology",
        target_table="meteorology.meteorology_station_climatology",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("station_clim_id", "station_uid", "variable_id", "baseline_period"),
    ),
    "meteorology_met9_verification_manifest": DatasetTableContract(
        dataset_id="meteorology_met9_verification_manifest",
        hazard_module="meteorology",
        target_table="meteorology.meteorology_verification_studies",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("study_id", "study_name", "model_id"),
    ),
    "flood_fl1_hydrobasins_l6_index": DatasetTableContract(
        dataset_id="flood_fl1_hydrobasins_l6_index",
        hazard_module="flood",
        target_table="flood.flood_basins",
        allowed_artifact_classes=frozenset({"GEOMETRY", "METADATA"}),
        required_db_columns=("hybas_id", "pfaf_id", "basin_level", "sub_area_km2"),
    ),
    "flood_fl2_cems_emdat_catalog": DatasetTableContract(
        dataset_id="flood_fl2_cems_emdat_catalog",
        hazard_module="flood",
        target_table="flood.flood_historical_events",
        allowed_artifact_classes=frozenset({"OBSERVATION"}),
        required_db_columns=("id", "event_uid", "event_name", "event_type", "start_time"),
        requires_temporal_field=True,
    ),
    "landslide_ls3_rize_pipeline_manifest": DatasetTableContract(
        dataset_id="landslide_ls3_rize_pipeline_manifest",
        hazard_module="landslide",
        target_table="landslide.landslide_terrain_assets",
        allowed_artifact_classes=frozenset({"METADATA"}),
        required_db_columns=("asset_id", "run_id", "source_dataset_id", "factor_id"),
    ),
    "landslide_ls3_rize_footprint_enrichment": DatasetTableContract(
        dataset_id="landslide_ls3_rize_footprint_enrichment",
        hazard_module="landslide",
        target_table="landslide.landslide_events",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT", "OBSERVATION"}),
        required_db_columns=("event_id", "concept_class", "data_origin", "trigger_type"),
    ),
    "landslide_ls3_rize_slope_units_geojson": DatasetTableContract(
        dataset_id="landslide_ls3_rize_slope_units_geojson",
        hazard_module="landslide",
        target_table="landslide.landslide_slope_units",
        allowed_artifact_classes=frozenset({"GEOMETRY"}),
        required_db_columns=("unit_id", "run_id", "pilot_id", "area_km2"),
    ),
    "landslide_ls4_meteorological_triggers_manifest": DatasetTableContract(
        dataset_id="landslide_ls4_meteorological_triggers_manifest",
        hazard_module="landslide",
        target_table="landslide.landslide_rainfall_episodes",
        allowed_artifact_classes=frozenset({"OBSERVATION", "METADATA"}),
        required_db_columns=("episode_id", "source_dataset_id", "province_id", "footprint_count"),
    ),
    "earthquake_eshm20_numerical_bundle": DatasetTableContract(
        dataset_id="earthquake_eshm20_numerical_bundle",
        hazard_module="earthquake",
        target_table="science.earthquake_hazard_research_records",
        allowed_artifact_classes=frozenset({"SCIENTIFIC_RESULT"}),
        required_db_columns=("id",),
    ),
    "earthquake_gem_gaf_active_faults": DatasetTableContract(
        dataset_id="earthquake_gem_gaf_active_faults",
        hazard_module="earthquake",
        target_table="science.earthquake_fault_segments",
        allowed_artifact_classes=frozenset({"GEOMETRY"}),
        required_db_columns=("id",),
    ),
    "earthquake_eq2_aegean_provider_records": DatasetTableContract(
        dataset_id="earthquake_eq2_aegean_provider_records",
        hazard_module="earthquake",
        target_table="science.earthquake_provider_records",
        allowed_artifact_classes=frozenset({"OBSERVATION"}),
        required_db_columns=("provider_revision_id", "provider", "origin_time", "latitude", "longitude"),
    ),
}


@dataclass(frozen=True)
class PayloadValidationResult:
    valid: bool
    errors: tuple[str, ...] = ()


def validate_scientific_record(
    record: dict[str, Any],
    *,
    required_fields: tuple[str, ...],
    expected_revision: str | None = None,
    allowed_units: tuple[str, ...] = (),
    entity_field: str | None = None,
    date_field: str | None = None,
    lat_field: str | None = None,
    lon_field: str | None = None,
) -> PayloadValidationResult:
    """Validate real scientific record fields, units, dates, entities, coordinates, and revision."""
    errors: list[str] = []

    for fld in required_fields:
        if fld not in record or record[fld] is None or record[fld] == "":
            errors.append(f"missing_required_field:{fld}")

    if record.get("is_synthetic") is True:
        errors.append("synthetic_record_rejected")
    if record.get("is_superseded") is True:
        errors.append("superseded_record_rejected")

    if entity_field:
        ent = record.get(entity_field)
        if not isinstance(ent, str) or not ent.strip():
            errors.append(f"invalid_entity:{entity_field}")

    if allowed_units:
        unit = record.get("unit")
        if not isinstance(unit, str) or unit not in allowed_units:
            errors.append(f"invalid_unit:{unit!r}_expected_{allowed_units}")

    if expected_revision is not None:
        rev = record.get("revision") or record.get("source_revision") or record.get("active_revision")
        if rev is not None and str(rev) != expected_revision:
            errors.append(f"revision_mismatch:{rev!r}_expected_{expected_revision!r}")

    if date_field and record.get(date_field) is not None:
        raw_dt = str(record[date_field]).strip()
        parsed_ok = False
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                datetime.strptime(raw_dt, fmt)
                parsed_ok = True
                break
            except ValueError:
                continue
        if not parsed_ok:
            try:
                datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
                parsed_ok = True
            except ValueError:
                parsed_ok = False
        if not parsed_ok:
            errors.append(f"invalid_date:{date_field}={raw_dt!r}")

    if lat_field and lon_field:
        lat = record.get(lat_field)
        lon = record.get(lon_field)
        if lat is None or lon is None:
            errors.append("missing_coordinates")
        else:
            try:
                lat_f = float(lat)
                lon_f = float(lon)
                if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
                    errors.append("non_finite_coordinates")
                elif not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
                    errors.append(f"out_of_range_coordinates:({lat_f},{lon_f})")
            except (TypeError, ValueError):
                errors.append("unparseable_coordinates")

    return PayloadValidationResult(valid=len(errors) == 0, errors=tuple(errors))


@dataclass(frozen=True)
class BatchLoadStats:
    """Full accounting for a single loader execution.

    Invariant: rows_inserted + rows_skipped_duplicate + rows_rejected + rows_missing == rows_read
    """

    rows_read: int
    rows_inserted: int
    rows_skipped_duplicate: int
    rows_rejected: int = 0
    rows_missing: int = 0

    def validate_accounting(self) -> None:
        if any(
            v < 0
            for v in (
                self.rows_read,
                self.rows_inserted,
                self.rows_skipped_duplicate,
                self.rows_rejected,
                self.rows_missing,
            )
        ):
            raise ValueError(f"Negative row count in BatchLoadStats: {self}")
        accounted = (
            self.rows_inserted
            + self.rows_skipped_duplicate
            + self.rows_rejected
            + self.rows_missing
        )
        if accounted != self.rows_read:
            raise ValueError(
                f"Import accounting mismatch: rows_read={self.rows_read} != "
                f"inserted({self.rows_inserted}) + skipped({self.rows_skipped_duplicate}) "
                f"+ rejected({self.rows_rejected}) + missing({self.rows_missing}) = {accounted}"
            )


BatchLoader = Callable[
    [Connection, VerifiedArtifactRecord],
    BatchLoadStats | tuple[int, int, int],
]
"""Callable returning BatchLoadStats or (rows_read, rows_inserted, rows_skipped_duplicate)."""


@dataclass(frozen=True)
class RegisteredLoader:
    """Explicit dataset-to-table bound loader registration."""

    dataset_id: str
    target_table: str
    loader: BatchLoader
    payload_validator: Callable[[VerifiedArtifactRecord], PayloadValidationResult] | None = None


@dataclass(frozen=True)
class ImportBatchResult:
    run_id: str
    hazard_module: str
    dataset_id: str
    revision_tag: str
    execution_mode: str  # DRY_RUN | IMPORT
    outcome_status: str  # DRY_RUN_READY | IMPORTED | IDEMPOTENT_NOOP | EMPTY_SOURCE | QUARANTINED | FAILED
    artifact_sha256: str | None
    hash_verification_status: str
    rows_read: int
    rows_inserted: int
    rows_skipped_duplicate: int
    rows_rejected: int = 0
    rows_missing: int = 0
    target_table: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _normalize_db_license_status(raw_status: str) -> str:
    return raw_status if raw_status in _DB_AUDIT_LICENSE_STATUSES else "UNVERIFIED"


def _normalize_db_outcome_status(outcome: str) -> str:
    if outcome in ("DRY_RUN_READY", "IMPORTED", "IDEMPOTENT_NOOP", "QUARANTINED", "FAILED"):
        return outcome
    return "FAILED"


def _record_quarantine(
    conn: Connection,
    spec: ArtifactSpec,
    verified: VerifiedArtifactRecord,
    reason_code: str,
    reason_detail: str,
) -> None:
    quarantine_key = (
        f"{spec.hazard_module}:{spec.dataset_id}:{spec.active_revision}:{reason_code}"
    )
    conn.execute(
        text(
            """
            INSERT INTO integration.import_quarantine (
                quarantine_key, hazard_module, dataset_id, revision_tag,
                artifact_path, expected_sha256, actual_sha256,
                reason_code, reason_detail
            )
            VALUES (
                :qkey, :hazard, :dataset_id, :rev,
                :path, :expected_sha, :actual_sha,
                :reason_code, :reason_detail
            )
            ON CONFLICT (quarantine_key) DO UPDATE SET
                actual_sha256 = EXCLUDED.actual_sha256,
                reason_detail = EXCLUDED.reason_detail,
                quarantined_at_utc = NOW()
            """
        ),
        {
            "qkey": quarantine_key,
            "hazard": spec.hazard_module,
            "dataset_id": spec.dataset_id,
            "rev": spec.active_revision,
            "path": spec.file_path,
            "expected_sha": spec.expected_sha256,
            "actual_sha": verified.computed_sha256,
            "reason_code": reason_code,
            "reason_detail": reason_detail,
        },
    )


def _record_audit(
    conn: Connection,
    *,
    run_id: str,
    spec: ArtifactSpec,
    artifact_sha256: str,
    execution_mode: str,
    outcome_status: str,
    rows_read: int,
    rows_inserted: int,
    rows_skipped_duplicate: int,
    started_at: datetime,
    details: dict[str, Any],
) -> None:
    try:
        conn.execute(
            text(
                """
                INSERT INTO integration.import_audit_journal (
                    run_id, hazard_module, dataset_id, revision_tag,
                    artifact_path, artifact_sha256, license_id, license_status,
                    is_synthetic, is_superseded, execution_mode, outcome_status,
                    rows_read, rows_inserted, rows_skipped_duplicate,
                    started_at_utc, finished_at_utc, details_json
                )
                VALUES (
                    :run_id, :hazard, :dataset_id, :rev,
                    :path, :sha, :lic_id, :lic_status,
                    :is_syn, :is_sup, :mode, :outcome,
                    :r_read, :r_ins, :r_skip,
                    :started_at, NOW(), CAST(:details AS jsonb)
                )
                ON CONFLICT (run_id, hazard_module, dataset_id, artifact_sha256, execution_mode)
                DO UPDATE SET
                    outcome_status = EXCLUDED.outcome_status,
                    rows_read = EXCLUDED.rows_read,
                    rows_inserted = EXCLUDED.rows_inserted,
                    rows_skipped_duplicate = EXCLUDED.rows_skipped_duplicate,
                    finished_at_utc = NOW(),
                    details_json = EXCLUDED.details_json
                """
            ),
            {
                "run_id": run_id,
                "hazard": spec.hazard_module,
                "dataset_id": spec.dataset_id,
                "rev": spec.active_revision,
                "path": spec.file_path,
                "sha": artifact_sha256,
                "lic_id": spec.license_id,
                "lic_status": _normalize_db_license_status(spec.license_status),
                "is_syn": spec.is_synthetic,
                "is_sup": spec.is_superseded,
                "mode": execution_mode,
                "outcome": _normalize_db_outcome_status(outcome_status),
                "r_read": rows_read,
                "r_ins": rows_inserted,
                "r_skip": rows_skipped_duplicate,
                "started_at": started_at,
                "details": json.dumps(details, sort_keys=True),
            },
        )
    except Exception as exc:
        raise AuditWriteError(
            f"Failed to persist import audit journal for {spec.dataset_id}: {exc}"
        ) from exc


def _verify_target_table_and_columns(
    conn: Connection,
    target_table: str,
    required_columns: tuple[str, ...] = (),
) -> tuple[bool, str]:
    """Verify both table existence AND required column presence in information_schema."""
    if "." not in target_table:
        return False, f"Invalid target_table format (must be schema.table): {target_table!r}"
    t_schema, t_name = target_table.split(".", 1)
    cols = {
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = :s AND table_name = :t
                """
            ),
            {"s": t_schema, "t": t_name},
        ).all()
    }
    if not cols:
        return False, f"Target table {target_table} does not exist."
    missing_cols = [c for c in required_columns if c not in cols]
    if missing_cols:
        return (
            False,
            f"Target table {target_table} missing required columns: {missing_cols}",
        )
    return True, "OK"


def _quarantine_and_return(
    conn: Connection,
    *,
    run_id: str,
    spec: ArtifactSpec,
    verified: VerifiedArtifactRecord,
    mode: str,
    started_at: datetime,
    db_reason_code: str,
    reason: str,
    detail: str,
    write_audit: bool = True,
) -> ImportBatchResult:
    _record_quarantine(conn, spec, verified, db_reason_code, detail)
    if write_audit and verified.computed_sha256 is not None:
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.computed_sha256,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={
                "reason": reason,
                "db_reason_code": db_reason_code,
                "detail": detail,
                "hash_verification_status": verified.hash_verification_status,
                "artifact_class": spec.artifact_class,
                "raw_license_status": spec.license_status,
                "target_table": spec.target_table,
            },
        )
    return ImportBatchResult(
        run_id=run_id,
        hazard_module=spec.hazard_module,
        dataset_id=spec.dataset_id,
        revision_tag=spec.active_revision,
        execution_mode=mode,
        outcome_status="QUARANTINED",
        artifact_sha256=verified.computed_sha256,
        hash_verification_status=verified.hash_verification_status,
        rows_read=0,
        rows_inserted=0,
        rows_skipped_duplicate=0,
        target_table=spec.target_table,
        reason=reason,
    )


def orchestrate_artifact_import(
    conn: Connection,
    spec: ArtifactSpec,
    *,
    run_id: str,
    dry_run: bool = True,
    loader: RegisteredLoader | BatchLoader | None = None,
    require_manifest_hash: bool = True,
    contracts: dict[str, DatasetTableContract] | None = None,
) -> ImportBatchResult:
    """Validate and optionally import a single verified scientific artifact with full audit.

    Fail-closed rules:
    - Missing file -> QUARANTINED (ARTIFACT_NOT_FOUND)
    - SHA-256 mismatch or invalid expected hash -> QUARANTINED (SHA256_MISMATCH)
    - Superseded revision -> QUARANTINED (SUPERSEDED_REVISION)
    - Disallowed or unknown license -> QUARANTINED (LICENSE_BLOCKED)
    - Synthetic artifact -> QUARANTINED (SYNTHETIC_REJECTED)
    - Invalid artifact class or RASTER BYTEA import attempt -> QUARANTINED (SCHEMA_VALIDATION_FAILED)
    - Missing independent manifest hash when require_manifest_hash=True -> QUARANTINED (UNVERIFIED_HASH_NO_MANIFEST)
    - Contract / target_table / column / payload mismatch -> QUARANTINED (SCHEMA_VALIDATION_FAILED)
    - IMPORT mode without registered loader -> FAILED (LOADER_NOT_REGISTERED)
    - Loader exception -> savepoint rollback + QUARANTINE + FAILED audit
    - Empty loader output (rows_read == 0) -> EMPTY_SOURCE (never IDEMPOTENT_NOOP!)
    - Audit write failure -> raises AuditWriteError (never silently swallowed)
    """
    started_at = datetime.now(UTC)
    mode = "DRY_RUN" if dry_run else "IMPORT"
    verified = verify_artifact(spec)
    active_contracts = DATASET_TABLE_CONTRACTS if contracts is None else contracts

    # Gate 1: Missing file -> ARTIFACT_NOT_FOUND quarantine
    if not verified.exists or verified.computed_sha256 is None:
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="ARTIFACT_NOT_FOUND",
            reason="ARTIFACT_NOT_FOUND",
            detail=f"Artifact file not found at {spec.file_path}",
            write_audit=False,
        )

    # Gate 2: SHA-256 mismatch / malformed expected hash
    if verified.status == "SHA256_MISMATCH":
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SHA256_MISMATCH",
            reason="SHA256_MISMATCH",
            detail=f"Expected {spec.expected_sha256}, computed {verified.computed_sha256}",
        )

    # Gate 3: Superseded revision protection
    if spec.is_superseded:
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SUPERSEDED_REVISION",
            reason="SUPERSEDED_REVISION",
            detail=f"Revision {spec.active_revision} is superseded and excluded from active import.",
        )

    # Gate 4: Fail-closed license allowlist check
    if not is_license_allowed(spec.license_status, spec.license_id):
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="LICENSE_BLOCKED",
            reason="LICENSE_BLOCKED",
            detail=f"License {spec.license_id!r} with status {spec.license_status!r} is not in allowlist.",
        )

    # Gate 5: Real vs synthetic guard
    if spec.is_synthetic:
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SYNTHETIC_REJECTED",
            reason="SYNTHETIC_REJECTED",
            detail="Synthetic artifacts are blocked from active scientific import.",
        )

    # Gate 6: Artifact class & RASTER BYTEA prohibition
    if spec.artifact_class not in ALLOWED_ARTIFACT_CLASSES:
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SCHEMA_VALIDATION_FAILED",
            reason="INVALID_ARTIFACT_CLASS",
            detail=f"Unsupported artifact_class={spec.artifact_class!r}.",
        )
    if spec.artifact_class == "RASTER" and not dry_run:
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SCHEMA_VALIDATION_FAILED",
            reason="RASTER_BYTEA_PROHIBITED",
            detail="Large raster/grid artifacts must not be imported into PostgreSQL BYTEA.",
        )

    # Gate 7: Independent manifest SHA-256 requirement
    if require_manifest_hash and verified.hash_verification_status != "MANIFEST_VERIFIED":
        return _quarantine_and_return(
            conn,
            run_id=run_id,
            spec=spec,
            verified=verified,
            mode=mode,
            started_at=started_at,
            db_reason_code="SCHEMA_VALIDATION_FAILED",
            reason="UNVERIFIED_HASH_NO_MANIFEST",
            detail=(
                f"Artifact {spec.dataset_id} has no trusted manifest expected_sha256 "
                f"(status={verified.hash_verification_status})."
            ),
        )

    # Gate 8: Explicit DatasetTableContract + loader target_table mapping + column schema check
    contract = active_contracts.get(spec.dataset_id)
    effective_target_table = spec.target_table
    if contract is not None:
        if spec.hazard_module != contract.hazard_module:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="CONTRACT_HAZARD_MISMATCH",
                detail=(
                    f"Dataset {spec.dataset_id} belongs to hazard {contract.hazard_module!r}, "
                    f"got {spec.hazard_module!r}."
                ),
            )
        if spec.target_table and spec.target_table != contract.target_table:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="CONTRACT_TABLE_MISMATCH",
                detail=(
                    f"Dataset {spec.dataset_id} must target {contract.target_table!r}, "
                    f"refusing misrouted table {spec.target_table!r}."
                ),
            )
        if spec.artifact_class not in contract.allowed_artifact_classes:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="CONTRACT_CLASS_MISMATCH",
                detail=(
                    f"Dataset {spec.dataset_id} disallows artifact_class={spec.artifact_class!r}."
                ),
            )
        effective_target_table = contract.target_table

    # Unwrap RegisteredLoader and enforce explicit dataset-to-table mapping
    loader_fn: BatchLoader | None = None
    payload_validator: Callable[[VerifiedArtifactRecord], PayloadValidationResult] | None = None
    if isinstance(loader, RegisteredLoader):
        if loader.dataset_id != spec.dataset_id:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="LOADER_DATASET_MISMATCH",
                detail=(
                    f"RegisteredLoader is bound to {loader.dataset_id!r}, "
                    f"cannot run for {spec.dataset_id!r}."
                ),
            )
        if effective_target_table and loader.target_table != effective_target_table:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="LOADER_TABLE_MISMATCH",
                detail=(
                    f"RegisteredLoader targets {loader.target_table!r}, "
                    f"which mismatches canonical target {effective_target_table!r}."
                ),
            )
        effective_target_table = loader.target_table
        loader_fn = loader.loader
        payload_validator = loader.payload_validator
    elif loader is not None:
        if not effective_target_table:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="EXPLICIT_TARGET_TABLE_REQUIRED",
                detail=f"Loader for {spec.dataset_id} requires an explicit target_table mapping.",
            )
        loader_fn = loader

    # Verify target table + required DB columns (not just pg_tables existence!)
    if effective_target_table:
        req_cols = contract.required_db_columns if contract else ()
        ok_schema, schema_msg = _verify_target_table_and_columns(
            conn, effective_target_table, req_cols
        )
        if not ok_schema:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="SCHEMA_VALIDATION_FAILED",
                detail=schema_msg,
            )

    # Optional payload-level scientific validation (runs in both DRY_RUN and IMPORT)
    if payload_validator is not None:
        val_res = payload_validator(verified)
        if not val_res.valid:
            return _quarantine_and_return(
                conn,
                run_id=run_id,
                spec=spec,
                verified=verified,
                mode=mode,
                started_at=started_at,
                db_reason_code="SCHEMA_VALIDATION_FAILED",
                reason="PAYLOAD_VALIDATION_FAILED",
                detail="; ".join(val_res.errors),
            )

    # Gate 9: DRY_RUN vs IMPORT without loader
    if dry_run:
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.computed_sha256,
            execution_mode=mode,
            outcome_status="DRY_RUN_READY",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={
                "size_bytes": verified.size_bytes,
                "target_table": effective_target_table,
                "hash_verification_status": verified.hash_verification_status,
                "artifact_class": spec.artifact_class,
                "has_registered_loader": loader_fn is not None,
            },
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="DRY_RUN_READY",
            artifact_sha256=verified.computed_sha256,
            hash_verification_status=verified.hash_verification_status,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            target_table=effective_target_table,
        )

    if loader_fn is None:
        # Fail-closed: NEVER treat IMPORT without a loader as DRY_RUN_READY or IMPORTED!
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.computed_sha256,
            execution_mode=mode,
            outcome_status="FAILED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={
                "reason": "LOADER_NOT_REGISTERED",
                "target_table": effective_target_table,
                "hash_verification_status": verified.hash_verification_status,
            },
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="FAILED",
            artifact_sha256=verified.computed_sha256,
            hash_verification_status=verified.hash_verification_status,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            target_table=effective_target_table,
            reason="LOADER_NOT_REGISTERED",
        )

    # Gate 10: Execute idempotent batch loader inside a savepoint for transaction safety
    try:
        with conn.begin_nested():
            raw_stats = loader_fn(conn, verified)
            if isinstance(raw_stats, BatchLoadStats):
                stats = raw_stats
            else:
                r_read, r_ins, r_skip = raw_stats
                stats = BatchLoadStats(
                    rows_read=r_read,
                    rows_inserted=r_ins,
                    rows_skipped_duplicate=r_skip,
                )
            stats.validate_accounting()
    except Exception as exc:
        # Savepoint rolled back cleanly; quarantine & audit failure fail-closed.
        err_msg = f"{type(exc).__name__}: {exc}"
        _record_quarantine(
            conn,
            spec,
            verified,
            "SCHEMA_VALIDATION_FAILED",
            f"Loader rolled back due to exception: {err_msg}",
        )
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.computed_sha256,
            execution_mode=mode,
            outcome_status="FAILED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={
                "reason": "LOADER_EXCEPTION",
                "error": err_msg,
                "rolled_back": True,
                "target_table": effective_target_table,
                "hash_verification_status": verified.hash_verification_status,
            },
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="FAILED",
            artifact_sha256=verified.computed_sha256,
            hash_verification_status=verified.hash_verification_status,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            target_table=effective_target_table,
            reason=f"LOADER_EXCEPTION:{type(exc).__name__}",
        )

    # Strictly separate empty loader output from true duplicate idempotency!
    if stats.rows_read == 0:
        outcome = "EMPTY_SOURCE"
        reason: str | None = "EMPTY_LOADER_OUTPUT"
    elif (
        stats.rows_inserted == 0
        and stats.rows_skipped_duplicate > 0
        and stats.rows_rejected == 0
        and stats.rows_missing == 0
    ):
        outcome = "IDEMPOTENT_NOOP"
        reason = None
    elif stats.rows_inserted > 0:
        outcome = "IMPORTED"
        reason = "PARTIAL_REJECTIONS" if (stats.rows_rejected > 0 or stats.rows_missing > 0) else None
    else:
        outcome = "FAILED"
        reason = "ALL_ROWS_REJECTED_OR_MISSING"

    _record_audit(
        conn,
        run_id=run_id,
        spec=spec,
        artifact_sha256=verified.computed_sha256,
        execution_mode=mode,
        outcome_status=outcome,
        rows_read=stats.rows_read,
        rows_inserted=stats.rows_inserted,
        rows_skipped_duplicate=stats.rows_skipped_duplicate,
        started_at=started_at,
        details={
            "detailed_outcome": outcome,
            "reason": reason,
            "rows_rejected": stats.rows_rejected,
            "rows_missing": stats.rows_missing,
            "size_bytes": verified.size_bytes,
            "target_table": effective_target_table,
            "hash_verification_status": verified.hash_verification_status,
            "artifact_class": spec.artifact_class,
        },
    )
    return ImportBatchResult(
        run_id=run_id,
        hazard_module=spec.hazard_module,
        dataset_id=spec.dataset_id,
        revision_tag=spec.active_revision,
        execution_mode=mode,
        outcome_status=outcome,
        artifact_sha256=verified.computed_sha256,
        hash_verification_status=verified.hash_verification_status,
        rows_read=stats.rows_read,
        rows_inserted=stats.rows_inserted,
        rows_skipped_duplicate=stats.rows_skipped_duplicate,
        rows_rejected=stats.rows_rejected,
        rows_missing=stats.rows_missing,
        target_table=effective_target_table,
        reason=reason,
    )
