"""INTEGRATION-01R: Scientific Artifact Integrity & Importer Hardening Tests."""

from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
from typing import Any

import pytest

from afet360_api.integration.artifact_registry import (
    ArtifactSpec,
    compute_file_sha256,
    verify_artifact,
)
from afet360_api.integration.importer import (
    AuditWriteError,
    BatchLoadStats,
    PayloadValidationResult,
    RegisteredLoader,
    orchestrate_artifact_import,
    validate_scientific_record,
)


class _FakeResult:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def all(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class _FakeConnection:
    """In-memory SQLAlchemy Connection double supporting savepoints, schema checks, audit & quarantine."""

    def __init__(
        self,
        table_columns: dict[tuple[str, str], list[str]] | None = None,
        *,
        fail_audit: bool = False,
    ) -> None:
        self.table_columns = table_columns or {}
        self.fail_audit = fail_audit
        self.audit_rows: list[dict[str, Any]] = []
        self.quarantine_rows: list[dict[str, Any]] = []
        self.committed_data: list[str] = []

    @contextmanager
    def begin_nested(self):
        snapshot = list(self.committed_data)
        try:
            yield self
        except Exception:
            self.committed_data = snapshot
            raise

    def execute(self, statement: Any, params: dict[str, Any] | None = None) -> _FakeResult:
        sql = str(statement)
        p = params or {}
        if "information_schema.columns" in sql:
            cols = self.table_columns.get((str(p["s"]), str(p["t"])), [])
            return _FakeResult([(c,) for c in cols])
        if "integration.import_quarantine" in sql:
            self.quarantine_rows.append(dict(p))
            return _FakeResult([])
        if "integration.import_audit_journal" in sql:
            if self.fail_audit:
                raise RuntimeError("Simulated audit journal disk full")
            self.audit_rows.append(dict(p))
            return _FakeResult([])
        self.committed_data.append(sql)
        return _FakeResult([])


def test_unverified_hash_is_never_marked_verified(tmp_path: Path) -> None:
    sample = tmp_path / "discovered.json"
    sample.write_text(json.dumps({"value": 42}), encoding="utf-8")
    digest = compute_file_sha256(sample)

    rec = verify_artifact(
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_discovered_no_manifest",
            active_revision="V2",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye",
            method_version="v2",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256=None,
            target_table="drought.drought_spi_results",
        )
    )
    assert rec.exists is True
    assert rec.status == "DISCOVERED_UNVERIFIED"
    assert rec.status != "VERIFIED"
    assert rec.hash_verification_status == "DISCOVERED_UNVERIFIED_HASH"
    assert rec.expected_sha256 is None
    assert rec.computed_sha256 == digest
    assert rec.import_readiness == "DISCOVERED_NEEDS_HASH_PROOF"


def test_malformed_and_mismatched_sha256_fail_closed(tmp_path: Path) -> None:
    sample = tmp_path / "a.json"
    sample.write_text("{}", encoding="utf-8")

    malformed = verify_artifact(
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="ts_bad_hash",
            active_revision="V1",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static",
            spatial_coverage="Türkiye",
            method_version="v1",
            expected_sha256="not-a-valid-sha",
        )
    )
    assert malformed.status == "SHA256_MISMATCH"
    assert malformed.hash_verification_status == "INVALID_EXPECTED_HASH"
    assert malformed.import_readiness == "QUARANTINE_HASH_MISMATCH"


@pytest.mark.parametrize(
    ("lic_status", "lic_id"),
    [
        ("UNKNOWN", "CC-BY-4.0"),
        ("PROPRIETARY", "Commercial"),
        ("", "CC-BY-4.0"),
        ("BLOCKED", "DFO"),
        ("UNVERIFIED", "Some Source"),
        ("APPROVED_OPEN", "MTA PURCHASE_REQUIRED"),
        ("APPROVED_OPEN", "DFO LICENSE_REVIEW_REQUIRED"),
        ("APPROVED_OPEN", ""),
    ],
)
def test_license_allowlist_fail_closed(
    tmp_path: Path, lic_status: str, lic_id: str
) -> None:
    sample = tmp_path / "lic.json"
    sample.write_text("{}", encoding="utf-8")
    digest = compute_file_sha256(sample)
    rec = verify_artifact(
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="lic_test",
            active_revision="V1",
            file_path=sample.as_posix(),
            license_id=lic_id,
            license_status=lic_status,
            temporal_coverage="Static",
            spatial_coverage="Türkiye",
            method_version="v1",
            expected_sha256=digest,
        )
    )
    assert rec.status == "LICENSE_BLOCKED"
    assert rec.import_readiness == "QUARANTINE_LICENSE"


