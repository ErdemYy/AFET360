# AFET360 DROUGHT-0 — Kuraklık Veri Kaynağı Fizibilite ve Lisans Raporu

**Kayıtlı Kaynak Sayısı:** **30** (`apps/api/afet360_api/drought/source_registry.py`)  
**Yeni Dış İndirme:** **`0 B`** (DROUGHT-0 aşamasında erişim/lisans doğrulanmadan download yapılmamıştır).

## Erişim ve Lisans Dağılımı

- **Salt Okunur Yerel Yeniden Kullanım (`REUSE_LOCAL_READONLY_ONLY`, 2 kaynak):** `noaa_ghcn_daily` (59 istasyon), `noaa_isd_global_hourly` (7 istasyon pilotu).
- **Kontrollü Onay + Kimlik Doğrulama ile Uygun (`ALLOWED_AFTER_USER_APPROVAL_AND_AUTH`, 22 kaynak):** `era5_single_levels_daily`, `era5_land`, `era5_land_soil_moisture`, `ucsb_chirps_v2`, `dwd_gpcc`, `nasa_gpm_imerg`, `esa_cci_soil_moisture`, `nasa_smap_l3_l4`, `copernicus_clms_ssm_swi`, `nasa_modis_ndvi_evi`, `nasa_modis_lst`, `copernicus_sentinel2`, `usgs_landsat_c2`, `copernicus_clms_vegetation`, `nasa_grace_grace_fo`, `copernicus_glofas`, `jrc_global_surface_water`, `nasa_cnes_swot`, `swe_era5_land_and_globsnow`, `jrc_edo_gdo`, `edo_combined_drought_indicator`, `ecmwf_seas5_c3s_seasonal` (not: `eca_d_e_obs`, `fao_asis` ve `ecmwf_seas5_c3s_seasonal` ticari/kapsam/faz kısıtı nedeniyle `production_ingestion_eligible=false` korunur).
- **Fail-Closed Engelli (`BLOCKED_PERMISSION_REQUIRED`, 4 kaynak):** `mgm_official_turkiye`, `wmo_grdc`, `dsi_streamflow_gauges`, `dsi_municipal_reservoirs`.
- **Türkiye Tam Kapsamı Doğrulanmamış / Koşullu Ürünler:** `eca_d_e_obs` (doğu Türkiye istasyon seyrekliği), `copernicus_clms_ssm_swi` (1 km Avrupa sınırı), `jrc_edo_gdo` & `edo_combined_drought_indicator` (EDO doğu sınırı vs GDO), `swe_era5_land_and_globsnow` (GlobSnow dağlık alanları maskeler), `noaa_ghcn_daily` (54/81 il), `noaa_isd_global_hourly` (7 istasyon).
- **Hazır İndeks Upstream İncelemesi (CDI & FAO ASIS):** CDI (`Cammalleri et al. 2021`, EC JRC CEMS açık yeniden kullanım) "Watch/Warning/Alert" sınıfları resmî MGM ilanı değildir; FAO ASIS **`CC BY-NC-SA 3.0 IGO`** ticari olmayan lisans kısıtı taşır.
