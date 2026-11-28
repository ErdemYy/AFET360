"""Scientific feature engineering, alignment, and training-only preprocessing contracts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import math
from statistics import median
from typing import Literal
from uuid import UUID

from afet360_api.wildfire.catalog import (
    WORLDCOVER_CLASSES,
    wind_components_from_speed_dir,
)

from .contracts import (
    AggregationMethod,
    MissingReason,
    SpatialAlignmentRecord,
)

VNP13A1_FILL_VALUES: frozenset[int] = frozenset({-15000, -13000})
VNP13A1_SCALE_FACTOR = 0.0001
VNP13A1_QA_SNOW_ICE_RANK = 8
VNP13A1_QA_CLOUD_RANK = 9
VNP13A1_QA_WATER_RANK = -4
VNP13A1_MAX_ACCEPTED_QA_RANK = 4

WORLDCOVER_2021_PUBLISHED_AT = datetime(2022, 10, 1, 0, 0, tzinfo=UTC)
GFS_SUPPORTED_LEADS_HOURS: frozenset[int] = frozenset({12, 30, 54, 78})


class SeriesMixingError(ValueError):
    """Raised when incompatible meteorological series (e.g. ERA5 & ERA5-Land) are mixed."""


class PreprocessingLeakageError(ValueError):
    """Raised when validation or test split data is passed to preprocessing fit."""


@dataclass(frozen=True)
class DeaccumulatedStep:
    timestamp: datetime
    value: float | None
    missing_reason: MissingReason | None = None


def assert_distinct_meteorology_series(
    source_datasets: set[str], *, allow_unverified_lapse_rate: bool = False
) -> None:
    """Enforce strict separation between Open-Meteo ERA5 and CDS ERA5-Land."""
    if allow_unverified_lapse_rate:
        raise SeriesMixingError(
            "Unverified DEM lapse-rate temperature adjustment across series is prohibited"
        )
    if (
        "open_meteo_era5_reanalysis" in source_datasets
        and "cds_era5_land_reanalysis" in source_datasets
    ):
        raise SeriesMixingError(
            "Open-Meteo ERA5 (0.25 deg) and CDS ERA5-Land (0.1 deg) must never be merged into one series"
        )


def deaccumulate_era5_land_series(
    hourly_points: list[tuple[datetime, float]],
    *,
    variable: Literal["tp", "ssrd"],
    tolerance: float = 1e-9,
) -> list[DeaccumulatedStep]:
    """Deaccumulate CDS ERA5-Land hourly accumulated `tp` (m -> mm) or `ssrd` (J/m2 -> W/m2).

    ERA5-Land accumulates from 00:00 UTC and resets at 01:00 UTC (so 01:00 UTC represents
    the first hour of the new accumulation day and 00:00 UTC is the final 24h cumulative total).
    Negative non-reset differences are NEVER silently clipped to 0; they are flagged
    as `MissingReason.INVALID_MEASUREMENT`.
    """
    if not hourly_points:
        return []
    ordered = sorted(hourly_points, key=lambda item: item[0])
    out: list[DeaccumulatedStep] = []
    prev_val: float | None = None
    for idx, (ts, raw_val) in enumerate(ordered):
        if not math.isfinite(raw_val) or raw_val < -tolerance:
            out.append(DeaccumulatedStep(ts, None, MissingReason.INVALID_MEASUREMENT))
            prev_val = None
            continue
        is_reset_hour = ts.astimezone(UTC).hour == 1
        if idx == 0 or is_reset_hour or prev_val is None:
            delta = raw_val
        else:
            delta = raw_val - prev_val
        if delta < -tolerance:
            # Never silently clip negative non-reset deltas to 0.
            out.append(DeaccumulatedStep(ts, None, MissingReason.INVALID_MEASUREMENT))
            prev_val = raw_val
            continue
        safe_delta = max(0.0, delta)
        if variable == "tp":
            converted = round(safe_delta * 1000.0, 6)  # m -> mm
        else:
            converted = round(safe_delta / 3600.0, 6)  # J/m2 over 1h -> W/m2
        out.append(DeaccumulatedStep(ts, converted, None))
        prev_val = raw_val
    return out


def validate_gfs_lead_alignment(
    *,
    run_time_utc: datetime,
    lead_hours: int,
    issue_time_utc: datetime,
    horizon_hours: int,
    treat_lead_as_outcome_average: bool = False,
    apcp_intervals_present: tuple[int, ...] = (),
    expected_apcp_intervals: tuple[int, ...] = (),
    publication_evidence: Literal["VERIFIED_PUBLICATION_PROOF", "S3_LAST_MODIFIED_ONLY", "UNVERIFIED"] = "S3_LAST_MODIFIED_ONLY",
) -> dict[str, object]:
    """Validate NOAA GFS lead metadata, APCP interval completeness, and strict-as-of gate."""
    if treat_lead_as_outcome_average:
        raise ValueError(
            "A single GFS lead (e.g. f012/f030/f054/f078) cannot be treated as a 24/48/72h outcome average"
        )
    if lead_hours not in GFS_SUPPORTED_LEADS_HOURS:
        raise ValueError(f"Unsupported GFS lead f{lead_hours:03d}; expected one of {sorted(GFS_SUPPORTED_LEADS_HOURS)}")
    if run_time_utc > issue_time_utc:
        raise ValueError("GFS forecast run_time_utc cannot be after forecast_issue_time")
    missing_intervals = sorted(set(expected_apcp_intervals) - set(apcp_intervals_present))
    strict_as_of_eligible = publication_evidence == "VERIFIED_PUBLICATION_PROOF"
    return {
        "run_time_utc": run_time_utc.isoformat(),
        "lead_hours": lead_hours,
        "horizon_hours": horizon_hours,
        "apcp_complete": len(missing_intervals) == 0,
        "missing_apcp_intervals": missing_intervals,
        "strict_as_of_eligible": strict_as_of_eligible,
        "publication_evidence": publication_evidence,
    }


@dataclass(frozen=True)
class Vnp13a1PixelSample:
    ndvi_raw: int
    evi_raw: int | None
    qa_rank: int


def compute_vnp13a1_vegetation_features(
    *,
    pixels: list[Vnp13a1PixelSample],
    composite_end_utc: datetime,
    issue_time_utc: datetime,
    previous_valid_ndvi: float | None = None,
    seasonal_reference_ndvi: float | None = None,
) -> dict[str, tuple[float | None, MissingReason | None]]:
    """Compute VNP13A1 v002 NDVI/EVI features with strict fill-value and QA rank filtering.

    - Rejects dual fill values (-15000, -13000).
    - Rejects rank 8 (snow/ice), rank 9 (cloud), water (-4), and rank > 4.
    - NEVER assigns NDVI = 0.0 to cloudy or fill-rejected cells.
    """
    age_days = (issue_time_utc - composite_end_utc).total_seconds() / 86400.0
    if age_days < 0.0:
        return {
            "vnp13a1_ndvi_latest": (None, MissingReason.LEAKAGE_BLOCKED),
            "vnp13a1_evi_latest": (None, MissingReason.LEAKAGE_BLOCKED),
            "vnp13a1_ndvi_delta_prev": (None, MissingReason.LEAKAGE_BLOCKED),
            "vnp13a1_ndvi_seasonal_anomaly": (None, MissingReason.LEAKAGE_BLOCKED),
            "vnp13a1_veg_quality_fraction": (None, MissingReason.LEAKAGE_BLOCKED),
            "vnp13a1_obs_age_days": (None, MissingReason.LEAKAGE_BLOCKED),
        }
    if not pixels:
        return {
            "vnp13a1_ndvi_latest": (None, MissingReason.MISSING_SOURCE_OBSERVATION),
            "vnp13a1_evi_latest": (None, MissingReason.MISSING_SOURCE_OBSERVATION),
            "vnp13a1_ndvi_delta_prev": (None, MissingReason.INSUFFICIENT_HISTORY),
            "vnp13a1_ndvi_seasonal_anomaly": (None, MissingReason.MISSING_SOURCE_OBSERVATION),
            "vnp13a1_veg_quality_fraction": (None, MissingReason.MISSING_SOURCE_OBSERVATION),
            "vnp13a1_obs_age_days": (None, MissingReason.MISSING_SOURCE_OBSERVATION),
        }

    land_pixels = [p for p in pixels if p.qa_rank != VNP13A1_QA_WATER_RANK]
    if not land_pixels:
        return {
            "vnp13a1_ndvi_latest": (None, MissingReason.OUTSIDE_VALID_SPATIAL_SUPPORT),
            "vnp13a1_evi_latest": (None, MissingReason.OUTSIDE_VALID_SPATIAL_SUPPORT),
            "vnp13a1_ndvi_delta_prev": (None, MissingReason.OUTSIDE_VALID_SPATIAL_SUPPORT),
            "vnp13a1_ndvi_seasonal_anomaly": (None, MissingReason.OUTSIDE_VALID_SPATIAL_SUPPORT),
            "vnp13a1_veg_quality_fraction": (0.0, None),
            "vnp13a1_obs_age_days": (round(age_days, 4), None),
        }

    valid_ndvi: list[float] = []
    valid_evi: list[float] = []
    cloud_or_snow_count = 0
    fill_count = 0
    for px in land_pixels:
        if px.ndvi_raw in VNP13A1_FILL_VALUES:
            fill_count += 1
            continue
        if px.qa_rank in {VNP13A1_QA_CLOUD_RANK, VNP13A1_QA_SNOW_ICE_RANK}:
            cloud_or_snow_count += 1
            continue
        if 0 <= px.qa_rank <= VNP13A1_MAX_ACCEPTED_QA_RANK:
            scaled_ndvi = px.ndvi_raw * VNP13A1_SCALE_FACTOR
            if -0.2 <= scaled_ndvi <= 1.0:
                valid_ndvi.append(scaled_ndvi)
            if px.evi_raw is not None and px.evi_raw not in VNP13A1_FILL_VALUES:
                scaled_evi = px.evi_raw * VNP13A1_SCALE_FACTOR
                if -0.2 <= scaled_evi <= 1.0:
                    valid_evi.append(scaled_evi)

    quality_frac = round(len(valid_ndvi) / len(land_pixels), 6)
    if not valid_ndvi:
        reason = (
            MissingReason.CLOUD_CONTAMINATION
            if cloud_or_snow_count > 0
            else MissingReason.FILL_VALUE_REJECTED
            if fill_count > 0
            else MissingReason.INVALID_MEASUREMENT
        )
        return {
            "vnp13a1_ndvi_latest": (None, reason),
            "vnp13a1_evi_latest": (None, reason),
            "vnp13a1_ndvi_delta_prev": (None, reason),
            "vnp13a1_ndvi_seasonal_anomaly": (None, reason),
            "vnp13a1_veg_quality_fraction": (quality_frac, None),
            "vnp13a1_obs_age_days": (round(age_days, 4), None),
        }

    ndvi_mean = round(sum(valid_ndvi) / len(valid_ndvi), 6)
    evi_mean = round(sum(valid_evi) / len(valid_evi), 6) if valid_evi else None
    delta_prev = (
        round(ndvi_mean - previous_valid_ndvi, 6) if previous_valid_ndvi is not None else None
    )
    anomaly = (
        round(ndvi_mean - seasonal_reference_ndvi, 6)
        if seasonal_reference_ndvi is not None
        else None
    )
    return {
        "vnp13a1_ndvi_latest": (ndvi_mean, None),
        "vnp13a1_evi_latest": (
            evi_mean,
            None if evi_mean is not None else MissingReason.MISSING_SOURCE_VARIABLE,
        ),
        "vnp13a1_ndvi_delta_prev": (
            delta_prev,
            None if delta_prev is not None else MissingReason.INSUFFICIENT_HISTORY,
        ),
        "vnp13a1_ndvi_seasonal_anomaly": (
            anomaly,
            None if anomaly is not None else MissingReason.INSUFFICIENT_HISTORY,
        ),
        "vnp13a1_veg_quality_fraction": (quality_frac, None),
        "vnp13a1_obs_age_days": (round(age_days, 4), None),
    }


def compute_circular_aspect_stats(aspect_degrees: list[float]) -> tuple[float, float, float]:
    """Compute circular (northness=cos, eastness=sin, circular_mean_deg) for angular aspect.

    Never uses arithmetic degree mean, which breaks continuity at 0/360 degrees.
    """
    valid = [deg for deg in aspect_degrees if math.isfinite(deg)]
    if not valid:
        raise ValueError("At least one finite aspect degree is required")
    cos_mean = sum(math.cos(math.radians(d)) for d in valid) / len(valid)
    sin_mean = sum(math.sin(math.radians(d)) for d in valid) / len(valid)
    mean_rad = math.atan2(sin_mean, cos_mean)
    mean_deg = math.degrees(mean_rad) % 360.0
    return round(cos_mean, 6), round(sin_mean, 6), round(mean_deg, 6)


def compute_worldcover_fractions(class_pixel_counts: dict[int, int]) -> dict[str, float]:
    """Validate official ESA WorldCover 2021 v200 class codes and compute zonal fractions."""
    unknown = set(class_pixel_counts.keys()) - set(WORLDCOVER_CLASSES.keys())
    if unknown:
        raise ValueError(f"Unknown ESA WorldCover class codes: {sorted(unknown)}")
    total = sum(class_pixel_counts.values())
    if total <= 0:
        raise ValueError("WorldCover pixel total must be positive")
    return {
        "wc2021_tree_cover_frac": round(class_pixel_counts.get(10, 0) / total, 6),
        "wc2021_shrubland_frac": round(class_pixel_counts.get(20, 0) / total, 6),
        "wc2021_grassland_frac": round(class_pixel_counts.get(30, 0) / total, 6),
        "wc2021_cropland_frac": round(class_pixel_counts.get(40, 0) / total, 6),
        "wc2021_built_up_frac": round(class_pixel_counts.get(50, 0) / total, 6),
        "wc2021_bare_ground_frac": round(class_pixel_counts.get(60, 0) / total, 6),
        "wc2021_water_frac": round(class_pixel_counts.get(80, 0) / total, 6),
    }


def compute_seasonality_features(issue_time_utc: datetime) -> dict[str, float]:
    """Deterministic cyclic day-of-year encoding at forecast_issue_time."""
    doy = issue_time_utc.astimezone(UTC).timetuple().tm_yday
    angle = 2.0 * math.pi * (doy / 365.25)
    return {
        "season_doy_sin": round(math.sin(angle), 6),
        "season_doy_cos": round(math.cos(angle), 6),
    }


def compute_wind_vector_means(speed_dir_pairs: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Compute vector-averaged (u10, v10) and scalar mean wind speed in m/s."""
    if not speed_dir_pairs:
        raise ValueError("Wind series cannot be empty")
    us: list[float] = []
    vs: list[float] = []
    speeds: list[float] = []
    for speed_ms, dir_deg in speed_dir_pairs:
        u, v = wind_components_from_speed_dir(speed_ms, dir_deg)
        us.append(u)
        vs.append(v)
        speeds.append(speed_ms)
    return (
        round(sum(us) / len(us), 6),
        round(sum(vs) / len(vs), 6),
        round(sum(speeds) / len(speeds), 6),
    )


