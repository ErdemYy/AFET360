"""Build deterministic MODEL-02R source bundle ZIP, SHA-256, and 8 executable Kaggle notebooks."""

from __future__ import annotations

import base64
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
BUNDLE_B64_NAME = "model02_bundle_base64.txt"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_source_bundle() -> tuple[Path, str, Path, str]:
    """Create a deterministic ZIP of scripts/afet360_training/, its Base64 transport file, and SHA-256 files."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = OUT_DIR / BUNDLE_NAME
    b64_path = OUT_DIR / BUNDLE_B64_NAME

    py_files = sorted(
        p for p in TRAINING_PKG_DIR.rglob("*.py") if "__pycache__" not in p.parts
    )
    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for py_file in py_files:
            arcname = (
                f"afet360_training/{py_file.relative_to(TRAINING_PKG_DIR).as_posix()}"
            )
            info = zipfile.ZipInfo(filename=arcname, date_time=(2026, 12, 30, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, py_file.read_bytes())

    zip_bytes = bundle_path.read_bytes()
    digest = sha256_file(bundle_path)
    (OUT_DIR / f"{BUNDLE_NAME}.sha256").write_text(
        f"{digest}  {BUNDLE_NAME}\n", encoding="utf-8"
    )

    b64_text = base64.b64encode(zip_bytes).decode("ascii") + "\n"
    b64_path.write_text(b64_text, encoding="utf-8")
    b64_digest = sha256_file(b64_path)
    (OUT_DIR / f"{BUNDLE_B64_NAME}.sha256").write_text(
        f"{b64_digest}  {BUNDLE_B64_NAME}\n", encoding="utf-8"
    )
    return bundle_path, digest, b64_path, b64_digest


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
    extract_partition_contracts_from_checkpoint,
    resolve_latest_checkpoint_pointer,
    resolve_unique_split_manifest_candidate,
)
from afet360_training.wildfire_trainer import EXPECTED_WF_R3_CONTRACT, run_wfp1_training

PARTITIONS_DIR = WORK_DIR / "wf_dataset_r3_batches"
PARTITIONS_DIR.mkdir(parents=True, exist_ok=True)
partition_files = []
expected_hashes = {}
expected_row_counts = {}
split_manifest = {}

if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID:
    ml_dir = DRIVE_CLIENT.resolve_unique_child(ARCHIVE_ROOT_ID, "ml_dataset")
    v1_dir = DRIVE_CLIENT.resolve_unique_child(ml_dir.file_id, "v1") if ml_dir else None
    batches_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "batches") if v1_dir else None
    reports_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "reports") if v1_dir else None
    ckpt_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "checkpoints") if v1_dir else None
    if not (batches_dir and reports_dir and ckpt_dir):
        raise FileNotFoundError("Read-only ml_dataset/v1/{batches,reports,checkpoints} not found on Drive.")

    # 1. Resolve checkpoint_latest.json -> versioned checkpoint_vXXXX.json (verified SHA-256)
    ptr_file = DRIVE_CLIENT.resolve_unique_child(ckpt_dir.file_id, "checkpoint_latest.json")
    if ptr_file is None:
        raise FileNotFoundError("ml_dataset/v1/checkpoints/checkpoint_latest.json not found on Drive.")
    ptr_path = WORK_DIR / "checkpoint_latest.json"
    DRIVE_CLIENT.download_file_verified(ptr_file.file_id, ptr_path)
    ckpt_filename, ckpt_expected_sha = resolve_latest_checkpoint_pointer(
        json.loads(ptr_path.read_text(encoding="utf-8"))
    )
    ckpt_file = DRIVE_CLIENT.resolve_unique_child(ckpt_dir.file_id, ckpt_filename)
    if ckpt_file is None:
        raise FileNotFoundError(f"Versioned checkpoint '{ckpt_filename}' referenced by checkpoint_latest.json not found.")
    ckpt_path = WORK_DIR / ckpt_filename
    DRIVE_CLIENT.download_file_verified(ckpt_file.file_id, ckpt_path, expected_sha256=ckpt_expected_sha)
    ckpt_payload = json.loads(ckpt_path.read_text(encoding="utf-8"))
    partition_contracts = extract_partition_contracts_from_checkpoint(ckpt_payload)
    if not partition_contracts:
        raise RuntimeError(f"No batch_commit_journal partition entries found in {ckpt_filename}.")
    expected_hashes = {name: str(meta["sha256"]) for name, meta in partition_contracts.items()}
    expected_row_counts = {
        name: int(meta["row_count"])
        for name, meta in partition_contracts.items()
        if meta.get("row_count") is not None
    }
    print(f"[WF-P1] Verified {ckpt_filename}: {len(expected_hashes)} partition contracts loaded from batch_commit_journal.")

    # 2. Resolve unique session-prefixed r2_*_training_split_manifest.json (fail-closed on ambiguity)
    report_children = DRIVE_CLIENT.list_children(reports_dir.file_id)
    sm_name = resolve_unique_split_manifest_candidate([c.name for c in report_children])
    sm_file = DRIVE_CLIENT.resolve_unique_child(reports_dir.file_id, sm_name)
    if sm_file is None:
        raise FileNotFoundError(f"Resolved split manifest '{sm_name}' could not be opened.")
    sm_path = WORK_DIR / sm_name
    DRIVE_CLIENT.download_file_verified(sm_file.file_id, sm_path)
    split_manifest = json.loads(sm_path.read_text(encoding="utf-8"))
    print(f"[WF-P1] Loaded split manifest: {sm_name} (assignments={len(split_manifest.get('assignments', {}))})")

    # 3. Download 36 Parquet partitions from batches/ with mandatory expected SHA-256
    for child in sorted(DRIVE_CLIENT.list_children(batches_dir.file_id), key=lambda c: c.name):
        if child.name.endswith(".parquet"):
            if child.name not in expected_hashes:
                raise RuntimeError(f"Unexpected Parquet partition not in batch_commit_journal: {child.name}")
            dst = PARTITIONS_DIR / child.name
            DRIVE_CLIENT.download_file_verified(
                child.file_id,
                dst,
                expected_sha256=expected_hashes[child.name],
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
    actual_row_counts = {}
    for p in partition_files:
        tbl = pq.read_table(str(p))
        actual_row_counts[p.name] = tbl.num_rows
        records.extend(tbl.to_pylist())

    adapted = adapt_wf_r3_records(
        records=records,
        split_manifest=split_manifest,
        partition_files=partition_files,
        expected_partition_sha256=expected_hashes,
        expected_partition_row_counts=expected_row_counts or None,
        actual_partition_row_counts=actual_row_counts,
        expected_contract=EXPECTED_WF_R3_CONTRACT,
    )
    if not adapted.verified:
        raise RuntimeError(f"WF-DATASET-R3 fail-closed verification failed: {adapted.reasons}")
    print(
        f"[WF-P1] WF-DATASET-R3 VERIFIED: partitions={adapted.partitions_verified}, rows={adapted.total_rows}, "
        f"pos={adapted.positives}, neg={adapted.valid_negatives}, excl={adapted.excluded_uncertain}, "
        f"groups={adapted.event_group_count}, spatial_holdout={adapted.spatial_holdout_rows}, "
        f"embargo_purged={adapted.embargo_purged_rows} (effective_embargo_h={adapted.effective_embargo_hours}, "
        f"gap_tr_va_h={adapted.train_to_val_gap_hours}, gap_va_te_h={adapted.val_to_test_gap_hours}), "
        f"leakage(event={adapted.leakage_count}, temporal={adapted.temporal_leakage_count}, "
        f"spatial={adapted.spatial_leakage_count}), empty_features={list(adapted.empty_feature_columns)}"
    )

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
from pathlib import Path
from afet360_training.earthquake_study import run_eq_p1_p2_real_study

DEFAULT_EQ_PACKAGE_SHA256 = "f0f10a128392be96bac9bc2daa71195697f9968e7ed7749afeb5d294fef2520d"
EXPECTED_EQ_SHA256 = EXPECTED_DATA_SHA256 or DEFAULT_EQ_PACKAGE_SHA256
DATA_FILE = WORK_DIR / "inputs" / "eq_p1_p2_compact_catalog_v1.npz"

if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID:
    shared_id = DRIVE_CLIENT.ensure_folder_path(
        ARCHIVE_ROOT_ID, "AFET360_Cloud_Outputs/model_training/v1/shared_data/earthquake"
    )
    remote_pkg = DRIVE_CLIENT.resolve_unique_child(shared_id, DATA_FILE.name)
    if remote_pkg is None:
        raise FileNotFoundError(
            f"Upload {DATA_FILE.name} to AFET360_Cloud_Outputs/model_training/v1/shared_data/earthquake/ before running."
        )
    dl_meta = DRIVE_CLIENT.download_file_verified(
        remote_pkg.file_id,
        DATA_FILE,
        expected_sha256=EXPECTED_EQ_SHA256,
    )
    print("[EQ-P1/P2] Verified Drive input:", dl_meta)
elif not DATA_FILE.is_file():
    _cands = [Path(".local/model02_packages/eq_p1_p2_compact_catalog_v1.npz")]
    if Path("/kaggle/input").is_dir():
        _cands.extend(sorted(Path("/kaggle/input").rglob("eq_p1_p2_compact_catalog_v1.npz")))
    for cand in _cands:
        if cand.is_file():
            DATA_FILE = cand
            break

if not DATA_FILE.is_file():
    if EXECUTION_MODE == "PRECHECK_ONLY":
        RESULT = {"status": "PRECHECK_ONLY_INPUT_NOT_STAGED", "precheck": PRECHECK}
    else:
        raise FileNotFoundError(f"Verified EQ-P1/P2 compact package missing: {DATA_FILE}")
else:
    RESULT = run_eq_p1_p2_real_study(
        work_dir=WORK_DIR,
        package_path=DATA_FILE,
        expected_package_sha256=EXPECTED_EQ_SHA256,
        execution_mode=ExecutionMode(EXECUTION_MODE),
        bootstrap_replicates=200,
        random_seed=RANDOM_SEED,
    )

print("[EQ-P1/P2] Execution status:", RESULT["status"], "| Peak RSS MiB:", RESULT.get("peak_rss_mib"))
if RESULT.get("metrics"):
    print("[EQ-P1/P2] Summary metrics:", RESULT["metrics"])
if DRIVE_CLIENT is not None and ARCHIVE_ROOT_ID and RESULT["status"] == "COMPLETED_RESEARCH_RUN":
    for sub in ("models", "experiments"):
        local_root = WORK_DIR / sub / ("earthquake" if sub == "models" else "") / RESULT["run_id"]
        if local_root.is_dir():
            out_folder = f"AFET360_Cloud_Outputs/model_training/v1/{sub}/earthquake/{RESULT['run_id']}"
            out_id = DRIVE_CLIENT.ensure_folder_path(ARCHIVE_ROOT_ID, out_folder)
            for local_file in sorted(local_root.rglob("*")):
                if local_file.is_file():
                    DRIVE_CLIENT.upload_file_verified(local_file, out_id, f"{out_folder}/{local_file.name}")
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


def build_notebook(
    product_id: str, bundle_sha256: str, b64_sha256: str
) -> dict[str, Any]:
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
            f"""# Step 1-2: Runtime Configuration, Auto-Discovery (Base64 or ZIP) & Mandatory SHA-256 Verification
