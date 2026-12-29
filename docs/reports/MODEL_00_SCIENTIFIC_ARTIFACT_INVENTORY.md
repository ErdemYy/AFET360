# AFET360 — MODEL-00 Gerçek Bilimsel Artifact Envanteri

**Tarih:** 29 Aralık 2026  
**Keşif Politikası:** Salt okunur (`0 B` yeni indirme, `0` dosya değişikliği, `1 MiB` streaming SHA-256). Sentetik test dosyaları (`AFET360-WildfireML/.local/research/wildfire_ml_prep/synthetic/`, `pytest_tmp/`) ve superseded V1 revizyonları aktif eğitim envanterinden kesin olarak ayrılmıştır.

---

## 1. Worktree Bazında Gerçek Disk Kullanımı Özeti (Önbellekler Hariç)

Tüm `AFET360*` worktree'lerindeki `.local/` dizinleri salt okunur taranmıştır (`tiles/`, `screenshots/`, `playwright/` hariç toplam `11,60 GiB`; bunun yaklaşık `~6,3 GiB`'ı bilimsel raster/NetCDF/NPZ/GRIB2/NDJSON/GeoJSON arşivleri, kalanı yerel araç/veritabanı/frontend önbellekleridir).

| Afet / Alan | Birincil Worktree Kaynakları | Ham/İşlenmiş Bilimsel Boyut (Yaklaşık) | Baskın Formatlar | PostGIS Durumu (`afet360_test_research`) |
| --- | --- | ---: | --- | --- |
| **Deprem** | `AFET360-Earthquake` | `1.673,98 MiB` | `.ndjson`, `.tif` (ESHM20 COG), `.geojson` (GEM GAF), `.json` | `357.143` satır (`37/58` tablo) + LIVE `6` olay |
| **Tsunami** | `AFET360-Tsunami-TS1..TS9` | `1.357,63 MiB` | `.tif` (51 GLO-30 DEM), `.nc` (GEBCO/EMODnet), `.json`, `.shp` | `580` satır (`31/56` tablo) + LIVE `60` kat. / `1.425` ölçüm |
| **Çığ** | `AFET360-Avalanche-AV1..AV8` | `3.275,01 MiB` | `.tif` (19 DEM + 77 türetim + WorldCover), `.nc` (ERA5-L), `.json` | `141` satır (`8/104` tablo) |
| **Kuraklık** | `AFET360-Drought-DR1..DR10` | `835,33 MiB` | `.npz` (SPI/SPEI/SSMI/SRI V2/V3), `.nc` (ERA5-L), `.tif`, `.json` | `56` satır (`12/121` tablo) |
| **Meteoroloji** | `AFET360-Meteorology-MET1..MET9` | `354,70 MiB` | `.grib2` (464 GFS/GEFS), `.csv` (59 GHCN / 14 ISD), `.nc`, `.json` | `74` satır (`6/91` tablo) + LIVE `240` Open-Meteo |
| **Sel ve Taşkın** | `AFET360-Flood`, `FL2`, `FL3` | `344,72 MiB` | `.shp`/`.gpkg` (HydroBASINS L6/L8), `.tif` (pilot DEM), `.json`, `.csv` (DFO kilitli) | `241` satır (`2/21` tablo; `61` DFO reddedildi) |
| **Heyelan** | `AFET360/.local/landslide/` | `206,48 MiB` | `.tif` (17 Rize COG + SoilGrids), `.geojson` (yamaç birimleri), `.shp`, `.json` | `1.236` satır (`6/24` tablo) |
| **Orman Yangını** | `AFET360` (Muğla DEM/VIIRS), `Wildfire-Dataset`, Kaggle/Drive | `~1.205 MiB` yerel + Kaggle 8.189 VIIRS çifti | `.tif` (Muğla GLO-30 COG), `.nc`, `.zip` (feature bundle), Kaggle parquet/json | İzole (PR #69 & WF-DATASET-R2; müdahale yok) |

---

## 2. Kayıtlı 39 Bilimsel Artifact'ın Bağımsız SHA-256 ve Durum Denetimi

`scripts/model00_readiness_audit.py` ile `default_local_artifact_specs()` üzerindeki **39 kayıtlı artifact** diskte tek tek streaming SHA-256 ile doğrulanmıştır (`VERIFIED: 7`, `DISCOVERED_UNVERIFIED: 27`, `SUPERSEDED_EXCLUDED: 2`, `LICENSE_BLOCKED: 1`, `ARTIFACT_NOT_FOUND: 2`).

| Afet | Artifact ID | Revizyon | Boyut (B) | Beklenen SHA-256 | Hesaplanan SHA-256 (İlk 16) | Kaynak & Lisans | Zamansal / Coğrafi Kapsam | Durum | Eğitimde Kullanım |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| **Kuraklık** | `drought_spi_national_v2` | V2 (Aktif) | 27.872 | Manifest dışı | `0aa55ca4d3a32f66` | ERA5-Land CC-BY-4.0 | 1991–2025 · 81 il `0,10°` | `DISCOVERED_UNVERIFIED` | **EVET** (NPZ ile) |
| **Kuraklık** | `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` *(disk keşfi)* | V2 (Aktif) | 76.914.129 | `2a6ab492c8c35905...` (DR10) | DR10 doğrulamalı | ERA5-Land CC-BY-4.0 | 1989–2025 · 8.258 hücre | `VERIFIED_ON_DISK` | **EVET** |
| **Kuraklık** | `era5_land_prcp_1991_2020_v2_fitted_parameters.npz` *(disk keşfi)* | V2 (Aktif) | 9.175.040 | Manifest eklenecek | Diskte mevcut | ERA5-Land CC-BY-4.0 | 1991–2020 · 8.258 hücre | `DISCOVERED_UNVERIFIED` | **EVET** (ref fit) |
| **Kuraklık** | `drought_spi_national_v2_params_npz` *(eski yol)* | V2 | 0 | Yok | — | ERA5-Land CC-BY-4.0 | Kayıt yolu yanlış | `ARTIFACT_NOT_FOUND` | **HAYIR** (yol hatası) |
| **Kuraklık** | `drought_spi_national_v1_superseded` | V1 | 56.571 | Yok | `1192d76a74a12f4c` | ERA5-Land CC-BY-4.0 | 1991–2025 (ECMWF 00Z hatalı) | `SUPERSEDED_EXCLUDED` | **YASAK** |
| **Kuraklık** | `drought_spei_national_v2` + `spei_v2.npz` (`72,54 MiB`) | V2 (Aktif) | 17.169 | `52b6c33b2055bc6c...` (NPZ) | `191ad7aaec62c313` (JSON) | ERA5-Land CC-BY-4.0 | 1989–2025 · 8.258 hücre | `VERIFIED_ON_DISK` (NPZ) | **EVET** |
| **Kuraklık** | `drought_ssmi_national_v2` + `ssmi_v2.npz` (`8,41 MiB`) | V2 (Aktif) | 14.274 | `6353702ac73270f3...` (NPZ) | `d81583f16adf4ce1` (JSON) | ERA5-Land CC-BY-4.0 | 1989–2025 · 8.225 ortak hücre | `VERIFIED_ON_DISK` (NPZ) | **EVET** |
| **Kuraklık** | `drought_dr5_modis_vegetation_summary` | DR5R-V1 | 67.936 | Manifest dışı | `f6c54d2af70d5b6e` | NASA MODIS / WorldCover | 2001–2020 · 5 pilot bölge | `DISCOVERED_UNVERIFIED` | **PİLOT ONLY** |
| **Kuraklık** | `drought_sri_national_v3` + `sri_v3.npz` (`75,11 MiB`) | V3 (Aktif) | 38.139 | `85608587fa6c3048...` (NPZ) | `007df3c051ea53cd` (JSON) | ERA5-Land CC-BY-4.0 | 1991–2025 · 8.258 hücre | `VERIFIED_ON_DISK` (NPZ) | **EVET** |
| **Kuraklık** | `drought_compound_v2` | V2 (Aktif) | 19.830 | Manifest dışı | Disk doğrulandı | ERA5-Land CC-BY-4.0 | 1991–2025 · 420 ay | `DISCOVERED_UNVERIFIED` | **EVET** |
| **Kuraklık** | `drought_dr8_historical_agri_ledger` | DR8R-V1 | 17.422 | `49b4f8ba16b2fe11...` | DR10 doğrulamalı | World Bank WDI CC-BY-4.0 | 1991–2024 · Ulusal 34 yıl | `VERIFIED_ON_DISK` | **KEŞİFSEL** (il yok) |
| **Çığ** | `avalanche_av1r..av8r` (7 aktif JSON) | `av1r..av8r.v2` | 7 dosya | 7/7 AV-9 manifest SHA-256 | **7/7 EŞLEŞTİ** | Copernicus / CC-BY / ODbL | 6 dağlık pilot (%14,48 TR) | **`VERIFIED`** | **PİLOT PRA ONLY** |
| **Çığ** | `avalanche_av1_terrain_v1_superseded` | AV1-V1 | Mevcut | Yok | Hesaplandı | Copernicus Open | Pilot AOI (eski) | `SUPERSEDED_EXCLUDED` | **YASAK** |
| **Tsunami** | `tsunami_ts1r_hardening_summary` + 51 GLO-30 DEM | TS1R-V1 | 30/30 TS9 | TS-9 manifest doğrulamalı | 30/30 eşleşti | GEBCO / EMODnet / Copernicus | 28 kıyı ili · 4 deniz | `VERIFIED` (TS-9) | **FİZİKSEL PİLOT** |
| **Tsunami** | `tsunami_ts2_sea_level_stations`, `ts3_fault`, `ts4_prop` | TS2..TS4-V1 | Mevcut | TS-9 manifest doğrulamalı | Disk doğrulandı | IOC / USGS / Open Research | 131 ist., 273 olay, 5 pilot | `DISCOVERED_UNVERIFIED` | **FİZİKSEL PİLOT** |
| **Meteoroloji** | `meteorology_met1_pilot_summary`, `met3r_ghcn_qa_audit` | MET1/3R-V1 | Mevcut | Manifest dışı | Disk doğrulandı | NOAA GHCN/ISD Public Domain | 1961–2025 · 59 GHCN / 7 ISD | `DISCOVERED_UNVERIFIED` | **KISMİ** (9/177 WMO) |
| **Meteoroloji** | `meteorology_met8_nwp_ensemble_pilot`, `met9_verif` | MET8/9-V1 | 464 GRIB2 | Manifest dışı | Disk doğrulandı | NOAA GFS/GEFS Public Domain | 16 GFS / 8 GEFS gün (2023–24) | `DISCOVERED_UNVERIFIED` | **YETERSİZ GÜN** |
| **Sel** | `flood_fl1_national_geography_summary`, `hydrobasins_l6` | FL1-V1 | Mevcut | Manifest dışı | Disk doğrulandı | HydroSHEDS / Copernicus / OSM | Statik 81 il · 239 havza | `DISCOVERED_UNVERIFIED` | **STATİK REFERANS** |
| **Sel** | `flood_fl2_cems_emdat_catalog` | FL2B-V1 | Mevcut | Manifest dışı | Disk doğrulandı | CEMS CC-BY-4.0 | 2 onaylı Türkiye olayı | `DISCOVERED_UNVERIFIED` | **YETERSİZ (n=2)** |
| **Sel** | `flood_fl2_dfo_global_quarantined` | DFO-2026 | Mevcut | Yok | Hesaplandı | `LICENSE_REVIEW_REQUIRED` | 61 TR kaydı (karantina) | **`LICENSE_BLOCKED`** | **YASAK** |
| **Heyelan** | `landslide_ls3_rize_pipeline_manifest`, `enrichment`, `slope_units` | LS3-RIZE-V1 | 29,7 KB / 2,3 MB / 28,36 MB | Manifest dışı | Disk doğrulandı | Copernicus GLO-30 / Zenodo CC-BY-4.0 | Rize/EBS 1.211 iz · 17 COG | `DISCOVERED_UNVERIFIED` | **PİLOT EVET** |
| **Heyelan** | `landslide_ls4_meteorological_triggers_manifest` | LS4-V1 | 21.581 | Manifest dışı | `b514d1b0d78ec854` | Open-Meteo ERA5 CC-BY-4.0 | 2015–2020 · 5 epizot | `DISCOVERED_UNVERIFIED` | **YETERSİZ (n=5)** |
| **Heyelan** | `landslide_ls3_terrain_summary` *(eski yol)* | LS3R-V1 | 0 | Yok | — | Copernicus | Diskte yok | `ARTIFACT_NOT_FOUND` | **HAYIR** |
| **Deprem** | `earthquake_eshm20_numerical_bundle` + 8 COG | ESHM20-v2021 | 2.792.357 | Manifest dışı | `b198e9f25eb7d7c0` | EFEHR ESHM20 CC-BY-4.0 | Statik PSHA (252 eğri) | `DISCOVERED_UNVERIFIED` | **PİLOT EVET** |
| **Deprem** | `earthquake_gem_gaf_active_faults` | GEM-GAF-V1 | 10.622.730 | Manifest dışı | `37babb516edfac22` | GEM GAF CC-BY-SA-4.0 | 215 aktif fay | `DISCOVERED_UNVERIFIED` | **EVET** |
| **Deprem** | `earthquake_eq2_aegean_provider_records` | eq2-aegean-v1 | 24.742.568 | Manifest dışı | `77f4fdd507f5a0e0` | USGS / EMSC / ISC | 103.832 kanonik olay | `DISCOVERED_UNVERIFIED` | **EVET** |
| **Orman Yangını** | Kaggle 8.189 VIIRS çifti (PR #69) + Muğla Feature Bundle | WF-ARCHIVE | 8.189 çift + 4,32 MiB | Bağımsız Kaggle SHA-256 | 8.184 PASS, 5 eski pilot journal eksik, 0 bozuk | NASA VIIRS / Copernicus | Muğla 2021–2025 · 229/813 hücre | `PENDING_WF_DATASET_R2` | **WF-R2 BEKLER** |

---

## 3. Superseded ve Sentetik Dışlama Doğrulaması

1. **ECMWF 00:00 UTC Veri Hatası Onarımı Doğrulandı:** `drought2r_recomputed_spi_v2_summary.json` içinde V1'in hatalı `2022-08..2025-12` (`41` ay, `-4,7534`) epizodu `SUPERSEDED_BY_DATA_REPAIR` olarak işaretlenmiş; aktif `SPI V2`, `SPEI V2`, `SSMI V2`, `SRI V3` ve `Compound V2` tamamen onarılmış girdilerle üretilmiştir.
2. **Dışlanan Superseded Dosyalar:** `era5_land_turkiye_spi_1_3_6_9_12_24_1989_2025.npz` (V1), `era5_land_spei_fao56_approx_1991_2020_v1_params.npz`, `era5_land_ssmi_rootzone_1991_2020_v1_params.npz`, `drought2_national_spi_summary.json`, `av1_terrain_summary.json` (V1) aktif eğitim havuzuna **alınmamıştır**.
3. **Dışlanan Sentetik Dosyalar:** `AFET360-WildfireML/.local/research/wildfire_ml_prep/synthetic/` altındaki tüm sentetik değerlendirme çıktıları ve `.local/pytest_tmp/` geçici test dosyaları gerçek envantere **alınmamıştır**.
4. **Kayıt Defteri İyileştirme Önerisi (MODEL-01):** `DISCOVERED_UNVERIFIED` durumundaki 27 aktif dosyanın bağımsız manifest SHA-256 özetleri MODEL-01 öncesinde sabitlenmeli ve `drought_spi_national_v2_params_npz` dosya yolu düzeltilmelidir.
