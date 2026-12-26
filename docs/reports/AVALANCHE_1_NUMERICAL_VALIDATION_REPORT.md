# AFET360 — AVALANCHE-1 Analitik Sayısal Doğrulama Raporu (`AVALANCHE_1_NUMERICAL_VALIDATION_REPORT`)

**Sentetik Fikstür Ayrımı:** `is_synthetic_test_fixture_only = True` (gerçek coğrafi sonuçlara kesinlikle dahil edilmemiştir).  
**Tüm Analitik Testler:** **`8/8 PASS`**  
**Harici `gdaldem` CLI Karşılaştırması:** `NOT_RUN_GDALDEM_CLI_NOT_INSTALLED` (ortamda `gdaldem` ikilisi kurulu olmadığı için dürüstçe `NOT_RUN` raporlanmıştır; sonuç uydurulmamıştır).

| Analitik Test | Sonuç | Sayısal Kanıt |
| --- | --- | --- |
| `flat_surface` | `True` | `{"max_slope_abs_err_deg": 0.0, "aspect_all_nan": true, "max_tri_m": 0.0, "max_relief_m": 0.0}` |
| `constant_tilted_plane_35deg` | `True` | `{"expected_slope_deg": 35.0, "max_slope_abs_err_deg": 0.0, "expected_aspect_deg": 270.0, "max_aspect_abs_err_deg": 0.0}` |
| `directional_slopes_8_compass` | `True` | `{"max_angular_err_by_dir_deg": {"N": 0.0, "NE": 0.0, "E": 0.0, "SE": 0.0, "S": 0.0, "SW": 0.0, "W": 0.0, "NW": 0.0}}` |
| `concave_bowl` | `True` | `{"sample_profile_curvature_m_inv": -0.0001998057559831068, "is_negative_concave": true}` |
| `convex_dome` | `True` | `{"sample_profile_curvature_m_inv": 0.0001998057559831068, "is_positive_convex": true}` |
| `nodata_gap_propagation` | `True` | `{"center_elevation_is_nan": true, "affected_3x3_slope_nan_count": 9}` |
| `tile_boundary_edge_mask` | `True` | `{"edge_mask_code": 2, "edge_slope_all_nan": true}` |
| `crs_geographic_vs_metric_parity` | `True` | `{"latitude_deg": 38.5, "mean_dx_m": 24.231, "mean_dy_m": 30.835, "max_slope_abs_err_deg": 0.0}` |