import base64, hashlib, os, sys, zipfile
from pathlib import Path

PRODUCT_ID = "{spec.product_id}"
EXECUTION_MODE = os.environ.get("AFET360_EXECUTION_MODE", "PRECHECK_ONLY")  # PRECHECK_ONLY | TRAINING_APPROVED
RANDOM_SEED = int(os.environ.get("AFET360_RANDOM_SEED", "42"))
EXPECTED_BUNDLE_SHA256 = "{bundle_sha256}"
EXPECTED_B64_SHA256 = "{b64_sha256}"
EXPECTED_DATA_SHA256 = os.environ.get("AFET360_DATA_SHA256", "")
ERA5_DAILY_COMPLETED = int(os.environ.get("AFET360_ERA5_DAILY_COMPLETED", "2"))
GDRIVE_ROOT_FOLDER_ID = os.environ.get("GDRIVE_ROOT_FOLDER_ID", "")

WORK_DIR = Path("/kaggle/working/afet360_model02") if Path("/kaggle/working").exists() else Path("./.local/model02_work")
WORK_DIR.mkdir(parents=True, exist_ok=True)
IS_KAGGLE_PROD = Path("/kaggle/working").exists()

# Auto-discover verified source bundle (Base64 transport prevents Kaggle Dataset auto-unzip!)
def _find_bundle_source() -> tuple[str, Path]:
    direct_zip_candidates = [
        Path("/kaggle/working/{BUNDLE_NAME}"),
        Path("notebooks/model02/{BUNDLE_NAME}"),
    ]
    direct_b64_candidates = [
        Path("/kaggle/working/{BUNDLE_B64_NAME}"),
        Path("notebooks/model02/{BUNDLE_B64_NAME}"),
    ]
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        direct_b64_candidates.extend(sorted(kaggle_input.rglob("{BUNDLE_B64_NAME}")))
        direct_zip_candidates.extend(sorted(kaggle_input.rglob("{BUNDLE_NAME}")))
    for p in direct_b64_candidates:
        if p.is_file():
            return "b64", p
    for p in direct_zip_candidates:
        if p.is_file():
            return "zip", p
    raise FileNotFoundError(
        "Mandatory verified source bundle ('{BUNDLE_B64_NAME}' or '{BUNDLE_NAME}') not found "
        "under /kaggle/input, /kaggle/working, or notebooks/model02/. Unverified fallback is forbidden."
    )

