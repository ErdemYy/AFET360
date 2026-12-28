"""Common National Geography & Multi-Resolution Spatial Support Registry (INTEGRATION-01).

Preserves each hazard module's native spatial resolution and vertical/horizontal CRS
without forcing lossy re-gridding to a single resolution. Rasters stay on disk as
validated COG/GeoTIFF/NetCDF files referenced by metadata — never stored in BYTEA.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class SpatialSupportProfile:
    module: str
    geographic_scope: str
    valid_data_scope: str
    horizontal_crs: str
    vertical_datum: str
    native_resolution: str
    research_grid: str
    crosswalk_method: str
    raster_storage_policy: str
    scope_caveat: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


NATIONAL_PROVINCE_COUNT = 81
CANONICAL_HORIZONTAL_CRS = "EPSG:4326"
TURKEY_WGS84_BBOX = (25.5, 35.8, 45.0, 42.2)

SPATIAL_SUPPORT_PROFILES: tuple[SpatialSupportProfile, ...] = (
    SpatialSupportProfile(
        module="earthquake",
        geographic_scope="Türkiye National (81 provinces) + surrounding seismic source zone",
        valid_data_scope="Catalog events (AFAD/USGS/EMSC/ISC), active faults, ESHM20 European seismic hazard grid",
        horizontal_crs="EPSG:4326",
        vertical_datum="Hypocentral depth km below local surface/datum (source-reported)",
        native_resolution="Point events + fault polylines + ESHM20 native 0.10 deg hazard grid",
        research_grid="Native ESHM20 grid & regional seismicity cells (not forced to 10 km)",
        crosswalk_method="Spatial containment / distance-to-fault in metric projection",
        raster_storage_policy="Filesystem GeoTIFF/COG metadata only (0 BYTEA)",
        scope_caveat="Frozen PR #7 backend; ESHM20 is probabilistic regional hazard, not site-specific microzonation.",
    ),
    SpatialSupportProfile(
        module="flood",
        geographic_scope="Türkiye National (81 provinces, 25 national river basins, HydroBASINS L6/L8)",
        valid_data_scope="National basin polygons + pilot DEM/HAND/TWI hydrological derivatives + historical event catalog",
        horizontal_crs="EPSG:4326 (catalog/API) + local UTM metric for terrain/HAND",
        vertical_datum="EGM2008 / Copernicus DEM GLO-30 orthometric height",
        native_resolution="Copernicus DEM 30 m native terrain; HydroBASINS L6/L8 & HydroRIVERS vectors",
        research_grid="Native basin & 30 m terrain resolution preserved",
        crosswalk_method="Conservative area-weighted province-to-basin intersection crosswalk",
        raster_storage_policy="Filesystem GeoTIFF/COG metadata only (0 BYTEA)",
        scope_caveat="GloFAS/DSİ discharge calibration incomplete; urban 2D hydrodynamic depth not modeled.",
    ),
    SpatialSupportProfile(
        module="landslide",
        geographic_scope="Türkiye National (81 provinces) + Eastern Black Sea (Rize/Artvin/Trabzon) high-res pilot",
        valid_data_scope="National province metadata + Eastern Black Sea Copernicus DEM 30 m terrain & slope units",
        horizontal_crs="EPSG:4326 (catalog/API) + EPSG:32637 / local UTM for slope derivatives",
        vertical_datum="EGM2008 (Copernicus DEM GLO-30)",
        native_resolution="Copernicus DEM 30 m native slope/aspect/curvature/TWI",
        research_grid="Native 30 m terrain & slope units preserved",
        crosswalk_method="Province-to-tile & slope-unit spatial intersection",
        raster_storage_policy="Filesystem GeoTIFF/COG metadata only (0 BYTEA)",
        scope_caveat="MTA 1:25,000 national landslide inventory is PURCHASE_REQUIRED (not ingested).",
    ),
    SpatialSupportProfile(
        module="meteorology",
        geographic_scope="Türkiye National (81 provinces)",
        valid_data_scope="GHCN-Daily stations + ERA5 0.25 deg native grid + 10 km research grid + NWP/ensemble pilot",
        horizontal_crs="EPSG:4326",
        vertical_datum="Station elevation m ASL / ERA5 surface geopotential",
        native_resolution="Station points + ERA5 0.25 deg native grid (kept distinct from 10 km grid)",
        research_grid="10 km national research grid (strictly separated from native 0.25 deg ERA5 grid)",
        crosswalk_method="Conservative area-weighted crosswalk + nearest-native provenance tracking",
        raster_storage_policy="Filesystem NetCDF/JSON metadata only (0 BYTEA)",
        scope_caveat="MGM MEVBİS operational station network is PURCHASE_REQUIRED; NWP pilot is as_of_eligible=false.",
    ),
    SpatialSupportProfile(
        module="drought",
        geographic_scope="Türkiye National (81 provinces + 25 research basins)",
        valid_data_scope="ERA5-Land 0.10 deg national grid (1989-2025) + MODIS/VIIRS satellite vegetation pilot",
        horizontal_crs="EPSG:4326",
        vertical_datum="ERA5-Land surface reference",
        native_resolution="0.10 deg (~9 km) ERA5-Land native grid preserved (NOT coerced to 10 km or 0.25 deg)",
        research_grid="0.10 deg national drought grid + conservative province/basin area-weighted summaries",
        crosswalk_method="Conservative area-weighted cell-to-province & cell-to-basin crosswalk tables",
        raster_storage_policy="Filesystem NetCDF/GeoTIFF metadata only (0 BYTEA)",
        scope_caveat="Active revisions strictly SPI V2, SPEI V2, SSMI V2, SRI V3, Compound V2; superseded V1 excluded.",
    ),
    SpatialSupportProfile(
        module="avalanche",
        geographic_scope="Türkiye National DEM terrain inventory + Eastern Anatolia mountain pilot AOI",
        valid_data_scope="Pilot AOI (Van/Bitlis/Hakkari/Erzurum/Rize mountain tiles) — NOT full national runout coverage",
        horizontal_crs="EPSG:4326 (API) + local UTM metric for 30 m terrain & runout",
        vertical_datum="EGM2008 (Copernicus DEM GLO-30)",
        native_resolution="Copernicus DEM 30 m + ESA WorldCover 10 m + ERA5-Land 0.10 deg snow forcing",
        research_grid="Pilot AOI 30 m terrain tiles (NEVER presented as national avalanche coverage)",
        crosswalk_method="Province-to-DEM-tile crosswalk with explicit unassessed_area_km2 tracking",
        raster_storage_policy="Filesystem GeoTIFF/COG metadata only (0 BYTEA)",
        scope_caveat="Pilot AOI scope is explicitly disclosed; national snowpack stratigraphy & runout calibration absent.",
    ),
    SpatialSupportProfile(
        module="tsunami",
        geographic_scope="Türkiye National 28 coastal provinces across 4 seas (Black, Marmara, Aegean, Mediterranean)",
        valid_data_scope="GEBCO 2024 (~450 m) + EMODnet bathymetry + Copernicus DEM 30 m + 2D LSWE pilot basins",
        horizontal_crs="EPSG:4326 (catalog/API) + metric coastal projection for propagation pilots",
        vertical_datum="Explicit vertical datum separation (MSL / LAT / EGM2008 / WGS84 ellipsoid tracked per dataset)",
        native_resolution="GEBCO 15 arc-sec, EMODnet ~115 m, Copernicus DEM 30 m (kept distinct)",
        research_grid="Coastal segments & pilot propagation meshes (no global re-gridding)",
        crosswalk_method="Coastal province-to-segment & tide-gauge proximity crosswalk",
        raster_storage_policy="Filesystem GeoTIFF/NetCDF metadata only (0 BYTEA)",
        scope_caveat="No high-resolution nearshore LiDAR/multibeam bathymetry; coastal inundation is screening-only.",
    ),
)


def get_national_geography_registry() -> dict[str, object]:
    return {
        "national_province_count": NATIONAL_PROVINCE_COUNT,
        "canonical_horizontal_crs": CANONICAL_HORIZONTAL_CRS,
        "turkey_wgs84_bbox": list(TURKEY_WGS84_BBOX),
        "forced_single_resolution_prohibited": True,
        "raster_bytea_storage_prohibited": True,
        "profiles": [p.to_dict() for p in SPATIAL_SUPPORT_PROFILES],
    }