def test_raster_class_never_imported_as_bytea(tmp_path: Path) -> None:
    tif = tmp_path / "dem.tif"
    tif.write_bytes(b"II*\x00fake-tiff-header")
    digest = compute_file_sha256(tif)
    spec = ArtifactSpec(
        hazard_module="earthquake",
        dataset_id="eq_cog_test",
        active_revision="V1",
        file_path=tif.as_posix(),
        license_id="CC-BY-4.0",
        license_status="APPROVED_OPEN",
        temporal_coverage="Static",
        spatial_coverage="Aegean",
        method_version="v1",
        artifact_class="RASTER",
        expected_sha256=digest,
    )
    rec = verify_artifact(spec)
    assert rec.status == "VERIFIED"
    assert rec.import_readiness == "RASTER_REFERENCE_ONLY"

    conn = _FakeConnection()
    res = orchestrate_artifact_import(conn, spec, run_id="r-raster", dry_run=False)
    assert res.outcome_status == "QUARANTINED"
    assert res.reason == "RASTER_BYTEA_PROHIBITED"


def test_spi_cannot_be_misrouted_to_satellite_products(tmp_path: Path) -> None:
    spi_file = tmp_path / "spi_v2.json"
    spi_file.write_text(json.dumps({"spi": -1.2}), encoding="utf-8")
    digest = compute_file_sha256(spi_file)

    misrouted_spec = ArtifactSpec(
        hazard_module="drought",
        dataset_id="drought_spi_national_v2",
        active_revision="V2",
        file_path=spi_file.as_posix(),
        license_id="CC-BY-4.0",
        license_status="APPROVED_OPEN",
        temporal_coverage="1991-2025",
        spatial_coverage="Türkiye",
        method_version="gamma-mle-spi-v2",
        artifact_class="SCIENTIFIC_RESULT",
        expected_sha256=digest,
        target_table="drought.drought_satellite_products",
    )
    conn = _FakeConnection(
        table_columns={
            ("drought", "drought_satellite_products"): ["product_id", "sensor"],
        }
    )
    res = orchestrate_artifact_import(conn, misrouted_spec, run_id="r-misroute", dry_run=False)
    assert res.outcome_status == "QUARANTINED"
    assert res.reason == "CONTRACT_TABLE_MISMATCH"
    assert len(conn.quarantine_rows) == 1


def test_import_without_loader_fails_closed(tmp_path: Path) -> None:
    f = tmp_path / "ok.json"
    f.write_text("{}", encoding="utf-8")
    digest = compute_file_sha256(f)
    spec = ArtifactSpec(
        hazard_module="tsunami",
        dataset_id="tsunami_ts2_sea_level_stations",
        active_revision="TS2-V1",
        file_path=f.as_posix(),
        license_id="IOC UNESCO Open",
        license_status="APPROVED_OPEN",
        temporal_coverage="Historical",
        spatial_coverage="Türkiye",
        method_version="v1",
        artifact_class="OBSERVATION",
        expected_sha256=digest,
        target_table="tsunami.tsunami_sea_level_stations",
    )
    conn = _FakeConnection(
        table_columns={
            ("tsunami", "tsunami_sea_level_stations"): [
                "station_id",
                "provider_station_id",
                "latitude",
                "longitude",
            ]
        }
    )
    res = orchestrate_artifact_import(conn, spec, run_id="r-noloader", dry_run=False, loader=None)
    assert res.outcome_status == "FAILED"
    assert res.reason == "LOADER_NOT_REGISTERED"


