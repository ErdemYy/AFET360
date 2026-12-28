# AFET360 — TSUNAMI-1R Kapsama Muhasebesi ve Raster QA Sertleştirme Raporu (`TSUNAMI_1R_COVERAGE_AND_RASTER_QA_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-1R` (PR #56) · **Sözleşme:** `ts1r.coverage_accounting.v2`
**Bilimsel Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`

## 1. Düzeltilen TSUNAMI-1 Kapsama Sorunları

TSUNAMI-1 ilk koşusunda bazı kapsama alanları raster bounding-box (zarf) kesişimiyle tahmin edilmişti. TSUNAMI-1R ile:

1. **8 Kapsama Sınıfı Kesin Ayrıştırıldı:**
   - `domain_coverage` (mimari birim alanı)
   - `raster_envelope_coverage` (`ENVELOPE_ONLY_NOT_VALID_DATA_COVERAGE` — yalnız vektör bbox kesişimi)
   - `valid_raster_pixel_coverage` (pencere tabanlı sonlu ve NoData dışı piksel maskesi)
   - `valid_marine_pixel_coverage` (sonlu, NoData dışı ve **`elevation < 0.0 m`** deniz batimetri pikselleri — GEBCO kara pikselleri ve EMODnet NoData kesin olarak dışlanır)
   - `valid_land_pixel_coverage` (Copernicus DEM GLO-30 sonlu, NoData dışı kara DSM pikselleri)
   - `common_valid_support` (ortak grid üzerinde GEBCO `< 0 m` ve EMODnet geçerli `< 0 m` kesişimi)
   - `nearshore_support` (yüksek çözünürlüklü kıyı batimetri/LiDAR DTM desteği — şu an `0,0 km²`)
   - `observational_support` (mareograf / run-up gözlem desteği — TSUNAMI-2'ye devredildi)
2. **Fiziksel Payda Disiplini:**
   - **28 Kıyı İli:** Kara/DEM oranları il kara alanı (`unit_land_area_km2`), deniz batimetrisi oranları ilin bitişik 10 km deniz tarafı tamponu (`province_adjacent_10km_sea_side_buffer_km2`) üzerinden hesaplanır; il kara alanı ile deniz batimetri alanı karıştırılmaz.
   - **53 İç İl:** Deniz batimetrisi oranları `fraction = None` (`NOT_APPLICABLE_INTERIOR_PROVINCE`) olarak kaydedilir; sıfır risk/güvenli ataması yapılmaz.
   - **7 Deniz Sistemi:** Geçici araştırma zarfı (`provisional_research_envelope_area_km2`) ile gerçek geçerli deniz alanı (`actual_valid_marine_water_area_gebco_lt_0m_inside_envelope_km2`) ayrı tutulur.

## 2. 7 Deniz Sistemi Gerçek Pencere Tabanlı Marine Valid-Pixel Sonuçları

| Deniz Sistemi (`system_id`) | Geçici Zarf Alanı (km²) | Gerçek Deniz Alanı (`GEBCO < 0 m`, km²) | Zarf İçi Deniz Oranı | EMODnet Geçerli Deniz (`< 0 m`, km²) | Ortak Geçerli Destek (km²) | Dar Boğaz Zarf Uyarısı |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `marmara_sea` | 18.062,4 | **11.244,1** | %62,3 | 10.981,1 | 10.941,6 | Hayır |
| `istanbul_strait_bosphorus` | 533,5 | **93,2** | **%17,5** | 65,1 | 63,7 | **EVET (`is_narrow_strait_envelope_overestimate=true`)** |
| `canakkale_strait_dardanelles` | 937,8 | **373,2** | **%39,8** | 353,1 | 336,8 | **EVET (`is_narrow_strait_envelope_overestimate=true`)** |
| `aegean_sea` | 184.975,5 | **137.547,0** | %74,4 | 38.863,3 | 38.589,3 | Hayır |
| `eastern_mediterranean` | 272.592,4 | **205.271,9** | %75,3 | 63.073,0 | 62.717,3 | Hayır |
| `black_sea` | 505.079,4 | **371.121,8** | %73,5 | 115.306,6 | 115.122,2 | Hayır |
| `transboundary_tsunami_sources` | 2.642.503,4 | **1.113.610,7** | %42,1 | 231.465,6 | 230.565,9 | Hayır |

> [!IMPORTANT]
> İstanbul Boğazı (`533,5 km²` zarf vs `93,2 km²` gerçek `< 0 m` deniz pikseli) ve Çanakkale Boğazı (`937,8 km²` zarf vs `373,2 km²` gerçek `< 0 m` deniz pikseli) için geniş araştırma zarfı hiçbir zaman gerçek boğaz su yüzölçümü olarak sunulmaz.

## 3. Gerçek Bellek ve Performans Muhasebesi

TSUNAMI-1'deki `0.0 MiB` hatası (`ctypes` 64-bit `HANDLE` `argtypes`/`restype` eksikliği) `acquisition.py` içinde düzeltildi (`get_peak_os_rss_info()`):

- **Peak OS RSS:** **`1.002,55 MiB`** `<= 2.048 MiB` (`MEASURED_OS_RSS` via `windows.psapi.GetProcessMemoryInfo`)
- **Ölçüm yapılamadığında davranış:** `None` / `NOT_MEASURED` (asla `0.0 MiB` uydurulmaz)
- **Çalışma süresi:** `512,09 s` (17 yeni DEM paftası indirme + 81 il & 7 sistem pencere tabanlı QA dahil, CPU-only `<= 2` thread)
- **Master Artifact Manifest V2 SHA-256:** `444ff1d04bf6e63a56fe192bb46651cbc10c4e09d2205079fd791103768c1ffc`
