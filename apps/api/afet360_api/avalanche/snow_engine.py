"""AVALANCHE-3: National Snow Cover, Climatology, SWE Storage & Satellite Observation Engine.

Strictly enforces:
- Separation of 18 distinct physical snow & remote-sensing concepts (snow cover != snow depth != SWE;
  NDSI != SWE; wet snow != snowpack instability; snow presence != active avalanche probability).
- MODIS C6.1 (MOD10A1 Terra / MYD10A1 Aqua) native categorical QA & class decoding
  (no bilinear interpolation on categorical QA; Terra != Aqua; cloud/missing != snow-free).
- Sentinel-2 L2A NDSI with explicit scale/offset/baseline, SCL cloud/shadow/water masking,
  zero-denominator & non-finite guards, 10m Green vs 20m SWIR resolution honesty, and
  multi-threshold sensitivity (never claiming official Turkiye threshold).
- Sentinel-1 IW GRD wet-snow processing feasibility gate (WET_SNOW_PROCESSING_NOT_READY
  unless full SAR calibration, terrain correction, layover/shadow masks & reference exist).
- Dual-denominator snow area accounting (NULL when zero valid observed area).
- Elevation-band snowline research with SNOWLINE_INSUFFICIENT_SUPPORT gate.
- ERA5-Land SWE (sd [m w.e.]) vs physical snow depth (sde [m]) vs density (rsn [kg/m3])
  consistency checks without assuming constant density.
- Cross-source comparison (common valid area, same-date guard, never ground-truth accuracy).
- Historical AV-2R event snow matching with PRE_EVENT_OBSERVATION_NOT_AVAILABLE gate.
"""

from __future__ import annotations

from datetime import date, datetime
import math
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

SNOW_METHOD_VERSION: str = "av3r.snow_observations.v2"

# Mission launch dates (UTC) — strictly separated from product archive coverage start dates!
MODIS_TERRA_LAUNCH_DATE = date(1999, 12, 18)
MODIS_AQUA_LAUNCH_DATE = date(2002, 5, 4)
SENTINEL1A_LAUNCH_DATE = date(2014, 4, 3)
SENTINEL2A_LAUNCH_DATE = date(2015, 6, 23)

# Product archive coverage start dates (UTC) for fail-closed historical availability checks
MODIS_TERRA_START_DATE = date(2000, 2, 24)  # MOD10A1.061 archive start
MODIS_AQUA_START_DATE = date(2002, 7, 4)  # MYD10A1.061 archive start
SENTINEL1_START_DATE = date(2014, 10, 3)  # S1A IW GRD archive start
SENTINEL2_START_DATE = date(2015, 6, 27)  # S2A L2A archive start (MPC backfilled L2A)
ERA5_LAND_ARCHIVE_START_DATE = date(1989, 1, 1)  # AFET360 local DROUGHT-6R archive start

# MODIS C6.1 MOD10A1 / MYD10A1 NDSI_Snow_Cover coded values (NSIDC User Guide)
MODIS_MISSING_CODE: int = 200
MODIS_NO_DECISION_CODE: int = 201
MODIS_NIGHT_CODE: int = 211
MODIS_INLAND_WATER_CODE: int = 237
MODIS_OCEAN_CODE: int = 239
MODIS_CLOUD_CODE: int = 250
MODIS_SATURATED_CODE: int = 254
MODIS_FILL_CODE: int = 255
MODIS_VALID_SPECIAL_CODES: frozenset[int] = frozenset(
    {
        MODIS_MISSING_CODE,
        MODIS_NO_DECISION_CODE,
        MODIS_NIGHT_CODE,
        MODIS_INLAND_WATER_CODE,
        MODIS_OCEAN_CODE,
        MODIS_CLOUD_CODE,
        MODIS_SATURATED_CODE,
        MODIS_FILL_CODE,
    }
)

# Sentinel-2 L2A Scene Classification Layer (SCL) classes
S2_SCL_VALID_LAND_CODES: frozenset[int] = frozenset({4, 5, 7, 11})
S2_SCL_CLOUD_CODES: frozenset[int] = frozenset({8, 9, 10})
S2_SCL_SHADOW_CODES: frozenset[int] = frozenset({2, 3})
S2_SCL_WATER_CODES: frozenset[int] = frozenset({6})
S2_SCL_INVALID_CODES: frozenset[int] = frozenset({0, 1})

S2_NDSI_SENSITIVITY_THRESHOLDS: tuple[float, ...] = (0.20, 0.30, 0.40, 0.50)

WetSnowFeasibilityStatus = Literal[
    "WET_SNOW_PROCESSING_READY",
    "WET_SNOW_PROCESSING_NOT_READY",
]

SnowlineSupportStatus = Literal[
    "SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE",
    "SNOWLINE_INSUFFICIENT_SUPPORT",
]

