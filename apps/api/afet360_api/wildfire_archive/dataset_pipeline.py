"""Scientific labeling, leakage validation, splitting, and dataset production (WF-DATASET).

Enforces:
- Strict separation of 3 wildfire product contracts (Static Susceptibility, Dynamic
  Occurrence Forecast Research 24/48/72h, Active Fire Detection).
- 7-state observation status taxonomy with fail-closed negative-label sufficiency gate.
- Independent fire event clustering separating overpass count from independent event count.
- Six-timestamp temporal leakage verification (forecast_reference_time, valid_time,
  observation_time, publication_time, revision_availability, retrieval_time).
- Prohibition of monthly-as-daily duplication and retrospective-as-operational claims.
- Event-grouped chronological + embargo + spatial block splitting (never random).
- Zero silent zero-filling of missing features.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, Final

from .contracts import (
    MUGLA_AOI_REFERENCE_SHA256,
    CrossHazardVariableStatus,
    DatasetQualityReport,
    DatasetReadinessStatus,
    DatasetSampleRecord,
    LabelQualityGrade,
    ProductContractDefinition,
    VariableAvailabilityStatus,
    WildfireObservationStatus,
    WildfireProductType,
)
from .integrity_audit import (
    SpatialCoverageAccumulator,
    validate_processed_coverage_payload,
)

DEFAULT_MIN_VALID_PIXELS: Final = 50
DEFAULT_MIN_COVERAGE_FRACTION: Final = 0.70
DEFAULT_MAX_CLOUD_FRACTION: Final = 0.25
DEFAULT_EVENT_GAP_HOURS: Final = 48

PRODUCT_CONTRACTS: Final[dict[WildfireProductType, ProductContractDefinition]] = {
    WildfireProductType.STATIC_WILDFIRE_SUSCEPTIBILITY: ProductContractDefinition(
        product_type=WildfireProductType.STATIC_WILDFIRE_SUSCEPTIBILITY,
        title_tr="Statik Orman Yangını Duyarlılığı",
        target_definition=(
            "Long-term spatial propensity of a grid cell to experience satellite-detected "
            "wildfire activity conditioned on static terrain, land cover, and climatology."
        ),
        horizons_hours=(0,),
        spatial_support_required="EPSG:32635 Mugla AOI v1 (229 x 10 km / 813 x 5 km)",
        temporal_semantics="Long-term static climatological/terrain summary; no short-term forecast.",
        forbidden_substitutions=(
            WildfireProductType.DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH,
            WildfireProductType.ACTIVE_FIRE_DETECTION,
        ),
    ),
    WildfireProductType.DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH: ProductContractDefinition(
        product_type=WildfireProductType.DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH,
        title_tr="Dinamik Orman Yangını Oluşum Tahmini (Araştırma — 24/48/72 Saat)",
        target_definition=(
            "Probability of at least one verified VIIRS active-fire cluster detection within "
            "the future [t_cutoff, t_cutoff + H) window (H in {24, 48, 72} hours), strictly "
            "distinguished from physical ignition occurrence."
        ),
        horizons_hours=(24, 48, 72),
        spatial_support_required="EPSG:32635 Mugla AOI v1 (229 x 10 km primary / 813 x 5 km sensitivity)",
        temporal_semantics=(
            "Strict information_cutoff_time; retrospective reanalysis experiments explicitly "
            "separated from operational NWP as-of forecast experiments."
        ),
        forbidden_substitutions=(
            WildfireProductType.STATIC_WILDFIRE_SUSCEPTIBILITY,
            WildfireProductType.ACTIVE_FIRE_DETECTION,
        ),
    ),
    WildfireProductType.ACTIVE_FIRE_DETECTION: ProductContractDefinition(
        product_type=WildfireProductType.ACTIVE_FIRE_DETECTION,
        title_tr="Aktif Yangın Tespiti (Uydu Gözlemi)",
        target_definition=(
            "Near-real-time or historical satellite thermal anomaly detection candidate from "
            "VIIRS 375 m observations with explicit FRP, day/night, and quality flags."
        ),
        horizons_hours=(0,),
        spatial_support_required="VIIRS swath pixel / EPSG:32635 grid projection",
        temporal_semantics="Observation-time detection only; not a future forecast or official alert.",
        forbidden_substitutions=(
            WildfireProductType.STATIC_WILDFIRE_SUSCEPTIBILITY,
            WildfireProductType.DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH,
        ),
    ),
}


def build_cross_hazard_variable_inventory() -> tuple[CrossHazardVariableStatus, ...]:
    """Return honest, read-only cross-hazard variable inventory across AFET360 modules."""
    return (
        CrossHazardVariableStatus(
            variable_id="met_temp_2m",
            domain="METEOROLOGY",
            source_module="Wildfire Phase 4A + Meteorology MET-3/MET-4",
            source_dataset="Open-Meteo ERA5 (0.25 deg, 2018-2023 full + 2024 partial) & CDS ERA5-Land pilot",
            native_spatial_resolution="0.25 deg (Open-Meteo ERA5) / 0.10 deg (ERA5-Land)",
            native_temporal_cadence="HOURLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="RETROSPECTIVE_REANALYSIS_ONLY (not operational as-of forecast)",
            scientific_notes="2018-2023 complete for Mugla (0.25 deg); 2024-2025 pending quota completion.",
        ),
        CrossHazardVariableStatus(
            variable_id="met_rh_2m",
            domain="METEOROLOGY",
            source_module="Wildfire Phase 4A",
            source_dataset="Open-Meteo ERA5 (0.25 deg) / derived from T2m & Td2m",
            native_spatial_resolution="0.25 deg",
            native_temporal_cadence="HOURLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="RETROSPECTIVE_REANALYSIS_ONLY",
            scientific_notes="Required FWI input; must keep Open-Meteo and CDS ERA5-Land revisions separate.",
        ),
        CrossHazardVariableStatus(
            variable_id="met_wind_speed_dir_10m",
            domain="METEOROLOGY",
            source_module="Wildfire Phase 4A + Meteorology MET-5",
            source_dataset="Open-Meteo ERA5 (0.25 deg) & ISD station wind pilot",
            native_spatial_resolution="0.25 deg / point stations",
            native_temporal_cadence="HOURLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="RETROSPECTIVE_REANALYSIS_ONLY",
            scientific_notes="Wind direction encoded via circular sin/cos; calm wind separated.",
        ),
        CrossHazardVariableStatus(
            variable_id="met_precip_antecedent",
            domain="METEOROLOGY",
            source_module="Wildfire Phase 4A + Meteorology MET-5",
            source_dataset="Open-Meteo ERA5 (0.25 deg) & CDS ERA5-Land (00:00->01:00 UTC reset verified)",
            native_spatial_resolution="0.25 deg / 0.10 deg",
            native_temporal_cadence="HOURLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="RETROSPECTIVE_REANALYSIS_ONLY; strict backward-only accumulation",
            scientific_notes="Backward rolling 24h/72h/7d/30d sums strictly < information_cutoff_time.",
        ),
        CrossHazardVariableStatus(
            variable_id="met_fwi_inputs",
            domain="METEOROLOGY",
            source_module="Wildfire Phase 4A",
            source_dataset="Noon local T2m, RH2m, 10m wind, 24h precipitation (ERA5 / GFS pilot)",
            native_spatial_resolution="0.25 deg",
            native_temporal_cadence="DAILY_NOON",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="Retrospective FWI via ERA5; operational FWI requires full multi-year GFS",
            scientific_notes="Usable as physical baseline comparison once 2021-2025 meteorology is complete.",
        ),
        CrossHazardVariableStatus(
            variable_id="drought_spi_v2",
            domain="DROUGHT",
            source_module="Drought DR-2R",
            source_dataset="ERA5_LAND_MONTHLY_PRCP_1991_2020_V2 (00:00 UTC repaired, 1991-2025)",
            native_spatial_resolution="0.10 deg (~9 km, 8,258 valid Turkiye cells)",
            native_temporal_cadence="MONTHLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_NATIONAL_MONTHLY,
            reused_without_redownload=True,
            publication_lag_rule="Available ONLY after calendar month completes (month_end < cutoff_time)",
            scientific_notes="NEVER duplicate monthly SPI into artificial daily samples; use completed prior month.",
        ),
        CrossHazardVariableStatus(
            variable_id="drought_spei_v2",
            domain="DROUGHT",
            source_module="Drought DR-3R",
            source_dataset="ERA5-Land Monthly FAO-56 ET0 + SPEI-1/3/6/9/12/24 V2 (1991-2025)",
            native_spatial_resolution="0.10 deg (8,258 valid cells)",
            native_temporal_cadence="MONTHLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_NATIONAL_MONTHLY,
            reused_without_redownload=True,
            publication_lag_rule="Available ONLY after calendar month completes",
            scientific_notes="Crosswalked to Mugla EPSG:32635 preserving native 0.10 deg support.",
        ),
        CrossHazardVariableStatus(
            variable_id="drought_ssmi_v2_soil_moisture",
            domain="DROUGHT",
            source_module="Drought DR-4R",
            source_dataset="ERA5-Land Group C swvl1..4 root-zone (0-100 cm) & Gringorten SSMI V2",
            native_spatial_resolution="0.10 deg",
            native_temporal_cadence="MONTHLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_NATIONAL_MONTHLY,
            reused_without_redownload=True,
            publication_lag_rule="Available ONLY after calendar month completes",
            scientific_notes="Monthly soil moisture state; daily soil moisture requires separate hourly ERA5-Land.",
        ),
        CrossHazardVariableStatus(
            variable_id="drought_compound_v2",
            domain="DROUGHT",
            source_module="Drought DR-7R",
            source_dataset="National Compound Drought (SPI + SPEI + SSMI + SRI, 1991-2025)",
            native_spatial_resolution="0.10 deg (8,613 cells / 81 provinces)",
            native_temporal_cadence="MONTHLY",
            availability_status=VariableAvailabilityStatus.AVAILABLE_NATIONAL_MONTHLY,
            reused_without_redownload=True,
            publication_lag_rule="Available ONLY after calendar month completes",
            scientific_notes="Flash drought daily CDS pilot remains PENDING_PROVIDER_QUEUE (NOT_AVAILABLE).",
        ),
        CrossHazardVariableStatus(
            variable_id="veg_ndvi_evi",
            domain="VEGETATION",
            source_module="Wildfire Phase 4A + Drought DR-5R",
            source_dataset="NASA VNP13A1 v002 (20/240 granules acquired) + MODIS C6.1 MOD13A1 pilot (60 granules)",
            native_spatial_resolution="500 m (VIIRS/MODIS sinusoidal)",
            native_temporal_cadence="16_DAY_COMPOSITE",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PARTIAL,
            reused_without_redownload=True,
            publication_lag_rule="16-day composite usable ONLY after composite_end_utc < cutoff_time",
            scientific_notes="220/240 Mugla VNP13A1 granules remain to be completed under pkg-03.",
        ),
        CrossHazardVariableStatus(
            variable_id="veg_vci_vhi",
            domain="VEGETATION",
            source_module="Drought DR-5R",
            source_dataset="MODIS MOD13A1 + MOD11A2 pilot only (no multi-year climatology archive)",
            native_spatial_resolution="500 m / 1 km",
            native_temporal_cadence="16_DAY / 8_DAY",
            availability_status=VariableAvailabilityStatus.INSUFFICIENT_INPUTS,
            reused_without_redownload=True,
            publication_lag_rule="Requires >=10-year pixel climatology min/max before valid VCI/VHI",
            scientific_notes="Returned as INSUFFICIENT_INPUTS; never fabricated.",
        ),
        CrossHazardVariableStatus(
            variable_id="veg_land_cover_fuel_proxy",
            domain="VEGETATION",
            source_module="Wildfire Phase 4A + Drought DR-5R",
            source_dataset="ESA WorldCover 2021 v200 (10 m COG, Mugla N36E027)",
            native_spatial_resolution="10 m -> EPSG:32635 zonal class fractions (nearest-neighbor)",
            native_temporal_cadence="STATIC_2021",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PILOT_AOI,
            reused_without_redownload=True,
            publication_lag_rule="STATIC_PROXY_POST_PUBLICATION_ONLY (2021 snapshot)",
            scientific_notes="Fuel load/moisture models are NOT directly observed; land cover is a static proxy.",
        ),
        CrossHazardVariableStatus(
            variable_id="terrain_elevation_slope_aspect",
            domain="TERRAIN",
            source_module="Wildfire Phase 3C Backend (Copernicus DEM GLO-30)",
            source_dataset="Copernicus DEM GLO-30 (6 Mugla tiles, 4 COGs, 229+813=1,042 grid summaries)",
            native_spatial_resolution="30 m EPSG:32635",
            native_temporal_cadence="STATIC",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PILOT_AOI,
            reused_without_redownload=True,
            publication_lag_rule="STRICT_AS_OF_SAFE (static topography)",
            scientific_notes="Complete and hash-verified for Mugla AOI v1. Landslide LS-3 DEM covers Rize pilot.",
        ),
        CrossHazardVariableStatus(
            variable_id="fire_viirs_active_and_coverage",
            domain="FIRE_OBSERVATIONS",
            source_module="Wildfire Phase 4A + Cloud Acquisition (Google Drive)",
            source_dataset="VIIRS 14IMG+03IMG processed coverage (8,189 manifest pairs) + FIRMS Standard 2018-2025",
            native_spatial_resolution="375 m I-band -> EPSG:32635 10 km / 5 km",
            native_temporal_cadence="OVERPASS_LEVEL",
            availability_status=VariableAvailabilityStatus.AVAILABLE_PILOT_AOI,
            reused_without_redownload=True,
            publication_lag_rule="Target/label source only; historical thermal lag strictly < cutoff_time",
            scientific_notes=(
                "Independent streaming SHA-256 audit on Google Drive is mandatory before "
                "declaring final dataset readiness; FRP & confidence come from FIRMS Standard."
            ),
        ),
    )


def classify_cell_observation_status(
    *,
    fire_pixel_count: int,
    pass_count: int,
    valid_pixel_count: int,
    fire_mask_valid: bool,
    cloud_fraction: float | None,
    spatial_coverage_fraction: float | None,
    temporal_completeness_verified: bool,
    acquisition_complete: bool,
    min_valid_pixels: int = DEFAULT_MIN_VALID_PIXELS,
    min_spatial_coverage: float = DEFAULT_MIN_COVERAGE_FRACTION,
    max_cloud_fraction: float = DEFAULT_MAX_CLOUD_FRACTION,
) -> tuple[WildfireObservationStatus, LabelQualityGrade, int | None, tuple[str, ...]]:
    """Classify one cell-window observation into the 7-state scientific taxonomy.

    Fail-closed guarantees:
    - Unobserved, cloudy, invalid, or low-coverage cells NEVER become negative (0).
    - Absence of fire detection is labeled `VALID_OBSERVATION_NO_FIRE_DETECTED` (0)
      ONLY when all scientific sufficiency gates pass simultaneously.
    """
    reasons: list[str] = []

    if fire_pixel_count > 0 and fire_mask_valid:
        grade = (
            LabelQualityGrade.HIGH_VERIFIED
            if (temporal_completeness_verified and acquisition_complete)
            else LabelQualityGrade.MODERATE_VERIFIED
        )
        return WildfireObservationStatus.FIRE_DETECTED, grade, 1, ()

    if pass_count <= 0:
        return (
            WildfireObservationStatus.NOT_OBSERVED,
            LabelQualityGrade.REJECTED_INSUFFICIENT,
            None,
            ("no_satellite_overpass",),
        )

    if not fire_mask_valid:
        return (
            WildfireObservationStatus.INVALID_OBSERVATION,
            LabelQualityGrade.REJECTED_INSUFFICIENT,
            None,
            ("invalid_fire_mask",),
        )

    if cloud_fraction is None:
        return (
            WildfireObservationStatus.UNKNOWN,
            LabelQualityGrade.REJECTED_INSUFFICIENT,
            None,
            ("missing_cloud_fraction",),
        )

    if cloud_fraction > max_cloud_fraction:
        return (
            WildfireObservationStatus.CLOUD_OBSCURED,
            LabelQualityGrade.CENSORED_OR_PARTIAL,
            None,
            (f"cloud_fraction_exceeded:{cloud_fraction:.3f}>{max_cloud_fraction:.3f}",),
        )

    if (
        spatial_coverage_fraction is None
        or spatial_coverage_fraction < min_spatial_coverage
        or valid_pixel_count < min_valid_pixels
    ):
        if spatial_coverage_fraction is None or spatial_coverage_fraction < min_spatial_coverage:
            reasons.append("insufficient_spatial_coverage")
        if valid_pixel_count < min_valid_pixels:
            reasons.append("insufficient_valid_pixels")
        return (
            WildfireObservationStatus.INSUFFICIENT_COVERAGE,
            LabelQualityGrade.REJECTED_INSUFFICIENT,
            None,
            tuple(reasons),
        )

    if not (temporal_completeness_verified and acquisition_complete):
        if not temporal_completeness_verified:
            reasons.append("incomplete_temporal_window")
        if not acquisition_complete:
            reasons.append("incomplete_acquisition_window")
        return (
            WildfireObservationStatus.UNKNOWN,
            LabelQualityGrade.CENSORED_OR_PARTIAL,
            None,
            tuple(reasons),
        )

    return (
        WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED,
        LabelQualityGrade.HIGH_VERIFIED,
        0,
        (),
    )


@dataclass(frozen=True)
class FireObservationPoint:
    observation_id: str
    grid_id: str
    observed_at_utc: datetime
    platform: str


def cluster_independent_fire_events(
    observations: list[FireObservationPoint],
    *,
    max_temporal_gap_hours: int = DEFAULT_EVENT_GAP_HOURS,
) -> dict[str, str]:
    """Group repeated satellite overpass detections into deterministic independent event IDs.

    Separates raw overpass observation count from independent event count so the same
    physical fire detected across multiple VIIRS passes receives one `independent_event_id`.
    """
    ordered = sorted(observations, key=lambda o: (o.grid_id, o.observed_at_utc, o.observation_id))
    gap = timedelta(hours=max_temporal_gap_hours)
    obs_to_event: dict[str, str] = {}
    last_time_by_grid: dict[str, datetime] = {}
    current_event_by_grid: dict[str, str] = {}
    event_seq_by_grid: dict[str, int] = {}

    for obs in ordered:
        prev_t = last_time_by_grid.get(obs.grid_id)
        if prev_t is None or (obs.observed_at_utc - prev_t) > gap:
            seq = event_seq_by_grid.get(obs.grid_id, 0) + 1
            event_seq_by_grid[obs.grid_id] = seq
            digest = sha256(
                f"{obs.grid_id}|{obs.observed_at_utc.isoformat()}|{seq}".encode()
            ).hexdigest()[:12]
            current_event_by_grid[obs.grid_id] = f"evt_{obs.grid_id}_{digest}"
        obs_to_event[obs.observation_id] = current_event_by_grid[obs.grid_id]
        last_time_by_grid[obs.grid_id] = obs.observed_at_utc

    return obs_to_event


def validate_sample_temporal_leakage(
    sample: DatasetSampleRecord,
    *,
    feature_metadata: list[dict[str, Any]],
    claim_operational_forecast: bool = False,
) -> list[dict[str, Any]]:
    """Audit six-timestamp provenance and monthly/reanalysis leakage rules for one sample."""
    violations: list[dict[str, Any]] = []
    cutoff = sample.information_cutoff_time

    if sample.information_cutoff_time > sample.observation_time:
        violations.append(
            {
                "rule_id": "LEAK_CUTOFF_AFTER_OBSERVATION",
                "sample_id": sample.sample_id,
                "message": "information_cutoff_time exceeds observation_time.",
            }
        )

    for meta in feature_metadata:
        fid = str(meta.get("feature_id", "unknown"))
        valid_time_raw = meta.get("valid_time")
        obs_time_raw = meta.get("observation_time")
        pub_time_raw = meta.get("publication_time")
        rev_avail_raw = meta.get("revision_availability")
        cadence = str(meta.get("cadence", "")).upper()
        data_class = str(meta.get("data_class", "")).upper()
        period_end_raw = meta.get("period_end_time")

        for field_name, raw_val in (
            ("valid_time", valid_time_raw),
            ("observation_time", obs_time_raw),
            ("publication_time", pub_time_raw),
            ("revision_availability", rev_avail_raw),
        ):
            if raw_val is None:
                continue
            ts = (
                raw_val
                if isinstance(raw_val, datetime)
                else datetime.fromisoformat(str(raw_val).replace("Z", "+00:00"))
            )
            if field_name in ("observation_time", "publication_time", "revision_availability") and ts > cutoff:
                violations.append(
                    {
                        "rule_id": f"LEAK_FUTURE_{field_name.upper()}",
                        "sample_id": sample.sample_id,
                        "feature_id": fid,
                        "message": f"{field_name} ({ts.isoformat()}) is after cutoff ({cutoff.isoformat()}).",
                    }
                )
            if field_name == "valid_time" and data_class != "OPERATIONAL_NWP_FORECAST" and ts > cutoff:
                violations.append(
                    {
                        "rule_id": "LEAK_FUTURE_VALID_TIME",
                        "sample_id": sample.sample_id,
                        "feature_id": fid,
                        "message": f"Non-forecast valid_time ({ts.isoformat()}) exceeds cutoff.",
                    }
                )

        if cadence == "MONTHLY":
            if period_end_raw is None:
                violations.append(
                    {
                        "rule_id": "LEAK_MONTHLY_MISSING_PERIOD_END",
                        "sample_id": sample.sample_id,
                        "feature_id": fid,
                        "message": "Monthly indicator must declare period_end_time to prove month completion.",
                    }
                )
            else:
                p_end = (
                    period_end_raw
                    if isinstance(period_end_raw, datetime)
                    else datetime.fromisoformat(str(period_end_raw).replace("Z", "+00:00"))
                )
                if p_end > cutoff:
                    violations.append(
                        {
                            "rule_id": "LEAK_MONTHLY_BEFORE_MONTH_END",
                            "sample_id": sample.sample_id,
                            "feature_id": fid,
                            "message": (
                                f"Monthly feature period_end ({p_end.isoformat()}) is after cutoff "
                                f"({cutoff.isoformat()}); monthly data cannot be assumed known mid-month."
                            ),
                        }
                    )

        if claim_operational_forecast and data_class == "RETROSPECTIVE_REANALYSIS":
            violations.append(
                {
                    "rule_id": "LEAK_REANALYSIS_AS_OPERATIONAL_FORECAST",
                    "sample_id": sample.sample_id,
                    "feature_id": fid,
                    "message": "Retrospective reanalysis cannot be presented as an operational forecast experiment.",
                }
            )

    return violations


def build_event_grouped_chronological_split(
    samples: list[DatasetSampleRecord],
    *,
    train_end_utc: datetime,
    val_end_utc: datetime,
    embargo_hours: int = 72,
    spatial_holdout_grids: set[str] | None = None,
) -> dict[str, Any]:
    """Build leakage-free chronological + embargo + event-grouped + spatial holdout split.

    - Never uses random train-test splitting.
    - Guarantees no `independent_event_id` spans two splits.
    - Enforces temporal embargo >= max forecast horizon around split boundaries.
    - Declares preprocessor/scaler/imputation/feature-selection fit strictly `TRAINING_FOLD_ONLY`.
    """
    max_horizon = max((s.forecast_horizon for s in samples), default=72)
    effective_embargo = max(embargo_hours, max_horizon)
    embargo_delta = timedelta(hours=effective_embargo)
    spatial_holdout = spatial_holdout_grids or set()

    ordered = sorted(samples, key=lambda s: (s.information_cutoff_time, s.sample_id))
    event_owner: dict[str, str] = {}
    assignments: dict[str, str] = {}
    counts: Counter[str] = Counter()

    for sample in ordered:
        t_cut = sample.information_cutoff_time
        t_end = t_cut + timedelta(hours=sample.forecast_horizon)

        if sample.grid_id in spatial_holdout:
            split = "SPATIAL_HOLDOUT_TEST"
        elif t_cut < train_end_utc:
            if t_end > train_end_utc:
                split = "EMBARGO_PURGED"
            else:
                split = "TRAIN"
        elif t_cut < train_end_utc + embargo_delta:
            split = "EMBARGO_PURGED"
        elif t_cut < val_end_utc:
            if t_end > val_end_utc:
                split = "EMBARGO_PURGED"
            else:
                split = "VALIDATION"
        elif t_cut < val_end_utc + embargo_delta:
            split = "EMBARGO_PURGED"
        else:
            split = "TEST"

        if split != "EMBARGO_PURGED" and sample.independent_event_id is not None:
            owner = event_owner.get(sample.independent_event_id)
            if owner is not None and owner != split:
                split = "EMBARGO_PURGED"
            else:
                event_owner.setdefault(sample.independent_event_id, split)

        assignments[sample.sample_id] = split
        counts[split] += 1

    manifest_payload = {
        "schema_version": "afet360.wildfire.training_split_manifest.v1",
        "strategy": "CHRONOLOGICAL_EMBARGO_EVENT_GROUPED_WITH_SPATIAL_HOLDOUT",
        "random_split_prohibited": True,
        "preprocessing_fit_scope": "TRAINING_FOLD_ONLY",
        "effective_embargo_hours": effective_embargo,
        "train_end_utc": train_end_utc.isoformat(),
        "val_end_utc": val_end_utc.isoformat(),
        "counts": dict(sorted(counts.items())),
        "assignments": assignments,
    }
    digest = sha256(
        json.dumps(manifest_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    manifest_payload["manifest_sha256"] = digest
    return manifest_payload


def _pearson_corr(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3 or len(xs) != len(ys):
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0.0 or dy == 0.0:
        return None
    return round(num / (dx * dy), 6)


def audit_split_leakage(
    *,
    samples: list[DatasetSampleRecord],
    split_manifest: dict[str, Any],
) -> dict[str, int]:
    """Empirically verify zero event-group, spatial, and temporal split leakage."""
    assignments = split_manifest.get("assignments", {})
    if not isinstance(assignments, dict):
        assignments = {}

    train_end_raw = split_manifest.get("train_end_utc")
    val_end_raw = split_manifest.get("val_end_utc")
    embargo_h = int(split_manifest.get("effective_embargo_hours", 72))
    embargo_delta = timedelta(hours=embargo_h)
    train_end = (
        datetime.fromisoformat(str(train_end_raw).replace("Z", "+00:00"))
        if train_end_raw
        else None
    )
    val_end = (
        datetime.fromisoformat(str(val_end_raw).replace("Z", "+00:00"))
        if val_end_raw
        else None
    )

    event_splits: dict[str, set[str]] = {}
    holdout_grids: set[str] = set()
    non_holdout_grids: set[str] = set()
    temporal_violations = 0

    for s in samples:
        split = str(assignments.get(s.sample_id, ""))
        if split in ("", "EMBARGO_PURGED"):
            continue
        if s.independent_event_id:
            event_splits.setdefault(s.independent_event_id, set()).add(split)
        if split == "SPATIAL_HOLDOUT_TEST":
            holdout_grids.add(s.grid_id)
        else:
            non_holdout_grids.add(s.grid_id)

        if s.information_cutoff_time > s.observation_time:
            temporal_violations += 1
        if train_end is not None and val_end is not None:
            t_cut = s.information_cutoff_time
            t_end = t_cut + timedelta(hours=s.forecast_horizon)
            if split == "TRAIN" and (t_cut >= train_end or t_end > train_end):
                temporal_violations += 1
            elif split == "VALIDATION" and (
                t_cut < train_end + embargo_delta or t_cut >= val_end or t_end > val_end
            ):
                temporal_violations += 1
            elif split == "TEST" and t_cut < val_end + embargo_delta:
                temporal_violations += 1

    event_violations = sum(1 for splits in event_splits.values() if len(splits) > 1)
    spatial_violations = len(holdout_grids & non_holdout_grids)
    return {
        "event_group_leakage_violations": event_violations,
        "spatial_leakage_violations": spatial_violations,
        "temporal_leakage_violations": temporal_violations,
    }


def build_dataset_quality_report(
    *,
    samples: list[DatasetSampleRecord],
    split_manifest: dict[str, Any],
    aoi_coverage_label: str,
    temporal_leakage_violations: int = 0,
    spatial_leakage_violations: int = 0,
    event_group_leakage_violations: int = 0,
    is_synthetic: bool = False,
    min_positive_events_for_training: int = 30,
) -> DatasetQualityReport:
    """Compute empirical dataset quality report; enforce MODEL_DATA_INSUFFICIENT when needed."""
    seen_ids: set[str] = set()
    dupes = 0
    pos = 0
    neg = 0
    unknown = 0
    qc_rejected = 0
    event_ids: set[str] = set()
    grid_ids: set[str] = set()
    obs_times: list[datetime] = []
    status_counts: Counter[str] = Counter()
    yearly: Counter[str] = Counter()
    monthly: Counter[str] = Counter()
    satellites: Counter[str] = Counter()
    seasons: Counter[str] = Counter()
    sample_temporal_leaks = 0

    all_feature_keys: set[str] = set()
    for s in samples:
        if s.sample_id in seen_ids:
            dupes += 1
        seen_ids.add(s.sample_id)
        grid_ids.add(s.grid_id)
        obs_times.append(s.observation_time)
        status_counts[s.observation_status.value] += 1
        if s.observation_status == WildfireObservationStatus.FIRE_DETECTED:
            pos += 1
        elif (
            s.observation_status
            == WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED
        ):
            neg += 1
        else:
            unknown += 1
        if s.label_quality == LabelQualityGrade.REJECTED_INSUFFICIENT:
            qc_rejected += 1
        if s.independent_event_id:
            event_ids.add(s.independent_event_id)
        yearly[s.observation_time.strftime("%Y")] += 1
        monthly[s.observation_time.strftime("%Y-%m")] += 1
        m_num = s.observation_time.month
        season_lbl = (
            "DJF_WINTER"
            if m_num in (12, 1, 2)
            else "MAM_SPRING"
            if m_num in (3, 4, 5)
            else "JJA_SUMMER"
            if m_num in (6, 7, 8)
            else "SON_AUTUMN"
        )
        seasons[season_lbl] += 1
        for plat in s.provenance.get("platforms", []) or []:
            satellites[str(plat)] += 1
        sample_temporal_leaks += int(s.provenance.get("temporal_leakage_violations", 0) or 0)
        for group_dict in (
            s.meteorological_features,
            s.drought_features,
            s.vegetation_features,
            s.terrain_features,
        ):
            all_feature_keys.update(group_dict.keys())

    # Always merge empirical split-leakage audit with any externally detected violations
    split_audit = audit_split_leakage(samples=samples, split_manifest=split_manifest)
    eff_event_leak = event_group_leakage_violations + split_audit["event_group_leakage_violations"]
    eff_spatial_leak = spatial_leakage_violations + split_audit["spatial_leakage_violations"]
    eff_temporal_leak = (
        temporal_leakage_violations
        + sample_temporal_leaks
        + split_audit["temporal_leakage_violations"]
    )

    total = len(seen_ids)
    missingness: dict[str, float] = {}
    correlations: dict[str, float] = {}
    for fk in sorted(all_feature_keys):
        miss = 0
        xs: list[float] = []
        ys: list[float] = []
        for s in samples:
            val: float | None = None
            for g in (
                s.meteorological_features,
                s.drought_features,
                s.vegetation_features,
                s.terrain_features,
            ):
                if fk in g:
                    raw = g[fk]
                    val = float(raw) if raw is not None else None
                    break
            if val is None or not math.isfinite(val):
                miss += 1
            elif s.fire_target is not None:
                xs.append(val)
                ys.append(float(s.fire_target))
        missingness[fk] = round(miss / max(1, len(samples)), 6)
        corr = _pearson_corr(xs, ys)
        if corr is not None:
            correlations[fk] = corr

    imbalance = round(neg / pos, 4) if pos > 0 else None
    blocking: list[str] = []
    if is_synthetic:
        blocking.append("synthetic_only_dataset")
    if total == 0:
        blocking.append("zero_samples_produced")
    if len(event_ids) < min_positive_events_for_training:
        blocking.append(
            f"insufficient_independent_fire_events:{len(event_ids)}<{min_positive_events_for_training}"
        )
    if neg == 0:
        blocking.append("zero_verified_negative_labels")
    if eff_temporal_leak > 0:
        blocking.append(f"temporal_leakage_violations:{eff_temporal_leak}")
    if eff_spatial_leak > 0:
        blocking.append(f"spatial_leakage_violations:{eff_spatial_leak}")
    if eff_event_leak > 0:
        blocking.append(f"event_group_leakage_violations:{eff_event_leak}")
    if dupes > 0:
        blocking.append(f"duplicate_samples:{dupes}")

    readiness = (
        DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT
        if blocking
        else DatasetReadinessStatus.REVIEW_REQUIRED_WITH_LIMITATIONS
    )

    raw_counts = split_manifest.get("counts", {})
    split_sizes = {str(k): int(v) for k, v in raw_counts.items()}
    split_sha = split_manifest.get("manifest_sha256")

    return DatasetQualityReport(
        generated_at_utc=datetime.now(UTC),
        is_synthetic=is_synthetic,
        total_unique_samples=total,
        positive_labels=pos,
        valid_negative_labels=neg,
        unknown_or_excluded_labels=unknown,
        observation_status_counts=dict(sorted(status_counts.items())),
        independent_fire_events=len(event_ids),
        class_imbalance_ratio=imbalance,
        aoi_coverage_label=aoi_coverage_label,
        observed_unique_grid_cells=len(grid_ids),
        temporal_span_start_utc=min(obs_times) if obs_times else None,
        temporal_span_end_utc=max(obs_times) if obs_times else None,
        yearly_counts=dict(sorted(yearly.items())),
        monthly_counts=dict(sorted(monthly.items())),
        satellite_counts=dict(sorted(satellites.items())),
        seasonal_counts=dict(sorted(seasons.items())),
        feature_missingness=missingness,
        feature_temporal_support={
            "meteorology_era5": "HOURLY_PRIOR_24H_TO_30D_RETROSPECTIVE_REANALYSIS",
            "drought_v2": "MONTHLY_COMPLETED_PRIOR_CALENDAR_MONTH_ONLY",
            "vegetation_vnp13a1": "16_DAY_COMPOSITE_END_STRICTLY_BEFORE_CUTOFF",
            "land_cover_worldcover": "STATIC_2021_PROXY",
            "terrain_dem": "STATIC_COPERNICUS_GLO30",
        },
        qc_rejected_count=qc_rejected,
        duplicate_sample_count=dupes,
        split_sizes=split_sizes,
        split_manifest_sha256=str(split_sha) if split_sha else None,
        event_group_leakage_violations=eff_event_leak,
        spatial_leakage_violations=eff_spatial_leak,
        temporal_leakage_violations=eff_temporal_leak,
        top_feature_correlations=correlations,
        readiness_status=readiness,
        blocking_reasons=tuple(blocking),
    )


def write_dataset_batch(
    samples: list[DatasetSampleRecord],
    *,
    output_dir: Path,
    partition_key: str,
    require_parquet: bool = False,
) -> dict[str, Any]:
    """Write a partitioned dataset batch to Parquet and JSONL.gz with SHA-256."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = [s.model_dump(mode="json") for s in samples]

    jsonl_path = output_dir / f"wildfire_dataset_{partition_key}.jsonl.gz"
    with gzip.open(jsonl_path, "wt", encoding="utf-8") as gz:
        for row in rows:
            gz.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    jsonl_bytes = jsonl_path.read_bytes()
    jsonl_sha = sha256(jsonl_bytes).hexdigest()

    parquet_path: Path | None = None
    parquet_sha: str | None = None
    parquet_size: int | None = None
    try:
        import pyarrow as pa  # type: ignore[import-not-found]
        import pyarrow.parquet as pq  # type: ignore[import-not-found]

        flat_rows = [
            {
                "sample_id": r["sample_id"],
                "grid_id": r["grid_id"],
                "observation_time": r["observation_time"],
                "information_cutoff_time": r["information_cutoff_time"],
                "forecast_horizon": r["forecast_horizon"],
                "fire_target": r["fire_target"],
                "observation_status": r["observation_status"],
                "label_quality": r["label_quality"],
                "independent_event_id": r["independent_event_id"],
                "source_revision": r["source_revision"],
                "is_synthetic": r["is_synthetic"],
                "spatial_support_json": json.dumps(r["spatial_support"], sort_keys=True),
                "meteorological_features_json": json.dumps(
                    r["meteorological_features"], sort_keys=True
                ),
                "drought_features_json": json.dumps(r["drought_features"], sort_keys=True),
                "vegetation_features_json": json.dumps(
                    r["vegetation_features"], sort_keys=True
                ),
                "terrain_features_json": json.dumps(r["terrain_features"], sort_keys=True),
                "provenance_json": json.dumps(r["provenance"], sort_keys=True),
            }
            for r in rows
        ]
        schema = pa.schema(
            [
                ("sample_id", pa.string()),
                ("grid_id", pa.string()),
                ("observation_time", pa.string()),
                ("information_cutoff_time", pa.string()),
                ("forecast_horizon", pa.int64()),
                ("fire_target", pa.int64()),
                ("observation_status", pa.string()),
                ("label_quality", pa.string()),
                ("independent_event_id", pa.string()),
                ("source_revision", pa.string()),
                ("is_synthetic", pa.bool_()),
                ("spatial_support_json", pa.string()),
                ("meteorological_features_json", pa.string()),
                ("drought_features_json", pa.string()),
                ("vegetation_features_json", pa.string()),
                ("terrain_features_json", pa.string()),
                ("provenance_json", pa.string()),
            ]
        )
        table = pa.Table.from_pylist(flat_rows, schema=schema)
        parquet_path = output_dir / f"wildfire_dataset_{partition_key}.parquet"
        pq.write_table(table, parquet_path, compression="snappy")
        pq_bytes = parquet_path.read_bytes()
        parquet_sha = sha256(pq_bytes).hexdigest()
        parquet_size = len(pq_bytes)
    except ImportError as exc:
        if require_parquet:
            raise RuntimeError(
                "PARQUET_REQUIRED_PYARROW_MISSING: pyarrow is required for Parquet batch production."
            ) from exc
        parquet_path = None

    return {
        "partition_key": partition_key,
        "row_count": len(rows),
        "jsonl_gz_path": str(jsonl_path),
        "jsonl_gz_sha256": jsonl_sha,
        "jsonl_gz_size_bytes": len(jsonl_bytes),
        "parquet_path": str(parquet_path) if parquet_path else None,
        "parquet_sha256": parquet_sha,
        "parquet_size_bytes": parquet_size,
    }


