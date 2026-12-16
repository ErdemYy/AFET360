"""MET-7 Atmospheric Mineral Dust Research, CAMS Source Registry & Controlled ADS Adapter.

Strict scientific boundaries enforced:
- Mineral dust aerosol != total aerosol optical depth (AOD) != surface PM10.
- Column-integrated dust mass (kg/m^2) is NEVER converted to surface concentration (ug/m^3).
- Dust-to-total-AOD ratio requires matching model, valid_time, and grid; undefined when total AOD <= 0.
- Saharan or Mesopotamian dust transport claims require trajectory/source-attribution evidence;
  wind direction alone NEVER proves dust source region.
- CAMS ADS access without valid user credentials returns honest AUTH_REQUIRED / METADATA_ONLY;
  NEVER creates credentials and NEVER substitutes PM10 as a fake mineral dust pilot.
- MET-7 external transfer budget (50 MiB max) is strictly separate from MET-3 ERA5 ledger.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text

MET7_DUST_POLICY_VERSION: str = "met7.atmospheric_dust.v1"
MET7_MAX_PILOT_TRANSFER_BYTES: int = 50 * 1024 * 1024  # 50 MiB hard cap


# ---------------------------------------------------------------------------
# 1. CAMS & Atmospheric Dust Source Registry (Türkiye BBOX Verified)
# ---------------------------------------------------------------------------


class DustSourceCatalogEntry(Contract):
    source_id: Text
    dataset_id: Text
    provider: Text
    version: Text
    product_kind: Literal[
        "REANALYSIS", "FORECAST", "SATELLITE_OBSERVATION", "STATION_OBSERVATION"
    ]
    native_spatial_resolution: Text
    temporal_resolution: Text
    turkiye_bbox_verified: bool
    turkiye_coverage_note: Text
    variable_availability: tuple[Text, ...]
    access_endpoint: Text
    authentication: Text
    license_name: Text
    redistribution_rights: Literal[
        "PERMITTED_WITH_ATTRIBUTION", "PUBLIC_DOMAIN", "REVIEW_REQUIRED", "RESTRICTED"
    ]
    expected_pilot_transfer_mib: FiniteFloat
    access_status: Literal[
        "LOCAL_VERIFIED_ARCHIVE",
        "AUTH_REQUIRED",
        "LICENSE_REVIEW_REQUIRED",
        "METADATA_ONLY",
    ]
    scientific_limitations: Text


CAMS_DUST_SOURCE_REGISTRY: tuple[DustSourceCatalogEntry, ...] = (
    DustSourceCatalogEntry(
        source_id="cams_global_reanalysis_eac4",
        dataset_id="cams-global-reanalysis-eac4",
        provider="ECMWF / Copernicus CAMS (ADS)",
        version="EAC4",
        product_kind="REANALYSIS",
        native_spatial_resolution="0.75 deg x 0.75 deg (~80 km)",
        temporal_resolution="3-hourly",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="Global [-180..180, -90..90] -> 100% covers Türkiye (35.8-42.1N, 25.6-44.8E).",
        variable_availability=(
            "dust_aerosol_optical_depth_550nm",
            "total_aerosol_optical_depth_550nm",
            "particulate_matter_10um",
            "particulate_matter_2.5um",
        ),
        access_endpoint="https://ads.atmosphere.copernicus.eu/api",
        authentication="Copernicus ADS personal access token (~/.adsapirc)",
        license_name="Copernicus CAMS License (CC BY 4.0 compatible)",
        redistribution_rights="PERMITTED_WITH_ATTRIBUTION",
        expected_pilot_transfer_mib=2.5,
        access_status="AUTH_REQUIRED",
        scientific_limitations="Coarse ~80 km grid smooths local dust plumes; model reanalysis, NOT station measurement.",
    ),
    DustSourceCatalogEntry(
        source_id="cams_global_atmospheric_composition_forecasts",
        dataset_id="cams-global-atmospheric-composition-forecasts",
        provider="ECMWF / Copernicus CAMS (ADS)",
        version="IFS-COMPO operational",
        product_kind="FORECAST",
        native_spatial_resolution="0.4 deg x 0.4 deg (~40 km)",
        temporal_resolution="3-hourly / hourly (0-120h lead)",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="Global domain -> 100% covers Türkiye.",
        variable_availability=(
            "dust_aerosol_optical_depth_550nm",
            "total_aerosol_optical_depth_550nm",
            "dust_aerosol_0.03-0.55um_mixing_ratio",
            "dust_aerosol_0.55-0.9um_mixing_ratio",
            "dust_aerosol_0.9-20um_mixing_ratio",
        ),
        access_endpoint="https://ads.atmosphere.copernicus.eu/api",
        authentication="Copernicus ADS personal access token (~/.adsapirc)",
        license_name="Copernicus CAMS License",
        redistribution_rights="PERMITTED_WITH_ATTRIBUTION",
        expected_pilot_transfer_mib=4.0,
        access_status="AUTH_REQUIRED",
        scientific_limitations="Operational forecast model output; distinct from reanalysis and ground measurements.",
    ),
    DustSourceCatalogEntry(
        source_id="cams_european_air_quality_forecasts",
        dataset_id="cams-europe-air-quality-forecasts",
        provider="ECMWF / Copernicus CAMS (ADS)",
        version="Regional Ensemble v2",
        product_kind="FORECAST",
        native_spatial_resolution="0.1 deg x 0.1 deg (~10 km)",
        temporal_resolution="Hourly",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="European domain [25N..72N, -25W..45E] covers Türkiye (35.8-42.1N, 25.6-44.8E); eastern border near 44.8E is at domain edge!",
        variable_availability=(
            "dust",
            "particulate_matter_10um",
            "particulate_matter_2.5um",
        ),
        access_endpoint="https://ads.atmosphere.copernicus.eu/api",
        authentication="Copernicus ADS personal access token (~/.adsapirc)",
        license_name="Copernicus CAMS License",
        redistribution_rights="PERMITTED_WITH_ATTRIBUTION",
        expected_pilot_transfer_mib=6.0,
        access_status="AUTH_REQUIRED",
        scientific_limitations="Surface/level regional air-quality ensemble (distinct from global EAC4); easternmost Türkiye near 45E boundary.",
    ),
    DustSourceCatalogEntry(
        source_id="nasa_modis_viirs_aod",
        dataset_id="MOD04_L2 / VNP04_L2",
        provider="NASA LAADS DAAC",
        version="Collection 6.1 / v002",
        product_kind="SATELLITE_OBSERVATION",
        native_spatial_resolution="3-10 km swath",
        temporal_resolution="Daily daytime overpass",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="Global polar-orbiting swaths cover Türkiye under cloud-free daytime conditions.",
        variable_availability=("total_aerosol_optical_depth_550nm",),
        access_endpoint="https://ladsweb.modaps.eosdis.nasa.gov",
        authentication="NASA Earthdata Login",
        license_name="NASA Open Data",
        redistribution_rights="PUBLIC_DOMAIN",
        expected_pilot_transfer_mib=15.0,
        access_status="METADATA_ONLY",
        scientific_limitations="Provides TOTAL AOD only (not mineral-dust-specific); cloud cover causes gaps.",
    ),
    DustSourceCatalogEntry(
        source_id="turkiye_csb_air_quality_pm10",
        dataset_id="csb_ulusal_hava_kalitesi_izleme",
        provider="T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı",
        version="Operational portal",
        product_kind="STATION_OBSERVATION",
        native_spatial_resolution="Point station",
        temporal_resolution="Hourly",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="National Türkiye air-quality monitoring network.",
        variable_availability=("pm10", "pm25"),
        access_endpoint="https://sim.csb.gov.tr",
        authentication="No open bulk API license verified",
        license_name="Unverified public redistribution rights",
        redistribution_rights="REVIEW_REQUIRED",
        expected_pilot_transfer_mib=0.0,
        access_status="LICENSE_REVIEW_REQUIRED",
        scientific_limitations="Bulk PM10 includes urban/traffic/industrial sources and NEVER proves Saharan mineral dust alone.",
    ),
    DustSourceCatalogEntry(
        source_id="noaa_isd_present_weather_dust",
        dataset_id="noaa-isd-global-hourly",
        provider="NOAA NCEI",
        version="Global Hourly CSV",
        product_kind="STATION_OBSERVATION",
        native_spatial_resolution="Point station (7 Türkiye stations)",
        temporal_resolution="Hourly / 3-hourly SYNOP-METAR",
        turkiye_bbox_verified=True,
        turkiye_coverage_note="7 Türkiye stations (14 station-years 2023-2024) locally archived (0 B extra transfer).",
        variable_availability=(
            "present_weather_mw_06_07_30_35",
            "horizontal_visibility",
        ),
        access_endpoint="Local verified MET-1 archive",
        authentication="None (public domain)",
        license_name="US Government Public Domain",
        redistribution_rights="PUBLIC_DOMAIN",
        expected_pilot_transfer_mib=0.0,
        access_status="LOCAL_VERIFIED_ARCHIVE",
        scientific_limitations="Qualitative human/automated weather reports only; no mass concentration or trajectory attribution.",
    ),
)


# ---------------------------------------------------------------------------
# 2. Dust Variable Registry (11 Distinct Variables)
# ---------------------------------------------------------------------------


class DustVariableSpec(Contract):
    variable_id: Text
    cams_or_source_name: Text
    units: Text
    is_mineral_dust_specific: bool
    vertical_support: Literal[
        "COLUMN_INTEGRATED",
        "SURFACE_MASS",
        "MODEL_LEVEL_MIXING_RATIO",
        "SURFACE_OPTICAL_OR_MET",
    ]
    scientific_restriction: Text


MET7_DUST_VARIABLE_REGISTRY: tuple[DustVariableSpec, ...] = (
    DustVariableSpec(
        variable_id="dust_aerosol_optical_depth_550nm",
        cams_or_source_name="duaod550 / dust_aerosol_optical_depth_550nm",
        units="dimensionless",
        is_mineral_dust_specific=True,
        vertical_support="COLUMN_INTEGRATED",
        scientific_restriction="Column optical integral; NOT surface ug/m3.",
    ),
    DustVariableSpec(
        variable_id="total_aerosol_optical_depth_550nm",
        cams_or_source_name="aod550 / total_aerosol_optical_depth_550nm",
        units="dimensionless",
        is_mineral_dust_specific=False,
        vertical_support="COLUMN_INTEGRATED",
        scientific_restriction="Includes sea salt, sulfate, organic & black carbon; NOT mineral dust alone.",
    ),
    DustVariableSpec(
        variable_id="surface_mineral_dust_concentration",
        cams_or_source_name="dust (CAMS Europe AQ)",
        units="ug/m3",
        is_mineral_dust_specific=True,
        vertical_support="SURFACE_MASS",
        scientific_restriction="Modelled regional concentration; NOT direct gravimetric station filter measurement.",
    ),
    DustVariableSpec(
        variable_id="dust_aerosol_mixing_ratio",
        cams_or_source_name="aermr04/05/06",
        units="kg/kg",
        is_mineral_dust_specific=True,
        vertical_support="MODEL_LEVEL_MIXING_RATIO",
        scientific_restriction="Size-bin specific mass mixing ratio on model/pressure levels.",
    ),
    DustVariableSpec(
        variable_id="dust_aerosol_size_bin_mass",
        cams_or_source_name="0.03-0.55 / 0.55-0.9 / 0.9-20 um bins",
        units="kg/kg",
        is_mineral_dust_specific=True,
        vertical_support="MODEL_LEVEL_MIXING_RATIO",
        scientific_restriction="Size bins cannot be summed without consistent dry-air density.",
    ),
    DustVariableSpec(
        variable_id="vertically_integrated_dust_mass",
        cams_or_source_name="tc_dust (derived)",
        units="kg/m2",
        is_mineral_dust_specific=True,
        vertical_support="COLUMN_INTEGRATED",
        scientific_restriction="NEVER convert kg/m2 column mass to surface ug/m3 without vertical layer height profile.",
    ),
    DustVariableSpec(
        variable_id="pm10",
        cams_or_source_name="pm10 / particulate_matter_10um",
        units="ug/m3",
        is_mineral_dust_specific=False,
        vertical_support="SURFACE_MASS",
        scientific_restriction="Total particulate matter <=10 um; NEVER substitute for mineral dust variable.",
    ),
    DustVariableSpec(
        variable_id="pm25",
        cams_or_source_name="pm2p5 / particulate_matter_2.5um",
        units="ug/m3",
        is_mineral_dust_specific=False,
        vertical_support="SURFACE_MASS",
        scientific_restriction="Fine particulate matter <=2.5 um; dominated by combustion/secondary aerosols.",
    ),
    DustVariableSpec(
        variable_id="horizontal_visibility",
        cams_or_source_name="ISD VIS",
        units="m",
        is_mineral_dust_specific=False,
        vertical_support="SURFACE_OPTICAL_OR_MET",
        scientific_restriction="Reduced by fog, rain, snow, smoke, or dust; cause not inferred from VIS alone.",
    ),
    DustVariableSpec(
        variable_id="wind_uv",
        cams_or_source_name="u10/v10 / u/v",
        units="m/s",
        is_mineral_dust_specific=False,
        vertical_support="SURFACE_OPTICAL_OR_MET",
        scientific_restriction="Local wind direction alone NEVER proves Saharan or Mesopotamian dust origin.",
    ),
    DustVariableSpec(
        variable_id="relative_humidity",
        cams_or_source_name="rh / r",
        units="%",
        is_mineral_dust_specific=False,
        vertical_support="SURFACE_OPTICAL_OR_MET",
        scientific_restriction="Hygroscopic aerosol growth affects total AOD, distinct from dry mineral dust.",
    ),
)


# ---------------------------------------------------------------------------
# 3. Dust-to-Total AOD Ratio, Evidence Classification & Controlled ADS Guard
# ---------------------------------------------------------------------------


class DustAodRatioResult(Contract):
    """Strict dust-to-total AOD ratio requiring matching model, valid_time, and grid."""

    model_id: Text
    valid_time_utc: Text
    grid_id: Text
    dust_aod_550nm: FiniteFloat | None = None
    total_aod_550nm: FiniteFloat | None = None
    dust_fraction: FiniteFloat | None = None
    status: Literal[
        "COMPUTED",
        "UNDEFINED_ZERO_TOTAL_AOD",
        "PHYSICAL_CONFLICT_DUST_GT_TOTAL",
        "INCOMPATIBLE_METADATA",
        "NOT_AVAILABLE",
    ]
    scientific_note: Text


def compute_dust_to_total_aod_ratio(
    *,
    dust_model_id: str,
    total_model_id: str,
    dust_valid_time_utc: str,
    total_valid_time_utc: str,
    dust_grid_id: str,
    total_grid_id: str,
    dust_aod_550nm: float | None,
    total_aod_550nm: float | None,
    dust_dataset_id: str = "same",
    total_dataset_id: str = "same",
    dust_wavelength_nm: float = 550.0,
    total_wavelength_nm: float = 550.0,
    dust_column_support: str = "TOTAL_ATMOSPHERIC_COLUMN",
    total_column_support: str = "TOTAL_ATMOSPHERIC_COLUMN",
) -> DustAodRatioResult:
    """Compute dust/total AOD ratio only on matching dataset, model, time, grid, wavelength & column support."""
    if (
        dust_dataset_id != total_dataset_id
        or dust_model_id != total_model_id
        or dust_valid_time_utc != total_valid_time_utc
        or dust_grid_id != total_grid_id
        or abs(dust_wavelength_nm - total_wavelength_nm) > 1e-6
        or dust_column_support != total_column_support
    ):
        return DustAodRatioResult(
            model_id=f"{dust_model_id}!={total_model_id}",
            valid_time_utc=dust_valid_time_utc,
            grid_id=dust_grid_id,
            status="INCOMPATIBLE_METADATA",
            scientific_note="Dust and Total AOD must share identical dataset, model, valid_time, grid, wavelength & column.",
        )
    if dust_aod_550nm is None or total_aod_550nm is None:
        return DustAodRatioResult(
            model_id=dust_model_id,
            valid_time_utc=dust_valid_time_utc,
            grid_id=dust_grid_id,
            status="NOT_AVAILABLE",
            scientific_note="Dust or total AOD missing.",
        )
    if not (math.isfinite(dust_aod_550nm) and math.isfinite(total_aod_550nm)):
        raise ValueError("AOD values must be finite")
    if dust_aod_550nm < 0.0 or total_aod_550nm < 0.0:
        raise ValueError("AOD values cannot be negative")
    if total_aod_550nm <= 1e-9:
        return DustAodRatioResult(
            model_id=dust_model_id,
            valid_time_utc=dust_valid_time_utc,
            grid_id=dust_grid_id,
            dust_aod_550nm=dust_aod_550nm,
            total_aod_550nm=total_aod_550nm,
            status="UNDEFINED_ZERO_TOTAL_AOD",
            scientific_note="Total AOD is zero; dust-to-total ratio is mathematically undefined.",
        )
    # Separate floating-point tolerance (1e-6) from real physical conflict!
    if dust_aod_550nm > total_aod_550nm + 1e-6:
        return DustAodRatioResult(
            model_id=dust_model_id,
            valid_time_utc=dust_valid_time_utc,
            grid_id=dust_grid_id,
            dust_aod_550nm=dust_aod_550nm,
            total_aod_550nm=total_aod_550nm,
            status="PHYSICAL_CONFLICT_DUST_GT_TOTAL",
            scientific_note="Dust AOD exceeds Total AOD beyond 1e-6 float tolerance; refusing physically inconsistent ratio.",
        )
    ratio = min(1.0, round(dust_aod_550nm / total_aod_550nm, 4))
    return DustAodRatioResult(
        model_id=dust_model_id,
        valid_time_utc=dust_valid_time_utc,
        grid_id=dust_grid_id,
        dust_aod_550nm=round(dust_aod_550nm, 4),
        total_aod_550nm=round(total_aod_550nm, 4),
        dust_fraction=ratio,
        status="COMPUTED",
        scientific_note="Model dust-to-total AOD fraction; dimensionless column indicator, NOT surface ug/m3.",
    )


class DustEvidenceClassification(Contract):
    """Dust event evidence class strictly separating observed weather, model, satellite, and source attribution."""

    entity_id: Text
    valid_time_utc: Text
    evidence_class: Literal[
        "OBSERVED_DUST_WEATHER_REPORT",
        "MODELED_DUST_ENHANCEMENT",
        "SATELLITE_AEROSOL_EVIDENCE",
        "MULTISOURCE_DUST_CANDIDATE",
        "LOW_VISIBILITY_UNKNOWN_CAUSE",
        "NO_DUST_EVIDENCE",
    ]
    source_region_attributed: bool = False
    source_region_label: Literal[
        "UNATTRIBUTED_NO_TRAJECTORY_PROOF",
        "SAHARA_TRAJECTORY_VERIFIED",
        "MESOPOTAMIA_TRAJECTORY_VERIFIED",
    ] = "UNATTRIBUTED_NO_TRAJECTORY_PROOF"
    scientific_note: Text


def classify_dust_evidence(
    *,
    entity_id: str,
    valid_time_utc: str,
    observed_dust_weather_code: bool,
    modeled_dust_aod_elevated: bool,
    satellite_aod_elevated: bool,
    low_visibility_m: int | None = None,
    trajectory_attribution_verified: bool = False,
) -> DustEvidenceClassification:
    """Classify dust evidence without fabricating dust storms from PM10 or wind direction."""
    sources_present = sum(
        [observed_dust_weather_code, modeled_dust_aod_elevated, satellite_aod_elevated]
    )
    if sources_present >= 2:
        ev_class: Literal[
            "OBSERVED_DUST_WEATHER_REPORT",
            "MODELED_DUST_ENHANCEMENT",
            "SATELLITE_AEROSOL_EVIDENCE",
            "MULTISOURCE_DUST_CANDIDATE",
            "LOW_VISIBILITY_UNKNOWN_CAUSE",
            "NO_DUST_EVIDENCE",
        ] = "MULTISOURCE_DUST_CANDIDATE"
    elif observed_dust_weather_code:
        ev_class = "OBSERVED_DUST_WEATHER_REPORT"
    elif modeled_dust_aod_elevated:
        ev_class = "MODELED_DUST_ENHANCEMENT"
    elif satellite_aod_elevated:
        ev_class = "SATELLITE_AEROSOL_EVIDENCE"
    elif low_visibility_m is not None and low_visibility_m < 5000:
        ev_class = "LOW_VISIBILITY_UNKNOWN_CAUSE"
    else:
        ev_class = "NO_DUST_EVIDENCE"

    return DustEvidenceClassification(
        entity_id=entity_id,
        valid_time_utc=valid_time_utc,
        evidence_class=ev_class,
        source_region_attributed=trajectory_attribution_verified,
        source_region_label="UNATTRIBUTED_NO_TRAJECTORY_PROOF",
        scientific_note=(
            "Source region (Sahara/Mesopotamia) requires trajectory attribution proof; "
            "wind direction or PM10 alone NEVER proves mineral dust origin."
        ),
    )


class Met7TransferBudgetTracker(Contract):
    """Hard 50 MiB external transfer cap for MET-7 (strictly separate from MET-3 ERA5 ledger)."""

    ledger_id: Text = "met7_pilot_transfer_ledger_v1"
    max_total_bytes: Annotated[StrictInt, Field(gt=0)] = MET7_MAX_PILOT_TRANSFER_BYTES
    transferred_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    reprocessing_external_bytes: Literal[0] = 0
    separate_from_met3_era5_ledger: bool = True

    def record_transfer(self, byte_count: int) -> Met7TransferBudgetTracker:
        if byte_count < 0:
            raise ValueError("byte_count cannot be negative")
        new_total = self.transferred_bytes + byte_count
        if new_total > self.max_total_bytes:
            raise ValueError(
                f"MET-7 transfer budget exceeded: {new_total} B > {self.max_total_bytes} B (50 MiB cap)"
            )
        return self.model_copy(update={"transferred_bytes": new_total})


class CamsAdsAccessCheck(Contract):
    """Read-only check of Copernicus ADS authentication state (never creates credentials)."""

    endpoint: Text = "https://ads.atmosphere.copernicus.eu/api"
    adsapirc_present: bool
    ads_env_key_present: bool
    status: Literal["READY_FOR_SMOKE", "AUTH_REQUIRED"]
    pilot_executed: bool = False
    pm10_substituted_as_dust: bool = False
    scientific_note: Text


def check_cams_ads_access_readonly() -> CamsAdsAccessCheck:
    """Check whether Copernicus ADS credentials already exist without creating or modifying files."""
    adsapirc = Path.home() / ".adsapirc"
    has_file = adsapirc.exists()
    has_env = bool(os.environ.get("ADS_API_KEY") or os.environ.get("CDSAPI_ADS_KEY"))
    if has_file or has_env:
        return CamsAdsAccessCheck(
            adsapirc_present=has_file,
            ads_env_key_present=has_env,
            status="READY_FOR_SMOKE",
            scientific_note="Copernicus ADS credentials detected; small smoke request (<=50 MiB) permitted.",
        )
    return CamsAdsAccessCheck(
        adsapirc_present=False,
        ads_env_key_present=False,
        status="AUTH_REQUIRED",
        scientific_note=(
            "Copernicus ADS credentials (~/.adsapirc or ADS_API_KEY) not configured. "
            "Status remains AUTH_REQUIRED / METADATA_ONLY; PM10 is NEVER substituted as a fake dust pilot."
        ),
    )
