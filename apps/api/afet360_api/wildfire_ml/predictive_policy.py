"""Predictive feature allowlist policy and train-only deterministic preprocessor (WF-4C-PREP)."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any
from uuid import UUID

from .contracts import ExperimentClass, FeatureGroup, LeakageClass
from .engineering import PreprocessingLeakageError, TrainingOnlyImputer
from .feature_registry import WILDFIRE_FEATURE_REGISTRY
from .leakage import FORBIDDEN_PREDICTIVE_FEATURE_NAMES

MEMORIZATION_GUARD_FIELDS: frozenset[str] = frozenset(
    {
        "cell_id",
        "parent_10km_cell_id",
        "cell_key",
        "sample_id",
        "latitude",
        "longitude",
        "centroid_lat",
        "centroid_lon",
        "forecast_issue_time",
        "source_revision_id",
        "source_dataset",
        "spatial_block",
    }
)


class FeaturePolicyError(ValueError):
    """Raised when a forbidden, leakage-prone, or unregistered feature is requested for modeling."""


def is_forbidden_model_feature(feature_id: str, *, spatial_holdout: bool = False) -> bool:
    low = feature_id.lower()
    if low in FORBIDDEN_PREDICTIVE_FEATURE_NAMES:
        return True
    if (
        low.startswith("outcome_")
        or low.startswith("future_")
        or low.startswith("target_")
        or low.startswith("label_")
    ):
        return True
    if spatial_holdout and low in MEMORIZATION_GUARD_FIELDS:
        return True
    if low in {"cell_id", "sample_id", "source_revision_id", "spatial_block"}:
        return True
    return False


def resolve_predictive_feature_allowlist(
    *,
    experiment_class: ExperimentClass,
    requested_features: tuple[str, ...] | None = None,
    spatial_holdout: bool = False,
    allow_verified_publication_features: bool = False,
) -> tuple[str, ...]:
    """Return an ordered, validated predictive feature allowlist for the given experiment class.

    Being in the feature registry does NOT automatically grant predictive eligibility.
    - `RETROSPECTIVE_EXPLANATORY`: allows ERA5/DEM/WorldCover/Vegetation/Seasonality/Past-Thermal/Prior-Coverage.
    - `STRICT_AS_OF_FORECAST_RESEARCH`: excludes ALL reanalysis (`RETROSPECTIVE_REANALYSIS_ONLY`) and
      pre-publication static proxies unless explicitly eligible; requires verified publication proof for
      `FORECAST_REQUIRES_PUBLICATION_PROOF`.
    - Always rejects labels, target cluster IDs, outcome coverage, future status, split labels, and
      memorization-prone cell/sample identifiers.
    """
    candidates = (
        requested_features
        if requested_features is not None
        else tuple(WILDFIRE_FEATURE_REGISTRY.keys())
    )
    allowed: list[str] = []
    seen: set[str] = set()

    for fid in candidates:
        if fid in seen:
            raise FeaturePolicyError(f"Duplicate feature in allowlist request: {fid}")
        seen.add(fid)
        if is_forbidden_model_feature(fid, spatial_holdout=spatial_holdout):
            raise FeaturePolicyError(
                f"Feature '{fid}' is strictly forbidden as a predictive model input."
            )
        if fid not in WILDFIRE_FEATURE_REGISTRY:
            raise FeaturePolicyError(
                f"Feature '{fid}' is not registered in WILDFIRE_FEATURE_REGISTRY."
            )
        fdef = WILDFIRE_FEATURE_REGISTRY[fid]
        if experiment_class == ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH:
            if fdef.leakage_class == LeakageClass.RETROSPECTIVE_REANALYSIS_ONLY:
                if requested_features is not None:
                    raise FeaturePolicyError(
                        f"Reanalysis feature '{fid}' is forbidden in STRICT_AS_OF_FORECAST_RESEARCH."
                    )
                continue
            if (
                fdef.leakage_class == LeakageClass.FORECAST_REQUIRES_PUBLICATION_PROOF
                and not allow_verified_publication_features
            ):
                if requested_features is not None:
                    raise FeaturePolicyError(
                        f"Feature '{fid}' requires verified publication proof for STRICT_AS_OF_FORECAST_RESEARCH."
                    )
                continue
            if fdef.leakage_class == LeakageClass.STATIC_PROXY_POST_PUBLICATION_ONLY:
                if requested_features is not None:
                    raise FeaturePolicyError(
                        f"Static proxy feature '{fid}' cannot be blindly included in STRICT_AS_OF_FORECAST_RESEARCH."
                    )
                continue
        allowed.append(fid)

    if not allowed:
        raise FeaturePolicyError("Resolved predictive feature allowlist is empty.")
    return tuple(allowed)


def partition_feature_groups(feature_order: tuple[str, ...]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {g.value: [] for g in FeatureGroup}
    for fid in feature_order:
        fdef = WILDFIRE_FEATURE_REGISTRY.get(fid)
        if fdef is not None:
            groups[fdef.group.value].append(fid)
    return {k: v for k, v in groups.items() if v}


@dataclass(frozen=True)
class PreprocessorMetadata:
    fit_scope: str
    feature_order: tuple[str, ...]
    output_feature_names: tuple[str, ...]
    include_missing_indicators: bool
    scale_features: bool
    fit_row_count: int
    constant_features: tuple[str, ...]


class TrainingOnlyPreprocessor:
    """Deterministic train-only numeric imputer, missing-indicator encoder, and z-score scaler.

    Reuses `TrainingOnlyImputer` and strictly rejects non-TRAIN rows in `fit()`.
    Serializes cleanly to plain JSON (zero pickle dependency).
    """

    def __init__(
        self,
        *,
        feature_order: tuple[str, ...],
        include_missing_indicators: bool = True,
        scale_features: bool = True,
    ) -> None:
        if not feature_order:
            raise ValueError("feature_order cannot be empty")
        self._feature_order = feature_order
        self._include_missing_indicators = include_missing_indicators
        self._scale_features = scale_features
        self._imputer = TrainingOnlyImputer()
        self._medians: dict[str, float] = {}
        self._means: dict[str, float] = {}
        self._stds: dict[str, float] = {}
        self._constant_features: tuple[str, ...] = ()
        self._fit_row_count: int = 0
        self._fitted: bool = False

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    @property
    def feature_order(self) -> tuple[str, ...]:
        return self._feature_order

    @property
    def output_feature_names(self) -> tuple[str, ...]:
        names = list(self._feature_order)
        if self._include_missing_indicators:
            names.extend(f"{f}__is_missing" for f in self._feature_order)
        return tuple(names)

    def metadata(self) -> PreprocessorMetadata:
        if not self._fitted:
            raise RuntimeError("TrainingOnlyPreprocessor is not fitted yet.")
        return PreprocessorMetadata(
            fit_scope="TRAIN_ONLY",
            feature_order=self._feature_order,
            output_feature_names=self.output_feature_names,
            include_missing_indicators=self._include_missing_indicators,
            scale_features=self._scale_features,
            fit_row_count=self._fit_row_count,
            constant_features=self._constant_features,
        )

    def _validate_row_values(self, row: dict[str, float | None]) -> dict[str, float | None]:
        extracted: dict[str, float | None] = {}
        for fid in self._feature_order:
            if fid not in row:
                raise ValueError(f"Missing required feature '{fid}' in feature vector")
            val = row[fid]
            if val is not None:
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    raise ValueError(f"Feature '{fid}' has non-numeric value type: {type(val).__name__}")
                fval = float(val)
                if not math.isfinite(fval):
                    raise ValueError(f"Feature '{fid}' has non-finite value: {val}")
                extracted[fid] = fval
            else:
                extracted[fid] = None
        return extracted

    def fit(
        self,
        *,
        rows: list[tuple[UUID, str, dict[str, float | None]]],
    ) -> PreprocessorMetadata:
        if not rows:
            raise ValueError("Cannot fit TrainingOnlyPreprocessor on empty training rows")
        cleaned: list[tuple[UUID, str, dict[str, float | None]]] = []
        for sid, split_name, raw_vals in rows:
            if split_name != "TRAIN":
                raise PreprocessingLeakageError(
                    f"TrainingOnlyPreprocessor.fit received non-TRAIN split '{split_name}' (sample {sid})"
                )
            cleaned.append((sid, split_name, self._validate_row_values(raw_vals)))

        # Delegate median fitting to canonical WF-4B-PREP TrainingOnlyImputer
        self._medians = self._imputer.fit(rows=cleaned)

        # Compute train-only mean and std after imputation (fallback 0.0 only if entire column is missing in train)
        means: dict[str, float] = {}
        stds: dict[str, float] = {}
        constants: list[str] = []
        for fid in self._feature_order:
            med = self._medians.get(fid, 0.0)
            col_vals: list[float] = []
            for _, _, r_vals in cleaned:
                cell_v = r_vals[fid]
                col_vals.append(cell_v if cell_v is not None else med)
            mean_v = sum(col_vals) / len(col_vals)
            var_v = sum((x - mean_v) ** 2 for x in col_vals) / len(col_vals)
            std_v = math.sqrt(var_v)
            means[fid] = round(mean_v, 8)
            if std_v <= 1e-12:
                stds[fid] = 1.0
                constants.append(fid)
            else:
                stds[fid] = round(std_v, 8)

        self._means = means
        self._stds = stds
        self._constant_features = tuple(constants)
        self._fit_row_count = len(cleaned)
        self._fitted = True
        return self.metadata()

    def transform(
        self,
        rows: list[dict[str, float | None]],
        *,
        expected_feature_order: tuple[str, ...] | None = None,
    ) -> list[list[float]]:
        if not self._fitted:
            raise RuntimeError("TrainingOnlyPreprocessor must be fit on TRAIN split before transform")
        if expected_feature_order is not None and expected_feature_order != self._feature_order:
            raise ValueError(
                "Feature order mismatch between caller schema and fitted preprocessor schema"
            )
        matrix: list[list[float]] = []
        for raw_vals in rows:
            vals = self._validate_row_values(raw_vals)
            numeric_part: list[float] = []
            missing_part: list[float] = []
            for fid in self._feature_order:
                raw_v = vals[fid]
                if raw_v is None:
                    is_miss = True
                    filled = self._medians.get(fid, 0.0)
                else:
                    is_miss = False
                    filled = float(raw_v)
                if self._scale_features:
                    scaled = (filled - self._means[fid]) / self._stds[fid]
                else:
                    scaled = filled
                numeric_part.append(float(scaled))
                if self._include_missing_indicators:
                    missing_part.append(1.0 if is_miss else 0.0)
            matrix.append(numeric_part + missing_part)
        return matrix

    def to_dict(self) -> dict[str, Any]:
        if not self._fitted:
            raise RuntimeError("Cannot serialize unfitted TrainingOnlyPreprocessor")
        return {
            "fit_scope": "TRAIN_ONLY",
            "feature_order": list(self._feature_order),
            "include_missing_indicators": self._include_missing_indicators,
            "scale_features": self._scale_features,
            "medians": dict(self._medians),
            "means": dict(self._means),
            "stds": dict(self._stds),
            "constant_features": list(self._constant_features),
            "fit_row_count": self._fit_row_count,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> TrainingOnlyPreprocessor:
        if payload.get("fit_scope") != "TRAIN_ONLY":
            raise ValueError("Refusing to load preprocessor without fit_scope == 'TRAIN_ONLY'")
        inst = cls(
            feature_order=tuple(payload["feature_order"]),
            include_missing_indicators=bool(payload["include_missing_indicators"]),
            scale_features=bool(payload["scale_features"]),
        )
        inst._medians = {str(k): float(v) for k, v in payload["medians"].items()}
        inst._means = {str(k): float(v) for k, v in payload["means"].items()}
        inst._stds = {str(k): float(v) for k, v in payload["stds"].items()}
        inst._constant_features = tuple(payload.get("constant_features", ()))
        inst._fit_row_count = int(payload["fit_row_count"])
        inst._fitted = True
        return inst