def read_dataset_batch_samples(
    *,
    parquet_path: Path | None = None,
    jsonl_gz_path: Path | None = None,
    expected_sha256: str | None = None,
) -> list[DatasetSampleRecord]:
    """Read and validate DatasetSampleRecord rows from a produced Parquet (or JSONL.gz) batch."""
    if parquet_path is not None and parquet_path.is_file():
        raw_bytes = parquet_path.read_bytes()
        if expected_sha256 and sha256(raw_bytes).hexdigest() != expected_sha256.lower():
            raise ValueError(f"Parquet SHA-256 mismatch for {parquet_path.name}")
        import pyarrow.parquet as pq

        table = pq.read_table(parquet_path)
        samples: list[DatasetSampleRecord] = []
        for r in table.to_pylist():
            samples.append(
                DatasetSampleRecord.model_validate(
                    {
                        "sample_id": r["sample_id"],
                        "grid_id": r["grid_id"],
                        "observation_time": r["observation_time"],
                        "information_cutoff_time": r["information_cutoff_time"],
                        "forecast_horizon": int(r["forecast_horizon"]),
                        "fire_target": (
                            int(r["fire_target"]) if r["fire_target"] is not None else None
                        ),
                        "observation_status": r["observation_status"],
                        "label_quality": r["label_quality"],
                        "independent_event_id": r["independent_event_id"],
                        "source_revision": r["source_revision"],
                        "is_synthetic": bool(r["is_synthetic"]),
                        "spatial_support": json.loads(r["spatial_support_json"]),
                        "meteorological_features": json.loads(
                            r["meteorological_features_json"]
                        ),
                        "drought_features": json.loads(r["drought_features_json"]),
                        "vegetation_features": json.loads(r["vegetation_features_json"]),
                        "terrain_features": json.loads(r["terrain_features_json"]),
                        "provenance": json.loads(r["provenance_json"]),
                    }
                )
            )
        return samples

    if jsonl_gz_path is not None and jsonl_gz_path.is_file():
        raw_bytes = jsonl_gz_path.read_bytes()
        if expected_sha256 and sha256(raw_bytes).hexdigest() != expected_sha256.lower():
            raise ValueError(f"JSONL.gz SHA-256 mismatch for {jsonl_gz_path.name}")
        samples = []
        with gzip.open(jsonl_gz_path, "rt", encoding="utf-8") as gz:
            for line in gz:
                line = line.strip()
                if not line:
                    continue
                samples.append(DatasetSampleRecord.model_validate_json(line))
        return samples

    raise FileNotFoundError("Neither parquet_path nor jsonl_gz_path exists.")