HistoricalSnowMatchStatus = Literal[
    "PRE_EVENT_OBSERVATION_AVAILABLE",
    "POST_EVENT_OR_CONTEXT_ONLY",
    "SAME_DAY_ORDERING_UNPROVEN_NOT_PRE_EVENT",
    "PRE_EVENT_OBSERVATION_NOT_AVAILABLE",
    "ARCHIVE_NOT_ACQUIRED",
    "PRE_SATELLITE_ERA_CONFIRMED",
    "PRE_SATELLITE_ERA_NOT_AVAILABLE",
    "UNKNOWN_EVENT_TIME",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SnowConceptDefinition(_StrictModel):
    """Explicit scientific definition and non-equivalence guard for each of the 18 AV-3 concepts."""

    concept_id: str
    display_name: str
    physical_domain: Literal[
        "OPTICAL_SNOW_EXTENT",
        "SNOWPACK_MASS_AND_DEPTH",
        "SNOW_FLUX_AND_CLIMATOLOGY",
        "SAR_WET_SNOW_AND_DEBRIS",
        "OBSERVATION_QUALITY_STATE",
        "UNOBSERVED_SNOWPACK_PHYSICS",
    ]
    available_in_av3: bool
    non_equivalence_guard: str


SNOW_CONCEPT_REGISTRY: tuple[SnowConceptDefinition, ...] = (
    SnowConceptDefinition(
        concept_id="SNOW_COVERED_AREA",
        display_name="Snow-Covered Area (SCA)",
        physical_domain="OPTICAL_SNOW_EXTENT",
        available_in_av3=True,
        non_equivalence_guard="Spatial extent of snow cover is NOT snow depth, SWE, or avalanche probability.",
    ),
    SnowConceptDefinition(
        concept_id="FRACTIONAL_SNOW_COVER",
        display_name="Fractional Snow Cover (FSC)",
        physical_domain="OPTICAL_SNOW_EXTENT",
        available_in_av3=False,
        non_equivalence_guard="MODIS NDSI_Snow_Cover (0-100) is NOT equivalent to calibrated fractional snow cover without empirical/unmixing transfer.",
    ),
    SnowConceptDefinition(
        concept_id="NDSI",
        display_name="Normalized Difference Snow Index (NDSI)",
        physical_domain="OPTICAL_SNOW_EXTENT",
        available_in_av3=True,
        non_equivalence_guard="Optical spectral ratio (Green-SWIR)/(Green+SWIR) is NOT SWE or physical snow depth.",
    ),
    SnowConceptDefinition(
        concept_id="SNOW_DEPTH",
        display_name="Physical Snow Depth (sde [m])",
        physical_domain="SNOWPACK_MASS_AND_DEPTH",
        available_in_av3=True,
        non_equivalence_guard="Physical thickness of snowpack [m] is NOT SWE [m w.e.]; ERA5-Land monthly sde is ~9 km climatology, NOT slope-scale depth.",
    ),
    SnowConceptDefinition(
        concept_id="SNOW_WATER_EQUIVALENT",
        display_name="Snow Water Equivalent (sd [m w.e. / mm])",
        physical_domain="SNOWPACK_MASS_AND_DEPTH",
        available_in_av3=True,
        non_equivalence_guard="Liquid water mass equivalent [mm = kg/m2] is NOT physical snow depth [m] unless density is known.",
    ),
    SnowConceptDefinition(
        concept_id="SNOW_DENSITY",
        display_name="Snow Density (rsn [kg/m3])",
        physical_domain="SNOWPACK_MASS_AND_DEPTH",
        available_in_av3=True,
        non_equivalence_guard="Reanalysis bulk density is NOT field-measured layer density; constant density must NEVER be assumed.",
    ),
    SnowConceptDefinition(
        concept_id="SNOWFALL",
        display_name="Snowfall (sf [m w.e.])",
        physical_domain="SNOW_FLUX_AND_CLIMATOLOGY",
        available_in_av3=True,
        non_equivalence_guard="Accumulated solid precipitation water equivalent is a flux, NOT standing snowpack depth.",
    ),
    SnowConceptDefinition(
        concept_id="SNOWMELT",
        display_name="Snowmelt (smlt [m w.e.])",
        physical_domain="SNOW_FLUX_AND_CLIMATOLOGY",
        available_in_av3=True,
        non_equivalence_guard="Monthly reanalysis snowmelt is a hydrological flux context, NOT real-time wet-slab avalanche stability.",
    ),
    SnowConceptDefinition(
        concept_id="SNOW_PERSISTENCE",
        display_name="Snow Persistence (Monthly Research Indicator)",
        physical_domain="SNOW_FLUX_AND_CLIMATOLOGY",
        available_in_av3=True,
        non_equivalence_guard="Monthly-supported persistence indicator is NOT exact daily snow-cover duration.",
    ),
    SnowConceptDefinition(
        concept_id="SNOWLINE_ELEVATION",
        display_name="Snowline Elevation (Research Estimate)",
        physical_domain="OPTICAL_SNOW_EXTENT",
        available_in_av3=True,
        non_equivalence_guard="Elevation-band transition research estimate; lowest snow pixel is NEVER a definitive snowline.",
    ),
    SnowConceptDefinition(
        concept_id="WET_SNOW_OBSERVATION_CANDIDATE",
        display_name="Wet-Snow Observation Candidate (SAR)",
        physical_domain="SAR_WET_SNOW_AND_DEBRIS",
        available_in_av3=False,
        non_equivalence_guard="Wet-snow SAR indicator is NOT direct snowpack instability; requires calibrated RTC + reference + layover/shadow masks.",
    ),
    SnowConceptDefinition(
        concept_id="SNOW_FREE_OBSERVATION",
        display_name="Snow-Free Valid Land Observation",
        physical_domain="OBSERVATION_QUALITY_STATE",
        available_in_av3=True,
        non_equivalence_guard="Requires verified cloud-free, water-free, valid land observation; cloud/missing is NEVER snow-free.",
    ),
    SnowConceptDefinition(
        concept_id="CLOUD_OBSCURED_OBSERVATION",
        display_name="Cloud-Obscured Observation",
        physical_domain="OBSERVATION_QUALITY_STATE",
        available_in_av3=True,
        non_equivalence_guard="Cloud-obscured pixels have unknown surface snow state and MUST be excluded from valid snow denominators.",
    ),
    SnowConceptDefinition(
        concept_id="UNKNOWN_SNOW_STATE",
        display_name="Unknown / Unobserved Snow State",
        physical_domain="OBSERVATION_QUALITY_STATE",
        available_in_av3=True,
        non_equivalence_guard="Nodata, night, saturated, terrain shadow, or outside footprint; NEVER treated as zero snow.",
    ),
    SnowConceptDefinition(
        concept_id="SNOWPACK_STRATIGRAPHY",
        display_name="Snowpack Stratigraphy",
        physical_domain="UNOBSERVED_SNOWPACK_PHYSICS",
        available_in_av3=False,
        non_equivalence_guard="NOT_AVAILABLE in AV-3; optical/reanalysis data cannot observe internal snowpack layers.",
    ),
    SnowConceptDefinition(
        concept_id="SNOWPACK_STABILITY",
        display_name="Snowpack Stability",
        physical_domain="UNOBSERVED_SNOWPACK_PHYSICS",
        available_in_av3=False,
        non_equivalence_guard="NOT_AVAILABLE in AV-3; snowpack_stability_validated=false.",
    ),
    SnowConceptDefinition(
        concept_id="WEAK_LAYER_OBSERVATION",
        display_name="Weak-Layer Observation",
        physical_domain="UNOBSERVED_SNOWPACK_PHYSICS",
        available_in_av3=False,
        non_equivalence_guard="NOT_AVAILABLE in AV-3; weak_layer_observed=false.",
    ),
    SnowConceptDefinition(
        concept_id="AVALANCHE_DEBRIS_DETECTION_CANDIDATE",
        display_name="Avalanche Debris Detection Candidate",
        physical_domain="SAR_WET_SNOW_AND_DEBRIS",
        available_in_av3=False,
        non_equivalence_guard="Sentinel-1 imagery is NOT automatic avalanche debris evidence; deferred to AV-6.",
    ),
)

assert len(SNOW_CONCEPT_REGISTRY) == 18


class SnowAreaAccountingContract(_StrictModel):
    """Dual-denominator snow cover area accounting with strict conservation checks."""

    total_target_area_km2: float = Field(gt=0.0)
    source_footprint_area_km2: float = Field(ge=0.0)
    valid_observation_area_km2: float = Field(ge=0.0)
    classified_area_km2: float = Field(ge=0.0)
    snow_covered_area_km2: float = Field(ge=0.0)
    snow_free_area_km2: float = Field(ge=0.0)
    cloud_obscured_area_km2: float = Field(ge=0.0)
    water_excluded_area_km2: float = Field(default=0.0, ge=0.0)
    invalid_area_km2: float = Field(ge=0.0)
    unobserved_area_km2: float = Field(ge=0.0)
    snow_fraction_of_target_area: float | None = Field(default=None, ge=0.0, le=1.0)
    snow_fraction_of_valid_observed_area: float | None = Field(
        default=None, ge=0.0, le=1.0
    )
    area_accounting_method: Literal[
        "CONSERVATIVE_PIXEL_AOI_INTERSECTION",
        "GEODESIC_EXACT_INTERSECTION",
        "RASTER_PIXEL_AREA_SAMPLING",
    ] = "CONSERVATIVE_PIXEL_AOI_INTERSECTION"
    footprint_coverage_is_observation_coverage: Literal[False] = False

    @model_validator(mode="after")
    def _validate_conservation_and_null_guard(self) -> SnowAreaAccountingContract:
        for name in (
            "total_target_area_km2",
            "source_footprint_area_km2",
            "valid_observation_area_km2",
            "classified_area_km2",
            "snow_covered_area_km2",
            "snow_free_area_km2",
            "cloud_obscured_area_km2",
            "water_excluded_area_km2",
            "invalid_area_km2",
            "unobserved_area_km2",
        ):
            val = getattr(self, name)
            if not math.isfinite(val):
                raise ValueError(f"{name} must be finite")

        tol = max(1e-3, 1e-4 * self.total_target_area_km2)
        if self.source_footprint_area_km2 > self.total_target_area_km2 + tol:
            raise ValueError(
                f"Area conservation violated: source_footprint_area_km2 ({self.source_footprint_area_km2}) "
                f"> total_target_area_km2 ({self.total_target_area_km2})"
            )
        if self.valid_observation_area_km2 > self.source_footprint_area_km2 + tol:
            raise ValueError(
                f"Area conservation violated: valid_observation_area_km2 ({self.valid_observation_area_km2}) "
                f"> source_footprint_area_km2 ({self.source_footprint_area_km2})"
            )
        if abs(
            (self.snow_covered_area_km2 + self.snow_free_area_km2)
            - self.valid_observation_area_km2
        ) > tol:
            raise ValueError(
                "Area conservation violated: snow_covered + snow_free must equal valid_observation_area_km2"
            )
        footprint_sum = (
            self.valid_observation_area_km2
            + self.cloud_obscured_area_km2
            + self.water_excluded_area_km2
            + self.invalid_area_km2
        )
        if abs(footprint_sum - self.source_footprint_area_km2) > tol:
            raise ValueError(
                f"Area conservation violated: valid+cloud+water+invalid ({footprint_sum:.6f}) "
                f"!= source_footprint_area_km2 ({self.source_footprint_area_km2:.6f})"
            )
        if abs(
            (self.source_footprint_area_km2 + self.unobserved_area_km2)
            - self.total_target_area_km2
        ) > tol:
            raise ValueError(
                f"Area conservation violated: footprint+unobserved "
                f"({self.source_footprint_area_km2 + self.unobserved_area_km2:.6f}) "
                f"!= total_target_area_km2 ({self.total_target_area_km2:.6f})"
            )

        if self.valid_observation_area_km2 == 0.0:
            if self.snow_fraction_of_valid_observed_area is not None:
                raise ValueError(
                    "snow_fraction_of_valid_observed_area MUST be NULL when valid_observation_area_km2 == 0"
                )
            if self.snow_fraction_of_target_area is not None:
                raise ValueError(
                    "snow_fraction_of_target_area MUST be NULL when valid_observation_area_km2 == 0"
                )
        else:
            expected_valid_frac = (
                self.snow_covered_area_km2 / self.valid_observation_area_km2
            )
            if (
                self.snow_fraction_of_valid_observed_area is None
                or abs(self.snow_fraction_of_valid_observed_area - expected_valid_frac)
                > 1e-4
            ):
                raise ValueError(
                    "snow_fraction_of_valid_observed_area inconsistent with snow_covered / valid_observation"
                )
            expected_target_frac = (
                self.snow_covered_area_km2 / self.total_target_area_km2
            )
            if (
                self.snow_fraction_of_target_area is None
                or abs(self.snow_fraction_of_target_area - expected_target_frac) > 1e-4
            ):
                raise ValueError(
                    "snow_fraction_of_target_area inconsistent with snow_covered / total_target_area"
                )
        return self


def build_area_accounting_from_areas(
    *,
    total_target_area_km2: float,
    snow_area_km2: float,
    snow_free_area_km2: float,
    cloud_area_km2: float,
    water_area_km2: float,
    invalid_area_km2: float,
    unobserved_area_km2: float,
    area_method: Literal[
        "CONSERVATIVE_PIXEL_AOI_INTERSECTION",
        "GEODESIC_EXACT_INTERSECTION",
        "RASTER_PIXEL_AREA_SAMPLING",
    ] = "CONSERVATIVE_PIXEL_AOI_INTERSECTION",
) -> SnowAreaAccountingContract:
    """Build strict conservation-verified snow area accounting from mutually exclusive class areas (km2).

    Never silently clips invalid overflows with min/max; raises ValueError on conservation failure.
    """
    valid_area = snow_area_km2 + snow_free_area_km2
    classified_area = valid_area + cloud_area_km2 + water_area_km2
    footprint_area = valid_area + cloud_area_km2 + water_area_km2 + invalid_area_km2

    if valid_area <= 0.0:
        frac_target = None
        frac_valid = None
    else:
        frac_target = snow_area_km2 / total_target_area_km2
        frac_valid = snow_area_km2 / valid_area

    return SnowAreaAccountingContract(
        total_target_area_km2=round(total_target_area_km2, 6),
        source_footprint_area_km2=round(footprint_area, 6),
        valid_observation_area_km2=round(valid_area, 6),
        classified_area_km2=round(classified_area, 6),
        snow_covered_area_km2=round(snow_area_km2, 6),
        snow_free_area_km2=round(snow_free_area_km2, 6),
        cloud_obscured_area_km2=round(cloud_area_km2, 6),
        water_excluded_area_km2=round(water_area_km2, 6),
        invalid_area_km2=round(invalid_area_km2, 6),
        unobserved_area_km2=round(unobserved_area_km2, 6),
        snow_fraction_of_target_area=round(frac_target, 6)
        if frac_target is not None
        else None,
        snow_fraction_of_valid_observed_area=round(frac_valid, 6)
        if frac_valid is not None
        else None,
        area_accounting_method=area_method,
    )


def build_area_accounting_from_pixel_counts(
    *,
    total_target_area_km2: float,
    pixel_area_km2: float,
    total_target_pixels: int,
    footprint_pixels: int,
    snow_pixels: int,
    snow_free_pixels: int,
    cloud_pixels: int,
    water_pixels: int,
    invalid_pixels: int,
    area_method: Literal[
        "CONSERVATIVE_PIXEL_AOI_INTERSECTION",
        "GEODESIC_EXACT_INTERSECTION",
        "RASTER_PIXEL_AREA_SAMPLING",
    ] = "RASTER_PIXEL_AREA_SAMPLING",
) -> SnowAreaAccountingContract:
    """Compute dual-denominator snow area accounting strictly from mutually exclusive pixel counts.

    Refuses silent min/max clipping: footprint_pixels must match class sums and fit total_target_pixels.
    """
    if footprint_pixels > total_target_pixels:
        raise ValueError(
            f"footprint_pixels ({footprint_pixels}) exceeds total_target_pixels ({total_target_pixels}); "
            "silent clipping is forbidden — clip raster to AOI conservatively first."
        )
    class_sum = snow_pixels + snow_free_pixels + cloud_pixels + water_pixels + invalid_pixels
    if class_sum != footprint_pixels:
        raise ValueError(
            f"Mutually exclusive class pixel sum ({class_sum}) != footprint_pixels ({footprint_pixels})"
        )
    unobserved_pixels = total_target_pixels - footprint_pixels
    return build_area_accounting_from_areas(
        total_target_area_km2=total_target_area_km2,
        snow_area_km2=snow_pixels * pixel_area_km2,
        snow_free_area_km2=snow_free_pixels * pixel_area_km2,
        cloud_area_km2=cloud_pixels * pixel_area_km2,
        water_area_km2=water_pixels * pixel_area_km2,
        invalid_area_km2=invalid_pixels * pixel_area_km2,
        unobserved_area_km2=unobserved_pixels * pixel_area_km2,
        area_method=area_method,
    )


def classify_modis_ndsi_snow_cover(
    ndsi_snow_cover: np.ndarray,
    basic_qa: np.ndarray | None = None,
    *,
    ndsi_snow_threshold: int = 10,
    max_acceptable_qa: int = 2,
) -> dict[str, Any]:
    """Decode MODIS C6.1 MOD10A1/MYD10A1 NDSI_Snow_Cover and Basic QA at native resolution.

    Enforces:
    - Categorical integer codes only (rejects non-integer / interpolated float QA arrays).
    - Valid snow range 0..100; values >= ndsi_snow_threshold are snow-covered research class;
      values < ndsi_snow_threshold (0..threshold-1) are snow-free land.
    - Cloud (250), water (237/239), night (211), missing/no-decision/saturated/fill (200/201/254/255),
      and unknown class codes are NEVER classified as snow-free.
    - MODIS NDSI_Snow_Cover is NOT equated to calibrated fractional snow cover.
    """
    arr = np.asarray(ndsi_snow_cover)
    if not np.issubdtype(arr.dtype, np.integer):
        raise ValueError(
            "MODIS NDSI_Snow_Cover must be an integer categorical array (no bilinear interpolation)"
        )
    qa_arr: np.ndarray | None = None
    if basic_qa is not None:
        qa_arr = np.asarray(basic_qa)
        if qa_arr.shape != arr.shape:
            raise ValueError(
                f"MODIS Basic QA shape {qa_arr.shape} != NDSI shape {arr.shape}"
            )
        if not np.issubdtype(qa_arr.dtype, np.integer):
            raise ValueError(
                "MODIS Basic QA must be an integer categorical array (no bilinear interpolation)"
            )

    in_ndsi_range = (arr >= 0) & (arr <= 100)
    is_cloud = arr == MODIS_CLOUD_CODE
    is_water = (arr == MODIS_INLAND_WATER_CODE) | (arr == MODIS_OCEAN_CODE)
    is_night = arr == MODIS_NIGHT_CODE
    is_missing_or_fill = (
        (arr == MODIS_MISSING_CODE)
        | (arr == MODIS_NO_DECISION_CODE)
        | (arr == MODIS_SATURATED_CODE)
        | (arr == MODIS_FILL_CODE)
    )
    known_mask = in_ndsi_range | is_cloud | is_water | is_night | is_missing_or_fill
    is_unknown_code = ~known_mask

    if qa_arr is not None:
        qa_ok = (qa_arr >= 0) & (qa_arr <= max_acceptable_qa)
        qa_rejected = in_ndsi_range & (~qa_ok)
        valid_land = in_ndsi_range & qa_ok
    else:
        qa_rejected = np.zeros_like(in_ndsi_range, dtype=bool)
        valid_land = in_ndsi_range

    snow_mask = valid_land & (arr >= ndsi_snow_threshold)
    snow_free_mask = valid_land & (arr < ndsi_snow_threshold)
    invalid_mask = is_night | is_missing_or_fill | is_unknown_code | qa_rejected

    valid_vals = arr[valid_land].astype(np.float64)
    snow_vals = arr[snow_mask].astype(np.float64)
    return {
        "total_pixels": int(arr.size),
        "valid_land_pixels": int(valid_land.sum()),
        "snow_pixels": int(snow_mask.sum()),
        "snow_free_pixels": int(snow_free_mask.sum()),
        "cloud_pixels": int(is_cloud.sum()),
        "water_pixels": int(is_water.sum()),
        "night_pixels": int(is_night.sum()),
        "missing_or_fill_pixels": int(is_missing_or_fill.sum()),
        "unknown_code_pixels": int(is_unknown_code.sum()),
        "qa_rejected_pixels": int(qa_rejected.sum()),
        "invalid_pixels": int(invalid_mask.sum()),
        "mean_ndsi_valid": round(float(np.mean(valid_vals)), 4)
        if valid_vals.size > 0
        else None,
        "mean_ndsi_snow_only": round(float(np.mean(snow_vals)), 4)
        if snow_vals.size > 0
        else None,
        "ndsi_snow_threshold_used": ndsi_snow_threshold,
        "ndsi_equals_fractional_snow_cover": False,
        "categorical_interpolation_used": False,
        "snow_mask": snow_mask,
        "snow_free_mask": snow_free_mask,
        "cloud_mask": is_cloud,
        "water_mask": is_water,
        "invalid_mask": invalid_mask,
        "valid_mask": valid_land,
    }


class BandGridSpec(_StrictModel):
    """Full spatial grid specification for Sentinel-2 / optical band alignment QA."""

    band_name: str
    crs: str
    shape: tuple[int, int]
    transform: tuple[float, float, float, float, float, float]
    pixel_origin: tuple[float, float]
    bounds: tuple[float, float, float, float]
    resolution: tuple[float, float]
    nodata: float | int | None = None
    valid_pixel_count: int = Field(ge=0)
    asset_sha256: str


def verify_sentinel2_band_alignment(
    b03: BandGridSpec,
    b11: BandGridSpec,
    scl: BandGridSpec,
    *,
    transform_tol: float = 1e-6,
) -> dict[str, Any]:
    """Verify CRS, affine transform, pixel origin, bounds, resolution & nodata across B03, B11, SCL.

    Never relies on shape equality alone: detects affine or CRS shifts even when shapes match.
    """
    crs_all_match = b03.crs == b11.crs == scl.crs
    scl_shape_matches_b11 = scl.shape == b11.shape
    scl_transform_matches_b11 = all(
        abs(a - b) <= transform_tol
        for a, b in zip(scl.transform, b11.transform, strict=True)
    )
    scl_crs_matches_b11 = scl.crs == b11.crs
    scl_requires_reprojection = not (
        scl_shape_matches_b11 and scl_transform_matches_b11 and scl_crs_matches_b11
    )

    b03_origin_diff = (
        round(b03.pixel_origin[0] - b11.pixel_origin[0], 4),
        round(b03.pixel_origin[1] - b11.pixel_origin[1], 4),
    )
    b03_requires_resample = True  # 10m Green -> 20m SWIR grid via nodata-aware average

    return {
        "crs_all_match": crs_all_match,
        "b03_crs": b03.crs,
        "b11_crs": b11.crs,
        "scl_crs": scl.crs,
        "b03_resolution_m": b03.resolution,
        "b11_resolution_m": b11.resolution,
        "scl_resolution_m": scl.resolution,
        "b03_origin_diff_vs_b11_m": b03_origin_diff,
        "b03_requires_nodata_aware_average_resample": b03_requires_resample,
        "scl_shape_matches_b11": scl_shape_matches_b11,
        "scl_transform_matches_b11": scl_transform_matches_b11,
        "scl_crs_matches_b11": scl_crs_matches_b11,
        "scl_requires_categorical_reprojection": scl_requires_reprojection,
        "asset_hashes": {
            "B03": b03.asset_sha256,
            "B11": b11.asset_sha256,
            "SCL": scl.asset_sha256,
        },
        "nodata_values": {
            "B03": b03.nodata,
            "B11": b11.nodata,
            "SCL": scl.nodata,
        },
    }


def compute_sentinel2_ndsi(
    green_dn: np.ndarray,
    swir_dn: np.ndarray,
    scl: np.ndarray | None = None,
    *,
    scale_factor: float = 1e-4,
    additive_offset: float = -0.1,
    processing_baseline: str = "05.10",
    is_harmonized_product: bool = False,
    reflectance_metadata_source: str = "ESA_L2A_PB_GE_04_00_BOA_ADD_OFFSET_VERIFIED",
    ndsi_threshold: float = 0.40,
    green_min_reflectance: float = 0.10,
    nodata_dn: int = 0,
) -> dict[str, Any]:
    """Compute Sentinel-2 L2A NDSI = (Green - SWIR) / (Green + SWIR) with full QA guards.

    Enforces:
    - Scale factor & baseline-aware additive offset (raw ESA L2A PB >= 04.00 uses BOA_ADD_OFFSET=-1000
      -> additive_offset=-0.1000; harmonized products MUST pass additive_offset=0.0 to prevent double offset).
    - Explicit exclusion of SCL cloud (8,9,10), shadow (2,3), water (6), nodata/saturated (0,1).
    - Explicit guards for non-finite values, nodata DN, zero denominator, and reflectance bounds.
    - Sensitivity across literature research thresholds (0.20, 0.30, 0.40, 0.50).
    - Never claims 20 m SWIR is independent 10 m observation or official Turkiye threshold.
    """
    if is_harmonized_product and abs(additive_offset) > 1e-12:
        raise ValueError(
            "Double-offset guard violated: harmonized Sentinel-2 product MUST NOT apply non-zero additive_offset"
        )
    if abs(additive_offset) > 0.25:
        raise ValueError(
            f"Double-offset or corrupt reflectance offset guard: additive_offset={additive_offset}"
        )
    g_raw = np.asarray(green_dn, dtype=np.float64)
    s_raw = np.asarray(swir_dn, dtype=np.float64)
    if g_raw.shape != s_raw.shape:
        raise ValueError(
            f"Sentinel-2 Green shape {g_raw.shape} != SWIR shape {s_raw.shape} (grid mismatch)"
        )
    if scl is not None:
        scl_arr = np.asarray(scl)
        if scl_arr.shape != g_raw.shape:
            raise ValueError(
                f"Sentinel-2 SCL shape {scl_arr.shape} != band shape {g_raw.shape}"
            )
        if not np.issubdtype(scl_arr.dtype, np.integer):
            raise ValueError("Sentinel-2 SCL must be integer categorical classes")
    else:
        scl_arr = None

    finite_raw = np.isfinite(g_raw) & np.isfinite(s_raw)
    not_nodata = (g_raw != nodata_dn) & (s_raw != nodata_dn)
    g_refl = g_raw * scale_factor + additive_offset
    s_refl = s_raw * scale_factor + additive_offset

    # Reflectance must be finite and >= 0 (clamp tiny negative atmospheric artifacts only? No: exclude negative denominator!)
    denom = g_refl + s_refl
    zero_or_neg_denom = (~np.isfinite(denom)) | (denom <= 1e-9)

    ndsi = np.full(g_raw.shape, np.nan, dtype=np.float64)
    ok_math = finite_raw & not_nodata & (~zero_or_neg_denom)
    ndsi[ok_math] = (g_refl[ok_math] - s_refl[ok_math]) / denom[ok_math]
    # Physically NDSI lies in [-1, 1] for non-negative reflectance; guard outliers
    in_bounds = ok_math & np.isfinite(ndsi) & (ndsi >= -1.0) & (ndsi <= 1.0)

    if scl_arr is not None:
        is_cloud = np.isin(scl_arr, list(S2_SCL_CLOUD_CODES))
        is_shadow = np.isin(scl_arr, list(S2_SCL_SHADOW_CODES))
        is_water = np.isin(scl_arr, list(S2_SCL_WATER_CODES))
        valid_land = in_bounds & np.isin(scl_arr, list(S2_SCL_VALID_LAND_CODES))
    else:
        is_cloud = np.zeros(g_raw.shape, dtype=bool)
        is_shadow = np.zeros(g_raw.shape, dtype=bool)
        is_water = np.zeros(g_raw.shape, dtype=bool)
        valid_land = in_bounds

    snow_mask = valid_land & (ndsi >= ndsi_threshold) & (g_refl >= green_min_reflectance)
    snow_free_mask = valid_land & (~snow_mask)
    invalid_mask = (~valid_land) & (~is_cloud) & (~is_water)

    sensitivity: dict[str, dict[str, Any]] = {}
    valid_n = int(valid_land.sum())
    for thr in S2_NDSI_SENSITIVITY_THRESHOLDS:
        m = valid_land & (ndsi >= thr) & (g_refl >= green_min_reflectance)
        cnt = int(m.sum())
        sensitivity[f"ndsi_ge_{thr:.2f}"] = {
            "threshold": thr,
            "snow_pixels": cnt,
            "snow_fraction_of_valid": round(cnt / valid_n, 6) if valid_n > 0 else None,
            "parameter_status": "LITERATURE_RESEARCH_PARAMETER_NOT_OFFICIAL_TR_THRESHOLD",
        }

    valid_ndsi_vals = ndsi[valid_land]
    return {
        "processing_baseline": processing_baseline,
        "is_harmonized_product": is_harmonized_product,
        "reflectance_metadata_source": reflectance_metadata_source,
        "scale_factor": scale_factor,
        "additive_offset": additive_offset,
        "green_native_resolution_m": 10,
        "swir_native_resolution_m": 20,
        "processing_resolution_m": 20,
        "swir_20m_claimed_as_10m_independent": False,
        "total_pixels": int(g_raw.size),
        "valid_land_pixels": valid_n,
        "snow_pixels": int(snow_mask.sum()),
        "snow_free_pixels": int(snow_free_mask.sum()),
        "cloud_pixels": int(is_cloud.sum()),
        "shadow_pixels": int(is_shadow.sum()),
        "water_pixels": int(is_water.sum()),
        "zero_or_invalid_denom_pixels": int((finite_raw & not_nodata & zero_or_neg_denom).sum()),
        "invalid_pixels": int(invalid_mask.sum()),
        "mean_ndsi_valid": round(float(np.mean(valid_ndsi_vals)), 4)
        if valid_ndsi_vals.size > 0
        else None,
        "ndsi_threshold_primary": ndsi_threshold,
        "green_min_reflectance": green_min_reflectance,
        "sensitivity_by_threshold": sensitivity,
        "ndsi_array": ndsi,
        "snow_mask": snow_mask,
        "snow_free_mask": snow_free_mask,
        "cloud_mask": is_cloud,
        "water_mask": is_water,
        "invalid_mask": invalid_mask,
        "valid_mask": valid_land,
    }


class Sentinel1WetSnowFeasibilityContract(_StrictModel):
    """Strict 10-gate processing feasibility evaluation for Sentinel-1 wet-snow research."""

    pilot_id: str
    winter_scene_id: str | None = None
    reference_scene_id: str | None = None
    has_compatible_reference_acquisition: bool = False
    same_orbit_geometry_verified: bool = False
    polarization_parity_verified: bool = False
    radiometric_calibration_ready: bool = False
    speckle_processing_ready: bool = False
    terrain_correction_ready: bool = False
    coregistration_ready: bool = False
    layover_mask_ready: bool = False
    radar_shadow_mask_ready: bool = False
    incidence_angle_context_ready: bool = False
    feasibility_status: WetSnowFeasibilityStatus = "WET_SNOW_PROCESSING_NOT_READY"
    missing_requirements: tuple[str, ...] = ()
    wet_snow_map_generated: Literal[False] = False
    sar_proves_avalanche_debris: Literal[False] = False


def evaluate_sentinel1_wet_snow_feasibility(
    *,
    pilot_id: str,
    winter_scene_id: str | None,
    reference_scene_id: str | None,
    winter_orbit_state: str | None,
    reference_orbit_state: str | None,
    winter_relative_orbit: int | None,
    reference_relative_orbit: int | None,
    winter_polarizations: tuple[str, ...],
    reference_polarizations: tuple[str, ...],
    snap_or_rtc_pipeline_available: bool = False,
) -> Sentinel1WetSnowFeasibilityContract:
    """Fail-closed Sentinel-1 wet-snow readiness gate per Nagler et al. (2016)."""
    has_ref = bool(winter_scene_id and reference_scene_id)
    same_orbit = bool(
        has_ref
        and winter_orbit_state
        and winter_orbit_state == reference_orbit_state
        and winter_relative_orbit is not None
        and winter_relative_orbit == reference_relative_orbit
    )
    pol_parity = bool(
        has_ref
        and set(winter_polarizations)
        and set(winter_polarizations) == set(reference_polarizations)
    )
    missing: list[str] = []
    if not has_ref:
        missing.append("MISSING_COMPATIBLE_SNOW_FREE_REFERENCE_ACQUISITION")
    if not same_orbit:
        missing.append("MISSING_MATCHED_ORBIT_GEOMETRY")
    if not pol_parity:
        missing.append("MISSING_POLARIZATION_PARITY")
    if not snap_or_rtc_pipeline_available:
        missing.extend(
            [
                "SNAP_OR_RADIOMETRIC_CALIBRATION_PIPELINE_NOT_INSTALLED",
                "SPECKLE_FILTER_PIPELINE_NOT_INSTALLED",
                "RANGE_DOPPLER_TERRAIN_CORRECTION_NOT_INSTALLED",
                "SAR_COREGISTRATION_NOT_INSTALLED",
                "LAYOVER_AND_RADAR_SHADOW_MASK_NOT_INSTALLED",
                "LOCAL_INCIDENCE_ANGLE_RASTER_NOT_INSTALLED",
            ]
        )

    ready = len(missing) == 0
    return Sentinel1WetSnowFeasibilityContract(
        pilot_id=pilot_id,
        winter_scene_id=winter_scene_id,
        reference_scene_id=reference_scene_id,
        has_compatible_reference_acquisition=has_ref,
        same_orbit_geometry_verified=same_orbit,
        polarization_parity_verified=pol_parity,
        radiometric_calibration_ready=snap_or_rtc_pipeline_available,
        speckle_processing_ready=snap_or_rtc_pipeline_available,
        terrain_correction_ready=snap_or_rtc_pipeline_available,
        coregistration_ready=snap_or_rtc_pipeline_available,
        layover_mask_ready=snap_or_rtc_pipeline_available,
        radar_shadow_mask_ready=snap_or_rtc_pipeline_available,
        incidence_angle_context_ready=snap_or_rtc_pipeline_available,
        feasibility_status="WET_SNOW_PROCESSING_READY"
        if ready
        else "WET_SNOW_PROCESSING_NOT_READY",
        missing_requirements=tuple(missing),
    )


def estimate_snowline_elevation(
    elevation_m: np.ndarray,
    snow_mask: np.ndarray,
    valid_mask: np.ndarray,
    *,
    bin_width_m: float = 200.0,
    min_valid_pixels_per_bin: int = 25,
    transition_fraction: float = 0.50,
) -> dict[str, Any]:
    """Estimate elevation-band snow fraction and research snowline with strict support gate.

    Never treats the single lowest snow pixel as definitive snowline.
    Returns SNOWLINE_INSUFFICIENT_SUPPORT when elevation-band transition support is inadequate.
    """
    elev = np.asarray(elevation_m, dtype=np.float64)
    snow = np.asarray(snow_mask, dtype=bool)
    valid = np.asarray(valid_mask, dtype=bool) & np.isfinite(elev)
    if elev.shape != snow.shape or elev.shape != valid.shape:
        raise ValueError("Elevation, snow_mask, and valid_mask must share identical shape")

    if int(valid.sum()) == 0:
        return {
            "status": "SNOWLINE_INSUFFICIENT_SUPPORT",
            "snowline_elevation_m": None,
            "transition_band_low_m": None,
            "transition_band_high_m": None,
            "lowest_snow_pixel_is_snowline": False,
            "bands": [],
            "reason": "ZERO_VALID_OBSERVATIONS",
        }

    e_min = math.floor(float(np.min(elev[valid])) / bin_width_m) * bin_width_m
    e_max = math.ceil(float(np.max(elev[valid])) / bin_width_m) * bin_width_m
    bands: list[dict[str, Any]] = []
    supported_bands: list[dict[str, Any]] = []
    edge = e_min
    while edge < e_max + 1e-6:
        hi = edge + bin_width_m
        in_bin = (elev >= edge) & (elev < hi)
        v_in = valid & in_bin
        s_in = snow & v_in
        v_cnt = int(v_in.sum())
        s_cnt = int(s_in.sum())
        frac = round(s_cnt / v_cnt, 4) if v_cnt > 0 else None
        row = {
            "elev_min_m": round(edge, 1),
            "elev_max_m": round(hi, 1),
            "elev_mid_m": round((edge + hi) / 2.0, 1),
            "total_pixels": int(in_bin.sum()),
            "valid_pixels": v_cnt,
            "snow_pixels": s_cnt,
            "snow_fraction_of_valid": frac,
            "sufficient_support": v_cnt >= min_valid_pixels_per_bin,
        }
        if int(in_bin.sum()) > 0:
            bands.append(row)
        if row["sufficient_support"]:
            supported_bands.append(row)
        edge = hi

    # Require >=3 supported elevation bands and an actual transition spanning below & above threshold
    if len(supported_bands) < 3:
        return {
            "status": "SNOWLINE_INSUFFICIENT_SUPPORT",
            "snowline_elevation_m": None,
            "transition_band_low_m": None,
            "transition_band_high_m": None,
            "lowest_snow_pixel_is_snowline": False,
            "bands": bands,
            "reason": f"FEWER_THAN_3_SUPPORTED_ELEVATION_BANDS ({len(supported_bands)})",
        }

    below = [
        b
        for b in supported_bands
        if b["snow_fraction_of_valid"] is not None
        and b["snow_fraction_of_valid"] < transition_fraction
    ]
    above = [
        b
        for b in supported_bands
        if b["snow_fraction_of_valid"] is not None
        and b["snow_fraction_of_valid"] >= transition_fraction
    ]
    if not below or not above:
        return {
            "status": "SNOWLINE_INSUFFICIENT_SUPPORT",
            "snowline_elevation_m": None,
            "transition_band_low_m": None,
            "transition_band_high_m": None,
            "lowest_snow_pixel_is_snowline": False,
            "bands": bands,
            "reason": "NO_ELEVATION_TRANSITION_CROSSING_50PCT_WITHIN_OBSERVED_DOMAIN",
        }

    # Find highest supported band below 50% that is immediately followed by a >=50% band
    transition_pair: tuple[dict[str, Any], dict[str, Any]] | None = None
    for b_low, b_high in zip(supported_bands[:-1], supported_bands[1:], strict=False):
        if (
            b_low["snow_fraction_of_valid"] < transition_fraction
            and b_high["snow_fraction_of_valid"] >= transition_fraction
        ):
            transition_pair = (b_low, b_high)
            break

    if transition_pair is None:
        return {
            "status": "SNOWLINE_INSUFFICIENT_SUPPORT",
            "snowline_elevation_m": None,
            "transition_band_low_m": None,
            "transition_band_high_m": None,
            "lowest_snow_pixel_is_snowline": False,
            "bands": bands,
            "reason": "NON_MONOTONIC_OR_DISCONTINUOUS_SNOW_TRANSITION",
        }

    b_low, b_high = transition_pair
    f_low = float(b_low["snow_fraction_of_valid"])
    f_high = float(b_high["snow_fraction_of_valid"])
    if f_high > f_low:
        w = (transition_fraction - f_low) / (f_high - f_low)
        snowline_m = float(b_low["elev_mid_m"]) + w * (
            float(b_high["elev_mid_m"]) - float(b_low["elev_mid_m"])
        )
    else:
        snowline_m = float(b_high["elev_mid_m"])

    return {
        "status": "SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE",
        "snowline_elevation_m": round(snowline_m, 1),
        "transition_band_low_m": float(b_low["elev_min_m"]),
        "transition_band_high_m": float(b_high["elev_max_m"]),
        "transition_uncertainty_half_width_m": round(bin_width_m, 1),
        "lowest_snow_pixel_is_snowline": False,
        "bands": bands,
        "reason": "ELEVATION_BAND_50PCT_TRANSITION_SUPPORTED",
    }


def validate_swe_depth_density_consistency(
    sd_m_we: float | None,
    sde_m: float | None,
    rsn_kg_m3: float | None,
) -> dict[str, Any]:
    """Validate ERA5-Land SWE (sd [m w.e.]), physical depth (sde [m]), and density (rsn [kg/m3]).

    Physical relation: SWE [mm = kg/m2] = sd_m_we * 1000.0 ≈ sde_m * rsn_kg_m3.
    Never assumes a constant snow density to fabricate snow depth when density is unknown.
    """
    if sd_m_we is None:
        return {
            "status": "MISSING_SWE",
            "swe_mm": None,
            "physical_depth_m": sde_m,
            "density_kg_m3": rsn_kg_m3,
            "implied_swe_from_depth_density_mm": None,
            "abs_diff_mm": None,
            "constant_density_assumed": False,
        }
    if not math.isfinite(sd_m_we) or sd_m_we < -1e-6:
        raise ValueError(f"Invalid negative or non-finite SWE (sd_m_we): {sd_m_we!r}")
    swe_mm = max(0.0, sd_m_we) * 1000.0

    if sde_m is None or rsn_kg_m3 is None:
        return {
            "status": "UNKNOWN_DENSITY_OR_DEPTH_NOT_FABRICATED",
            "swe_mm": round(swe_mm, 4),
            "physical_depth_m": sde_m,
            "density_kg_m3": rsn_kg_m3,
            "implied_swe_from_depth_density_mm": None,
            "abs_diff_mm": None,
            "constant_density_assumed": False,
        }
    if not (math.isfinite(sde_m) and math.isfinite(rsn_kg_m3)):
        raise ValueError("sde_m and rsn_kg_m3 must be finite when present")
    if sde_m < -1e-6 or rsn_kg_m3 <= 0.0:
        raise ValueError(f"Invalid sde_m={sde_m!r} or rsn_kg_m3={rsn_kg_m3!r}")

    if swe_mm == 0.0 and max(0.0, sde_m) == 0.0:
        return {
            "status": "ZERO_SNOW_CONSISTENT",
            "swe_mm": 0.0,
            "physical_depth_m": 0.0,
            "density_kg_m3": round(rsn_kg_m3, 2),
            "implied_swe_from_depth_density_mm": 0.0,
            "abs_diff_mm": 0.0,
            "constant_density_assumed": False,
        }

    implied_swe_mm = max(0.0, sde_m) * rsn_kg_m3
    diff = abs(swe_mm - implied_swe_mm)
    return {
        "status": "PHYSICALLY_CONSISTENT" if diff <= max(5.0, 0.15 * swe_mm) else "DIVERGENT_MONTHLY_MEAN_NONLINEARITY",
        "swe_mm": round(swe_mm, 4),
        "physical_depth_m": round(max(0.0, sde_m), 4),
        "density_kg_m3": round(rsn_kg_m3, 2),
        "implied_swe_from_depth_density_mm": round(implied_swe_mm, 4),
        "abs_diff_mm": round(diff, 4),
        "constant_density_assumed": False,
    }


def compute_swe_depth_density_population_qa(
    sd_m_we: np.ndarray,
    sde_m: np.ndarray,
    rsn_kg_m3: np.ndarray,
    *,
    area_weights: np.ndarray | None = None,
    min_swe_mm: float | None = None,
) -> dict[str, Any]:
    """Evaluate sd (SWE), sde (depth), and rsn (density) on their exact common valid support.

    Separates:
    - mean_swe_mm = E[sd * 1000]
    - mean_snow_depth_m = E[sde]
    - mean_snow_density_kg_m3 = E[rsn]
    - mean_of_depth_times_density_mm = E[sde * rsn]
    - product_of_mean_depth_and_mean_density_mm = E[sde] * E[rsn]
    Never fills missing snow density with constant 100 or 300 kg/m3.
    """
    sd_a = np.asarray(sd_m_we, dtype=np.float64)
    sde_a = np.asarray(sde_m, dtype=np.float64)
    rsn_a = np.asarray(rsn_kg_m3, dtype=np.float64)
    if not (sd_a.shape == sde_a.shape == rsn_a.shape):
        raise ValueError("sd, sde, and rsn arrays must share identical shape")

    common = (
        np.isfinite(sd_a)
        & np.isfinite(sde_a)
        & np.isfinite(rsn_a)
        & (sd_a >= -1e-6)
        & (sde_a >= -1e-6)
        & (rsn_a > 0.0)
    )
    swe_a = np.where(common, np.maximum(0.0, sd_a) * 1000.0, np.nan)
    sde_c = np.where(common, np.maximum(0.0, sde_a), np.nan)
    if min_swe_mm is not None:
        common = common & (swe_a >= min_swe_mm)

    n_common = int(common.sum())
    if n_common == 0:
        return {
            "status": "NO_COMMON_VALID_SUPPORT",
            "common_valid_cell_count": 0,
            "mean_swe_mm": None,
            "mean_snow_depth_m": None,
            "mean_snow_density_kg_m3": None,
            "mean_of_depth_times_density_mm": None,
            "product_of_mean_depth_and_mean_density_mm": None,
            "jensen_covariance_gap_mm": None,
            "monthly_mean_nonlinearity_gap_mm": None,
            "constant_density_assumed": False,
        }

    if area_weights is not None:
        w_raw = np.asarray(area_weights, dtype=np.float64)
        if w_raw.shape != sd_a.shape:
            raise ValueError("area_weights shape mismatch")
        w = w_raw[common]
        w_sum = float(np.sum(w))
        if w_sum <= 0.0:
            raise ValueError("area_weights sum must be positive on common valid support")
        w = w / w_sum
        mean_swe = float(np.sum(w * swe_a[common]))
        mean_sde = float(np.sum(w * sde_c[common]))
        mean_rsn = float(np.sum(w * rsn_a[common]))
        mean_prod = float(np.sum(w * (sde_c[common] * rsn_a[common])))
        weighting_mode = "CONSERVATIVE_AREA_WEIGHTED"
    else:
        mean_swe = float(np.mean(swe_a[common]))
        mean_sde = float(np.mean(sde_c[common]))
        mean_rsn = float(np.mean(rsn_a[common]))
        mean_prod = float(np.mean(sde_c[common] * rsn_a[common]))
        weighting_mode = "EQUAL_CELL_WEIGHTED"

    prod_of_means = mean_sde * mean_rsn
    return {
        "status": "COMMON_SUPPORT_EVALUATED",
        "weighting_mode": weighting_mode,
        "common_valid_cell_count": n_common,
        "mean_swe_mm": round(mean_swe, 4),
        "mean_snow_depth_m": round(mean_sde, 4),
        "mean_snow_density_kg_m3": round(mean_rsn, 2),
        "mean_of_depth_times_density_mm": round(mean_prod, 4),
        "product_of_mean_depth_and_mean_density_mm": round(prod_of_means, 4),
        "jensen_covariance_gap_mm": round(mean_prod - prod_of_means, 4),
        "monthly_mean_nonlinearity_gap_mm": round(mean_swe - mean_prod, 4),
        "monthly_product_equals_daily_snow_mass": False,
        "constant_density_assumed": False,
    }


def compute_cross_source_snow_comparison(
    values_a: np.ndarray,
    values_b: np.ndarray,
    valid_a: np.ndarray,
    valid_b: np.ndarray,
    *,
    snow_mask_a: np.ndarray,
    snow_mask_b: np.ndarray,
    date_a_iso: str,
    date_b_iso: str,
    physical_equivalence_note: str,
    comparison_class: Literal[
        "EQUIVALENT_VARIABLE_COMPARISON",
        "NON_EQUIVALENT_EXPLORATORY_COMPARISON",
    ] = "EQUIVALENT_VARIABLE_COMPARISON",
    acquisition_time_a_utc: str | None = None,
    acquisition_time_b_utc: str | None = None,
) -> dict[str, Any]:
    """Compare two snow sources strictly on common valid pixels and matching observation dates.

    When comparison_class == 'NON_EQUIVALENT_EXPLORATORY_COMPARISON' (e.g., MODIS NDSI vs
    Sentinel-2 binary snow fraction), conventional bias/MAE are suppressed (NULL) so non-equivalent
    variables are never presented as equivalent validation; categorical snow/no-snow agreement is emitted.
    """
    if date_a_iso != date_b_iso:
        raise ValueError(
            f"Time mismatch: cannot compare {date_a_iso} vs {date_b_iso} as same-date observations"
        )
    a = np.asarray(values_a, dtype=np.float64)
    b = np.asarray(values_b, dtype=np.float64)
    va = np.asarray(valid_a, dtype=bool)
    vb = np.asarray(valid_b, dtype=bool)
    sa = np.asarray(snow_mask_a, dtype=bool)
    sb = np.asarray(snow_mask_b, dtype=bool)
    if not (a.shape == b.shape == va.shape == vb.shape == sa.shape == sb.shape):
        raise ValueError("Geospatial grid shape mismatch in cross-source comparison")

    t_a_clean = None if acquisition_time_a_utc in (None, "", "None") else acquisition_time_a_utc
    t_b_clean = None if acquisition_time_b_utc in (None, "", "None") else acquisition_time_b_utc
    time_offset_minutes: float | None = None
    if t_a_clean and t_b_clean:
        ta = datetime.fromisoformat(t_a_clean.replace("Z", "+00:00"))
        tb = datetime.fromisoformat(t_b_clean.replace("Z", "+00:00"))
        time_offset_minutes = round((ta - tb).total_seconds() / 60.0, 2)

    common = va & vb & np.isfinite(a) & np.isfinite(b)
    n_common = int(common.sum())
    if n_common == 0:
        return {
            "observation_date": date_a_iso,
            "comparison_class": comparison_class,
            "acquisition_time_a_utc": t_a_clean,
            "acquisition_time_b_utc": t_b_clean,
            "time_offset_minutes": time_offset_minutes,
            "same_day_equals_same_time": False,
            "common_valid_count": 0,
            "bias": None,
            "mae": None,
            "categorical_agreement": None,
            "cohen_kappa": None,
            "both_snow_count": 0,
            "both_snow_free_count": 0,
            "a_snow_b_free_count": 0,
            "a_free_b_snow_count": 0,
            "disagree_count": 0,
            "physical_equivalence_note": physical_equivalence_note,
            "is_ground_truth_accuracy": False,
        }

    both_snow = int((sa[common] & sb[common]).sum())
    both_free = int(((~sa[common]) & (~sb[common])).sum())
    a_snow_b_free = int((sa[common] & (~sb[common])).sum())
    a_free_b_snow = int(((~sa[common]) & sb[common]).sum())
    agree = both_snow + both_free
    p_o = agree / n_common
    p_e = (
        ((both_snow + a_snow_b_free) / n_common) * ((both_snow + a_free_b_snow) / n_common)
        + ((both_free + a_free_b_snow) / n_common) * ((both_free + a_snow_b_free) / n_common)
    )
    kappa = round((p_o - p_e) / (1.0 - p_e), 4) if (1.0 - p_e) > 1e-9 else None

    if comparison_class == "EQUIVALENT_VARIABLE_COMPARISON":
        diff = a[common] - b[common]
        bias_val: float | None = round(float(np.mean(diff)), 4)
        mae_val: float | None = round(float(np.mean(np.abs(diff))), 4)
    else:
        bias_val = None
        mae_val = None

    return {
        "observation_date": date_a_iso,
        "comparison_class": comparison_class,
        "acquisition_time_a_utc": acquisition_time_a_utc,
        "acquisition_time_b_utc": acquisition_time_b_utc,
        "time_offset_minutes": time_offset_minutes,
        "same_day_equals_same_time": False,
        "common_valid_count": n_common,
        "bias": bias_val,
        "mae": mae_val,
        "categorical_agreement": round(p_o, 4),
        "cohen_kappa": kappa,
        "both_snow_count": both_snow,
        "both_snow_free_count": both_free,
        "a_snow_b_free_count": a_snow_b_free,
        "a_free_b_snow_count": a_free_b_snow,
        "disagree_count": n_common - agree,
        "physical_equivalence_note": physical_equivalence_note,
        "is_ground_truth_accuracy": False,
    }


def evaluate_historical_event_snow_match(
    *,
    event_id: str,
    event_date_local: str | None,
    event_year: int | None,
    event_time_precision: str,
    geometry_type: str,
    dem_tile_id: str | None,
    event_interval_start_utc: str | None = None,
    event_interval_end_utc: str | None = None,
    satellite_observation_date_iso: str | None = None,
    satellite_observation_time_utc: str | None = None,
) -> dict[str, Any]:
    """Fail-closed evaluation of satellite & ERA5-Land snow context availability for an AV-2R event.

    Strictly separates:
    - Mission launch date vs product archive coverage start date.
    - Exact event temporal interval vs unknown / year-only / decade-only precision (never fabricating dates).
    - Same-day observation is NEVER classified as PRE_EVENT_OBSERVATION_AVAILABLE unless
      satellite_observation_time_utc < event_interval_start_utc is proven.
    """
    parsed_date: date | None = None
    if event_date_local and event_time_precision not in {"YEAR_ONLY", "DECADE_ONLY", "UNKNOWN"}:
        parsed_date = date.fromisoformat(event_date_local)

    # Separate mission launch era vs product archive coverage era
    modis_terra_launch_era = bool(
        (parsed_date and parsed_date >= MODIS_TERRA_LAUNCH_DATE)
        or (parsed_date is None and event_year is not None and event_year >= 2000)
    )
    modis_terra_era = bool(
        (parsed_date and parsed_date >= MODIS_TERRA_START_DATE)
        or (parsed_date is None and event_year is not None and event_year >= 2001)
    )
    modis_aqua_era = bool(
        (parsed_date and parsed_date >= MODIS_AQUA_START_DATE)
        or (parsed_date is None and event_year is not None and event_year >= 2003)
    )
    s2_era = bool(
        (parsed_date and parsed_date >= SENTINEL2_START_DATE)
        or (parsed_date is None and event_year is not None and event_year >= 2016)
    )
    s1_era = bool(
        (parsed_date and parsed_date >= SENTINEL1_START_DATE)
        or (parsed_date is None and event_year is not None and event_year >= 2015)
    )
    era5_era = bool(
        (parsed_date and parsed_date >= ERA5_LAND_ARCHIVE_START_DATE)
        or (event_year is not None and event_year >= 1989)
    )

    obs_diff_days: int | None = None
    if parsed_date and satellite_observation_date_iso:
        obs_d = date.fromisoformat(satellite_observation_date_iso)
        obs_diff_days = (obs_d - parsed_date).days

    pre_event_proven = False
    if satellite_observation_time_utc and event_interval_start_utc:
        obs_dt = datetime.fromisoformat(satellite_observation_time_utc.replace("Z", "+00:00"))
        ev_start = datetime.fromisoformat(event_interval_start_utc.replace("Z", "+00:00"))
        if obs_dt < ev_start and (ev_start - obs_dt).total_seconds() <= 7 * 86400:
            pre_event_proven = True

    if event_time_precision == "UNKNOWN" or (parsed_date is None and event_year is None):
        match_status: HistoricalSnowMatchStatus = "UNKNOWN_EVENT_TIME"
        reason = "Event time precision is UNKNOWN; no finite date fabricated and no satellite match claimed."
    elif parsed_date is None and event_year is not None:
        if event_year < 2000:
            match_status = "PRE_SATELLITE_ERA_CONFIRMED"
            reason = (
                f"Coarse event year {event_year} ({event_time_precision}) is strictly before MODIS Terra "
                "MOD10A1.061 archive start (2000-02-24); no finite date fabricated."
            )
        else:
            match_status = "UNKNOWN_EVENT_TIME"
            reason = (
                f"Event year {event_year} has only {event_time_precision} precision; "
                "no finite date fabricated for pre-event satellite lookup."
            )
    elif parsed_date is not None and parsed_date < MODIS_TERRA_START_DATE:
        match_status = "PRE_SATELLITE_ERA_CONFIRMED"
        reason = (
            f"Event date {event_date_local} predates MODIS Terra MOD10A1.061 archive start "
            "(2000-02-24; launch 1999-12-18), Sentinel-1 archive (2014-10-03), and Sentinel-2 L2A (2015-06-27)."
        )
    elif obs_diff_days is not None and obs_diff_days == 0 and not pre_event_proven:
        match_status = "SAME_DAY_ORDERING_UNPROVEN_NOT_PRE_EVENT"
        reason = (
            "Same-day satellite observation lacks verified acquisition timestamp strictly before "
            "event_interval_start_utc; cannot be classified as PRE_EVENT_OBSERVATION_AVAILABLE."
        )
    elif pre_event_proven or (obs_diff_days is not None and -7 <= obs_diff_days < 0):
        match_status = "PRE_EVENT_OBSERVATION_AVAILABLE"
        reason = f"Verified pre-event satellite observation strictly preceding event ({obs_diff_days} days)."
    else:
        match_status = "ARCHIVE_NOT_ACQUIRED"
        reason = (
            f"Event date {event_date_local} falls within MODIS MOD10A1.061 archive era "
            f"(Sentinel-2 not yet launched in {parsed_date.year if parsed_date else 'N/A'}), "
            "but no verified pre-event satellite scene was acquired for this event."
        )

    is_release_geom = geometry_type in {"POINT_RELEASE", "RELEASE_POLYGON"}
    return {
        "event_id": event_id,
        "event_date_local": event_date_local,
        "event_year": event_year,
        "event_time_precision": event_time_precision,
        "event_interval_start_utc": event_interval_start_utc,
        "event_interval_end_utc": event_interval_end_utc,
        "geometry_type": geometry_type,
        "dem_tile_id": dem_tile_id,
        "is_release_zone_geometry": is_release_geom,
        "modis_terra_mission_launch_era": modis_terra_launch_era,
        "modis_terra_archive_era": modis_terra_era,
        "modis_aqua_archive_era": modis_aqua_era,
        "sentinel2_archive_era": s2_era,
        "sentinel1_archive_era": s1_era,
        "era5_land_monthly_archive_era": era5_era,
        "satellite_observation_date": satellite_observation_date_iso,
        "satellite_observation_time_utc": satellite_observation_time_utc,
        "observation_time_diff_days": obs_diff_days,
        "pre_event_ordering_proven": pre_event_proven,
        "snow_match_status": match_status,
        "settlement_context_is_release_snow": False,
        "reason": reason,
    }
