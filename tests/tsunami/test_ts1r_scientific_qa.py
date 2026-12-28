"""TSUNAMI-1R: Scientific Geography, Windowed Raster Coverage, Multi-UTM Metric Buffers &
Real Peak OS RSS Accounting QA Tests.
"""

from __future__ import annotations

from shapely.geometry import LineString, MultiPolygon, Polygon  # type: ignore[import-untyped]

from afet360_api.tsunami.acquisition import (
    get_peak_os_rss_info,
    get_peak_os_rss_mib,
)
from afet360_api.tsunami.coastal_geography import (
    build_coastal_research_buffers,
    build_split_coastal_buffers,
    compute_hardened_coverage_record,
    evaluate_coastline_tolerance_sensitivity,
    metric_buffer_wgs84_by_utm_zones,
)


def test_ts1r_peak_os_rss_never_zero_and_structured() -> None:
    info = get_peak_os_rss_info()
    assert info["measurement_status"] in ("MEASURED_OS_RSS", "NOT_MEASURED")
    rss = get_peak_os_rss_mib()
    if info["measurement_status"] == "MEASURED_OS_RSS":
        assert rss is not None and rss > 5.0
        assert info["peak_os_rss_mib"] == rss
    else:
        assert rss is None


def test_ts1r_metric_multi_utm_split_buffers() -> None:
    # Span across UTM 35 (28E) and UTM 36 (32E)
    coast = LineString([(28.5, 41.2), (32.5, 41.2)])
    land = Polygon([(28.0, 40.5), (33.0, 40.5), (33.0, 41.2), (28.0, 41.2)])

    buf_geom = metric_buffer_wgs84_by_utm_zones(coast, 5.0)
    assert not buf_geom.is_empty

    split = build_split_coastal_buffers(
        coast, land_polygon_geom=land, distances_km=(1.0, 5.0, 10.0)
    )
    assert len(split) == 3
    for item in split:
        assert (
            item["buffer_method"]
            == "MULTI_UTM_ZONE_METRIC_BUFFER_EPSG_32635_32638_WGS84_GEOD_AREA"
        )
        assert item["is_tsunami_inundation_boundary"] is False
        assert item["is_official_evacuation_zone"] is False
        assert item["land_side_geodesic_area_km2"] > 0.0
        assert item["sea_side_geodesic_area_km2"] > 0.0
        assert item["exact_geodesic_total_area_km2"] >= (
            item["land_side_geodesic_area_km2"] + item["sea_side_geodesic_area_km2"] - 1.0
        )

    # JSON-serializable summary helper
    summary = build_coastal_research_buffers(
        coast, (1.0, 5.0, 10.0), land_polygon_geom=land
    )
    assert all("total_geometry" not in s for s in summary)


def test_ts1r_hardened_coverage_separates_envelope_marine_land_and_denominators() -> None:
    # 1. Interior province: marine bathymetry denominator = 0 -> fraction is None (NOT_APPLICABLE)
    interior = compute_hardened_coverage_record(
        unit_id="TR-06",
        unit_type="PROVINCE",
        domain_area_km2=25632.0,
        land_area_km2=25632.0,
        marine_denominator_area_km2=0.0,
        marine_denominator_definition="not_applicable_interior_province_no_marine_coastline",
        total_coastline_km=0.0,
        verified_coastline_km=0.0,
        gebco_envelope_area_km2=25632.0,
        emodnet_envelope_area_km2=0.0,
        dem_envelope_area_km2=0.0,
        gebco_valid_pixel_area_km2=25632.0,
        gebco_valid_marine_pixel_area_km2=0.0,
        emodnet_valid_pixel_area_km2=0.0,
        emodnet_valid_marine_pixel_area_km2=0.0,
        dem_valid_land_pixel_area_km2=0.0,
        common_valid_marine_support_area_km2=0.0,
    )
    cc = interior["coverage_classes"]
    assert cc["raster_envelope_coverage"]["classification"] == "ENVELOPE_ONLY_NOT_VALID_DATA_COVERAGE"
    assert cc["valid_marine_pixel_coverage"]["gebco_marine_below_zero_m"]["fraction"] is None
    assert (
        cc["valid_marine_pixel_coverage"]["gebco_marine_below_zero_m"]["status"]
        == "NOT_APPLICABLE_INTERIOR_PROVINCE"
    )
    assert cc["common_valid_support"]["fraction"] is None
    assert "calculation_method" in cc["valid_land_pixel_coverage"]["copernicus_dem_land_dsm"]

    # 2. Narrow strait marine system: envelope overestimate flagged, proper marine denominator used
    strait = compute_hardened_coverage_record(
        unit_id="istanbul_strait_bosphorus",
        unit_type="MARINE_SYSTEM",
        domain_area_km2=535.0,
        land_area_km2=0.0,
        marine_denominator_area_km2=65.0,
        marine_denominator_definition="actual_valid_marine_water_area_gebco_lt_0m_inside_envelope_km2",
        total_coastline_km=95.0,
        verified_coastline_km=95.0,
        gebco_envelope_area_km2=535.0,
        emodnet_envelope_area_km2=535.0,
        dem_envelope_area_km2=0.0,
        gebco_valid_pixel_area_km2=535.0,
        gebco_valid_marine_pixel_area_km2=65.0,
        emodnet_valid_pixel_area_km2=62.0,
        emodnet_valid_marine_pixel_area_km2=60.0,
        dem_valid_land_pixel_area_km2=0.0,
        common_valid_marine_support_area_km2=58.0,
    )
    assert strait["is_narrow_strait_envelope_overestimate"] is True
    assert strait["provisional_envelope_separated_from_actual_marine_area"] is True
    assert strait["coverage_classes"]["valid_marine_pixel_coverage"]["emodnet_marine_below_zero_m"]["denominator"] == 65.0
    assert strait["coverage_classes"]["valid_land_pixel_coverage"]["copernicus_dem_land_dsm"]["status"] == "NOT_APPLICABLE_MARINE_SYSTEM"


def test_ts1r_coastline_tolerance_sensitivity() -> None:
    prov = {
        "province_code": "TR-34",
        "province_name": "Istanbul",
        "geometry": MultiPolygon(
            [Polygon([(28.5, 41.0), (29.5, 41.0), (29.5, 41.2), (28.5, 41.2)])]
        ),
    }
    coast = LineString([(28.5, 41.2), (29.5, 41.2)])
    rows = evaluate_coastline_tolerance_sensitivity(
        [prov], coast, None, tolerances_deg=(0.01, 0.03)
    )
    assert len(rows) == 2
    assert rows[0]["coastline_tolerance_deg"] == 0.01
    assert rows[1]["coastline_tolerance_deg"] == 0.03
    assert all(r["verified_coastal_province_count"] == 1 for r in rows)
