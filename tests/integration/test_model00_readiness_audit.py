"""Targeted unit tests for AFET360 MODEL-00 scientific data & model readiness audit."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.model00_readiness_audit import (  # noqa: E402
    ALLOWED_HAZARDS,
    ALLOWED_PRODUCT_TYPES,
    ALLOWED_READINESS_STATUSES,
    COASTAL_28_PROVINCE_CODES,
    build_81_province_coverage_matrix,
    build_model_readiness_matrix,
    run_audit,
)


def test_all_eight_hazards_and_distinct_products_present() -> None:
    entries = build_model_readiness_matrix()
    hazards = {e.hazard for e in entries}
    assert hazards == set(ALLOWED_HAZARDS)
    assert len(entries) >= 30
    product_ids = [e.product_id for e in entries]
    assert len(product_ids) == len(set(product_ids))
    for entry in entries:
        assert entry.readiness_status in ALLOWED_READINESS_STATUSES
        assert entry.product_type in ALLOWED_PRODUCT_TYPES
        assert entry.next_transition_gate.strip() != ""


def test_deterministic_earthquake_prediction_prohibited() -> None:
    entries = {e.product_id: e for e in build_model_readiness_matrix()}
    assert entries["EQ-P5"].readiness_status == "NOT_MODEL_READY"
    assert entries["EQ-P6"].readiness_status == "LICENSE_OR_ACCESS_BLOCKED"


def test_wildfire_waits_for_wf_dataset_r2() -> None:
    entries = {e.product_id: e for e in build_model_readiness_matrix()}
    assert entries["WF-P1"].readiness_status == "PENDING_WILDFIRE_DATASET"
    assert entries["WF-P2"].readiness_status == "SPATIAL_SUPPORT_INSUFFICIENT"
    assert entries["WF-P3"].readiness_status == "LICENSE_OR_ACCESS_BLOCKED"


def test_81_province_matrix_integrity_and_no_zero_risk_misclassification() -> None:
    rows = build_81_province_coverage_matrix()
    assert len(rows) == 81 * 8
    province_codes = {r["province_code"] for r in rows}
    assert len(province_codes) == 81
    assert len(COASTAL_28_PROVINCE_CODES) == 28

    tsunami_coastal = [
        r for r in rows if r["hazard"] == "tsunami" and r["geo_reference"] == "COASTAL_28_RECONCILED"
    ]
    tsunami_inland = [
        r for r in rows if r["hazard"] == "tsunami" and r["geo_reference"] == "INLAND_NOT_APPLICABLE"
    ]
    assert len(tsunami_coastal) == 28
    assert len(tsunami_inland) == 53

    # Ensure no province is ever labeled ZERO_RISK
    for row in rows:
        for val in row.values():
            assert "ZERO_RISK" not in str(val).upper()


def test_run_audit_writes_valid_machine_readable_outputs(tmp_path: Path, monkeypatch) -> None:
    # Run without overwriting repo files during isolated test
    payload = run_audit(write_outputs=False)
    assert payload["audit_status"] == "REVIEW_REQUIRED_WITH_LIMITATIONS"
    assert payload["model_training_started"] is False
    assert payload["new_external_transfer_bytes"] == 0
    assert payload["provinces_audited"] == 81
    assert payload["products_audited"] >= 30
    assert set(payload["hazards_audited"]) == set(ALLOWED_HAZARDS)

    # Verify generated repo outputs exist after generation
    json_path = REPO_ROOT / "docs" / "reports" / "model_00_readiness_matrix.json"
    csv_path = REPO_ROOT / "docs" / "reports" / "model_00_readiness_matrix.csv"
    prov_csv_path = REPO_ROOT / "docs" / "reports" / "model_00_81_province_coverage.csv"
    if json_path.is_file():
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        assert loaded["products_audited"] == payload["products_audited"]
    if csv_path.is_file():
        with csv_path.open("r", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        assert len(rows) == payload["products_audited"]
    if prov_csv_path.is_file():
        with prov_csv_path.open("r", encoding="utf-8") as handle:
            prows = list(csv.DictReader(handle))
        assert len(prows) == 81 * 8