def build_spatial_alignment_record(
    *,
    source_crs: str,
    source_resolution: str,
    target_resolution_m: int,
    variable_kind: Literal["CONTINUOUS", "CATEGORICAL", "ANGULAR", "POINT_COUNT"],
    aggregation_method: AggregationMethod,
    weighting_method: str,
    valid_area_m2: float,
    coverage_fraction: float,
) -> SpatialAlignmentRecord:
    """Create a validated SpatialAlignmentRecord with coarse-to-fine downscaling disclosure."""
    warning: str | None = None
    if "0.25 deg" in source_resolution and target_resolution_m <= 5000:
        warning = (
            "Coarse 0.25 deg meteorology aligned to 5 km sensitivity grid is NOT independent 5 km "
            "measurement resolution; no new spatial information was created."
        )
    quality: Literal["VALID", "PARTIAL", "LOW_SUPPORT", "INVALID"] = (
        "VALID"
        if coverage_fraction >= 0.8
        else "PARTIAL"
        if coverage_fraction >= 0.5
        else "LOW_SUPPORT"
        if coverage_fraction > 0.0
        else "INVALID"
    )
    return SpatialAlignmentRecord(
        source_crs=source_crs,
        target_crs="EPSG:32635",
        source_resolution=source_resolution,
        target_resolution_m=target_resolution_m,
        variable_kind=variable_kind,
        aggregation_method=aggregation_method,
        weighting_method=weighting_method,
        valid_area_m2=valid_area_m2,
        coverage_fraction=coverage_fraction,
        quality_status=quality,
        downscaling_warning=warning,
    )


