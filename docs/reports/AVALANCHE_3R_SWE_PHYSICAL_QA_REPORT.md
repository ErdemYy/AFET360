# AFET360 — AVALANCHE-3R SWE, Kar Derinliği ve Yoğunluk Fiziksel Tutarlılık QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av3r_conservative_v2` · **Sabit Yoğunluk Varsayımı:** `FALSE`

## 1. Ortak Geçerli Destek Üzerinde 5 Ayrı Fiziksel Nicelik

Önceki AV-3 raporunda `E[sd*1000]` ile `E[sde] * E[rsn]` karşılaştırılmış, Jensen eşitsizliği / kovaryans terimi (`Cov(sde, rsn)`) aylık ortalama doğrusal olmaması ile karıştırılmıştır. AV-3R'de tüm değişkenler ortak geçerli Türkiye kara maskesi ve konservatif alan ağırlıkları üzerinde ayrı hesaplanmıştır:

| Kapsam | Ortak Hücre / Hücre-Ay | `E[sd*1000]` Mean SWE (mm) | `E[sde]` Mean Depth (m) | `E[rsn]` Mean Density (kg/m³) | `E[sde * rsn]` (mm) | `E[sde] * E[rsn]` (mm) | Jensen Kovaryans Farkı (mm) | Aylık Non-Linearite Farkı `E[sd]-E[sde*rsn]` (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Şubat 2024 (Tüm Geçerli Türkiye) | `8258` | `38.4083` | `0.1461` | `164.52` | `38.6155` | `24.0367` | `+14.5788` | `-0.2072` |
| Şubat 2024 (`SWE >= 5 mm`) | `2344` | `134.3182` | `0.5055` | `225.08` | `135.1395` | `113.7899` | `+21.3497` | `-0.8214` |
| 1991–2020 JFM (`SWE >= 5 mm`) | `387211` | `96.1978` | `0.4054` | `205.67` | `96.2961` | `83.3715` | `+12.9247` | `-0.0984` |

## 2. Birikimli Akılar (`sf`, `smlt`) ve ECMWF 2022-09..2024-02 Onarımı

- ERA5-Land `monthly_averaged_reanalysis` akı değişkenleri (`sf`, `smlt`) günlük ortalama birikim (`m w.e. / gün`) olarak sağlanır; `mm/gün = ham * 1000` ve aylık toplam `mm/ay = ham * 1000 * ay_gün_sayısı` olarak ayrı raporlanmıştır.
- `2022-09..2024-02` ECMWF known-issue `00:00 UTC` onarılmış 3 arşiv dosyası SHA-256 ve grid fingerprint ile doğrulanarak korunmuştur.
- Aylık ortalama `sde * rsn` çarpımı günlük kar kütlesiyle özdeş varsayılmaz (`monthly_product_equals_daily_snow_mass=false`). Eksik yoğunluk asla sabit `100` veya `300 kg/m³` ile doldurulmaz.
