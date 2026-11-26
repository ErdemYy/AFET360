"""Phase 4A wildfire scientific source catalog, resource budgets, and unit conversions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import isfinite
from typing import Literal

CANDIDATE_START_DATE = date(2018, 1, 1)
CANDIDATE_END_DATE = date(2025, 12, 31)
PROTOCOL_VERSION = "wildfire-research-protocol.v1.0"
AOI_KEY = "mugla-research"
AOI_VERSION = "1"
AOI_CRS = "EPSG:32635"
PRIMARY_GRID_M = 10_000
SENSITIVITY_GRID_M = 5_000
EXPECTED_PRIMARY_CELLS = 229
EXPECTED_SENSITIVITY_CELLS = 813
HORIZONS_HOURS: tuple[int, ...] = (24, 48, 72)

ALLOWED_WILDFIRE_HOSTS: frozenset[str] = frozenset(
    {
        "firms.modaps.eosdis.nasa.gov",
        "cmr.earthdata.nasa.gov",
        "archive-api.open-meteo.com",
        "historical-forecast-api.open-meteo.com",
        "previous-runs-api.open-meteo.com",
        "single-runs-api.open-meteo.com",
        "esa-worldcover.s3.eu-central-1.amazonaws.com",
        "maps.effis.emergency.copernicus.eu",
    }
)


@dataclass(frozen=True)
class ResourceBudget:
    """Explicit CPU-first Phase 4A hardware and network guardrails."""

    max_additional_disk_bytes: int = 20 * 1024**3  # 20 GiB pilot ceiling
    max_process_ram_bytes: int = 6 * 1024**3  # Safe ceiling well below 15 GiB host RAM
    max_single_download_bytes: int = 250 * 1024**2  # 250 MiB per file
    max_concurrency: int = 4
    max_retries: int = 3
    connect_timeout_s: float = 10.0
    read_timeout_s: float = 60.0
    total_timeout_s: float = 120.0
    min_free_disk_bytes: int = 10 * 1024**3  # Keep >= 10 GiB free on host SSD


PHASE_4A_BUDGET = ResourceBudget()


@dataclass(frozen=True)
class SourceCatalogEntry:
    """Official dataset metadata separating technical access from legal/scientific rights."""

    dataset_id: str
    provider: str
    product_id: str
    product_version: str
    data_class: Literal[
        "THERMAL_DETECTION",
        "COVERAGE_METADATA",
        "COVERAGE_PIXEL",
        "BURNED_AREA_CROSSCHECK",
        "REANALYSIS",
        "HISTORICAL_FORECAST",
        "LAND_COVER",
        "VEGETATION_INDEX",
        "TOPOGRAPHY",
    ]
    access_method: str
    documentation_url: str
    spatial_coverage: str
    temporal_coverage: str
    resolution: str
    units: str
    license_name: str
    license_url: str
    attribution: str
    storage_rights: str
    processing_rights: str
    redistribution_rights: str
    credential_requirement: str
    request_quota: str
    download_budget_note: str
    as_of_eligible: bool


WILDFIRE_DATA_SOURCES: dict[str, SourceCatalogEntry] = {
    "firms_viirs_snpp_sp": SourceCatalogEntry(
        dataset_id="firms_viirs_snpp_sp",
        provider="nasa_firms",
        product_id="VIIRS_SNPP_SP",
        product_version="Collection 2 Standard",
        data_class="THERMAL_DETECTION",
        access_method="NASA FIRMS Area CSV API (MAP_KEY)",
        documentation_url="https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html",
        spatial_coverage="Global (subsetted to Muğla bbox 27.2,36.3,29.7,37.6)",
        temporal_coverage="2012-01-20 to 2026-08-31 (live availability verified 2026-11-26)",
        resolution="375 m nominal at nadir (scan/track varies off-nadir)",
        units="bright_ti4/ti5: K, frp: MW, scan/track: km, time: UTC",
        license_name="NASA EOSDIS Open Data Policy",
        license_url="https://science.nasa.gov/researchers/science-information-policy/",
        attribution="Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.",
        storage_rights="Permitted for local scientific research archive",
        processing_rights="Permitted (normalization, spatial join, scientific analysis)",
        redistribution_rights="Permitted with NASA EOSDIS attribution; raw archives kept local in AFET360",
        credential_requirement="Free NASA FIRMS MAP_KEY (configured locally)",
        request_quota="5,000 transactions / 10 minutes",
        download_budget_note="~585 x 5-day requests for 2018-2025 (~2-10 MiB total)",
        as_of_eligible=False,
    ),
    "firms_viirs_noaa20_sp": SourceCatalogEntry(
        dataset_id="firms_viirs_noaa20_sp",
        provider="nasa_firms",
        product_id="VIIRS_NOAA20_SP",
        product_version="Collection 2 Standard",
        data_class="THERMAL_DETECTION",
        access_method="NASA FIRMS Area CSV API (MAP_KEY)",
        documentation_url="https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html",
        spatial_coverage="Global (subsetted to Muğla bbox 27.2,36.3,29.7,37.6)",
        temporal_coverage="2018-04-01 to 2026-08-31 (live availability verified 2026-11-26)",
        resolution="375 m nominal at nadir",
        units="bright_ti4/ti5: K, frp: MW, scan/track: km, time: UTC",
        license_name="NASA EOSDIS Open Data Policy",
        license_url="https://science.nasa.gov/researchers/science-information-policy/",
        attribution="Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.",
        storage_rights="Permitted for local scientific research archive",
        processing_rights="Permitted",
        redistribution_rights="Permitted with attribution; raw archives kept local",
        credential_requirement="Free NASA FIRMS MAP_KEY (configured locally)",
        request_quota="5,000 transactions / 10 minutes",
        download_budget_note="~567 x 5-day requests for 2018-04-01..2025-12-31",
        as_of_eligible=False,
    ),
    "firms_viirs_noaa21_sp": SourceCatalogEntry(
        dataset_id="firms_viirs_noaa21_sp",
        provider="nasa_firms",
        product_id="VIIRS_NOAA21_SP",
        product_version="Collection 2 Standard",
        data_class="THERMAL_DETECTION",
        access_method="NASA FIRMS Area CSV API (MAP_KEY)",
        documentation_url="https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html",
        spatial_coverage="Global (subsetted to Muğla bbox 27.2,36.3,29.7,37.6)",
        temporal_coverage="2023-03-01 to 2026-08-31 (live availability verified 2026-11-26)",
        resolution="375 m nominal at nadir",
        units="bright_ti4/ti5: K, frp: MW, scan/track: km, time: UTC",
        license_name="NASA EOSDIS Open Data Policy",
        license_url="https://science.nasa.gov/researchers/science-information-policy/",
        attribution="Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.",
        storage_rights="Permitted for local scientific research archive",
        processing_rights="Permitted",
        redistribution_rights="Permitted with attribution; raw archives kept local",
        credential_requirement="Free NASA FIRMS MAP_KEY (configured locally)",
        request_quota="5,000 transactions / 10 minutes",
        download_budget_note="~208 x 5-day requests for 2023-03-01..2025-12-31",
        as_of_eligible=False,
    ),
    "nasa_cmr_viirs_l2_catalog": SourceCatalogEntry(
        dataset_id="nasa_cmr_viirs_l2_catalog",
        provider="nasa_earthdata",
        product_id="VNP03IMG / VJ103IMG / VJ203IMG / CLDMSK_L2_VIIRS_* / VNP14IMG / VJ114IMG / VJ214IMG",
        product_version="C2 / C2.1 / 002",
        data_class="COVERAGE_METADATA",
        access_method="NASA CMR Public JSON Search API (unauthenticated metadata; pixel files require Earthdata Login)",
        documentation_url="https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html",
        spatial_coverage="Global orbital swaths (queried over Muğla bbox)",
        temporal_coverage="Platform-specific (SNPP 2012+, NOAA-20 2018+, NOAA-21 2023+)",
        resolution="375 m I-band (03IMG/14IMG), 750 m M-band (CLDMSK_L2)",
        units="Swath polygons WGS84, granule UTC start/end, MB size",
        license_name="NASA EOSDIS Open Data Policy",
        license_url="https://science.nasa.gov/researchers/science-information-policy/",
        attribution="NASA LAADS DAAC / LP DAAC EOSDIS CMR Metadata.",
        storage_rights="Permitted for metadata; pixel granules require Earthdata Login",
        processing_rights="Permitted for metadata; pixel QA requires Earthdata Login",
        redistribution_rights="Metadata summaries permitted with attribution",
        credential_requirement="None for CMR metadata; free NASA Earthdata Login required for NetCDF/HDF5 pixel downloads",
        request_quota="Standard CMR rate limits (bounded pagination)",
        download_budget_note="Metadata JSON < 1 MiB; pixel granules 0.4-180 MiB/granule (BLOCKED_USER_ACTION without login)",
        as_of_eligible=False,
    ),
    "open_meteo_era5_reanalysis": SourceCatalogEntry(
        dataset_id="open_meteo_era5_reanalysis",
        provider="open_meteo",
        product_id="archive-api:era5",
        product_version="ERA5 (ECMWF 0.25 deg via Open-Meteo Archive)",
        data_class="REANALYSIS",
        access_method="Open-Meteo Historical Weather Archive API (HTTPS JSON, non-commercial research)",
        documentation_url="https://open-meteo.com/en/docs/historical-weather-api",
        spatial_coverage="Global 0.25 deg native grid (~28 km); Muğla subset via unique native grid points",
        temporal_coverage="1940-01-01 to present (~5-day lag); 2018-2025 complete hourly",
        resolution="0.25 deg (~28 km) native grid, hourly UTC",
        units="°C, %, mm (previous-hour sum), hPa, km/h (normalized to m/s), deg, m³/m³, W/m²",
        license_name="CC BY 4.0 (data) + Open-Meteo Non-Commercial Terms (free hosted API)",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        attribution="Weather reanalysis data by Open-Meteo.com (ECMWF ERA5, Copernicus C3S), CC BY 4.0.",
        storage_rights="Permitted for local non-commercial scientific research",
        processing_rights="Permitted with attribution and modification notice",
        redistribution_rights="Data CC BY 4.0; raw multi-year archives kept local (not committed to Git)",
        credential_requirement="None for non-commercial research tier",
        request_quota="< 10,000 calls/day, < 5,000/hour, < 600/min",
        download_budget_note="Unique Muğla 0.25 deg points x 8 years (~20-60 MiB compressed)",
        as_of_eligible=False,
    ),
    "open_meteo_historical_forecast": SourceCatalogEntry(
        dataset_id="open_meteo_historical_forecast",
        provider="open_meteo",
        product_id="historical-forecast-api / previous-runs-api",
        product_version="Best-Match / ICON-Global / IFS archived runs (30 Nov 2026 ICON grid transition tracked)",
        data_class="HISTORICAL_FORECAST",
        access_method="Open-Meteo Historical Forecast & Previous Runs API (HTTPS JSON)",
        documentation_url="https://open-meteo.com/en/docs/historical-forecast-api",
        spatial_coverage="Global NWP archive; Muğla representative points",
        temporal_coverage="Historical Forecast ~2021-2025; Previous Runs 2024-2025 (24/48/72h offsets)",
        resolution="Model-dependent (~9-13 km nominal)",
        units="°C, %, mm, km/h (normalized to m/s), deg",
        license_name="CC BY 4.0 (data) + Open-Meteo Non-Commercial Terms",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        attribution="Archived NWP forecast series by Open-Meteo.com, CC BY 4.0.",
        storage_rights="Permitted for local non-commercial scientific research",
        processing_rights="Permitted",
        redistribution_rights="Data CC BY 4.0; kept local",
        credential_requirement="None for non-commercial research tier",
        request_quota="< 10,000 calls/day",
        download_budget_note="Bounded pilot sample (< 10 MiB)",
        as_of_eligible=False,
    ),
    "esa_worldcover_2021_v200": SourceCatalogEntry(
        dataset_id="esa_worldcover_2021_v200",
        provider="esa_worldcover",
        product_id="ESA_WorldCover_10m_2021_v200",
        product_version="v200 (2021 reference year)",
        data_class="LAND_COVER",
        access_method="Public AWS Open Data S3 HTTPS COG (anonymous, no credentials)",
        documentation_url="https://esa-worldcover.org/en/data-access",
        spatial_coverage="3x3 deg tile N36E027 (36N-39N, 27E-30E) covering 100% of Muğla AOI",
        temporal_coverage="Static annual map for reference year 2021 (published Oct 2022; NOT as-of eligible for 2018-2021)",
        resolution="10 m (EPSG:4326 source, warped nearest-neighbor to EPSG:32635)",
        units="Categorical uint8 class codes (10..100, 0=NoData)",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        attribution="© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.",
        storage_rights="Permitted (local research storage)",
        processing_rights="Permitted (nearest-neighbor reprojection and zonal class fractions)",
        redistribution_rights="CC BY 4.0 with attribution; raw raster kept local outside Git",
        credential_requirement="None (anonymous public HTTPS)",
        request_quota="AWS Open Data public bucket",
        download_budget_note="Single 93.39 MiB COG tile N36E027",
        as_of_eligible=False,
    ),
    "effis_burned_areas": SourceCatalogEntry(
        dataset_id="effis_burned_areas",
        provider="copernicus_effis",
        product_id="ms:modis.ba.poly (EFFIS Burned Areas WFS)",
        product_version="Copernicus CEMS EFFIS",
        data_class="BURNED_AREA_CROSSCHECK",
        access_method="EFFIS OGC WFS 2.0.0 public endpoint",
        documentation_url="https://forest-fire.emergency.copernicus.eu/applications/data-and-services",
        spatial_coverage="Europe, Middle East, North Africa including Turkey / Muğla",
        temporal_coverage="Annual burned area polygons (2018-2025 layers checked)",
        resolution="Polygon perimeter (~30 ha / MODIS-VIIRS-Sentinel mapped)",
        units="Hectares (area_ha), WGS84 polygons, firedate/lastupdate UTC",
        license_name="CC BY 4.0 (EU Copernicus default)",
        license_url="https://forest-fire.emergency.copernicus.eu/about-effis/data-license",
        attribution="Copernicus Emergency Management Service — European Forest Fire Information System (EFFIS), CC BY 4.0.",
        storage_rights="Permitted for independent scientific cross-check",
        processing_rights="Permitted (never used as cloud mask or exact ignition time)",
        redistribution_rights="CC BY 4.0 with attribution; kept local",
        credential_requirement="None for public WFS",
        request_quota="Bounded small AOI WFS queries",
        download_budget_note="< 5 MiB vector pilot",
        as_of_eligible=False,
    ),
}

# ESA WorldCover v200 official class legend (10 m, uint8)
WORLDCOVER_CLASSES: dict[int, tuple[str, str]] = {
    10: ("forest", "Tree cover"),
    20: ("shrubland", "Shrubland"),
    30: ("grassland", "Grassland"),
    40: ("cropland", "Cropland"),
    50: ("built_up", "Built-up"),
    60: ("bare_ground", "Bare / sparse vegetation"),
    70: ("snow_ice", "Snow and ice"),
    80: ("water", "Permanent water bodies"),
    90: ("wetland", "Herbaceous wetland"),
    95: ("mangroves", "Mangroves"),
    100: ("moss_lichen", "Moss and lichen"),
}

# Meteorological variables evaluated in Phase 4A (Open-Meteo ERA5 hourly)
METEOROLOGY_VARIABLES: tuple[str, ...] = (
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "soil_moisture_0_to_7cm",
    "soil_temperature_0_to_7cm",
    "shortwave_radiation",
)

# Canadian FWI System required meteorological inputs (documented ONLY — FWI NOT computed in Phase 4A)
FWI_REQUIRED_VARIABLES: tuple[str, ...] = (
    "temperature_2m",  # Noon local/UTC air temperature (°C)
    "relative_humidity_2m",  # Noon relative humidity (%)
    "wind_speed_10m",  # 10 m wind speed (km/h for standard FWI equations, stored in m/s + km/h)
    "precipitation",  # 24-hour accumulated precipitation (mm)
)


def kelvin_to_celsius(value_k: float) -> float:
    if not isfinite(value_k) or value_k < 0.0:
        raise ValueError(f"Invalid Kelvin temperature: {value_k}")
    return round(value_k - 273.15, 6)


def celsius_to_kelvin(value_c: float) -> float:
    if not isfinite(value_c) or value_c < -273.15:
        raise ValueError(f"Invalid Celsius temperature: {value_c}")
    return round(value_c + 273.15, 6)


def meters_to_millimeters(value_m: float) -> float:
    if not isfinite(value_m) or value_m < 0.0:
        raise ValueError(f"Invalid precipitation in meters: {value_m}")
    return round(value_m * 1000.0, 6)


def kmh_to_ms(value_kmh: float) -> float:
    if not isfinite(value_kmh) or value_kmh < 0.0:
        raise ValueError(f"Invalid wind speed in km/h: {value_kmh}")
    return round(value_kmh / 3.6, 6)


def ms_to_kmh(value_ms: float) -> float:
    if not isfinite(value_ms) or value_ms < 0.0:
        raise ValueError(f"Invalid wind speed in m/s: {value_ms}")
    return round(value_ms * 3.6, 6)


def wind_components_from_speed_dir(speed_ms: float, direction_deg: float) -> tuple[float, float]:
    """Convert meteorological wind speed (m/s) and direction-from (deg) to (u10, v10) in m/s."""
    import math

    if not (isfinite(speed_ms) and speed_ms >= 0.0 and isfinite(direction_deg)):
        raise ValueError("Wind speed and direction must be finite and speed >= 0")
    rad = math.radians(direction_deg)
    u = -speed_ms * math.sin(rad)
    v = -speed_ms * math.cos(rad)
    return round(u, 6), round(v, 6)


def deaccumulate_precipitation(cumulative_mm: list[float]) -> list[float]:
    """Convert monotonically accumulated precipitation series (mm) into interval totals (mm)."""
    if not cumulative_mm:
        return []
    out: list[float] = []
    prev = 0.0
    for idx, val in enumerate(cumulative_mm):
        if not isfinite(val) or val < 0.0:
            raise ValueError(f"Invalid cumulative precipitation at index {idx}: {val}")
        delta = val if idx == 0 else val - prev
        if delta < -1e-6:
            raise ValueError(
                f"Accumulated precipitation decreased at index {idx}: {val} < {prev}"
            )
        out.append(round(max(0.0, delta), 6))
        prev = val
    return out