CANONICAL_MET_FEATURES: Final[tuple[str, ...]] = (
    "met_temp_2m_c",
    "met_rh_2m_pct",
    "met_wind_10m_ms",
    "met_precip_24h_mm",
)
CANONICAL_DROUGHT_FEATURES: Final[tuple[str, ...]] = (
    "drought_spi_3",
    "drought_spei_3",
    "drought_ssmi_root",
)
CANONICAL_VEG_FEATURES: Final[tuple[str, ...]] = (
    "veg_ndvi_16d",
    "veg_evi_16d",
    "veg_worldcover_forest_frac",
)
CANONICAL_TERRAIN_FEATURES: Final[tuple[str, ...]] = (
    "terrain_elevation_m",
    "terrain_slope_deg",
    "terrain_aspect_sin",
    "terrain_aspect_cos",
)


def _empty_canonical_features() -> dict[str, dict[str, float | None]]:
    """Return canonical feature slots initialized to None (never fabricated/zero-filled)."""
    return {
        "meteorological_features": {k: None for k in CANONICAL_MET_FEATURES},
        "drought_features": {k: None for k in CANONICAL_DROUGHT_FEATURES},
        "vegetation_features": {k: None for k in CANONICAL_VEG_FEATURES},
        "terrain_features": {k: None for k in CANONICAL_TERRAIN_FEATURES},
    }


