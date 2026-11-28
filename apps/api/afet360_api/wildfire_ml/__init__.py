"""WF-4B-PREP Scientific Feature Engineering and Dataset Foundation (Synthetic-Only).

This package provides the pure-Python scientific feature registry, temporal/spatial
alignment, label eligibility, leakage detection, chronological/spatial splitting,
dataset builder, and readiness gates for AFET360 wildfire research.

Boundaries:
- Phase 4B is NOT_STARTED; real scientific dataset generation is fail-closed blocked.
- Real negative training label count = 0; real research prediction count = 0.
- No external network acquisition is performed by this package.
"""

from .builder import RealDatasetBlockedError, build_wildfire_dataset
from .contracts import (
    AggregationMethod,
    DatasetBuildResult,
    DatasetManifest,
    DatasetReadinessReport,
    ExperimentClass,
    FeatureGroup,
    FeatureObservation,
    FeatureVector,
    LabelEligibilityDecision,
    LeakageClass,
    LeakageFinding,
    MissingReason,
    ReadinessVerdict,
    SpatialAlignmentRecord,
    SplitAssignment,
    SplitManifest,
    TargetClusterRecord,
    TrainingSampleCandidate,
    WildfireFeatureDefinition,
)
from .feature_registry import (
    WILDFIRE_FEATURE_REGISTRY,
    WILDFIRE_FEATURE_REGISTRY_VERSION,
    get_feature_definition,
    list_features_by_group,
    validate_feature_registry,
)

__all__ = [
    "AggregationMethod",
    "DatasetBuildResult",
    "DatasetManifest",
    "DatasetReadinessReport",
    "ExperimentClass",
    "FeatureGroup",
    "FeatureObservation",
    "FeatureVector",
    "LabelEligibilityDecision",
    "LeakageClass",
    "LeakageFinding",
    "MissingReason",
    "ReadinessVerdict",
    "RealDatasetBlockedError",
    "SpatialAlignmentRecord",
    "SplitAssignment",
    "SplitManifest",
    "TargetClusterRecord",
    "TrainingSampleCandidate",
    "WILDFIRE_FEATURE_REGISTRY",
    "WILDFIRE_FEATURE_REGISTRY_VERSION",
    "WildfireFeatureDefinition",
    "build_wildfire_dataset",
    "get_feature_definition",
    "list_features_by_group",
    "validate_feature_registry",
]
