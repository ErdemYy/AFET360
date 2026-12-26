"""DROUGHT-10 Final Backend Review, Importer Isolation, 190 OpenAPI & Codex Handoff Tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.drought_dr10_artifact_importer import (
    assert_isolated_test_database,
    import_bounded_slice_dry_run_or_isolated,
    validate_artifact_for_import,
)
from scripts.drought_dr10_final_audit import (
    MIGRATION_CHAIN,
    audit_live_openapi,
)


def test_dr10_importer_isolated_db_guard_and_idempotent_dry_run(tmp_path: Path) -> None:
    # Permanent user DBs MUST be strictly rejected!
    with pytest.raises(RuntimeError, match="non-isolated"):
        assert_isolated_test_database("afet360")
    with pytest.raises(RuntimeError, match="non-isolated"):
        assert_isolated_test_database("postgres")
    assert_isolated_test_database("afet360_test_dr10_isolated")

    # SHA-256 & license allowlist validation
    f = tmp_path / "sample.json"
    f.write_text('{"ok": true}', encoding="utf-8")
    with pytest.raises(ValueError, match="not in ALLOWED_LICENSES"):
        validate_artifact_for_import(
            f,
            expected_sha256="0" * 64,
            dataset_revision="V1",
            license_id="UNKNOWN_RESTRICTED",
        )
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_artifact_for_import(
            f,
            expected_sha256="0" * 64,
            dataset_revision="V1",
            license_id="CC-BY-4.0",
        )

    # Duplicate collapsing & synthetic quarantine in dry-run
    rows = [
        {
            "entity_type": "NATIONAL",
            "entity_id": "TUR",
            "crop_id": "WHEAT",
            "observation_year": 2024,
            "source_revision": "WDI",
            "is_synthetic": False,
        },
        {
            "entity_type": "NATIONAL",
            "entity_id": "TUR",
            "crop_id": "WHEAT",
            "observation_year": 2024,
            "source_revision": "WDI",
            "is_synthetic": False,
        },
        {
            "entity_type": "NATIONAL",
            "entity_id": "TUR",
            "crop_id": "WHEAT",
            "observation_year": 2023,
            "source_revision": "SYN",
            "is_synthetic": True,
        },
    ]
    res = import_bounded_slice_dry_run_or_isolated(
        rows, database_name="afet360_test_dr10_unit", dry_run=True
    )
    assert res["accepted_rows"] == 1
    assert res["skipped_duplicate_rows"] == 1
    assert res["rejected_rows"] == 1


def test_dr10_exact_190_openapi_get_migration_chain_and_handoff_docs() -> None:
    oa = audit_live_openapi()
    assert oa["total_drought_get_endpoints"] == 190
    assert oa["write_endpoints_count"] == 0

    repo_root = Path(__file__).resolve().parents[2]
    alembic_dir = repo_root / "infrastructure" / "alembic" / "versions"
    for rev, down_rev in MIGRATION_CHAIN:
        matches = list(alembic_dir.glob(f"{rev[:7]}*.py"))
        assert matches, f"Missing migration file for {rev}"
        txt = matches[0].read_text(encoding="utf-8")
        assert f'revision = "{rev}"' in txt
        assert f'down_revision = "{down_rev}"' in txt

    # Verify all 8 mandatory Codex Frontend Handoff docs exist
    drought_docs = repo_root / "docs" / "drought"
    for fname in (
        "DROUGHT_FRONTEND_HANDOFF.md",
        "DROUGHT_FRONTEND_ROUTE_MATRIX.md",
        "DROUGHT_FRONTEND_API_PARITY_MATRIX.md",
        "DROUGHT_FRONTEND_MAP_LAYER_CONTRACT.md",
        "DROUGHT_FRONTEND_CHART_CONTRACT.md",
        "DROUGHT_FRONTEND_DATA_STATE_MATRIX.md",
        "DROUGHT_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md",
        "DROUGHT_FRONTEND_ACCEPTANCE_PLAN.md",
    ):
        assert (drought_docs / fname).exists(), f"Missing handoff doc: {fname}"
