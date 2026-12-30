"""Build deterministic MODEL-02R source bundle ZIP, SHA-256, and 8 executable Kaggle notebooks."""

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


def _hazard_execution_cell(product_id: str) -> str:
    if product_id == "DR-P1":
        return """# Steps 4-11: DR-P1 Real Data Verification, Training, Round-Trip Parity & Drive Upload
import numpy as np
from afet360_training.drought_trainer import run_drp1_training

DATA_FILE = WORK_DIR / "inputs" / "drp1_compact_timeseries_v1.npz"
if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID:
    shared_id = DRIVE_CLIENT.ensure_folder_path(
        ARCHIVE_ROOT_ID, "AFET360_Cloud_Outputs/model_training/v1/shared_data/drought"
    )
    remote_pkg = DRIVE_CLIENT.resolve_unique_child(shared_id, DATA_FILE.name)
    if remote_pkg is None:
        raise FileNotFoundError(
            f"Upload {DATA_FILE.name} to AFET360_Cloud_Outputs/model_training/v1/shared_data/drought/ before running."
        )
    dl_meta = DRIVE_CLIENT.download_file_verified(
        remote_pkg.file_id,
        DATA_FILE,
        expected_sha256=EXPECTED_DATA_SHA256 or None,
    )
    print("[DR-P1] Verified Drive input:", dl_meta)

if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified DR-P1 input package missing: {DATA_FILE}")
else:
    with np.load(str(DATA_FILE), allow_pickle=False) as d:
        years = d["years"]
        months = d["months"]
        series = d["spi3_national"]

    RESULT = run_drp1_training(
        work_dir=WORK_DIR,
        years=years,
        months=months,
        series=series,
        input_manifest_id="drp1_compact_timeseries_v1",
        execution_mode=ExecutionMode(EXECUTION_MODE),
        horizons=(1, 2, 3, 6),
        random_seed=RANDOM_SEED,
    )
print("[DR-P1] Execution status:", RESULT["status"])
if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID and RESULT["status"] == "COMPLETED_RESEARCH_RUN":
    out_folder = f"AFET360_Cloud_Outputs/model_training/v1/models/drought/{RESULT['run_id']}"
    out_id = DRIVE_CLIENT.ensure_folder_path(ARCHIVE_ROOT_ID, out_folder)
    for local_file in sorted((WORK_DIR / "models" / "drought" / RESULT["run_id"]).rglob("*")):
        if local_file.is_file():
            DRIVE_CLIENT.upload_file_verified(local_file, out_id, f"{out_folder}/{local_file.name}")
"""
    if product_id == "WF-P1":
        return """# Steps 4-11: WF-P1 Real 17-Column WF-DATASET-R3 Verification (batches/ + reports/ + checkpoints/)
import json
import numpy as np
from afet360_training.wf_r3_adapter import (
    adapt_wf_r3_records,
    extract_expected_hashes_from_commit_journal,
)
from afet360_training.wildfire_trainer import EXPECTED_WF_R3_CONTRACT, run_wfp1_training

PARTITIONS_DIR = WORK_DIR / "wf_dataset_r3_batches"
PARTITIONS_DIR.mkdir(parents=True, exist_ok=True)
partition_files = []
expected_hashes = {}
split_manifest = {}

if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID:
    ml_dir = DRIVE_CLIENT.resolve_unique_child(ARCHIVE_ROOT_ID, "ml_dataset")
    v1_dir = DRIVE_CLIENT.resolve_unique_child(ml_dir.file_id, "v1") if ml_dir else None
    batches_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "batches") if v1_dir else None
    reports_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "reports") if v1_dir else None
    ckpt_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "checkpoints") if v1_dir else None
    if not (batches_dir and reports_dir and ckpt_dir):
        raise FileNotFoundError("Read-only ml_dataset/v1/{batches,reports,checkpoints} not found on Drive.")

    # Load batch commit journal for mandatory expected SHA-256 hashes
    for child in DRIVE_CLIENT.list_children(ckpt_dir.file_id):
        if "journal" in child.name.lower() and child.name.endswith(".json"):
            j_path = WORK_DIR / child.name
            DRIVE_CLIENT.download_file_verified(child.file_id, j_path)
            expected_hashes.update(extract_expected_hashes_from_commit_journal(json.loads(j_path.read_text(encoding="utf-8"))))

    # Load training_split_manifest.json
    sm_file = DRIVE_CLIENT.resolve_unique_child(reports_dir.file_id, "training_split_manifest.json")
    if sm_file is None:
        raise FileNotFoundError("ml_dataset/v1/reports/training_split_manifest.json not found on Drive.")
    sm_path = WORK_DIR / "training_split_manifest.json"
    DRIVE_CLIENT.download_file_verified(sm_file.file_id, sm_path)
    split_manifest = json.loads(sm_path.read_text(encoding="utf-8"))

    # Download 36 Parquet partitions from batches/ with expected SHA-256
    for child in sorted(DRIVE_CLIENT.list_children(batches_dir.file_id), key=lambda c: c.name):
        if child.name.endswith(".parquet"):
            dst = PARTITIONS_DIR / child.name
            DRIVE_CLIENT.download_file_verified(
                child.file_id,
                dst,
                expected_sha256=expected_hashes.get(child.name),
                expected_size_bytes=child.size_bytes,
            )
            partition_files.append(dst)
else:
    partition_files = sorted(PARTITIONS_DIR.glob("*.parquet"))

if not partition_files:
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_DRIVE_PARTITIONS_NOT_STAGED", "precheck": PRECHECK, "verification_evidence": {"verified": False}}
    else:
        raise FileNotFoundError("No WF-DATASET-R3 Parquet partitions found under ml_dataset/v1/batches/.")
else:
    import pyarrow.parquet as pq
    records = []
    for p in partition_files:
        records.extend(pq.read_table(str(p)).to_pylist())

    adapted = adapt_wf_r3_records(
        records=records,
        split_manifest=split_manifest,
        partition_files=partition_files,
        expected_partition_sha256=expected_hashes,
        expected_contract=EXPECTED_WF_R3_CONTRACT,
    )
    if not adapted.verified:
        raise RuntimeError(f"WF-DATASET-R3 fail-closed verification failed: {adapted.reasons}")

    RESULT = run_wfp1_training(
        work_dir=WORK_DIR,
        features=adapted.features,
        feature_names=adapted.feature_names,
        labels=adapted.labels,
        splits=adapted.splits,
        event_groups=adapted.event_groups,
        input_manifest_id="wf_dataset_r3_drive_verified_17col",
        execution_mode=ExecutionMode(EXECUTION_MODE),
        expected_contract=EXPECTED_WF_R3_CONTRACT,
        partition_files=partition_files,
        expected_partition_sha256=expected_hashes,
        random_seed=RANDOM_SEED,
    )
print("[WF-P1] Execution status:", RESULT["status"])
if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID and RESULT["status"] == "COMPLETED_RESEARCH_RUN":
    for sub in ("models", "experiments"):
        local_root = WORK_DIR / sub / ("wildfire" if sub == "models" else "") / RESULT["run_id"]
        if local_root.is_dir():
            out_folder = f"AFET360_Cloud_Outputs/model_training/v1/{sub}/wildfire/{RESULT['run_id']}"
            out_id = DRIVE_CLIENT.ensure_folder_path(ARCHIVE_ROOT_ID, out_folder)
            for local_file in sorted(local_root.rglob("*")):
                if local_file.is_file():
                    DRIVE_CLIENT.upload_file_verified(local_file, out_id, f"{out_folder}/{local_file.name}")
"""
    if product_id == "EQ-P1_P2":
        return """# Steps 4-11: EQ-P1/P2 Real Statistical Seismology Study (NOT ML)
import numpy as np
from afet360_training.hazard_entrypoints import run_eq_p1_p2_study

DATA_FILE = WORK_DIR / "inputs" / "eq_p1_p2_catalog_package.npz"
if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified EQ-P1/P2 input package missing: {DATA_FILE}")
else:
    with np.load(str(DATA_FILE), allow_pickle=False) as d:
        RESULT = run_eq_p1_p2_study(
            work_dir=WORK_DIR,
            magnitudes=d["magnitudes"],
            aftershock_days=d["aftershock_days"],
            cutoff_day=float(d["cutoff_day"][0]),
            horizon_days=float(d["horizon_days"][0]),
            input_manifest_id="eq_p1_p2_verified",
            execution_mode=ExecutionMode(EXECUTION_MODE),
            random_seed=RANDOM_SEED,
        )
print("[EQ-P1/P2] Execution status:", RESULT["status"], RESULT.get("metrics"))
"""
    if product_id == "LS-P1":
        return """# Steps 4-11: LS-P1 Real Rize PU-Learning & 5 km Spatial Block CV
import numpy as np
from afet360_training.hazard_entrypoints import run_ls_p1_pu_training

DATA_FILE = WORK_DIR / "inputs" / "ls_p1_rize_slope_units.npz"
if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified LS-P1 input package missing: {DATA_FILE}")
else:
    with np.load(str(DATA_FILE), allow_pickle=False) as d:
        RESULT = run_ls_p1_pu_training(
            work_dir=WORK_DIR,
            features=d["features"],
            feature_names=tuple(str(x) for x in d["feature_names"]),
            positive_mask=d["positive_mask"],
            x_coords_m=d["x_coords_m"],
            y_coords_m=d["y_coords_m"],
            input_manifest_id="ls_p1_rize_verified",
            execution_mode=ExecutionMode(EXECUTION_MODE),
            random_seed=RANDOM_SEED,
        )
print("[LS-P1] Execution status:", RESULT["status"])
"""
    if product_id == "TS-P1_P2":
        return """# Steps 4-11: TS-P1/P2 Real 2D LSWE Offshore Physical Simulation (NOT ML)
import numpy as np
from afet360_training.hazard_entrypoints import run_ts_p1_p2_simulation

DATA_FILE = WORK_DIR / "inputs" / "ts_p1_p2_offshore_bathymetry.npz"
if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified TS-P1/P2 input package missing: {DATA_FILE}")
else:
    with np.load(str(DATA_FILE), allow_pickle=False) as d:
        RESULT = run_ts_p1_p2_simulation(
            work_dir=WORK_DIR,
            bathymetry_depth_m=d["bathymetry_depth_m"],
            dx_m=float(d["dx_m"][0]),
            dt_s=float(d["dt_s"][0]),
            n_steps=int(d["n_steps"][0]),
            source_center=(int(d["source_center"][0]), int(d["source_center"][1])),
            source_amplitude_m=float(d["source_amplitude_m"][0]),
            gauge_cell=(int(d["gauge_cell"][0]), int(d["gauge_cell"][1])),
            observed_arrival_s=float(d["observed_arrival_s"][0]),
            input_manifest_id="ts_p1_p2_verified",
            execution_mode=ExecutionMode(EXECUTION_MODE),
            random_seed=RANDOM_SEED,
        )
print("[TS-P1/P2] Execution status:", RESULT["status"], RESULT.get("metrics"))
"""
    if product_id == "AV-P1":
        return """# Steps 4-11: AV-P1 Real Buhler (2018) Topographic PRA Sensitivity (NOT ML)
import numpy as np
from afet360_training.hazard_entrypoints import run_av_p1_pra_sensitivity

DATA_FILE = WORK_DIR / "inputs" / "av_p1_pra_pilots.npz"
if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified AV-P1 input package missing: {DATA_FILE}")
else:
    with np.load(str(DATA_FILE), allow_pickle=False) as d:
        RESULT = run_av_p1_pra_sensitivity(
            work_dir=WORK_DIR,
            slope_deg=d["slope_deg"],
            ruggedness=d["ruggedness"],
            forest_fraction=d["forest_fraction"],
            input_manifest_id="av_p1_pra_verified",
            execution_mode=ExecutionMode(EXECUTION_MODE),
            random_seed=RANDOM_SEED,
        )
print("[AV-P1] Execution status:", RESULT["status"], RESULT.get("metrics"))
"""
    if product_id == "MET-P1":
        return """# MET-P1: Meteorology National Daily Climatology — HARD DATA READINESS GATE
# Blocked until 105/105 daily ERA5 packages are verified (currently 2/105).
if PRECHECK["can_execute_training"]:
    raise RuntimeError("MET-P1 requires 105/105 verified daily ERA5 packages before execution.")
RESULT = {"status": "BLOCKED_BY_DATA_READINESS_GATE", "precheck": PRECHECK}
print("[MET-P1]", RESULT["status"], PRECHECK["readiness_reasons"])
"""
    return """# FL-P1..P3: Flood — HARD DATA READINESS BLOCK
# Blocked until verified flood extent polygons (CEMS), DSI hydrometry, and bare-earth urban DTM exist.
assert not PRECHECK["can_execute_training"], "FL-P1..P3 must remain BLOCKED until verified flood labels exist."
RESULT = {"status": "BLOCKED_UNTIL_VERIFIED_FLOOD_LABELS", "precheck": PRECHECK}
print("[FL-P1]", RESULT["status"], PRECHECK["readiness_reasons"])
"""


