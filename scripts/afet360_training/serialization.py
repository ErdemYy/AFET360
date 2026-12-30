"""Safe, pickle-free full-model serialization and mandatory round-trip parity verification.

Every model is serialized completely (all tree structures, coefficients, scalers,
imputers, AR parameters, or physical simulation parameters) using NPZ (`allow_pickle=False`)
+ JSON metadata + SHA-256 sidecars. Untrusted pickle files are NEVER loaded.

Mandatory round-trip protocol:
    fit -> predict -> serialize -> reload -> predict -> parity check
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .security import SafeArtifactStore, compute_sha256, verify_sha256


class ModelParityError(RuntimeError):
    """Raised when a reloaded model's predictions diverge beyond numerical tolerance."""


@dataclass(frozen=True)
class SerializedModelRecord:
    """Result of full-model serialization + round-trip parity check."""

    algorithm_name: str
    model_format: str
    npz_path: str
    npz_sha256: str
    meta_path: str
    meta_sha256: str
    max_abs_diff: float
    parity_tolerance: float
    parity_passed: bool


def _sigmoid(x: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
    clipped = np.clip(x, -500.0, 500.0)
    return np.asarray(1.0 / (1.0 + np.exp(-clipped)), dtype=np.float64)


class ReloadedModel:
    """Executable predictor reconstructed strictly from pickle-free NPZ + JSON artifacts."""

    def __init__(self, metadata: dict[str, Any], arrays: dict[str, np.ndarray[Any, Any]]) -> None:
        self.metadata = metadata
        self.arrays = arrays
        self.model_type = str(metadata["model_type"])

    def predict(self, x: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        """Run exact inference from the reconstructed full model."""
        x_arr = np.asarray(x, dtype=np.float64)
        if x_arr.ndim == 1:
            x_arr = x_arr.reshape(-1, 1)

        if self.model_type == "prevalence_baseline":
            p = float(self.arrays["prevalence"][0])
            return np.full(x_arr.shape[0], p, dtype=np.float64)

        if self.model_type == "logistic_regression":
            x_proc = self._apply_preprocess(x_arr)
            coef = self.arrays["coef"]
            intercept = self.arrays["intercept"]
            logits = x_proc @ coef.reshape(-1) + float(intercept[0])
            return _sigmoid(logits)

        if self.model_type == "random_forest_classifier":
            x_proc = self._apply_preprocess(x_arr)
            n_trees = int(self.metadata["n_trees"])
            probs = np.zeros(x_proc.shape[0], dtype=np.float64)
            for idx in range(n_trees):
                probs += self._predict_cart_tree(x_proc, idx)
            return probs / max(1, n_trees)

        if self.model_type == "hist_gbdt_classifier":
            x_proc = self._apply_preprocess(x_arr)
            n_trees = int(self.metadata["n_trees"])
            raw = np.full(x_proc.shape[0], float(self.arrays["baseline_prediction"][0]), dtype=np.float64)
            for idx in range(n_trees):
                raw += self._predict_hgb_tree(x_proc, idx)
            return _sigmoid(raw)

        if self.model_type == "hist_gbdt_regressor":
            x_proc = self._apply_preprocess(x_arr)
            n_trees = int(self.metadata["n_trees"])
            raw = np.full(x_proc.shape[0], float(self.arrays["baseline_prediction"][0]), dtype=np.float64)
            for idx in range(n_trees):
                raw += self._predict_hgb_tree(x_proc, idx)
            return raw

        if self.model_type == "linear_ridge":
            x_proc = self._apply_preprocess(x_arr)
            return np.asarray(
                x_proc @ self.arrays["coef"].reshape(-1) + float(self.arrays["intercept"][0]),
                dtype=np.float64,
            )

        if self.model_type == "drought_persistence":
            return x_arr[:, 0].copy()

        if self.model_type == "drought_seasonal_climatology":
            # x[:, 0] is target calendar month (1..12)
            months = np.asarray(x_arr[:, 0], dtype=np.int64) - 1
            clim = self.arrays["monthly_means"]
            return clim[np.clip(months, 0, 11)]

        if self.model_type == "drought_damped_persistence":
            phi = float(self.arrays["phi"][0])
            mean_val = float(self.arrays["train_mean"][0])
            lead = int(self.metadata["lead_months"])
            return mean_val + (phi**lead) * (x_arr[:, 0] - mean_val)

        if self.model_type == "drought_ar":
            coefs = self.arrays["ar_coefs"]
            intercept_val = float(self.arrays["ar_intercept"][0])
            # x_arr columns are lags [y_t, y_{t-1}, ...]
            return np.asarray(x_arr @ coefs + intercept_val, dtype=np.float64)

        if self.model_type == "frequency_ratio":
            edges = self.arrays["bin_edges"]
            weights = self.arrays["bin_weights"]
            bin_idx = np.clip(np.digitize(x_arr[:, 0], edges) - 1, 0, len(weights) - 1)
            return np.asarray(weights[bin_idx], dtype=np.float64)

        raise ValueError(f"Unsupported serialized model_type: {self.model_type}")

    def _apply_preprocess(self, x_arr: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        out = x_arr.copy()
        if "imputer_medians" in self.arrays:
            medians = self.arrays["imputer_medians"]
            nan_mask = ~np.isfinite(out)
            if np.any(nan_mask):
                col_idx = np.where(nan_mask)[1]
                out[nan_mask] = medians[col_idx]
        if "scaler_mean" in self.arrays and "scaler_scale" in self.arrays:
            scale = np.where(self.arrays["scaler_scale"] == 0.0, 1.0, self.arrays["scaler_scale"])
            out = (out - self.arrays["scaler_mean"]) / scale
        return out

    def _predict_cart_tree(self, x: np.ndarray[Any, Any], tree_idx: int) -> np.ndarray[Any, Any]:
        left = self.arrays[f"t{tree_idx}_children_left"]
        right = self.arrays[f"t{tree_idx}_children_right"]
        feat = self.arrays[f"t{tree_idx}_feature"]
        thresh = self.arrays[f"t{tree_idx}_threshold"]
        pos_prob = self.arrays[f"t{tree_idx}_pos_prob"]
        n_samples = x.shape[0]
        out = np.empty(n_samples, dtype=np.float64)
        for i in range(n_samples):
            node = 0
            while left[node] != -1:
                if x[i, feat[node]] <= thresh[node]:
                    node = int(left[node])
                else:
                    node = int(right[node])
            out[i] = pos_prob[node]
        return out

    def _predict_hgb_tree(self, x: np.ndarray[Any, Any], tree_idx: int) -> np.ndarray[Any, Any]:
        left = self.arrays[f"h{tree_idx}_left"]
        right = self.arrays[f"h{tree_idx}_right"]
        feat = self.arrays[f"h{tree_idx}_feature"]
        thresh = self.arrays[f"h{tree_idx}_threshold"]
        is_leaf = self.arrays[f"h{tree_idx}_is_leaf"]
        missing_left = self.arrays[f"h{tree_idx}_missing_left"]
        val = self.arrays[f"h{tree_idx}_value"]
        n_samples = x.shape[0]
        out = np.empty(n_samples, dtype=np.float64)
        for i in range(n_samples):
            node = 0
            while not bool(is_leaf[node]):
                v = x[i, feat[node]]
                if np.isnan(v):
                    node = int(left[node]) if bool(missing_left[node]) else int(right[node])
                elif v <= thresh[node]:
                    node = int(left[node])
                else:
                    node = int(right[node])
            out[i] = val[node]
        return out


def extract_sklearn_cart_arrays(
    estimators: list[Any],
    *,
    extra_arrays: dict[str, np.ndarray[Any, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """Extract every node of every tree in a scikit-learn RandomForestClassifier."""
    arrays: dict[str, np.ndarray[Any, Any]] = dict(extra_arrays or {})
    for idx, est in enumerate(estimators):
        tree = est.tree_
        arrays[f"t{idx}_children_left"] = np.asarray(tree.children_left, dtype=np.int32)
        arrays[f"t{idx}_children_right"] = np.asarray(tree.children_right, dtype=np.int32)
        arrays[f"t{idx}_feature"] = np.asarray(tree.feature, dtype=np.int32)
        arrays[f"t{idx}_threshold"] = np.asarray(tree.threshold, dtype=np.float64)
        vals = np.asarray(tree.value, dtype=np.float64)
        if vals.ndim == 3 and vals.shape[2] >= 2:
            totals = np.maximum(vals[:, 0, 0] + vals[:, 0, 1], 1e-12)
            pos_prob = vals[:, 0, 1] / totals
        else:
            pos_prob = vals.reshape(-1)
        arrays[f"t{idx}_pos_prob"] = pos_prob
    meta = {"model_type": "random_forest_classifier", "n_trees": len(estimators)}
    return meta, arrays


def extract_sklearn_hgb_arrays(
    hgb_model: Any,
    *,
    is_classifier: bool,
    extra_arrays: dict[str, np.ndarray[Any, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """Extract every node of every boosted tree in a scikit-learn HistGradientBoosting model."""
    arrays: dict[str, np.ndarray[Any, Any]] = dict(extra_arrays or {})
    baseline = np.asarray(hgb_model._baseline_prediction, dtype=np.float64).reshape(-1)
    arrays["baseline_prediction"] = baseline
    predictors = hgb_model._predictors
    tree_idx = 0
    for iteration_trees in predictors:
        pred = iteration_trees[0]
        nodes = pred.nodes
        arrays[f"h{tree_idx}_left"] = np.asarray(nodes["left"], dtype=np.int32)
        arrays[f"h{tree_idx}_right"] = np.asarray(nodes["right"], dtype=np.int32)
        arrays[f"h{tree_idx}_feature"] = np.asarray(nodes["feature_idx"], dtype=np.int32)
        arrays[f"h{tree_idx}_threshold"] = np.asarray(nodes["num_threshold"], dtype=np.float64)
        arrays[f"h{tree_idx}_is_leaf"] = np.asarray(nodes["is_leaf"], dtype=np.bool_)
        arrays[f"h{tree_idx}_missing_left"] = np.asarray(nodes["missing_go_to_left"], dtype=np.bool_)
        arrays[f"h{tree_idx}_value"] = np.asarray(nodes["value"], dtype=np.float64)
        tree_idx += 1
    meta = {
        "model_type": "hist_gbdt_classifier" if is_classifier else "hist_gbdt_regressor",
        "n_trees": tree_idx,
    }
    return meta, arrays


def save_and_verify_model_roundtrip(
    *,
    algorithm_name: str,
    metadata: dict[str, Any],
    arrays: dict[str, np.ndarray[Any, Any]],
    x_check: np.ndarray[Any, Any],
    original_predictions: np.ndarray[Any, Any],
    target_dir: Path,
    tolerance: float = 1e-6,
) -> SerializedModelRecord:
    """Serialize full model safely (no pickle), reload from disk, and verify prediction parity."""
    target_dir.mkdir(parents=True, exist_ok=True)
    npz_path = target_dir / f"{algorithm_name}.model.npz"
    meta_path = target_dir / f"{algorithm_name}.model_meta.json"

    npz_sha = SafeArtifactStore.save_npz(arrays, npz_path)
    full_meta = dict(metadata)
    full_meta["algorithm_name"] = algorithm_name
    full_meta["npz_filename"] = npz_path.name
    full_meta["npz_sha256"] = npz_sha
    full_meta["pickle_free"] = True
    meta_sha = SafeArtifactStore.save_json(full_meta, meta_path)

    # Mandatory reload from disk with SHA-256 verification
    reloaded = load_verified_model(meta_path, expected_meta_sha256=meta_sha)
    reloaded_preds = reloaded.predict(x_check)

    orig = np.asarray(original_predictions, dtype=np.float64).reshape(-1)
    reld = np.asarray(reloaded_preds, dtype=np.float64).reshape(-1)
    if orig.shape != reld.shape:
        raise ModelParityError(
            f"Parity shape mismatch for {algorithm_name}: {orig.shape} vs {reld.shape}"
        )
    max_abs_diff = float(np.max(np.abs(orig - reld))) if orig.size > 0 else 0.0
    if not np.isfinite(max_abs_diff) or max_abs_diff > tolerance:
        raise ModelParityError(
            f"Round-trip parity check FAILED for {algorithm_name}: "
            f"max_abs_diff={max_abs_diff:.3e} > tolerance={tolerance:.3e}"
        )

    return SerializedModelRecord(
        algorithm_name=algorithm_name,
        model_format="npz_allow_pickle_false_full_model_v1",
        npz_path=str(npz_path),
        npz_sha256=npz_sha,
        meta_path=str(meta_path),
        meta_sha256=meta_sha,
        max_abs_diff=max_abs_diff,
        parity_tolerance=tolerance,
        parity_passed=True,
    )


def load_verified_model(
    meta_path: Path,
    *,
    expected_meta_sha256: str | None = None,
) -> ReloadedModel:
    """Load and SHA-256 verify a pickle-free model artifact."""
    if not meta_path.is_file():
        raise FileNotFoundError(f"Model metadata not found: {meta_path}")
    if expected_meta_sha256 is not None and not verify_sha256(meta_path, expected_meta_sha256):
        raise ValueError(f"SHA-256 mismatch for model metadata: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if not meta.get("pickle_free", False):
        raise ValueError(f"Refusing to load non-pickle-free model artifact: {meta_path}")
    npz_path = meta_path.parent / str(meta["npz_filename"])
    expected_npz_sha = str(meta["npz_sha256"])
    if compute_sha256(npz_path).lower() != expected_npz_sha.lower():
        raise ValueError(f"SHA-256 mismatch for model weights: {npz_path}")
    arrays = SafeArtifactStore.load_npz(npz_path, expected_sha256=expected_npz_sha)
    return ReloadedModel(metadata=meta, arrays=arrays)