def test_empty_loader_vs_true_duplicate_idempotency(tmp_path: Path) -> None:
    f = tmp_path / "stations.json"
    f.write_text("[]", encoding="utf-8")
    digest = compute_file_sha256(f)
    spec = ArtifactSpec(
        hazard_module="tsunami",
        dataset_id="tsunami_ts2_sea_level_stations",
        active_revision="TS2-V1",
        file_path=f.as_posix(),
        license_id="IOC UNESCO Open",
        license_status="APPROVED_OPEN",
        temporal_coverage="Historical",
        spatial_coverage="Türkiye",
        method_version="v1",
        artifact_class="OBSERVATION",
        expected_sha256=digest,
        target_table="tsunami.tsunami_sea_level_stations",
    )
    conn = _FakeConnection(
        table_columns={
            ("tsunami", "tsunami_sea_level_stations"): [
                "station_id",
                "provider_station_id",
                "latitude",
                "longitude",
            ]
        }
    )

    empty_loader = RegisteredLoader(
        dataset_id="tsunami_ts2_sea_level_stations",
        target_table="tsunami.tsunami_sea_level_stations",
        loader=lambda c, v: BatchLoadStats(rows_read=0, rows_inserted=0, rows_skipped_duplicate=0),
    )
    r_empty = orchestrate_artifact_import(
        conn, spec, run_id="r-empty", dry_run=False, loader=empty_loader
    )
    assert r_empty.outcome_status == "EMPTY_SOURCE"
    assert r_empty.outcome_status != "IDEMPOTENT_NOOP"
    assert r_empty.reason == "EMPTY_LOADER_OUTPUT"

    dup_loader = RegisteredLoader(
        dataset_id="tsunami_ts2_sea_level_stations",
        target_table="tsunami.tsunami_sea_level_stations",
        loader=lambda c, v: BatchLoadStats(rows_read=10, rows_inserted=0, rows_skipped_duplicate=10),
    )
    r_dup = orchestrate_artifact_import(
        conn, spec, run_id="r-dup", dry_run=False, loader=dup_loader
    )
    assert r_dup.outcome_status == "IDEMPOTENT_NOOP"
    assert r_dup.rows_read == 10
    assert r_dup.rows_skipped_duplicate == 10


def test_loader_exception_rolls_back_and_quarantines(tmp_path: Path) -> None:
    f = tmp_path / "stations.json"
    f.write_text("{}", encoding="utf-8")
    digest = compute_file_sha256(f)
    spec = ArtifactSpec(
        hazard_module="tsunami",
        dataset_id="tsunami_ts2_sea_level_stations",
        active_revision="TS2-V1",
        file_path=f.as_posix(),
        license_id="IOC UNESCO Open",
        license_status="APPROVED_OPEN",
        temporal_coverage="Historical",
        spatial_coverage="Türkiye",
        method_version="v1",
        artifact_class="OBSERVATION",
        expected_sha256=digest,
        target_table="tsunami.tsunami_sea_level_stations",
    )
    conn = _FakeConnection(
        table_columns={
            ("tsunami", "tsunami_sea_level_stations"): [
                "station_id",
                "provider_station_id",
                "latitude",
                "longitude",
            ]
        }
    )

    def _boom_loader(c: Any, _v: Any) -> BatchLoadStats:
        c.execute("INSERT INTO tsunami.tsunami_sea_level_stations VALUES ('partial')")
        raise ValueError("corrupted station coordinate")

    reg = RegisteredLoader(
        dataset_id="tsunami_ts2_sea_level_stations",
        target_table="tsunami.tsunami_sea_level_stations",
        loader=_boom_loader,
    )
    res = orchestrate_artifact_import(conn, spec, run_id="r-boom", dry_run=False, loader=reg)
    assert res.outcome_status == "FAILED"
    assert res.reason == "LOADER_EXCEPTION:ValueError"
    assert conn.committed_data == []  # Savepoint rolled back!
    assert len(conn.quarantine_rows) == 1
    assert len(conn.audit_rows) == 1
    assert conn.audit_rows[0]["outcome"] == "FAILED"