class TrainingOnlyImputer:
    """Leakage-safe median imputation contract: fit ONLY on TRAIN split samples."""

    def __init__(self) -> None:
        self._medians: dict[str, float] = {}
        self._fitted_train_ids: frozenset[UUID] = frozenset()

    @property
    def is_fitted(self) -> bool:
        return bool(self._medians)

    def fit(
        self,
        *,
        rows: list[tuple[UUID, str, dict[str, float | None]]],
    ) -> dict[str, float]:
        """Fit feature medians strictly on rows labeled split=='TRAIN'."""
        non_train = [sid for sid, split, _ in rows if split != "TRAIN"]
        if non_train:
            raise PreprocessingLeakageError(
                f"TrainingOnlyImputer.fit received {len(non_train)} non-TRAIN samples (preprocessing leakage)"
            )
        buckets: dict[str, list[float]] = {}
        train_ids: list[UUID] = []
        for sid, _, values in rows:
            train_ids.append(sid)
            for feat_id, val in values.items():
                if val is not None and math.isfinite(val):
                    buckets.setdefault(feat_id, []).append(val)
        self._medians = {k: round(float(median(v)), 6) for k, v in buckets.items() if v}
        self._fitted_train_ids = frozenset(train_ids)
        return dict(self._medians)

    def transform_row(self, values: dict[str, float | None]) -> tuple[dict[str, float | None], dict[str, bool]]:
        """Transform a row using training-only medians while returning an explicit imputed mask."""
        if not self._fitted_train_ids:
            raise RuntimeError("TrainingOnlyImputer must be fit on TRAIN split before transform")
        out: dict[str, float | None] = {}
        imputed_mask: dict[str, bool] = {}
        for feat_id, val in values.items():
            if val is not None:
                out[feat_id] = val
                imputed_mask[feat_id] = False
            elif feat_id in self._medians:
                out[feat_id] = self._medians[feat_id]
                imputed_mask[feat_id] = True
            else:
                out[feat_id] = None
                imputed_mask[feat_id] = False
        return out, imputed_mask
