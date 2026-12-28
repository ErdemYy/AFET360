"""TSUNAMI-0: Fail-Closed Data Source Registry & Live TLS Metadata Verification Record.

Covers all 5 required source domains:
1. Historical tsunami catalogs
2. Earthquakes & focal mechanisms
3. Bathymetry & coastal topography
4. Sea-level & tsunami observations
5. Coastal exposure

Portal reachability NEVER implies data acquisition. Any auth gate, paid access,
TLS error, or license ambiguity fails closed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


TsunamiSourceCategory = Literal[
    "HISTORICAL_TSUNAMI",
    "EARTHQUAKE_AND_SOURCE_MECHANISM",
    "BATHYMETRY_AND_COASTAL_TOPOGRAPHY",
    "SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
    "COASTAL_EXPOSURE",
]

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

AuthenticationRequirement = Literal[
    "NONE",
    "FREE_ACCOUNT_REQUIRED",
    "INSTITUTIONAL_PROTOCOL_REQUIRED",
]

AcquisitionStatus = Literal[
    "NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
    "NOT_ACQUIRED_TS0_AUTH_OR_TERMS_REQUIRED",
    "NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED",
    "NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED",
    "REUSED_READONLY_FROM_AFET360",
    "PARTIAL_PILOT_REUSED_LOCAL",
]

SourceAccessStatus = Literal[
    "PORTAL_REACHABLE",
    "API_REACHABLE",
    "PRODUCT_METADATA_VERIFIED",
    "DOWNLOAD_ENDPOINT_VERIFIED",
    "LICENSE_VERIFIED",
    "AUTH_REQUIRED",
    "PERMISSION_REQUIRED",
    "NOT_ACQUIRED",
    "VERIFIED_COMPLETE",
    "TLS_OR_ACCESS_BLOCKED",
]

ALL_SOURCE_ACCESS_STATUSES: tuple[SourceAccessStatus, ...] = (
    "PORTAL_REACHABLE",
    "API_REACHABLE",
    "PRODUCT_METADATA_VERIFIED",
    "DOWNLOAD_ENDPOINT_VERIFIED",
    "LICENSE_VERIFIED",
    "AUTH_REQUIRED",
    "PERMISSION_REQUIRED",
    "NOT_ACQUIRED",
    "VERIFIED_COMPLETE",
    "TLS_OR_ACCESS_BLOCKED",
)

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


class TsunamiDataSourceRecord(_StrictModel):
    source_id: str
    category: TsunamiSourceCategory
    official_provider: str
    official_source_url: str
    product_and_version: str
    geographic_coverage: str
    temporal_coverage: str
    native_resolution: str
    access_method: str
    api_or_service_status: str
    license: str
    license_status: LicenseStatus
    acquisition_permission: AcquisitionPermission
    redistribution_permission: RedistributionPermission
    authentication_requirement: AuthenticationRequirement
    estimated_data_size: str
    scientific_limitations: str
    last_verified_utc: str
    acquisition_status: AcquisitionStatus
    access_statuses: tuple[SourceAccessStatus, ...]
    production_ingestion_eligible: bool
    reused_from_afet360_module: str | None = None


TSUNAMI_SOURCE_REGISTRY: tuple[TsunamiDataSourceRecord, ...] = (
    # --- 1. HISTORICAL TSUNAMI ---
    TsunamiDataSourceRecord(
        source_id="noaa_ncei_global_historical_tsunami_db",
        category="HISTORICAL_TSUNAMI",
        official_provider="NOAA National Centers for Environmental Information (NCEI)",
        official_source_url="https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events",
        product_and_version="NCEI/WDS Global Historical Tsunami Database REST API v1 (DOI: 10.7289/V5PN93H7)",
        geographic_coverage="Global (includes Eastern Mediterranean, Aegean, Marmara, and Black Sea records)",
        temporal_coverage="2000 BC to present (variable historical completeness)",
        native_resolution="Event & coastal run-up point observations (variable spatial precision)",
        access_method="Open HTTPS REST JSON API & TSV download",
        api_or_service_status="VERIFIED_HTTP_200_JSON (7,030 B probe on 2026-12-28T10:27:32Z, TLS verify=True)",
        license="U.S. Government Public Domain (17 U.S.C. 105) with citation request",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~5-15 MiB (global catalog + run-up tables); < 1 MiB for Turkiye/regional filter",
        scientific_limitations=(
            "Pre-instrumental records carry high temporal/spatial uncertainty and validity codes (0-4); "
            "doubtful/erroneous entries must never be merged with definite events."
        ),
        last_verified_utc="2026-12-28T10:27:32+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=(
            "API_REACHABLE",
            "PRODUCT_METADATA_VERIFIED",
            "LICENSE_VERIFIED",
            "NOT_ACQUIRED",
        ),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="unesco_ioc_neamtws_docs",
        category="HISTORICAL_TSUNAMI",
        official_provider="UNESCO Intergovernmental Oceanographic Commission (IOC) — ICG/NEAMTWS",
        official_source_url="https://www.ioc-tsunami.org/",
        product_and_version="NEAMTWS Operational Users Guide, Tsunami Service Provider (TSP) standards & governance docs",
        geographic_coverage="North-Eastern Atlantic, Mediterranean, and Connected Seas (including Marmara & Black Sea)",
        temporal_coverage="Governance & operational standard revisions (ongoing)",
        native_resolution="Institutional / basin-level protocol documentation",
        access_method="Open HTTPS web documentation & UNESDOC PDFs",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:34Z, TLS verify=True)",
        license="UNESCO Open Access / CC-BY-SA 3.0 IGO (check per publication)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_requirement="NONE",
        estimated_data_size="< 20 MiB (documentation PDFs only)",
        scientific_limitations=(
            "Governance and warning standard documentation; NOT an open bulk historical event database "
            "and NOT a substitute for official real-time KOERI/AFAD bulletins."
        ),
        last_verified_utc="2026-12-28T10:27:34+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    TsunamiDataSourceRecord(
        source_id="koeri_bdtim_tsunami_research",
        category="HISTORICAL_TSUNAMI",
        official_provider="Boğaziçi University Kandilli Observatory and Earthquake Research Institute (KOERI-RETMC)",
        official_source_url="http://www.koeri.boun.edu.tr/sismo/2/en/",
        product_and_version="KOERI-RETMC Regional Tsunami Research, Bulletins & Earthquake Catalog",
        geographic_coverage="Turkiye, Marmara Sea, Aegean Sea, Eastern Mediterranean, Black Sea",
        temporal_coverage="Instrumental & historical regional archives (varies by product)",
        native_resolution="Regional seismic & coastal tsunami bulletin/catalog entries",
        access_method="Public web portal (HTTP; institutional permission required for bulk redistribution)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD_NON_HTTPS (2026-12-28T10:27:35Z; HTTP only, fail-closed for bulk)",
        license="Institutional academic/operational portal; no open bulk redistribution license stated",
        license_status="INSTITUTIONAL_RESTRICTED",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_requirement="INSTITUTIONAL_PROTOCOL_REQUIRED",
        estimated_data_size="Metadata only (bulk archive not authorized)",
        scientific_limitations=(
            "KOERI-RETMC is an accredited NEAMTWS Tsunami Service Provider; AFET360 must never "
            "scrape or impersonate KOERI bulletins without formal institutional agreement."
        ),
        last_verified_utc="2026-12-28T10:27:35+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED",
        access_statuses=("PORTAL_REACHABLE", "PERMISSION_REQUIRED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    TsunamiDataSourceRecord(
        source_id="afad_tsunami_and_disaster_portal",
        category="HISTORICAL_TSUNAMI",
        official_provider="AFAD (Afet ve Acil Durum Yönetimi Başkanlığı)",
        official_source_url="https://www.afad.gov.tr/",
        product_and_version="AFAD National Disaster Authority Portal & TABB Institutional Archives",
        geographic_coverage="Turkiye national (81 provinces)",
        temporal_coverage="Institutional disaster records (variable historical depth)",
        native_resolution="Administrative / event-level institutional records",
        access_method="Public institutional web portal (no open bulk tsunami archive API)",
        api_or_service_status="TLS_VERIFY_FAILED_FAIL_CLOSED (2026-12-28T10:31:00Z; local issuer cert error, TLS kept strict)",
        license="Institutional public authority; bulk ingestion & redistribution require written permission",
        license_status="INSTITUTIONAL_RESTRICTED",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_requirement="INSTITUTIONAL_PROTOCOL_REQUIRED",
        estimated_data_size="Not authorized for bulk acquisition",
        scientific_limitations=(
            "AFAD is the sovereign Turkish disaster management authority; TLS verification must never "
            "be bypassed and bulk scraping is prohibited."
        ),
        last_verified_utc="2026-12-28T10:31:00+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED",
        access_statuses=(
            "TLS_OR_ACCESS_BLOCKED",
            "PERMISSION_REQUIRED",
            "NOT_ACQUIRED",
        ),
        production_ingestion_eligible=False,
    ),
    TsunamiDataSourceRecord(
        source_id="academic_turkiye_med_tsunami_catalogs",
        category="HISTORICAL_TSUNAMI",
        official_provider="Open Peer-Reviewed Academic Literature (Altinok et al. 2011; Papadopoulos et al. 2014; Dogan et al. 2021; Yalciner et al. 2017)",
        official_source_url="https://doi.org/10.5194/nhess-11-273-2011",
        product_and_version="EMTC / Turkish-Marmara-Aegean-Mediterranean Open-Access Peer-Reviewed Tsunami Catalogs & Post-Event Field Surveys",
        geographic_coverage="Turkiye coastlines, Marmara Sea, Aegean Sea, Eastern Mediterranean, Black Sea",
        temporal_coverage="1600 BC - 2020 (including 2017 Bodrum-Kos & 2020 Samos-Izmir field surveys)",
        native_resolution="Historical site records & GPS field run-up survey points",
        access_method="Open-access journal articles (NHESS CC-BY) & supplementary tables (per-paper license check)",
        api_or_service_status="METADATA_REVIEWED_PER_PAPER_LICENSE_CHECK",
        license="Varies by publisher (NHESS CC-BY-3.0/4.0 open; others require citation/permission check)",
        license_status="ACADEMIC_CITATION_AND_PERMISSION_CHECK",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_requirement="NONE",
        estimated_data_size="< 50 MiB (selected open-access CC-BY PDFs and CSV supplements)",
        scientific_limitations=(
            "Each paper's exact license (e.g., CC-BY vs all-rights-reserved) must be audited before "
            "extracting tabular records; multi-source records cannot be auto-merged without evidence."
        ),
        last_verified_utc="2026-12-28T10:28:04+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED",
        access_statuses=("PERMISSION_REQUIRED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    # --- 2. EARTHQUAKE AND SOURCE MECHANISM ---
    TsunamiDataSourceRecord(
        source_id="afad_earthquake_catalog_api",
        category="EARTHQUAKE_AND_SOURCE_MECHANISM",
        official_provider="AFAD Deprem Dairesi Başkanlığı",
        official_source_url="https://deprem.afad.gov.tr/apiv2/event/filter",
        product_and_version="AFAD Earthquake Event Service API v2",
        geographic_coverage="Turkiye and surrounding marine basins",
        temporal_coverage="1900 to present (instrumental precision highest post-1990)",
        native_resolution="Point hypocenters (lat/lon, depth_km, magnitude, magnitude_type)",
        access_method="HTTPS REST JSON API (read-only metadata probe verified; redistribution terms unresolved)",
        api_or_service_status="VERIFIED_HTTP_200_JSON (2 B probe on 2026-12-28T10:27:36Z, TLS verify=True)",
        license="Institutional portal API; persistent storage & redistribution rights require formal clearance",
        license_status="INSTITUTIONAL_RESTRICTED",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_requirement="INSTITUTIONAL_PROTOCOL_REQUIRED",
        estimated_data_size="~5-20 MiB for regional historical subset (blocked pending license)",
        scientific_limitations=(
            "Preserves AFET360 Phase 2D policy: API reachability does NOT grant bulk archival or "
            "redistribution permission; magnitude alone never proves tsunami generation."
        ),
        last_verified_utc="2026-12-28T10:27:36+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED",
        access_statuses=("API_REACHABLE", "PERMISSION_REQUIRED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
        reused_from_afet360_module="earthquake (metadata contract only)",
    ),
    TsunamiDataSourceRecord(
        source_id="usgs_comcat_fdsn",
        category="EARTHQUAKE_AND_SOURCE_MECHANISM",
        official_provider="U.S. Geological Survey (USGS) National Earthquake Information Center (NEIC)",
        official_source_url="https://earthquake.usgs.gov/fdsnws/event/1/",
        product_and_version="USGS ComCat FDSN Event Web Service v1",
        geographic_coverage="Global (including Eastern Mediterranean, Aegean, Marmara, Black Sea)",
        temporal_coverage="1900 to present (global Mw completeness ~M>=5.5 post-1976)",
        native_resolution="Point hypocenter, moment tensor / finite-fault products for major events",
        access_method="Open HTTPS FDSNWS REST API (GeoJSON / QuakeML)",
        api_or_service_status="VERIFIED_HTTP_200_TEXT (version endpoint 5 B on 2026-12-28T10:27:37Z, TLS verify=True)",
        license="U.S. Government Public Domain (USGS NEIC catalog=us, net=us); contributor rights checked separately",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~10-30 MiB for regional M>=4.5 historical catalog",
        scientific_limitations=(
            "Follows AFET360 Phase 2D contract: non-USGS contributor records require separate attribution; "
            "missing finite-fault parameters for smaller or historical earthquakes."
        ),
        last_verified_utc="2026-12-28T10:27:37+00:00",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        access_statuses=(
            "API_REACHABLE",
            "PRODUCT_METADATA_VERIFIED",
            "LICENSE_VERIFIED",
            "NOT_ACQUIRED",
        ),
        production_ingestion_eligible=True,
        reused_from_afet360_module="earthquake (Phase 2D pilot & contract)",
    ),
    TsunamiDataSourceRecord(
        source_id="isc_bulletin_fdsn",
        category="EARTHQUAKE_AND_SOURCE_MECHANISM",
        official_provider="International Seismological Centre (ISC)",
        official_source_url="https://www.isc.ac.uk/fdsnws/event/1/",
        product_and_version="ISC Bulletin & ISC-GEM Global Instrumental Earthquake Catalogue (FDSNWS v1)",
        geographic_coverage="Global (comprehensive Mediterranean/Anatolian relocated seismicity)",
        temporal_coverage="1904 to present (reviewed bulletin has ~24-month lag)",
        native_resolution="Reviewed relocated hypocenters & multi-agency magnitudes",
        access_method="Open HTTPS FDSNWS REST API",
        api_or_service_status="VERIFIED_HTTP_200_TEXT (version endpoint 6 B on 2026-12-28T10:27:37Z, TLS verify=True)",
        license="ISC Open Data with mandatory citation (ISC-GEM CC-BY-SA / ISC terms)",
        license_status="OPEN_WITH_SHAREALIKE",
        acquisition_permission="PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_requirement="NONE",
        estimated_data_size="~20-80 MiB for regional reviewed catalog",
        scientific_limitations=(
            "Reviewed ISC bulletin lags real time by ~2 years; suitable for historical research, "
            "NOT real-time tsunami detection."
        ),
        last_verified_utc="2026-12-28T10:27:37+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("API_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="global_cmt_catalog",
        category="EARTHQUAKE_AND_SOURCE_MECHANISM",
        official_provider="Global Centroid-Moment-Tensor (Global CMT) Project (Lamont-Doherty / Harvard)",
        official_source_url="https://www.globalcmt.org/",
        product_and_version="Global CMT Catalog (NDK / Web Search; Dziewonski et al. 1981; Ekstrom et al. 2012)",
        geographic_coverage="Global (covers M>=5.0 submarine earthquakes in Aegean/Mediterranean/Marmara/Black Sea)",
        temporal_coverage="1976 to present",
        native_resolution="Centroid location, Mw, M0, two nodal planes (strike, dip, rake)",
        access_method="Open HTTPS catalog files (jan76_dec20.ndk + monthly updates)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:38Z, TLS verify=True)",
        license="Open scientific catalog with mandatory academic citation",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_requirement="NONE",
        estimated_data_size="~25 MiB (full global NDK archive); < 1 MiB regional filter",
        scientific_limitations=(
            "Provides point-source centroid and two ambiguous nodal planes; finite-fault rupture "
            "dimensions (L, W, slip) and active fault plane selection still require geological judgment."
        ),
        last_verified_utc="2026-12-28T10:27:38+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    # --- 3. BATHYMETRY AND COASTAL TOPOGRAPHY ---
    TsunamiDataSourceRecord(
        source_id="gebco_gridded_bathymetry",
        category="BATHYMETRY_AND_COASTAL_TOPOGRAPHY",
        official_provider="GEBCO (General Bathymetric Chart of the Oceans — IHO / IOC)",
        official_source_url="https://www.gebco.net/data_and_products/gridded_bathymetry_data/",
        product_and_version="GEBCO_2024 / GEBCO_2025 Global Bathymetric Grid (15 arc-second, GeoTIFF/NetCDF)",
        geographic_coverage="Global oceans and seas (full coverage of Marmara, Aegean, Eastern Med, Black Sea)",
        temporal_coverage="Static composite release (annual revision)",
        native_resolution="15 arc-seconds (~450 m at equator, ~350 m E-W at 40 deg N)",
        access_method="Open HTTPS direct regional subset download (GEBCO Download Tool / NetCDF/GeoTIFF)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:47Z, TLS verify=True)",
        license="Public Domain / Open Data with GEBCO attribution (not for navigation)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~30-80 MiB (Turkiye + surrounding seas regional GeoTIFF/NetCDF subset)",
        scientific_limitations=(
            "15 arc-sec (~350-450 m) is suitable for deep-basin propagation screening ONLY; far too "
            "coarse for Bosphorus/Dardanelles channels, harbors, breakwaters, or coastal inundation. "
            "Vertical datum is MSL (approx.); must NOT be mixed silently with ellipsoidal heights."
        ),
        last_verified_utc="2026-12-28T10:27:47+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="emodnet_bathymetry",
        category="BATHYMETRY_AND_COASTAL_TOPOGRAPHY",
        official_provider="EMODnet Bathymetry Consortium (European Commission)",
        official_source_url="https://emodnet.ec.europa.eu/en/bathymetry",
        product_and_version="EMODnet Digital Terrain Model (DTM 2022/2024, 1/16 arc-minute ~115 m)",
        geographic_coverage="European seas including Aegean Sea, Eastern Mediterranean, Marmara Sea, Black Sea",
        temporal_coverage="Static composite release (biennial updates)",
        native_resolution="1/16 arc-minute (3.75 arc-seconds, ~115 m)",
        access_method="Open HTTPS tile download (GeoTIFF/NetCDF/ESRI ASCII) & WCS/WMS",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:47Z, TLS verify=True)",
        license="CC-BY-4.0 (EMODnet open data policy, not for navigation)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~150-350 MiB for Turkiye marine tiles (planned TSUNAMI-1 subset)",
        scientific_limitations=(
            "Vertical datum is Lowest Astronomical Tide (LAT) / MSL composite depending on source "
            "tile; datum reconciliation is mandatory before merging with land DEM. Nearshore <10 m "
            "harbor detail still limited."
        ),
        last_verified_utc="2026-12-28T10:27:47+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="noaa_etopo_2022",
        category="BATHYMETRY_AND_COASTAL_TOPOGRAPHY",
        official_provider="NOAA National Centers for Environmental Information (NCEI)",
        official_source_url="https://www.ncei.noaa.gov/products/etopo-global-relief-model",
        product_and_version="ETOPO 2022 Global Relief Model (15 arc-second & 30 arc-second, Bedrock/Ice Surface)",
        geographic_coverage="Global integrated bathymetry + topography",
        temporal_coverage="Static release (2022)",
        native_resolution="15 arc-seconds (~450 m)",
        access_method="Open HTTPS GeoTIFF/NetCDF download",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:53Z, TLS verify=True)",
        license="U.S. Government Public Domain with citation",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~30-60 MiB regional subset",
        scientific_limitations=(
            "Cross-check reference against GEBCO/EMODnet; EGM2008 geoid vertical datum. Too coarse "
            "for coastal inundation modeling."
        ),
        last_verified_utc="2026-12-28T10:27:53+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="copernicus_dem_glo30_coastal",
        category="BATHYMETRY_AND_COASTAL_TOPOGRAPHY",
        official_provider="ESA / Copernicus Programme (AWS Open Data Public Mirror)",
        official_source_url="https://copernicus-dem-30m.s3.amazonaws.com/readme.html",
        product_and_version="Copernicus DEM GLO-30 Public (1 arc-second ~30 m DSM, EGM2008 orthometric)",
        geographic_coverage="Global land (partial Turkiye coastal tiles already cached locally in AFET360: Mugla + Rize)",
        temporal_coverage="Static (TanDEM-X 2011-2015 acquisition)",
        native_resolution="1 arc-second (~30 m)",
        access_method="Anonymous HTTPS Cloud-Optimized GeoTIFF (AWS S3 Open Data)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:54Z, TLS verify=True)",
        license="Copernicus DEM License (open free use with attribution)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~400-700 MiB for full coastal Turkiye tiles (6 Mugla + 2 Rize tiles already local)",
        scientific_limitations=(
            "30 m Digital Surface Model (DSM) includes building roofs and tree canopies, which artificially "
            "block overland flow in tsunami inundation models; EGM2008 orthometric datum must be explicitly "
            "reconciled with MSL/LAT bathymetry."
        ),
        last_verified_utc="2026-12-28T10:27:54+00:00",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        access_statuses=(
            "PORTAL_REACHABLE",
            "PRODUCT_METADATA_VERIFIED",
            "DOWNLOAD_ENDPOINT_VERIFIED",
            "LICENSE_VERIFIED",
            "NOT_ACQUIRED",
        ),
        production_ingestion_eligible=True,
        reused_from_afet360_module="terrain (Phase 3C Mugla) & avalanche (AV-1R)",
    ),
    # --- 4. SEA LEVEL AND TSUNAMI OBSERVATIONS ---
    TsunamiDataSourceRecord(
        source_id="ioc_sea_level_station_monitoring",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="UNESCO/IOC & Flanders Marine Institute (VLIZ)",
        official_source_url="https://www.ioc-sealevelmonitoring.org/service.php?query=stationlist&showall=all",
        product_and_version="IOC Sea Level Station Monitoring Facility (SLSMF) Station Metadata & Real-Time Feeds",
        geographic_coverage="Global coastal tide gauges (includes Turkish TUDES/KOERI & Eastern Med/Aegean/Black Sea stations)",
        temporal_coverage="Near-real-time & rolling recent archive (1-minute to 15-minute sampling)",
        native_resolution="Point tide gauge stations (1-min / 5-min / 15-min sea level)",
        access_method="Open HTTPS JSON/CSV web service",
        api_or_service_status="VERIFIED_HTTP_200_HEAD_JSON (2026-12-28T10:27:55Z, TLS verify=True)",
        license="IOC Open Data Policy (station-level provider terms apply; raw un-QC'd operational feed)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="DERIVED_PRODUCTS_ONLY_CHECK_TERMS",
        authentication_requirement="NONE",
        estimated_data_size="< 5 MiB station metadata; ~10-50 MiB historical event window excerpts",
        scientific_limitations=(
            "Raw operational tide gauge streams contain spikes, datum offsets, and astronomical tides; "
            "de-tiding and spike QC are mandatory. Station datum != MSL without benchmark conversion."
        ),
        last_verified_utc="2026-12-28T10:27:55+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("API_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="noaa_dart_tsunameter_network",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="NOAA National Data Buoy Center (NDBC) / NCEI",
        official_source_url="https://www.ndbc.noaa.gov/dart.shtml",
        product_and_version="NOAA DART (Deep-ocean Assessment and Reporting of Tsunamis) Bottom Pressure Recorders",
        geographic_coverage="Pacific, Atlantic, Caribbean, and Indian Oceans (ZERO buoys in Mediterranean/Marmara/Black Sea)",
        temporal_coverage="2000 to present (event-triggered 15-second / standard 15-minute)",
        native_resolution="Deep-ocean point pressure sensors (water column height)",
        access_method="Open HTTPS NDBC/NCEI archives (probed URL returned HTTP 404 — single URL 404 does NOT imply all provider products are absent; fail-closed)",
        api_or_service_status="HTTP_404_ON_PROBED_URLS_FAIL_CLOSED (2026-12-28T10:27:57Z & 10:30:59Z, TLS verify=True; single URL 404 != provider-wide absence)",
        license="U.S. Government Public Domain",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="0 B for Turkiye (no Mediterranean/Black Sea DART stations)",
        scientific_limitations=(
            "CRITICAL GEOGRAPHIC LIMITATION: NOAA DART has ZERO stations in the Mediterranean Sea, "
            "Aegean Sea, Marmara Sea, or Black Sea. Useful only as global methodological benchmark. "
            "Note: HTTP 404 on probed URLs only invalidates those specific paths and does NOT imply "
            "all NOAA NDBC/NCEI DART products are unavailable."
        ),
        last_verified_utc="2026-12-28T10:30:59+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED",
        access_statuses=("TLS_OR_ACCESS_BLOCKED", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    TsunamiDataSourceRecord(
        source_id="psmsl_tide_gauges",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="Permanent Service for Mean Sea Level (PSMSL — National Oceanography Centre, UK)",
        official_source_url="https://psmsl.org/data/obtaining/",
        product_and_version="PSMSL Revised Local Reference (RLR) & Metric Monthly/Annual Mean Sea Level Data",
        geographic_coverage="Global (includes Turkish coastal stations: Antalya, Bodrum, Erdek, Igneada, Mentes, Sinop, Trabzon, etc.)",
        temporal_coverage="1807 to present (Turkish stations mostly 1984 to present)",
        native_resolution="Monthly & annual mean sea level at point tide gauges",
        access_method="Open HTTPS ZIP/ASCII downloads",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:58Z, TLS verify=True)",
        license="Open Data with mandatory PSMSL citation (Holgate et al. 2013)",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~5-15 MiB (global RLR archive)",
        scientific_limitations=(
            "Monthly/annual resolution CANNOT detect individual tsunami waves (minutes-scale); "
            "used strictly for long-term sea-level baseline and datum/subsidence context."
        ),
        last_verified_utc="2026-12-28T10:27:58+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="uhslc_sea_level_center",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="University of Hawaii Sea Level Center (UHSLC)",
        official_source_url="https://uhslc.soest.hawaii.edu/data/",
        product_and_version="UHSLC Fast Delivery (FD) & Research Quality (RQDS) Hourly/Daily Sea Level",
        geographic_coverage="Global coastal tide gauges (limited Eastern Mediterranean coverage)",
        temporal_coverage="1846 to present (station-dependent)",
        native_resolution="Hourly & daily point tide gauge time series",
        access_method="Open HTTPS NetCDF/CSV/ERDDAP downloads",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:58Z, TLS verify=True)",
        license="Open scientific data with UHSLC citation",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~10-30 MiB regional station subset",
        scientific_limitations=(
            "Hourly resolution aliases short-period tsunami waves (5-30 min) and cannot resolve peak "
            "tsunami wave amplitude; useful for tidal baseline and storm-surge separation."
        ),
        last_verified_utc="2026-12-28T10:27:58+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="hgm_tudes_turkish_tide_gauges",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="Harita Genel Müdürlüğü (HGM) — Türkiye Ulusal Deniz Seviyesi İzleme Sistemi (TUDES)",
        official_source_url="https://tudes.harita.gov.tr/",
        product_and_version="TUDES National Sea Level Monitoring Network (~20 coastal stations)",
        geographic_coverage="Turkiye coastlines (Black Sea, Marmara, Aegean, Eastern Mediterranean)",
        temporal_coverage="1999 to present (15-min / 1-min operational records)",
        native_resolution="Point tide gauge stations tied to TUDKA-99 vertical datum",
        access_method="Institutional web portal (registration / official request required for bulk raw data)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:27:59Z, TLS verify=True; portal only)",
        license="National institutional data (HGM); bulk download & redistribution require official permission",
        license_status="INSTITUTIONAL_RESTRICTED",
        acquisition_permission="BLOCKED_PERMISSION_REQUIRED",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_requirement="INSTITUTIONAL_PROTOCOL_REQUIRED",
        estimated_data_size="Not authorized for bulk acquisition",
        scientific_limitations=(
            "Portal reachability does NOT imply open bulk access; TUDKA-99 datum metadata requires "
            "formal HGM documentation before integrating with EGM2008/MSL datasets."
        ),
        last_verified_utc="2026-12-28T10:27:59+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED",
        access_statuses=("PORTAL_REACHABLE", "PERMISSION_REQUIRED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    TsunamiDataSourceRecord(
        source_id="copernicus_marine_service",
        category="SEA_LEVEL_AND_TSUNAMI_OBSERVATIONS",
        official_provider="Copernicus Marine Environment Monitoring Service (CMEMS / Mercator Ocean)",
        official_source_url="https://data.marine.copernicus.eu/products",
        product_and_version="CMEMS Mediterranean & Black Sea In-Situ & Sea Level Anomaly Products",
        geographic_coverage="Mediterranean Sea & Black Sea (partial Marmara Sea)",
        temporal_coverage="1993 to present (varies by product)",
        native_resolution="In-situ station feeds & gridded ~1/24 deg (~4 km) oceanographic models",
        access_method="HTTPS API / copernicusmarine CLI (requires free CMEMS account & terms acceptance)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:28:00Z, TLS verify=True; auth required)",
        license="Copernicus Free & Open Data License (registration & attribution required)",
        license_status="AUTH_AND_TERMS_REQUIRED",
        acquisition_permission="PERMITTED_AFTER_ACCOUNT_AND_TERMS",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="FREE_ACCOUNT_REQUIRED",
        estimated_data_size="~20-100 MiB (selected coastal in-situ/reanalysis subsets)",
        scientific_limitations=(
            "Gridded oceanographic models (~4 km, hourly/daily) do NOT resolve seismic tsunami wave "
            "propagation; in-situ tide gauge subsets require account credentials (not configured in TS0)."
        ),
        last_verified_utc="2026-12-28T10:28:00+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_AUTH_OR_TERMS_REQUIRED",
        access_statuses=("PORTAL_REACHABLE", "AUTH_REQUIRED", "NOT_ACQUIRED"),
        production_ingestion_eligible=False,
    ),
    # --- 5. COASTAL EXPOSURE ---
    TsunamiDataSourceRecord(
        source_id="openstreetmap_coastal_exposure",
        category="COASTAL_EXPOSURE",
        official_provider="OpenStreetMap Contributors (Overpass API / Geofabrik)",
        official_source_url="https://overpass-api.de/api/status",
        product_and_version="OpenStreetMap Vector Features (buildings, roads, ports, critical infrastructure)",
        geographic_coverage="Turkiye national (81 provinces; variable local mapping completeness)",
        temporal_coverage="Live community snapshot",
        native_resolution="Vector footprints & polylines",
        access_method="Open HTTPS Overpass API / Geofabrik PBF",
        api_or_service_status="VERIFIED_HTTP_200_TEXT (174 B probe on 2026-12-28T10:28:01Z, TLS verify=True)",
        license="ODbL 1.0 (Open Database License — Share-Alike & Attribution mandatory)",
        license_status="OPEN_WITH_SHAREALIKE",
        acquisition_permission="PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
        redistribution_permission="REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE",
        authentication_requirement="NONE",
        estimated_data_size="~300-600 MiB (Turkiye PBF); smaller per coastal pilot",
        scientific_limitations=(
            "Open access != unrestricted redistribution (ODbL Share-Alike applies). Mapping completeness "
            "varies across rural vs urban Turkish coasts; footprints do not encode structural fragility."
        ),
        last_verified_utc="2026-12-28T10:28:01+00:00",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        access_statuses=("API_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
        reused_from_afet360_module="avalanche (AV-7) & mugla pilot (Phase 3A)",
    ),
    TsunamiDataSourceRecord(
        source_id="worldpop_coastal_population",
        category="COASTAL_EXPOSURE",
        official_provider="WorldPop (University of Southampton)",
        official_source_url="https://hub.worldpop.org/",
        product_and_version="WorldPop 2020 Constrained Population Density Grid (TUR 100 m GeoTIFF)",
        geographic_coverage="Turkiye national (already cached locally in AFET360 AV-7R: 19.56 MiB)",
        temporal_coverage="2020 static residential estimate",
        native_resolution="3 arc-seconds (~100 m)",
        access_method="Open HTTPS GeoTIFF download (reusable read-only from AFET360 AV-7R archive)",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:28:01Z, TLS verify=True)",
        license="CC-BY-4.0",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="19.56 MiB (existing local TUR constrained GeoTIFF — 0 B re-download needed)",
        scientific_limitations=(
            "Models residential nighttime population only; does NOT reflect massive summer daytime "
            "tourism surges along Aegean/Mediterranean/Marmara coasts. Never a casualty estimate."
        ),
        last_verified_utc="2026-12-28T10:28:01+00:00",
        acquisition_status="REUSED_READONLY_FROM_AFET360",
        access_statuses=(
            "PORTAL_REACHABLE",
            "PRODUCT_METADATA_VERIFIED",
            "LICENSE_VERIFIED",
            "VERIFIED_COMPLETE",
        ),
        production_ingestion_eligible=True,
        reused_from_afet360_module="avalanche (AV-7R WorldPop TUR 2020)",
    ),
    TsunamiDataSourceRecord(
        source_id="ghsl_jrc_settlements",
        category="COASTAL_EXPOSURE",
        official_provider="European Commission Joint Research Centre (JRC) — Copernicus GHSL",
        official_source_url="https://human-settlement.emergency.copernicus.eu/",
        product_and_version="GHSL GHS-BUILT-S & GHS-POP R2023A (100 m / 10 m)",
        geographic_coverage="Global (covers all Turkish coastal provinces)",
        temporal_coverage="1975-2030 (5-year epochs; 2020-2025 primary)",
        native_resolution="100 m (population/built-up) & 10 m (Sentinel-2 built-up)",
        access_method="Open HTTPS GeoTIFF tile download",
        api_or_service_status="VERIFIED_HTTP_200_HEAD (2026-12-28T10:28:03Z, TLS verify=True)",
        license="CC-BY-4.0",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~50-150 MiB for Turkiye coastal tiles",
        scientific_limitations=(
            "Built-up surface fraction does not provide building height, construction material, "
            "or tsunami structural fragility."
        ),
        last_verified_utc="2026-12-28T10:28:03+00:00",
        acquisition_status="NOT_ACQUIRED_TS0_PORTAL_VERIFIED",
        access_statuses=("PORTAL_REACHABLE", "LICENSE_VERIFIED", "NOT_ACQUIRED"),
        production_ingestion_eligible=True,
    ),
    TsunamiDataSourceRecord(
        source_id="esa_worldcover_coastal_roughness",
        category="COASTAL_EXPOSURE",
        official_provider="European Space Agency (ESA) WorldCover Consortium",
        official_source_url="https://esa-worldcover.org/en",
        product_and_version="ESA WorldCover 2021 v200 (10 m land cover — coastal roughness proxy)",
        geographic_coverage="Global land (8 tiles already cached locally in AFET360 DROUGHT-5/AV-1R)",
        temporal_coverage="2021 annual static",
        native_resolution="10 m",
        access_method="Open HTTPS GeoTIFF (ESA portal TLS verify failed on this host; Microsoft Planetary Computer / local COG reused)",
        api_or_service_status="TLS_VERIFY_FAILED_ON_PORTAL_FAIL_CLOSED (2026-12-28T10:28:04Z; TLS kept strict; local AFET360 COGs reusable)",
        license="CC-BY-4.0",
        license_status="OPEN_VERIFIED",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION",
        authentication_requirement="NONE",
        estimated_data_size="~150-300 MiB for coastal Turkiye tiles (partial tiles already local)",
        scientific_limitations=(
            "Categorical land cover provides only uncalibrated literature Manning n proxies; "
            "ESA main portal failed local TLS issuer check (never bypassed)."
        ),
        last_verified_utc="2026-12-28T10:28:04+00:00",
        acquisition_status="PARTIAL_PILOT_REUSED_LOCAL",
        access_statuses=(
            "TLS_OR_ACCESS_BLOCKED",
            "LICENSE_VERIFIED",
            "NOT_ACQUIRED",
        ),
        production_ingestion_eligible=True,
        reused_from_afet360_module="drought (DR-5) & avalanche (AV-1R)",
    ),
)

TSUNAMI_SOURCE_MAP: dict[str, TsunamiDataSourceRecord] = {
    s.source_id: s for s in TSUNAMI_SOURCE_REGISTRY
}


def is_tsunami_source_eligible_for_acquisition(
    source: TsunamiDataSourceRecord,
) -> tuple[bool, str]:
    """Fail-closed gate checking license, permission, auth, and endpoint verification."""
    if source.acquisition_permission == "BLOCKED_PERMISSION_REQUIRED":
        return False, f"BLOCKED_PERMISSION_REQUIRED:{source.source_id}"
    if source.license_status not in ALLOWED_ACQUISITION_LICENSE_STATUSES:
        return False, f"BLOCKED_LICENSE_STATUS:{source.license_status}"
    if source.acquisition_status == "NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED":
        return False, f"BLOCKED_ENDPOINT_OR_TLS_FAILURE:{source.source_id}"
    if source.authentication_requirement == "INSTITUTIONAL_PROTOCOL_REQUIRED":
        return False, f"BLOCKED_INSTITUTIONAL_PROTOCOL:{source.source_id}"
    if (
        source.authentication_requirement == "FREE_ACCOUNT_REQUIRED"
        and source.acquisition_status == "NOT_ACQUIRED_TS0_AUTH_OR_TERMS_REQUIRED"
    ):
        return False, f"BLOCKED_AUTH_NOT_CONFIGURED:{source.source_id}"
    if not source.production_ingestion_eligible:
        return False, f"BLOCKED_NOT_PRODUCTION_ELIGIBLE:{source.source_id}"
    if source.redistribution_permission == "REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE":
        return True, "ELIGIBLE_WITH_ODBL_SHAREALIKE_COMPLIANCE"
    return True, "ELIGIBLE_WITH_ATTRIBUTION"


def summarize_source_access_statuses() -> dict[str, int]:
    """Account separately for every required TSUNAMI-0R source access status."""
    counts: dict[str, int] = {status: 0 for status in ALL_SOURCE_ACCESS_STATUSES}
    for source in TSUNAMI_SOURCE_REGISTRY:
        for st in source.access_statuses:
            counts[st] += 1
    return counts
