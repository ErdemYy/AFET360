"""Build deterministic MODEL-02 source bundle ZIP, SHA-256, and 8 production Kaggle notebooks."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from afet360_training.registry import PRODUCT_REGISTRY

REPO_ROOT = Path(__file__).resolve().parent.parent
TRAINING_PKG_DIR = REPO_ROOT / "scripts" / "afet360_training"
OUT_DIR = REPO_ROOT / "notebooks" / "model02"
BUNDLE_NAME = "afet360_model02_source_bundle.zip"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_source_bundle() -> tuple[Path, str]:
    """Create a deterministic ZIP of scripts/afet360_training/ and its SHA-256 file."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = OUT_DIR / BUNDLE_NAME

    py_files = sorted(
        p for p in TRAINING_PKG_DIR.rglob("*.py") if "__pycache__" not in p.parts
    )
    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for py_file in py_files:
            arcname = f"afet360_training/{py_file.relative_to(TRAINING_PKG_DIR).as_posix()}"
            info = zipfile.ZipInfo(filename=arcname, date_time=(2026, 12, 30, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, py_file.read_bytes())

    digest = sha256_file(bundle_path)
    (OUT_DIR / f"{BUNDLE_NAME}.sha256").write_text(
        f"{digest}  {BUNDLE_NAME}\n", encoding="utf-8"
    )
    return bundle_path, digest


def _md_cell(text: str) -> dict[str, Any]:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.splitlines()],
    }


def _code_cell(code: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.splitlines()],
    }


