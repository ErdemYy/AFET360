"""Spatial-temporal block bootstrap, event-level evaluation, selective abstention, and test freeze (WF-4D-PREP)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import random
from statistics import median
from typing import Any, Callable, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import ObservationLabel

from .contracts import ExperimentClass, TargetClusterRecord
from .evaluation_contracts import (
    BootstrapConfidenceInterval,
    EvaluationProtocol,
    EvaluationSample,
    EventLevelEvaluationResult,
    PairedModelComparison,
    RiskCoverageCurve,
    RiskCoveragePoint,
    TestFreezeManifest,
)
from .metrics import (
    compute_average_precision,
    compute_brier_score,
    compute_log_loss,
    compute_roc_auc,
    validate_probability,
)


class TestFreezeViolationError(RuntimeError):
    """Raised when held-out test parameters are silently modified after an initial test access."""

    __test__ = False


def _sha256_json(obj: Any) -> str:
    return sha256(
        json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _percentile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        raise ValueError("Cannot compute percentile of empty list")
    idx = q * (len(sorted_vals) - 1)
    lo = int(idx)
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = idx - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 8)


def _metric_fn(
    name: str, log_loss_eps: float
) -> Callable[[list[int], list[float]], float | None]:
    if name == "average_precision":
        return compute_average_precision
    if name == "roc_auc":
        return compute_roc_auc
    if name == "brier_score":
        return compute_brier_score
    if name == "log_loss":
        return lambda yt, yp: compute_log_loss(yt, yp, eps=log_loss_eps)
    raise ValueError(f"Unsupported bootstrap metric: {name}")


def _group_blocks(
    samples: list[EvaluationSample],
    *,
    block_mode: Literal["SPATIOTEMPORAL_BLOCK", "TEMPORAL_BLOCK", "SPATIAL_BLOCK"],
) -> dict[str, list[EvaluationSample]]:
    groups: dict[str, list[EvaluationSample]] = {}
    for s in sorted(samples, key=lambda item: str(item.sample_id)):
        if block_mode == "TEMPORAL_BLOCK":
            key = s.temporal_block
        elif block_mode == "SPATIAL_BLOCK":
            key = s.spatial_block
        else:
            key = f"{s.temporal_block}::{s.spatial_block}"
        groups.setdefault(key, []).append(s)
    return groups


def block_bootstrap_metric(
    *,
    eligible_samples: list[EvaluationSample],
    metric_name: Literal["average_precision", "roc_auc", "brier_score", "log_loss"],
    block_mode: Literal[
        "SPATIOTEMPORAL_BLOCK", "TEMPORAL_BLOCK", "SPATIAL_BLOCK"
    ] = "SPATIOTEMPORAL_BLOCK",
    replicates: int = 200,
    seed: int = 2026,
    protocol: EvaluationProtocol | None = None,
) -> BootstrapConfidenceInterval:
    """Compute percentile CI via spatial-temporal block resampling (NOT naive IID row bootstrap)."""
    proto = protocol or EvaluationProtocol()
    fn = _metric_fn(metric_name, proto.log_loss_eps)
    ordered = sorted(eligible_samples, key=lambda s: str(s.sample_id))
    in_hash = _sha256_json([str(s.sample_id) for s in ordered])

    y_all = [1 if s.true_label == ObservationLabel.POSITIVE else 0 for s in ordered]
    p_all = [
        validate_probability(float(s.predicted_probability))
        for s in ordered
        if s.predicted_probability is not None
    ]
    point_est = fn(y_all, p_all) if len(y_all) == len(p_all) and y_all else None

    blocks = _group_blocks(ordered, block_mode=block_mode)
    block_keys = sorted(blocks.keys())
    if len(block_keys) < proto.min_bootstrap_blocks:
        return BootstrapConfidenceInterval(
            metric_name=metric_name,
            point_estimate=point_est,
            ci_lower=None,
            ci_upper=None,
            block_definition=block_mode,
            block_count=len(block_keys),
            random_seed=seed,
            replicates_requested=replicates,
            valid_replicates=0,
            failed_replicates=replicates,
            status="INSUFFICIENT_BLOCKS",
            input_checksum=in_hash,
        )

    rng = random.Random(seed)
    boot_vals: list[float] = []
    failed = 0
    k_blocks = len(block_keys)

    for _ in range(replicates):
        drawn_keys = [block_keys[rng.randrange(k_blocks)] for _ in range(k_blocks)]
        yb: list[int] = []
        pb: list[float] = []
        for bk in drawn_keys:
            for s in blocks[bk]:
                if s.predicted_probability is None:
                    continue
                yb.append(1 if s.true_label == ObservationLabel.POSITIVE else 0)
                pb.append(float(s.predicted_probability))
        val = fn(yb, pb)
        if val is None:
            failed += 1
        else:
            boot_vals.append(val)

    if len(boot_vals) < max(20, int(0.5 * replicates)):
        return BootstrapConfidenceInterval(
            metric_name=metric_name,
            point_estimate=point_est,
            ci_lower=None,
            ci_upper=None,
            block_definition=block_mode,
            block_count=k_blocks,
            random_seed=seed,
            replicates_requested=replicates,
            valid_replicates=len(boot_vals),
            failed_replicates=failed,
            status="INSUFFICIENT_VALID_REPLICATES",
            input_checksum=in_hash,
        )

    boot_vals.sort()
    return BootstrapConfidenceInterval(
        metric_name=metric_name,
        point_estimate=point_est,
        ci_lower=_percentile(boot_vals, 0.025),
        ci_upper=_percentile(boot_vals, 0.975),
        block_definition=block_mode,
        block_count=k_blocks,
        random_seed=seed,
        replicates_requested=replicates,
        valid_replicates=len(boot_vals),
        failed_replicates=failed,
        status="COMPUTED",
        input_checksum=in_hash,
    )


def paired_block_bootstrap_comparison(
    *,
    samples_a: list[EvaluationSample],
    samples_b: list[EvaluationSample],
    model_a_name: str,
    model_b_name: str,
    metric_name: Literal["average_precision", "roc_auc", "brier_score", "log_loss"],
    horizon: ForecastHorizon,
    block_mode: Literal[
        "SPATIOTEMPORAL_BLOCK", "TEMPORAL_BLOCK", "SPATIAL_BLOCK"
    ] = "SPATIOTEMPORAL_BLOCK",
    replicates: int = 200,
    seed: int = 2026,
    protocol: EvaluationProtocol | None = None,
) -> PairedModelComparison:
    """Compare two models on identical sample IDs and identical spatial-temporal block draws."""
    proto = protocol or EvaluationProtocol()
    map_a = {s.sample_id: s for s in samples_a}
    map_b = {s.sample_id: s for s in samples_b}
    if set(map_a.keys()) != set(map_b.keys()):
        raise ValueError(
            "Paired model comparison requires identical eligible sample_id denominators "
            f"(len_a={len(map_a)}, len_b={len(map_b)})."
        )

    common_ids = sorted(map_a.keys(), key=str)
    ordered_a = [map_a[sid] for sid in common_ids]
    ordered_b = [map_b[sid] for sid in common_ids]
    fn = _metric_fn(metric_name, proto.log_loss_eps)

    y_all = [1 if s.true_label == ObservationLabel.POSITIVE else 0 for s in ordered_a]
    pa_all = [
        validate_probability(float(s.predicted_probability))
        for s in ordered_a
        if s.predicted_probability is not None
    ]
    pb_all = [
        validate_probability(float(s.predicted_probability))
        for s in ordered_b
        if s.predicted_probability is not None
    ]
    est_a = fn(y_all, pa_all) if y_all else None
    est_b = fn(y_all, pb_all) if y_all else None
    pt_diff = (
        round(est_a - est_b, 8) if (est_a is not None and est_b is not None) else None
    )

    blocks_a = _group_blocks(ordered_a, block_mode=block_mode)
    block_keys = sorted(blocks_a.keys())
    if len(block_keys) < proto.min_bootstrap_blocks:
        return PairedModelComparison(
            model_a_name=model_a_name,
            model_b_name=model_b_name,
            metric_name=metric_name,
            horizon=horizon,
            model_a_estimate=est_a,
            model_b_estimate=est_b,
            point_difference=pt_diff,
            ci_lower=None,
            ci_upper=None,
            sample_support=len(common_ids),
            block_support=len(block_keys),
            valid_replicates=0,
            status="INSUFFICIENT_BLOCKS",
        )

    rng = random.Random(seed)
    diffs: list[float] = []
    k_blocks = len(block_keys)
    for _ in range(replicates):
        drawn = [block_keys[rng.randrange(k_blocks)] for _ in range(k_blocks)]
        yb: list[int] = []
        pab: list[float] = []
        pbb: list[float] = []
        for bk in drawn:
            for sa in blocks_a[bk]:
                sb = map_b[sa.sample_id]
                if sa.predicted_probability is None or sb.predicted_probability is None:
                    continue
                yb.append(1 if sa.true_label == ObservationLabel.POSITIVE else 0)
                pab.append(float(sa.predicted_probability))
                pbb.append(float(sb.predicted_probability))
        va = fn(yb, pab)
        vb = fn(yb, pbb)
        if va is not None and vb is not None:
            diffs.append(va - vb)

    if len(diffs) < max(20, int(0.5 * replicates)):
        return PairedModelComparison(
            model_a_name=model_a_name,
            model_b_name=model_b_name,
            metric_name=metric_name,
            horizon=horizon,
            model_a_estimate=est_a,
            model_b_estimate=est_b,
            point_difference=pt_diff,
            ci_lower=None,
            ci_upper=None,
            sample_support=len(common_ids),
            block_support=k_blocks,
            valid_replicates=len(diffs),
            status="INSUFFICIENT_VALID_REPLICATES",
        )

    diffs.sort()
    return PairedModelComparison(
        model_a_name=model_a_name,
        model_b_name=model_b_name,
        metric_name=metric_name,
        horizon=horizon,
        model_a_estimate=est_a,
        model_b_estimate=est_b,
        point_difference=pt_diff,
        ci_lower=_percentile(diffs, 0.025),
        ci_upper=_percentile(diffs, 0.975),
        sample_support=len(common_ids),
        block_support=k_blocks,
        valid_replicates=len(diffs),
        status="COMPUTED",
    )


def evaluate_event_level(
    *,
    eligible_samples: list[EvaluationSample],
    clusters_by_id: dict[UUID, TargetClusterRecord],
    horizon: ForecastHorizon,
    threshold: float,
) -> EventLevelEvaluationResult:
    """Evaluate unique TargetClusterRecord recall and alert-episode precision without duplicate counting."""
    validate_probability(threshold)
    unique_clusters: set[UUID] = set()
    detected_clusters: set[UUID] = set()
    lead_times_by_cluster: dict[UUID, list[float]] = {}

    alert_samples: list[EvaluationSample] = []
    for s in sorted(eligible_samples, key=lambda x: (str(x.cell_id), x.issue_time)):
        for cid in s.target_cluster_ids:
            unique_clusters.add(cid)
        is_alert = (
            s.predicted_probability is not None and s.predicted_probability >= threshold
        )
        if is_alert:
            alert_samples.append(s)
            for cid in s.target_cluster_ids:
                detected_clusters.add(cid)
                clust = clusters_by_id.get(cid)
                if clust is not None:
                    lt_h = (
                        clust.first_observed_at - s.issue_time
                    ).total_seconds() / 3600.0
                    if lt_h >= 0.0:
                        lead_times_by_cluster.setdefault(cid, []).append(lt_h)

    # Group contiguous/overlapping alert samples per cell into discrete alert episodes
    episodes: list[list[EvaluationSample]] = []
    by_cell: dict[UUID, list[EvaluationSample]] = {}
    for s in alert_samples:
        by_cell.setdefault(s.cell_id, []).append(s)

    gap_limit = timedelta(hours=int(horizon))
    for _, cell_alerts in sorted(by_cell.items(), key=lambda kv: str(kv[0])):
        cell_alerts.sort(key=lambda x: x.issue_time)
        current: list[EvaluationSample] = [cell_alerts[0]]
        for item in cell_alerts[1:]:
            if item.issue_time - current[-1].issue_time <= gap_limit:
                current.append(item)
            else:
                episodes.append(current)
                current = [item]
        episodes.append(current)

    matched_episodes = sum(
        1 for ep in episodes if any(len(s.target_cluster_ids) > 0 for s in ep)
    )
    unmatched_episodes = len(episodes) - matched_episodes
    duplicate_alerts_collapsed = len(alert_samples) - len(episodes)

    total_c = len(unique_clusters)
    det_c = len(detected_clusters)
    recall = round(det_c / total_c, 8) if total_c > 0 else None
    ep_prec = round(matched_episodes / len(episodes), 8) if episodes else None

    # Earliest detection lead time per unique detected cluster (not operational early warning!)
    cluster_leads = [max(v) for v in lead_times_by_cluster.values() if v]
    lt_min = round(min(cluster_leads), 4) if cluster_leads else None
    lt_med = round(float(median(cluster_leads)), 4) if cluster_leads else None
    lt_max = round(max(cluster_leads), 4) if cluster_leads else None

    return EventLevelEvaluationResult(
        horizon=horizon,
        threshold_used=threshold,
        unique_target_clusters=total_c,
        detected_clusters=det_c,
        missed_clusters=total_c - det_c,
        cluster_detection_recall=recall,
        alert_sample_count=len(alert_samples),
        matched_alert_episode_count=matched_episodes,
        unmatched_alert_episode_count=unmatched_episodes,
        duplicate_alerts_collapsed=duplicate_alerts_collapsed,
        event_episode_precision=ep_prec,
        lead_time_hours_min=lt_min,
        lead_time_hours_median=lt_med,
        lead_time_hours_max=lt_max,
    )


def evaluate_risk_coverage(
    *,
    all_eligible_or_abstained: list[EvaluationSample],
    decision_threshold: float = 0.5,
    confidence_thresholds: tuple[float, ...] = (0.0, 0.1, 0.2, 0.3, 0.4, 0.45),
) -> RiskCoverageCurve:
    """Compute Risk-Coverage curve using calibration-dependent `|p - 0.5|` proxy.

    Abstained samples are NEVER converted to negative labels; zero-coverage points return None risk.
    """
    validate_probability(decision_threshold)
    valid_pool = [
        s
        for s in all_eligible_or_abstained
        if s.true_label
        in {ObservationLabel.POSITIVE, ObservationLabel.OBSERVED_NEGATIVE}
    ]
    total_n = len(valid_pool)
    always_abstained = sum(
        1 for s in valid_pool if s.abstained or s.predicted_probability is None
    )
    points: list[RiskCoveragePoint] = []

    for c_thr in confidence_thresholds:
        kept = [
            s
            for s in valid_pool
            if not s.abstained
            and s.predicted_probability is not None
            and abs(float(s.predicted_probability) - 0.5) >= c_thr
        ]
        k_n = len(kept)
        cov = round(k_n / total_n, 8) if total_n > 0 else 0.0
        if k_n == 0:
            points.append(
                RiskCoveragePoint(
                    confidence_threshold=c_thr,
                    coverage=cov,
                    evaluated_sample_count=0,
                    abstained_count=total_n,
                    selective_risk_brier=None,
                    selective_error_rate=None,
                    positive_support=0,
                    negative_support=0,
                )
            )
            continue
        yt = [1 if s.true_label == ObservationLabel.POSITIVE else 0 for s in kept]
        yp = [
            float(s.predicted_probability)
            for s in kept
            if s.predicted_probability is not None
        ]
        brier = compute_brier_score(yt, yp)
        errs = sum(
            1
            for y, p in zip(yt, yp, strict=True)
            if (1 if p >= decision_threshold else 0) != y
        )
        points.append(
            RiskCoveragePoint(
                confidence_threshold=c_thr,
                coverage=cov,
                evaluated_sample_count=k_n,
                abstained_count=total_n - k_n,
                selective_risk_brier=brier,
                selective_error_rate=round(errs / k_n, 8),
                positive_support=sum(yt),
                negative_support=k_n - sum(yt),
            )
        )

    return RiskCoverageCurve(
        total_eligible_before_abstention=total_n,
        always_abstained_count=always_abstained,
        points=tuple(points),
    )


class TestFreezeRegistry:
    """Guarded held-out test freeze tracker with optional atomic persistent ledger.

    When `ledger_path` is provided:
    - All freeze registrations, snapshot locks, and access logs persist atomically across
      process restarts and CLI re-executions (`tmp -> fsync -> os.replace`).
    - Concurrent evaluation attempts on the same ledger fail closed via an exclusive lockfile.
    - Real (`data_origin != SYNTHETIC`) held-out test snapshots are locked by
      `(dataset_checksum, sample_identity_checksum, horizon)` so changing `experiment_id`,
      `experiment_revision`, or `model_key` in a new process CANNOT bypass single-use freeze.
    - Interrupted evaluations (`IN_PROGRESS`) fail closed on restart until explicitly audited.
    """

    __test__ = False

    def __init__(self, ledger_path: Path | None = None) -> None:
        self._ledger_path: Path | None = (
            ledger_path.resolve() if ledger_path is not None else None
        )
        self._manifests: dict[UUID, TestFreezeManifest] = {}
        self._consumed_real_snapshots: dict[str, dict[str, Any]] = {}
        self._in_progress: dict[str, dict[str, Any]] = {}
        if self._ledger_path is not None:
            self._load_ledger()

    @staticmethod
    def snapshot_key(
        *,
        dataset_checksum: str,
        sample_identity_checksum: str,
        horizon: ForecastHorizon,
    ) -> str:
        return f"{dataset_checksum}:{sample_identity_checksum}:{int(horizon)}h"

    def _lock_path(self) -> Path | None:
        if self._ledger_path is None:
            return None
        return self._ledger_path.with_suffix(self._ledger_path.suffix + ".lock")

    def _acquire_lock(self) -> int | None:
        lpath = self._lock_path()
        if lpath is None:
            return None
        lpath.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(lpath), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise TestFreezeViolationError(
                f"Concurrent held-out test freeze evaluation detected (lock exists: {lpath.name})."
            ) from exc
        os.write(
            fd,
            json.dumps(
                {"pid": os.getpid(), "acquired_at": datetime.now(UTC).isoformat()}
            ).encode("utf-8"),
        )
        return fd

    def _release_lock(self, fd: int | None) -> None:
        if fd is not None:
            os.close(fd)
        lpath = self._lock_path()
        if lpath is not None and lpath.exists():
            lpath.unlink(missing_ok=True)

    def _load_ledger(self) -> None:
        if self._ledger_path is None or not self._ledger_path.is_file():
            return
        raw = json.loads(self._ledger_path.read_text(encoding="utf-8"))
        self._manifests = {}
        for k, v in raw.get("manifests", {}).items():
            self._manifests[UUID(k)] = TestFreezeManifest.model_validate(v)
        self._consumed_real_snapshots = dict(raw.get("consumed_real_snapshots", {}))
        self._in_progress = dict(raw.get("in_progress", {}))

    def _persist_ledger_atomic(self) -> None:
        if self._ledger_path is None:
            return
        self._ledger_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ledger_version": "wf-4d-prep.test-freeze-ledger.v1",
            "updated_at": datetime.now(UTC).isoformat(),
            "manifests": {
                str(k): v.model_dump(mode="json") for k, v in self._manifests.items()
            },
            "consumed_real_snapshots": self._consumed_real_snapshots,
            "in_progress": self._in_progress,
        }
        data = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        tmp_path = self._ledger_path.with_suffix(
            f"{self._ledger_path.suffix}.{os.getpid()}.tmp"
        )
        with tmp_path.open("wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, self._ledger_path)

    def register_freeze(
        self,
        *,
        experiment_revision: int,
        dataset_checksum: str,
        model_artifact_checksum: str,
        preprocessor_checksum: str,
        calibrator_checksum: str,
        threshold_policy_checksum: str,
        evaluation_protocol_version: str,
        sample_identity_checksum: str,
        experiment_class: ExperimentClass,
        horizon: ForecastHorizon,
        data_origin: DataOrigin,
        model_key: str = "default",
    ) -> TestFreezeManifest:
        fd = self._acquire_lock()
        try:
            self._load_ledger()
            freeze_id = uuid5(
                NAMESPACE_URL,
                f"afet360:wf4d:freeze:{model_key}:{experiment_class.value}:{int(horizon)}:rev{experiment_revision}:{dataset_checksum}",
            )
            snap_key = self.snapshot_key(
                dataset_checksum=dataset_checksum,
                sample_identity_checksum=sample_identity_checksum,
                horizon=horizon,
            )
            if (
                data_origin != DataOrigin.SYNTHETIC
                and snap_key in self._consumed_real_snapshots
            ):
                prior = self._consumed_real_snapshots[snap_key]
                raise TestFreezeViolationError(
                    f"Real held-out test snapshot {snap_key} was already consumed "
                    f"(freeze_id={prior.get('freeze_id')}); changing experiment_id/revision cannot bypass single-use freeze."
                )
            if str(freeze_id) in self._in_progress:
                raise TestFreezeViolationError(
                    f"Interrupted held-out test evaluation detected for freeze {freeze_id}; "
                    "audit and resolve before re-registering."
                )

            manifest = TestFreezeManifest(
                freeze_id=freeze_id,
                experiment_revision=experiment_revision,
                dataset_checksum=dataset_checksum,
                model_artifact_checksum=model_artifact_checksum,
                preprocessor_checksum=preprocessor_checksum,
                calibrator_checksum=calibrator_checksum,
                threshold_policy_checksum=threshold_policy_checksum,
                evaluation_protocol_version=evaluation_protocol_version,
                sample_identity_checksum=sample_identity_checksum,
                experiment_class=experiment_class,
                horizon=horizon,
                data_origin=data_origin,
                created_at=datetime.now(UTC),
                access_count=0,
                prior_access_audit=(),
            )
            existing = self._manifests.get(freeze_id)
            if (
                existing is not None
                and existing.access_count > 0
                and existing.fingerprint() != manifest.fingerprint()
            ):
                raise TestFreezeViolationError(
                    f"Silent parameter mutation after held-out test access detected for freeze {freeze_id}; "
                    "increment experiment_revision and log prior test access instead."
                )
            if (
                existing is not None
                and existing.fingerprint() == manifest.fingerprint()
            ):
                return existing
            self._manifests[freeze_id] = manifest
            self._persist_ledger_atomic()
            return manifest
        finally:
            self._release_lock(fd)

    def begin_test_evaluation(
        self,
        *,
        freeze_id: UUID,
        expected_fingerprint: str,
        access_note: str,
    ) -> TestFreezeManifest:
        """Atomically mark a held-out test evaluation IN_PROGRESS before scoring begins."""
        fd = self._acquire_lock()
        try:
            self._load_ledger()
            manifest = self._manifests.get(freeze_id)
            if manifest is None:
                raise TestFreezeViolationError(
                    f"Unregistered test freeze ID: {freeze_id}"
                )
            if manifest.fingerprint() != expected_fingerprint:
                raise TestFreezeViolationError(
                    "Held-out test access rejected: configuration fingerprint changed after freeze."
                )
            if str(freeze_id) in self._in_progress:
                raise TestFreezeViolationError(
                    f"Interrupted or concurrent evaluation already IN_PROGRESS for freeze {freeze_id}."
                )
            snap_key = self.snapshot_key(
                dataset_checksum=manifest.dataset_checksum,
                sample_identity_checksum=manifest.sample_identity_checksum,
                horizon=manifest.horizon,
            )
            if manifest.data_origin != DataOrigin.SYNTHETIC and (
                manifest.access_count >= 1 or snap_key in self._consumed_real_snapshots
            ):
                raise TestFreezeViolationError(
                    "Real held-out test set has already been accessed once; cannot re-evaluate same snapshot."
                )
            self._in_progress[str(freeze_id)] = {
                "started_at": datetime.now(UTC).isoformat(),
                "pid": os.getpid(),
                "access_note": access_note,
                "snapshot_key": snap_key,
            }
            self._persist_ledger_atomic()
            return manifest
        finally:
            self._release_lock(fd)

    def record_test_access(
        self,
        *,
        freeze_id: UUID,
        expected_fingerprint: str,
        access_note: str,
    ) -> TestFreezeManifest:
        """Atomically commit a held-out test access (and permanently lock real snapshots)."""
        fd = self._acquire_lock()
        try:
            self._load_ledger()
            manifest = self._manifests.get(freeze_id)
            if manifest is None:
                raise TestFreezeViolationError(
                    f"Unregistered test freeze ID: {freeze_id}"
                )
            if manifest.fingerprint() != expected_fingerprint:
                raise TestFreezeViolationError(
                    "Held-out test access rejected: configuration fingerprint changed after freeze."
                )
            snap_key = self.snapshot_key(
                dataset_checksum=manifest.dataset_checksum,
                sample_identity_checksum=manifest.sample_identity_checksum,
                horizon=manifest.horizon,
            )
            if manifest.data_origin != DataOrigin.SYNTHETIC and (
                manifest.access_count >= 1 or snap_key in self._consumed_real_snapshots
            ):
                raise TestFreezeViolationError(
                    "Real held-out test set has already been accessed once; create a new experiment_revision."
                )
            updated = manifest.model_copy(
                update={
                    "access_count": manifest.access_count + 1,
                    "prior_access_audit": (
                        *manifest.prior_access_audit,
                        f"{datetime.now(UTC).isoformat()}|{access_note}",
                    ),
                }
            )
            self._manifests[freeze_id] = updated
            self._in_progress.pop(str(freeze_id), None)
            if updated.data_origin != DataOrigin.SYNTHETIC:
                self._consumed_real_snapshots[snap_key] = {
                    "freeze_id": str(freeze_id),
                    "experiment_revision": updated.experiment_revision,
                    "consumed_at": datetime.now(UTC).isoformat(),
                    "access_note": access_note,
                }
            self._persist_ledger_atomic()
            return updated
        finally:
            self._release_lock(fd)
