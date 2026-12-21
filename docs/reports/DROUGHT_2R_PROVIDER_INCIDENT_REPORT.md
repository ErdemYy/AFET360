# DROUGHT-2R — ECMWF Sağlayıcı Bilinen Veri Hatası Raporu (`DR2_ERA5L_ACCUMULATION_202209_202402`)

- **Incident ID:** `DR2_ERA5L_ACCUMULATION_202209_202402`
- **Başlangıç Durumu:** `PROVIDER_KNOWN_ISSUE_REVALIDATION_REQUIRED`
- **Güncel Durum:** `REPAIRED_AND_REVALIDATED` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Doğrulama Tarihi:** `2026-12-21`

## 1. Resmî Sağlayıcı Kanıtları
- **ECMWF Forum Duyurusu:** `https://forum.ecmwf.int/t/issue-affecting-era5-land-monthly-averaged-reanalysis-for-the-period-september-2022-to-february-2024/2370`
- **Copernicus ERA5-Land Dokümantasyonu (Known Issues):** `https://confluence.ecmwf.int/spaces/CKB/pages/140385202/ERA5-Land+data+documentation`
- **Etkilenen Ürün:** `reanalysis-era5-land-monthly-means` / `product_type = monthly_averaged_reanalysis`
- **Etkilenen Dönem:** `2022-09 .. 2024-02` dahil (18 takvim ayı, küresel)
- **Etkilenen Değişkenler (Tümü Birikimli / Accumulated):** `total_precipitation` (`tp`), `surface_solar_radiation_downwards`, `surface_net_solar_radiation`, `surface_net_thermal_radiation`, `total_evaporation`, `potential_evaporation`, `surface_runoff`, `sub_surface_runoff`.
- **Etkilenmeyen Anlık/Durum Değişkenleri:** `2m_temperature` (`t2m`), `2m_dewpoint_temperature`, `surface_pressure`, `10m_u/v`, `volumetric_soil_water_layer_1..4`, `snow_depth`.
- **Sağlayıcı Çözümü:** `product_type = monthly_averaged_reanalysis_by_hour_of_day` ve `time = 00:00` UTC.

## 2. Mevcut AFET360 Arşivinin Etkilenme Kanıtı
- Etkilenen arşiv: `era5_land_group_a_meteorological_2021_2025_eval.nc` (1991–2020 referans arşivi bu dönemin dışındadır).
- **Smoke Kontrol Kanıtı (`scripts/drought_dr2r_repair_acquisition.py`):**
  - Etkilenmeyen kontrol ayı **`2022-08`:** Eski `17,4354 mm` ↔ Yeni `00:00` UTC `17,4354 mm` (**`max_abs_diff = 0,0 mm`**, birebir semantik uyum).
  - Etkilenen **`2023-01`:** Eski `20,3199 mm` ↔ Yeni `00:00` UTC `40,6701 mm` (**`+20,3501 mm`**, `+100,15%` — eski veri yaklaşık yarı yarıya eksik).
- **Önemli İlke:** SHA-256, dosya boyutu, sonlu değer ve NetCDF bütünlüğü PASS olsa dahi yukarı akış sağlayıcı hatası olabilir; bu nedenle yeniden kullanılabilir [source_issues.py](file:///C:/Users/Erdem/Documents/AFET360-Drought-DR2/apps/api/afet360_api/drought/source_issues.py) muhafızı eklendi.
