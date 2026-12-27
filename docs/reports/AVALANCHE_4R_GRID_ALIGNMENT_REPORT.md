# AFET360 — AVALANCHE-4R ERA5-Land ve WorldCover Izgara Hizalama QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. ERA5-Land Alan Dışı Maskeleme (`sample_era5_on_dem_grid_strict`)

- AV-4 aşamasındaki `np.clip` kenar sıkıştırması tamamen kaldırılmıştır (`clamping_used = false`).
- AV-3R ızgara parmak izi (`e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda`) ve AV-3R konservatif Türkiye kara maskesi (`8.613` kesişen / `8.258` geçerli kara hücresi) doğrulandı.
- 19 DEM paftasında toplam **`57.540.960`** piksel açık alan dışı / deniz / Türkiye dışı maskesiyle `NaN` (`out_of_domain_mask = true`) olarak işaretlendi (`out_of_bounds_pixels = 0`).
- 1991–2020 JFM kar bağlamında eksik aylar kesinlikle karsız ay (`0 mm`) kabul edilmemiştir; `jfm_snow_support_freq` yalnızca geçerli (`isfinite`) JFM ayları üzerinden hesaplanmakta ve en az `72 / 90` (`%80`) geçerli ay zorunlu tutulmaktadır.

## 2. WorldCover 10 m → Copernicus DEM 30 m Izgara Parite Denetimi

`check_worldcover_dem_grid_parity()` ile WorldCover bulunan tüm `17 / 19` DEM paftasında parite denetimi yapıldı:

| Özellik | Copernicus DEM GLO-30 | ESA WorldCover 2021 10 m | Parite Sonucu |
| --- | --- | --- | --- |
| CRS | `EPSG:4326` | `EPSG:4326` | Eşleşiyor |
| Doğal Çözünürlük | `1 / 3.600°` (`0,00027778°`) | `1 / 12.000°` (`0,00008333°`) | **Oran = `10 / 3 = 3,333333` (`≠ 3,0`)** |
| Piksel Kökeni | Yarım piksel kayık (`PixelIsPoint`, `-0,5` DEM px) | Tam derece (`PixelIsArea`) | **Köken kayması = `-1,666667` WC px** |
| `exact_3x3_parity` | — | — | **`FALSE` (`17 / 17` pafta)** |

- Bu nedenle AV-4'teki `Resampling.nearest` + `3×3` blok agregasyonu kaldırılmıştır.
- AV-4R sürümünde `aggregate_worldcover_conservative()` ile **ayrıştırılabilir kesin 1B aralık kesişimi tabanlı konservatif sınıf alanı agregasyonu (`CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION`)** uygulanmıştır; sınıf alan toplamı makine hassasiyetinde korunmaktadır.
