# AFET360 — AVALANCHE-1R Sayısal ve Pafta Sınırı Doğrulama Raporu (`AVALANCHE_1R_NUMERICAL_VALIDATION_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-1R` · **Yöntem:** `av1r.terrain_engine.horn1981_zt1987_riley1999.v2`

---

## 1. Genişletilmiş Sentetik Analitik Doğrulama (`12/12 PASS`, Fixture-Only)

Tüm testler `is_synthetic_test_fixture_only = true` etiketiyle gerçek araziden ayrı yürütülmüştür:

| # | Test Adı | Doğrulanan Fiziksel / Matematiksel Kural | Sonuç |
| --- | --- | --- | --- |
| 1 | `flat_surface` | Eğim `0°`, bakı **`NaN`**, profil ve plan eğrilikleri **`NaN`** (düz yüzeyde tanımsız), TRI `0 m`, relief `0 m` | `PASS` |
| 2 | `constant_tilted_plane_35deg` | `35,0°` sabit eğim, `270,0°` batı bakısı, `0 m⁻¹` eğrilik | `PASS` |
| 3 | `directional_slopes_8_compass` | 8 ana/ara yön (N, NE, E, SE, S, SW, W, NW) bakı hatası `< 1e-4°` | `PASS` |
| 4 | `concave_bowl` | Z&T (1987) analitik profil eğriliği `-2a/(1+p²)^1.5` ve plan eğriliği `2a/sqrt(p²)` (`< 1e-6 m⁻¹`) | `PASS` |
| 5 | `convex_dome` | Z&T (1987) analitik profil eğriliği `+2a/(1+p²)^1.5` ve plan eğriliği `-2a/sqrt(p²)` (`< 1e-6 m⁻¹`) | `PASS` |
| 6 | `nodata_gap_propagation` | Nodata asla `0 m` olmaz; `3×3` komşulukta `9` piksel `NaN` olur | `PASS` |
| 7 | `tile_boundary_edge_mask` | Kenar pikselleri `validity_mask = 2` ve `NaN` türetim | `PASS` |
| 8 | `crs_geographic_vs_metric_parity` | `38,5°N` WGS84 geodezik `dx(lat), dy(lat)` ile `35°` eğim tutarlılığı `< 1e-3°` | `PASS` |
| 9 | `hyperbolic_saddle_units_and_signs` | Eyer yüzeyi (`a(x²-y²)`) zıt işaretli profil eğriliği ve `m⁻¹` birim tutarlılığı | `PASS` |
| 10 | `independent_scalar_reference_parity` | Vektörel motor vs bağımsız skaler Horn/Z&T/Riley referansı (`< 1e-4`) | `PASS` |
| 11 | `empty_sample_null_guard` | Tam nodata blokta `valid_interior_count = 0` ve ortalama **`None` (NULL)** (asla `0.0` değil) | `PASS` |
| 12 | `identical_mask_numerator_denominator_check` | Nodata delikli eğik düzlemde pay ve payda aynı `v_int` maskesiyle tam `35,0°` | `PASS` |

- **Harici `gdaldem` CLI Karşılaştırması:** Ortamda `gdaldem` CLI kurulu olmadığından **`NOT_RUN_GDALDEM_CLI_NOT_INSTALLED`** olarak dürüstçe korunmuştur.

## 2. Pay/Payda Maskesi ve Kantil Düzeltmeleri

- **Pay/Payda Maske Eşitliği:** AV-1'de il bazlı `mean_slope_deg` hesaplanırken `slope_area_sum` iç geçerli maskeden (`p_vint`), payda ise `valid_dem_area_km2` (`p_vdem`) maskesinden alınmıştı. AV-1R'de `mean_slope_deg`, `mean_tri_m` ve `mean_local_relief_m` için pay ve payda aynı `raster_pixel_valid_deriv_area_km2` (`p_vint`) maskesine sabitlenmiştir.
- **Kantil Yöntemi:** AV-1'deki `sv[::4]` örneklenmiş kantiller kaldırılmış; tüm 19 paftada sonlu geçerli iç piksellerin tamamı üzerinden **`EXACT_FULL_TILE_FINITE_INTERIOR`** tam kantilleri hesaplanmıştır.

## 3. Pafta Sınırı (Seam) Kanıt Temelli QA (`21` Komşu Çift)

- **Izgara Hizalaması:** `21/21` çiftte `AREA_OR_POINT = Point`, `pixel_grid_aligned = true`, `subpixel_phase_offset_deg = 0.0`, `overlapping_pixel_count = 0`, `boundary_nodata_count = 0`.
- **Koordinat Desteği:** Komşu paftaların sınır pikselleri aynı koordinatta çakışmaz; `1 arcsec` (`~24,56 m` Doğu-Batı, `~30,8 m` Kuzey-Güney) aralıklı komşu piksel merkezleridir.
- **Sınıflandırma:** `19/21` çift `CONSISTENT_WITH_LOCAL_ADJACENT_GRADIENT`, `2/21` çift `ELEVATED_SEAM_STEP_REQUIRES_REVIEW` (pafta-içi maksimum komşu farkına göre `> 1,25×`).
- **`78,045 m` Farkının Kanıtlı İncelemesi (`N37E043_E_N37E044`, satır `1829`):**
  - Koordinatlar: `(37.491944°N, 43.999722°E) -> (37.491944°N, 44.000000°E)` (Hakkâri Cilo–Sat masifi, `24,563 m` yatay aralık).
  - 4 piksellik kesintisiz profil: `3614,86 m -> 3660,93 m (+46,07 m) | [sınır] | 3738,97 m (+78,045 m) -> 3796,59 m (+57,622 m)`.
  - Aynı pafta kenarındaki pafta-içi maksimum komşu piksel farkı **`79,786 m`** olup sınır adımından büyüktür (`across/within = 0,978`). Bu nedenle fark varsayımla değil, doğrudan komşu piksel kanıtıyla `CONSISTENT_WITH_LOCAL_ADJACENT_GRADIENT` olarak sınıflandırılmıştır.
- **Kenar Halo Politikası:** Mevcut sürümde `EXPLICIT_1PX_TILE_EDGE_EXCLUSION_CODE_2` uygulanmıştır (`cross_tile_halo_stitching_applied = false`).
