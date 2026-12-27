"""Explainable, fail-closed multi-source earthquake reconciliation engine (EQ-2).

Key scientific & engineering guarantees:
- Sweep-line time-indexed candidate generation (no O(N^2) all-pairs scan).
- WGS84 ellipsoidal geodesic distance (pyproj.Geod), never single-UTM assumption.
- Pre-specified literature-grounded thresholds (never tuned on validation results).
- Same-provider distinct event IDs are never merged (doublet protection).
- Competing candidates and transitive inconsistencies (A~B, B~C, A!~C) are routed
  to AMBIGUOUS_REVIEW_REQUIRED instead of chained connected-component merging.
- PROBABLE_MATCH and AMBIGUOUS_REVIEW_REQUIRED are fail-closed (never auto-merged).
- Canonical events select a preferred representative record via versioned policy;
  coordinates, depth, and magnitude are NEVER averaged across providers.
- Compatibility scores are strictly non-probabilistic (not calibrated probabilities).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
import json
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import Field, StrictBool, StrictInt, StrictStr

from afet360_api.science.common import Contract, ScientificNumber, UtcTime

from .contracts import (
    EarthquakeProvider,
    EarthquakeProviderRecord,
    ReviewStatus,
    geodesic_distance_km,
)

RECONCILIATION_ALGORITHM_VERSION = "eq2.reconcile.v1"
SOURCE_PREFERENCE_VERSION = "eq2.pref.v1"


class MatchDecision(StrEnum):
    SAME_PROVIDER_REVISION = "SAME_PROVIDER_REVISION"
    CONFIRMED_MATCH = "CONFIRMED_MATCH"
    PROBABLE_MATCH = "PROBABLE_MATCH"
    AMBIGUOUS_REVIEW_REQUIRED = "AMBIGUOUS_REVIEW_REQUIRED"
    DISTINCT_EVENT = "DISTINCT_EVENT"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ReconciliationThresholds(Contract):
    """Pre-specified, immutable threshold configuration (v1)."""

    version: StrictStr = RECONCILIATION_ALGORITHM_VERSION
    candidate_max_time_s: ScientificNumber = 20.0
    candidate_max_distance_km: ScientificNumber = 60.0
    candidate_max_mag_diff: ScientificNumber = 1.2
    confirmed_max_time_s: ScientificNumber = 6.0
    confirmed_max_distance_km: ScientificNumber = 25.0
    confirmed_max_mag_diff: ScientificNumber = 0.7
    probable_max_time_s: ScientificNumber = 12.0
    probable_max_distance_km: ScientificNumber = 40.0
    probable_max_mag_diff: ScientificNumber = 1.0
    missing_mag_confirmed_time_s: ScientificNumber = 3.0
    missing_mag_confirmed_distance_km: ScientificNumber = 15.0


DEFAULT_THRESHOLDS = ReconciliationThresholds()


def _mag_scale_family(mag_type: str | None) -> str:
    if not mag_type:
        return "UNKNOWN"
    norm = mag_type.strip().lower()
    if norm.startswith("mw"):
        return "MW"
    if norm in {"mb", "mblg", "mb_lg"}:
        return "MB"
    if norm.startswith("ms"):
        return "MS"
    if norm.startswith("ml"):
        return "ML"
    if norm.startswith("md"):
        return "MD"
    return norm.upper()


def _magnitude_compatibility(
    rec_a: EarthquakeProviderRecord, rec_b: EarthquakeProviderRecord
) -> tuple[float | None, Literal["SAME_SCALE", "CROSS_SCALE", "MISSING_MAGNITUDE"]]:
    if rec_a.magnitude is None or rec_b.magnitude is None:
        return None, "MISSING_MAGNITUDE"
    diff = abs(rec_a.magnitude - rec_b.magnitude)
    fam_a = _mag_scale_family(rec_a.magnitude_type)
    fam_b = _mag_scale_family(rec_b.magnitude_type)
    if fam_a != "UNKNOWN" and fam_a == fam_b:
        return round(diff, 4), "SAME_SCALE"
    return round(diff, 4), "CROSS_SCALE"


def _record_identity(rec: EarthquakeProviderRecord) -> str:
    return f"{rec.provider}:{rec.provider_event_id}"


def _ordered_pair(
    rec_a: EarthquakeProviderRecord, rec_b: EarthquakeProviderRecord
) -> tuple[EarthquakeProviderRecord, EarthquakeProviderRecord]:
    return (
        (rec_a, rec_b)
        if _record_identity(rec_a) <= _record_identity(rec_b)
        else (rec_b, rec_a)
    )


class MatchEvidenceRecord(Contract):
    pair_id: UUID
    record_a_provider: EarthquakeProvider
    record_a_event_id: StrictStr
    record_a_checksum: StrictStr
    record_b_provider: EarthquakeProvider
    record_b_event_id: StrictStr
    record_b_checksum: StrictStr
    time_diff_s: ScientificNumber
    geodesic_distance_km: ScientificNumber
    magnitude_diff: ScientificNumber | None = None
    magnitude_compatibility: Literal["SAME_SCALE", "CROSS_SCALE", "MISSING_MAGNITUDE"]
    depth_diff_km: ScientificNumber | None = None
    missing_evidence: tuple[StrictStr, ...] = ()
    compatibility_score: ScientificNumber
    compatibility_score_is_probability: Literal[False] = False
    decision: MatchDecision
    reason: StrictStr


class AmbiguousReviewItem(Contract):
    review_id: UUID
    pair_id: UUID
    record_a_provider: EarthquakeProvider
    record_a_event_id: StrictStr
    record_b_provider: EarthquakeProvider
    record_b_event_id: StrictStr
    time_diff_s: ScientificNumber
    geodesic_distance_km: ScientificNumber
    magnitude_compatibility: Literal["SAME_SCALE", "CROSS_SCALE", "MISSING_MAGNITUDE"]
    missing_evidence: tuple[StrictStr, ...] = ()
    conflict_reason: StrictStr
    decision_status: Literal[
        "PENDING_REVIEW", "ADJUDICATED_MATCH", "ADJUDICATED_DISTINCT"
    ] = "PENDING_REVIEW"
    algorithm_version: StrictStr = RECONCILIATION_ALGORITHM_VERSION


class CanonicalEventRecord(Contract):
    canonical_event_id: UUID
    canonical_revision_checksum: StrictStr
    preferred_provider: EarthquakeProvider
    preferred_provider_event_id: StrictStr
    preferred_record_checksum: StrictStr
    origin_time: UtcTime
    latitude: ScientificNumber
    longitude: ScientificNumber
    depth_km: ScientificNumber | None = None
    depth_fixed: StrictBool | None = None
    magnitude: ScientificNumber | None = None
    magnitude_type: StrictStr | None = None
    review_status: ReviewStatus
    source_preference_version: StrictStr = SOURCE_PREFERENCE_VERSION
    reconciliation_algorithm_version: StrictStr = RECONCILIATION_ALGORITHM_VERSION
    provider_count: StrictInt = Field(ge=1)
    providers_present: tuple[StrictStr, ...]
    member_identities: tuple[StrictStr, ...]
    magnitude_types_present: tuple[StrictStr, ...]
    max_time_diff_s: ScientificNumber = 0.0
    max_distance_km: ScientificNumber = 0.0
    max_mag_diff: ScientificNumber | None = None
    depth_range_km: ScientificNumber | None = None
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]
    as_of_eligible: Literal[False] = False
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False


class ReconciliationRunSummary(Contract):
    run_id: UUID
    algorithm_version: StrictStr = RECONCILIATION_ALGORITHM_VERSION
    source_preference_version: StrictStr = SOURCE_PREFERENCE_VERSION
    thresholds: ReconciliationThresholds
    snapshot_label: StrictStr
    input_record_count: StrictInt
    candidate_pair_count: StrictInt
    confirmed_match_pairs: StrictInt
    probable_match_pairs: StrictInt
    ambiguous_pair_count: StrictInt
    distinct_pair_count: StrictInt
    same_provider_revision_pairs: StrictInt
    canonical_event_count: StrictInt
    multi_source_canonical_count: StrictInt
    single_source_canonical_count: StrictInt
    matched_provider_records: StrictInt
    unmatched_provider_records: StrictInt
    input_checksum: StrictStr
    output_checksum: StrictStr
    created_at: UtcTime


class ReconciliationResult(Contract):
    summary: ReconciliationRunSummary
    canonical_events: tuple[CanonicalEventRecord, ...]
    evidence: tuple[MatchEvidenceRecord, ...]
    ambiguous_queue: tuple[AmbiguousReviewItem, ...]


def _preference_rank(rec: EarthquakeProviderRecord) -> tuple[int, int, int, int, str]:
    status_score = {
        ReviewStatus.FINAL: 5,
        ReviewStatus.REVIEWED: 4,
        ReviewStatus.PRELIMINARY: 3,
        ReviewStatus.AUTOMATIC: 2,
        ReviewStatus.UNKNOWN: 1,
        ReviewStatus.DELETED: 0,
    }.get(rec.review_status, 1)
    agency_score = {"isc": 3, "usgs": 2, "emsc": 1, "afad": 0}.get(rec.provider, 0)
    unc_count = sum(
        1
        for val in (
            rec.horizontal_uncertainty_km,
            rec.vertical_uncertainty_km,
            rec.magnitude_uncertainty,
            rec.origin_time_uncertainty_s,
        )
        if val is not None
    )
    mag_fam = _mag_scale_family(rec.magnitude_type)
    mag_score = {"MW": 3, "MS": 2, "MB": 2, "ML": 1, "MD": 1}.get(mag_fam, 0)
    return (status_score, agency_score, unc_count, mag_score, _record_identity(rec))


def _evaluate_pair(
    rec_a: EarthquakeProviderRecord,
    rec_b: EarthquakeProviderRecord,
    thresholds: ReconciliationThresholds,
) -> MatchEvidenceRecord:
    a, b = _ordered_pair(rec_a, rec_b)
    dt_s = round(abs((a.origin_time - b.origin_time).total_seconds()), 4)
    dist_km = round(
        geodesic_distance_km(a.longitude, a.latitude, b.longitude, b.latitude), 4
    )
    mag_diff, mag_compat = _magnitude_compatibility(a, b)
    depth_diff = (
        round(abs(a.depth_km - b.depth_km), 4)
        if a.depth_km is not None and b.depth_km is not None
        else None
    )

    missing: list[str] = []
    if mag_compat == "MISSING_MAGNITUDE":
        missing.append("MAGNITUDE")
    if depth_diff is None:
        missing.append("DEPTH")
    if a.horizontal_uncertainty_km is None or b.horizontal_uncertainty_km is None:
        missing.append("HORIZONTAL_UNCERTAINTY")
    if a.origin_time_uncertainty_s is None or b.origin_time_uncertainty_s is None:
        missing.append("ORIGIN_TIME_UNCERTAINTY")

    # Non-probabilistic compatibility score in [0, 1] (higher = closer in time & space).
    time_term = max(0.0, 1.0 - (dt_s / float(thresholds.candidate_max_time_s)))
    dist_term = max(0.0, 1.0 - (dist_km / float(thresholds.candidate_max_distance_km)))
    mag_term = (
        max(0.0, 1.0 - (mag_diff / float(thresholds.candidate_max_mag_diff)))
        if mag_diff is not None
        else 0.5
    )
    compat_score = round(0.45 * time_term + 0.45 * dist_term + 0.10 * mag_term, 4)

    pair_id = uuid5(
        NAMESPACE_URL,
        f"afet360:eq2:pair:{thresholds.version}:{_record_identity(a)}:{_record_identity(b)}",
    )

    if a.provider == b.provider:
        if a.provider_event_id == b.provider_event_id:
            decision = MatchDecision.SAME_PROVIDER_REVISION
            reason = "Identical provider and provider_event_id"
        else:
            decision = MatchDecision.DISTINCT_EVENT
            reason = "Same provider with distinct provider_event_id (doublet guard)"
    elif mag_diff is not None and mag_diff > float(thresholds.candidate_max_mag_diff):
        decision = MatchDecision.DISTINCT_EVENT
        reason = "Magnitude difference exceeds candidate threshold"
    elif dist_km > float(thresholds.candidate_max_distance_km):
        decision = MatchDecision.DISTINCT_EVENT
        reason = "Geodesic distance exceeds candidate threshold"
    else:
        # Cross-provider candidate within time/distance/mag candidate window.
        if mag_compat == "MISSING_MAGNITUDE":
            if dt_s <= float(
                thresholds.missing_mag_confirmed_time_s
            ) and dist_km <= float(thresholds.missing_mag_confirmed_distance_km):
                decision = MatchDecision.CONFIRMED_MATCH
                reason = (
                    "Tight origin time and geodesic match despite missing magnitude"
                )
            else:
                decision = MatchDecision.INSUFFICIENT_EVIDENCE
                reason = "Missing magnitude prevents confirmation outside tight window"
        elif (
            dt_s <= float(thresholds.confirmed_max_time_s)
            and dist_km <= float(thresholds.confirmed_max_distance_km)
            and mag_diff is not None
            and mag_diff <= float(thresholds.confirmed_max_mag_diff)
        ):
            decision = MatchDecision.CONFIRMED_MATCH
            reason = (
                "Within confirmed time, geodesic distance, and magnitude thresholds"
                if mag_compat == "SAME_SCALE"
                else "Within confirmed thresholds across distinct magnitude scales"
            )
        elif (
            dt_s <= float(thresholds.probable_max_time_s)
            and dist_km <= float(thresholds.probable_max_distance_km)
            and mag_diff is not None
            and mag_diff <= float(thresholds.probable_max_mag_diff)
        ):
            decision = MatchDecision.PROBABLE_MATCH
            reason = "Within probable window; fail-closed (not auto-merged)"
        else:
            decision = MatchDecision.AMBIGUOUS_REVIEW_REQUIRED
            reason = "Near boundary of candidate window; requires manual review"

    return MatchEvidenceRecord(
        pair_id=pair_id,
        record_a_provider=a.provider,
        record_a_event_id=a.provider_event_id,
        record_a_checksum=a.content_checksum,
        record_b_provider=b.provider,
        record_b_event_id=b.provider_event_id,
        record_b_checksum=b.content_checksum,
        time_diff_s=dt_s,
        geodesic_distance_km=dist_km,
        magnitude_diff=mag_diff,
        magnitude_compatibility=mag_compat,
        depth_diff_km=depth_diff,
        missing_evidence=tuple(missing),
        compatibility_score=compat_score,
        decision=decision,
        reason=reason,
    )


def reconcile_catalog(
    records: tuple[EarthquakeProviderRecord, ...] | list[EarthquakeProviderRecord],
    *,
    snapshot_label: str = "eq2-snapshot",
    thresholds: ReconciliationThresholds = DEFAULT_THRESHOLDS,
    created_at: datetime | None = None,
) -> ReconciliationResult:
    """Run deterministic, fail-closed multi-source earthquake reconciliation."""
    now_utc = created_at or datetime.now(UTC)

    # 1. Deduplicate revisions per (provider, provider_event_id), keeping latest revision
    #    while recording SAME_PROVIDER_REVISION evidence for multiple revisions.
    by_identity: dict[str, list[EarthquakeProviderRecord]] = defaultdict(list)
    for rec in records:
        by_identity[_record_identity(rec)].append(rec)

    latest_records: list[EarthquakeProviderRecord] = []
    evidence_by_pair: dict[tuple[str, str], MatchEvidenceRecord] = {}
    same_provider_revisions = 0

    for ident in sorted(by_identity):
        group = sorted(
            by_identity[ident],
            key=lambda r: (
                r.updated_at or r.origin_time,
                r.retrieved_at,
                r.content_checksum,
            ),
        )
        latest_records.append(group[-1])
        if len(group) > 1:
            for prev in group[:-1]:
                ev = _evaluate_pair(prev, group[-1], thresholds)
                evidence_by_pair[
                    (ident, f"{ident}#rev:{prev.content_checksum[:8]}")
                ] = ev
                same_provider_revisions += 1

    # 2. Sweep-line candidate generation sorted by origin_time (avoids O(N^2)).
    ordered = sorted(latest_records, key=lambda r: (r.origin_time, _record_identity(r)))
    record_map = {_record_identity(r): r for r in ordered}
    max_dt = float(thresholds.candidate_max_time_s)

    cross_candidates: list[MatchEvidenceRecord] = []
    for idx, rec_i in enumerate(ordered):
        for jdx in range(idx + 1, len(ordered)):
            rec_j = ordered[jdx]
            if (rec_j.origin_time - rec_i.origin_time).total_seconds() > max_dt:
                break
            # Quick latitude pre-filter (~111 km/deg -> 60 km < 0.7 deg).
            if abs(rec_i.latitude - rec_j.latitude) > 1.0:
                continue
            ev = _evaluate_pair(rec_i, rec_j, thresholds)
            if ev.geodesic_distance_km > float(thresholds.candidate_max_distance_km):
                continue
            key = (
                f"{ev.record_a_provider}:{ev.record_a_event_id}",
                f"{ev.record_b_provider}:{ev.record_b_event_id}",
            )
            evidence_by_pair[key] = ev
            if rec_i.provider != rec_j.provider:
                cross_candidates.append(ev)

    # 3. Doublet / competing-candidate protection:
    #    If any record has >= 2 CONFIRMED/PROBABLE candidates from the SAME other provider,
    #    downgrade all those competing pairs to AMBIGUOUS_REVIEW_REQUIRED.
    active_by_node_provider: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(
        list
    )
    for ev in cross_candidates:
        if ev.decision in {MatchDecision.CONFIRMED_MATCH, MatchDecision.PROBABLE_MATCH}:
            id_a = f"{ev.record_a_provider}:{ev.record_a_event_id}"
            id_b = f"{ev.record_b_provider}:{ev.record_b_event_id}"
            pair_key = (id_a, id_b)
            active_by_node_provider[(id_a, ev.record_b_provider)].append(pair_key)
            active_by_node_provider[(id_b, ev.record_a_provider)].append(pair_key)

    competing_pairs: set[tuple[str, str]] = set()
    for pair_list in active_by_node_provider.values():
        if len(pair_list) > 1:
            competing_pairs.update(pair_list)

    for pair_key in competing_pairs:
        old = evidence_by_pair[pair_key]
        evidence_by_pair[pair_key] = old.model_copy(
            update={
                "decision": MatchDecision.AMBIGUOUS_REVIEW_REQUIRED,
                "reason": "Competing candidate from same provider in temporal/spatial window (doublet guard)",
            }
        )

    # 4. Clique-consistent 1-to-1 greedy grouping (blocks transitive A~B, B~C, A!~C chaining).
    confirmed_edges = [
        (pair_key, ev)
        for pair_key, ev in evidence_by_pair.items()
        if ev.decision == MatchDecision.CONFIRMED_MATCH
    ]
    confirmed_edges.sort(
        key=lambda item: (
            -item[1].compatibility_score,
            item[1].time_diff_s,
            item[1].geodesic_distance_km,
            item[0],
        )
    )

    group_of: dict[str, set[str]] = {ident: {ident} for ident in record_map}
    transitive_conflicts: set[tuple[str, str]] = set()

    for pair_key, _ev in confirmed_edges:
        id_a, id_b = pair_key
        grp_a = group_of[id_a]
        grp_b = group_of[id_b]
        if grp_a is grp_b:
            continue
        # Ensure no duplicate provider inside merged group AND every cross-pair is confirmed.
        providers_a = {record_map[m].provider for m in grp_a}
        providers_b = {record_map[m].provider for m in grp_b}
        if providers_a & providers_b:
            transitive_conflicts.add(pair_key)
            continue
        clique_ok = True
        for ma in grp_a:
            for mb in grp_b:
                pk = (ma, mb) if ma <= mb else (mb, ma)
                pair_ev = evidence_by_pair.get(pk)
                if pair_ev is None or pair_ev.decision != MatchDecision.CONFIRMED_MATCH:
                    clique_ok = False
                    break
            if not clique_ok:
                break
        if not clique_ok:
            transitive_conflicts.add(pair_key)
            continue
        merged = grp_a | grp_b
        for m in merged:
            group_of[m] = merged

    for pair_key in transitive_conflicts:
        old = evidence_by_pair[pair_key]
        evidence_by_pair[pair_key] = old.model_copy(
            update={
                "decision": MatchDecision.AMBIGUOUS_REVIEW_REQUIRED,
                "reason": "Transitive consistency violation (clique check failed; merge blocked)",
            }
        )

    # 5. Build CanonicalEventRecords from unique consistent groups.
    seen_groups: set[tuple[str, ...]] = set()
    canonical_events: list[CanonicalEventRecord] = []

    for ident in sorted(record_map):
        members_sorted = tuple(sorted(group_of[ident]))
        if members_sorted in seen_groups:
            continue
        seen_groups.add(members_sorted)
        member_recs = [record_map[m] for m in members_sorted]
        preferred = max(member_recs, key=_preference_rank)

        times = [r.origin_time for r in member_recs]
        max_dt_s = round(max((t - min(times)).total_seconds() for t in times), 4)
        max_dist = 0.0
        for i_idx, ra in enumerate(member_recs):
            for rb in member_recs[i_idx + 1 :]:
                d = geodesic_distance_km(
                    ra.longitude, ra.latitude, rb.longitude, rb.latitude
                )
                if d > max_dist:
                    max_dist = d
        mags = [r.magnitude for r in member_recs if r.magnitude is not None]
        max_mag_d = round(max(mags) - min(mags), 4) if len(mags) >= 2 else None
        depths = [r.depth_km for r in member_recs if r.depth_km is not None]
        depth_rng = round(max(depths) - min(depths), 4) if len(depths) >= 2 else None
        mag_types = tuple(
            sorted({r.magnitude_type for r in member_recs if r.magnitude_type})
        )
        providers_present = tuple(sorted({r.provider for r in member_recs}))

        canonical_id = uuid5(
            NAMESPACE_URL,
            f"afet360:eq2:canonical:{thresholds.version}:{'|'.join(members_sorted)}",
        )
        rev_checksum = sha256(
            "|".join(
                f"{m}:{record_map[m].content_checksum}" for m in members_sorted
            ).encode("utf-8")
        ).hexdigest()

        canonical_events.append(
            CanonicalEventRecord(
                canonical_event_id=canonical_id,
                canonical_revision_checksum=rev_checksum,
                preferred_provider=preferred.provider,
                preferred_provider_event_id=preferred.provider_event_id,
                preferred_record_checksum=preferred.content_checksum,
                origin_time=preferred.origin_time,
                latitude=preferred.latitude,
                longitude=preferred.longitude,
                depth_km=preferred.depth_km,
                depth_fixed=preferred.depth_fixed,
                magnitude=preferred.magnitude,
                magnitude_type=preferred.magnitude_type,
                review_status=preferred.review_status,
                provider_count=len(member_recs),
                providers_present=providers_present,
                member_identities=members_sorted,
                magnitude_types_present=mag_types,
                max_time_diff_s=max_dt_s,
                max_distance_km=round(max_dist, 4),
                max_mag_diff=max_mag_d,
                depth_range_km=depth_rng,
                reconciliation_status=(
                    "CONFIRMED_MULTI_SOURCE"
                    if len(member_recs) > 1
                    else "SINGLE_SOURCE"
                ),
            )
        )

    canonical_events.sort(key=lambda c: (c.origin_time, str(c.canonical_event_id)))

    # 6. Build Ambiguous Review Queue.
    all_evidence = tuple(
        sorted(
            evidence_by_pair.values(),
            key=lambda e: (str(e.pair_id), e.record_a_event_id, e.record_b_event_id),
        )
    )
    ambiguous_queue = tuple(
        AmbiguousReviewItem(
            review_id=uuid5(NAMESPACE_URL, f"afet360:eq2:review:{ev.pair_id}"),
            pair_id=ev.pair_id,
            record_a_provider=ev.record_a_provider,
            record_a_event_id=ev.record_a_event_id,
            record_b_provider=ev.record_b_provider,
            record_b_event_id=ev.record_b_event_id,
            time_diff_s=ev.time_diff_s,
            geodesic_distance_km=ev.geodesic_distance_km,
            magnitude_compatibility=ev.magnitude_compatibility,
            missing_evidence=ev.missing_evidence,
            conflict_reason=ev.reason,
        )
        for ev in all_evidence
        if ev.decision == MatchDecision.AMBIGUOUS_REVIEW_REQUIRED
    )

    input_checksum = sha256(
        "\n".join(
            sorted(f"{_record_identity(r)}:{r.content_checksum}" for r in records)
        ).encode("utf-8")
    ).hexdigest()
    output_checksum = sha256(
        json.dumps(
            [c.canonical_revision_checksum for c in canonical_events],
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    multi_count = sum(1 for c in canonical_events if c.provider_count > 1)
    matched_recs = sum(
        c.provider_count for c in canonical_events if c.provider_count > 1
    )
    unmatched_recs = sum(1 for c in canonical_events if c.provider_count == 1)

    run_id = uuid5(
        NAMESPACE_URL,
        f"afet360:eq2:run:{thresholds.version}:{snapshot_label}:{input_checksum}",
    )
    summary = ReconciliationRunSummary(
        run_id=run_id,
        thresholds=thresholds,
        snapshot_label=snapshot_label,
        input_record_count=len(records),
        candidate_pair_count=len(all_evidence),
        confirmed_match_pairs=sum(
            1 for e in all_evidence if e.decision == MatchDecision.CONFIRMED_MATCH
        ),
        probable_match_pairs=sum(
            1 for e in all_evidence if e.decision == MatchDecision.PROBABLE_MATCH
        ),
        ambiguous_pair_count=len(ambiguous_queue),
        distinct_pair_count=sum(
            1 for e in all_evidence if e.decision == MatchDecision.DISTINCT_EVENT
        ),
        same_provider_revision_pairs=same_provider_revisions,
        canonical_event_count=len(canonical_events),
        multi_source_canonical_count=multi_count,
        single_source_canonical_count=len(canonical_events) - multi_count,
        matched_provider_records=matched_recs,
        unmatched_provider_records=unmatched_recs,
        input_checksum=input_checksum,
        output_checksum=output_checksum,
        created_at=now_utc,
    )

    return ReconciliationResult(
        summary=summary,
        canonical_events=tuple(canonical_events),
        evidence=all_evidence,
        ambiguous_queue=ambiguous_queue,
    )
