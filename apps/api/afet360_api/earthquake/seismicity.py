"""EQ-4 Catalogue Completeness, Gutenberg-Richter MLE, and Seismicity Analytics engine."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import random
import statistics
import time
from typing import Any, Literal
from uuid import UUID, uuid5

from pydantic import Field, StrictBool, StrictInt, StrictStr

from afet360_api.earthquake.contracts import AOI_BY_KEY
from afet360_api.science.common import Contract, ScientificNumber, UtcTime

_EQ4_NAMESPACE = UUID("36000000-0000-4000-8000-0000000000e4")

EQ4_COMPLETENESS_VERSION = "eq4.completeness.v1"
EQ4_GR_VERSION = "eq4.gutenberg_richter.aki_utsu.v1"
EQ4_SEISMICITY_VERSION = "eq4.seismicity_analytics.v1"
EQ4_SPATIAL_GRID_VERSION = "eq4.spatial_grid.wgs84_deg.v1"

MIN_SAMPLE_COMPLETENESS = 50
MIN_SAMPLE_GR = 50
MIN_SAMPLE_SPATIAL_CELL = 50
DEFAULT_BOOTSTRAP_SEED = 20261127
DEFAULT_BOOTSTRAP_REPLICATES = 300
LOG10_E = math.log10(math.e)
LN_10 = math.log(10.0)


# ---------------------------------------------------------------------------
# Magnitude Scale Semantic Family Mapping (NO unjustified numerical conversion)
# ---------------------------------------------------------------------------


def normalize_magnitude_family(raw_mag_type: str | None) -> str:
    """Group strictly equivalent scale notations without applying empirical conversion formulas."""
    if not raw_mag_type or not raw_mag_type.strip():
        return "UNKNOWN"
    norm = raw_mag_type.strip().lower()
    if norm in {"mw", "mww", "mwc", "mwb", "mwr", "mwp", "mwpd", "mwi"}:
        return "MW_FAMILY"
    if norm in {"ml", "mlv", "mlr", "ml_h", "mlg"}:
        return "ML_FAMILY"
    if norm in {"mb", "mb1", "mb1mx", "mblg", "mb_lg"}:
        return "MB_FAMILY"
    if norm in {"ms", "ms_20", "ms20", "ms_bb", "ms1", "ms1mx"}:
        return "MS_FAMILY"
    if norm in {"md", "mc", "mdg"}:
        return "MD_FAMILY"
    if norm in {"m", "ma", "me", "mh", "mn"}:
        return f"OTHER_{norm.upper()}"
    return f"OTHER_{norm.upper()}"


def infer_rounding_increment(magnitudes: list[float]) -> float:
    """Infer reporting magnitude increment from observed decimal differences (never blindly 0.1)."""
    if len(magnitudes) < 5:
        return 0.1
    uniq = sorted({round(m, 4) for m in magnitudes})
    diffs = [round(uniq[i + 1] - uniq[i], 4) for i in range(len(uniq) - 1) if uniq[i + 1] > uniq[i]]
    if not diffs:
        return 0.1
    # Check most common small positive step
    small_diffs = [d for d in diffs if 0.005 <= d <= 0.5]
    if not small_diffs:
        return 0.1
    min_step = min(small_diffs)
    if min_step >= 0.18:
        return 0.2
    if min_step >= 0.08:
        return 0.1
    if min_step >= 0.04:
        return 0.05
    return 0.01


# ---------------------------------------------------------------------------
# EQ-4 Domain Contracts
# ---------------------------------------------------------------------------


class AnalysisEvent(Contract):
    """Lightweight immutable event view for statistical seismology cohorts."""

    event_id: StrictStr
    provider: StrictStr
    origin_time: UtcTime
    latitude: ScientificNumber
    longitude: ScientificNumber
    depth_km: ScientificNumber | None = None
    depth_fixed: StrictBool | None = None
    magnitude: ScientificNumber | None = None
    magnitude_type: StrictStr | None = None
    is_ambiguous_member: StrictBool = False


class MagnitudeTypeInventoryItem(Contract):
    raw_magnitude_type: StrictStr
    semantic_family: StrictStr
    record_count: StrictInt = Field(ge=0)
    providers_present: tuple[StrictStr, ...]
    min_magnitude: ScientificNumber | None = None
    max_magnitude: ScientificNumber | None = None
    inferred_rounding_increment: ScientificNumber | None = None
    sample_sufficiency: Literal["SUFFICIENT", "INSUFFICIENT_SAMPLE"]


class EarthquakeAnalysisCohort(Contract):
    cohort_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    start_time: UtcTime
    end_time: UtcTime
    observation_years: ScientificNumber = Field(gt=0.0)
    provider_selection: tuple[StrictStr, ...]
    magnitude_type_group: StrictStr
    acquisition_magnitude_floor: ScientificNumber
    depth_policy: Literal["ALL_EVENTS", "MEASURED_DEPTH_ONLY"] = "ALL_EVENTS"
    reconciliation_policy: Literal["CANONICAL_ONLY", "PROVIDER_LEVEL", "EXCLUDE_AMBIGUOUS_MEMBERS"] = (
        "CANONICAL_ONLY"
    )
    exclusion_policy: StrictStr
    total_records: StrictInt = Field(ge=0)
    eligible_records: StrictInt = Field(ge=0)
    excluded_records: StrictInt = Field(ge=0)
    input_checksum: StrictStr


class MagnitudeFrequencyBin(Contract):
    bin_center: ScientificNumber
    bin_lower: ScientificNumber
    bin_upper: ScientificNumber
    incremental_count: StrictInt = Field(ge=0)
    cumulative_count: StrictInt = Field(ge=0)


class MagnitudeFrequencyDistribution(Contract):
    snapshot_label: StrictStr
    magnitude_type_group: StrictStr
    acquisition_floor: ScientificNumber
    bin_width: ScientificNumber = Field(gt=0.0)
    inferred_rounding_increment: ScientificNumber = Field(gt=0.0)
    sample_count: StrictInt = Field(ge=0)
    observation_years: ScientificNumber = Field(gt=0.0)
    bins: tuple[MagnitudeFrequencyBin, ...]


class CompletenessEstimate(Contract):
    method: Literal["MAXC", "GFT_90", "GFT_95", "MBS"]
    algorithm_version: StrictStr = EQ4_COMPLETENESS_VERSION
    parameters: dict[str, Any]
    candidate_thresholds: tuple[ScientificNumber, ...]
    acquisition_magnitude_floor: ScientificNumber
    estimated_mc: ScientificNumber | None = None
    effective_analysis_threshold: ScientificNumber | None = None
    censoring_status: Literal[
        "UNCENSORED", "LEFT_CENSORED", "LOWER_BOUND_LIMITED", "INSUFFICIENT_SAMPLE"
    ]
    method_validity: Literal[
        "VALID", "CENSORED_BOUND_ONLY", "NO_CONVERGENCE", "INSUFFICIENT_SAMPLE"
    ]
    sample_count_above_mc: StrictInt = Field(ge=0)
    uncertainty_mc: ScientificNumber | None = None
    selection_reason: StrictStr
    failure_reason: StrictStr | None = None


class AnalysisUncertainty(Contract):
    analytic_se: ScientificNumber | None = None
    bootstrap_seed: StrictInt
    bootstrap_replicates: StrictInt = Field(ge=0)
    valid_replicates: StrictInt = Field(ge=0)
    failed_replicates: StrictInt = Field(ge=0)
    ci95_lower: ScientificNumber | None = None
    ci95_upper: ScientificNumber | None = None
    sampling_unit: Literal["EVENT_IID", "TEMPORAL_BLOCK"] = "EVENT_IID"
    iid_assumption_note: StrictStr = (
        "Nonparametric event bootstrap assumes independent events; aftershock clustering can widen true uncertainty."
    )
    block_bootstrap_ci95_lower: ScientificNumber | None = None
    block_bootstrap_ci95_upper: ScientificNumber | None = None
    mc_sensitivity_b_min: ScientificNumber | None = None
    mc_sensitivity_b_max: ScientificNumber | None = None
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    input_checksum: StrictStr


class GutenbergRichterEstimate(Contract):
    algorithm_version: StrictStr = EQ4_GR_VERSION
    magnitude_type_group: StrictStr
    bin_width: ScientificNumber = Field(gt=0.0)
    acquisition_magnitude_floor: ScientificNumber
    mc_used: ScientificNumber | None = None
    censoring_status: Literal[
        "UNCENSORED", "LEFT_CENSORED", "LOWER_BOUND_LIMITED", "INSUFFICIENT_SAMPLE"
    ]
    sample_count: StrictInt = Field(ge=0)
    observation_years: ScientificNumber = Field(gt=0.0)
    reference_magnitude: ScientificNumber | None = None
    b_value: ScientificNumber | None = None
    b_value_tinti_mulargia: ScientificNumber | None = None
    a_value_cumulative: ScientificNumber | None = None
    a_value_annualized: ScientificNumber | None = None
    annual_rate_above_mc: ScientificNumber | None = None
    uncertainty: AnalysisUncertainty | None = None
    scientific_status: Literal[
        "VALID",
        "CENSORED_THRESHOLD_ONLY",
        "INSUFFICIENT_SAMPLE",
        "DEGENERATE_VARIANCE",
        "INVALID_PERIOD",
    ]
    is_conditional_censored_estimate: StrictBool = False
    failure_reason: StrictStr | None = None
    disclaimer: StrictStr = (
        "Gutenberg-Richter b-value is a statistical catalogue descriptor; b-value changes are NOT proof of an impending earthquake."
    )
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


class SeismicityRatePoint(Contract):
    period_label: StrictStr
    period_start: UtcTime
    period_end: UtcTime
    duration_years: ScientificNumber = Field(gt=0.0)
    is_partial_period: StrictBool = False
    event_count: StrictInt = Field(ge=0)
    cumulative_count: StrictInt = Field(ge=0)
    events_per_year: ScientificNumber = Field(ge=0.0)


class SeismicityRateSeries(Contract):
    snapshot_label: StrictStr
    aoi_code: StrictStr
    magnitude_threshold: ScientificNumber
    magnitude_type_group: StrictStr
    annual_series: tuple[SeismicityRatePoint, ...]
    monthly_count_total_months: StrictInt = Field(ge=0)
    aftershock_cluster_note: StrictStr = (
        "Rates include clustered aftershock sequences (no declustering applied in EQ-4; deferred to EQ-5/EQ-6)."
    )
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


class DepthDistribution(Contract):
    total_events: StrictInt = Field(ge=0)
    measured_depth_count: StrictInt = Field(ge=0)
    null_depth_count: StrictInt = Field(ge=0)
    fixed_depth_count: StrictInt = Field(ge=0)
    unknown_fixed_status_count: StrictInt = Field(ge=0)
    negative_depth_count: StrictInt = Field(ge=0)
    measured_median_km: ScientificNumber | None = None
    measured_mean_km: ScientificNumber | None = None
    measured_p10_km: ScientificNumber | None = None
    measured_p25_km: ScientificNumber | None = None
    measured_p75_km: ScientificNumber | None = None
    measured_p90_km: ScientificNumber | None = None
    histogram_bins: tuple[dict[str, Any], ...] = ()
    provider_semantics_note: StrictStr = (
        "Fixed depths (depth_fixed=true) and null depths are excluded from measured-depth statistics; negative depths are preserved as reported without clipping to zero."
    )


class InterEventTimeDistribution(Contract):
    magnitude_threshold: ScientificNumber
    event_count: StrictInt = Field(ge=0)
    interval_count: StrictInt = Field(ge=0)
    zero_or_subsecond_intervals: StrictInt = Field(ge=0)
    min_seconds: ScientificNumber | None = None
    median_seconds: ScientificNumber | None = None
    mean_seconds: ScientificNumber | None = None
    p90_seconds: ScientificNumber | None = None
    max_seconds: ScientificNumber | None = None
    disclaimer: StrictStr = (
        "Historical inter-event time distribution only; NOT an earthquake countdown or next-event time forecast."
    )


class SpatialCompletenessCell(Contract):
    cell_id: StrictStr
    grid_version: StrictStr = EQ4_SPATIAL_GRID_VERSION
    aoi_code: StrictStr
    west: ScientificNumber
    south: ScientificNumber
    east: ScientificNumber
    north: ScientificNumber
    sample_count: StrictInt = Field(ge=0)
    analysis_method: StrictStr
    mc_estimate: ScientificNumber | None = None
    mc_status: Literal["VALID", "CENSORED_BOUND_ONLY", "NO_CONVERGENCE", "INSUFFICIENT_SAMPLE"]
    censoring_status: Literal[
        "UNCENSORED", "LEFT_CENSORED", "LOWER_BOUND_LIMITED", "INSUFFICIENT_SAMPLE"
    ]
    b_value: ScientificNumber | None = None
    b_ci95_lower: ScientificNumber | None = None
    b_ci95_upper: ScientificNumber | None = None
    b_status: Literal[
        "VALID",
        "CENSORED_THRESHOLD_ONLY",
        "INSUFFICIENT_SAMPLE",
        "DEGENERATE_VARIANCE",
        "INVALID_PERIOD",
    ]
    boundary_effect: Literal["INTERIOR", "AOI_EDGE"]
    land_offshore_class: Literal["UNCLASSIFIED_NO_VERIFIED_COASTLINE"] = (
        "UNCLASSIFIED_NO_VERIFIED_COASTLINE"
    )
    provenance_ref: StrictStr


class CatalogueCompletenessRun(Contract):
    run_id: UUID
    cohort: EarthquakeAnalysisCohort
    mfd: MagnitudeFrequencyDistribution
    maxc: CompletenessEstimate
    gft90: CompletenessEstimate
    gft95: CompletenessEstimate
    mbs: CompletenessEstimate
    gr_estimate: GutenbergRichterEstimate
    depth_distribution: DepthDistribution
    seismicity_rate: SeismicityRateSeries
    inter_event_time: InterEventTimeDistribution
    input_checksum: StrictStr
    output_checksum: StrictStr
    created_at: UtcTime
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


class SeismicityAnalysisReadiness(Contract):
    module: Literal["earthquake_seismicity_analytics"] = "earthquake_seismicity_analytics"
    phase: Literal["EQ-4"] = "EQ-4"
    automatic_collection_enabled: Literal[False] = False
    completeness_version: StrictStr = EQ4_COMPLETENESS_VERSION
    gr_version: StrictStr = EQ4_GR_VERSION
    spatial_grid_version: StrictStr = EQ4_SPATIAL_GRID_VERSION
    blocked_sources: tuple[StrictStr, ...] = (
        "afad:BLOCKED_RIGHTS_UNKNOWN",
        "koeri:BLOCKED_NO_HTTPS",
        "mta:BLOCKED_REDISTRIBUTION_RESTRICTED",
        "efehr:BLOCKED_TLS_CHAIN",
    )
    disclaimers: tuple[StrictStr, ...] = (
        "No deterministic earthquake prediction or risk score is produced.",
        "Acquisition magnitude floor is NOT natural catalogue completeness Mc.",
        "Magnitude scales are never merged without explicit homogeneity checks.",
    )
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


def get_seismicity_readiness() -> SeismicityAnalysisReadiness:
    return SeismicityAnalysisReadiness()


# ---------------------------------------------------------------------------
# Magnitude Type Inventory & Analysis Cohort Builder
# ---------------------------------------------------------------------------


def build_magnitude_type_inventory(
    events: list[AnalysisEvent],
    *,
    min_sample: int = MIN_SAMPLE_COMPLETENESS,
) -> tuple[list[MagnitudeTypeInventoryItem], int]:
    """Inventory all raw magnitude_type values without merging heterogeneous scales."""
    grouped: dict[str, list[AnalysisEvent]] = defaultdict(list)
    missing_mag_count = 0
    for ev in events:
        if ev.magnitude is None:
            missing_mag_count += 1
            continue
        raw_t = (ev.magnitude_type or "UNKNOWN").strip() or "UNKNOWN"
        grouped[raw_t].append(ev)

    items: list[MagnitudeTypeInventoryItem] = []
    for raw_t, evs in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        mags = [float(e.magnitude) for e in evs if e.magnitude is not None]
        providers = tuple(sorted({e.provider for e in evs}))
        items.append(
            MagnitudeTypeInventoryItem(
                raw_magnitude_type=raw_t,
                semantic_family=normalize_magnitude_family(raw_t),
                record_count=len(mags),
                providers_present=providers,
                min_magnitude=round(min(mags), 3) if mags else None,
                max_magnitude=round(max(mags), 3) if mags else None,
                inferred_rounding_increment=infer_rounding_increment(mags) if mags else None,
                sample_sufficiency="SUFFICIENT" if len(mags) >= min_sample else "INSUFFICIENT_SAMPLE",
            )
        )
    return items, missing_mag_count


def _checksum_events(events: list[AnalysisEvent]) -> str:
    h = hashlib.sha256()
    for ev in sorted(events, key=lambda e: (e.origin_time, e.event_id)):
        h.update(
            f"{ev.event_id}|{ev.provider}|{ev.origin_time.isoformat()}|{ev.latitude:.5f}|"
            f"{ev.longitude:.5f}|{ev.depth_km}|{ev.magnitude}|{ev.magnitude_type}\n".encode("utf-8")
        )
    return h.hexdigest()


def build_analysis_cohort(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    start_time: datetime,
    end_time: datetime,
    acquisition_magnitude_floor: float,
    magnitude_type_group: str,
    reconciliation_policy: Literal[
        "CANONICAL_ONLY", "PROVIDER_LEVEL", "EXCLUDE_AMBIGUOUS_MEMBERS"
    ] = "CANONICAL_ONLY",
    depth_policy: Literal["ALL_EVENTS", "MEASURED_DEPTH_ONLY"] = "ALL_EVENTS",
    providers: tuple[str, ...] | None = None,
) -> tuple[EarthquakeAnalysisCohort, list[AnalysisEvent]]:
    """Filter immutable events into a strictly versioned analysis cohort without mutating inputs."""
    if aoi_code not in AOI_BY_KEY:
        raise ValueError(f"Unknown AOI code: {aoi_code!r}")
    if end_time <= start_time:
        raise ValueError("end_time must be strictly greater than start_time")

    bbox = AOI_BY_KEY[aoi_code].bounds_wgs84
    eligible: list[AnalysisEvent] = []
    for ev in events:
        if not (start_time <= ev.origin_time <= end_time):
            continue
        if not (bbox.west <= ev.longitude <= bbox.east and bbox.south <= ev.latitude <= bbox.north):
            continue
        if providers is not None and ev.provider not in providers:
            continue
        if reconciliation_policy == "EXCLUDE_AMBIGUOUS_MEMBERS" and ev.is_ambiguous_member:
            continue
        if depth_policy == "MEASURED_DEPTH_ONLY" and (ev.depth_km is None or ev.depth_fixed is True):
            continue
        if ev.magnitude is None:
            continue
        if magnitude_type_group != "ALL_UNHOMOGENIZED_DIAGNOSTIC":
            fam = normalize_magnitude_family(ev.magnitude_type)
            raw_t = (ev.magnitude_type or "UNKNOWN").strip()
            if magnitude_type_group != fam and magnitude_type_group != raw_t:
                continue
        eligible.append(ev)

    obs_years = round((end_time - start_time).total_seconds() / (365.25 * 86400.0), 6)
    in_chk = _checksum_events(eligible)
    prov_sel = tuple(sorted({e.provider for e in eligible})) if providers is None else tuple(sorted(providers))
    cid = uuid5(
        _EQ4_NAMESPACE,
        f"{snapshot_label}:{aoi_code}:{start_time.isoformat()}:{end_time.isoformat()}:"
        f"{magnitude_type_group}:{reconciliation_policy}:{depth_policy}:{in_chk}",
    )
    cohort = EarthquakeAnalysisCohort(
        cohort_id=cid,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=start_time,
        end_time=end_time,
        observation_years=obs_years,
        provider_selection=prov_sel,
        magnitude_type_group=magnitude_type_group,
        acquisition_magnitude_floor=acquisition_magnitude_floor,
        depth_policy=depth_policy,
        reconciliation_policy=reconciliation_policy,
        exclusion_policy=(
            f"Exclude events outside {aoi_code}, outside [{start_time.isoformat()}, {end_time.isoformat()}], "
            f"missing magnitude, or not matching {magnitude_type_group}."
        ),
        total_records=len(events),
        eligible_records=len(eligible),
        excluded_records=len(events) - len(eligible),
        input_checksum=in_chk,
    )
    return cohort, eligible


# ---------------------------------------------------------------------------
# Magnitude-Frequency Distribution (MFD)
# ---------------------------------------------------------------------------


def compute_mfd(
    magnitudes: list[float],
    *,
    snapshot_label: str,
    magnitude_type_group: str,
    acquisition_floor: float,
    observation_years: float,
    bin_width: float | None = None,
) -> MagnitudeFrequencyDistribution:
    """Compute incremental and cumulative MFD using data-inspected or explicit bin width."""
    inferred = infer_rounding_increment(magnitudes)
    dm = round(bin_width if bin_width is not None else max(0.1, inferred), 4)
    if not magnitudes:
        return MagnitudeFrequencyDistribution(
            snapshot_label=snapshot_label,
            magnitude_type_group=magnitude_type_group,
            acquisition_floor=acquisition_floor,
            bin_width=dm,
            inferred_rounding_increment=inferred,
            sample_count=0,
            observation_years=observation_years,
            bins=(),
        )

    # Anchor grid at min(magnitudes) so half-step grids (e.g. 2.5, 2.7, 2.9 with dM=0.2)
    # align cleanly without banker's-rounding collapse onto 2.4, 2.6, 2.8.
    m_min = round(min(magnitudes), 4)
    m_max = round(max(magnitudes), 4)
    n_bins = max(1, int(math.ceil((m_max - m_min) / dm - 1e-9)) + 1)
    counts = [0] * n_bins
    for m in magnitudes:
        idx = int(round((m - m_min) / dm))
        idx = max(0, min(n_bins - 1, idx))
        counts[idx] += 1

    cum = 0
    cum_counts = [0] * n_bins
    for i in range(n_bins - 1, -1, -1):
        cum += counts[i]
        cum_counts[i] = cum

    bins: list[MagnitudeFrequencyBin] = []
    for i in range(n_bins):
        center = round(m_min + i * dm, 4)
        bins.append(
            MagnitudeFrequencyBin(
                bin_center=center,
                bin_lower=round(center - dm / 2.0, 4),
                bin_upper=round(center + dm / 2.0, 4),
                incremental_count=counts[i],
                cumulative_count=cum_counts[i],
            )
        )
    return MagnitudeFrequencyDistribution(
        snapshot_label=snapshot_label,
        magnitude_type_group=magnitude_type_group,
        acquisition_floor=acquisition_floor,
        bin_width=dm,
        inferred_rounding_increment=inferred,
        sample_count=len(magnitudes),
        observation_years=observation_years,
        bins=tuple(bins),
    )


# ---------------------------------------------------------------------------
# Core Aki-Utsu MLE & Shi-Bolt Analytic Standard Error
# ---------------------------------------------------------------------------


def _aki_utsu_mle(
    mags_above: list[float], mc: float, bin_width: float
) -> tuple[float | None, float | None, str | None]:
    """Compute Aki-Utsu b-value and Shi & Bolt analytic SE with full numerical guards."""
    n = len(mags_above)
    if n < 2:
        return None, None, "insufficient_sample_below_2"
    m_mean = sum(mags_above) / n
    denom = m_mean - (mc - bin_width / 2.0)
    if denom <= 1e-9:
        return None, None, "non_positive_denominator"
    variance = sum((m - m_mean) ** 2 for m in mags_above) / (n - 1)
    if variance <= 1e-12:
        return None, None, "zero_magnitude_variance"
    b_val = LOG10_E / denom
    se_shi_bolt = LN_10 * (b_val**2) * math.sqrt(variance / n)
    return b_val, se_shi_bolt, None


def _tinti_mulargia_discrete_mle(
    mags_above: list[float], mc: float, bin_width: float
) -> tuple[float | None, float | None, str | None]:
    """Exact discrete binned MLE (Tinti & Mulargia, 1987; Marzocchi & Sandri, 2003).

    Eliminates the O((beta * dM)^2 / 12) approximation bias of Aki-Utsu on coarse bins (e.g. dM = 0.2).
    Uses effective first bin center m0 = mc (assuming magnitudes are binned on mc + k * dM).
    """
    n = len(mags_above)
    if n < 2:
        return None, None, "insufficient_sample_below_2"
    if bin_width <= 0.0:
        return None, None, "non_positive_bin_width"
    m_mean = sum(mags_above) / n
    diff = m_mean - mc
    if diff <= 1e-9:
        return None, None, "non_positive_mean_excess"
    variance = sum((m - m_mean) ** 2 for m in mags_above) / (n - 1)
    if variance <= 1e-12:
        return None, None, "zero_magnitude_variance"
    # p_hat = diff / (diff + bin_width), b_hat = -log10(p_hat) / bin_width = ln(1 + dM / diff) / (dM * ln(10))
    b_val = math.log1p(bin_width / diff) / (bin_width * LN_10)
    # Asymptotic SE via delta method on p_hat: Var(b_hat) = (1 / (dM * ln(10)))^2 * (1 - p)^2 / (n * p)
    p_hat = diff / (diff + bin_width)
    se_tm = ((1.0 - p_hat) / (bin_width * LN_10)) / math.sqrt(n * p_hat)
    return b_val, se_tm, None


def _classify_censoring(
    estimated_mc: float | None,
    acquisition_floor: float,
    bin_width: float,
    sample_above: int,
    min_sample: int,
) -> tuple[
    Literal["UNCENSORED", "LEFT_CENSORED", "LOWER_BOUND_LIMITED", "INSUFFICIENT_SAMPLE"],
    Literal["VALID", "CENSORED_BOUND_ONLY", "NO_CONVERGENCE", "INSUFFICIENT_SAMPLE"],
]:
    if estimated_mc is None:
        if sample_above < min_sample:
            return "INSUFFICIENT_SAMPLE", "INSUFFICIENT_SAMPLE"
        return "LOWER_BOUND_LIMITED", "NO_CONVERGENCE"
    if sample_above < min_sample:
        return "INSUFFICIENT_SAMPLE", "INSUFFICIENT_SAMPLE"
    if estimated_mc <= acquisition_floor + bin_width * 0.5 + 1e-9:
        return "LEFT_CENSORED", "CENSORED_BOUND_ONLY"
    if estimated_mc <= acquisition_floor + bin_width * 1.5 + 1e-9:
        return "LOWER_BOUND_LIMITED", "CENSORED_BOUND_ONLY"
    return "UNCENSORED", "VALID"


# ---------------------------------------------------------------------------
# Completeness Estimators: MAXC, GFT (90% / 95%), MBS
# ---------------------------------------------------------------------------


def estimate_mc_maxc(
    mags: list[float],
    *,
    acquisition_floor: float,
    bin_width: float = 0.1,
    min_sample: int = MIN_SAMPLE_COMPLETENESS,
    correction_offset: float = 0.0,
) -> CompletenessEstimate:
    """Maximum Curvature (MAXC) estimator with explicit censoring and low-bias disclosure."""
    if len(mags) < min_sample:
        return CompletenessEstimate(
            method="MAXC",
            parameters={"bin_width": bin_width, "min_sample": min_sample, "correction_offset": correction_offset},
            candidate_thresholds=(),
            acquisition_magnitude_floor=acquisition_floor,
            estimated_mc=None,
            effective_analysis_threshold=None,
            censoring_status="INSUFFICIENT_SAMPLE",
            method_validity="INSUFFICIENT_SAMPLE",
            sample_count_above_mc=len(mags),
            selection_reason="Sample size below minimum completeness threshold.",
            failure_reason=f"sample_count={len(mags)} < min_sample={min_sample}",
        )

    mfd = compute_mfd(
        mags,
        snapshot_label="inline",
        magnitude_type_group="inline",
        acquisition_floor=acquisition_floor,
        observation_years=1.0,
        bin_width=bin_width,
    )
    # Peak of incremental MFD; tie-break toward higher magnitude (conservative)
    peak_bin = max(mfd.bins, key=lambda b: (b.incremental_count, b.bin_center))
    raw_mc = round(peak_bin.bin_center + correction_offset, 4)
    above = [m for m in mags if m >= raw_mc - 1e-9]
    cens, validity = _classify_censoring(raw_mc, acquisition_floor, bin_width, len(above), min_sample)
    eff_thresh = max(raw_mc, acquisition_floor)
    return CompletenessEstimate(
        method="MAXC",
        parameters={"bin_width": bin_width, "min_sample": min_sample, "correction_offset": correction_offset},
        candidate_thresholds=tuple(b.bin_center for b in mfd.bins if b.incremental_count > 0),
        acquisition_magnitude_floor=acquisition_floor,
        estimated_mc=raw_mc,
        effective_analysis_threshold=round(eff_thresh, 4),
        censoring_status=cens,
        method_validity=validity,
        sample_count_above_mc=len(above),
        uncertainty_mc=round(bin_width, 4),
        selection_reason=(
            f"Incremental MFD peak at M={peak_bin.bin_center} (count={peak_bin.incremental_count}); "
            "note MAXC can systematically underestimate Mc by 0.2-0.3 units (Wiemer & Wyss, 2000)."
        ),
        failure_reason=(
            "Estimated Mc lies at/near acquisition floor; left-censored."
            if cens in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
            else None
        ),
    )


def estimate_mc_gft(
    mags: list[float],
    *,
    acquisition_floor: float,
    confidence_level: Literal[90, 95] = 90,
    bin_width: float = 0.1,
    min_sample: int = MIN_SAMPLE_COMPLETENESS,
) -> CompletenessEstimate:
    """Goodness-of-Fit Test (Wiemer & Wyss, 2000) at 90% or 95% threshold."""
    method_name: Literal["GFT_90", "GFT_95"] = "GFT_90" if confidence_level == 90 else "GFT_95"
    max_residual_pct = 100.0 - float(confidence_level)

    if len(mags) < min_sample:
        return CompletenessEstimate(
            method=method_name,
            parameters={"bin_width": bin_width, "confidence_level": confidence_level, "min_sample": min_sample},
            candidate_thresholds=(),
            acquisition_magnitude_floor=acquisition_floor,
            censoring_status="INSUFFICIENT_SAMPLE",
            method_validity="INSUFFICIENT_SAMPLE",
            sample_count_above_mc=len(mags),
            selection_reason="Sample size below minimum completeness threshold.",
            failure_reason=f"sample_count={len(mags)} < min_sample={min_sample}",
        )

    mfd = compute_mfd(
        mags,
        snapshot_label="inline",
        magnitude_type_group="inline",
        acquisition_floor=acquisition_floor,
        observation_years=1.0,
        bin_width=bin_width,
    )
    candidates = [b.bin_center for b in mfd.bins if b.cumulative_count >= min_sample]
    chosen_mc: float | None = None
    chosen_res: float | None = None
    best_res = math.inf

    for cand in candidates:
        above = [m for m in mags if m >= cand - 1e-9]
        b_val, _, err = _aki_utsu_mle(above, cand, bin_width)
        if b_val is None or err is not None:
            continue
        a_val = math.log10(len(above)) + b_val * cand
        obs_bins = [b for b in mfd.bins if b.bin_center >= cand - 1e-9 and b.cumulative_count > 0]
        sum_obs = sum(b.cumulative_count for b in obs_bins)
        if sum_obs <= 0:
            continue
        abs_err = sum(
            abs(b.cumulative_count - (10.0 ** (a_val - b_val * b.bin_center))) for b in obs_bins
        )
        residual_pct = 100.0 * abs_err / sum_obs
        if residual_pct < best_res:
            best_res = residual_pct
        if residual_pct <= max_residual_pct:
            chosen_mc = cand
            chosen_res = round(residual_pct, 3)
            break

    if chosen_mc is None:
        return CompletenessEstimate(
            method=method_name,
            parameters={"bin_width": bin_width, "confidence_level": confidence_level, "min_sample": min_sample},
            candidate_thresholds=tuple(candidates),
            acquisition_magnitude_floor=acquisition_floor,
            estimated_mc=None,
            effective_analysis_threshold=None,
            censoring_status="LOWER_BOUND_LIMITED" if candidates else "INSUFFICIENT_SAMPLE",
            method_validity="NO_CONVERGENCE",
            sample_count_above_mc=0,
            selection_reason=f"No candidate threshold achieved GFT residual <= {max_residual_pct:.1f}%.",
            failure_reason=f"best_residual_pct={round(best_res, 3) if math.isfinite(best_res) else None}",
        )

    above_chosen = [m for m in mags if m >= chosen_mc - 1e-9]
    cens, validity = _classify_censoring(chosen_mc, acquisition_floor, bin_width, len(above_chosen), min_sample)
    return CompletenessEstimate(
        method=method_name,
        parameters={"bin_width": bin_width, "confidence_level": confidence_level, "min_sample": min_sample},
        candidate_thresholds=tuple(candidates),
        acquisition_magnitude_floor=acquisition_floor,
        estimated_mc=chosen_mc,
        effective_analysis_threshold=round(max(chosen_mc, acquisition_floor), 4),
        censoring_status=cens,
        method_validity=validity,
        sample_count_above_mc=len(above_chosen),
        uncertainty_mc=round(bin_width, 4),
        selection_reason=f"Smallest threshold achieving {confidence_level}% GFT (residual={chosen_res}% <= {max_residual_pct:.1f}%).",
        failure_reason=(
            "Estimated Mc lies at/near acquisition floor; left-censored."
            if cens in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
            else None
        ),
    )


def estimate_mc_mbs(
    mags: list[float],
    *,
    acquisition_floor: float,
    bin_width: float = 0.1,
    min_sample: int = MIN_SAMPLE_COMPLETENESS,
    stability_window_bins: int = 5,
) -> CompletenessEstimate:
    """Mc by b-value Stability (Cao & Gao, 2002; Woessner & Wiemer, 2005)."""
    if len(mags) < min_sample:
        return CompletenessEstimate(
            method="MBS",
            parameters={
                "bin_width": bin_width,
                "min_sample": min_sample,
                "stability_window_bins": stability_window_bins,
            },
            candidate_thresholds=(),
            acquisition_magnitude_floor=acquisition_floor,
            censoring_status="INSUFFICIENT_SAMPLE",
            method_validity="INSUFFICIENT_SAMPLE",
            sample_count_above_mc=len(mags),
            selection_reason="Sample size below minimum completeness threshold.",
            failure_reason=f"sample_count={len(mags)} < min_sample={min_sample}",
        )

    mfd = compute_mfd(
        mags,
        snapshot_label="inline",
        magnitude_type_group="inline",
        acquisition_floor=acquisition_floor,
        observation_years=1.0,
        bin_width=bin_width,
    )
    candidates = [b.bin_center for b in mfd.bins if b.cumulative_count >= min_sample]
    estimates: list[tuple[float, float, float]] = []
    for cand in candidates:
        above = [m for m in mags if m >= cand - 1e-9]
        b_val, se, err = _aki_utsu_mle(above, cand, bin_width)
        if b_val is not None and se is not None and err is None:
            estimates.append((cand, b_val, se))

    chosen_mc: float | None = None
    chosen_note = ""
    if len(estimates) >= stability_window_bins:
        for i in range(len(estimates) - stability_window_bins + 1):
            cand_m, b_i, se_i = estimates[i]
            b_avg = sum(estimates[j][1] for j in range(i, i + stability_window_bins)) / stability_window_bins
            if abs(b_i - b_avg) <= se_i:
                chosen_mc = cand_m
                chosen_note = (
                    f"Smallest threshold where |b({cand_m}) - b_avg|={abs(b_i - b_avg):.4f} <= Shi-Bolt SE={se_i:.4f}."
                )
                break

    if chosen_mc is None:
        return CompletenessEstimate(
            method="MBS",
            parameters={
                "bin_width": bin_width,
                "min_sample": min_sample,
                "stability_window_bins": stability_window_bins,
            },
            candidate_thresholds=tuple(c for c, _, _ in estimates),
            acquisition_magnitude_floor=acquisition_floor,
            estimated_mc=None,
            effective_analysis_threshold=None,
            censoring_status="LOWER_BOUND_LIMITED" if estimates else "INSUFFICIENT_SAMPLE",
            method_validity="NO_CONVERGENCE",
            sample_count_above_mc=0,
            selection_reason="b-value did not stabilize within Shi-Bolt uncertainty across stability window.",
            failure_reason="mbs_no_stable_plateau",
        )

    above_chosen = [m for m in mags if m >= chosen_mc - 1e-9]
    cens, validity = _classify_censoring(chosen_mc, acquisition_floor, bin_width, len(above_chosen), min_sample)
    return CompletenessEstimate(
        method="MBS",
        parameters={
            "bin_width": bin_width,
            "min_sample": min_sample,
            "stability_window_bins": stability_window_bins,
        },
        candidate_thresholds=tuple(c for c, _, _ in estimates),
        acquisition_magnitude_floor=acquisition_floor,
        estimated_mc=chosen_mc,
        effective_analysis_threshold=round(max(chosen_mc, acquisition_floor), 4),
        censoring_status=cens,
        method_validity=validity,
        sample_count_above_mc=len(above_chosen),
        uncertainty_mc=round(bin_width, 4),
        selection_reason=chosen_note,
        failure_reason=(
            "Estimated Mc lies at/near acquisition floor; left-censored."
            if cens in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
            else None
        ),
    )


# ---------------------------------------------------------------------------
# Gutenberg-Richter MLE + Deterministic IID & Block Bootstrap Uncertainty
# ---------------------------------------------------------------------------


def estimate_gutenberg_richter(
    events: list[AnalysisEvent],
    *,
    magnitude_type_group: str,
    acquisition_floor: float,
    mc_threshold: float,
    observation_years: float,
    bin_width: float = 0.1,
    min_sample: int = MIN_SAMPLE_GR,
    bootstrap_replicates: int = DEFAULT_BOOTSTRAP_REPLICATES,
    bootstrap_seed: int = DEFAULT_BOOTSTRAP_SEED,
    input_checksum: str = "",
) -> GutenbergRichterEstimate:
    """Estimate Gutenberg-Richter b-value (Aki-Utsu MLE), cumulative/annualized a-value, and bootstrap CIs."""
    t0 = time.monotonic()
    if observation_years <= 0.0:
        return GutenbergRichterEstimate(
            magnitude_type_group=magnitude_type_group,
            bin_width=bin_width,
            acquisition_magnitude_floor=acquisition_floor,
            mc_used=mc_threshold,
            censoring_status="INSUFFICIENT_SAMPLE",
            sample_count=0,
            observation_years=max(observation_years, 1e-6),
            scientific_status="INVALID_PERIOD",
            failure_reason="observation_years <= 0",
        )

    above_evs = sorted(
        [e for e in events if e.magnitude is not None and float(e.magnitude) >= mc_threshold - 1e-9],
        key=lambda e: e.origin_time,
    )
    mags_above = [float(e.magnitude) for e in above_evs if e.magnitude is not None]
    n = len(mags_above)
    cens, _ = _classify_censoring(mc_threshold, acquisition_floor, bin_width, n, min_sample)

    if n < min_sample:
        return GutenbergRichterEstimate(
            magnitude_type_group=magnitude_type_group,
            bin_width=bin_width,
            acquisition_magnitude_floor=acquisition_floor,
            mc_used=mc_threshold,
            censoring_status="INSUFFICIENT_SAMPLE",
            sample_count=n,
            observation_years=observation_years,
            scientific_status="INSUFFICIENT_SAMPLE",
            failure_reason=f"sample_count={n} < min_sample={min_sample}",
        )

    b_val, se_sb, err = _aki_utsu_mle(mags_above, mc_threshold, bin_width)
    b_tm, _, _ = _tinti_mulargia_discrete_mle(mags_above, mc_threshold, bin_width)
    if b_val is None or err is not None:
        return GutenbergRichterEstimate(
            magnitude_type_group=magnitude_type_group,
            bin_width=bin_width,
            acquisition_magnitude_floor=acquisition_floor,
            mc_used=mc_threshold,
            censoring_status=cens,
            sample_count=n,
            observation_years=observation_years,
            scientific_status="DEGENERATE_VARIANCE",
            failure_reason=err,
        )

    a_cum = math.log10(n) + b_val * mc_threshold
    annual_rate = n / observation_years
    a_ann = math.log10(annual_rate) + b_val * mc_threshold

    # Deterministic nonparametric IID bootstrap (fast C-level choices)
    rng = random.Random(bootstrap_seed)
    boot_bs: list[float] = []
    failed_rep = 0
    mc_adj = mc_threshold - bin_width / 2.0
    for _ in range(bootstrap_replicates):
        sample = rng.choices(mags_above, k=n)
        denom = (sum(sample) / n) - mc_adj
        if denom > 1e-9 and (max(sample) - min(sample)) > 1e-12:
            boot_bs.append(LOG10_E / denom)
        else:
            failed_rep += 1
    boot_bs.sort()
    ci_lo = round(boot_bs[int(0.025 * len(boot_bs))], 4) if len(boot_bs) >= 20 else None
    ci_hi = round(boot_bs[min(len(boot_bs) - 1, int(0.975 * len(boot_bs)))], 4) if len(boot_bs) >= 20 else None

    # Temporal block bootstrap sensitivity (blocks by calendar month to account for aftershock clustering)
    by_month: dict[tuple[int, int], tuple[float, int]] = {}
    for ev in above_evs:
        if ev.magnitude is not None:
            key = (ev.origin_time.year, ev.origin_time.month)
            prev_sum, prev_cnt = by_month.get(key, (0.0, 0))
            by_month[key] = (prev_sum + float(ev.magnitude), prev_cnt + 1)
    blocks = list(by_month.values())
    block_ci_lo: float | None = None
    block_ci_hi: float | None = None
    if len(blocks) >= 6 and bootstrap_replicates >= 50:
        rng_blk = random.Random(bootstrap_seed + 1)
        blk_bs: list[float] = []
        n_blk = len(blocks)
        for _ in range(min(bootstrap_replicates, 200)):
            chosen_blocks = rng_blk.choices(blocks, k=n_blk)
            tot_cnt = sum(c for _, c in chosen_blocks)
            if tot_cnt >= min_sample:
                tot_sum = sum(s for s, _ in chosen_blocks)
                denom = (tot_sum / tot_cnt) - mc_adj
                if denom > 1e-9:
                    blk_bs.append(LOG10_E / denom)
        blk_bs.sort()
        if len(blk_bs) >= 20:
            block_ci_lo = round(blk_bs[int(0.025 * len(blk_bs))], 4)
            block_ci_hi = round(blk_bs[min(len(blk_bs) - 1, int(0.975 * len(blk_bs)))], 4)

    # Mc sensitivity (+/- 0.1 mag)
    sens_bs: list[float] = [b_val]
    for delta in (-bin_width, bin_width):
        cand = round(mc_threshold + delta, 4)
        if cand >= acquisition_floor - 1e-9:
            sub = [float(e.magnitude) for e in events if e.magnitude is not None and float(e.magnitude) >= cand - 1e-9]
            if len(sub) >= min_sample:
                bs, _, berr = _aki_utsu_mle(sub, cand, bin_width)
                if bs is not None and berr is None:
                    sens_bs.append(bs)

    unc = AnalysisUncertainty(
        analytic_se=round(se_sb, 4) if se_sb is not None else None,
        bootstrap_seed=bootstrap_seed,
        bootstrap_replicates=bootstrap_replicates,
        valid_replicates=len(boot_bs),
        failed_replicates=failed_rep,
        ci95_lower=ci_lo,
        ci95_upper=ci_hi,
        block_bootstrap_ci95_lower=block_ci_lo,
        block_bootstrap_ci95_upper=block_ci_hi,
        mc_sensitivity_b_min=round(min(sens_bs), 4),
        mc_sensitivity_b_max=round(max(sens_bs), 4),
        runtime_seconds=round(time.monotonic() - t0, 4),
        input_checksum=input_checksum or _checksum_events(above_evs),
    )
    sci_status: Literal["VALID", "CENSORED_THRESHOLD_ONLY"] = (
        "CENSORED_THRESHOLD_ONLY" if cens in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"} else "VALID"
    )
    return GutenbergRichterEstimate(
        magnitude_type_group=magnitude_type_group,
        bin_width=bin_width,
        acquisition_magnitude_floor=acquisition_floor,
        mc_used=round(mc_threshold, 4),
        censoring_status=cens,
        sample_count=n,
        observation_years=observation_years,
        reference_magnitude=round(mc_threshold, 4),
        b_value=round(b_val, 4),
        b_value_tinti_mulargia=round(b_tm, 4) if b_tm is not None else None,
        a_value_cumulative=round(a_cum, 4),
        a_value_annualized=round(a_ann, 4),
        annual_rate_above_mc=round(annual_rate, 4),
        uncertainty=unc,
        scientific_status=sci_status,
        is_conditional_censored_estimate=(sci_status == "CENSORED_THRESHOLD_ONLY"),
        failure_reason=(
            "Threshold lies at/near acquisition floor; left-censored."
            if sci_status == "CENSORED_THRESHOLD_ONLY"
            else None
        ),
    )


# ---------------------------------------------------------------------------
# Seismicity Rate, Depth Distribution, Inter-Event Time, Spatial & Temporal
# ---------------------------------------------------------------------------


def compute_seismicity_rate(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    start_time: datetime,
    end_time: datetime,
    magnitude_threshold: float,
    magnitude_type_group: str,
) -> SeismicityRateSeries:
    """Compute annual seismicity rate series while explicitly flagging partial years (e.g. 2026)."""
    filtered = [
        e
        for e in events
        if start_time <= e.origin_time <= end_time
        and e.magnitude is not None
        and float(e.magnitude) >= magnitude_threshold - 1e-9
    ]
    by_year: Counter[int] = Counter(e.origin_time.year for e in filtered)
    months_seen = {(e.origin_time.year, e.origin_time.month) for e in filtered}

    points: list[SeismicityRatePoint] = []
    cum = 0
    for yr in range(start_time.year, end_time.year + 1):
        p_start = max(start_time, datetime(yr, 1, 1, 0, 0, tzinfo=UTC))
        p_end = min(end_time, datetime(yr + 1, 1, 1, 0, 0, tzinfo=UTC))
        if p_end <= p_start:
            continue
        dur_days = (p_end - p_start).total_seconds() / 86400.0
        dur_yr = round(dur_days / 365.25, 6)
        is_partial = dur_days < 364.0
        cnt = by_year.get(yr, 0)
        cum += cnt
        points.append(
            SeismicityRatePoint(
                period_label=f"{yr}{'_partial' if is_partial else ''}",
                period_start=p_start,
                period_end=p_end,
                duration_years=dur_yr,
                is_partial_period=is_partial,
                event_count=cnt,
                cumulative_count=cum,
                events_per_year=round(cnt / dur_yr, 4) if dur_yr > 0 else 0.0,
            )
        )
    return SeismicityRateSeries(
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        magnitude_threshold=magnitude_threshold,
        magnitude_type_group=magnitude_type_group,
        annual_series=tuple(points),
        monthly_count_total_months=len(months_seen),
    )


def compute_depth_distribution(events: list[AnalysisEvent]) -> DepthDistribution:
    """Separate measured depth from null depth, fixed depth, unknown fixed-status, and negative depth."""
    measured: list[float] = []
    null_c = fixed_c = unk_fixed_c = neg_c = 0
    for ev in events:
        if ev.depth_km is None:
            null_c += 1
            continue
        d = float(ev.depth_km)
        if d < 0.0:
            neg_c += 1
        if ev.depth_fixed is True:
            fixed_c += 1
            continue
        if ev.depth_fixed is None:
            unk_fixed_c += 1
        measured.append(d)

    measured.sort()
    n = len(measured)

    def _pct(p: float) -> float | None:
        if n == 0:
            return None
        return round(measured[min(n - 1, int(p * n))], 3)

    bin_edges = [(-10.0, 0.0), (0.0, 5.0), (5.0, 10.0), (10.0, 20.0), (20.0, 40.0), (40.0, 80.0), (80.0, 250.0)]
    hist = []
    for lo, hi in bin_edges:
        cnt = sum(1 for d in measured if lo <= d < hi)
        hist.append({"depth_min_km": lo, "depth_max_km": hi, "count": cnt})

    return DepthDistribution(
        total_events=len(events),
        measured_depth_count=n,
        null_depth_count=null_c,
        fixed_depth_count=fixed_c,
        unknown_fixed_status_count=unk_fixed_c,
        negative_depth_count=neg_c,
        measured_median_km=round(statistics.median(measured), 3) if n else None,
        measured_mean_km=round(statistics.mean(measured), 3) if n else None,
        measured_p10_km=_pct(0.10),
        measured_p25_km=_pct(0.25),
        measured_p75_km=_pct(0.75),
        measured_p90_km=_pct(0.90),
        histogram_bins=tuple(hist),
    )


def compute_inter_event_times(
    events: list[AnalysisEvent], *, magnitude_threshold: float
) -> InterEventTimeDistribution:
    """Compute historical inter-event time distribution (NEVER a countdown or forecast)."""
    filtered = sorted(
        [e for e in events if e.magnitude is not None and float(e.magnitude) >= magnitude_threshold - 1e-9],
        key=lambda e: e.origin_time,
    )
    if len(filtered) < 2:
        return InterEventTimeDistribution(
            magnitude_threshold=magnitude_threshold,
            event_count=len(filtered),
            interval_count=0,
            zero_or_subsecond_intervals=0,
        )
    intervals = sorted(
        (filtered[i + 1].origin_time - filtered[i].origin_time).total_seconds()
        for i in range(len(filtered) - 1)
    )
    n = len(intervals)
    zero_sub = sum(1 for dt in intervals if dt < 1.0)
    return InterEventTimeDistribution(
        magnitude_threshold=magnitude_threshold,
        event_count=len(filtered),
        interval_count=n,
        zero_or_subsecond_intervals=zero_sub,
        min_seconds=round(intervals[0], 3),
        median_seconds=round(statistics.median(intervals), 3),
        mean_seconds=round(statistics.mean(intervals), 3),
        p90_seconds=round(intervals[min(n - 1, int(0.90 * n))], 3),
        max_seconds=round(intervals[-1], 3),
    )


def compute_spatial_completeness_grid(
    events: list[AnalysisEvent],
    *,
    aoi_code: str,
    acquisition_floor: float,
    magnitude_type_group: str,
    observation_years: float,
    cell_deg: float = 1.0,
    min_sample: int = MIN_SAMPLE_SPATIAL_CELL,
    provenance_ref: str = "eq4-spatial-v1",
) -> list[SpatialCompletenessCell]:
    """Compute earthquake-specific versioned spatial completeness grid (NO fake interpolation)."""
    bbox = AOI_BY_KEY[aoi_code].bounds_wgs84
    n_lon = max(1, int(math.ceil((bbox.east - bbox.west) / cell_deg)))
    n_lat = max(1, int(math.ceil((bbox.north - bbox.south) / cell_deg)))

    cells: list[SpatialCompletenessCell] = []
    for ix in range(n_lon):
        w = round(bbox.west + ix * cell_deg, 4)
        e = round(min(bbox.east, w + cell_deg), 4)
        for iy in range(n_lat):
            s = round(bbox.south + iy * cell_deg, 4)
            n_lat_b = round(min(bbox.north, s + cell_deg), 4)
            cell_evs = [
                ev
                for ev in events
                if w <= ev.longitude < e and s <= ev.latitude < n_lat_b and ev.magnitude is not None
            ]
            edge_flag: Literal["INTERIOR", "AOI_EDGE"] = (
                "AOI_EDGE" if (ix == 0 or iy == 0 or ix == n_lon - 1 or iy == n_lat - 1) else "INTERIOR"
            )
            cid = f"{aoi_code}_g{cell_deg}_{ix}_{iy}"
            mags = [float(ev.magnitude) for ev in cell_evs if ev.magnitude is not None]
            if len(mags) < min_sample:
                cells.append(
                    SpatialCompletenessCell(
                        cell_id=cid,
                        aoi_code=aoi_code,
                        west=w,
                        south=s,
                        east=e,
                        north=n_lat_b,
                        sample_count=len(mags),
                        analysis_method="MAXC+GFT90+AKI_UTSU",
                        mc_estimate=None,
                        mc_status="INSUFFICIENT_SAMPLE",
                        censoring_status="INSUFFICIENT_SAMPLE",
                        b_value=None,
                        b_ci95_lower=None,
                        b_ci95_upper=None,
                        b_status="INSUFFICIENT_SAMPLE",
                        boundary_effect=edge_flag,
                        provenance_ref=provenance_ref,
                    )
                )
                continue

            gft90 = estimate_mc_gft(
                mags, acquisition_floor=acquisition_floor, confidence_level=90, min_sample=min_sample
            )
            maxc = estimate_mc_maxc(mags, acquisition_floor=acquisition_floor, min_sample=min_sample)
            chosen = gft90 if gft90.estimated_mc is not None else maxc
            mc_use = chosen.effective_analysis_threshold or acquisition_floor
            gr = estimate_gutenberg_richter(
                cell_evs,
                magnitude_type_group=magnitude_type_group,
                acquisition_floor=acquisition_floor,
                mc_threshold=mc_use,
                observation_years=observation_years,
                min_sample=min_sample,
                bootstrap_replicates=100,
                bootstrap_seed=DEFAULT_BOOTSTRAP_SEED + ix * 31 + iy,
            )
            cells.append(
                SpatialCompletenessCell(
                    cell_id=cid,
                    aoi_code=aoi_code,
                    west=w,
                    south=s,
                    east=e,
                    north=n_lat_b,
                    sample_count=len(mags),
                    analysis_method=f"{chosen.method}+AKI_UTSU",
                    mc_estimate=chosen.estimated_mc,
                    mc_status=chosen.method_validity,
                    censoring_status=chosen.censoring_status,
                    b_value=gr.b_value,
                    b_ci95_lower=gr.uncertainty.ci95_lower if gr.uncertainty else None,
                    b_ci95_upper=gr.uncertainty.ci95_upper if gr.uncertainty else None,
                    b_status=gr.scientific_status,
                    boundary_effect=edge_flag,
                    provenance_ref=provenance_ref,
                )
            )
    return cells


def run_completeness_analysis(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    start_time: datetime,
    end_time: datetime,
    acquisition_magnitude_floor: float,
    magnitude_type_group: str,
    reconciliation_policy: Literal[
        "CANONICAL_ONLY", "PROVIDER_LEVEL", "EXCLUDE_AMBIGUOUS_MEMBERS"
    ] = "CANONICAL_ONLY",
    bin_width: float | None = None,
    bootstrap_replicates: int = DEFAULT_BOOTSTRAP_REPLICATES,
    bootstrap_seed: int = DEFAULT_BOOTSTRAP_SEED,
    created_at: datetime | None = None,
) -> CatalogueCompletenessRun:
    """Execute end-to-end deterministic EQ-4 completeness + Gutenberg-Richter + seismicity run."""
    cohort, eligible = build_analysis_cohort(
        events,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=start_time,
        end_time=end_time,
        acquisition_magnitude_floor=acquisition_magnitude_floor,
        magnitude_type_group=magnitude_type_group,
        reconciliation_policy=reconciliation_policy,
    )
    mags = [float(e.magnitude) for e in eligible if e.magnitude is not None]
    mfd = compute_mfd(
        mags,
        snapshot_label=snapshot_label,
        magnitude_type_group=magnitude_type_group,
        acquisition_floor=acquisition_magnitude_floor,
        observation_years=cohort.observation_years,
        bin_width=bin_width,
    )
    dm = mfd.bin_width
    maxc = estimate_mc_maxc(mags, acquisition_floor=acquisition_magnitude_floor, bin_width=dm)
    gft90 = estimate_mc_gft(mags, acquisition_floor=acquisition_magnitude_floor, confidence_level=90, bin_width=dm)
    gft95 = estimate_mc_gft(mags, acquisition_floor=acquisition_magnitude_floor, confidence_level=95, bin_width=dm)
    mbs = estimate_mc_mbs(mags, acquisition_floor=acquisition_magnitude_floor, bin_width=dm)

    # Select effective threshold transparently (prefer GFT_90 -> MBS -> MAXC -> acquisition_floor)
    chosen_mc = (
        gft90.effective_analysis_threshold
        or mbs.effective_analysis_threshold
        or maxc.effective_analysis_threshold
        or acquisition_magnitude_floor
    )
    gr = estimate_gutenberg_richter(
        eligible,
        magnitude_type_group=magnitude_type_group,
        acquisition_floor=acquisition_magnitude_floor,
        mc_threshold=chosen_mc,
        observation_years=cohort.observation_years,
        bin_width=dm,
        bootstrap_replicates=bootstrap_replicates,
        bootstrap_seed=bootstrap_seed,
        input_checksum=cohort.input_checksum,
    )
    depth_dist = compute_depth_distribution(eligible)
    rate_series = compute_seismicity_rate(
        eligible,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=start_time,
        end_time=end_time,
        magnitude_threshold=chosen_mc,
        magnitude_type_group=magnitude_type_group,
    )
    iet = compute_inter_event_times(eligible, magnitude_threshold=chosen_mc)

    ts = created_at or datetime.now(UTC)
    run_id = uuid5(
        _EQ4_NAMESPACE,
        f"run:{cohort.cohort_id}:{EQ4_COMPLETENESS_VERSION}:{EQ4_GR_VERSION}:{dm}:{bootstrap_seed}",
    )
    out_hash = hashlib.sha256(
        json.dumps(
            {
                "cohort_id": str(cohort.cohort_id),
                "maxc": maxc.estimated_mc,
                "gft90": gft90.estimated_mc,
                "gft95": gft95.estimated_mc,
                "mbs": mbs.estimated_mc,
                "b": gr.b_value,
                "a_ann": gr.a_value_annualized,
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    return CatalogueCompletenessRun(
        run_id=run_id,
        cohort=cohort,
        mfd=mfd,
        maxc=maxc,
        gft90=gft90,
        gft95=gft95,
        mbs=mbs,
        gr_estimate=gr,
        depth_distribution=depth_dist,
        seismicity_rate=rate_series,
        inter_event_time=iet,
        input_checksum=cohort.input_checksum,
        output_checksum=out_hash,
        created_at=ts,
    )


# ---------------------------------------------------------------------------
# Deterministic Synthetic Catalogue Generator (Strictly Isolated from Real Data)
# ---------------------------------------------------------------------------


def generate_synthetic_gr_catalogue(
    *,
    n_events: int,
    true_b: float,
    true_mc: float,
    bin_width: float = 0.1,
    seed: int = 42,
    below_mc_rolloff_count: int = 0,
    acquisition_floor: float | None = None,
    start_time: datetime | None = None,
    duration_days: float = 3650.0,
) -> list[AnalysisEvent]:
    """Generate a deterministic synthetic Gutenberg-Richter catalogue for method verification."""
    rng = random.Random(seed)
    t0 = start_time or datetime(2015, 1, 1, 0, 0, tzinfo=UTC)
    beta = true_b * LN_10
    events: list[AnalysisEvent] = []

    # Complete exponential tail above true_mc - bin_width/2, strictly aligned to grid true_mc + k * bin_width.
    # Previous buggy rounding `round(raw_m / bin_width) * bin_width` misaligned half-step Mc (e.g. Mc=2.5, dM=0.2)
    # onto {2.4, 2.6, ...}, dropping the [2.4, 2.5) bin and inflating mean excess by +dM/2.
    lower_edge = true_mc - bin_width / 2.0
    for i in range(n_events):
        u = max(1e-12, 1.0 - rng.random())
        raw_m = lower_edge - math.log(u) / beta
        bin_idx = max(0, int(math.floor((raw_m - lower_edge) / bin_width)))
        binned_m = round(true_mc + bin_idx * bin_width, 4)
        if acquisition_floor is not None and binned_m < acquisition_floor - 1e-9:
            continue
        dt = t0 + timedelta(seconds=rng.random() * duration_days * 86400.0)
        events.append(
            AnalysisEvent(
                event_id=f"syn-{seed}-{i}",
                provider="synthetic",
                origin_time=dt,
                latitude=37.0 + rng.uniform(-0.5, 0.5),
                longitude=28.0 + rng.uniform(-0.5, 0.5),
                depth_km=round(rng.uniform(3.0, 25.0), 2),
                depth_fixed=False,
                magnitude=binned_m,
                magnitude_type="ML",
            )
        )

    # Optional detection roll-off below true_mc (also aligned to grid true_mc - k * bin_width)
    for j in range(below_mc_rolloff_count):
        # Triangular density rising toward true_mc (incomplete low-magnitude tail)
        raw_m = lower_edge - abs(rng.triangular(0.0, 1.0, 0.0))
        bin_idx = int(math.floor((raw_m - lower_edge) / bin_width))
        binned_m = round(true_mc + bin_idx * bin_width, 4)
        if acquisition_floor is not None and binned_m < acquisition_floor - 1e-9:
            continue
        dt = t0 + timedelta(seconds=rng.random() * duration_days * 86400.0)
        events.append(
            AnalysisEvent(
                event_id=f"syn-low-{seed}-{j}",
                provider="synthetic",
                origin_time=dt,
                latitude=37.0 + rng.uniform(-0.5, 0.5),
                longitude=28.0 + rng.uniform(-0.5, 0.5),
                depth_km=10.0,
                depth_fixed=True,
                magnitude=binned_m,
                magnitude_type="ML",
            )
        )
    return events