src_kind, src_path = _find_bundle_source()
if src_kind == "b64":
    b64_bytes = src_path.read_bytes()
    actual_b64_sha = hashlib.sha256(b64_bytes).hexdigest()
    if actual_b64_sha.lower() != EXPECTED_B64_SHA256.lower():
        raise RuntimeError(f"Base64 bundle SHA-256 mismatch: {{actual_b64_sha}} != {{EXPECTED_B64_SHA256}}")
    bundle_path = WORK_DIR / "{BUNDLE_NAME}"
    bundle_path.write_bytes(base64.b64decode(b64_bytes.decode("ascii").strip()))
else:
    bundle_path = src_path

actual_sha = hashlib.sha256(bundle_path.read_bytes()).hexdigest()
if actual_sha.lower() != EXPECTED_BUNDLE_SHA256.lower():
    raise RuntimeError(f"Source bundle ZIP SHA-256 mismatch: {{actual_sha}} != {{EXPECTED_BUNDLE_SHA256}}")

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
print(f"[BOOT] Verified source bundle ({{src_kind}}={{src_path.name}}) ZIP SHA-256={{actual_sha[:16]}}... | Python={{py_ver}} | Kaggle={{IS_KAGGLE_PROD}}")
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


def build_wfp1r_notebook(bundle_sha256: str, b64_sha256: str) -> dict[str, Any]:
    """Build dedicated MODEL-03C WF-P1R Calibration & Imbalance Kaggle notebook (PRECHECK_ONLY default)."""
    nb = build_notebook("WF-P1", bundle_sha256, b64_sha256)
    # Update title markdown and execution cell to invoke WF-P1R separately from WF-P1
    nb["cells"][0] = _md_cell(
        """# AFET360 — MODEL-03C: WF-P1R Orman Yangını İyileştirme ve Kalibrasyon (Muğla Pilot AOI)

- **Ortam:** Private Kaggle CPU-Only (`<= 4 vCPU`, `0 B` yeni ham VIIRS indirmesi)
- **Varsayılan Mod:** `PRECHECK_ONLY` (gerçek eğitim yalnızca açık kullanıcı onayıyla `TRAINING_APPROVED` yapılarak başlatılır)
- **Korunan Sınırlar:** Mevcut `WF-P1` (`wf-p1-20261230T131038Z-33e26050`) değiştirilmez; tüm `WF-P1R` çıktıları ayrı `models/wildfire_p1r/` klasörüne yazılır. `LightGBM` engelli · `forecast_active=false` · `official_warning=false` · operasyonel durum `NOT_CALIBRATED`."""
    )
    nb["cells"][-2] = _code_cell(
        """# MODEL-03C WF-P1R: Read-Only Canonical WF-DATASET-R3 Verification + 7-Model Imbalance & Calibration Comparison
import json
import numpy as np
import pyarrow.parquet as pq
from afet360_training.contracts import ExecutionMode
from afet360_training.wf_r3_adapter import (
    adapt_wf_r3_records,
    extract_partition_contracts_from_checkpoint,
    resolve_latest_checkpoint_pointer,
    resolve_unique_split_manifest_candidate,
)
from afet360_training.wildfire_p1r import run_wf_p1r_calibration_study
from afet360_training.wildfire_trainer import EXPECTED_WF_R3_CONTRACT

if EXECUTION_MODE == "PRECHECK_ONLY":
    RESULT = run_wf_p1r_calibration_study(
        x_train=np.zeros((10, 4)), y_train=np.zeros(10, dtype=np.int32), event_groups_train=np.array(["g"] * 10),
        x_val=np.zeros((5, 4)), y_val=np.zeros(5, dtype=np.int32), event_groups_val=np.array(["g"] * 5),
        x_test=np.zeros((5, 4)), y_test=np.zeros(5, dtype=np.int32), event_groups_test=np.array(["g"] * 5),
        feature_names=["f0", "f1", "f2", "f3"],
        work_dir=WORK_DIR,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        random_seed=RANDOM_SEED,
    )
    print("[WF-P1R PRECHECK_ONLY]", RESULT)
else:
    if DRIVE_CLIENT is None or not ARCHIVE_ROOT_ID:
        raise RuntimeError("WF-P1R TRAINING_APPROVED requires verified Google Drive credentials (3 Kaggle Secrets).")

    PARTITIONS_DIR = WORK_DIR / "wf_dataset_r3_batches"
    PARTITIONS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Resolve read-only canonical archive: ARCHIVE_ROOT_ID (AFET360_Cloud_Outputs) / ml_dataset / v1 / {batches, reports, checkpoints}
    # NEVER call ensure_folder_path on read-only input folders.
    ml_dir = DRIVE_CLIENT.resolve_unique_child(ARCHIVE_ROOT_ID, "ml_dataset")
    v1_dir = DRIVE_CLIENT.resolve_unique_child(ml_dir.file_id, "v1") if ml_dir else None
    batches_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "batches") if v1_dir else None
    reports_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "reports") if v1_dir else None
    ckpt_dir = DRIVE_CLIENT.resolve_unique_child(v1_dir.file_id, "checkpoints") if v1_dir else None
    if not (batches_dir and reports_dir and ckpt_dir):
        raise FileNotFoundError("Read-only ml_dataset/v1/{batches,reports,checkpoints} not found on Drive.")

    # 2. Resolve checkpoint_latest.json -> versioned checkpoint_vXXXX.json (verified SHA-256)
    ptr_file = DRIVE_CLIENT.resolve_unique_child(ckpt_dir.file_id, "checkpoint_latest.json")
    if ptr_file is None:
        raise FileNotFoundError("ml_dataset/v1/checkpoints/checkpoint_latest.json not found on Drive.")
    ptr_path = WORK_DIR / "checkpoint_latest.json"
    DRIVE_CLIENT.download_file_verified(ptr_file.file_id, ptr_path)
    ckpt_filename, ckpt_expected_sha = resolve_latest_checkpoint_pointer(
        json.loads(ptr_path.read_text(encoding="utf-8"))
    )
    ckpt_file = DRIVE_CLIENT.resolve_unique_child(ckpt_dir.file_id, ckpt_filename)
    if ckpt_file is None:
        raise FileNotFoundError(f"Versioned checkpoint '{ckpt_filename}' referenced by checkpoint_latest.json not found.")
    ckpt_path = WORK_DIR / ckpt_filename
    DRIVE_CLIENT.download_file_verified(ckpt_file.file_id, ckpt_path, expected_sha256=ckpt_expected_sha)
    ckpt_payload = json.loads(ckpt_path.read_text(encoding="utf-8"))
    partition_contracts = extract_partition_contracts_from_checkpoint(ckpt_payload)
    if not partition_contracts:
        raise RuntimeError(f"No batch_commit_journal partition entries found in {ckpt_filename}.")
    expected_hashes = {name: str(meta["sha256"]) for name, meta in partition_contracts.items()}
    expected_row_counts = {
        name: int(meta["row_count"])
        for name, meta in partition_contracts.items()
        if meta.get("row_count") is not None
    }
    print(f"[WF-P1R] Verified {ckpt_filename}: {len(expected_hashes)} partition contracts loaded from batch_commit_journal.")

    # 3. Resolve unique session-prefixed r2_*_training_split_manifest.json from reports/ (fail-closed on ambiguity)
    report_children = DRIVE_CLIENT.list_children(reports_dir.file_id)
    sm_name = resolve_unique_split_manifest_candidate([c.name for c in report_children])
    sm_file = DRIVE_CLIENT.resolve_unique_child(reports_dir.file_id, sm_name)
    if sm_file is None:
        raise FileNotFoundError(f"Resolved split manifest '{sm_name}' could not be opened.")
    sm_path = WORK_DIR / sm_name
    DRIVE_CLIENT.download_file_verified(sm_file.file_id, sm_path)
    split_manifest = json.loads(sm_path.read_text(encoding="utf-8"))
    print(f"[WF-P1R] Loaded split manifest: {sm_name} (assignments={len(split_manifest.get('assignments', {}))})")

    # 4. Download & verify all 36 Parquet partitions from batches/ with duplicate & hash guards
    batch_children = [c for c in DRIVE_CLIENT.list_children(batches_dir.file_id) if c.name.endswith(".parquet")]
    seen_names = set()
    partition_files = []
    for child in sorted(batch_children, key=lambda c: c.name):
        if child.name in seen_names:
            raise RuntimeError(f"Duplicate Parquet partition in batches/: {child.name}")
        seen_names.add(child.name)
        if child.name not in expected_hashes:
            raise RuntimeError(f"Unexpected Parquet partition not in batch_commit_journal: {child.name}")
        dst = PARTITIONS_DIR / child.name
        DRIVE_CLIENT.download_file_verified(
            child.file_id,
            dst,
            expected_sha256=expected_hashes[child.name],
            expected_size_bytes=child.size_bytes,
        )
        partition_files.append(dst)

    missing_partitions = sorted(set(expected_hashes.keys()) - seen_names)
    if missing_partitions:
        raise FileNotFoundError(f"Missing Parquet partitions on Drive: {missing_partitions}")

    records = []
    actual_row_counts = {}
    for p in partition_files:
        tbl = pq.read_table(str(p))
        actual_row_counts[p.name] = tbl.num_rows
        records.extend(tbl.to_pylist())

    # 5. Real 17-column WF-DATASET-R3 adapter verification (fail-closed)
    adapted = adapt_wf_r3_records(
        records=records,
        split_manifest=split_manifest,
        partition_files=partition_files,
        expected_partition_sha256=expected_hashes,
        expected_partition_row_counts=expected_row_counts or None,
        actual_partition_row_counts=actual_row_counts,
        expected_contract=EXPECTED_WF_R3_CONTRACT,
    )
    if not adapted.verified:
        raise RuntimeError(f"WF-DATASET-R3 fail-closed verification failed: {adapted.reasons}")
    if EXPECTED_WF_R3_CONTRACT.get("total_rows") == 227168 and adapted.spatial_holdout_rows != 21824:
        raise RuntimeError(
            f"WF-DATASET-R3 spatial holdout count mismatch: got {adapted.spatial_holdout_rows}, expected 21824"
        )
    if adapted.leakage_count != 0 or adapted.temporal_leakage_count != 0 or adapted.spatial_leakage_count != 0:
        raise RuntimeError(
            f"WF-DATASET-R3 leakage detected: event={adapted.leakage_count}, "
            f"temporal={adapted.temporal_leakage_count}, spatial={adapted.spatial_leakage_count}"
        )
    print(
        f"[WF-P1R] WF-DATASET-R3 VERIFIED: partitions={adapted.partitions_verified}, rows={adapted.total_rows}, "
        f"pos={adapted.positives}, neg={adapted.valid_negatives}, excl={adapted.excluded_uncertain}, "
        f"groups={adapted.event_group_count}, spatial_holdout={adapted.spatial_holdout_rows}, "
        f"embargo_purged={adapted.embargo_purged_rows}, leakage=(0,0,0), "
        f"empty_features={list(adapted.empty_feature_columns)}"
    )

    # 6. Build TRAIN / VALIDATION / TEST / SPATIAL_HOLDOUT_TEST strictly from verified masks
    # Exclude NULL/-1 labels and EMBARGO_PURGED rows completely.
    sp_norm = np.char.upper(np.asarray(adapted.splits, dtype=str))
    sp_norm = np.where(sp_norm == "VAL", "VALIDATION", sp_norm)
    valid_lbl = (adapted.labels == 0) | (adapted.labels == 1)

    m_train = valid_lbl & (sp_norm == "TRAIN")
    m_val = valid_lbl & (sp_norm == "VALIDATION")
    m_test = valid_lbl & (sp_norm == "TEST")
    m_spatial = valid_lbl & (sp_norm == "SPATIAL_HOLDOUT_TEST")

    if not (np.any(m_train) and np.any(m_val) and np.any(m_test)):
        raise RuntimeError("Missing required non-empty TRAIN, VALIDATION, or TEST split after filtering NULL/-1 and EMBARGO_PURGED.")

    RESULT = run_wf_p1r_calibration_study(
        x_train=adapted.features[m_train],
        y_train=adapted.labels[m_train].astype(np.int32),
        event_groups_train=adapted.event_groups[m_train],
        x_val=adapted.features[m_val],
        y_val=adapted.labels[m_val].astype(np.int32),
        event_groups_val=adapted.event_groups[m_val],
        x_test=adapted.features[m_test],
        y_test=adapted.labels[m_test].astype(np.int32),
        event_groups_test=adapted.event_groups[m_test],
        x_spatial=adapted.features[m_spatial] if np.any(m_spatial) else None,
        y_spatial=adapted.labels[m_spatial].astype(np.int32) if np.any(m_spatial) else None,
        event_groups_spatial=adapted.event_groups[m_spatial] if np.any(m_spatial) else None,
        feature_names=list(adapted.feature_names),
        work_dir=WORK_DIR,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=RANDOM_SEED,
        max_cpu_threads=2,
    )

    # 7. Upload ALL verified WF-P1R artifacts to SEPARATE Drive folder with readback SHA-256 verification
    out_folder = f"AFET360_Cloud_Outputs/model_training/v1/models/wildfire_p1r/{RESULT['run_id']}"
    out_folder_id = DRIVE_CLIENT.ensure_folder_path(ARCHIVE_ROOT_ID, out_folder)
    local_run_dir = WORK_DIR / "models" / "wildfire_p1r" / RESULT["run_id"]
    uploaded_files = []
    for local_file in sorted(local_run_dir.rglob("*")):
        if local_file.is_file():
            up_meta = DRIVE_CLIENT.upload_file_verified(
                local_file,
                out_folder_id,
                f"{out_folder}/{local_file.name}",
                verify_readback=True,
            )
            uploaded_files.append(up_meta)
    RESULT["uploaded_drive_files"] = uploaded_files
    print(
        "[WF-P1R COMPLETED]",
        {k: v for k, v in RESULT.items() if k not in ("study_report", "uploaded_drive_files")},
        f"| uploaded_files={len(uploaded_files)}",
    )
"""
    )
    return nb


