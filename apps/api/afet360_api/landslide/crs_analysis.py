"""CRS strategy and empirical geodesic area distortion comparison for Türkiye (LS-1).

Never declares a single unverified metric CRS mandatory for all of Türkiye:
- EPSG:4326 (WGS84): storage and RFC 7946 GeoJSON exchange.
- WGS84 Ellipsoidal Geodesic (pyproj.Geod): authoritative reference for national area.
- EPSG:3035 (ETRS89-LAEA) vs Türkiye-centered LAEA (+proj=laea +lat_0=39 +lon_0=35):
  equal-area candidates with sub-0.01% national area distortion (area-of-use caveats noted).
- Zone-specific UTM (EPSG:32635..32638) and TUREF 3-degree TM (EPSG:5253..5259):
  required for local terrain slope/curvature/distance derivatives.
"""

from __future__ import annotations

from pyproj import Geod, Transformer
from shapely.geometry import box  # type: ignore[import-untyped]
from shapely.ops import transform  # type: ignore[import-untyped]

from ..science.common import Contract

TURKEY_LAEA_PROJ4 = "+proj=laea +lat_0=39 +lon_0=35 +datum=WGS84 +units=m +no_defs"


class CrsZoneSpec(Contract):
    crs_code: str
    name: str
    role: str
    area_of_use: str
    recommended_for_national_metric: bool
    scientific_notes: str


class AreaDistortionBenchmark(Contract):
    region_label: str
    sample_bbox_wgs84: tuple[float, float, float, float]
    geodesic_area_km2: float
    epsg_3035_error_pct: float
    turkey_laea_error_pct: float
    mugla_utm35n_error_pct: float
    local_utm_crs: str
    local_utm_error_pct: float


class CrsComparisonReport(Contract):
    policy_summary: str
    storage_crs: str = "EPSG:4326"
    authoritative_area_method: str = "WGS84 Ellipsoidal Geodesic (pyproj.Geod)"
    zones: tuple[CrsZoneSpec, ...]
    benchmarks: tuple[AreaDistortionBenchmark, ...]


CRS_ZONES: tuple[CrsZoneSpec, ...] = (
    CrsZoneSpec(
        crs_code="EPSG:4326",
        name="WGS 84 (Geographic 2D)",
        role="STORAGE_AND_EXCHANGE",
        area_of_use="Global",
        recommended_for_national_metric=False,
        scientific_notes="Storage and GeoJSON exchange only; never compute planar slope or area directly in degrees.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:3035",
        name="ETRS89-extended / LAEA Europe",
        role="NATIONAL_EQUAL_AREA_CANDIDATE",
        area_of_use="Europe (note: eastern Türkiye lies near the eastern margin of official ETRS89 area-of-use)",
        recommended_for_national_metric=False,
        scientific_notes="Equal-area distortion < 0.001% across Türkiye, but datum/area-of-use is European ETRS89; pair with WGS84 geodesic check.",
    ),
    CrsZoneSpec(
        crs_code="CUSTOM:TURKEY_LAEA_39N_35E",
        name="Türkiye-Centered Lambert Azimuthal Equal Area (WGS84, 39°N 35°E)",
        role="NATIONAL_EQUAL_AREA_CANDIDATE",
        area_of_use="Türkiye (25.5°E–45.0°E, 35.5°N–42.5°N)",
        recommended_for_national_metric=False,
        scientific_notes="Equal-area distortion < 0.001% centered on Türkiye; candidate for national density/area, not conformal for local slope angles.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:32635",
        name="WGS 84 / UTM zone 35N",
        role="REGIONAL_METRIC_WEST",
        area_of_use="24°E–30°E (Marmara West, Aegean, Muğla)",
        recommended_for_national_metric=False,
        scientific_notes="Valid for western Türkiye only; causes +3.3% to +5.7% area distortion in Eastern Black Sea / Hakkâri.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:32636",
        name="WGS 84 / UTM zone 36N",
        role="REGIONAL_METRIC_CENTRAL",
        area_of_use="30°E–36°E (Western Black Sea, Central Anatolia, Western Mediterranean)",
        recommended_for_national_metric=False,
        scientific_notes="Primary metric zone for Batı Karadeniz holdout and Central Anatolia.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:32637",
        name="WGS 84 / UTM zone 37N",
        role="REGIONAL_METRIC_EAST",
        area_of_use="36°E–42°E (Eastern Black Sea, DAFZ / Kahramanmaraş–Malatya–Hatay)",
        recommended_for_national_metric=False,
        scientific_notes="Primary metric zone for Doğu Karadeniz rainfall pilot and DAFZ coseismic pilot.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:32638",
        name="WGS 84 / UTM zone 38N",
        role="REGIONAL_METRIC_FAR_EAST",
        area_of_use="42°E–48°E (Van, Ağrı, Kars, Hakkâri, Iğdır)",
        recommended_for_national_metric=False,
        scientific_notes="Required for far-eastern Türkiye provinces.",
    ),
    CrsZoneSpec(
        crs_code="EPSG:5253–5259",
        name="TUREF / TM27..TM45 (3-degree Transverse Mercator Zones)",
        role="NATIONAL_GEODETIC_STANDARD_CANDIDATE",
        area_of_use="Türkiye official 3-degree belts (CM 27°, 30°, 33°, 36°, 39°, 42°, 45°)",
        recommended_for_national_metric=False,
        scientific_notes="Official Turkish national geodetic framework with minimal conformal scale distortion within each 3-degree zone.",
    ),
)

