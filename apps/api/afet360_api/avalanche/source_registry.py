"""AVALANCHE-0: Fail-Closed Data Source Registry & License/Redistribution Governance.

Explicitly separates open access from redistribution permission. Every source records
data_license, access_terms, acquisition_permission, redistribution_permission,
temporal_coverage, spatial_resolution, observation_latency, and acquisition_status.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


LicenseStatus = Literal[
    "OPEN_VERIFIED",
    "OPEN_WITH_SHAREALIKE",
    "AUTH_AND_TERMS_REQUIRED",
    "ACADEMIC_CITATION_AND_PERMISSION_CHECK",
    "INSTITUTIONAL_RESTRICTED",
]

AcquisitionPermission = Literal[
    "PERMITTED_WITH_ATTRIBUTION",
    "PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
    "PERMITTED_AFTER_ACCOUNT_AND_TERMS",
    "BLOCKED_PERMISSION_REQUIRED",
]

RedistributionPermission = Literal[
    "REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
    "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE",
    "DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
    "REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
]

AcquisitionStatus = Literal[
    "REUSED_READONLY_FROM_AFET360",
    "PARTIAL_PILOT_REUSED_LOCAL",
    "NOT_ACQUIRED_AV0",
    "METADATA_REVIEWED_NOT_INGESTED",
    "NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
]


AuthenticationStatus = Literal[
    "NOT_REQUIRED",
    "ACCOUNT_VERIFIED_LOCAL",
    "ACCOUNT_REQUIRED_NOT_CONFIGURED",
    "INSTITUTIONAL_PROTOCOL_REQUIRED",
]

TermsAcceptanceStatus = Literal[
    "NOT_REQUIRED",
    "ACCEPTED_VERIFIED",
    "NOT_ACCEPTED_OR_UNVERIFIED",
    "WRITTEN_PERMISSION_REQUIRED",
]

ALLOWED_ACQUISITION_LICENSE_STATUSES: frozenset[str] = frozenset(
    {"OPEN_VERIFIED", "OPEN_WITH_SHAREALIKE", "AUTH_AND_TERMS_REQUIRED"}
)
ALLOWED_ACQUISITION_PERMISSIONS: frozenset[str] = frozenset(
    {
        "PERMITTED_WITH_ATTRIBUTION",
        "PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
        "PERMITTED_AFTER_ACCOUNT_AND_TERMS",
    }
)
ALLOWED_REDISTRIBUTION_PERMISSIONS: frozenset[str] = frozenset(
    {
        "REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE",
        "DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        "REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
    }
)
ALLOWED_AUTH_STATUSES_FOR_OPEN: frozenset[str] = frozenset(
    {"NOT_REQUIRED", "ACCOUNT_VERIFIED_LOCAL"}
)
ALLOWED_TERMS_STATUSES_FOR_OPEN: frozenset[str] = frozenset(
    {"NOT_REQUIRED", "ACCEPTED_VERIFIED"}
)


class AvalancheDataSourceRecord(_StrictModel):
    source_id: str
    category: Literal[
        "HISTORICAL_INVENTORY",
        "METEOROLOGY_AND_REANALYSIS",
        "TERRAIN_AND_LANDCOVER",
        "SATELLITE_SNOW_AND_SAR",
        "EXPOSURE_AND_INFRASTRUCTURE",
        "GEOGRAPHY_AND_CROSSWALK",
    ]
    official_provider: str
    product_name: str
    reference_url_or_doi: str
    data_license: str
    license_status: LicenseStatus
    access_terms: str
    acquisition_permission: AcquisitionPermission
    redistribution_permission: RedistributionPermission
    authentication_status: AuthenticationStatus
    terms_acceptance_status: TermsAcceptanceStatus
    temporal_coverage: str
    spatial_resolution: str
    observation_latency: str
    acquisition_status: AcquisitionStatus
    production_ingestion_eligible: bool
    reused_from_afet360_module: str | None = None
    scientific_limitations: str


AVALANCHE_SOURCE_REGISTRY: tuple[AvalancheDataSourceRecord, ...] = (
    AvalancheDataSourceRecord(
        source_id="afad_tabb_avalanche_inventory",
        category="HISTORICAL_INVENTORY",
        official_provider="AFAD (Afet ve Acil Durum Yönetimi Başkanlığı) — TABB",
        product_name="Türkiye Afet Bilgi Bankası (TABB) Tarihsel Çığ Kayıtları",
        reference_url_or_doi="https://tabb.afad.gov.tr/",
        data_license="Institutional public portal; bulk download & redistribution terms not openly licensed",
        license_status="INSTITUTIONAL_RESTRICTED",
        access_terms="Web portal inspection; institutional permission required for bulk programmatic ingestion and redistribution",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_status="INSTITUTIONAL_PROTOCOL_REQUIRED",
        terms_acceptance_status="WRITTEN_PERMISSION_REQUIRED",
        temporal_coverage="Historical multi-decade Turkish disaster records (completeness varies by decade)",
        spatial_resolution="Settlement / village / district / road-corridor level (often non-polygon)",
        observation_latency="Post-event administrative compilation (days to months)",
        acquisition_status="NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
        production_ingestion_eligible=False,
        scientific_limitations=(
            "Reporting bias toward fatal/settlement/highway events; backcountry and uninhabited "
            "mountain avalanches are severely under-reported; absence of record != zero hazard."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="mgm_snow_temp_wind_stations",
        category="METEOROLOGY_AND_REANALYSIS",
        official_provider="Meteoroloji Genel Müdürlüğü (MGM)",
        product_name="MGM Kar Kalınlığı, Sıcaklık, Rüzgâr ve Yüksek İrtifa İstasyon Gözlemleri",
        reference_url_or_doi="https://www.mgm.gov.tr/",
        data_license="Institutional national meteorological data; paid/protocol-governed archive",
        license_status="INSTITUTIONAL_RESTRICTED",
        access_terms="Written institutional protocol / data purchase required; public web bulletins are NOT bulk open datasets",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_status="INSTITUTIONAL_PROTOCOL_REQUIRED",
        terms_acceptance_status="WRITTEN_PERMISSION_REQUIRED",
        temporal_coverage="Multi-decade national network (high-altitude automated snow stations sparse)",
        spatial_resolution="Point meteorological stations (valley/urban bias; sparse above 2,000 m)",
        observation_latency="Near-real-time operationally for MGM; archival release by institutional request",
        acquisition_status="NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
        production_ingestion_eligible=False,
        scientific_limitations=(
            "Blocked in AV-0 pending institutional protocol; official MGM avalanche bulletins remain "
            "sovereign public warnings and are never replaced by AFET360."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="era5_single_levels_reanalysis",
        category="METEOROLOGY_AND_REANALYSIS",
        official_provider="ECMWF / Copernicus Climate Change Service (C3S)",
        product_name="ERA5 Hourly & Daily Single Levels Reanalysis",
        reference_url_or_doi="https://doi.org/10.24381/cds.adbb2d47",
        data_license="License to use Copernicus Products (free, open with attribution)",
        license_status="AUTH_AND_TERMS_REQUIRED",
        access_terms="Free CDS account + dataset license acceptance; rate-limited CDS queue",
        acquisition_permission="PERMITTED_AFTER_ACCOUNT_AND_TERMS",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="ACCOUNT_VERIFIED_LOCAL",
        terms_acceptance_status="ACCEPTED_VERIFIED",
        temporal_coverage="1940-present (hourly / daily)",
        spatial_resolution="0.25 deg (~25-28 km over Turkiye)",
        observation_latency="~5 days (ERA5T preliminary) / ~2-3 months (final ERA5)",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        production_ingestion_eligible=True,
        reused_from_afet360_module="meteorology (MET-3 smoke 3/3)",
        scientific_limitations=(
            "0.25 deg (~25 km) grid severely smooths alpine topography, ridges, windward/leeward "
            "wind loading, and local freezing-level gradients."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="era5_land_reanalysis",
        category="METEOROLOGY_AND_REANALYSIS",
        official_provider="ECMWF / Copernicus Climate Change Service (C3S)",
        product_name="ERA5-Land Monthly (Reused DR-6R) & Hourly (Deferred AV-3/AV-5)",
        reference_url_or_doi="https://doi.org/10.24381/cds.e2161bac",
        data_license="License to use Copernicus Products (free, open with attribution)",
        license_status="AUTH_AND_TERMS_REQUIRED",
        access_terms="Free CDS account + dataset license acceptance; note 2022-09..2024-02 monthly accumulation known issue",
        acquisition_permission="PERMITTED_AFTER_ACCOUNT_AND_TERMS",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="ACCOUNT_VERIFIED_LOCAL",
        terms_acceptance_status="ACCEPTED_VERIFIED",
        temporal_coverage="1950-present (reused monthly 1989-2025 from DROUGHT-6R; hourly NOT acquired in AV-0)",
        spatial_resolution="0.10 deg (~9 km over Turkiye, 8,258 valid land cells)",
        observation_latency="~5 days (preliminary) / ~2-3 months (final)",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        production_ingestion_eligible=True,
        reused_from_afet360_module="drought (DROUGHT-6R Group D monthly sd/sde/rsn/sf/smlt)",
        scientific_limitations=(
            "Single-layer bulk snow scheme (~9 km) cannot resolve internal weak layers, facets, "
            "or slab mechanics; reused monthly SWE is climatological context ONLY, NEVER daily stability."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="copernicus_dem_glo30",
        category="TERRAIN_AND_LANDCOVER",
        official_provider="European Space Agency (ESA) / Copernicus Programme",
        product_name="Copernicus DEM GLO-30 Public (DGED / COG 30 m)",
        reference_url_or_doi="https://doi.org/10.5270/ESA-c5d3d65",
        data_license="Copernicus DEM License (free, full, and open with mandatory attribution)",
        license_status="OPEN_VERIFIED",
        access_terms="Anonymous HTTPS via AWS Open Data / Copernicus Data Space Ecosystem (CDSE)",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="Static reference surface (TanDEM-X acquisition 2011-2015)",
        spatial_resolution="1 arcsec (~30 m horizontal)",
        observation_latency="Static reference dataset",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        production_ingestion_eligible=True,
        reused_from_afet360_module="terrain (Phase 3C Mugla) & landslide (LS-3 Rize)",
        scientific_limitations=(
            "DSM (includes forest canopy/buildings, not bare-earth DTM); 30 m smooths small "
            "couloirs, cornices, and micro-convexities; national mountain tiles deferred to AV-1."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="afet360_landslide_terrain_archive",
        category="TERRAIN_AND_LANDCOVER",
        official_provider="AFET360 Internal Reuse (Copernicus DEM GLO-30 Upstream)",
        product_name="Existing Landslide LS-3 & Phase 3C Local Terrain Archive",
        reference_url_or_doi="internal://afet360/landslide-ls3-and-phase3c-terrain",
        data_license="Copernicus DEM License (inherited from upstream GLO-30 Public)",
        license_status="OPEN_VERIFIED",
        access_terms="Read-only local reuse; zero re-download of cached tiles",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="Static DEM (already staged locally for Mugla and Rize/Eastern Black Sea)",
        spatial_resolution="30 m (GLO-30 raw tiles + EPSG:32635 COGs)",
        observation_latency="Immediate local read-only reuse",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        production_ingestion_eligible=True,
        reused_from_afet360_module="landslide (LS-3) & terrain (Phase 3C)",
        scientific_limitations=(
            "Covers Mugla (6 tiles) and Rize/Eastern Black Sea (2 tiles: N40E040, N41E040) only; "
            "does NOT cover Eastern Anatolia or Taurus mountain ranges yet."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="modis_snow_cover_mod10a1",
        category="SATELLITE_SNOW_AND_SAR",
        official_provider="NASA NSIDC DAAC (Hall & Riggs, Collection 6.1)",
        product_name="MODIS/Terra & Aqua Snow Cover Daily L3 Global 500 m (MOD10A1 / MYD10A1 v061)",
        reference_url_or_doi="https://doi.org/10.5067/MODIS/MOD10A1.061",
        data_license="NASA Earth Science Open Data Policy (free, open, unrestricted with citation)",
        license_status="AUTH_AND_TERMS_REQUIRED",
        access_terms="NASA Earthdata Login (or Planetary Computer STAC/SAS COG mirror); TLS verified",
        acquisition_permission="PERMITTED_AFTER_ACCOUNT_AND_TERMS",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="ACCOUNT_REQUIRED_NOT_CONFIGURED",
        terms_acceptance_status="NOT_ACCEPTED_OR_UNVERIFIED",
        temporal_coverage="2000-02-24 to present (Terra) / 2002-07-04 to present (Aqua)",
        spatial_resolution="500 m Sinusoidal grid (NDSI Snow Cover)",
        observation_latency="1-3 days",
        acquisition_status="NOT_ACQUIRED_AV0",
        production_ingestion_eligible=True,
        scientific_limitations=(
            "Optical sensor blocked by winter cloud cover and forest canopy; 500 m resolution "
            "cannot resolve individual avalanche paths; measures NDSI snow cover, NOT snow depth/SWE."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="sentinel_1_sar_grd",
        category="SATELLITE_SNOW_AND_SAR",
        official_provider="ESA / Copernicus Programme",
        product_name="Sentinel-1 C-Band SAR Ground Range Detected (IW GRD)",
        reference_url_or_doi="https://dataspace.copernicus.eu/",
        data_license="Copernicus Open Data Legal Notice (free, full, open with attribution)",
        license_status="OPEN_VERIFIED",
        access_terms="Copernicus Data Space Ecosystem (CDSE) / AWS / Planetary Computer (account/API token for CDSE)",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="2014-10 to present (6-12 day repeat; S1B retired Dec 2021, S1C launched Dec 2024)",
        spatial_resolution="10 m pixel spacing (~20 m spatial resolution)",
        observation_latency="Hours to 1 day (NRT/archive)",
        acquisition_status="NOT_ACQUIRED_AV0",
        production_ingestion_eligible=True,
        scientific_limitations=(
            "Severe radar layover, foreshortening, and shadow in steep Turkish alpine valleys; "
            "dry snow is largely transparent to C-band SAR; detects wet snow & rough debris primarily."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="sentinel_2_optical_l2a",
        category="SATELLITE_SNOW_AND_SAR",
        official_provider="ESA / Copernicus Programme",
        product_name="Sentinel-2 MSI Level-2A Surface Reflectance",
        reference_url_or_doi="https://dataspace.copernicus.eu/",
        data_license="Copernicus Open Data Legal Notice (free, full, open with attribution)",
        license_status="OPEN_VERIFIED",
        access_terms="Copernicus Data Space Ecosystem (CDSE) / Planetary Computer / AWS Open Data",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="2015-06 to present (5-day revisit with S2A+S2B)",
        spatial_resolution="10 m (VNIR) / 20 m (SWIR for NDSI)",
        observation_latency="Hours to 1 day",
        acquisition_status="NOT_ACQUIRED_AV0",
        production_ingestion_eligible=True,
        scientific_limitations=(
            "Blocked by persistent winter cloud cover during active avalanche storm cycles; "
            "useful for clear-sky snowline validation and post-event debris inspection."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="esa_worldcover_10m",
        category="TERRAIN_AND_LANDCOVER",
        official_provider="European Space Agency (ESA WorldCover Consortium)",
        product_name="ESA WorldCover 10 m v200 (2021)",
        reference_url_or_doi="https://doi.org/10.5281/zenodo.7254221",
        data_license="Creative Commons Attribution 4.0 International (CC-BY-4.0)",
        license_status="OPEN_VERIFIED",
        access_terms="Open download via Zenodo / ESA / Planetary Computer",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="2020 (v100) and 2021 (v200) static global land cover",
        spatial_resolution="10 m",
        observation_latency="Static annual product",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        production_ingestion_eligible=True,
        reused_from_afet360_module="drought (DROUGHT-5 5-tile pilot)",
        scientific_limitations=(
            "Distinguishes tree cover class (10) from open terrain, but lacks forest canopy density "
            "(%), stem spacing, and tree height required for detailed protection-forest modeling."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="openstreetmap_infrastructure",
        category="EXPOSURE_AND_INFRASTRUCTURE",
        official_provider="OpenStreetMap Contributors (Geofabrik / Overpass)",
        product_name="OpenStreetMap Roads, Buildings, Mountain Passes & Settlements",
        reference_url_or_doi="https://www.openstreetmap.org/copyright",
        data_license="Open Database License (ODbL 1.0)",
        license_status="OPEN_WITH_SHAREALIKE",
        access_terms="Open access; redistribution of derived databases triggers ODbL Share-Alike & attribution",
        acquisition_permission="PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
        redistribution_permission="REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="Continuously updated crowd-sourced vector database",
        spatial_resolution="Vector features (building footprints, road centerlines, place nodes)",
        observation_latency="Daily extracts (Geofabrik)",
        acquisition_status="NOT_ACQUIRED_AV0",
        production_ingestion_eligible=True,
        scientific_limitations=(
            "Incomplete rural hamlet and seasonal yayla building completeness in remote Eastern "
            "Anatolia and Eastern Black Sea valleys; open access != unrestricted redistribution (ODbL)."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="academic_turkiye_avalanche_inventories",
        category="HISTORICAL_INVENTORY",
        official_provider="Peer-Reviewed Academic Publications (Aydin et al. 2014; Varol 2022; Avsin & Caki 2021; Ozsahin & Kaymaz 2014)",
        product_name="Published Turkish Avalanche Case Studies & Regional Inventories",
        reference_url_or_doi="https://doi.org/10.5194/nhess-14-1145-2014",
        data_license="Mixed publisher licenses (CC-BY for NHESS; Elsevier/DergiPark copyright for others)",
        license_status="ACADEMIC_CITATION_AND_PERMISSION_CHECK",
        access_terms="Open-access reading for NHESS/DergiPark; bulk digitization of copyrighted tables/polygons requires license verification",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="WRITTEN_PERMISSION_REQUIRED",
        temporal_coverage="Selected catastrophic and regional events (1950s-2021)",
        spatial_resolution="Case-study paths (e.g., Uzengili, Yaylaonu, Bahcesaray, Uzungol) to provincial tables",
        observation_latency="Peer-reviewed publication cycle (months to years)",
        acquisition_status="METADATA_REVIEWED_NOT_INGESTED",
        production_ingestion_eligible=False,
        scientific_limitations=(
            "Non-uniform schemas, selective catastrophic-event focus, and mixed publisher copyright; "
            "requires per-paper license clearance in AV-2 before ingesting structured records."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="noaa_ghcn_isd_turkiye_met_reuse",
        category="METEOROLOGY_AND_REANALYSIS",
        official_provider="NOAA National Centers for Environmental Information (NCEI)",
        product_name="GHCN-Daily (59 Turkiye Stations) & ISD Hourly (7 Pilot Stations) — Reused from MET-1/MET-7",
        reference_url_or_doi="https://doi.org/10.7289/V5D21VHZ",
        data_license="U.S. Government Public Domain (open access & redistribution permitted)",
        license_status="OPEN_VERIFIED",
        access_terms="Read-only local reuse from AFET360 MET-1 / MET-3 / MET-7 archives",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="Multi-decade GHCN-Daily (59 stations); 2023-2024 ISD pilot (7 stations)",
        spatial_resolution="Point synoptic/airport stations (54/81 provinces for GHCN; valley/low-altitude bias)",
        observation_latency="1-3 days upstream; local snapshot reused read-only",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        production_ingestion_eligible=True,
        reused_from_afet360_module="meteorology (MET-1/MET-3/MET-7)",
        scientific_limitations=(
            "GHCN SNOW is 0/59 stations in Turkiye; SNWD present in 43/59 stations; zero SWE or "
            "snow density; stations sit primarily in valleys/airports rather than alpine release zones."
        ),
    ),
    AvalancheDataSourceRecord(
        source_id="geoboundaries_tur_adm1_81_provinces",
        category="GEOGRAPHY_AND_CROSSWALK",
        official_provider="geoBoundaries (William & Mary geoLab) — Reused from MET-1",
        product_name="Turkiye 81 Administrative Provinces (ADM1) & National Grid Crosswalks",
        reference_url_or_doi="https://www.geoboundaries.org/",
        data_license="Creative Commons Attribution 4.0 International (CC-BY-4.0)",
        license_status="OPEN_VERIFIED",
        access_terms="Read-only local reuse from AFET360 MET-1 archive (780,043.46 km2, SHA-256 verified)",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="Static administrative boundary reference",
        spatial_resolution="Provincial ADM1 polygons (81 provinces)",
        observation_latency="Static reference dataset",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        production_ingestion_eligible=True,
        reused_from_afet360_module="meteorology (MET-1)",
        scientific_limitations=(
            "Administrative province boundaries are for national indexing/reporting only and do NOT "
            "represent physical mountain catchments or uniform avalanche hazard zones."
        ),
    ),
)

AVALANCHE_SOURCE_MAP: dict[str, AvalancheDataSourceRecord] = {
    s.source_id: s for s in AVALANCHE_SOURCE_REGISTRY
}


def is_avalanche_source_eligible_for_acquisition(
    source: AvalancheDataSourceRecord,
) -> tuple[bool, str]:
    """Strict allowlist fail-closed acquisition gate (AV-0R hardened).

    Explicitly evaluates all 7 governance dimensions:
    data_license, license_status, acquisition_permission, redistribution_permission,
    authentication_status, terms_acceptance_status, production_ingestion_eligible.
    Unknown or contradictory states ALWAYS fail closed.
    """
    if not source.data_license or not source.data_license.strip():
        return False, "BLOCKED_MISSING_DATA_LICENSE"
    if not source.production_ingestion_eligible:
        return False, f"BLOCKED_NOT_PRODUCTION_ELIGIBLE:{source.license_status}"
    if source.license_status not in ALLOWED_ACQUISITION_LICENSE_STATUSES:
        return False, f"BLOCKED_UNALLOWLISTED_LICENSE_STATUS:{source.license_status}"
    if source.acquisition_permission not in ALLOWED_ACQUISITION_PERMISSIONS:
        return (
            False,
            f"BLOCKED_ACQUISITION_PERMISSION:{source.acquisition_permission}",
        )
    if source.redistribution_permission not in ALLOWED_REDISTRIBUTION_PERMISSIONS:
        return (
            False,
            f"BLOCKED_UNKNOWN_REDISTRIBUTION_PERMISSION:{source.redistribution_permission}",
        )

    if source.license_status == "OPEN_VERIFIED":
        if source.acquisition_permission != "PERMITTED_WITH_ATTRIBUTION":
            return (
                False,
                "BLOCKED_CONTRADICTORY_OPEN_VERIFIED_PERMISSION:"
                f"{source.acquisition_permission}",
            )
        if source.authentication_status not in ALLOWED_AUTH_STATUSES_FOR_OPEN:
            return (
                False,
                f"BLOCKED_AUTH_REQUIRED:{source.authentication_status}",
            )
        if source.terms_acceptance_status not in ALLOWED_TERMS_STATUSES_FOR_OPEN:
            return (
                False,
                f"BLOCKED_TERMS_REQUIRED:{source.terms_acceptance_status}",
            )
        return True, "ELIGIBLE_OPEN_VERIFIED"

    if source.license_status == "OPEN_WITH_SHAREALIKE":
        if source.acquisition_permission != "PERMITTED_WITH_SHAREALIKE_COMPLIANCE":
            return (
                False,
                "BLOCKED_CONTRADICTORY_SHAREALIKE_PERMISSION:"
                f"{source.acquisition_permission}",
            )
        if (
            source.redistribution_permission
            != "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE"
        ):
            return (
                False,
                "BLOCKED_CONTRADICTORY_SHAREALIKE_REDISTRIBUTION:"
                f"{source.redistribution_permission}",
            )
        if source.authentication_status not in ALLOWED_AUTH_STATUSES_FOR_OPEN:
            return (
                False,
                f"BLOCKED_AUTH_REQUIRED:{source.authentication_status}",
            )
        if source.terms_acceptance_status not in ALLOWED_TERMS_STATUSES_FOR_OPEN:
            return (
                False,
                f"BLOCKED_TERMS_REQUIRED:{source.terms_acceptance_status}",
            )
        return True, "ELIGIBLE_WITH_ODBL_SHAREALIKE_COMPLIANCE"

    if source.license_status == "AUTH_AND_TERMS_REQUIRED":
        if source.acquisition_permission != "PERMITTED_AFTER_ACCOUNT_AND_TERMS":
            return (
                False,
                "BLOCKED_CONTRADICTORY_AUTH_PERMISSION:"
                f"{source.acquisition_permission}",
            )
        if source.authentication_status != "ACCOUNT_VERIFIED_LOCAL":
            return (
                False,
                f"BLOCKED_AUTH_NOT_VERIFIED:{source.authentication_status}",
            )
        if source.terms_acceptance_status != "ACCEPTED_VERIFIED":
            return (
                False,
                f"BLOCKED_TERMS_NOT_ACCEPTED:{source.terms_acceptance_status}",
            )
        return True, "ELIGIBLE_WITH_VERIFIED_ACCOUNT_AND_TERMS"

    return False, f"BLOCKED_FAIL_CLOSED_UNHANDLED_STATE:{source.license_status}"
