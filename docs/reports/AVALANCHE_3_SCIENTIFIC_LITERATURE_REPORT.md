# AFET360 — AVALANCHE-3 Bilimsel Literatür ve Kavram Ayrımı Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Yöntem:** `av3.snow_observations.v1`

---

## 1. 18 Fiziksel Kar Kavramının Kesin Ayrımı (`SNOW_CONCEPT_REGISTRY`)

AV-3 modülü (`apps/api/afet360_api/avalanche/snow_engine.py`) 18 ayrı fiziksel kar ve uzaktan algılama kavramını açık eşdeğersizlik korumalarıyla tanımlar:

1. `SNOW_COVERED_AREA` (SCA) — mekânsal kar örtüsü alanıdır; kar kalınlığı, SWE veya çığ olasılığı değildir.
2. `FRACTIONAL_SNOW_COVER` (FSC) — MODIS `NDSI_Snow_Cover` (0–100) değerinden doğrudan eşdeğer varsayılmaz (`AV-3: NOT_DIRECTLY_EQUATED`).
3. `NDSI` — `(Green - SWIR) / (Green + SWIR)` optik spektral indeks; doğrudan SWE değildir.
4. `SNOW_DEPTH` (`sde` [m]) — fiziksel kar tabakası kalınlığıdır; SWE (`sd` [m w.e.]) değildir.
5. `SNOW_WATER_EQUIVALENT` (`sd` [m w.e. = 1000 mm]) — sıvı su eşdeğeri kütlesidir.
6. `SNOW_DENSITY` (`rsn` [kg/m³]) — reanalysis yığın yoğunluğudur; sabit yoğunluk varsayılarak kalınlık üretilmez.
7. `SNOWFALL` (`sf` [m w.e.]) — birikimli katı yağış akısıdır.
8. `SNOWMELT` (`smlt` [m w.e.]) — birikimli erime akısıdır; ıslak çığ stabilite testi değildir.
9. `SNOW_PERSISTENCE` — aylık destekli araştırma göstergesi; günlük kar örtüsü süresi değildir.
10. `SNOWLINE_ELEVATION` — yükselti bantlı %50 geçiş araştırma tahmini; en düşük kar pikseli değildir.
11. `WET_SNOW_OBSERVATION_CANDIDATE` — SAR ıslak kar göstergesi; doğrudan kar tabakası kararsızlığı değildir (`WET_SNOW_PROCESSING_NOT_READY`).
12. `SNOW_FREE_OBSERVATION` — yalnızca bulutsuz, susuz, geçerli kara gözlemi.
13. `CLOUD_OBSCURED_OBSERVATION` — bulut örtülü piksel; asla kar örtüsüz sayılmaz.
14. `UNKNOWN_SNOW_STATE` — nodata, gece, doygunluk, gölge veya kapsama dışı; sıfır kar değildir.
15. `SNOWPACK_STRATIGRAPHY` — `NOT_AVAILABLE`.
16. `SNOWPACK_STABILITY` — `NOT_AVAILABLE` (`snowpack_stability_validated=false`).
17. `WEAK_LAYER_OBSERVATION` — `NOT_AVAILABLE` (`weak_layer_observed=false`).
18. `AVALANCHE_DEBRIS_DETECTION_CANDIDATE` — `NOT_AVAILABLE` (AV-6 kapsamı).

## 2. Temel Referans Literatür

- Hall & Riggs (2021): *MODIS/Terra & Aqua Snow Cover Daily L3 Global 500m SIN Grid, Version 61* (`MOD10A1.061`, `MYD10A1.061`, NSIDC).
- Dozier (1989) & Gascoin et al. (2019): Sentinel-2 L2A NDSI (`B03`/`B11`), `SCL` maskeleme ve literatür eşik duyarlılığı (`0.20..0.50`).
- Nagler et al. (2016): Sentinel-1 C-bant SAR ıslak kar tespiti (referans yaz sahnesi, RTC, layover/radar gölge maskesi gereksinimleri).
- Muñoz-Sabater et al. (2021): ERA5-Land aylık kar değişkenleri (`sd`, `sde`, `rsn`, `sf`, `smlt`) ve 2022-09..2024-02 `00:00` UTC birikimli değişken düzeltmesi.
- Bühler et al. (2018) / Sykes et al. (2022): AV-4 için fiziksel başlangıç alanı (PRA) entegrasyon temeli.
