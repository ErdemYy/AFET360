# AFET360 — Muğla Feature Bundle v1 Manifesti (WF-DATASET-R2)

- **Yerel Dosya Yolu:** `.local/wildfire_dataset_release/AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip`
- **SHA-256 Dosyası:** `.local/wildfire_dataset_release/AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip.sha256`
- **Google Drive Hedef Klasörü:** `MyDrive/AFET360_Cloud_Outputs/feature_bundle/` *(veya `source_bundle/`)*
- **Boyut:** `4.525.882 B` (**4,316 MiB**)
- **SHA-256:** `bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952`
- **Şema Sürümü:** `afet360.wildfire.feature_bundle_manifest.v1`
- **Ham Arşiv Kopyalama:** Yok (ulusal ~300 MiB kuraklık ve ~140 MiB ham meteoroloji arşivleri yerine yalnız Muğla AOI v1 altkümesi paketlendi)

## 1. Paket İçi Dosya Yapısı

| Dosya | İçerik | Zamansal / Mekânsal Kural |
| --- | --- | --- |
| `feature_bundle_manifest.json` | Tüm iç dosyaların SHA-256 özetleri, kaynak arşiv hash'leri, lisanslar, çözünürlükler ve eksik değişken beyanı | `WildfireFeatureStore.from_bundle_dir()` açılışta tek tek doğrular |
| `spatial_crosswalk.json` | 229 Muğla `g10km_r*_c*` hücresi → en yakın ERA5 noktası (`47` nokta) ve Drought `0.10°` hücresi (`165` hücre) mesafe (km) eşleştirmesi | `EPSG:32635` / `MUGLA_REFERENCE_SHA256` doğrulamalı |
| `terrain_mugla_229.json` | Copernicus DEM GLO-30 30 m (`elevation`, `slope`, `aspect` sin/cos) | Statik 229 hücre |
| `land_cover_worldcover_2021_229.json` | ESA WorldCover 2021 v200 7 sınıf oranı | Statik 2021 proxy, 229 hücre |
| `drought_mugla_monthly_2020_2025.json.gz` | 165 Muğla hücresi × 2020-12..2025-12 (`SPI/SPEI/SSMI/SRI`) | Yalnız tamamlanmış önceki ay (`month_end < cutoff`) |
| `vegetation_vnp13a1_mugla_2020_2025.json.gz` | 232 NASA `VNP13A1 v002` 16 günlük NDVI/EVI özeti | Yalnız `composite_end_utc < cutoff` |
| `meteorology_era5_mugla_daily_cutoff_2020_2025.json.gz` | 47 ERA5 noktası × 2021-01-01..2025-12-31 günlük 00:00 UTC kesim özetleri | Yalnız `< cutoff` saatlerinden hesaplı; `RETROSPECTIVE_REANALYSIS` |

## 2. Gerçek Doğrulama Örneği (`g10km_r410_c62`, `2021-07-29T00:00:00Z`)

`WildfireFeatureStore.from_verified_zip()` ile gerçek 4,316 MiB paket doğrulanarak sorgulanmıştır:
- **Meteoroloji:** `T2m = 35,4 °C` (max `41,3 °C`), `RH = 25,96%` (min `14,0%`), `precip_24h = 0,0 mm`, `precip_30d = 1,1 mm`, FWI öğle `38,6 °C / 19,0%`.
- **Kuraklık (tamamlanmış önceki ay `2021-06`):** `SPI-3 = -2,7892`, `SPEI-3 = -2,2796`, `SSMI root = -1,104`, `SRI-3 = -1,2725`.
- **Bitki Örtüsü & Arazi:** `NDVI = 0,5486`, `EVI = 0,3266`, `forest_frac = 0,7717`, `VCI = null`, `VHI = null`, `elevation = 429,3 m`, `slope = 13,14°`.
- **Su hücresi (`g10km_r408_c53`):** `water_frac = 1,0`, `NDVI/EVI/Drought = null` (sıfırla doldurulmadı).
