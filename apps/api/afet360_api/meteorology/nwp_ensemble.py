"""MET-8 Türkiye Numerical Weather Prediction (NWP) & Ensemble Research Engine.

Strict scientific boundaries enforced:
- Reanalysis, analysis (f000), hindcast, archived forecast, and operational forecast are distinct;
  f000 analysis is NEVER treated as an independent ground observation.
- ForecastTemporalEnvelope enforces init + lead == valid_time, UTC awareness, and fail-closed
  strict as-of eligibility (S3/HTTP Last-Modified alone != verified historical first-publication).
- Partial ensemble subsets (e.g., 6/31 or 8/31) are NEVER labeled FULL_ENSEMBLE; missing members
  are NEVER zero-filled or fabricated.
- Raw ensemble exceedance fraction (exceeding / valid_members) is NEVER a calibrated probability.
- Precipitation exceedance requires explicit accumulation duration; sustained wind != gust.
- MODEL_NOT_TRAINED, NOT_MODEL_READY, forecast_active=false, official_warning=false preserved.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text

MET8_ENGINE_VERSION: str = "met8.nwp_ensemble.v1"
MET8_ENSEMBLE_POLICY_VERSION: str = "met8.ensemble_stats.v1"
MET8_STRICT_AS_OF_VERSION: str = "met8.strict_as_of.v1"


# ---------------------------------------------------------------------------
# 1. NWP Scientific Taxonomy (24 Distinct Concepts)
# ---------------------------------------------------------------------------


class NwpConcept(StrEnum):
    ATMOSPHERIC_ANALYSIS = "ATMOSPHERIC_ANALYSIS"
    REANALYSIS = "REANALYSIS"
    DETERMINISTIC_FORECAST = "DETERMINISTIC_FORECAST"
    ENSEMBLE_FORECAST = "ENSEMBLE_FORECAST"
    ENSEMBLE_CONTROL_MEMBER = "ENSEMBLE_CONTROL_MEMBER"
    PERTURBED_ENSEMBLE_MEMBER = "PERTURBED_ENSEMBLE_MEMBER"
    FORECAST_RUN = "FORECAST_RUN"
    FORECAST_CYCLE = "FORECAST_CYCLE"
    INITIALIZATION_TIME = "INITIALIZATION_TIME"
    FORECAST_ISSUE_TIME = "FORECAST_ISSUE_TIME"
    PUBLICATION_EVIDENCE = "PUBLICATION_EVIDENCE"
    FORECAST_VALID_TIME = "FORECAST_VALID_TIME"
    FORECAST_LEAD_TIME = "FORECAST_LEAD_TIME"
    FORECAST_STEP = "FORECAST_STEP"
    ACCUMULATION_INTERVAL = "ACCUMULATION_INTERVAL"
    FORECAST_REVISION = "FORECAST_REVISION"
    FORECAST_RETRIEVAL = "FORECAST_RETRIEVAL"
    RESEARCH_DECISION_CUTOFF = "RESEARCH_DECISION_CUTOFF"
    FORECAST_REPLAY = "FORECAST_REPLAY"
    FORECAST_VERIFICATION = "FORECAST_VERIFICATION"
    RAW_ENSEMBLE_EXCEEDANCE_FRACTION = "RAW_ENSEMBLE_EXCEEDANCE_FRACTION"
    CALIBRATED_PROBABILITY = "CALIBRATED_PROBABILITY"
    RESEARCH_ADVISORY = "RESEARCH_ADVISORY"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"


class NwpConceptDefinition(Contract):
    concept: NwpConcept
    category: Literal[
        "MODEL_PRODUCT",
        "TEMPORAL_PROVENANCE",
        "ENSEMBLE_STATISTICS",
        "VERIFICATION_DECISION",
    ]
    is_independent_observation: bool = False
    is_official_warning: bool = False
    scientific_boundary: Text


MET8_NWP_CONCEPT_REGISTRY: tuple[NwpConceptDefinition, ...] = (
    NwpConceptDefinition(
        concept=NwpConcept.ATMOSPHERIC_ANALYSIS,
        category="MODEL_PRODUCT",
        scientific_boundary="Initial state (f000) blending model background & observations; NOT an independent observation.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.REANALYSIS,
        category="MODEL_PRODUCT",
        scientific_boundary="Retrospective consistent assimilation (e.g., ERA5); NOT an operational forecast.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.DETERMINISTIC_FORECAST,
        category="MODEL_PRODUCT",
        scientific_boundary="Single trajectory forecast run without initial-condition perturbation spread.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.ENSEMBLE_FORECAST,
        category="MODEL_PRODUCT",
        scientific_boundary="Multi-member forecast quantifying initial-condition/stochastic-physics spread.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.ENSEMBLE_CONTROL_MEMBER,
        category="ENSEMBLE_STATISTICS",
        scientific_boundary="Unperturbed ensemble member (e.g., gec00); distinct from high-res deterministic run.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.PERTURBED_ENSEMBLE_MEMBER,
        category="ENSEMBLE_STATISTICS",
        scientific_boundary="Perturbed ensemble trajectory (e.g., gep01..gep30); missing members never fabricated.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_RUN,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Single model execution identified by model, version, and initialization time.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_CYCLE,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Synoptic run cycle (00Z/06Z/12Z/18Z); different leads publish at different times.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.INITIALIZATION_TIME,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Reference analysis time t0; ALWAYS earlier than issue/publication time.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_ISSUE_TIME,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Time forecast product is officially issued/disseminated; distinct from t0.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.PUBLICATION_EVIDENCE,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Auditable proof of when an asset became available; S3 Last-Modified != first publication.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_VALID_TIME,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Target physical time valid_time = init_time + lead_time.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_LEAD_TIME,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Duration from initialization to valid time; negative lead forbidden.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_STEP,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Dissemination step (e.g., f012, f024) with variable-specific accumulation semantics.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.ACCUMULATION_INTERVAL,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Explicit [start, end] window for accumulated flux/precip; never diff across runs.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_REVISION,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Upstream object revision/ETag; archive overwrites can invalidate naive as-of.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_RETRIEVAL,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Timestamp when AFET360 downloaded the asset; NEVER substituted for publication time.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.RESEARCH_DECISION_CUTOFF,
        category="TEMPORAL_PROVENANCE",
        scientific_boundary="Timezone-aware UTC cutoff for leakage-free historical replay.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_REPLAY,
        category="VERIFICATION_DECISION",
        scientific_boundary="Reconstructing strictly available forecasts at cutoff; fail-closed without proof.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.FORECAST_VERIFICATION,
        category="VERIFICATION_DECISION",
        scientific_boundary="Comparing forecasts against independent observations (MET-9 scope; NOT fabricated here).",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.RAW_ENSEMBLE_EXCEEDANCE_FRACTION,
        category="ENSEMBLE_STATISTICS",
        scientific_boundary="Uncalibrated ratio (exceeding_members / valid_members); NOT calibrated hazard probability.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.CALIBRATED_PROBABILITY,
        category="VERIFICATION_DECISION",
        scientific_boundary="Out-of-sample calibrated probability requiring MET-9 verification; currently NOT_CALIBRATED.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.RESEARCH_ADVISORY,
        category="VERIFICATION_DECISION",
        scientific_boundary="Internal research diagnostic only; forecast_active=false.",
    ),
    NwpConceptDefinition(
        concept=NwpConcept.OFFICIAL_WARNING,
        category="VERIFICATION_DECISION",
        is_official_warning=True,
        scientific_boundary="Exclusively issued by MGM/AFAD; AFET360 never issues official weather warnings.",
    ),
)


# ---------------------------------------------------------------------------
# 2. NWP Source Registry & Native Grid Definitions
# ---------------------------------------------------------------------------


class NwpSourceSpec(Contract):
    source_id: Text
    provider: Text
    model_name: Text
    product_class: Literal[
        "DETERMINISTIC_NWP",
        "ENSEMBLE_NWP",
        "AI_NWP_DETERMINISTIC",
        "AI_NWP_ENSEMBLE",
        "SINGLE_RUN_API",
        "PREVIOUS_RUNS_API",
        "LOCAL_ARCHIVED_NWP",
    ]
    native_model_resolution: Text
    disseminated_grid_resolution: Text
    cycles_utc: Text
    forecast_horizon_hours: Annotated[StrictInt, Field(gt=0)]
    ensemble_structure: Text
    archive_availability: Text
    access_endpoint: Text
    data_license: Text
    turkiye_coverage: Text
    scientific_caveat: Text


MET8_NWP_SOURCE_REGISTRY: tuple[NwpSourceSpec, ...] = (
    NwpSourceSpec(
        source_id="noaa_gfs_0p25",
        provider="NOAA NCEP (AWS NODD)",
        model_name="NOAA GFS",
        product_class="DETERMINISTIC_NWP",
        native_model_resolution="~13 km FV3 global",
        disseminated_grid_resolution="0.25 deg x 0.25 deg regular lat/lon (1440x721)",
        cycles_utc="00/06/12/18Z",
        forecast_horizon_hours=384,
        ensemble_structure="Deterministic single run (1 member)",
        archive_availability="2021-present on AWS S3 (noaa-gfs-bdp-pds) with .idx byte-range",
        access_endpoint="https://noaa-gfs-bdp-pds.s3.amazonaws.com",
        data_license="US Government Public Domain",
        turkiye_coverage="Global (100% Türkiye; byte-range selects global GRIB2 message, not geographic subset)",
        scientific_caveat="S3 Last-Modified reflects object revision, not guaranteed original publication time.",
    ),
    NwpSourceSpec(
        source_id="noaa_gefs_0p25_0p50",
        provider="NOAA NCEP (AWS NODD)",
        model_name="NOAA GEFS",
        product_class="ENSEMBLE_NWP",
        native_model_resolution="~25 km FV3 global",
        disseminated_grid_resolution="0.25 deg (surface pgrb2s) & 0.50 deg (pgrb2a/b, 720x361)",
        cycles_utc="00/06/12/18Z",
        forecast_horizon_hours=384,
        ensemble_structure="1 control (gec00) + 30 perturbed (gep01..gep30) = 31 members",
        archive_availability="2020-09-present on AWS S3 (noaa-gefs-pds) with .idx byte-range",
        access_endpoint="https://noaa-gefs-pds.s3.amazonaws.com",
        data_license="US Government Public Domain",
        turkiye_coverage="Global (100% Türkiye)",
        scientific_caveat="Subset smoke runs (e.g., 6/31 members) are exploratory and NOT FULL_ENSEMBLE.",
    ),
    NwpSourceSpec(
        source_id="ecmwf_ifs_open_data",
        provider="ECMWF (Official + AWS/Azure/GCP mirrors)",
        model_name="ECMWF IFS Deterministic",
        product_class="DETERMINISTIC_NWP",
        native_model_resolution="~9 km TCo1279 octahedral Gaussian",
        disseminated_grid_resolution="0.10 deg (since 20 Oct 2026, -sfc/-pl split) & 0.25 deg",
        cycles_utc="00/06/12/18Z",
        forecast_horizon_hours=360,
        ensemble_structure="Deterministic high-res single run",
        archive_availability="Rolling recent window (~4 days) on data.ecmwf.int & s3://ecmwf-forecasts/",
        access_endpoint="https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com",
        data_license="CC BY 4.0",
        turkiye_coverage="Global (100% Türkiye)",
        scientific_caveat="Disseminated lat/lon grid differs from native TCo1279 grid; 0.1 deg files are ~6.25x larger.",
    ),
    NwpSourceSpec(
        source_id="ecmwf_ens_open_data",
        provider="ECMWF (Official + AWS/Azure/GCP mirrors)",
        model_name="ECMWF IFS ENS",
        product_class="ENSEMBLE_NWP",
        native_model_resolution="~9 km TCo1279",
        disseminated_grid_resolution="0.10 deg (since 20 Oct 2026) & 0.25 deg",
        cycles_utc="00/06/12/18Z",
        forecast_horizon_hours=360,
        ensemble_structure="1 control + 50 perturbed = 51 members",
        archive_availability="Rolling recent window (~4 days)",
        access_endpoint="https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com",
        data_license="CC BY 4.0",
        turkiye_coverage="Global (100% Türkiye)",
        scientific_caveat="Rolling short archive; requires prospective capture for multi-month verification.",
    ),
    NwpSourceSpec(
        source_id="ecmwf_aifs_open_data",
        provider="ECMWF",
        model_name="ECMWF AIFS & AIFS ENS",
        product_class="AI_NWP_ENSEMBLE",
        native_model_resolution="0.25 deg (~28 km) data-driven ML NWP",
        disseminated_grid_resolution="0.25 deg (remains 0.25 deg after Oct 2026 IFS 0.1 deg upgrade)",
        cycles_utc="00/06/12/18Z",
        forecast_horizon_hours=360,
        ensemble_structure="AIFS Single (1) & AIFS ENS (1 control + 50 perturbed)",
        archive_availability="Rolling recent window",
        access_endpoint="https://data.ecmwf.int/forecasts/",
        data_license="CC BY 4.0",
        turkiye_coverage="Global (100% Türkiye)",
        scientific_caveat="Data-driven ML forecast stream; 0.1 deg IFS upgrade does NOT apply to AIFS.",
    ),
    NwpSourceSpec(
        source_id="open_meteo_single_runs",
        provider="Open-Meteo",
        model_name="Upstream NWP Single Runs API",
        product_class="SINGLE_RUN_API",
        native_model_resolution="Depends on selected upstream model",
        disseminated_grid_resolution="Point interpolated + 90m DEM downscaling (unless elevation=nan)",
        cycles_utc="Model-specific run= parameter",
        forecast_horizon_hours=240,
        ensemble_structure="Single model run (distinct from Historical Forecast best_match)",
        archive_availability="2022+ (model-dependent)",
        access_endpoint="https://single-runs-api.open-meteo.com/v1/forecast",
        data_license="CC BY 4.0 (non-commercial free tier)",
        turkiye_coverage="Point queries over Türkiye",
        scientific_caveat="run= proves initialization time, NOT publication time; do NOT double-count upstream GFS/IFS.",
    ),
    NwpSourceSpec(
        source_id="open_meteo_previous_runs",
        provider="Open-Meteo",
        model_name="Upstream NWP Previous Runs API",
        product_class="PREVIOUS_RUNS_API",
        native_model_resolution="Depends on selected upstream model",
        disseminated_grid_resolution="Point interpolated + 90m DEM downscaling",
        cycles_utc="Fixed lead-time offset (previous_day1..7)",
        forecast_horizon_hours=168,
        ensemble_structure="Deterministic lead-offset series",
        archive_availability="2024+",
        access_endpoint="https://previous-runs-api.open-meteo.com/v1/forecast",
        data_license="CC BY 4.0",
        turkiye_coverage="Point queries over Türkiye",
        scientific_caveat="Distinct from Historical Weather (reanalysis) and Historical Forecast (best_match).",
    ),
    NwpSourceSpec(
        source_id="wildfire_wf4a_gfs_archive",
        provider="AFET360 Local WF-4A Archive (NOAA GFS 0.25 deg)",
        model_name="NOAA GFS 0.25 deg (Muğla Subset)",
        product_class="LOCAL_ARCHIVED_NWP",
        native_model_resolution="~13 km FV3",
        disseminated_grid_resolution="0.25 deg (96-cell Muğla AOI subset)",
        cycles_utc="00Z (f012/f030/f054/f078)",
        forecast_horizon_hours=78,
        ensemble_structure="Deterministic (990/990 days 2021-2025 May-Oct)",
        archive_availability="Local verified WF-4A archive (read-only reuse)",
        access_endpoint="Local .local/research/wildfire/",
        data_license="US Government Public Domain",
        turkiye_coverage="Muğla AOI ONLY (NOT national Türkiye coverage!)",
        scientific_caveat="WF-4A strict_as_of_eligible_count=0 strictly preserved; never reclassified as national GFS.",
    ),
)


class NativeGridDefinition(Contract):
    grid_id: Text
    model_or_product: Text
    crs: Text = "EPSG:4326"
    resolution_deg: FiniteFloat
    longitude_convention: Literal["0_TO_360", "-180_TO_180"]
    latitude_ordering: Literal["NORTH_TO_SOUTH", "SOUTH_TO_NORTH"]
    cell_center_aligned: bool = True
    global_width: Annotated[StrictInt, Field(gt=0)]
    global_height: Annotated[StrictInt, Field(gt=0)]
    turkiye_bbox_note: Text


MET8_NATIVE_GRID_REGISTRY: tuple[NativeGridDefinition, ...] = (
    NativeGridDefinition(
        grid_id="gfs_0p25_latlon",
        model_or_product="NOAA GFS 0.25 deg",
        resolution_deg=0.25,
        longitude_convention="0_TO_360",
        latitude_ordering="NORTH_TO_SOUTH",
        global_width=1440,
        global_height=721,
        turkiye_bbox_note="Distinct from ERA5 1,467-cell mask; exact alignment verified at decode.",
    ),
    NativeGridDefinition(
        grid_id="gefs_0p50_latlon",
        model_or_product="NOAA GEFS 0.50 deg (pgrb2a/b)",
        resolution_deg=0.50,
        longitude_convention="0_TO_360",
        latitude_ordering="NORTH_TO_SOUTH",
        global_width=720,
        global_height=361,
        turkiye_bbox_note="Coarser 0.50 deg pressure/surface ensemble grid.",
    ),
    NativeGridDefinition(
        grid_id="gefs_0p25_latlon",
        model_or_product="NOAA GEFS 0.25 deg (pgrb2s)",
        resolution_deg=0.25,
        longitude_convention="0_TO_360",
        latitude_ordering="NORTH_TO_SOUTH",
        global_width=1440,
        global_height=721,
        turkiye_bbox_note="0.25 deg surface ensemble grid.",
    ),
    NativeGridDefinition(
        grid_id="ecmwf_ifs_0p10_latlon",
        model_or_product="ECMWF IFS/ENS 0.10 deg (post-20 Oct 2026)",
        resolution_deg=0.10,
        longitude_convention="-180_TO_180",
        latitude_ordering="NORTH_TO_SOUTH",
        global_width=3600,
        global_height=1801,
        turkiye_bbox_note="Interpolated dissemination grid from native TCo1279.",
    ),
    NativeGridDefinition(
        grid_id="era5_0p25_latlon",
        model_or_product="ECMWF ERA5 0.25 deg (MET-3 reference)",
        resolution_deg=0.25,
        longitude_convention="-180_TO_180",
        latitude_ordering="NORTH_TO_SOUTH",
        global_width=1440,
        global_height=721,
        turkiye_bbox_note="1,467 native Türkiye cells; NEVER assumed identical to GFS/ECMWF without verification.",
    ),
)


# ---------------------------------------------------------------------------
# 3. Forecast Temporal Envelope & Fail-Closed Strict As-Of Engine
# ---------------------------------------------------------------------------


class PublicationEvidenceType(StrEnum):
    VERIFIED_PROVIDER_FIRST_PUBLICATION = "VERIFIED_PROVIDER_FIRST_PUBLICATION"
    OBSERVED_AVAILABLE_AT = "OBSERVED_AVAILABLE_AT"
    OBJECT_REVISION_LAST_MODIFIED = "OBJECT_REVISION_LAST_MODIFIED"
    PROVIDER_PUBLICATION_SCHEDULE = "PROVIDER_PUBLICATION_SCHEDULE"
    ESTIMATED_PUBLICATION_TIME = "ESTIMATED_PUBLICATION_TIME"
    RETRIEVED_AT_ONLY = "RETRIEVED_AT_ONLY"
    UNKNOWN_PUBLICATION_EVIDENCE = "UNKNOWN_PUBLICATION_EVIDENCE"


STRICT_AS_OF_PERMITTED_EVIDENCE: frozenset[PublicationEvidenceType] = frozenset(
    {
        PublicationEvidenceType.VERIFIED_PROVIDER_FIRST_PUBLICATION,
        PublicationEvidenceType.OBSERVED_AVAILABLE_AT,
    }
)


class ForecastTemporalEnvelopeV2(Contract):
    """Strict forecast temporal envelope enforcing init + lead == valid and fail-closed as-of."""

    forecast_run_id: Text
    model_id: Text
    model_version: Text = "UNKNOWN"
    initialization_time_utc: datetime
    issue_time_utc: datetime | None = None
    publication_time_utc: datetime | None = None
    publication_evidence_type: PublicationEvidenceType
    publication_evidence_source: Text
    valid_time_utc: datetime
    lead_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    retrieved_at_utc: datetime
    archive_object_revision: Text | None = None
    decision_cutoff_utc: datetime | None = None
    strict_as_of_eligible: bool = False
    availability_status: Literal[
        "STRICT_AS_OF_ELIGIBLE",
        "BLOCKED_AFTER_CUTOFF",
        "BLOCKED_UNVERIFIED_PUBLICATION_EVIDENCE",
        "BLOCKED_MISSING_CUTOFF",
    ]
    scientific_note: Text


def build_forecast_temporal_envelope(
    *,
    forecast_run_id: str,
    model_id: str,
    initialization_time_utc: datetime,
    valid_time_utc: datetime,
    lead_hours: float,
    retrieved_at_utc: datetime,
    publication_evidence_type: PublicationEvidenceType,
    publication_evidence_source: str,
    model_version: str = "UNKNOWN",
    issue_time_utc: datetime | None = None,
    publication_time_utc: datetime | None = None,
    archive_object_revision: str | None = None,
    decision_cutoff_utc: datetime | None = None,
) -> ForecastTemporalEnvelopeV2:
    """Validate forecast temporal invariants and compute fail-closed strict as-of eligibility."""
    for name, dt in (
        ("initialization_time_utc", initialization_time_utc),
        ("valid_time_utc", valid_time_utc),
        ("retrieved_at_utc", retrieved_at_utc),
        ("issue_time_utc", issue_time_utc),
        ("publication_time_utc", publication_time_utc),
        ("decision_cutoff_utc", decision_cutoff_utc),
    ):
        if dt is not None and (dt.tzinfo is None or dt.utcoffset() is None):
            raise ValueError(f"{name} must be timezone-aware UTC: {dt}")

    if not math.isfinite(lead_hours) or lead_hours < 0.0:
        raise ValueError(f"lead_hours must be finite and >= 0: {lead_hours}")

    expected_valid = initialization_time_utc + timedelta(hours=lead_hours)
    if abs((valid_time_utc - expected_valid).total_seconds()) > 1.0:
        raise ValueError(
            f"Temporal mismatch: valid_time ({valid_time_utc.isoformat()}) != "
            f"init ({initialization_time_utc.isoformat()}) + {lead_hours}h"
        )

    if (
        publication_time_utc is not None
        and publication_time_utc < initialization_time_utc
    ):
        raise ValueError("publication_time_utc cannot precede initialization_time_utc")

    if decision_cutoff_utc is None:
        return ForecastTemporalEnvelopeV2(
            forecast_run_id=forecast_run_id,
            model_id=model_id,
            model_version=model_version,
            initialization_time_utc=initialization_time_utc.astimezone(timezone.utc),
            issue_time_utc=issue_time_utc.astimezone(timezone.utc)
            if issue_time_utc
            else None,
            publication_time_utc=publication_time_utc.astimezone(timezone.utc)
            if publication_time_utc
            else None,
            publication_evidence_type=publication_evidence_type,
            publication_evidence_source=publication_evidence_source,
            valid_time_utc=valid_time_utc.astimezone(timezone.utc),
            lead_hours=lead_hours,
            retrieved_at_utc=retrieved_at_utc.astimezone(timezone.utc),
            archive_object_revision=archive_object_revision,
            decision_cutoff_utc=None,
            strict_as_of_eligible=False,
            availability_status="BLOCKED_MISSING_CUTOFF",
            scientific_note="No decision_cutoff_utc supplied; strict_as_of_eligible fails closed (false).",
        )

    if (
        publication_evidence_type not in STRICT_AS_OF_PERMITTED_EVIDENCE
        or publication_time_utc is None
    ):
        return ForecastTemporalEnvelopeV2(
            forecast_run_id=forecast_run_id,
            model_id=model_id,
            model_version=model_version,
            initialization_time_utc=initialization_time_utc.astimezone(timezone.utc),
            issue_time_utc=issue_time_utc.astimezone(timezone.utc)
            if issue_time_utc
            else None,
            publication_time_utc=publication_time_utc.astimezone(timezone.utc)
            if publication_time_utc
            else None,
            publication_evidence_type=publication_evidence_type,
            publication_evidence_source=publication_evidence_source,
            valid_time_utc=valid_time_utc.astimezone(timezone.utc),
            lead_hours=lead_hours,
            retrieved_at_utc=retrieved_at_utc.astimezone(timezone.utc),
            archive_object_revision=archive_object_revision,
            decision_cutoff_utc=decision_cutoff_utc.astimezone(timezone.utc),
            strict_as_of_eligible=False,
            availability_status="BLOCKED_UNVERIFIED_PUBLICATION_EVIDENCE",
            scientific_note=(
                f"Evidence type {publication_evidence_type.value} is NOT verified first-publication "
                "or prospective observed-available proof; strict_as_of_eligible=false."
            ),
        )

    if publication_time_utc <= decision_cutoff_utc:
        return ForecastTemporalEnvelopeV2(
            forecast_run_id=forecast_run_id,
            model_id=model_id,
            model_version=model_version,
            initialization_time_utc=initialization_time_utc.astimezone(timezone.utc),
            issue_time_utc=issue_time_utc.astimezone(timezone.utc)
            if issue_time_utc
            else None,
            publication_time_utc=publication_time_utc.astimezone(timezone.utc),
            publication_evidence_type=publication_evidence_type,
            publication_evidence_source=publication_evidence_source,
            valid_time_utc=valid_time_utc.astimezone(timezone.utc),
            lead_hours=lead_hours,
            retrieved_at_utc=retrieved_at_utc.astimezone(timezone.utc),
            archive_object_revision=archive_object_revision,
            decision_cutoff_utc=decision_cutoff_utc.astimezone(timezone.utc),
            strict_as_of_eligible=True,
            availability_status="STRICT_AS_OF_ELIGIBLE",
            scientific_note="Verified publication/availability evidence <= decision cutoff.",
        )

    return ForecastTemporalEnvelopeV2(
        forecast_run_id=forecast_run_id,
        model_id=model_id,
        model_version=model_version,
        initialization_time_utc=initialization_time_utc.astimezone(timezone.utc),
        issue_time_utc=issue_time_utc.astimezone(timezone.utc)
        if issue_time_utc
        else None,
        publication_time_utc=publication_time_utc.astimezone(timezone.utc),
        publication_evidence_type=publication_evidence_type,
        publication_evidence_source=publication_evidence_source,
        valid_time_utc=valid_time_utc.astimezone(timezone.utc),
        lead_hours=lead_hours,
        retrieved_at_utc=retrieved_at_utc.astimezone(timezone.utc),
        archive_object_revision=archive_object_revision,
        decision_cutoff_utc=decision_cutoff_utc.astimezone(timezone.utc),
        strict_as_of_eligible=False,
        availability_status="BLOCKED_AFTER_CUTOFF",
        scientific_note="Asset published/available AFTER decision cutoff; blocked to prevent future leakage.",
    )


# ---------------------------------------------------------------------------
# 4. Precipitation Accumulation Guard & Ensemble Statistics Engine
# ---------------------------------------------------------------------------


class ForecastAccumulationStep(Contract):
    """Explicit forecast accumulation interval guarding against cross-run differencing & reset errors."""

    forecast_run_id: Text
    variable_id: Text
    accumulation_mode: Literal[
        "CUMULATIVE_SINCE_INIT",
        "EXPLICIT_INTERVAL_ACCUMULATION",
        "RESET_6H_BUCKET",
        "INSTANTANEOUS",
    ]
    interval_start_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    interval_end_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    interval_duration_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    value_mm: FiniteFloat


def compute_interval_precip_from_cumulative(
    *,
    run_id_prev: str,
    run_id_curr: str,
    step_prev_h: float,
    step_curr_h: float,
    cum_prev_mm: float,
    cum_curr_mm: float,
) -> ForecastAccumulationStep:
    """Compute interval precipitation strictly within the same forecast run; rejects cross-run diffs."""
    if run_id_prev != run_id_curr:
        raise ValueError(
            f"Refusing cross-run precipitation difference: {run_id_prev} != {run_id_curr}"
        )
    if step_curr_h <= step_prev_h:
        raise ValueError("step_curr_h must be strictly greater than step_prev_h")
    if not (math.isfinite(cum_prev_mm) and math.isfinite(cum_curr_mm)):
        raise ValueError("Cumulative precipitation values must be finite")
    if cum_curr_mm < cum_prev_mm - 1e-4:
        raise ValueError(
            f"Cumulative precipitation decreased ({cum_prev_mm} -> {cum_curr_mm} mm); bucket reset boundary detected!"
        )
    diff = max(0.0, round(cum_curr_mm - cum_prev_mm, 4))
    return ForecastAccumulationStep(
        forecast_run_id=run_id_curr,
        variable_id="total_precipitation",
        accumulation_mode="EXPLICIT_INTERVAL_ACCUMULATION",
        interval_start_hours=step_prev_h,
        interval_end_hours=step_curr_h,
        interval_duration_hours=round(step_curr_h - step_prev_h, 2),
        value_mm=diff,
    )


class EnsembleCompletenessReport(Contract):
    """Honest accounting of expected vs available vs decoded ensemble members."""

    forecast_run_id: Text
    variable_id: Text
    lead_hours: FiniteFloat
    expected_member_count: Annotated[StrictInt, Field(ge=1)]
    available_member_count: Annotated[StrictInt, Field(ge=0)]
    decoded_member_count: Annotated[StrictInt, Field(ge=0)]
    valid_member_count: Annotated[StrictInt, Field(ge=0)]
    selected_subset_count: Annotated[StrictInt, Field(ge=0)]
    control_member_available: bool
    perturbed_member_count: Annotated[StrictInt, Field(ge=0)]
    missing_member_ids: tuple[Text, ...]
    duplicate_member_ids: tuple[Text, ...]
    completeness_fraction: FiniteFloat
    completeness_status: Literal[
        "FULL_ENSEMBLE",
        "PARTIAL_SUBSET_EXPLORATORY",
        "INCOMPLETE_DEGRADED",
    ]
    member_selection_policy: Text
    control_inclusion_policy: Text = "CONTROL_INCLUDED_EXPLICITLY"


def evaluate_ensemble_completeness(
    *,
    forecast_run_id: str,
    variable_id: str,
    lead_hours: float,
    expected_member_ids: tuple[str, ...],
    decoded_member_ids: list[str],
    member_selection_policy: str = "deterministic_first_k_plus_control_v1",
) -> EnsembleCompletenessReport:
    """Audit ensemble member completeness without ever labeling a partial subset FULL_ENSEMBLE."""
    expected_set = set(expected_member_ids)
    seen: set[str] = set()
    dups: list[str] = []
    valid_unique: list[str] = []
    for mid in decoded_member_ids:
        if mid in seen:
            dups.append(mid)
        else:
            seen.add(mid)
            if mid in expected_set:
                valid_unique.append(mid)

    missing = tuple(sorted(expected_set - seen))
    ctrl_avail = any("c00" in m or m == "control" for m in valid_unique)
    pert_cnt = sum(1 for m in valid_unique if not ("c00" in m or m == "control"))
    frac = round(len(valid_unique) / len(expected_member_ids), 4)

    if len(valid_unique) == len(expected_member_ids) and not dups:
        status: Literal[
            "FULL_ENSEMBLE", "PARTIAL_SUBSET_EXPLORATORY", "INCOMPLETE_DEGRADED"
        ] = "FULL_ENSEMBLE"
    elif len(valid_unique) >= 2:
        status = "PARTIAL_SUBSET_EXPLORATORY"
    else:
        status = "INCOMPLETE_DEGRADED"

    return EnsembleCompletenessReport(
        forecast_run_id=forecast_run_id,
        variable_id=variable_id,
        lead_hours=lead_hours,
        expected_member_count=len(expected_member_ids),
        available_member_count=len(valid_unique),
        decoded_member_count=len(decoded_member_ids),
        valid_member_count=len(valid_unique),
        selected_subset_count=len(valid_unique),
        control_member_available=ctrl_avail,
        perturbed_member_count=pert_cnt,
        missing_member_ids=missing,
        duplicate_member_ids=tuple(sorted(set(dups))),
        completeness_fraction=frac,
        completeness_status=status,
        member_selection_policy=member_selection_policy,
    )


def _linear_quantile(sorted_vals: list[float], q: float) -> float:
    """Hyndman & Fan Type 7 (R-7 / numpy default) linear quantile estimator."""
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    frac = pos - lo
    return sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo])


class EnsembleStatisticsResult(Contract):
    """Ensemble distribution summary with explicit quantile/std conventions and calibration guard."""

    forecast_run_id: Text
    variable_id: Text
    units: Text
    lead_hours: FiniteFloat
    valid_member_count: Annotated[StrictInt, Field(ge=0)]
    expected_member_count: Annotated[StrictInt, Field(ge=1)]
    member_min: FiniteFloat | None = None
    member_max: FiniteFloat | None = None
    ensemble_mean: FiniteFloat | None = None
    ensemble_median: FiniteFloat | None = None
    ensemble_std: FiniteFloat | None = None
    p10: FiniteFloat | None = None
    p25: FiniteFloat | None = None
    p50: FiniteFloat | None = None
    p75: FiniteFloat | None = None
    p90: FiniteFloat | None = None
    quantile_estimator: Text = "hyndman_fan_type_7_linear"
    std_convention: Text = "sample_std_ddof_1"
    distribution_scope: Literal[
        "FULL_ENSEMBLE", "EXPLORATORY_SMALL_SUBSET", "INSUFFICIENT_MEMBERS"
    ]
    calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    p10_p90_is_80pct_ci: bool = False
    policy_version: Text = MET8_ENSEMBLE_POLICY_VERSION


def compute_ensemble_statistics(
    *,
    forecast_run_id: str,
    variable_id: str,
    units: str,
    lead_hours: float,
    member_values: list[float | None],
    expected_member_count: int,
) -> EnsembleStatisticsResult:
    """Compute ensemble min/max/mean/median/std/quantiles excluding missing values (never zero-filled)."""
    valid = sorted(
        float(v) for v in member_values if v is not None and math.isfinite(v)
    )
    n = len(valid)
    if n == 0:
        return EnsembleStatisticsResult(
            forecast_run_id=forecast_run_id,
            variable_id=variable_id,
            units=units,
            lead_hours=lead_hours,
            valid_member_count=0,
            expected_member_count=expected_member_count,
            distribution_scope="INSUFFICIENT_MEMBERS",
        )
    mean_v = sum(valid) / n
    std_v = (
        math.sqrt(sum((x - mean_v) ** 2 for x in valid) / (n - 1)) if n >= 2 else 0.0
    )
    scope: Literal[
        "FULL_ENSEMBLE", "EXPLORATORY_SMALL_SUBSET", "INSUFFICIENT_MEMBERS"
    ] = (
        "FULL_ENSEMBLE"
        if n >= expected_member_count
        else ("EXPLORATORY_SMALL_SUBSET" if n >= 2 else "INSUFFICIENT_MEMBERS")
    )
    return EnsembleStatisticsResult(
        forecast_run_id=forecast_run_id,
        variable_id=variable_id,
        units=units,
        lead_hours=lead_hours,
        valid_member_count=n,
        expected_member_count=expected_member_count,
        member_min=round(valid[0], 4),
        member_max=round(valid[-1], 4),
        ensemble_mean=round(mean_v, 4),
        ensemble_median=round(_linear_quantile(valid, 0.50), 4),
        ensemble_std=round(std_v, 4),
        p10=round(_linear_quantile(valid, 0.10), 4),
        p25=round(_linear_quantile(valid, 0.25), 4),
        p50=round(_linear_quantile(valid, 0.50), 4),
        p75=round(_linear_quantile(valid, 0.75), 4),
        p90=round(_linear_quantile(valid, 0.90), 4),
        distribution_scope=scope,
    )


class RawExceedanceResult(Contract):
    """Uncalibrated raw ensemble exceedance fraction (NEVER a calibrated hazard probability)."""

    forecast_run_id: Text
    variable_id: Text
    units: Text
    accumulation_or_averaging_duration_hours: FiniteFloat | None = None
    threshold_operator: Literal[">=", ">", "<=", "<"]
    threshold_value: FiniteFloat
    exceeding_member_count: Annotated[StrictInt, Field(ge=0)]
    valid_member_denominator: Annotated[StrictInt, Field(ge=0)]
    expected_member_count: Annotated[StrictInt, Field(ge=1)]
    raw_exceedance_fraction: FiniteFloat | None = None
    is_partial_subset: bool
    is_calibrated_probability: bool = False
    calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    definition_version: Text = MET8_ENSEMBLE_POLICY_VERSION


def compute_raw_exceedance_fraction(
    *,
    forecast_run_id: str,
    variable_id: str,
    units: str,
    threshold_operator: Literal[">=", ">", "<=", "<"],
    threshold_value: float,
    member_values: list[float | None],
    expected_member_count: int,
    accumulation_or_averaging_duration_hours: float | None = None,
) -> RawExceedanceResult:
    """Compute raw ensemble exceedance fraction enforcing duration for precipitation thresholds."""
    if "precip" in variable_id.lower() or variable_id.lower() in ("apcp", "tp"):
        if (
            accumulation_or_averaging_duration_hours is None
            or accumulation_or_averaging_duration_hours <= 0.0
        ):
            raise ValueError(
                "Precipitation exceedance requires an explicit positive accumulation duration (hours)."
            )
    valid = [float(v) for v in member_values if v is not None and math.isfinite(v)]
    denom = len(valid)
    if denom == 0:
        return RawExceedanceResult(
            forecast_run_id=forecast_run_id,
            variable_id=variable_id,
            units=units,
            accumulation_or_averaging_duration_hours=accumulation_or_averaging_duration_hours,
            threshold_operator=threshold_operator,
            threshold_value=threshold_value,
            exceeding_member_count=0,
            valid_member_denominator=0,
            expected_member_count=expected_member_count,
            raw_exceedance_fraction=None,
            is_partial_subset=True,
        )
    if threshold_operator == ">=":
        hits = sum(1 for v in valid if v >= threshold_value)
    elif threshold_operator == ">":
        hits = sum(1 for v in valid if v > threshold_value)
    elif threshold_operator == "<=":
        hits = sum(1 for v in valid if v <= threshold_value)
    else:
        hits = sum(1 for v in valid if v < threshold_value)

    return RawExceedanceResult(
        forecast_run_id=forecast_run_id,
        variable_id=variable_id,
        units=units,
        accumulation_or_averaging_duration_hours=accumulation_or_averaging_duration_hours,
        threshold_operator=threshold_operator,
        threshold_value=threshold_value,
        exceeding_member_count=hits,
        valid_member_denominator=denom,
        expected_member_count=expected_member_count,
        raw_exceedance_fraction=round(hits / denom, 4),
        is_partial_subset=denom < expected_member_count,
    )


# ---------------------------------------------------------------------------
# 5. Cross-Hazard NWP Handoff, Uncertainty Dimensions & 15-Dim Scientific Readiness
# ---------------------------------------------------------------------------

MET8_UNCERTAINTY_DIMENSIONS: tuple[str, ...] = (
    "INITIAL_CONDITION_UNCERTAINTY",
    "ENSEMBLE_SPREAD_NOT_ERROR",
    "MODEL_STRUCTURAL_UNCERTAINTY",
    "SPATIAL_REPRESENTATIVENESS_GRID_VS_POINT",
    "TEMPORAL_RESOLUTION_DISCRETIZATION",
    "ENSEMBLE_MEMBER_INCOMPLETENESS",
    "MISSING_VARIABLES",
    "UPSTREAM_MODEL_VERSION_CHANGES",
    "OBSERVATION_UNCERTAINTY",
    "UNCALIBRATED_EXCEEDANCE_FRACTION",
)


class CrossHazardNwpHandoffSpec(Contract):
    target_hazard: Literal["WILDFIRE", "FLOOD", "LANDSLIDE", "DROUGHT", "AVALANCHE"]
    meteorological_features: tuple[Text, ...]
    implies_physical_hazard_occurrence: bool = False
    official_warning: bool = False
    scientific_boundary: Text


MET8_CROSS_HAZARD_HANDOFFS: tuple[CrossHazardNwpHandoffSpec, ...] = (
    CrossHazardNwpHandoffSpec(
        target_hazard="WILDFIRE",
        meteorological_features=(
            "t2m",
            "rh2m",
            "u10",
            "v10",
            "gust",
            "apcp",
            "lead_and_spread",
        ),
        scientific_boundary="Meteorological fire-weather inputs only; NOT wildfire ignition or spread prediction.",
    ),
    CrossHazardNwpHandoffSpec(
        target_hazard="FLOOD",
        meteorological_features=(
            "apcp_accumulations",
            "ensemble_rainfall_exceedance",
            "snowmelt_temp_context",
        ),
        scientific_boundary="Precipitation inputs only; NOT hydrological runoff or inundation forecast.",
    ),
    CrossHazardNwpHandoffSpec(
        target_hazard="LANDSLIDE",
        meteorological_features=(
            "forecast_rainfall",
            "antecedent_rainfall_context",
            "strict_decision_cutoff",
        ),
        scientific_boundary="Rainfall trigger inputs only; NOT slope-stability or landslide probability.",
    ),
    CrossHazardNwpHandoffSpec(
        target_hazard="DROUGHT",
        meteorological_features=(
            "precipitation_outlook",
            "t2m_outlook",
            "water_balance_inputs",
        ),
        scientific_boundary="Meteorological outlook only; NOT agricultural or hydrological drought index.",
    ),
    CrossHazardNwpHandoffSpec(
        target_hazard="AVALANCHE",
        meteorological_features=(
            "snowfall_when_available",
            "wind_10m",
            "t2m",
            "rain_on_snow_env",
        ),
        scientific_boundary="Meteorological inputs only; NOT snowpack stability or avalanche probability.",
    ),
)


class NwpReadinessDimension(Contract):
    dimension: Text
    status: Literal[
        "VERIFIED", "PARTIAL_SMOKE_PILOT", "METADATA_ONLY", "NOT_VALIDATED_MET9_SCOPE"
    ]
    evidence_note: Text


def evaluate_nwp_scientific_readiness() -> tuple[NwpReadinessDimension, ...]:
    """Return honest 15-dimension MET-8 scientific readiness (preserving MODEL_NOT_TRAINED / forecast_active=false)."""
    return (
        NwpReadinessDimension(
            dimension="verified_model_identity",
            status="VERIFIED",
            evidence_note="NOAA GFS/GEFS, ECMWF IFS/ENS/AIFS, Open-Meteo Single/Previous Runs & WF-4A separated.",
        ),
        NwpReadinessDimension(
            dimension="actual_deterministic_acquisition",
            status="PARTIAL_SMOKE_PILOT",
            evidence_note="Single-run NOAA GFS 0.25 deg byte-range smoke pilot within 50 MiB cap.",
        ),
        NwpReadinessDimension(
            dimension="actual_ensemble_acquisition",
            status="PARTIAL_SMOKE_PILOT",
            evidence_note="Single-run NOAA GEFS subset smoke pilot (control + perturbed); NOT FULL_ENSEMBLE.",
        ),
        NwpReadinessDimension(
            dimension="decoder_availability",
            status="VERIFIED",
            evidence_note="GDAL 3.12.2 / rasterio 1.5.2 GRIB2 decoding verified without new dependencies.",
        ),
        NwpReadinessDimension(
            dimension="grid_integrity",
            status="VERIFIED",
            evidence_note="Native GFS/GEFS/ECMWF/ERA5 grid specs separated; 1,467 ERA5 cells never blindly reused.",
        ),
        NwpReadinessDimension(
            dimension="forecast_variable_semantics",
            status="VERIFIED",
            evidence_note="Instantaneous vs cumulative/bucket accumulation and cross-run diff guard enforced.",
        ),
        NwpReadinessDimension(
            dimension="temporal_integrity",
            status="VERIFIED",
            evidence_note="ForecastTemporalEnvelopeV2 enforces init+lead==valid and UTC awareness.",
        ),
        NwpReadinessDimension(
            dimension="publication_evidence",
            status="PARTIAL_SMOKE_PILOT",
            evidence_note="Prospective observed-available timestamps recorded for smoke; S3 Last-Modified != first-pub.",
        ),
        NwpReadinessDimension(
            dimension="strict_as_of_eligibility",
            status="PARTIAL_SMOKE_PILOT",
            evidence_note="Fail-closed guard active; WF-4A historical strict_as_of=0 preserved.",
        ),
        NwpReadinessDimension(
            dimension="ensemble_member_completeness",
            status="PARTIAL_SMOKE_PILOT",
            evidence_note="Explicit expected/available/decoded/missing accounting; partial subset tagged exploratory.",
        ),
        NwpReadinessDimension(
            dimension="independent_observations",
            status="METADATA_ONLY",
            evidence_note="2023-2024 ISD archive does not overlap 2026 live forecast smoke; prospective contract ready.",
        ),
        NwpReadinessDimension(
            dimension="station_grid_matching",
            status="VERIFIED",
            evidence_note="Station-grid collocation contract ready; never compares 2026 forecast to 2024 obs.",
        ),
        NwpReadinessDimension(
            dimension="verification_sample_size",
            status="NOT_VALIDATED_MET9_SCOPE",
            evidence_note="Single smoke run cannot support forecast skill; multi-month sample planned in MET-9.",
        ),
        NwpReadinessDimension(
            dimension="calibration",
            status="NOT_VALIDATED_MET9_SCOPE",
            evidence_note="NOT_CALIBRATED; raw exceedance fraction != calibrated probability.",
        ),
        NwpReadinessDimension(
            dimension="operational_validation",
            status="NOT_VALIDATED_MET9_SCOPE",
            evidence_note="MODEL_NOT_TRAINED, NOT_MODEL_READY, forecast_active=false, official_warning=false.",
        ),
    )