def _hazard_specific_cell(product_id: str) -> str:
    if product_id == "DR-P1":
        return """# DR-P1: Drought Research Baseline (81 provinces, 115 basins, 1/2/3/6-month horizons)
# Models: Persistence, Seasonal Climatology, Damped Anomaly Persistence, AR/ARIMA, safe HistGradientBoosting
# Protocol: DROUGHT-9R leakage-free folds (1991-2015 train / 2016-2020 val / 2021-2025 test), embargo=max(L, k-1)
# Strict separation: fixed 1991-2020 retrospective index vs train-only fitted index; no SEAS5 hindcast claimed.
if PRECHECK["can_execute_training"]:
    print("[DR-P1] TRAINING_APPROVED active. Ready to load verified SPI V2 / SPEI V2 / SSMI V2 / SRI V3 from Drive.")
    print("[DR-P1] Metrics: RMSE, MAE, MSESS, Brier, CRPS, Skill Score. Baseline Beat Gate enforced.")
else:
    print("[DR-P1] PRECHECK_ONLY mode: no training executed. Set EXECUTION_MODE='TRAINING_APPROVED' to run.")
"""
    if product_id == "WF-P1":
        return """# WF-P1: Wildfire Mugla Pilot (WF-DATASET-R3 — 36/36 partitions, 227,168 rows, 595 pos / 156,835 neg / 69,738 excluded, 439 groups)
# Mandatory pre-training verification: independent streaming SHA-256, schema, split row accounting, 0 leakage.
# Never treat 69,738 excluded/uncertain rows as negative; LightGBM security block remains active.
# Retrospective ERA5 != operational NWP forecast; Mugla pilot scope only (not national Turkey).
EXPECTED_WF_R3 = {
    "partitions": 36,
    "total_rows": 227168,
    "positives": 595,
    "valid_negatives": 156835,
    "excluded_uncertain": 69738,
    "event_groups": 439,
    "leakage": 0,
}
print("[WF-P1] Expected WF-DATASET-R3 contract:", EXPECTED_WF_R3)
if PRECHECK["can_execute_training"]:
    print("[WF-P1] TRAINING_APPROVED + Drive verification passed. Ready to train LogisticRegression, RF, HistGradientBoosting.")
    print("[WF-P1] Primary metric: PR-AUC (+ ROC-AUC, Precision, Recall, F1, Brier, Reliability, FAR, Event-level, Spatial Holdout).")
else:
    print("[WF-P1] Blocked or PRECHECK_ONLY. Verify Drive WF-DATASET-R3 SHA-256 & set EXECUTION_MODE='TRAINING_APPROVED'.")
"""
    if product_id == "EQ-P1_P2":
        return """# EQ-P1/P2: Earthquake Statistical Seismology (NOT ML training)
# EQ-P1: Catalog completeness (Mc) & b-value (103,832 canonical events)
# EQ-P2: Homogeneous Poisson -> Omori-Utsu -> Temporal ETAS (15 aftershock sequences, 6,656 members, fixed forward cutoff)
# EQ-P5/P6 deterministic time/location/magnitude prediction is PERMANENTLY FORBIDDEN.
if PRECHECK["can_execute_training"]:
    print("[EQ-P1/P2] TRAINING_APPROVED active. Ready to run statistical seismology evaluation.")
else:
    print("[EQ-P1/P2] PRECHECK_ONLY mode: no execution performed.")
"""
    if product_id == "LS-P1":
        return """# LS-P1: Landslide Rize Pilot PU-Learning (1,211 Zenodo polygons, 2,332.77 km2 slope units)
# Models: Slope-only -> Frequency Ratio -> PU Logistic Regression -> PU Random Forest (5-fold 5 km spatial block CV)
# Unlabeled units are NEVER true negatives (negative_label_count=0). No calibrated event probability claimed.
if PRECHECK["can_execute_training"]:
    print("[LS-P1] TRAINING_APPROVED active. Ready to run Rize PU-learning 5 km spatial block CV.")
else:
    print("[LS-P1] PRECHECK_ONLY mode: no training executed.")
"""
    if product_id == "TS-P1_P2":
        return """# TS-P1/P2: Tsunami Physical Offshore Simulation (NOT ML training)
# Okada analytical source + 2D LSWE offshore propagation; arrival time & polarity QA; CFL/datum/grid checks.
# Coastal inundation (TS-P3) remains strictly BLOCKED (30 m DSM != coastal DTM/bathymetry).
if PRECHECK["can_execute_training"]:
    print("[TS-P1/P2] TRAINING_APPROVED active. Ready to run offshore physical verification.")
else:
    print("[TS-P1/P2] PRECHECK_ONLY mode: no simulation executed.")
"""
    if product_id == "AV-P1":
        return """# AV-P1: Avalanche Topographic PRA Sensitivity (NOT ML training)
# 6 mountainous pilots (643 PRA polygons); parameter sensitivity & spatial consistency.
# 0/11 trainable events; empirical probability and avalanche warnings are forbidden.
if PRECHECK["can_execute_training"]:
    print("[AV-P1] TRAINING_APPROVED active. Ready to run PRA sensitivity analysis.")
else:
    print("[AV-P1] PRECHECK_ONLY mode: no sensitivity run executed.")
"""
    if product_id == "MET-P1":
        return """# MET-P1: Meteorology National Daily Climatology — READINESS GATE
# Blocked until 105/105 daily ERA5 packages are verified (currently 2/105; CDS 27df0cb6-2b05-4001-bacf-3d27020e20d7 queued).
assert not PRECHECK["can_execute_training"] or ERA5_DAILY_COMPLETED >= 105, "MET-P1 blocked until 105/105 ERA5."
print("[MET-P1] Readiness status:", PRECHECK["readiness_status"], PRECHECK["readiness_reasons"])
"""
    return """# FL-P1..P3: Flood — HARD READINESS BLOCK
# Blocked until verified flood extent polygons (CEMS), DSI hydrometry, and bare-earth urban DTM exist.
# Never generate synthetic flood labels or placeholder metrics.
assert not PRECHECK["can_execute_training"], "FL-P1..P3 must remain BLOCKED until verified flood labels exist."
print("[FL-P1] Readiness status:", PRECHECK["readiness_status"], PRECHECK["readiness_reasons"])
"""


