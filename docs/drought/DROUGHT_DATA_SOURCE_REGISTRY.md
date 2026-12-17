# AFET360 Kuraklık Modülü — Fail-Closed Veri Kaynak Sicili (30 Kaynak, A–E Kategorileri)

**Kod Referansı:** `apps/api/afet360_api/drought/source_registry.py` (`DROUGHT_SOURCE_REGISTRY`, `is_source_eligible_for_acquisition`)  
**Politika:** Lisansı doğrulanmamış, erişim izni alınmamış veya ticari/yeniden dağıtım kısıtı bulunan hiçbir kaynak otomatik/üretim çekimine alınmaz (**fail-closed**). DROUGHT-0 aşamasında büyük raster/uydu/CDS/SMAP/MODIS/GRACE indirmesi **YAPILMAMIŞTIR (`0 B` dış veri transferi)**.

## Kategori Özeti

| Kategori | Kaynaklar (`source_id`) | Türkiye Kapsam & Lisans Özeti |
|---|---|---|
| **A. Meteorolojik (9)** | `era5_single_levels_daily`, `era5_land`, `noaa_ghcn_daily`, `noaa_isd_global_hourly`, `ucsb_chirps_v2`, `dwd_gpcc`, `nasa_gpm_imerg`, `eca_d_e_obs`, `mgm_official_turkiye` | GHCN/ISD salt okunur yerel yeniden kullanım (`0 B`); ERA5/ERA5-Land C3S lisanslı (onay+anahtar gerekir); E-OBS doğu Türkiye'de seyrek istasyon + ticari kısıt (`production_ingestion_eligible=false`); MGM `BLOCKED_PERMISSION_REQUIRED`. |
| **B. Toprak Nemi (4)** | `era5_land_soil_moisture`, `esa_cci_soil_moisture`, `nasa_smap_l3_l4`, `copernicus_clms_ssm_swi` | ERA5-Land `0,10°` 4 katman (`0–289 cm`); ESA CCI/SMAP yüzey `0–5 cm` (SMAP 2015+, `<30` yıl); CLMS 1 km Avrupa SSM doğu Türkiye kapsamı koşullu (`covers_all_turkiye_verified=false`). |
| **C. Bitki Örtüsü & Tarımsal (6)** | `nasa_modis_ndvi_evi`, `nasa_modis_lst`, `copernicus_sentinel2`, `usgs_landsat_c2`, `copernicus_clms_vegetation`, `fao_asis` | MODIS C6.1 (`AppEEARS` ile DROUGHT-5'te hedefli çekim); CLMS CORINE 2018 (`211` yağışa bağlı vs `212` sulanan ayrımı!); FAO ASIS **`CC BY-NC-SA 3.0 IGO`** (ticari olmayan kısıt, `production_ingestion_eligible=false`). |
| **D. Hidrolojik (7)** | `nasa_grace_grace_fo`, `copernicus_glofas`, `wmo_grdc`, `dsi_streamflow_gauges`, `dsi_municipal_reservoirs`, `jrc_global_surface_water`, `nasa_cnes_swot`, `swe_era5_land_and_globsnow` | GloFAS v4.0 (`0,05°`, CEMS); JRC GSW (30 m yüzey alanı ≠ hacim); SWOT (2023+ kısa seri); GRACE (~300–400 km, TWS ≠ yeraltı suyu); GlobSnow dağlık Doğu Anadolu/Torosları maskeler; **GRDC, DSİ AGİ ve Barajlar `BLOCKED_PERMISSION_REQUIRED`**. |
| **E. İzleme & Tahmin (3)** | `jrc_edo_gdo`, `edo_combined_drought_indicator`, `ecmwf_seas5_c3s_seasonal` | EDO/GDO ve CDI (Cammalleri et al. 2021) EC JRC CEMS açık yeniden kullanım — ancak EDO doğu Türkiye sınırı koşullu ve CDI "Watch/Warning/Alert" sınıfları resmî MGM beyanı değildir; SEAS5 (`1,0°`) DROUGHT-9'a erteli. |

Tüm 28 kaynağın ayrıntılı sağlayıcı, sürüm, çözünürlük, lisans, API şartı, kimlik doğrulama, QC ve eksik-veri kuralları `GET /api/v1/drought/sources` endpoint'inden okunabilir.
