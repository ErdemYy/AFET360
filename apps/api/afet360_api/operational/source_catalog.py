"""Product documentation for the existing operational provider registry."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from afet360_api.config import Settings


class CredentialRequirement(StrEnum):
    NONE = "NONE"
    REQUIRED = "REQUIRED"
    PRODUCT_DEPENDENT = "PRODUCT_DEPENDENT"
    UNVERIFIED = "UNVERIFIED"


@dataclass(frozen=True)
class SourceProfile:
    name: str
    documentation_url: str
    categories: tuple[str, ...]
    phase: str
    credential: CredentialRequirement = CredentialRequirement.NONE
    docs_verified: bool = True
    license_documented: bool = True


DOCUMENTATION_CHECKED_ON = date(2026, 11, 24)
SOURCES = {
    "nasa_firms": SourceProfile(
        "NASA FIRMS",
        "https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html",
        ("active_fire_detection", "product_catalog"),
        "2C",
        CredentialRequirement.REQUIRED,
    ),
    "nasa_earthdata": SourceProfile(
        "NASA Earthdata / CMR",
        "https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html",
        ("collection_metadata", "earth_observation"),
        "2E/4",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "copernicus_cds": SourceProfile(
        "Copernicus Climate Data Store",
        "https://cds.climate.copernicus.eu/how-to-api",
        ("climate_catalog",),
        "2E/4",
        CredentialRequirement.REQUIRED,
    ),
    "era5": SourceProfile(
        "ECMWF ERA5",
        "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels",
        ("reanalysis",),
        "4",
        CredentialRequirement.REQUIRED,
    ),
    "era5_land": SourceProfile(
        "ECMWF ERA5-Land",
        "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land",
        ("land_reanalysis",),
        "4/6/8",
        CredentialRequirement.REQUIRED,
    ),
    "copernicus_effis": SourceProfile(
        "Copernicus EFFIS / CEMS-Fire",
        "https://forest-fire.emergency.copernicus.eu/applications/data-and-services",
        ("fire_danger", "burned_area"),
        "4",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "copernicus_glofas": SourceProfile(
        "Copernicus GloFAS",
        "https://global-flood.emergency.copernicus.eu/general-information/about-glofas/",
        ("river_discharge",),
        "6",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "sentinel2": SourceProfile(
        "Copernicus Sentinel-2 L2A",
        "https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html",
        ("optical_imagery",),
        "3/5",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "sentinel1": SourceProfile(
        "Copernicus Sentinel-1 GRD",
        "https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S1GRD.html",
        ("sar_imagery",),
        "6",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "open_meteo": SourceProfile(
        "Open-Meteo",
        "https://open-meteo.com/en/docs",
        ("weather_forecast", "forecast_archive"),
        "2B/4",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "afad": SourceProfile(
        "AFAD Deprem Dairesi",
        "https://deprem.afad.gov.tr/event-service",
        ("earthquake_catalog",),
        "2D/7",
        license_documented=False,
    ),
    "usgs": SourceProfile(
        "USGS ANSS ComCat",
        "https://earthquake.usgs.gov/fdsnws/event/1/",
        ("earthquake_catalog",),
        "2D/7",
    ),
    "mgm": SourceProfile(
        "Meteoroloji Genel Müdürlüğü / MEVBİS",
        "https://www.turkiye.gov.tr/mevbis-meteorolojik-veri-bilgi-satis-sunum-sistemi",
        ("station_weather",),
        "8/10",
        CredentialRequirement.PRODUCT_DEPENDENT,
        license_documented=False,
    ),
    "openstreetmap": SourceProfile(
        "OpenStreetMap",
        "https://www.openstreetmap.org/copyright",
        ("boundaries", "exposure_vectors"),
        "3/5",
    ),
    "worldpop": SourceProfile(
        "WorldPop Global2",
        "https://api.worldpop.org/v3/about",
        ("population_exposure",),
        "5",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "copernicus_dem": SourceProfile(
        "Copernicus DEM",
        "https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM.html",
        ("digital_surface_model",),
        "3/5/6",
        CredentialRequirement.PRODUCT_DEPENDENT,
    ),
    "mta": SourceProfile(
        "MTA Yerbilimleri",
        "https://yerbilimleri.mta.gov.tr/Default.aspx",
        ("geology", "faults", "landslides"),
        "7/8",
        CredentialRequirement.UNVERIFIED,
        license_documented=False,
    ),
    "geoboundaries": SourceProfile(
        "geoBoundaries TUR ADM1",
        "https://www.geoboundaries.org/api.html",
        ("boundary_candidate",),
        "3",
        license_documented=False,
    ),
    "hgm": SourceProfile(
        "Harita Genel Müdürlüğü",
        "https://www.harita.gov.tr/urun/turkiye-mulki-idare-sinirlari/232",
        ("official_boundary_candidate",),
        "3",
        CredentialRequirement.UNVERIFIED,
        license_documented=False,
    ),
}


def credential_configured(source: str, settings: Settings) -> bool | None:
    if source == "nasa_firms":
        return settings.firms_map_key_configured()
    if source == "nasa_earthdata":
        return settings.nasa_earthdata_token is not None
    if source in {"copernicus_cds", "era5", "era5_land", "copernicus_glofas"}:
        return settings.copernicus_cds_token is not None
    if source in {"sentinel1", "sentinel2", "copernicus_dem"}:
        return (
            settings.copernicus_cdse_client_id is not None
            and settings.copernicus_cdse_client_secret is not None
        )
    if source == "open_meteo":
        return settings.open_meteo_api_key is not None
    return None
