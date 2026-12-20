# AFET360 DROUGHT-1 — ERA5-Land Aylık Birim ve Fizik QA Raporu

**Kod Referansı:** `apps/api/afet360_api/drought/national_data.py` (`convert_era5_land_monthly_value`, `days_in_calendar_month`)  
**Resmî CDS Ürünü:** `reanalysis-era5-land-monthly-means` (`product_type = monthly_averaged_reanalysis`)

## Doğrulanan Birim ve Semantik Kurallar

| Değişken | CDS Ham Birimi | Aylık Semantik | Dönüşüm Kuralı | Zorunlu Bilimsel Koruma |
|---|---|---|---|---|
| `tp` (`total_precipitation`) | `m` (aylık ortalama günlük toplam) | Birikimli akı | `raw * days_in_month(y, m) * 1000` → `mm/ay` (artık yıl duyarlı) | Saatlik deaccumulation **uygulanmaz**; negatif değer `QC_FLAG_NEGATIVE_PRECIPITATION`. |
| `t2m`, `d2m` | `K` | Anlık durum ortalaması | `raw - 273.15` → `°C` | **Asla gün sayısıyla çarpılmaz.** |
| `sp` | `Pa` | Anlık durum ortalaması | `raw / 100.0` → `hPa` | İstasyon basıncıdır, MSLP değildir. |
| `ssrd`, `ssr`, `str` | `J/m²` (aylık ort. günlük) | Birikimli radyasyon | `raw / 1e6` → `MJ/m²/gün` | `W/m²` veya aylık toplamla karıştırılmaz. |
| `e`, `pev` | `m` (ECMWF negatif = yukarı) | Birikimli akı | `-raw * days_in_month(y, m) * 1000` → `+mm/ay` | `raw > 0` yoğuşma (`QC_FLAG_NET_CONDENSATION`); **`pev ≠ FAO-56 ET0`**. |
| `u10`, `v10` | `m/s` | Aylık ortalama vektör bileşenleri | `m/s` (`VALID_VECTOR_COMPONENT_NOT_SCALAR_SPEED`) | `hypot(u_bar, v_bar)` **asla** aylık ortalama skaler rüzgâr hızı değildir. |
| `swvl1..4` | `m³/m³` | Anlık hacimsel su içeriği | `m³/m³` (`[0, 0.85]` QC) | `0–7, 7–28, 28–100, 100–289 cm` derinlik ayrı; gravimetrik değildir. |
| `sro`, `ssro` | `m` (aylık ort. günlük) | Birikimli akış | `raw * days_in_month(y, m) * 1000` → `mm/ay` | Yönlendirilmemiş model akışıdır, akarsu debisi değildir. |
| `sd` | `m` su eşdeğeri (SWE) | Anlık durum ortalaması | `raw * 1000` → `mm SWE` | **Gün sayısıyla çarpılmaz**; GHCN `SNWD` kar derinliği değildir. |

- `NaN` ve `Inf` kesinlikle reddedilir (`ValueError`); eksik değerler yalnız `None/NULL` taşınır.
- Aylık ortalama sıcaklık/nemden türetilen VPD/ET0 yaklaşımları asla günlük hesapların gerçek aylık toplamı olarak sunulmaz.