def build_notebook(product_id: str, bundle_sha256: str) -> Path:
    spec = PRODUCT_REGISTRY[product_id]
    nb_path = OUT_DIR / spec.notebook_filename

    header_md = f"""# AFET360 MODEL-02 — `{spec.product_id}` ({spec.hazard.upper()})

- **Model Category:** `{spec.model_category.value}`
- **Geographic Scope:** {spec.geographic_scope}
- **Forecast Horizon:** {spec.forecast_horizon}
- **Validation Method:** {spec.validation_method}
- **Recommended Kaggle Hardware:** {spec.recommended_hardware}
- **Default Execution Mode:** `PRECHECK_ONLY` (explicit user approval required for `TRAINING_APPROVED`)
- **Scientific Guardrails:** `forecast_active=false` · `official_warning=false` · `LightGBM BLOCKED` · `Raw VIIRS 0 B`
- **Drive Archive Target:** `AFET360_Cloud_Outputs/model_training/v1/` (`production/` and `ml_dataset/v1/` remain READ-ONLY)
"""

    config_code = f"""# Cell 1: Configuration, Security Guard, and Source Bundle SHA-256 Verification
import os
import sys
import zipfile
from pathlib import Path

PRODUCT_ID = "{spec.product_id}"
EXECUTION_MODE = "PRECHECK_ONLY"  # Change to "TRAINING_APPROVED" only after explicit user approval
RANDOM_SEED = 42
EXPECTED_BUNDLE_SHA256 = "{bundle_sha256}"
ERA5_DAILY_COMPLETED = 2
DRIVE_MANIFEST_VERIFIED = False
FLOOD_LABELS_VERIFIED = False

WORK_DIR = Path(os.environ.get("AFET360_WORK_DIR", "/kaggle/working/afet360_model02"))
WORK_DIR.mkdir(parents=True, exist_ok=True)

# Locate source bundle (Kaggle input or local repo notebooks/model02/)
BUNDLE_CANDIDATES = [
    Path("/kaggle/input/afet360-model02-bundle/{BUNDLE_NAME}"),
    Path("{BUNDLE_NAME}"),
    Path("notebooks/model02/{BUNDLE_NAME}"),
]
BUNDLE_PATH = next((p for p in BUNDLE_CANDIDATES if p.is_file()), None)
if BUNDLE_PATH is not None:
    import hashlib
    actual_sha = hashlib.sha256(BUNDLE_PATH.read_bytes()).hexdigest()
    assert actual_sha == EXPECTED_BUNDLE_SHA256, f"Bundle SHA-256 mismatch: {{actual_sha}} != {{EXPECTED_BUNDLE_SHA256}}"
    extract_dir = WORK_DIR / "src"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BUNDLE_PATH, "r") as zf:
        zf.extractall(extract_dir)
    if str(extract_dir) not in sys.path:
        sys.path.insert(0, str(extract_dir))
    print(f"Verified source bundle SHA-256: {{actual_sha[:16]}}...")
else:
    # Local offline development fallback
    local_scripts = Path("scripts").resolve()
    if local_scripts.is_dir() and str(local_scripts) not in sys.path:
        sys.path.insert(0, str(local_scripts))
    print("Source bundle ZIP not mounted; using local scripts/ package.")
"""

    precheck_code = """# Cell 2: Dependency Security Gate, Google Drive Secret Check (Masked), and Readiness Gate
from afet360_training.contracts import ExecutionMode, GoogleDriveLayout
from afet360_training.engine import HazardTrainingRunner, KaggleTimeGuard
from afet360_training.security import KAGGLE_SECRET_NAMES, assert_no_forbidden_packages, mask_secrets

# Security gate: block vulnerable packages (LightGBM)
assert_no_forbidden_packages(["numpy", "scipy", "scikit-learn", "pandas", "pyarrow"])

# Check Kaggle Secrets availability without printing secret values
secret_status = {name: bool(os.environ.get(name)) for name in KAGGLE_SECRET_NAMES}
print("Drive secret env presence (values never printed):", secret_status)

# Verify Google Drive archive layout & read-only guard
DRIVE_LAYOUT = GoogleDriveLayout()
print("Drive training root:", DRIVE_LAYOUT.training_root)
print("Drive read-only roots:", DRIVE_LAYOUT.readonly_roots)

TIME_GUARD = KaggleTimeGuard(max_runtime_seconds=11.0 * 3600.0)
RUNNER = HazardTrainingRunner(WORK_DIR)
PRECHECK = RUNNER.precheck(
    PRODUCT_ID,
    execution_mode=ExecutionMode(EXECUTION_MODE),
    random_seed=RANDOM_SEED,
    era5_daily_completed=ERA5_DAILY_COMPLETED,
    drive_manifest_verified=DRIVE_MANIFEST_VERIFIED,
    flood_labels_verified=FLOOD_LABELS_VERIFIED,
)
print(mask_secrets(str(PRECHECK)))
"""

    hazard_code = _hazard_specific_cell(product_id)

    nb = {
        "cells": [
            _md_cell(header_md),
            _code_cell(config_code),
            _code_cell(precheck_code),
            _code_cell(hazard_code),
        ],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path.write_text(json.dumps(nb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    nb_sha = sha256_file(nb_path)
    nb_path.with_suffix(".ipynb.sha256").write_text(
        f"{nb_sha}  {nb_path.name}\n", encoding="utf-8"
    )
    return nb_path


def main() -> None:
    bundle_path, bundle_sha = build_source_bundle()
    print(f"Built bundle: {bundle_path.name} ({bundle_path.stat().st_size} B) SHA-256={bundle_sha}")
    for product_id in PRODUCT_REGISTRY:
        nb_path = build_notebook(product_id, bundle_sha)
        print(f"Built notebook: {nb_path.name} ({nb_path.stat().st_size} B)")


if __name__ == "__main__":
    main()
