"""EQ-BE2 Advanced Geospatial Query, Scientific Seismicity, Clustering, Aftershock & Lineage Extensions.

Strict scientific & safety boundaries:
- Read-only / append-only persistence; NEVER overwrites existing Aki-Utsu, Exact Prim HDBSCAN,
  or EQ-BE1 recovered scientific runs.
- Preserves ISC LOCAL_RESEARCH_ONLY & PUBLIC_SERVING_FAIL_CLOSED_REQUIRED restrictions.
- Preserves official_warning=False, official_early_warning=False, as_of_eligible=False,
  deterministic_earthquake_prediction=False on every scientific output.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import math
from typing import Any, Literal
from uuid import UUID, uuid5

import numpy as np
from pydantic import Field, StrictBool, StrictInt, StrictStr
from sqlalchemy import Connection, text

from afet360_api.science.common import Contract, ScientificNumber

from .aftershocks import EarthquakeSequence
from .clustering import (
    FaultClusterAssociationStudy,
    adjusted_mutual_information,
    adjusted_rand_index,
    evaluate_fault_cluster_association,
    haversine_km_scalar,
    run_hdbscan,
)
from .contracts import AOI_BY_KEY
from .faults import FaultProximityIndex
from .seismicity import (
    MIN_SAMPLE_COMPLETENESS,
    MIN_SAMPLE_GR,
    AnalysisEvent,
    _classify_censoring,
    _tinti_mulargia_discrete_mle,
    estimate_mc_gft,
    estimate_mc_maxc,
    estimate_mc_mbs,
    normalize_magnitude_family,
)

_EQ_BE2_NS = UUID("36000000-0000-4000-8000-00000000be20")

EQ_BE2_TINTI_MULARGIA_VERSION = "eq4.gutenberg_richter.tinti_mulargia.v1"
EQ_BE2_TEMPORAL_MC_VERSION = "eq_be2.temporal_completeness.v1"
EQ_BE2_OBS_SERIES_VERSION = "eq_be2.observed_aftershock_series.v1"

MAGNITUDE_FAMILY_PREFIXES: dict[str, tuple[str, ...]] = {
    "ML_FAMILY": ("ml", "mlv", "mlr"),
    "MW_FAMILY": ("mw", "mww", "mwc", "mwb", "mwr", "mwp"),
    "MB_FAMILY": ("mb", "mblg"),
    "MD_FAMILY": ("md", "mc"),
}


# ---------------------------------------------------------------------------
# 1. Atlas WGS84 Bbox, Keyset Cursor & Filter Helpers
# ---------------------------------------------------------------------------


def parse_wgs84_bbox(bbox_raw: str) -> tuple[float, float, float, float]:
    """Parse and strictly validate 'west,south,east,north' WGS84 bbox.

    Rejects antimeridian-crossing bboxes (west > east) explicitly rather than
    returning silently wrong results.
    """
    parts = [p.strip() for p in bbox_raw.split(",")]
    if len(parts) != 4:
        raise ValueError(
            "bbox must be 'west,south,east,north' (4 comma-separated floats)"
        )
    try:
        west, south, east, north = (float(p) for p in parts)
    except ValueError as exc:
        raise ValueError(
            "bbox coordinates must be finite floating-point numbers"
        ) from exc
    if not all(math.isfinite(v) for v in (west, south, east, north)):
        raise ValueError("bbox coordinates must be finite")
    if not (-180.0 <= west <= 180.0 and -180.0 <= east <= 180.0):
        raise ValueError("bbox longitude must be within [-180, 180]")
    if not (-90.0 <= south <= 90.0 and -90.0 <= north <= 90.0):
        raise ValueError("bbox latitude must be within [-90, 90]")
    if west > east:
        raise ValueError(
            "Antimeridian-crossing bbox (west > east) is not supported; split into two WGS84 queries"
        )
    if west == east or south >= north:
        raise ValueError("bbox must have positive area (west < east and south < north)")
    return west, south, east, north


def encode_canonical_cursor(origin_time: datetime, canonical_event_id: UUID) -> str:
    """Encode deterministic keyset cursor for (origin_time DESC, canonical_event_id ASC)."""
    payload = json.dumps(
        {"t": origin_time.astimezone(UTC).isoformat(), "id": str(canonical_event_id)},
        separators=(",", ":"),
    ).encode("utf-8")
    return base64.urlsafe_b64encode(payload).decode("ascii")


def decode_canonical_cursor(cursor: str) -> tuple[datetime, UUID]:
    """Decode and strictly validate an opaque keyset pagination cursor."""
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        obj = json.loads(raw.decode("utf-8"))
        dt = datetime.fromisoformat(obj["t"])
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        cid = UUID(obj["id"])
        return dt.astimezone(UTC), cid
    except Exception as exc:
        raise ValueError("Invalid pagination cursor") from exc


def build_canonical_filter_sql(
    *,
    run_id: UUID | None = None,
    snapshot_label: str | None = None,
    aoi: str | None = None,
    bbox: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
    magnitude_type: str | None = None,
    min_depth_km: float | None = None,
    max_depth_km: float | None = None,
    unknown_depth: Literal["include", "exclude", "only"] = "include",
    provider: str | None = None,
    provider_scope: Literal["preferred", "any_contributing"] = "any_contributing",
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]
    | None = None,
) -> tuple[list[str], dict[str, Any], dict[str, Any]]:
    """Build deterministic SQL WHERE clauses, bound params, and applied filter metadata."""
    if start is not None and end is not None and start >= end:
        raise ValueError(
            "start must be strictly earlier than end (half-open UTC [start, end))"
        )
    if (
        min_magnitude is not None
        and max_magnitude is not None
        and min_magnitude > max_magnitude
    ):
        raise ValueError("min_magnitude cannot exceed max_magnitude")
    if (
        min_depth_km is not None
        and max_depth_km is not None
        and min_depth_km > max_depth_km
    ):
        raise ValueError("min_depth_km cannot exceed max_depth_km")
    if unknown_depth == "only" and (
        min_depth_km is not None or max_depth_km is not None
    ):
        raise ValueError(
            "unknown_depth='only' cannot be combined with min_depth_km or max_depth_km"
        )

    clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {}
    applied: dict[str, Any] = {
        "unknown_depth": unknown_depth,
        "provider_scope": provider_scope if provider else None,
        "interval_convention": "HALF_OPEN_UTC_[start,end)",
    }

    if run_id is not None:
        clauses.append("c.reconciliation_run_id = :run_id")
        params["run_id"] = run_id
        applied["run_id"] = str(run_id)
    if snapshot_label is not None:
        clauses.append("rr.snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
        applied["snapshot_label"] = snapshot_label
    if start is not None:
        clauses.append("c.origin_time >= :start")
        params["start"] = start
        applied["start"] = start.astimezone(UTC).isoformat()
    if end is not None:
        clauses.append("c.origin_time < :end")
        params["end"] = end
        applied["end"] = end.astimezone(UTC).isoformat()
    if min_magnitude is not None:
        clauses.append("c.magnitude >= :min_mag")
        params["min_mag"] = min_magnitude
        applied["min_magnitude"] = min_magnitude
    if max_magnitude is not None:
        clauses.append("c.magnitude <= :max_mag")
        params["max_mag"] = max_magnitude
        applied["max_magnitude"] = max_magnitude
    if magnitude_type is not None:
        mt_clean = magnitude_type.strip()
        mt_upper = mt_clean.upper()
        if mt_upper in MAGNITUDE_FAMILY_PREFIXES:
            prefixes = MAGNITUDE_FAMILY_PREFIXES[mt_upper]
            or_parts = []
            for idx, pref in enumerate(prefixes):
                k = f"mag_pref_{idx}"
                params[k] = f"{pref}%"
                or_parts.append(f"lower(COALESCE(c.magnitude_type, '')) LIKE :{k}")
            clauses.append("(" + " OR ".join(or_parts) + ")")
            applied["magnitude_type"] = mt_upper
        else:
            clauses.append("lower(COALESCE(c.magnitude_type, '')) = :mag_exact")
            params["mag_exact"] = mt_clean.lower()
            applied["magnitude_type"] = mt_clean
    if unknown_depth == "only":
        clauses.append("c.depth_km IS NULL")
    else:
        if unknown_depth == "exclude":
            clauses.append("c.depth_km IS NOT NULL")
        if min_depth_km is not None:
            if unknown_depth == "include":
                clauses.append("(c.depth_km IS NULL OR c.depth_km >= :min_depth)")
            else:
                clauses.append("c.depth_km >= :min_depth")
            params["min_depth"] = min_depth_km
            applied["min_depth_km"] = min_depth_km
        if max_depth_km is not None:
            if unknown_depth == "include":
                clauses.append("(c.depth_km IS NULL OR c.depth_km <= :max_depth)")
            else:
                clauses.append("c.depth_km <= :max_depth")
            params["max_depth"] = max_depth_km
            applied["max_depth_km"] = max_depth_km
    if provider is not None:
        prov_clean = provider.strip().lower()
        if prov_clean not in {"usgs", "emsc", "isc", "afad", "koeri"}:
            raise ValueError(f"Unsupported provider filter: {provider!r}")
        params["provider_val"] = prov_clean
        if provider_scope == "preferred":
            clauses.append("lower(c.preferred_provider) = :provider_val")
        else:
            # Uses JSONB containment on canonical row -> NEVER duplicates multi-provider events!
            clauses.append(
                "c.providers_present @> to_jsonb(ARRAY[CAST(:provider_val AS text)])"
            )
        applied["provider"] = prov_clean
    if reconciliation_status is not None:
        clauses.append("c.reconciliation_status = :rec_status")
        params["rec_status"] = reconciliation_status
        applied["reconciliation_status"] = reconciliation_status
    if aoi is not None:
        if aoi not in AOI_BY_KEY:
            raise KeyError(f"Unknown earthquake research AOI: {aoi!r}")
        bounds = AOI_BY_KEY[aoi].bounds_wgs84
        params.update(
            aoi_w=bounds.west, aoi_s=bounds.south, aoi_e=bounds.east, aoi_n=bounds.north
        )
        clauses.append(
            "c.longitude BETWEEN :aoi_w AND :aoi_e AND c.latitude BETWEEN :aoi_s AND :aoi_n"
        )
        applied["aoi"] = aoi
    if bbox is not None:
        w, s, e, n = parse_wgs84_bbox(bbox)
        params.update(bbox_w=w, bbox_s=s, bbox_e=e, bbox_n=n)
        clauses.append(
            "c.longitude BETWEEN :bbox_w AND :bbox_e AND c.latitude BETWEEN :bbox_s AND :bbox_n"
        )
        applied["bbox_wgs84"] = [w, s, e, n]

    return clauses, params, applied


# ---------------------------------------------------------------------------
# 2. Tinti-Mulargia Discrete MLE Persistence (EQ-4 Extension)
# ---------------------------------------------------------------------------


class TintiMulargiaEstimateRecord(Contract):
    estimate_id: UUID
    analysis_run_id: UUID
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ_BE2_TINTI_MULARGIA_VERSION
    magnitude_type_group: StrictStr
    bin_width: ScientificNumber
    acquisition_magnitude_floor: ScientificNumber
    mc_used: ScientificNumber
    censoring_status: StrictStr
    sample_count: StrictInt = Field(ge=0)
    observation_years: ScientificNumber = Field(gt=0.0)
    b_value: ScientificNumber | None = None
    b_value_se_bootstrap: ScientificNumber | None = None
    b_value_ci95_lower: ScientificNumber | None = None
    b_value_ci95_upper: ScientificNumber | None = None
    aki_utsu_b_value_reference: ScientificNumber | None = None
    a_value_cumulative: ScientificNumber | None = None
    a_value_annualized: ScientificNumber | None = None
    annual_rate_above_mc: ScientificNumber | None = None
    converged: StrictBool = False
    scientific_status: StrictStr
    failure_reason: StrictStr | None = None
    provenance: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


def compute_tinti_mulargia_estimate(
    events: list[AnalysisEvent],
    *,
    analysis_run_id: UUID,
    snapshot_label: str,
    magnitude_type_group: str,
    acquisition_floor: float,
    mc_threshold: float,
    observation_years: float,
    aki_utsu_b_reference: float | None = None,
    bin_width: float = 0.1,
    min_sample: int = MIN_SAMPLE_GR,
    bootstrap_replicates: int = 100,
    bootstrap_seed: int = 20261203,
) -> TintiMulargiaEstimateRecord:
    """Compute discrete Tinti & Mulargia (1987) MLE on the exact same cohort as Aki-Utsu."""
    above = [
        float(e.magnitude)
        for e in events
        if e.magnitude is not None and float(e.magnitude) >= mc_threshold - 1e-9
    ]
    n = len(above)
    est_id = uuid5(
        _EQ_BE2_NS,
        f"tinti_mulargia:{analysis_run_id}:{snapshot_label}:{magnitude_type_group}:{mc_threshold}:{bin_width}",
    )
    cens, _ = _classify_censoring(
        mc_threshold, acquisition_floor, bin_width, n, min_sample
    )
    if n < min_sample or observation_years <= 0.0:
        return TintiMulargiaEstimateRecord(
            estimate_id=est_id,
            analysis_run_id=analysis_run_id,
            snapshot_label=snapshot_label,
            magnitude_type_group=magnitude_type_group,
            bin_width=bin_width,
            acquisition_magnitude_floor=acquisition_floor,
            mc_used=mc_threshold,
            censoring_status="INSUFFICIENT_SAMPLE",
            sample_count=n,
            observation_years=max(observation_years, 1e-6),
            aki_utsu_b_value_reference=aki_utsu_b_reference,
            converged=False,
            scientific_status="INSUFFICIENT_SAMPLE",
            failure_reason=f"sample_count={n} < min_sample={min_sample}",
            provenance=f"eq_be2:tinti_mulargia:{snapshot_label}:{magnitude_type_group}",
        )

    b_tm, _, err = _tinti_mulargia_discrete_mle(above, mc_threshold, bin_width)
    if b_tm is None or err is not None:
        return TintiMulargiaEstimateRecord(
            estimate_id=est_id,
            analysis_run_id=analysis_run_id,
            snapshot_label=snapshot_label,
            magnitude_type_group=magnitude_type_group,
            bin_width=bin_width,
            acquisition_magnitude_floor=acquisition_floor,
            mc_used=mc_threshold,
            censoring_status=cens,
            sample_count=n,
            observation_years=observation_years,
            aki_utsu_b_value_reference=aki_utsu_b_reference,
            converged=False,
            scientific_status="INVALID_DISTRIBUTION",
            failure_reason=err or "tinti_mulargia_failed",
            provenance=f"eq_be2:tinti_mulargia:{snapshot_label}:{magnitude_type_group}",
        )

    rng = np.random.default_rng(bootstrap_seed)
    arr = np.asarray(above, dtype=np.float64)
    boot_vals: list[float] = []
    for _ in range(bootstrap_replicates):
        sample = rng.choice(arr, size=n, replace=True)
        bv, _, berr = _tinti_mulargia_discrete_mle(
            sample.tolist(), mc_threshold, bin_width
        )
        if bv is not None and berr is None:
            boot_vals.append(bv)

    se_boot = float(np.std(boot_vals, ddof=1)) if len(boot_vals) >= 10 else None
    ci_lo = float(np.percentile(boot_vals, 2.5)) if len(boot_vals) >= 10 else None
    ci_hi = float(np.percentile(boot_vals, 97.5)) if len(boot_vals) >= 10 else None
    a_cum = math.log10(n) + b_tm * mc_threshold
    annual_rate = n / observation_years
    a_ann = math.log10(annual_rate) + b_tm * mc_threshold
    status = (
        "CENSORED_THRESHOLD_ONLY"
        if cens in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
        else "VALID"
    )
    return TintiMulargiaEstimateRecord(
        estimate_id=est_id,
        analysis_run_id=analysis_run_id,
        snapshot_label=snapshot_label,
        magnitude_type_group=magnitude_type_group,
        bin_width=bin_width,
        acquisition_magnitude_floor=acquisition_floor,
        mc_used=mc_threshold,
        censoring_status=cens,
        sample_count=n,
        observation_years=round(observation_years, 6),
        b_value=round(b_tm, 4),
        b_value_se_bootstrap=round(se_boot, 4) if se_boot is not None else None,
        b_value_ci95_lower=round(ci_lo, 4) if ci_lo is not None else None,
        b_value_ci95_upper=round(ci_hi, 4) if ci_hi is not None else None,
        aki_utsu_b_value_reference=(
            round(aki_utsu_b_reference, 4) if aki_utsu_b_reference is not None else None
        ),
        a_value_cumulative=round(a_cum, 4),
        a_value_annualized=round(a_ann, 4),
        annual_rate_above_mc=round(annual_rate, 4),
        converged=True,
        scientific_status=status,
        failure_reason=None,
        provenance=f"eq_be2:tinti_mulargia:{snapshot_label}:{magnitude_type_group}:seed={bootstrap_seed}",
    )


def persist_tinti_mulargia_estimate(
    conn: Connection, est: TintiMulargiaEstimateRecord
) -> dict[str, Any]:
    """Append-only idempotent persistence of Tinti-Mulargia GR estimate (never overwrites Aki-Utsu)."""
    exists = conn.execute(
        text("SELECT 1 FROM science.earthquake_gr_estimates WHERE id = :id"),
        {"id": est.estimate_id},
    ).scalar()
    if exists is not None:
        return {"estimate_id": str(est.estimate_id), "replayed": True}

    uncertainty_json = json.dumps(
        {
            "estimator": "TINTI_MULARGIA_DISCRETE_MLE",
            "converged": est.converged,
            "b_value_se_bootstrap": est.b_value_se_bootstrap,
            "b_value_ci95_lower": est.b_value_ci95_lower,
            "b_value_ci95_upper": est.b_value_ci95_upper,
            "aki_utsu_b_value_reference": est.aki_utsu_b_value_reference,
            "provenance": est.provenance,
            "reference": "Tinti & Mulargia (1987), Bull. Seismol. Soc. Am. 77(6):2125-2134",
        }
    )
    conn.execute(
        text(
            """
            INSERT INTO science.earthquake_gr_estimates (
                id, analysis_run_id, algorithm_version, magnitude_type_group,
                bin_width, acquisition_magnitude_floor, mc_used, censoring_status,
                sample_count, observation_years, b_value, a_value_cumulative,
                a_value_annualized, annual_rate_above_mc, uncertainty,
                scientific_status, failure_reason, official_warning,
                official_early_warning, as_of_eligible
            ) VALUES (
                :id, :analysis_run_id, :algorithm_version, :magnitude_type_group,
                :bin_width, :acquisition_floor, :mc_used, :censoring_status,
                :sample_count, :observation_years, :b_value, :a_cum,
                :a_ann, :annual_rate, CAST(:uncertainty AS jsonb),
                :scientific_status, :failure_reason, false, false, false
            )
            """
        ),
        {
            "id": est.estimate_id,
            "analysis_run_id": est.analysis_run_id,
            "algorithm_version": est.algorithm_version,
            "magnitude_type_group": est.magnitude_type_group,
            "bin_width": est.bin_width,
            "acquisition_floor": est.acquisition_magnitude_floor,
            "mc_used": est.mc_used,
            "censoring_status": est.censoring_status,
            "sample_count": est.sample_count,
            "observation_years": est.observation_years,
            "b_value": est.b_value,
            "a_cum": est.a_value_cumulative,
            "a_ann": est.a_value_annualized,
            "annual_rate": est.annual_rate_above_mc,
            "uncertainty": uncertainty_json,
            "scientific_status": est.scientific_status,
            "failure_reason": est.failure_reason,
        },
    )
    return {"estimate_id": str(est.estimate_id), "replayed": False}


# ---------------------------------------------------------------------------
# 3. Multi-Window Temporal Completeness (Mc(t))
# ---------------------------------------------------------------------------


class TemporalCompletenessWindowRecord(Contract):
    window_id: UUID
    analysis_run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    magnitude_type_group: StrictStr
    window_start: datetime
    window_end: datetime
    window_convention: Literal["HALF_OPEN_UTC_[start,end)"] = (
        "HALF_OPEN_UTC_[start,end)"
    )
    is_overlapping: StrictBool = False
    estimator: Literal["MAXC", "GFT_90", "GFT_95", "MBS"]
    sample_count: StrictInt = Field(ge=0)
    estimated_mc: ScientificNumber | None = None
    uncertainty_mc: ScientificNumber | None = None
    validity_status: StrictStr
    coverage_limitation: StrictStr
    input_checksum: StrictStr
    output_checksum: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False


def compute_temporal_completeness_windows(
    events: list[AnalysisEvent],
    *,
    analysis_run_id: UUID,
    snapshot_label: str,
    aoi_code: str,
    magnitude_type_group: str,
    acquisition_floor: float,
    windows: list[tuple[datetime, datetime]],
    estimators: tuple[Literal["MAXC", "GFT_90", "MBS"], ...] = (
        "MAXC",
        "GFT_90",
        "MBS",
    ),
    is_overlapping: bool = False,
    min_sample: int = MIN_SAMPLE_COMPLETENESS,
) -> list[TemporalCompletenessWindowRecord]:
    """Compute multi-window temporal completeness Mc(t) with strict minimum sample guards."""
    out: list[TemporalCompletenessWindowRecord] = []
    for w_start, w_end in windows:
        if w_start >= w_end:
            raise ValueError(f"Invalid temporal Mc window: {w_start} >= {w_end}")
        win_evs = [
            e
            for e in events
            if w_start <= e.origin_time < w_end and e.magnitude is not None
        ]
        mags = [float(e.magnitude) for e in win_evs if e.magnitude is not None]
        in_chk = sha256(
            "\n".join(
                sorted(
                    f"{e.event_id}|{e.origin_time.isoformat()}|{e.magnitude}"
                    for e in win_evs
                )
            ).encode("utf-8")
        ).hexdigest()
        has_isc_lag = w_end > datetime(2023, 1, 1, tzinfo=UTC)
        limitation = (
            "Includes 2023-2026 ISC bulletin lag period; temporal Mc changes reflect network "
            "and catalogue coverage evolution, NOT direct physical seismicity change."
            if has_isc_lag
            else "Historical catalogue window; temporal Mc reflects station geometry and magnitude "
            "scale homogeneity rather than physical seismicity rate change."
        )
        for est_name in estimators:
            if est_name == "MAXC":
                res = estimate_mc_maxc(
                    mags, acquisition_floor=acquisition_floor, min_sample=min_sample
                )
            elif est_name == "GFT_90":
                res = estimate_mc_gft(
                    mags,
                    acquisition_floor=acquisition_floor,
                    confidence_level=90,
                    min_sample=min_sample,
                )
            else:
                res = estimate_mc_mbs(
                    mags, acquisition_floor=acquisition_floor, min_sample=min_sample
                )
            wid = uuid5(
                _EQ_BE2_NS,
                f"temporal_mc:{analysis_run_id}:{w_start.isoformat()}:{w_end.isoformat()}:{est_name}",
            )
            out_chk = sha256(
                f"{wid}:{res.estimated_mc}:{res.method_validity}:{len(mags)}".encode(
                    "utf-8"
                )
            ).hexdigest()
            out.append(
                TemporalCompletenessWindowRecord(
                    window_id=wid,
                    analysis_run_id=analysis_run_id,
                    snapshot_label=snapshot_label,
                    aoi_code=aoi_code,
                    magnitude_type_group=magnitude_type_group,
                    window_start=w_start,
                    window_end=w_end,
                    is_overlapping=is_overlapping,
                    estimator=est_name,
                    sample_count=len(mags),
                    estimated_mc=res.estimated_mc,
                    uncertainty_mc=res.uncertainty_mc,
                    validity_status=res.method_validity,
                    coverage_limitation=limitation,
                    input_checksum=in_chk,
                    output_checksum=out_chk,
                )
            )
    return out


def persist_temporal_completeness_windows(
    conn: Connection, records: list[TemporalCompletenessWindowRecord]
) -> dict[str, int]:
    inserted = 0
    replayed = 0
    for rec in records:
        exists = conn.execute(
            text(
                "SELECT 1 FROM science.earthquake_temporal_completeness_windows WHERE id = :id"
            ),
            {"id": rec.window_id},
        ).scalar()
        if exists is not None:
            replayed += 1
            continue
        conn.execute(
            text(
                """
                INSERT INTO science.earthquake_temporal_completeness_windows (
                    id, analysis_run_id, snapshot_label, aoi_code, magnitude_type_group,
                    window_start, window_end, window_convention, is_overlapping,
                    estimator, sample_count, estimated_mc, uncertainty_mc,
                    validity_status, coverage_limitation, window_payload,
                    input_checksum, output_checksum, research_only, official_warning,
                    official_early_warning, as_of_eligible
                ) VALUES (
                    :id, :analysis_run_id, :snapshot_label, :aoi_code, :mag_group,
                    :w_start, :w_end, :w_conv, :is_ov, :est, :sample_count,
                    :est_mc, :unc_mc, :validity, :limitation, CAST(:payload AS jsonb),
                    :in_chk, :out_chk, true, false, false, false
                )
                """
            ),
            {
                "id": rec.window_id,
                "analysis_run_id": rec.analysis_run_id,
                "snapshot_label": rec.snapshot_label,
                "aoi_code": rec.aoi_code,
                "mag_group": rec.magnitude_type_group,
                "w_start": rec.window_start,
                "w_end": rec.window_end,
                "w_conv": rec.window_convention,
                "is_ov": rec.is_overlapping,
                "est": rec.estimator,
                "sample_count": rec.sample_count,
                "est_mc": rec.estimated_mc,
                "unc_mc": rec.uncertainty_mc,
                "validity": rec.validity_status,
                "limitation": rec.coverage_limitation,
                "payload": rec.model_dump_json(),
                "in_chk": rec.input_checksum,
                "out_chk": rec.output_checksum,
            },
        )
        inserted += 1
    return {"inserted": inserted, "replayed": replayed}


# ---------------------------------------------------------------------------
# 4. Exact vs Approximate HDBSCAN Benchmark & Second Fault Null Model
# ---------------------------------------------------------------------------


def run_hdbscan_exact_vs_approx_benchmark(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    min_cluster_size: int = 10,
    min_samples: int = 5,
) -> dict[str, Any]:
    """Compare Exact Prim MST vs Approximate Sparse KNN-MST HDBSCAN on identical events."""
    exact_run = run_hdbscan(
        events,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        force_approximate=False,
    )
    approx_run = run_hdbscan(
        events,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        force_approximate=True,
    )
    ex_map = {m.event_id: m.cluster_label for m in exact_run.memberships}
    ap_map = {m.event_id: m.cluster_label for m in approx_run.memberships}
    shared_ids = sorted(set(ex_map) & set(ap_map))
    ex_labels = [ex_map[i] for i in shared_ids]
    ap_labels = [ap_map[i] for i in shared_ids]
    return {
        "benchmark_sample_size": len(shared_ids),
        "exact_run_id": str(exact_run.run_id),
        "approx_run_id": str(approx_run.run_id),
        "exact_mode": exact_run.configuration.approximation_status,
        "approx_mode": approx_run.configuration.approximation_status,
        "exact_clusters": exact_run.cluster_count,
        "approx_clusters": approx_run.cluster_count,
        "exact_noise_ratio": exact_run.noise_ratio,
        "approx_noise_ratio": approx_run.noise_ratio,
        "ari": round(adjusted_rand_index(ex_labels, ap_labels), 4),
        "ami": round(adjusted_mutual_information(ex_labels, ap_labels), 4),
        "exact_runtime_s": exact_run.runtime_seconds,
        "approx_runtime_s": approx_run.runtime_seconds,
        "exact_peak_ram_mib": exact_run.peak_ram_mib,
        "approx_peak_ram_mib": approx_run.peak_ram_mib,
    }


def compute_homogeneous_poisson_fault_null(
    clustering_run: Any,
    event_fault_distances_km: dict[str, float],
    fault_index: FaultProximityIndex,
    *,
    aoi_code: str,
    fault_snapshot_label: str,
    n_null_points: int = 2000,
    permutations: int = 199,
    random_seed: int = 20261203,
) -> FaultClusterAssociationStudy:
    """Second independent EQ-H3 null model: area-uniform Homogeneous Spatial Poisson inside AOI."""
    bbox = AOI_BY_KEY[aoi_code].bounds_wgs84
    rng = np.random.default_rng(random_seed)
    # Spherical area-uniform latitude sampling: sin(lat) ~ Uniform(sin(south), sin(north))
    sin_s = math.sin(math.radians(bbox.south))
    sin_n = math.sin(math.radians(bbox.north))
    null_lats = np.degrees(np.arcsin(rng.uniform(sin_s, sin_n, size=n_null_points)))
    null_lons = rng.uniform(bbox.west, bbox.east, size=n_null_points)

    null_dists: list[float] = []
    for idx in range(n_null_points):
        prox = fault_index.compute_proximity(
            event_id=f"null-poisson-{idx}",
            latitude=float(null_lats[idx]),
            longitude=float(null_lons[idx]),
            depth_km=None,
        )
        if prox.distance_km is not None:
            null_dists.append(float(prox.distance_km))

    return evaluate_fault_cluster_association(
        clustering_run,
        event_fault_distances_km,
        fault_snapshot_label=fault_snapshot_label,
        null_point_distances_km=null_dists,
        null_model_type="HOMOGENEOUS_SPATIAL_POISSON",
        permutations=permutations,
        random_seed=random_seed,
    )


# ---------------------------------------------------------------------------
# 5. Aftershock Sequence Members & Observed Aftershock Time Series
# ---------------------------------------------------------------------------


class SequenceMemberRecord(Contract):
    member_id: UUID
    sequence_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    canonical_event_id: UUID
    mainshock_event_id: StrictStr
    origin_time: datetime
    elapsed_days: ScientificNumber = Field(gt=0.0)
    latitude: ScientificNumber
    longitude: ScientificNumber
    depth_km: ScientificNumber | None = None
    depth_fixed: StrictBool | None = None
    magnitude: ScientificNumber | None = None
    magnitude_type: StrictStr | None = None
    magnitude_family: StrictStr
    distance_from_mainshock_km: ScientificNumber = Field(ge=0.0)
    eligibility_status: Literal[
        "ELIGIBLE", "EXCLUDED_BELOW_MC", "EXCLUDED_MISSING_MAGNITUDE"
    ]
    exclusion_reason: StrictStr | None = None
    source_rights: StrictStr = "LOCAL_RESEARCH_ONLY"


class ObservedAftershockBin(Contract):
    bin_index: StrictInt = Field(ge=0)
    bin_start_days: ScientificNumber = Field(ge=0.0)
    bin_end_days: ScientificNumber = Field(gt=0.0)
    bin_start_utc: datetime
    bin_end_utc: datetime
    exposure_duration_days: ScientificNumber = Field(gt=0.0)
    event_count: StrictInt = Field(ge=0)
    observed_rate_per_day: ScientificNumber = Field(ge=0.0)
    zero_event_note: StrictStr | None = None


class ObservedAftershockSeriesRecord(Contract):
    series_id: UUID
    sequence_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    mainshock_origin_time: datetime
    magnitude_threshold: ScientificNumber
    bin_granularity: Literal["DAILY_1D", "SIX_HOUR_6H", "THREE_DAY_3D"]
    window_start_days: ScientificNumber
    window_end_days: ScientificNumber
    total_eligible_events: StrictInt = Field(ge=0)
    bins: tuple[ObservedAftershockBin, ...]
    input_checksum: StrictStr
    output_checksum: StrictStr


def build_sequence_members_and_observed_series(
    sequence: EarthquakeSequence,
    pool: list[AnalysisEvent],
    *,
    bin_granularity: Literal["DAILY_1D", "SIX_HOUR_6H", "THREE_DAY_3D"] = "DAILY_1D",
) -> tuple[list[SequenceMemberRecord], ObservedAftershockSeriesRecord]:
    """Extract verified sequence member records (excluding mainshock) and observed histogram."""
    ms_time = sequence.mainshock_origin_time
    seq_end = ms_time + timedelta(days=float(sequence.temporal_window_days))
    ms_lat = float(sequence.mainshock_latitude)
    ms_lon = float(sequence.mainshock_longitude)
    rad_km = float(sequence.spatial_radius_km)
    mc_thr = float(sequence.mc_threshold)

    members: list[SequenceMemberRecord] = []
    seen_ids: set[str] = set()
    for ev in sorted(pool, key=lambda e: (e.origin_time, e.event_id)):
        if ev.event_id == sequence.mainshock_event_id or ev.event_id in seen_ids:
            continue
        if not (ms_time < ev.origin_time <= seq_end):
            continue
        d_km = haversine_km_scalar(
            ms_lat, ms_lon, float(ev.latitude), float(ev.longitude)
        )
        if d_km > rad_km:
            continue
        seen_ids.add(ev.event_id)
        dt_days = (ev.origin_time - ms_time).total_seconds() / 86400.0
        if ev.magnitude is None:
            elig_status: Literal[
                "ELIGIBLE", "EXCLUDED_BELOW_MC", "EXCLUDED_MISSING_MAGNITUDE"
            ] = "EXCLUDED_MISSING_MAGNITUDE"
            excl_reason: str | None = "magnitude_missing"
        elif float(ev.magnitude) < mc_thr - 1e-9:
            elig_status = "EXCLUDED_BELOW_MC"
            excl_reason = f"magnitude_{ev.magnitude}_below_mc_{mc_thr}"
        else:
            elig_status = "ELIGIBLE"
            excl_reason = None

        cid = UUID(ev.event_id)
        mid = uuid5(_EQ_BE2_NS, f"seq_member:{sequence.sequence_id}:{cid}")
        members.append(
            SequenceMemberRecord(
                member_id=mid,
                sequence_id=sequence.sequence_id,
                sequence_key=sequence.sequence_key,
                snapshot_label=sequence.snapshot_label,
                canonical_event_id=cid,
                mainshock_event_id=sequence.mainshock_event_id,
                origin_time=ev.origin_time,
                elapsed_days=round(dt_days, 6),
                latitude=round(float(ev.latitude), 5),
                longitude=round(float(ev.longitude), 5),
                depth_km=round(float(ev.depth_km), 3)
                if ev.depth_km is not None
                else None,
                depth_fixed=ev.depth_fixed,
                magnitude=round(float(ev.magnitude), 3)
                if ev.magnitude is not None
                else None,
                magnitude_type=ev.magnitude_type,
                magnitude_family=normalize_magnitude_family(ev.magnitude_type),
                distance_from_mainshock_km=round(d_km, 4),
                eligibility_status=elig_status,
                exclusion_reason=excl_reason,
            )
        )

    # Observed histogram over eligible members only
    if bin_granularity == "DAILY_1D":
        step_days = 1.0
        w_end = float(sequence.temporal_window_days)
    elif bin_granularity == "THREE_DAY_3D":
        step_days = 3.0
        w_end = float(sequence.temporal_window_days)
    else:
        step_days = 0.25
        w_end = min(14.0, float(sequence.temporal_window_days))

    n_bins = max(1, int(math.ceil(w_end / step_days - 1e-9)))
    counts = [0] * n_bins
    eligible_members = [m for m in members if m.eligibility_status == "ELIGIBLE"]
    for m in eligible_members:
        dt = float(m.elapsed_days)
        if dt > w_end + 1e-9:
            continue
        # Half-open [b_start, b_end) except final bin includes exact right endpoint w_end
        idx = min(n_bins - 1, max(0, int(math.floor(dt / step_days))))
        counts[idx] += 1

    bins: list[ObservedAftershockBin] = []
    for idx in range(n_bins):
        b_start = round(idx * step_days, 6)
        b_end = round(min(w_end, (idx + 1) * step_days), 6)
        dur = max(b_end - b_start, 1e-6)
        cnt = counts[idx]
        bins.append(
            ObservedAftershockBin(
                bin_index=idx,
                bin_start_days=b_start,
                bin_end_days=b_end,
                bin_start_utc=ms_time + timedelta(days=b_start),
                bin_end_utc=ms_time + timedelta(days=b_end),
                exposure_duration_days=round(dur, 6),
                event_count=cnt,
                observed_rate_per_day=round(cnt / dur, 4),
                zero_event_note=(
                    "ZERO_OBSERVED_EVENTS_NOT_ABSENCE_OF_SEISMICITY"
                    if cnt == 0
                    else None
                ),
            )
        )

    total_in_window = sum(b.event_count for b in bins)
    series_id = uuid5(
        _EQ_BE2_NS, f"obs_series:{sequence.sequence_id}:{bin_granularity}"
    )
    in_chk = sequence.input_checksum
    out_chk = sha256(
        json.dumps([b.event_count for b in bins], separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    series = ObservedAftershockSeriesRecord(
        series_id=series_id,
        sequence_id=sequence.sequence_id,
        sequence_key=sequence.sequence_key,
        snapshot_label=sequence.snapshot_label,
        mainshock_origin_time=ms_time,
        magnitude_threshold=mc_thr,
        bin_granularity=bin_granularity,
        window_start_days=0.0,
        window_end_days=w_end,
        total_eligible_events=total_in_window,
        bins=tuple(bins),
        input_checksum=in_chk,
        output_checksum=out_chk,
    )
    return members, series


def persist_sequence_members(
    conn: Connection, members: list[SequenceMemberRecord]
) -> dict[str, int]:
    inserted = 0
    replayed = 0
    for m in members:
        exists = conn.execute(
            text(
                "SELECT 1 FROM science.earthquake_sequence_members "
                "WHERE sequence_id = :sid AND canonical_event_id = :cid"
            ),
            {"sid": m.sequence_id, "cid": m.canonical_event_id},
        ).scalar()
        if exists is not None:
            replayed += 1
            continue
        conn.execute(
            text(
                """
                INSERT INTO science.earthquake_sequence_members (
                    id, sequence_id, sequence_key, snapshot_label, canonical_event_id,
                    mainshock_event_id, origin_time, elapsed_days, latitude, longitude,
                    depth_km, depth_fixed, magnitude, magnitude_type, magnitude_family,
                    distance_from_mainshock_km, eligibility_status, exclusion_reason,
                    source_rights, research_only, official_warning,
                    official_early_warning, as_of_eligible
                ) VALUES (
                    :id, :sequence_id, :sequence_key, :snapshot_label, :canonical_event_id,
                    :mainshock_event_id, :origin_time, :elapsed_days, :latitude, :longitude,
                    :depth_km, :depth_fixed, :magnitude, :magnitude_type, :magnitude_family,
                    :distance_km, :eligibility_status, :exclusion_reason,
                    :source_rights, true, false, false, false
                )
                """
            ),
            {
                "id": m.member_id,
                "sequence_id": m.sequence_id,
                "sequence_key": m.sequence_key,
                "snapshot_label": m.snapshot_label,
                "canonical_event_id": m.canonical_event_id,
                "mainshock_event_id": m.mainshock_event_id,
                "origin_time": m.origin_time,
                "elapsed_days": m.elapsed_days,
                "latitude": m.latitude,
                "longitude": m.longitude,
                "depth_km": m.depth_km,
                "depth_fixed": m.depth_fixed,
                "magnitude": m.magnitude,
                "magnitude_type": m.magnitude_type,
                "magnitude_family": m.magnitude_family,
                "distance_km": m.distance_from_mainshock_km,
                "eligibility_status": m.eligibility_status,
                "exclusion_reason": m.exclusion_reason,
                "source_rights": m.source_rights,
            },
        )
        inserted += 1
    return {"inserted": inserted, "replayed": replayed}


def persist_observed_aftershock_series(
    conn: Connection, series: ObservedAftershockSeriesRecord
) -> dict[str, Any]:
    exists = conn.execute(
        text(
            "SELECT 1 FROM science.earthquake_observed_aftershock_series "
            "WHERE sequence_id = :sid AND bin_granularity = :gran"
        ),
        {"sid": series.sequence_id, "gran": series.bin_granularity},
    ).scalar()
    if exists is not None:
        return {"series_id": str(series.series_id), "replayed": True}

    conn.execute(
        text(
            """
            INSERT INTO science.earthquake_observed_aftershock_series (
                id, sequence_id, sequence_key, snapshot_label, mainshock_origin_time,
                magnitude_threshold, bin_granularity, window_start_days, window_end_days,
                total_eligible_events, bins_payload, input_checksum, output_checksum,
                research_only, official_warning, official_early_warning, as_of_eligible
            ) VALUES (
                :id, :sequence_id, :sequence_key, :snapshot_label, :ms_time,
                :mc_thr, :gran, :w_start, :w_end, :total_elig,
                CAST(:bins AS jsonb), :in_chk, :out_chk, true, false, false, false
            )
            """
        ),
        {
            "id": series.series_id,
            "sequence_id": series.sequence_id,
            "sequence_key": series.sequence_key,
            "snapshot_label": series.snapshot_label,
            "ms_time": series.mainshock_origin_time,
            "mc_thr": series.magnitude_threshold,
            "gran": series.bin_granularity,
            "w_start": series.window_start_days,
            "w_end": series.window_end_days,
            "total_elig": series.total_eligible_events,
            "bins": json.dumps([b.model_dump(mode="json") for b in series.bins]),
            "in_chk": series.input_checksum,
            "out_chk": series.output_checksum,
        },
    )
    return {"series_id": str(series.series_id), "replayed": False}
