"""Common CPU-only wildfire model adapter interface and 5 model family implementations (WF-4C-PREP).

Security & Scientific Guarantees:
- ZERO pickle / joblib deserialization across all 5 model families (`JSON_NATIVE`, `XGBOOST_JSON`, `LIGHTGBM_TXT`).
- Strictly CPU-only (`cpu_threads <= 2`, GPU disabled).
- Train-only preprocessing (`TrainingOnlyPreprocessor`) and train-only class weighting.
- Coefficients and tree impurity importances are explicitly marked non-causal.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, Literal
from uuid import UUID

import numpy as np

from afet360_api.science.common import DataOrigin

from .predictive_policy import TrainingOnlyPreprocessor
from .training_contracts import (
    ClassImbalanceStrategy,
    ModelArtifactMetadata,
    ModelFamily,
    ModelTrainingConfig,
)

FORBIDDEN_ARTIFACT_EXTENSIONS: frozenset[str] = frozenset({".pkl", ".pickle", ".joblib", ".dill"})


class ArtifactSecurityError(ValueError):
    """Raised when an artifact violates format, integrity checksum, or path security boundaries."""


class MissingDependencyError(RuntimeError):
    """Raised when an optional ML library is unavailable in the active Python environment."""


@dataclass(frozen=True)
class RowContext:
    sample_id: UUID
    cell_id: UUID
    issue_time: datetime
    split: str


def _file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_artifact_dir(output_dir: Path) -> Path:
    resolved = output_dir.resolve()
    if "research/wildfire/" in resolved.as_posix().lower() and "wildfire_ml_prep" not in resolved.as_posix().lower():
        raise ArtifactSecurityError(
            "Model artifacts must NEVER be written into the real scientific wildfire archive."
        )
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def _verify_artifact_path_and_checksum(metadata: ModelArtifactMetadata) -> Path:
    path = Path(metadata.artifact_path)
    if path.suffix.lower() in FORBIDDEN_ARTIFACT_EXTENSIONS:
        raise ArtifactSecurityError(f"Unsafe pickle-based artifact extension rejected: {path.suffix}")
    if not path.is_file():
        raise ArtifactSecurityError(f"Artifact file does not exist: {path}")
    actual_sha = _file_sha256(path)
    if actual_sha != metadata.sha256:
        raise ArtifactSecurityError(
            f"Artifact SHA-256 mismatch: expected {metadata.sha256}, got {actual_sha}"
        )
    return path


def _bounded_pos_weight(
    labels: list[int],
    strategy: ClassImbalanceStrategy,
    max_pos_weight: float,
) -> float:
    if strategy == ClassImbalanceStrategy.NONE:
        return 1.0
    pos = sum(1 for y in labels if y == 1)
    neg = sum(1 for y in labels if y == 0)
    if pos == 0 or neg == 0:
        return 1.0
    raw_ratio = neg / pos
    return round(min(max_pos_weight, max(1.0, raw_ratio)), 6)


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def _logit(p: float) -> float:
    clipped = min(1.0 - 1e-6, max(1e-6, p))
    return math.log(clipped / (1.0 - clipped))


class WildfireModelAdapter(ABC):
    """Canonical model adapter interface shared across all 5 wildfire research model families."""

    family: ModelFamily
    algorithm_version: str

    @classmethod
    @abstractmethod
    def library_version(cls) -> str: ...

    @abstractmethod
    def validate_config(self, config: ModelTrainingConfig) -> None: ...

    @abstractmethod
    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None: ...

    @abstractmethod
    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        """Return list of `(raw_score, uncalibrated_probability_like)` per input row."""

    @abstractmethod
    def get_training_metadata(self) -> dict[str, Any]: ...

    @abstractmethod
    def get_feature_metadata(self) -> dict[str, Any]: ...

    @abstractmethod
    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata: ...

    @abstractmethod
    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool: ...

    @classmethod
    @abstractmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> WildfireModelAdapter: ...


# ---------------------------------------------------------------------------
# Model 01: Climatology Baseline (Global / Seasonal / Cell-Conditioned)
# ---------------------------------------------------------------------------
class ClimatologyBaselineAdapter(WildfireModelAdapter):
    family = ModelFamily.CLIMATOLOGY_BASELINE
    algorithm_version = "climatology.v1"

    def __init__(self) -> None:
        self._mode: Literal["global", "seasonal", "cell_conditioned"] = "cell_conditioned"
        self._smoothing_alpha: float = 5.0
        self._global_prob: float = 0.0
        self._seasonal_probs: dict[int, float] = {}
        self._cell_probs: dict[str, float] = {}
        self._feature_order: tuple[str, ...] = ()
        self._train_count: int = 0
        self._fitted: bool = False

    @classmethod
    def library_version(cls) -> str:
        return "stdlib-python-3.12"

    def validate_config(self, config: ModelTrainingConfig) -> None:
        if config.model_family != self.family:
            raise ValueError(f"Expected {self.family}, got {config.model_family}")
        mode = str(config.hyperparameters.get("mode", "cell_conditioned"))
        if mode not in {"global", "seasonal", "cell_conditioned"}:
            raise ValueError(f"Invalid climatology mode: {mode}")
        alpha = float(config.hyperparameters.get("smoothing_alpha", 5.0))
        if not math.isfinite(alpha) or alpha <= 0.0:
            raise ValueError("smoothing_alpha must be > 0")

    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None:
        self.validate_config(config)
        if any(ctx.split != "TRAIN" for ctx in train_contexts):
            raise ValueError("ClimatologyBaselineAdapter.fit strictly requires TRAIN split only")
        n = len(train_labels)
        if n == 0 or len(train_rows) != n or len(train_contexts) != n:
            raise ValueError("Empty or misaligned training data")

        raw_mode = str(config.hyperparameters.get("mode", "cell_conditioned"))
        if raw_mode == "global":
            self._mode = "global"
        elif raw_mode == "seasonal":
            self._mode = "seasonal"
        else:
            self._mode = "cell_conditioned"
        self._smoothing_alpha = float(config.hyperparameters.get("smoothing_alpha", 5.0))
        self._feature_order = config.feature_order
        self._train_count = n

        pos_total = sum(train_labels)
        self._global_prob = round((pos_total + 1.0) / (n + 2.0), 8)

        # Seasonal (month-based) smoothed prevalence (TRAIN only)
        month_pos: dict[int, int] = {}
        month_cnt: dict[int, int] = {}
        cell_pos: dict[str, int] = {}
        cell_cnt: dict[str, int] = {}

        for ctx, y in zip(train_contexts, train_labels, strict=True):
            m = ctx.issue_time.month
            month_pos[m] = month_pos.get(m, 0) + y
            month_cnt[m] = month_cnt.get(m, 0) + 1
            ck = str(ctx.cell_id)
            cell_pos[ck] = cell_pos.get(ck, 0) + y
            cell_cnt[ck] = cell_cnt.get(ck, 0) + 1

        a = self._smoothing_alpha
        self._seasonal_probs = {
            m: round((month_pos[m] + a * self._global_prob) / (month_cnt[m] + a), 8)
            for m in sorted(month_cnt)
        }
        self._cell_probs = {
            ck: round((cell_pos[ck] + a * self._global_prob) / (cell_cnt[ck] + a), 8)
            for ck in sorted(cell_cnt)
        }
        self._fitted = True

    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        if not self._fitted:
            raise RuntimeError("ClimatologyBaselineAdapter is not fitted")
        if expected_feature_order != self._feature_order:
            raise ValueError("Feature order mismatch in ClimatologyBaselineAdapter.predict_proba")
        out: list[tuple[float, float]] = []
        for ctx in contexts:
            seasonal_p = self._seasonal_probs.get(ctx.issue_time.month, self._global_prob)
            if self._mode == "global":
                p = self._global_prob
            elif self._mode == "seasonal":
                p = seasonal_p
            else:
                # Unseen spatial holdout cell falls back to seasonal -> global (zero leakage)
                ck = str(ctx.cell_id)
                if ck in self._cell_probs:
                    p = 0.5 * self._cell_probs[ck] + 0.5 * seasonal_p
                else:
                    p = seasonal_p
            p_clamped = round(min(1.0, max(0.0, p)), 8)
            out.append((round(_logit(p_clamped), 8), p_clamped))
        return out

    def get_training_metadata(self) -> dict[str, Any]:
        return {
            "mode": self._mode,
            "smoothing_alpha": self._smoothing_alpha,
            "global_prevalence": self._global_prob,
            "seasonal_buckets_fitted": len(self._seasonal_probs),
            "cells_fitted": len(self._cell_probs),
            "train_count": self._train_count,
            "convergence_status": "NOT_APPLICABLE",
            "fit_scope": "TRAIN_ONLY",
        }

    def get_feature_metadata(self) -> dict[str, Any]:
        return {
            "feature_order": list(self._feature_order),
            "uses_covariates": False,
            "unseen_cell_fallback": "seasonal_then_global",
        }

    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata:
        safe_dir = _safe_artifact_dir(output_dir)
        path = safe_dir / f"climatology_{run_id}.json"
        payload = {
            "format": "JSON_NATIVE",
            "model_family": self.family.value,
            "algorithm_version": self.algorithm_version,
            "library_version": self.library_version(),
            "mode": self._mode,
            "smoothing_alpha": self._smoothing_alpha,
            "global_prob": self._global_prob,
            "seasonal_probs": {str(k): v for k, v in self._seasonal_probs.items()},
            "cell_probs": self._cell_probs,
            "feature_order": list(self._feature_order),
            "data_origin": config.data_origin.value,
        }
        path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return ModelArtifactMetadata(
            sha256=_file_sha256(path),
            model_family=self.family,
            algorithm_version=self.algorithm_version,
            library_version=self.library_version(),
            training_config_hash=config.config_hash(),
            dataset_id=config.dataset_id,
            dataset_checksum=config.dataset_checksum,
            feature_order=config.feature_order,
            data_origin=config.data_origin,
            artifact_format="JSON_NATIVE",
            artifact_path=str(path),
            size_bytes=path.stat().st_size,
            security_boundary_note="Pure JSON native artifact; zero pickle deserialization.",
        )

    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != self.family.value:
            raise ArtifactSecurityError("Artifact model_family mismatch")
        if tuple(data.get("feature_order", ())) != metadata.feature_order:
            raise ArtifactSecurityError("Artifact feature_order mismatch")
        return True

    @classmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> ClimatologyBaselineAdapter:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != cls.family.value:
            raise ArtifactSecurityError("Artifact model_family mismatch")
        inst = cls()
        raw_mode = str(data.get("mode", "cell_conditioned"))
        if raw_mode == "global":
            inst._mode = "global"
        elif raw_mode == "seasonal":
            inst._mode = "seasonal"
        else:
            inst._mode = "cell_conditioned"
        inst._smoothing_alpha = float(data["smoothing_alpha"])
        inst._global_prob = float(data["global_prob"])
        inst._seasonal_probs = {int(k): float(v) for k, v in data["seasonal_probs"].items()}
        inst._cell_probs = {str(k): float(v) for k, v in data["cell_probs"].items()}
        inst._feature_order = tuple(str(x) for x in data["feature_order"])
        inst._fitted = True
        return inst


# ---------------------------------------------------------------------------
# Model 02: L2 Regularized Logistic Regression (JSON_NATIVE artifact)
# ---------------------------------------------------------------------------
class LogisticRegressionAdapter(WildfireModelAdapter):
    family = ModelFamily.LOGISTIC_REGRESSION
    algorithm_version = "logreg-l2.v1"

    def __init__(self) -> None:
        self._preprocessor: TrainingOnlyPreprocessor | None = None
        self._coef: list[float] = []
        self._intercept: float = 0.0
        self._convergence_status: Literal["CONVERGED", "MAX_ITER_REACHED"] = "CONVERGED"
        self._n_iter: int = 0
        self._applied_pos_weight: float = 1.0
        self._fitted: bool = False

    @classmethod
    def library_version(cls) -> str:
        try:
            import sklearn
        except ImportError as exc:
            raise MissingDependencyError("scikit-learn is not installed") from exc
        return f"scikit-learn=={sklearn.__version__}"

    def validate_config(self, config: ModelTrainingConfig) -> None:
        if config.model_family != self.family:
            raise ValueError(f"Expected {self.family}, got {config.model_family}")
        c_val = float(config.hyperparameters.get("C", 1.0))
        max_iter = int(config.hyperparameters.get("max_iter", 300))
        solver = str(config.hyperparameters.get("solver", "lbfgs"))
        if not math.isfinite(c_val) or c_val <= 0.0:
            raise ValueError("LogisticRegression hyperparameter C must be > 0")
        if max_iter < 10 or max_iter > 5000:
            raise ValueError("LogisticRegression max_iter must be in [10, 5000]")
        if solver not in {"lbfgs", "liblinear", "saga"}:
            raise ValueError(f"Unsupported LogisticRegression solver: {solver}")

    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None:
        self.validate_config(config)
        try:
            from sklearn.linear_model import LogisticRegression
        except ImportError as exc:
            raise MissingDependencyError("scikit-learn is not installed") from exc

        prep = TrainingOnlyPreprocessor(
            feature_order=config.feature_order,
            include_missing_indicators=config.include_missing_indicators,
            scale_features=True,
        )
        prep.fit(
            rows=[
                (ctx.sample_id, ctx.split, row)
                for ctx, row in zip(train_contexts, train_rows, strict=True)
            ]
        )
        x_train = np.asarray(prep.transform(train_rows, expected_feature_order=config.feature_order), dtype=np.float64)
        y_train = np.asarray(train_labels, dtype=np.int64)

        pos_w = _bounded_pos_weight(train_labels, config.imbalance_strategy, config.max_pos_weight)
        self._applied_pos_weight = pos_w
        class_weight: dict[int, float] | None = (
            {0: 1.0, 1: pos_w} if config.imbalance_strategy != ClassImbalanceStrategy.NONE else None
        )
        c_val = float(config.hyperparameters.get("C", 1.0))
        max_iter = int(config.hyperparameters.get("max_iter", 300))
        solver = str(config.hyperparameters.get("solver", "lbfgs"))

        model = LogisticRegression(
            C=c_val,
            solver=solver,
            max_iter=max_iter,
            class_weight=class_weight,
            random_state=config.random_seed,
        )
        model.fit(x_train, y_train)
        n_iter_actual = int(np.max(model.n_iter_))
        self._n_iter = n_iter_actual
        self._convergence_status = (
            "MAX_ITER_REACHED" if n_iter_actual >= max_iter else "CONVERGED"
        )
        self._coef = [round(float(v), 10) for v in model.coef_[0].tolist()]
        self._intercept = round(float(model.intercept_[0]), 10)
        self._preprocessor = prep
        self._fitted = True

    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        if not self._fitted or self._preprocessor is None:
            raise RuntimeError("LogisticRegressionAdapter is not fitted")
        x_mat = self._preprocessor.transform(rows, expected_feature_order=expected_feature_order)
        out: list[tuple[float, float]] = []
        for vec in x_mat:
            raw = self._intercept + sum(w * x for w, x in zip(self._coef, vec, strict=True))
            prob = _sigmoid(raw)
            out.append((round(raw, 8), round(prob, 8)))
        return out

    def get_training_metadata(self) -> dict[str, Any]:
        return {
            "convergence_status": self._convergence_status,
            "n_iter": self._n_iter,
            "applied_pos_weight": self._applied_pos_weight,
            "preprocessor": self._preprocessor.metadata().__dict__ if self._preprocessor else {},
        }

    def get_feature_metadata(self) -> dict[str, Any]:
        names = list(self._preprocessor.output_feature_names) if self._preprocessor else []
        return {
            "output_feature_names": names,
            "coefficients": dict(zip(names, self._coef, strict=False)),
            "intercept": self._intercept,
            "coefficients_are_not_causal_proof": True,
        }

    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata:
        if not self._fitted or self._preprocessor is None:
            raise RuntimeError("Cannot export unfitted LogisticRegressionAdapter")
        safe_dir = _safe_artifact_dir(output_dir)
        path = safe_dir / f"logreg_{run_id}.json"
        payload = {
            "format": "JSON_NATIVE",
            "model_family": self.family.value,
            "algorithm_version": self.algorithm_version,
            "library_version": self.library_version(),
            "coef": self._coef,
            "intercept": self._intercept,
            "preprocessor": self._preprocessor.to_dict(),
            "data_origin": config.data_origin.value,
        }
        path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return ModelArtifactMetadata(
            sha256=_file_sha256(path),
            model_family=self.family,
            algorithm_version=self.algorithm_version,
            library_version=self.library_version(),
            training_config_hash=config.config_hash(),
            dataset_id=config.dataset_id,
            dataset_checksum=config.dataset_checksum,
            feature_order=config.feature_order,
            data_origin=config.data_origin,
            artifact_format="JSON_NATIVE",
            artifact_path=str(path),
            size_bytes=path.stat().st_size,
            security_boundary_note="Pure JSON weights + train-only scaler; zero pickle deserialization.",
        )

    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != self.family.value:
            raise ArtifactSecurityError("Artifact model_family mismatch")
        prep = TrainingOnlyPreprocessor.from_dict(data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("Artifact preprocessor feature_order mismatch")
        if len(data["coef"]) != len(prep.output_feature_names):
            raise ArtifactSecurityError("Artifact coefficient length mismatch")
        return True

    @classmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> LogisticRegressionAdapter:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != cls.family.value:
            raise ArtifactSecurityError("Artifact model_family mismatch")
        prep = TrainingOnlyPreprocessor.from_dict(data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("Artifact preprocessor feature_order mismatch")
        inst = cls()
        inst._preprocessor = prep
        inst._coef = [float(v) for v in data["coef"]]
        inst._intercept = float(data["intercept"])
        inst._fitted = True
        return inst


# ---------------------------------------------------------------------------
# Model 03: CPU Random Forest (Pure JSON tree serialization — ZERO pickle!)
# ---------------------------------------------------------------------------
def _export_sklearn_tree(estimator: Any) -> dict[str, Any]:
    tree = estimator.tree_
    # Normalize leaf values to positive class probability per node
    vals = tree.value[:, 0, :]
    totals = np.maximum(vals.sum(axis=1), 1e-12)
    pos_probs = (vals[:, 1] / totals) if vals.shape[1] > 1 else np.zeros(len(totals))
    return {
        "children_left": [int(v) for v in tree.children_left.tolist()],
        "children_right": [int(v) for v in tree.children_right.tolist()],
        "feature": [int(v) for v in tree.feature.tolist()],
        "threshold": [round(float(v), 10) for v in tree.threshold.tolist()],
        "pos_prob": [round(float(v), 10) for v in pos_probs.tolist()],
    }


def _eval_json_tree(tree_dict: dict[str, Any], vec: list[float]) -> float:
    node = 0
    left = tree_dict["children_left"]
    right = tree_dict["children_right"]
    feat = tree_dict["feature"]
    thresh = tree_dict["threshold"]
    while left[node] != -1:
        if vec[feat[node]] <= thresh[node]:
            node = left[node]
        else:
            node = right[node]
    return float(tree_dict["pos_prob"][node])


class RandomForestAdapter(WildfireModelAdapter):
    family = ModelFamily.RANDOM_FOREST
    algorithm_version = "rf-cpu.v1"

    def __init__(self) -> None:
        self._preprocessor: TrainingOnlyPreprocessor | None = None
        self._trees_json: list[dict[str, Any]] = []
        self._importances: dict[str, float] = {}
        self._applied_pos_weight: float = 1.0
        self._fitted: bool = False

    @classmethod
    def library_version(cls) -> str:
        try:
            import sklearn
        except ImportError as exc:
            raise MissingDependencyError("scikit-learn is not installed") from exc
        return f"scikit-learn=={sklearn.__version__}"

    def validate_config(self, config: ModelTrainingConfig) -> None:
        if config.model_family != self.family:
            raise ValueError(f"Expected {self.family}, got {config.model_family}")
        n_est = int(config.hyperparameters.get("n_estimators", 60))
        max_depth = int(config.hyperparameters.get("max_depth", 8))
        min_leaf = int(config.hyperparameters.get("min_samples_leaf", 5))
        if not (5 <= n_est <= 200):
            raise ValueError("RandomForest n_estimators must be bounded in [5, 200]")
        if not (2 <= max_depth <= 16):
            raise ValueError("RandomForest max_depth must be bounded in [2, 16]")
        if min_leaf < 1:
            raise ValueError("RandomForest min_samples_leaf must be >= 1")

    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None:
        self.validate_config(config)
        try:
            from sklearn.ensemble import RandomForestClassifier
        except ImportError as exc:
            raise MissingDependencyError("scikit-learn is not installed") from exc

        prep = TrainingOnlyPreprocessor(
            feature_order=config.feature_order,
            include_missing_indicators=config.include_missing_indicators,
            scale_features=False,
        )
        prep.fit(
            rows=[
                (ctx.sample_id, ctx.split, row)
                for ctx, row in zip(train_contexts, train_rows, strict=True)
            ]
        )
        x_train = np.asarray(prep.transform(train_rows, expected_feature_order=config.feature_order), dtype=np.float64)
        y_train = np.asarray(train_labels, dtype=np.int64)

        pos_w = _bounded_pos_weight(train_labels, config.imbalance_strategy, config.max_pos_weight)
        self._applied_pos_weight = pos_w
        class_weight: dict[int, float] | None = (
            {0: 1.0, 1: pos_w} if config.imbalance_strategy != ClassImbalanceStrategy.NONE else None
        )

        model = RandomForestClassifier(
            n_estimators=int(config.hyperparameters.get("n_estimators", 60)),
            max_depth=int(config.hyperparameters.get("max_depth", 8)),
            min_samples_leaf=int(config.hyperparameters.get("min_samples_leaf", 5)),
            max_features=config.hyperparameters.get("max_features", "sqrt"),
            class_weight=class_weight,
            random_state=config.random_seed,
            n_jobs=config.cpu_threads,
        )
        model.fit(x_train, y_train)
        self._trees_json = [_export_sklearn_tree(est) for est in model.estimators_]
        self._importances = {
            name: round(float(imp), 6)
            for name, imp in zip(
                prep.output_feature_names, model.feature_importances_.tolist(), strict=True
            )
        }
        self._preprocessor = prep
        self._fitted = True

    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        if not self._fitted or self._preprocessor is None:
            raise RuntimeError("RandomForestAdapter is not fitted")
        x_mat = self._preprocessor.transform(rows, expected_feature_order=expected_feature_order)
        n_trees = len(self._trees_json)
        out: list[tuple[float, float]] = []
        for vec in x_mat:
            prob = sum(_eval_json_tree(t, vec) for t in self._trees_json) / n_trees
            prob_c = round(min(1.0, max(0.0, prob)), 8)
            out.append((round(_logit(prob_c), 8), prob_c))
        return out

    def get_training_metadata(self) -> dict[str, Any]:
        return {
            "n_trees": len(self._trees_json),
            "applied_pos_weight": self._applied_pos_weight,
            "convergence_status": "NOT_APPLICABLE",
            "preprocessor": self._preprocessor.metadata().__dict__ if self._preprocessor else {},
        }

    def get_feature_metadata(self) -> dict[str, Any]:
        return {
            "output_feature_names": list(self._preprocessor.output_feature_names)
            if self._preprocessor
            else [],
            "impurity_importances": self._importances,
            "impurity_importance_is_not_causal_proof": True,
        }

    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata:
        if not self._fitted or self._preprocessor is None:
            raise RuntimeError("Cannot export unfitted RandomForestAdapter")
        safe_dir = _safe_artifact_dir(output_dir)
        path = safe_dir / f"rf_{run_id}.json"
        payload = {
            "format": "JSON_NATIVE",
            "model_family": self.family.value,
            "algorithm_version": self.algorithm_version,
            "library_version": self.library_version(),
            "trees": self._trees_json,
            "preprocessor": self._preprocessor.to_dict(),
            "data_origin": config.data_origin.value,
        }
        path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
        return ModelArtifactMetadata(
            sha256=_file_sha256(path),
            model_family=self.family,
            algorithm_version=self.algorithm_version,
            library_version=self.library_version(),
            training_config_hash=config.config_hash(),
            dataset_id=config.dataset_id,
            dataset_checksum=config.dataset_checksum,
            feature_order=config.feature_order,
            data_origin=config.data_origin,
            artifact_format="JSON_NATIVE",
            artifact_path=str(path),
            size_bytes=path.stat().st_size,
            security_boundary_note="Pure JSON tree ensemble export; zero pickle/joblib deserialization.",
        )

    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != self.family.value or not data.get("trees"):
            raise ArtifactSecurityError("Invalid RandomForest JSON artifact")
        prep = TrainingOnlyPreprocessor.from_dict(data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("Artifact preprocessor feature_order mismatch")
        return True

    @classmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> RandomForestAdapter:
        path = _verify_artifact_path_and_checksum(metadata)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("model_family") != cls.family.value or not data.get("trees"):
            raise ArtifactSecurityError("Invalid RandomForest JSON artifact")
        prep = TrainingOnlyPreprocessor.from_dict(data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("Artifact preprocessor feature_order mismatch")
        inst = cls()
        inst._preprocessor = prep
        inst._trees_json = list(data["trees"])
        inst._fitted = True
        return inst


# ---------------------------------------------------------------------------
# Model 04: CPU XGBoost (Native XGBOOST_JSON serialization)
# ---------------------------------------------------------------------------
class XGBoostAdapter(WildfireModelAdapter):
    family = ModelFamily.XGBOOST_CPU
    algorithm_version = "xgb-hist-cpu.v1"

    def __init__(self) -> None:
        self._preprocessor: TrainingOnlyPreprocessor | None = None
        self._model: Any = None
        self._applied_pos_weight: float = 1.0
        self._best_iteration: int | None = None
        self._fitted: bool = False

    @classmethod
    def library_version(cls) -> str:
        try:
            import xgboost
        except ImportError as exc:
            raise MissingDependencyError("xgboost-cpu is not installed") from exc
        return f"xgboost-cpu=={xgboost.__version__}"

    def validate_config(self, config: ModelTrainingConfig) -> None:
        if config.model_family != self.family:
            raise ValueError(f"Expected {self.family}, got {config.model_family}")
        n_est = int(config.hyperparameters.get("n_estimators", 80))
        max_depth = int(config.hyperparameters.get("max_depth", 4))
        lr = float(config.hyperparameters.get("learning_rate", 0.05))
        if not (5 <= n_est <= 250):
            raise ValueError("XGBoost n_estimators must be in [5, 250]")
        if not (2 <= max_depth <= 10):
            raise ValueError("XGBoost max_depth must be in [2, 10]")
        if not (0.005 <= lr <= 0.5):
            raise ValueError("XGBoost learning_rate must be in [0.005, 0.5]")

    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None:
        self.validate_config(config)
        try:
            import xgboost as xgb
        except ImportError as exc:
            raise MissingDependencyError("xgboost-cpu is not installed") from exc

        prep = TrainingOnlyPreprocessor(
            feature_order=config.feature_order,
            include_missing_indicators=config.include_missing_indicators,
            scale_features=False,
        )
        prep.fit(
            rows=[
                (ctx.sample_id, ctx.split, row)
                for ctx, row in zip(train_contexts, train_rows, strict=True)
            ]
        )
        x_train = np.asarray(prep.transform(train_rows, expected_feature_order=config.feature_order), dtype=np.float32)
        y_train = np.asarray(train_labels, dtype=np.int32)

        pos_w = _bounded_pos_weight(train_labels, config.imbalance_strategy, config.max_pos_weight)
        self._applied_pos_weight = pos_w

        early_stopping = config.hyperparameters.get("early_stopping_rounds", 15)
        use_val = bool(
            val_rows
            and val_labels
            and len(set(val_labels)) >= 2
            and early_stopping is not None
        )

        model = xgb.XGBClassifier(
            objective="binary:logistic",
            eval_metric="logloss",
            tree_method="hist",
            device="cpu",
            n_estimators=int(config.hyperparameters.get("n_estimators", 80)),
            max_depth=int(config.hyperparameters.get("max_depth", 4)),
            learning_rate=float(config.hyperparameters.get("learning_rate", 0.05)),
            min_child_weight=float(config.hyperparameters.get("min_child_weight", 3.0)),
            subsample=float(config.hyperparameters.get("subsample", 0.8)),
            colsample_bytree=float(config.hyperparameters.get("colsample_bytree", 0.8)),
            reg_lambda=float(config.hyperparameters.get("reg_lambda", 1.0)),
            reg_alpha=float(config.hyperparameters.get("reg_alpha", 0.1)),
            scale_pos_weight=pos_w,
            random_state=config.random_seed,
            n_jobs=config.cpu_threads,
            early_stopping_rounds=int(early_stopping) if use_val else None,
        )
        if use_val and val_rows is not None and val_labels is not None:
            # Early stopping strictly on VALIDATION split (never TEST!)
            x_val = np.asarray(prep.transform(val_rows, expected_feature_order=config.feature_order), dtype=np.float32)
            y_val = np.asarray(val_labels, dtype=np.int32)
            model.fit(x_train, y_train, eval_set=[(x_val, y_val)], verbose=False)
            self._best_iteration = int(getattr(model, "best_iteration", 0))
        else:
            model.fit(x_train, y_train, verbose=False)
            self._best_iteration = None

        self._model = model
        self._preprocessor = prep
        self._fitted = True

    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        if not self._fitted or self._preprocessor is None or self._model is None:
            raise RuntimeError("XGBoostAdapter is not fitted")
        x_mat = np.asarray(
            self._preprocessor.transform(rows, expected_feature_order=expected_feature_order),
            dtype=np.float32,
        )
        if hasattr(self._model, "predict_proba"):
            probs = self._model.predict_proba(x_mat)[:, 1].tolist()
        else:
            import xgboost as xgb

            dmat = xgb.DMatrix(x_mat)
            if self._best_iteration is not None:
                probs = self._model.predict(
                    dmat, iteration_range=(0, self._best_iteration + 1)
                ).tolist()
            else:
                probs = self._model.predict(dmat).tolist()
        out: list[tuple[float, float]] = []
        for p in probs:
            pc = round(min(1.0, max(0.0, float(p))), 8)
            out.append((round(_logit(pc), 8), pc))
        return out

    def get_training_metadata(self) -> dict[str, Any]:
        return {
            "applied_pos_weight": self._applied_pos_weight,
            "best_iteration": self._best_iteration,
            "device": "cpu",
            "tree_method": "hist",
            "convergence_status": "CONVERGED",
            "preprocessor": self._preprocessor.metadata().__dict__ if self._preprocessor else {},
        }

    def get_feature_metadata(self) -> dict[str, Any]:
        names = list(self._preprocessor.output_feature_names) if self._preprocessor else []
        imps = (
            [round(float(v), 6) for v in self._model.feature_importances_.tolist()]
            if self._model is not None
            else []
        )
        return {
            "output_feature_names": names,
            "gain_importances": dict(zip(names, imps, strict=False)),
            "importance_is_not_causal_proof": True,
        }

    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata:
        if not self._fitted or self._preprocessor is None or self._model is None:
            raise RuntimeError("Cannot export unfitted XGBoostAdapter")
        safe_dir = _safe_artifact_dir(output_dir)
        model_path = safe_dir / f"xgb_{run_id}.json"
        self._model.get_booster().save_model(str(model_path))
        sidecar_path = safe_dir / f"xgb_{run_id}.meta.json"
        sidecar_path.write_text(
            json.dumps(
                {
                    "model_family": self.family.value,
                    "best_iteration": self._best_iteration,
                    "preprocessor": self._preprocessor.to_dict(),
                    "data_origin": config.data_origin.value,
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        return ModelArtifactMetadata(
            sha256=_file_sha256(model_path),
            model_family=self.family,
            algorithm_version=self.algorithm_version,
            library_version=self.library_version(),
            training_config_hash=config.config_hash(),
            dataset_id=config.dataset_id,
            dataset_checksum=config.dataset_checksum,
            feature_order=config.feature_order,
            data_origin=config.data_origin,
            artifact_format="XGBOOST_JSON",
            artifact_path=str(model_path),
            size_bytes=model_path.stat().st_size,
            security_boundary_note="XGBoost native JSON booster serialization; zero pickle.",
        )

    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool:
        path = _verify_artifact_path_and_checksum(metadata)
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(str(path))
        return True

    @classmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> XGBoostAdapter:
        path = _verify_artifact_path_and_checksum(metadata)
        sidecar = path.with_suffix(".meta.json")
        if not sidecar.is_file():
            raise ArtifactSecurityError(f"Missing XGBoost sidecar metadata: {sidecar}")
        meta_data = json.loads(sidecar.read_text(encoding="utf-8"))
        if meta_data.get("model_family") != cls.family.value:
            raise ArtifactSecurityError("XGBoost sidecar model_family mismatch")
        prep = TrainingOnlyPreprocessor.from_dict(meta_data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("XGBoost sidecar feature_order mismatch")
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(str(path))
        inst = cls()
        inst._preprocessor = prep
        inst._model = booster
        best_it = meta_data.get("best_iteration")
        inst._best_iteration = int(best_it) if best_it is not None else None
        inst._fitted = True
        return inst


# ---------------------------------------------------------------------------
# Model 05: CPU LightGBM (Native LIGHTGBM_TXT serialization)
# ---------------------------------------------------------------------------
class LightGBMAdapter(WildfireModelAdapter):
    family = ModelFamily.LIGHTGBM_CPU
    algorithm_version = "lgbm-cpu.v1"

    def __init__(self) -> None:
        self._preprocessor: TrainingOnlyPreprocessor | None = None
        self._model: Any = None
        self._applied_pos_weight: float = 1.0
        self._fitted: bool = False

    @classmethod
    def library_version(cls) -> str:
        try:
            import lightgbm
        except ImportError as exc:
            raise MissingDependencyError("lightgbm is not installed") from exc
        return f"lightgbm=={lightgbm.__version__}"

    def validate_config(self, config: ModelTrainingConfig) -> None:
        if config.model_family != self.family:
            raise ValueError(f"Expected {self.family}, got {config.model_family}")
        n_est = int(config.hyperparameters.get("n_estimators", 80))
        num_leaves = int(config.hyperparameters.get("num_leaves", 15))
        max_depth = int(config.hyperparameters.get("max_depth", 5))
        min_child = int(config.hyperparameters.get("min_child_samples", 15))
        if not (5 <= n_est <= 250):
            raise ValueError("LightGBM n_estimators must be in [5, 250]")
        if not (4 <= num_leaves <= 63):
            raise ValueError("LightGBM num_leaves must be in [4, 63]")
        if not (2 <= max_depth <= 10):
            raise ValueError("LightGBM max_depth must be in [2, 10]")
        if min_child < 2:
            raise ValueError("LightGBM min_child_samples must be >= 2")

    def fit(
        self,
        *,
        config: ModelTrainingConfig,
        train_rows: list[dict[str, float | None]],
        train_labels: list[int],
        train_contexts: list[RowContext],
        val_rows: list[dict[str, float | None]] | None = None,
        val_labels: list[int] | None = None,
    ) -> None:
        self.validate_config(config)
        try:
            import lightgbm as lgb
        except ImportError as exc:
            raise MissingDependencyError("lightgbm is not installed") from exc

        prep = TrainingOnlyPreprocessor(
            feature_order=config.feature_order,
            include_missing_indicators=config.include_missing_indicators,
            scale_features=False,
        )
        prep.fit(
            rows=[
                (ctx.sample_id, ctx.split, row)
                for ctx, row in zip(train_contexts, train_rows, strict=True)
            ]
        )
        x_train = np.asarray(prep.transform(train_rows, expected_feature_order=config.feature_order), dtype=np.float32)
        y_train = np.asarray(train_labels, dtype=np.int32)

        pos_w = _bounded_pos_weight(train_labels, config.imbalance_strategy, config.max_pos_weight)
        self._applied_pos_weight = pos_w

        model = lgb.LGBMClassifier(
            objective="binary",
            device_type="cpu",
            deterministic=True,
            force_col_wise=True,
            num_leaves=int(config.hyperparameters.get("num_leaves", 15)),
            max_depth=int(config.hyperparameters.get("max_depth", 5)),
            min_child_samples=int(config.hyperparameters.get("min_child_samples", 15)),
            learning_rate=float(config.hyperparameters.get("learning_rate", 0.05)),
            n_estimators=int(config.hyperparameters.get("n_estimators", 80)),
            colsample_bytree=float(config.hyperparameters.get("feature_fraction", 0.8)),
            subsample=float(config.hyperparameters.get("bagging_fraction", 0.8)),
            subsample_freq=1,
            reg_lambda=float(config.hyperparameters.get("reg_lambda", 1.0)),
            reg_alpha=float(config.hyperparameters.get("reg_alpha", 0.1)),
            scale_pos_weight=pos_w,
            random_state=config.random_seed,
            n_jobs=config.cpu_threads,
            verbose=-1,
        )
        model.fit(x_train, y_train)
        self._model = model
        self._preprocessor = prep
        self._fitted = True

    def predict_proba(
        self,
        *,
        rows: list[dict[str, float | None]],
        contexts: list[RowContext],
        expected_feature_order: tuple[str, ...],
    ) -> list[tuple[float, float]]:
        if not self._fitted or self._preprocessor is None or self._model is None:
            raise RuntimeError("LightGBMAdapter is not fitted")
        x_mat = np.asarray(
            self._preprocessor.transform(rows, expected_feature_order=expected_feature_order),
            dtype=np.float32,
        )
        if hasattr(self._model, "predict_proba"):
            probs = self._model.predict_proba(x_mat)[:, 1].tolist()
        else:
            probs = self._model.predict(x_mat).tolist()
        out: list[tuple[float, float]] = []
        for p in probs:
            pc = round(min(1.0, max(0.0, float(p))), 8)
            out.append((round(_logit(pc), 8), pc))
        return out

    def get_training_metadata(self) -> dict[str, Any]:
        return {
            "applied_pos_weight": self._applied_pos_weight,
            "device_type": "cpu",
            "deterministic": True,
            "convergence_status": "CONVERGED",
            "preprocessor": self._preprocessor.metadata().__dict__ if self._preprocessor else {},
        }

    def get_feature_metadata(self) -> dict[str, Any]:
        names = list(self._preprocessor.output_feature_names) if self._preprocessor else []
        imps = (
            [int(v) for v in self._model.feature_importances_.tolist()]
            if self._model is not None
            else []
        )
        return {
            "output_feature_names": names,
            "split_importances": dict(zip(names, imps, strict=False)),
            "importance_is_not_causal_proof": True,
        }

    def export_artifact(
        self,
        *,
        output_dir: Path,
        config: ModelTrainingConfig,
        run_id: UUID,
    ) -> ModelArtifactMetadata:
        if not self._fitted or self._preprocessor is None or self._model is None:
            raise RuntimeError("Cannot export unfitted LightGBMAdapter")
        safe_dir = _safe_artifact_dir(output_dir)
        model_path = safe_dir / f"lgbm_{run_id}.txt"
        self._model.booster_.save_model(str(model_path))
        sidecar_path = safe_dir / f"lgbm_{run_id}.meta.json"
        sidecar_path.write_text(
            json.dumps(
                {
                    "model_family": self.family.value,
                    "preprocessor": self._preprocessor.to_dict(),
                    "data_origin": config.data_origin.value,
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        return ModelArtifactMetadata(
            sha256=_file_sha256(model_path),
            model_family=self.family,
            algorithm_version=self.algorithm_version,
            library_version=self.library_version(),
            training_config_hash=config.config_hash(),
            dataset_id=config.dataset_id,
            dataset_checksum=config.dataset_checksum,
            feature_order=config.feature_order,
            data_origin=config.data_origin,
            artifact_format="LIGHTGBM_TXT",
            artifact_path=str(model_path),
            size_bytes=model_path.stat().st_size,
            security_boundary_note="LightGBM native text booster serialization; zero pickle.",
        )

    def validate_artifact(self, metadata: ModelArtifactMetadata) -> bool:
        path = _verify_artifact_path_and_checksum(metadata)
        import lightgbm as lgb

        lgb.Booster(model_file=str(path))
        return True

    @classmethod
    def load_from_artifact(cls, metadata: ModelArtifactMetadata) -> LightGBMAdapter:
        path = _verify_artifact_path_and_checksum(metadata)
        sidecar = path.with_suffix(".meta.json")
        if not sidecar.is_file():
            raise ArtifactSecurityError(f"Missing LightGBM sidecar metadata: {sidecar}")
        meta_data = json.loads(sidecar.read_text(encoding="utf-8"))
        if meta_data.get("model_family") != cls.family.value:
            raise ArtifactSecurityError("LightGBM sidecar model_family mismatch")
        prep = TrainingOnlyPreprocessor.from_dict(meta_data["preprocessor"])
        if prep.feature_order != metadata.feature_order:
            raise ArtifactSecurityError("LightGBM sidecar feature_order mismatch")
        import lightgbm as lgb

        booster = lgb.Booster(model_file=str(path))
        inst = cls()
        inst._preprocessor = prep
        inst._model = booster
        inst._fitted = True
        return inst


ADAPTER_REGISTRY: dict[ModelFamily, type[WildfireModelAdapter]] = {
    ModelFamily.CLIMATOLOGY_BASELINE: ClimatologyBaselineAdapter,
    ModelFamily.LOGISTIC_REGRESSION: LogisticRegressionAdapter,
    ModelFamily.RANDOM_FOREST: RandomForestAdapter,
    ModelFamily.XGBOOST_CPU: XGBoostAdapter,
    ModelFamily.LIGHTGBM_CPU: LightGBMAdapter,
}


def create_adapter(family: ModelFamily) -> WildfireModelAdapter:
    return ADAPTER_REGISTRY[family]()


def load_adapter_from_artifact(metadata: ModelArtifactMetadata) -> WildfireModelAdapter:
    """Verify SHA-256 checksum & security boundary and restore a fresh adapter instance."""
    return ADAPTER_REGISTRY[metadata.model_family].load_from_artifact(metadata)


def list_model_families() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fam, cls in ADAPTER_REGISTRY.items():
        try:
            lib_ver = cls.library_version()
            status = "AVAILABLE_CPU"
        except MissingDependencyError as exc:
            lib_ver = str(exc)
            status = "BLOCKED_DEPENDENCY"
        rows.append(
            {
                "model_family": fam.value,
                "algorithm_version": cls.algorithm_version,
                "library_version": lib_ver,
                "status": status,
                "data_origin_permitted": DataOrigin.SYNTHETIC.value,
                "real_training_allowed": False,
            }
        )
    return rows
