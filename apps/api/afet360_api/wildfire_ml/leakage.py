"""Fail-closed scientific temporal, availability, and split leakage detector (WF-4B-PREP)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from afet360_api.science.common import DataOrigin

from .contracts import (
    ExperimentClass,
    FeatureVector,
    LeakageClass,
    LeakageFinding,
    SplitManifest,
    TrainingSampleCandidate,
)
from .feature_registry import WILDFIRE_FEATURE_REGISTRY

FORBIDDEN_PREDICTIVE_FEATURE_NAMES: frozenset[str] = frozenset(
    {
        "label",
        "target",
        "target_cluster_id",
        "target_cluster_ids",
        "future_target_count",
        "outcome_coverage",
        "outcome_coverage_fraction",
        "outcome_coverage_status",
        "coverage_status",
        "pass_count",
        "valid_pixel_count",
        "fire_mask_valid",
        "negative_label_generation_blocked",
        "temporal_completeness_verified",
        "acquisition_complete",
        "outcome_end_result",
        "future_observation_status",
        "future_source_revision",
        "split",
        "dataset_split",
    }
)


def _is_forbidden_predictive_name(feature_id: str) -> bool:
    low = feature_id.lower()
    if low in FORBIDDEN_PREDICTIVE_FEATURE_NAMES:
        return True
    return (
        low.startswith("outcome_")
        or low.startswith("future_")
        or low.startswith("target_")
        or low.startswith("label_")
    )


def detect_feature_leakage(
    *,
    candidates: list[TrainingSampleCandidate],
    feature_vectors: list[FeatureVector],
) -> list[LeakageFinding]:
    """Inspect every candidate sample and FeatureObservation for fail-closed leakage rules."""
    cand_by_id = {c.sample_id: c for c in candidates}
    findings: list[LeakageFinding] = []

    for vec in feature_vectors:
        cand = cand_by_id.get(vec.sample_id)
        if cand is None:
            continue
        issue_time = cand.forecast_issue_time
        is_strict = cand.experiment_class == ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH

        for key in vec.values:
            if _is_forbidden_predictive_name(key):
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_OUTCOME_COVERAGE_IN_FEATURES",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=key,
                        message=(
                            "Outcome-window coverage, label eligibility, or target metadata "
                            "is strictly forbidden in predictive feature vectors."
                        ),
                        evidence={"forbidden_feature_key": key},
                    )
                )

        for obs in vec.observations:
            if _is_forbidden_predictive_name(obs.feature_id):
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_OUTCOME_COVERAGE_IN_FEATURES",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=obs.feature_id,
                        message=(
                            "Outcome-window coverage or label metadata observation is forbidden "
                            "as a predictive input feature."
                        ),
                        evidence={"forbidden_feature_id": obs.feature_id},
                    )
                )
            feat_def = WILDFIRE_FEATURE_REGISTRY.get(obs.feature_id)

            # 1. Centered rolling window prohibition
            if obs.temporal_window_mode == "CENTERED":
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_CENTERED_ROLLING_WINDOW",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=obs.feature_id,
                        message="Centered rolling aggregation uses future observations past forecast_issue_time.",
                        evidence={"temporal_window_mode": obs.temporal_window_mode},
                    )
                )

            # 2. Future observation or outcome-window hotspot leaked into features
            if obs.observed_at is not None and obs.observed_at >= issue_time:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_FUTURE_OBSERVATION_TIME",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=obs.feature_id,
                        message="Feature observed_at is at or after forecast_issue_time (outcome leakage).",
                        evidence={
                            "observed_at": obs.observed_at.isoformat(),
                            "forecast_issue_time": issue_time.isoformat(),
                        },
                    )
                )

            # 3. Feature valid_end past forecast_issue_time (except explicit forecast leads)
            is_forecast_lead = (
                feat_def is not None
                and feat_def.leakage_class == LeakageClass.FORECAST_REQUIRES_PUBLICATION_PROOF
                and obs.forecast_run_time is not None
            )
            if not is_forecast_lead and obs.valid_end > issue_time:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_FUTURE_VALID_END",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=obs.feature_id,
                        message="Feature valid_end extends past forecast_issue_time (e.g., future NDVI composite).",
                        evidence={
                            "valid_end": obs.valid_end.isoformat(),
                            "forecast_issue_time": issue_time.isoformat(),
                        },
                    )
                )

            # 4. Forecast run time after issue time
            if obs.forecast_run_time is not None and obs.forecast_run_time > issue_time:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_FUTURE_FORECAST_RUN",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        feature_id=obs.feature_id,
                        message="Forecast run_time is after forecast_issue_time.",
                        evidence={
                            "forecast_run_time": obs.forecast_run_time.isoformat(),
                            "forecast_issue_time": issue_time.isoformat(),
                        },
                    )
                )

            # 5. Strict-as-of specific checks
            if is_strict:
                if obs.data_origin == DataOrigin.REANALYSIS or (
                    feat_def is not None
                    and feat_def.leakage_class == LeakageClass.RETROSPECTIVE_REANALYSIS_ONLY
                ):
                    findings.append(
                        LeakageFinding(
                            rule_id="LEAK_REANALYSIS_IN_STRICT_AS_OF",
                            severity="CRITICAL",
                            sample_id=cand.sample_id,
                            feature_id=obs.feature_id,
                            message="Reanalysis input (ERA5/ERA5-Land) is forbidden in STRICT_AS_OF_FORECAST_RESEARCH.",
                            evidence={"source_dataset": obs.source_dataset},
                        )
                    )

                if (
                    feat_def is not None
                    and feat_def.leakage_class == LeakageClass.FORECAST_REQUIRES_PUBLICATION_PROOF
                    and obs.availability_evidence != "VERIFIED_PUBLICATION_PROOF"
                ):
                    findings.append(
                        LeakageFinding(
                            rule_id="LEAK_MISSING_PUBLICATION_EVIDENCE",
                            severity="CRITICAL",
                            sample_id=cand.sample_id,
                            feature_id=obs.feature_id,
                            message=(
                                "STRICT_AS_OF_FORECAST_RESEARCH requires VERIFIED_PUBLICATION_PROOF; "
                                f"got {obs.availability_evidence}."
                            ),
                            evidence={"availability_evidence": obs.availability_evidence},
                        )
                    )

                if obs.published_at is not None and obs.published_at > issue_time:
                    findings.append(
                        LeakageFinding(
                            rule_id="LEAK_POST_ISSUE_PUBLICATION",
                            severity="CRITICAL",
                            sample_id=cand.sample_id,
                            feature_id=obs.feature_id,
                            message=(
                                "Product published_at is after forecast_issue_time "
                                "(e.g., static 2021 WorldCover used before Oct 2022 publication)."
                            ),
                            evidence={
                                "published_at": obs.published_at.isoformat(),
                                "forecast_issue_time": issue_time.isoformat(),
                            },
                        )
                    )

    return findings


def detect_split_leakage(
    *,
    candidates: list[TrainingSampleCandidate],
    split_manifest: SplitManifest,
    train_end: datetime | None = None,
    val_end: datetime | None = None,
) -> list[LeakageFinding]:
    """Detect chronological boundary overflow, cluster leakage across splits, and hierarchy overlap."""
    cand_by_id = {c.sample_id: c for c in candidates}
    findings: list[LeakageFinding] = []

    cluster_splits: dict[UUID, set[str]] = {}
    parent_cell_splits: dict[UUID, set[str]] = {}

    for assign in split_manifest.assignments:
        if assign.split == "PURGED_BUFFER":
            continue
        cand = cand_by_id.get(assign.sample_id)
        if cand is None:
            continue

        if split_manifest.strategy == "CHRONOLOGICAL_BLOCK":
            if assign.split == "TRAIN" and train_end is not None and cand.outcome_end > train_end:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_TRAIN_OUTCOME_OVERFLOW",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        message="TRAIN sample outcome_end overflows into VALIDATION period.",
                        evidence={
                            "outcome_end": cand.outcome_end.isoformat(),
                            "train_end": train_end.isoformat(),
                        },
                    )
                )
            if assign.split == "VALIDATION" and val_end is not None and cand.outcome_end > val_end:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_VAL_OUTCOME_OVERFLOW",
                        severity="CRITICAL",
                        sample_id=cand.sample_id,
                        message="VALIDATION sample outcome_end overflows into TEST period.",
                        evidence={
                            "outcome_end": cand.outcome_end.isoformat(),
                            "val_end": val_end.isoformat(),
                        },
                    )
                )

        for cid in cand.label_decision.target_cluster_ids:
            cluster_splits.setdefault(cid, set()).add(assign.split)

        if split_manifest.strategy == "SPATIAL_BLOCK_HOLDOUT":
            parent_cell_splits.setdefault(cand.parent_10km_cell_id, set()).add(assign.split)

    for cid, splits in cluster_splits.items():
        if len(splits) > 1:
            findings.append(
                LeakageFinding(
                    rule_id="LEAK_CLUSTER_CROSS_SPLIT",
                    severity="CRITICAL",
                    message="Same thermal EventCluster appears in multiple splits.",
                    evidence={"cluster_id": str(cid), "splits": sorted(splits)},
                )
            )

    if split_manifest.strategy == "SPATIAL_BLOCK_HOLDOUT":
        for pcell, splits in parent_cell_splits.items():
            if len(splits) > 1:
                findings.append(
                    LeakageFinding(
                        rule_id="LEAK_SPATIAL_GRID_HIERARCHY_OVERLAP",
                        severity="CRITICAL",
                        message="Same 10 km physical region (or linked 5 km sub-cells) appears in multiple spatial splits.",
                        evidence={"parent_10km_cell_id": str(pcell), "splits": sorted(splits)},
                    )
                )

    return findings