def build_notebook(product_id: str, bundle_sha256: str) -> dict[str, Any]:
    """Generate a single executable MODEL-02R Kaggle notebook."""
    spec = PRODUCT_REGISTRY[product_id]
    cells: list[dict[str, Any]] = [
        _md_cell(
            f"# AFET360 MODEL-02R — {spec.product_id} ({spec.hazard.upper()})\n\n"
            f"- **Model Category:** `{spec.model_category.value}`\n"
            f"- **Geographic Scope:** {spec.geographic_scope}\n"
            f"- **Forecast Horizon:** {spec.forecast_horizon}\n"
            f"- **Validation Protocol:** {spec.validation_method}\n"
            f"- **Recommended Hardware:** {spec.recommended_hardware}\n"
            f"- **Safety Flags:** `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`, `raw_viirs_redownload=0 B`\n"
        ),
        _code_cell(
            f"""# Step 1-2: Runtime Configuration, Pinned Dependencies & Verified Source Bundle Extraction
import hashlib, os, sys, zipfile
from pathlib import Path

PRODUCT_ID = "{spec.product_id}"
EXECUTION_MODE = os.environ.get("AFET360_EXECUTION_MODE", "PRECHECK_ONLY")  # PRECHECK_ONLY | TRAINING_APPROVED
RANDOM_SEED = int(os.environ.get("AFET360_RANDOM_SEED", "42"))
EXPECTED_BUNDLE_SHA256 = "{bundle_sha256}"
EXPECTED_DATA_SHA256 = os.environ.get("AFET360_DATA_SHA256", "")
ERA5_DAILY_COMPLETED = int(os.environ.get("AFET360_ERA5_DAILY_COMPLETED", "2"))
GDRIVE_ROOT_FOLDER_ID = os.environ.get("GDRIVE_ROOT_FOLDER_ID", "")

WORK_DIR = Path("/kaggle/working/afet360_model02") if Path("/kaggle/working").exists() else Path("./.local/model02_work")
WORK_DIR.mkdir(parents=True, exist_ok=True)
IS_KAGGLE_PROD = Path("/kaggle/working").exists()

# Locate verified source bundle ZIP (NO unverified local fallback in Kaggle production mode!)
BUNDLE_CANDIDATES = [
    Path("/kaggle/input/afet360-model02-bundle/{BUNDLE_NAME}"),
    Path("/kaggle/working/{BUNDLE_NAME}"),
    Path("notebooks/model02/{BUNDLE_NAME}"),
]
bundle_path = next((p for p in BUNDLE_CANDIDATES if p.is_file()), None)
if bundle_path is None:
    raise FileNotFoundError(
        "Mandatory verified source bundle '{BUNDLE_NAME}' not found. "
        "Unverified local fallback is strictly forbidden."
    )

actual_sha = hashlib.sha256(bundle_path.read_bytes()).hexdigest()
if actual_sha.lower() != EXPECTED_BUNDLE_SHA256.lower():
    raise RuntimeError(f"Source bundle SHA-256 mismatch: {{actual_sha}} != {{EXPECTED_BUNDLE_SHA256}}")

extract_dir = WORK_DIR / "src"
extract_dir.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(bundle_path, "r") as zf:
    for info in zf.infolist():
        if info.filename.startswith("/") or ".." in Path(info.filename).parts:
            raise RuntimeError(f"Unsafe ZIP entry blocked: {{info.filename}}")
    zf.extractall(extract_dir)
sys.path.insert(0, str(extract_dir))

from afet360_training.security import assert_no_forbidden_packages, check_python_compatibility
py_ok, py_ver = check_python_compatibility()
assert py_ok, f"Unsupported Python version: {{py_ver}} (requires 3.10-3.13)"
assert_no_forbidden_packages(["numpy", "pandas", "pyarrow", "scikit-learn", "scipy", "httpx"])
print(f"[BOOT] Verified source bundle SHA-256={{actual_sha[:16]}}... | Python={{py_ver}} | Kaggle={{IS_KAGGLE_PROD}}")
"""
        ),
        _code_cell(
            """# Step 3: Google Drive Connection & Remote Checkpoint Ownership Check
from afet360_training.contracts import ExecutionMode
from afet360_training.drive_client import Model02DriveClient, load_drive_credentials
from afet360_training.engine import HazardTrainingRunner

DRIVE_CLIENT = None
try:
    from kaggle_secrets import UserSecretsClient
    _secrets_client = UserSecretsClient()
except Exception:
    _secrets_client = None

ARCHIVE_ROOT_ID = ""
try:
    _creds = load_drive_credentials(kaggle_secrets_client=_secrets_client)
    DRIVE_CLIENT = Model02DriveClient(_creds)
    ARCHIVE_ROOT_ID = DRIVE_CLIENT.resolve_archive_root_folder_id(GDRIVE_ROOT_FOLDER_ID or None)
    print("[DRIVE] OAuth credentials loaded safely; canonical AFET360_Cloud_Outputs root resolved.")
except Exception as exc:
    if IS_KAGGLE_PROD and EXECUTION_MODE == "TRAINING_APPROVED":
        raise
    print(f"[DRIVE] Offline/local precheck mode (no Drive credentials active): {type(exc).__name__}")

runner = HazardTrainingRunner(WORK_DIR)
PRECHECK = runner.precheck(
    PRODUCT_ID,
    execution_mode=ExecutionMode(EXECUTION_MODE),
    random_seed=RANDOM_SEED,
    era5_daily_completed=ERA5_DAILY_COMPLETED,
    drive_manifest_verified=False,  # Never hardcoded True; WF-P1 computes from real verification
)
print("[PRECHECK]", PRECHECK)
"""
        ),
        _code_cell(_hazard_execution_cell(product_id)),
        _code_cell(
            """# Step 12: Safe Shutdown & Final Audit Summary
if DRIVE_CLIENT is not None:
    DRIVE_CLIENT.close()
print("[FINAL] Product:", PRODUCT_ID, "| Mode:", EXECUTION_MODE, "| Status:", RESULT.get("status"))
"""
        ),
    ]
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> None:
    bundle_path, bundle_sha = build_source_bundle()
    print(f"Built {bundle_path.name} ({bundle_path.stat().st_size} B) SHA-256={bundle_sha}")
    for product_id, spec in PRODUCT_REGISTRY.items():
        nb = build_notebook(product_id, bundle_sha)
        nb_path = OUT_DIR / spec.notebook_filename
        nb_path.write_text(json.dumps(nb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        nb_sha = sha256_file(nb_path)
        (OUT_DIR / f"{spec.notebook_filename}.sha256").write_text(
            f"{nb_sha}  {spec.notebook_filename}\n", encoding="utf-8"
        )
        print(f"Built {spec.notebook_filename} SHA-256={nb_sha}")


if __name__ == "__main__":
    main()