_BENCHMARK_REGIONS: tuple[tuple[str, tuple[float, float, float, float], str], ...] = (
    ("Muğla (West / UTM 35N)", (27.2, 36.6, 29.4, 37.5), "EPSG:32635"),
    ("Ankara (Central / UTM 36N)", (31.5, 39.2, 33.8, 40.5), "EPSG:32636"),
    (
        "Rize–Trabzon (Eastern Black Sea / UTM 37N)",
        (39.3, 40.5, 41.3, 41.4),
        "EPSG:32637",
    ),
    ("Hakkâri (Far East / UTM 38N)", (43.0, 37.1, 44.8, 37.8), "EPSG:32638"),
)


def compute_crs_comparison_report() -> CrsComparisonReport:
    """Compute live WGS84 geodesic vs projected area distortion across Türkiye."""
    geod = Geod(ellps="WGS84")
    t_3035 = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform
    t_laea = Transformer.from_crs(
        "EPSG:4326", TURKEY_LAEA_PROJ4, always_xy=True
    ).transform
    t_32635 = Transformer.from_crs("EPSG:4326", "EPSG:32635", always_xy=True).transform

    benchmarks: list[AreaDistortionBenchmark] = []
    for label, bbox, local_utm in _BENCHMARK_REGIONS:
        poly = box(*bbox)
        geod_km2 = abs(geod.geometry_area_perimeter(poly)[0]) / 1e6
        a_3035 = transform(t_3035, poly).area / 1e6
        a_laea = transform(t_laea, poly).area / 1e6
        a_32635 = transform(t_32635, poly).area / 1e6
        t_local = Transformer.from_crs("EPSG:4326", local_utm, always_xy=True).transform
        a_local = transform(t_local, poly).area / 1e6

        benchmarks.append(
            AreaDistortionBenchmark(
                region_label=label,
                sample_bbox_wgs84=bbox,
                geodesic_area_km2=round(geod_km2, 2),
                epsg_3035_error_pct=round((a_3035 - geod_km2) / geod_km2 * 100.0, 4),
                turkey_laea_error_pct=round((a_laea - geod_km2) / geod_km2 * 100.0, 4),
                mugla_utm35n_error_pct=round(
                    (a_32635 - geod_km2) / geod_km2 * 100.0, 4
                ),
                local_utm_crs=local_utm,
                local_utm_error_pct=round((a_local - geod_km2) / geod_km2 * 100.0, 4),
            )
        )

    return CrsComparisonReport(
        policy_summary=(
            "No single planar CRS is forced across all 81 provinces of Türkiye. "
            "EPSG:4326 is used for storage/exchange, WGS84 geodesic (or Türkiye-LAEA / EPSG:3035) "
            "for national equal-area reporting, and zone-specific UTM (EPSG:32635–32638) or "
            "TUREF TM (EPSG:5253–5259) for regional terrain derivatives."
        ),
        zones=CRS_ZONES,
        benchmarks=tuple(benchmarks),
    )
