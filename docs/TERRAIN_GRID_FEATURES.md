# Grid topografik özellikleri (10 km ve 5 km)

Phase 3A'daki deterministik `EPSG:32635` clipped hücre geometrileri (229 adet 10 km primary, 813 adet 5 km sensitivity; toplam **1.042 hücre**) değiştirilmeden kullanılır. Zonal istatistikler `afet360_api.terrain.zonal` tarafından `PIXEL_CENTER_IN_CLIPPED` kuralıyla pencereli (windowed) okuma yapılarak hesaplanır ve `science.grid_terrain_summaries` tablosuna idempotent biçimde yazılır.

## Hesaplanan özellikler

| Grup | Alanlar | Notlar |
| --- | --- | --- |
| **Kapsam** | `expected_pixel_count`, `valid_elevation_pixels`, `nodata_elevation_pixels`, `valid_elevation_fraction`, `valid_slope_pixels`, `valid_slope_fraction`, `valid_aspect_pixels`, `flat_pixel_count`, `undefined_aspect_pixels`, `valid_aspect_fraction` | DEM geçerli piksel oranı uydu gözlem kapsamı değildir; negatif yangın etiketi üretmez. |
| **Yükseklik (m, EGM2008)** | `elev_min_m`, `elev_max_m`, `elev_mean_m`, `elev_median_m`, `elev_std_m` (`ddof=0`), `elev_range_m`, `elev_p10_m`, `elev_p90_m` | Geçerli 0 m ve negatif kıyı değerleri korunur. |
| **Eğim (derece)** | `slope_min_deg`, `slope_max_deg`, `slope_mean_deg`, `slope_median_deg`, `slope_std_deg` (`ddof=0`), `slope_p90_deg`, `flat_pixel_fraction` | Eğim sınıfları afet risk sınıfı değildir. |
| **Bakı (grid kuzeyi, derece)** | `aspect_circular_mean_deg`, `aspect_mean_resultant_length`, `aspect_mean_sin`, `aspect_mean_cos`, `aspect_dominant_sector`, `reliable_direction` | Dairesel istatistik; $R < 0,15$ ise `aspect_dominant_sector = null`. |

## Gerçek Muğla sonuçları ve parent-child tutarlılığı

- **10 km primary (229/229 `AVAILABLE`, 0 `NO_VALID_PIXELS`):** Hücre ortalama yüksekliği `0,0 m` – `2.550,121 m`, maks. hücre ortalama eğimi `27,264°`.
- **5 km sensitivity (813/813 `AVAILABLE`, 0 `NO_VALID_PIXELS`):** Hücre ortalama yüksekliği `-0,344 m` – `2.603,201 m`, maks. hücre ortalama eğimi `29,404°`.
- **Parent-child tutarlılığı (229 ebeveyn):** `max_pixel_count_delta = 0`, ağırlıklı yükseklik ortalama farkı en çok `0,000078 m` (< 0,1 mm).