def make_deterministic_sample_id(
    *,
    grid_id: str,
    information_cutoff_time: datetime,
    forecast_horizon: int,
    source_revision: str,
) -> str:
    """Create deterministic, collision-resistant sample_id."""
    digest = sha256(
        f"{grid_id}|{information_cutoff_time.isoformat()}|{forecast_horizon}|{source_revision}".encode(
            "utf-8"
        )
    ).hexdigest()[:16]
    return f"wf_{grid_id}_{information_cutoff_time.strftime('%Y%m%d')}_{forecast_horizon}h_{digest}"


def _extract_ym_from_pair_key(pair_key: str) -> str:
    """Extract YYYY-MM partition key from canonical pair_key (e.g. NOAA-20_20230715T103000.000Z)."""
    parts = pair_key.split("_", 1)
    if len(parts) == 2 and len(parts[1]) >= 6 and parts[1][:6].isdigit():
        return f"{parts[1][:4]}-{parts[1][4:6]}"
    return "unknown"


def run_batch_dataset_production(
    *,
    verified_pair_keys: list[str] | tuple[str, ...],
    payload_provider: Callable[[str], dict[str, Any] | None],
    output_dir: Path,
    upload_fn: Callable[[str, bytes, str], dict[str, Any]] | None = None,
    feature_lookup: Callable[[str, datetime], dict[str, dict[str, float | None]]] | None = None,
    feature_metadata_lookup: Callable[
        [str, datetime],
        tuple[dict[str, dict[str, float | None]], list[dict[str, Any]]],
    ]
    | None = None,
    already_committed_partitions: set[str] | frozenset[str] | None = None,
    on_partition_committed: Callable[[dict[str, Any]], None] | None = None,
    spatial_accumulator: SpatialCoverageAccumulator | None = None,
    horizons_hours: tuple[int, ...] = (24,),
    min_passes_for_complete_window: int = 2,
    min_valid_pixels: int = DEFAULT_MIN_VALID_PIXELS,
    min_spatial_coverage: float = DEFAULT_MIN_COVERAGE_FRACTION,
    max_cloud_fraction: float = DEFAULT_MAX_CLOUD_FRACTION,
    require_parquet: bool = False,
    cleanup_local_after_upload: bool = True,
    is_synthetic: bool = False,
    wall_clock_check: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Execute bounded-RAM, partition-resumable batch dataset production from verified VIIRS coverage.

    - Groups verified pairs by YYYY-MM partition and processes ONE partition at a time (bounded RAM).
    - Skips partitions already present in `already_committed_partitions` (idempotent cross-session resume).
    - Validates canonical grid and observation identities on every coverage JSON.
    - Classifies each cell-window via the 7-state taxonomy (never coercing UNKNOWN/NOT_OBSERVED to 0).
    - Records explicit 24h target window [t_cutoff, t_cutoff + H) and continuing-fire vs unverified-onset flags.
    - Audits 6-timestamp temporal leakage per sample when `feature_metadata_lookup` is provided.
    - Writes year-month partitioned Parquet + JSONL.gz batches, verifies SHA-256 on upload,
      cleans up local temporary files after verified upload, and calls `on_partition_committed`.
    - NEVER marks `all_partitions_complete=True` if stopped at wall-clock limit.
    """
    if not verified_pair_keys:
        return {
            "status": DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT.value,
            "blocking_reasons": ["no_verified_coverage_pairs"],
            "batches": [],
            "skipped_partitions": [],
            "planned_partitions": [],
            "all_partitions_complete": False,
            "total_samples": 0,
            "positive_samples": 0,
            "valid_negative_samples": 0,
            "unknown_or_excluded_samples": 0,
            "stopped_wall_clock": False,
        }

    # Partition verified pair_keys by YYYY-MM to guarantee bounded RAM (one month at a time)
    pairs_by_partition: dict[str, list[str]] = {}
    for pk in sorted(set(verified_pair_keys)):
        ym_key = _extract_ym_from_pair_key(pk)
        pairs_by_partition.setdefault(ym_key, []).append(pk)

    committed_set = set(already_committed_partitions or set())
    planned_partitions = sorted(pairs_by_partition.keys())
    skipped_partitions: list[str] = []
    committed_batches: list[dict[str, Any]] = []
    rejected_payloads: list[dict[str, Any]] = []
    stopped_wall_clock = False

    total_samples = 0
    total_pos = 0
    total_neg = 0
    total_unk = 0
    total_events: set[str] = set()
    total_leakage_violations = 0
    last_fire_date_by_grid: dict[str, datetime] = {}

    for ym in planned_partitions:
        if ym in committed_set:
            skipped_partitions.append(ym)
            continue
        if wall_clock_check is not None and wall_clock_check():
            stopped_wall_clock = True
            break

        cell_day_buckets: dict[tuple[str, str], dict[str, Any]] = {}
        part_spatial = SpatialCoverageAccumulator() if spatial_accumulator is not None else None
        partition_rejected = 0
        partition_interrupted = False

        for pk in pairs_by_partition[ym]:
            if wall_clock_check is not None and wall_clock_check():
                stopped_wall_clock = True
                partition_interrupted = True
                break
            payload = payload_provider(pk)
            if payload is None:
                rejected_payloads.append({"pair_key": pk, "reason": "missing_payload"})
                partition_rejected += 1
                continue

            schema_ok, errs = validate_processed_coverage_payload(
                payload, expected_pair_key=pk
            )
            if not schema_ok:
                rejected_payloads.append({"pair_key": pk, "reason": ",".join(errs)})
                partition_rejected += 1
                continue

            if part_spatial is not None:
                part_spatial.update_from_payload(
                    payload, source="DATASET_PRODUCTION_STREAM"
                )

            acq_raw = str(payload["acquisition_timestamp_utc"])
            acq_dt = datetime.fromisoformat(acq_raw.replace("Z", "+00:00")).astimezone(UTC)
            day_str = acq_dt.strftime("%Y-%m-%d")
            platform = str(payload.get("platform", "UNKNOWN"))
            src_rev = str(payload.get("source_revision") or "viirs_coverage_v1")

            for rec in payload.get("primary_cell_records", []) or []:
                if not isinstance(rec, dict):
                    continue
                grid_id = str(rec.get("cell_key") or rec.get("grid_id") or "").strip()
                if not grid_id:
                    continue
                counts = rec.get("class_counts")
                if not isinstance(counts, dict):
                    counts = {}
                clear_land = int(counts.get("clear_land", 0) or 0)
                clouds = int(counts.get("clouds", 0) or 0)
                fire_px = (
                    int(counts.get("low_confidence_fire", 0) or 0)
                    + int(counts.get("nominal_confidence_fire", 0) or 0)
                    + int(counts.get("high_confidence_fire", 0) or 0)
                )
                valid_px = clear_land + fire_px
                bkey = (day_str, grid_id)
                bucket = cell_day_buckets.setdefault(
                    bkey,
                    {
                        "day_str": day_str,
                        "grid_id": grid_id,
                        "pass_count": 0,
                        "fire_pixel_count": 0,
                        "clear_land_pixels": 0,
                        "cloud_pixels": 0,
                        "valid_pixel_count": 0,
                        "pair_keys": [],
                        "platforms": set(),
                        "source_revisions": set(),
                        "latest_acq_dt": acq_dt,
                    },
                )
                bucket["pass_count"] += 1
                bucket["fire_pixel_count"] += fire_px
                bucket["clear_land_pixels"] += clear_land
                bucket["cloud_pixels"] += clouds
                bucket["valid_pixel_count"] += valid_px
                bucket["pair_keys"].append(pk)
                bucket["platforms"].add(platform)
                bucket["source_revisions"].add(src_rev)
                if acq_dt > bucket["latest_acq_dt"]:
                    bucket["latest_acq_dt"] = acq_dt

        if partition_interrupted:
            # Do NOT commit a partially-read month partition when stopped by wall-clock limit
            break
        if not cell_day_buckets:
            continue

        # Cluster independent fire events within this partition
        fire_points: list[FireObservationPoint] = []
        for (day_str, grid_id), b in sorted(cell_day_buckets.items()):
            if b["fire_pixel_count"] > 0:
                obs_id = f"{day_str}|{grid_id}"
                fire_points.append(
                    FireObservationPoint(
                        observation_id=obs_id,
                        grid_id=grid_id,
                        observed_at_utc=b["latest_acq_dt"],
                        platform=",".join(sorted(b["platforms"])),
                    )
                )
        event_map = cluster_independent_fire_events(fire_points)
        total_events.update(event_map.values())

        part_samples: list[DatasetSampleRecord] = []
        seen_part_ids: set[str] = set()

        for (day_str, grid_id), b in sorted(cell_day_buckets.items()):
            day_start_utc = datetime.fromisoformat(f"{day_str}T00:00:00+00:00")
            obs_time = day_start_utc + timedelta(hours=24)
            land_sky = b["clear_land_pixels"] + b["fire_pixel_count"] + b["cloud_pixels"]
            cloud_frac = round(b["cloud_pixels"] / land_sky, 6) if land_sky > 0 else None
            spatial_cov = round(b["valid_pixel_count"] / land_sky, 6) if land_sky > 0 else None
            temporal_complete = b["pass_count"] >= min_passes_for_complete_window
            acq_complete = partition_rejected == 0

            obs_status, label_grade, fire_target, qual_reasons = (
                classify_cell_observation_status(
                    fire_pixel_count=b["fire_pixel_count"],
                    pass_count=b["pass_count"],
                    valid_pixel_count=b["valid_pixel_count"],
                    fire_mask_valid=True,
                    cloud_fraction=cloud_frac,
                    spatial_coverage_fraction=spatial_cov,
                    temporal_completeness_verified=temporal_complete,
                    acquisition_complete=acq_complete,
                    min_valid_pixels=min_valid_pixels,
                    min_spatial_coverage=min_spatial_coverage,
                    max_cloud_fraction=max_cloud_fraction,
                )
            )
            ind_event_id = (
                event_map.get(f"{day_str}|{grid_id}")
                if obs_status == WildfireObservationStatus.FIRE_DETECTED
                else None
            )
            source_rev = "+".join(sorted(b["source_revisions"]))[:128]

            # Continuing fire vs unverified new-ignition distinction (Section 10)
            prev_fire_dt = last_fire_date_by_grid.get(grid_id)
            prior_48h_fire = (
                prev_fire_dt is not None
                and timedelta(0) < (day_start_utc - prev_fire_dt) <= timedelta(hours=48)
            )
            if obs_status == WildfireObservationStatus.FIRE_DETECTED:
                last_fire_date_by_grid[grid_id] = day_start_utc

            for horizon in horizons_hours:
                cutoff_time = obs_time - timedelta(hours=horizon)
                sample_id = make_deterministic_sample_id(
                    grid_id=grid_id,
                    information_cutoff_time=cutoff_time,
                    forecast_horizon=horizon,
                    source_revision=source_rev,
                )
                if sample_id in seen_part_ids:
                    continue
                seen_part_ids.add(sample_id)

                feats = _empty_canonical_features()
                feat_meta: list[dict[str, Any]] = []
                if feature_metadata_lookup is not None:
                    matched, feat_meta = feature_metadata_lookup(grid_id, cutoff_time)
                elif feature_lookup is not None:
                    matched = feature_lookup(grid_id, cutoff_time)
                else:
                    matched = {}

                for group_name in (
                    "meteorological_features",
                    "drought_features",
                    "vegetation_features",
                    "terrain_features",
                ):
                    if group_name in matched and isinstance(matched[group_name], dict):
                        for fk, fv in matched[group_name].items():
                            feats[group_name][fk] = fv

                record = DatasetSampleRecord(
                    sample_id=sample_id,
                    grid_id=grid_id,
                    spatial_support={
                        "crs": "EPSG:32635",
                        "resolution_m": 10000,
                        "aoi_reference_sha256": MUGLA_AOI_REFERENCE_SHA256,
                    },
                    observation_time=obs_time,
                    information_cutoff_time=cutoff_time,
                    forecast_horizon=horizon,
                    meteorological_features=feats["meteorological_features"],
                    drought_features=feats["drought_features"],
                    vegetation_features=feats["vegetation_features"],
                    terrain_features=feats["terrain_features"],
                    fire_target=fire_target,  # type: ignore[arg-type]
                    observation_status=obs_status,
                    label_quality=label_grade,
                    independent_event_id=ind_event_id,
                    source_revision=source_rev,
                    provenance={
                        "pair_keys": sorted(set(b["pair_keys"])),
                        "platforms": sorted(b["platforms"]),
                        "pass_count": b["pass_count"],
                        "valid_pixel_count": b["valid_pixel_count"],
                        "fire_pixel_count": b["fire_pixel_count"],
                        "cloud_fraction": cloud_frac,
                        "spatial_coverage_fraction": spatial_cov,
                        "temporal_completeness_verified": temporal_complete,
                        "acquisition_complete": acq_complete,
                        "quality_reasons": list(qual_reasons),
                        "target_window_start_utc": cutoff_time.isoformat(),
                        "target_window_end_utc": obs_time.isoformat(),
                        "prior_48h_fire_detected_in_cell": prior_48h_fire,
                        "new_ignition_onset_verified": False,
                        "target_event_type": (
                            "CONTINUING_FIRE_CANDIDATE"
                            if (fire_target == 1 and prior_48h_fire)
                            else "VIIRS_ACTIVE_FIRE_DETECTION_WINDOW"
                        ),
                    },
                    is_synthetic=is_synthetic,
                )

                # Audit 6-timestamp temporal leakage on every sample when feature metadata exists
                if feat_meta:
                    leaks = validate_sample_temporal_leakage(
                        record,
                        feature_metadata=feat_meta,
                        claim_operational_forecast=False,
                    )
                    if leaks:
                        total_leakage_violations += len(leaks)
                        record = record.model_copy(
                            update={
                                "provenance": {
                                    **record.provenance,
                                    "temporal_leakage_violations": len(leaks),
                                    "temporal_leakage_details": leaks,
                                }
                            }
                        )

                part_samples.append(record)
                total_samples += 1
                if fire_target == 1:
                    total_pos += 1
                elif fire_target == 0:
                    total_neg += 1
                else:
                    total_unk += 1

        batch_info = write_dataset_batch(
            part_samples,
            output_dir=output_dir,
            partition_key=ym,
            require_parquet=require_parquet,
        )
        remote_uploads: dict[str, Any] = {}
        if upload_fn is not None:
            pq_path_str = batch_info.get("parquet_path")
            if pq_path_str:
                pq_path = Path(pq_path_str)
                pq_bytes = pq_path.read_bytes()
                pq_up = upload_fn(pq_path.name, pq_bytes, "application/octet-stream")
                if pq_up.get("local_sha256") and pq_up["local_sha256"] != batch_info["parquet_sha256"]:
                    raise RuntimeError(f"Parquet upload SHA-256 mismatch for {pq_path.name}")
                remote_uploads["parquet"] = pq_up
            gz_path = Path(batch_info["jsonl_gz_path"])
            gz_bytes = gz_path.read_bytes()
            gz_up = upload_fn(gz_path.name, gz_bytes, "application/gzip")
            if gz_up.get("local_sha256") and gz_up["local_sha256"] != batch_info["jsonl_gz_sha256"]:
                raise RuntimeError(f"JSONL.gz upload SHA-256 mismatch for {gz_path.name}")
            remote_uploads["jsonl_gz"] = gz_up

            if cleanup_local_after_upload:
                if pq_path_str:
                    Path(pq_path_str).unlink(missing_ok=True)
                gz_path.unlink(missing_ok=True)
                batch_info["local_temp_cleaned"] = True

        batch_info["remote_uploads"] = remote_uploads
        batch_info["committed_at_utc"] = datetime.now(UTC).isoformat()
        if spatial_accumulator is not None and part_spatial is not None:
            spatial_accumulator.merge_from(part_spatial)
        committed_batches.append(batch_info)
        committed_set.add(ym)
        if on_partition_committed is not None:
            on_partition_committed(batch_info)

        # Explicitly release partition RAM before next month
        del cell_day_buckets, part_samples, part_spatial

    all_partitions_complete = (
        not stopped_wall_clock
        and len(planned_partitions) > 0
        and set(planned_partitions).issubset(committed_set)
    )

    blocking: list[str] = []
    if is_synthetic:
        blocking.append("synthetic_test_fixture_only")
    if total_samples == 0 and not skipped_partitions:
        blocking.append("zero_samples_produced")
    if total_pos == 0 and not skipped_partitions:
        blocking.append("zero_positive_fire_samples")
    if total_neg == 0 and not skipped_partitions:
        blocking.append("zero_valid_negative_samples")
    if total_leakage_violations > 0:
        blocking.append(f"temporal_leakage_violations:{total_leakage_violations}")
    if stopped_wall_clock or not all_partitions_complete:
        blocking.append("stopped_wall_clock_or_incomplete_partitions")

    status = (
        DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT.value
        if blocking
        else DatasetReadinessStatus.REVIEW_REQUIRED_WITH_LIMITATIONS.value
    )
    return {
        "status": status,
        "blocking_reasons": blocking,
        "batches": committed_batches,
        "skipped_partitions": skipped_partitions,
        "planned_partitions": planned_partitions,
        "all_partitions_complete": all_partitions_complete,
        "total_samples": total_samples,
        "positive_samples": total_pos,
        "valid_negative_samples": total_neg,
        "unknown_or_excluded_samples": total_unk,
        "independent_fire_events": len(total_events),
        "temporal_leakage_violations": total_leakage_violations,
        "rejected_payload_count": len(rejected_payloads),
        "stopped_wall_clock": stopped_wall_clock,
        "spatial_coverage_state": (
            spatial_accumulator.to_state_dict() if spatial_accumulator is not None else None
        ),
    }


def run_dataset_qa_and_split(
    *,
    batch_files: list[dict[str, Any]],
    aoi_coverage_label: str,
    is_synthetic: bool = False,
    embargo_hours: int = 72,
    spatial_holdout_grids: set[str] | None = None,
    min_positive_events_for_training: int = 30,
    train_end_utc: datetime | None = None,
    val_end_utc: datetime | None = None,
) -> tuple[DatasetQualityReport, dict[str, Any]]:
    """Load real produced Parquet/JSONL.gz batches, build chronological split, and compute QA."""
    all_samples: list[DatasetSampleRecord] = []
    for bf in batch_files:
        pq_p = Path(bf["parquet_path"]) if bf.get("parquet_path") else None
        gz_p = Path(bf["jsonl_gz_path"]) if bf.get("jsonl_gz_path") else None
        exp_sha = bf.get("parquet_sha256") if (pq_p and pq_p.is_file()) else bf.get("jsonl_gz_sha256")
        all_samples.extend(
            read_dataset_batch_samples(
                parquet_path=pq_p,
                jsonl_gz_path=gz_p,
                expected_sha256=str(exp_sha) if exp_sha else None,
            )
        )

    if not all_samples:
        empty_split = {
            "schema_version": "afet360.wildfire.training_split_manifest.v1",
            "strategy": "CHRONOLOGICAL_EMBARGO_EVENT_GROUPED_WITH_SPATIAL_HOLDOUT",
            "random_split_prohibited": True,
            "preprocessing_fit_scope": "TRAINING_FOLD_ONLY",
            "effective_embargo_hours": embargo_hours,
            "counts": {},
            "assignments": {},
            "manifest_sha256": sha256(b"{}").hexdigest(),
        }
        qa = build_dataset_quality_report(
            samples=[],
            split_manifest=empty_split,
            aoi_coverage_label=aoi_coverage_label,
            is_synthetic=is_synthetic,
            min_positive_events_for_training=min_positive_events_for_training,
        )
        return qa, empty_split

    cutoffs = sorted(s.information_cutoff_time for s in all_samples)
    if train_end_utc is None or val_end_utc is None:
        t_min, t_max = cutoffs[0], cutoffs[-1]
        span = t_max - t_min
        if span <= timedelta(hours=embargo_hours * 2):
            train_end_utc = t_min + span * 0.6
            val_end_utc = t_min + span * 0.8
        else:
            train_end_utc = t_min + span * 0.6
            val_end_utc = t_min + span * 0.8

    if spatial_holdout_grids is None:
        unique_grids = sorted({s.grid_id for s in all_samples})
        holdout_n = max(1, len(unique_grids) // 10) if len(unique_grids) >= 5 else 0
        spatial_holdout_grids = set(unique_grids[-holdout_n:]) if holdout_n > 0 else set()

    split_manifest = build_event_grouped_chronological_split(
        all_samples,
        train_end_utc=train_end_utc,
        val_end_utc=val_end_utc,
        embargo_hours=embargo_hours,
        spatial_holdout_grids=spatial_holdout_grids,
    )
    qa_report = build_dataset_quality_report(
        samples=all_samples,
        split_manifest=split_manifest,
        aoi_coverage_label=aoi_coverage_label,
        is_synthetic=is_synthetic,
        min_positive_events_for_training=min_positive_events_for_training,
    )
    return qa_report, split_manifest
