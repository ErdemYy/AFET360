# DROUGHT-1R — Ulusal Veri ve NetCDF Kalite Güvence (QA) Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Branch / PR:** `antigravity/drought-dr1-national-data-infrastructure` (PR #32)
- **Yeni Dış Veri Transferi:** `0 B` (mevcut 5 Grup A arşivi salt okunur yeniden doğrulandı)
- **Ölçülen Bellek ve Süre (0-byte yeniden doğrulama):**
  - `elapsed_s`: `81.49 s`
  - `peak_os_rss_mib`: `1057.10 MiB` (`<= 2048 MiB`)
  - `peak_traced_mib`: `400.01 MiB`

## 1. Sertleştirilen `verify_era5_land_netcdf()` Kontrolleri

`scripts/drought_dr1_acquisition.py` içindeki `verify_era5_land_netcdf()` artık yalnızca ay sayısını değil, aşağıdaki fiziksel ve yapısal bütünlük koşullarını da zorunlu kılmaktadır:

1. **Takvim ve Zaman Bütünlüğü:** Tam beklenen `YYYY-MM` kimlikleri, duplicate timestamp reddi, sırasız timestamp reddi, eksik veya beklenmeyen ay reddi, gerçek `calendar` ve `units` doğrulaması.
2. **Değişken ve Birim Bütünlüğü:** Beklenen değişken listesi (`tp`, `t2m`), `EXPECTED_ERA5L_UNITS` uyumu, dimension sırası, coordinate shape, latitude/longitude monotonicity, `0.1°` native spacing ve paketler arası coordinate parity (`reference_lats` / `reference_lons`).
3. **CF Paketleme ve Eksik Değer Semantiği:** CF `scale_factor` / `add_offset` sonluluk kontrolü ve uygulanması, `_FillValue` / `missing_value` maskelenmesi, `NaN`/`Inf` tespiti ve zaman içinde maske değişimi (`land_mask_changes_across_time`).
4. **6 Ayrı Maske Kategorisi:** Tüm geçersiz hücreler otomatik ocean mask yapılmaz; `LAND_VALID`, `OCEAN_MASKED`, `COASTAL_MASKED`, `MISSING_LAND_DATA`, `FAILED_QC` ve `UNKNOWN_MASK` ayrı raporlanır.

## 2. Mevcut 5 Grup A ERA5-Land Arşivinin 0-Byte Yeniden Doğrulama Sonuçları

| Paket | Ay Sayısı | SHA-256 Eşleşmesi | Maske Değişimi (`tp`/`t2m`) | `LAND_VALID` (BBOX) | `OCEAN_MASKED` | `COASTAL_MASKED` | `MISSING_LAND_DATA` (İç Kara/Göl) | `UNKNOWN_MASK` |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `1989_1990_warmup` | 24 | `PASS` | `0 / 0` | 8.047 | 3.037 | 284 | 71 | 0 |
| `1991_2000_ref1` | 120 | `PASS` | `0 / 0` | 8.047 | 3.037 | 284 | 71 | 0 |
| `2001_2010_ref2` | 120 | `PASS` | `0 / 0` | 8.047 | 3.037 | 284 | 71 | 0 |
| `2011_2020_ref3` | 120 | `PASS` | `0 / 0` | 8.047 | 3.037 | 284 | 71 | 0 |
| `2021_2025_eval` | 60 | `PASS` | `0 / 0` | 8.047 | 3.037 | 284 | 71 | 0 |

## 3. Gerçek Hücre Bazlı 444 Aylık Readiness Sonucu (`evaluate_per_cell_monthly_readiness`)

- **Türkiye ile kesişen toplam hücre (`candidate_cells_count`):** `8.613`
- **444 ay tam ve tüm SPI-1/3/6/9/12/24 pencereleri için geçerli hücre (`eligible_cells_count`):** `8.258`
- **Hariç tutulan hücre (`excluded_cells_count`):** `355` (`all_cells_eligible = false`)
  - `284` kıyı/deniz maskeli hücre (`COASTAL_MASKED`)
  - `71` iç kara maskeli hücre (`MISSING_LAND_DATA`, ör. Van Gölü vb. büyük iç su kütleleri ERA5-Land kara maskesinde `NaN`)
- **Negatif yağış (`tp < 0`) olayı:** `0`

> [!IMPORTANT]
> Herhangi bir hücrede eksik ay, negatif yağış veya all-zero/constant seri tespit edildiğinde `all_cells_eligible=false` döner; hiçbir koşulda 8.613 hücrenin tamamı için tek bir blanket `PASS` verilmez.
