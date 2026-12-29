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
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, Final

from .contracts import (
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


def build_dataset_quality_report(
    *,
    samples: list[DatasetSampleRecord],
    split_manifest: dict[str, Any],
    aoi_coverage_label: str,
    temporal_leakage_violations: int = 0,
    spatial_leakage_violations: int = 0,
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
    yearly: Counter[str] = Counter()
    monthly: Counter[str] = Counter()

    all_feature_keys: set[str] = set()
    for s in samples:
        if s.sample_id in seen_ids:
            dupes += 1
        seen_ids.add(s.sample_id)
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
        for group_dict in (
            s.meteorological_features,
            s.drought_features,
            s.vegetation_features,
            s.terrain_features,
        ):
            all_feature_keys.update(group_dict.keys())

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
    if len(event_ids) < min_positive_events_for_training:
        blocking.append(
            f"insufficient_independent_fire_events:{len(event_ids)}<{min_positive_events_for_training}"
        )
    if neg == 0:
        blocking.append("zero_verified_negative_labels")
    if temporal_leakage_violations > 0:
        blocking.append(f"temporal_leakage_violations:{temporal_leakage_violations}")
    if spatial_leakage_violations > 0:
        blocking.append(f"spatial_leakage_violations:{spatial_leakage_violations}")
    if dupes > 0:
        blocking.append(f"duplicate_samples:{dupes}")

    readiness = (
        DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT
        if blocking
        else DatasetReadinessStatus.REVIEW_REQUIRED_WITH_LIMITATIONS
    )

    raw_counts = split_manifest.get("counts", {})
    split_sizes = {str(k): int(v) for k, v in raw_counts.items()}

    return DatasetQualityReport(
        generated_at_utc=datetime.now(UTC),
        is_synthetic=is_synthetic,
        total_unique_samples=total,
        positive_labels=pos,
        valid_negative_labels=neg,
        unknown_or_excluded_labels=unknown,
        independent_fire_events=len(event_ids),
        class_imbalance_ratio=imbalance,
        aoi_coverage_label=aoi_coverage_label,
        yearly_counts=dict(sorted(yearly.items())),
        monthly_counts=dict(sorted(monthly.items())),
        feature_missingness=missingness,
        qc_rejected_count=qc_rejected,
        duplicate_sample_count=dupes,
        split_sizes=split_sizes,
        spatial_leakage_violations=spatial_leakage_violations,
        temporal_leakage_violations=temporal_leakage_violations,
        top_feature_correlations=correlations,
        readiness_status=readiness,
        blocking_reasons=tuple(blocking),
    )


def write_dataset_batch(
    samples: list[DatasetSampleRecord],
    *,
    output_dir: Path,
    partition_key: str,
) -> dict[str, Any]:
    """Write a partitioned dataset batch to Parquet (if pyarrow is available) and JSONL.gz."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = [s.model_dump(mode="json") for s in samples]

    jsonl_path = output_dir / f"wildfire_dataset_{partition_key}.jsonl.gz"
    with gzip.open(jsonl_path, "wt", encoding="utf-8") as gz:
        for row in rows:
            gz.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    jsonl_sha = sha256(jsonl_path.read_bytes()).hexdigest()

    parquet_path: Path | None = None
    parquet_sha: str | None = None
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
        table = pa.Table.from_pylist(flat_rows)
        parquet_path = output_dir / f"wildfire_dataset_{partition_key}.parquet"
        pq.write_table(table, parquet_path, compression="snappy")
        parquet_sha = sha256(parquet_path.read_bytes()).hexdigest()
    except ImportError:
        parquet_path = None

    return {
        "partition_key": partition_key,
        "row_count": len(rows),
        "jsonl_gz_path": str(jsonl_path),
        "jsonl_gz_sha256": jsonl_sha,
        "parquet_path": str(parquet_path) if parquet_path else None,
        "parquet_sha256": parquet_sha,
    }
