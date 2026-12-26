# AFET360 — DROUGHT-6R Ulusal Akış Alanı ve Hacim Muhasebesi QA Raporu

- **Yeni Dış Transfer:** `0 B`
- **Geometri Yöntemi:** DROUGHT-2R konservatif Türkiye poligonu kesişim alanları (`target_intersection_area_km2`, `native_cell_area_km2`, `intersection_fraction`).
- **Türkiye Toplam Hedef Alanı:** `780,043.45 km²` · **Geçerli Referans Kara Alanı (`8.258` hücre):** `771,766.61 km²`.

| Metrik | V1 (Tam Hücre `cos(lat)`) | V2 (Konservatif Türkiye Kesişimi) | Fark |
|---|---|---|---|
| 1991–2020 Yıllık `ro` (mm/yıl) | `181.32` | `179.95` | `-1.37` |
| 2025 Yılı `ro` (mm) | `109.15` | `108.26` | `-0.89` |
| 1991–2020 Hacim (milyon m³/yıl) | `143,786.17` | `138,880.43` | `-4,905.74` |
| 2025 Hacim (milyon m³) | `86,555.52` | `83,549.38` | `-3,006.14` |

- **Partition QA (`ro ≈ sro + ssro`):** `PASS`, `max_abs_diff = 0.000924 mm`. Akış üretim hacmi yönlendirilmiş nehir debisi veya baraj depolama hacmi değildir.