def test_audit_write_failure_raises_fail_closed(tmp_path: Path) -> None:
    f = tmp_path / "ok.json"
    f.write_text("{}", encoding="utf-8")
    digest = compute_file_sha256(f)
    spec = ArtifactSpec(
        hazard_module="tsunami",
        dataset_id="tsunami_ts2_sea_level_stations",
        active_revision="TS2-V1",
        file_path=f.as_posix(),
        license_id="IOC UNESCO Open",
        license_status="APPROVED_OPEN",
        temporal_coverage="Historical",
        spatial_coverage="Türkiye",
        method_version="v1",
        artifact_class="OBSERVATION",
        expected_sha256=digest,
        target_table="tsunami.tsunami_sea_level_stations",
    )
    conn = _FakeConnection(
        table_columns={
            ("tsunami", "tsunami_sea_level_stations"): [
                "station_id",
                "provider_station_id",
                "latitude",
                "longitude",
            ]
        },
        fail_audit=True,
    )
    with pytest.raises(AuditWriteError):
        orchestrate_artifact_import(conn, spec, run_id="r-auditfail", dry_run=True)


def test_scientific_record_and_accounting_validation() -> None:
    good = validate_scientific_record(
        {
            "entity_id": "TR-48",
            "unit": "mm",
            "event_date": "2024-07-15",
            "lat": 37.215,
            "lon": 28.363,
            "revision": "V2",
            "is_synthetic": False,
        },
        required_fields=("entity_id", "unit", "event_date"),
        expected_revision="V2",
        allowed_units=("mm", "m"),
        entity_field="entity_id",
        date_field="event_date",
        lat_field="lat",
        lon_field="lon",
    )
    assert good.valid is True

    bad = validate_scientific_record(
        {
            "entity_id": "",
            "unit": "furlongs",
            "event_date": "not-a-date",
            "lat": 95.0,
            "lon": float("nan"),
            "revision": "V1",
            "is_synthetic": True,
        },
        required_fields=("entity_id", "unit", "event_date"),
        expected_revision="V2",
        allowed_units=("mm",),
        entity_field="entity_id",
        date_field="event_date",
        lat_field="lat",
        lon_field="lon",
    )
    assert bad.valid is False
    assert len(bad.errors) >= 5

    # Accounting invariant check
    with pytest.raises(ValueError, match="accounting mismatch"):
        BatchLoadStats(rows_read=10, rows_inserted=5, rows_skipped_duplicate=2).validate_accounting()

    # Valid full accounting (inserted + skipped + rejected + missing == read)
    BatchLoadStats(
        rows_read=10, rows_inserted=5, rows_skipped_duplicate=2, rows_rejected=2, rows_missing=1
    ).validate_accounting()


def test_payload_validator_blocks_bad_payload_before_import(tmp_path: Path) -> None:
    f = tmp_path / "bad_payload.json"
    f.write_text('{"corrupt": true}', encoding="utf-8")
    digest = compute_file_sha256(f)
    spec = ArtifactSpec(
        hazard_module="tsunami",
        dataset_id="tsunami_ts2_sea_level_stations",
        active_revision="TS2-V1",
        file_path=f.as_posix(),
        license_id="IOC UNESCO Open",
        license_status="APPROVED_OPEN",
        temporal_coverage="Historical",
        spatial_coverage="Türkiye",
        method_version="v1",
        artifact_class="OBSERVATION",
        expected_sha256=digest,
        target_table="tsunami.tsunami_sea_level_stations",
    )
    conn = _FakeConnection(
        table_columns={
            ("tsunami", "tsunami_sea_level_stations"): [
                "station_id",
                "provider_station_id",
                "latitude",
                "longitude",
            ]
        }
    )
    reg = RegisteredLoader(
        dataset_id="tsunami_ts2_sea_level_stations",
        target_table="tsunami.tsunami_sea_level_stations",
        loader=lambda c, v: BatchLoadStats(1, 1, 0),
        payload_validator=lambda v: PayloadValidationResult(
            valid=False, errors=("missing_station_list",)
        ),
    )
    res = orchestrate_artifact_import(conn, spec, run_id="r-badpayload", dry_run=False, loader=reg)
    assert res.outcome_status == "QUARANTINED"
    assert res.reason == "PAYLOAD_VALIDATION_FAILED"