def main() -> None:
    bundle_path, bundle_sha, b64_path, b64_sha = build_source_bundle()
    print(
        f"Built {bundle_path.name} ({bundle_path.stat().st_size} B) SHA-256={bundle_sha}"
    )
    print(f"Built {b64_path.name} ({b64_path.stat().st_size} B) SHA-256={b64_sha}")
    for product_id, spec in PRODUCT_REGISTRY.items():
        nb = build_notebook(product_id, bundle_sha, b64_sha)
        nb_path = OUT_DIR / spec.notebook_filename
        nb_path.write_text(
            json.dumps(nb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        nb_sha = sha256_file(nb_path)
        (OUT_DIR / f"{spec.notebook_filename}.sha256").write_text(
            f"{nb_sha}  {spec.notebook_filename}\n", encoding="utf-8"
        )
        print(f"Built {spec.notebook_filename} SHA-256={nb_sha}")

    wfp1r_name = "AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb"
    wfp1r_nb = build_wfp1r_notebook(bundle_sha, b64_sha)
    wfp1r_path = OUT_DIR / wfp1r_name
    wfp1r_path.write_text(
        json.dumps(wfp1r_nb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    wfp1r_sha = sha256_file(wfp1r_path)
    (OUT_DIR / f"{wfp1r_name}.sha256").write_text(
        f"{wfp1r_sha}  {wfp1r_name}\n", encoding="utf-8"
    )
    print(f"Built {wfp1r_name} SHA-256={wfp1r_sha}")


if __name__ == "__main__":
    main()
