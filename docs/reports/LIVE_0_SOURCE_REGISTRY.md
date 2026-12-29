# AFET360 — LIVE-0 Ortak Canlı Veri Kaynak Sicili (8 Afet · 29 Kaynak)

**Tarih:** 29 Aralık 2026  
**Kaynak Kod:** `apps/api/afet360_api/live/source_registry.py` (`LIVE_SOURCE_REGISTRY`)  
**Temel İlke:** Bir kaynağın bu sicilde listelenmesi edinim izni anlamına gelmez (`listing != permission`). Kısıtlı, kurumsal izin veya kimlik doğrulama gerektiren ya da resmî uyarı kanalı olan tüm kaynaklar fail-closed (`ingestion_permitted=False`) tutulur.

| Afet Modülü | Kaynak ID | Sağlayıcı / Ürün | Lisans / Koşul | Erişim Statüsü | Auth | İzin (`ingestion_permitted`) | Veri Rolü |
| --- | --- | --- | --- | --- | :---: | :---: | --- |
| **Earthquake** | `eq_afad_catalog` | AFAD Deprem Kataloğu API | AFAD Kurumsal Koşullar (yeniden dağıtım incelemesi) | `LICENSE_REVIEW_REQUIRED` | Hayır | **HAYIR** | `LIVE_EVENT_DETECTION` |
| **Earthquake** | `eq_koeri_kandilli` | BÜ KRDAE Kandilli Rasathanesi | Kurumsal akademik izin gerekli | `RESTRICTED_INSTITUTIONAL` | Hayır | **HAYIR** | `LIVE_EVENT_DETECTION` |
| **Earthquake** | `eq_usgs_comcat` | USGS ComCat FDSNWS GeoJSON | US Public Domain | `APPROVED_OPEN` | Hayır | **EVET** *(Pilot 1)* | `LIVE_EVENT_DETECTION` |
| **Meteorology** | `met_mgm_official` | MGM Resmî İstasyon & Uyarı | MGM Kurumsal İzin + Resmî Uyarı Kanalı | `RESTRICTED_INSTITUTIONAL` | Evet | **HAYIR** | `LIVE_OBSERVATION` |
| **Meteorology** | `met_noaa_gfs` | NOAA GFS 0.25° (AWS Open Data) | US Public Domain | `APPROVED_OPEN` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Meteorology** | `met_noaa_gefs` | NOAA GEFS 0.50° 31-Üye Ensemble | US Public Domain | `APPROVED_OPEN` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Meteorology** | `met_ecmwf_open_data` | ECMWF Open Data IFS 0.25° | CC-BY-4.0 | `APPROVED_OPEN` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Meteorology** | `met_open_meteo_forecast` | Open-Meteo Hourly Forecast | CC-BY-4.0 (Ticari olmayan araştırma) | `RESEARCH_ONLY` | Hayır | **EVET** *(Pilot 2)* | `OPERATIONAL_FORECAST` |
| **Meteorology** | `met_noaa_ghcn_isd` | NOAA GHCN-Daily & ISD | US Public Domain | `APPROVED_OPEN` | Hayır | **EVET** | `LIVE_OBSERVATION` |
| **Flood** | `fl_glofas_ewds` | Copernicus EMS GloFAS v4 | Copernicus EWDS Hesap & Koşul | `AUTH_AND_TERMS_REQUIRED` | Evet | **HAYIR** | `OPERATIONAL_FORECAST` |
| **Flood** | `fl_nasa_gpm_imerg` | NASA GPM IMERG Early/Late | NASA Earthdata Login | `AUTH_REQUIRED` | Evet | **HAYIR** | `LIVE_OBSERVATION` |
| **Flood** | `fl_noaa_ecmwf_precip` | NOAA/ECMWF Yağış Girdileri | US Public Domain / CC-BY-4.0 | `APPROVED_OPEN` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Flood** | `fl_dsi_hydrometry` | DSİ AGİ & Baraj Verileri | Kurumsal izin gerekli | `RESTRICTED_INSTITUTIONAL` | Evet | **HAYIR** | `LIVE_OBSERVATION` |
| **Landslide** | `ls_precip_nwp_open` | Open-Meteo / GFS Yağış Girdisi | CC-BY-4.0 (Araştırma) | `RESEARCH_ONLY` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Landslide** | `ls_soil_moisture_era5l` | ERA5-Land Toprak Nemi (`swvl1..4`) | Copernicus CDS Anahtar & Koşul | `AUTH_AND_TERMS_REQUIRED` | Evet | **HAYIR** | `REANALYSIS_HISTORICAL` |
| **Landslide** | `ls_snowmelt_era5l` | ERA5-Land Kar Erimesi (`smlt`) | Copernicus CDS Anahtar & Koşul | `AUTH_AND_TERMS_REQUIRED` | Evet | **HAYIR** | `REANALYSIS_HISTORICAL` |
| **Landslide** | `ls_static_terrain_glo30` | Copernicus DEM GLO-30 (Yerel) | Copernicus DEM Open | `APPROVED_OPEN` | Hayır | **HAYIR** *(Statik)* | `STATIC_REFERENCE` |
| **Drought** | `dr_era5_land_monthly` | ERA5-Land Aylık Güncellemeler | Copernicus CDS Anahtar & Koşul | `AUTH_AND_TERMS_REQUIRED` | Evet | **HAYIR** | `REANALYSIS_HISTORICAL` |
| **Drought** | `dr_modis_mpc_vegetation` | Terra MODIS C6.1 STAC (MPC) | NASA Open / CC0 STAC | `APPROVED_OPEN` | Hayır | **EVET** | `LIVE_OBSERVATION` |
| **Drought** | `dr_soil_moisture_smap` | NASA SMAP & ESA CCI Toprak Nemi | Earthdata / ESA CCI Koşulları | `AUTH_REQUIRED` | Evet | **HAYIR** | `LIVE_OBSERVATION` |
| **Drought** | `dr_seasonal_c3s` | C3S Mevsimsel Tahminler | Copernicus CDS Anahtar & Koşul | `AUTH_AND_TERMS_REQUIRED` | Evet | **HAYIR** | `OPERATIONAL_FORECAST` |
| **Avalanche** | `av_snow_cover_modis_s2` | MODIS / Sentinel-2 L2A Kar Örtüsü | Copernicus / NASA Open | `APPROVED_OPEN` | Hayır | **EVET** | `LIVE_OBSERVATION` |
| **Avalanche** | `av_nwp_snow_temp_wind` | GFS / Open-Meteo Kar, Sıcaklık, Rüzgâr | CC-BY-4.0 (Araştırma) | `RESEARCH_ONLY` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |
| **Avalanche** | `av_mgm_high_altitude_aws` | MGM Yüksek İrtifa Kar Gözlemleri | MGM Kurumsal İzin | `RESTRICTED_INSTITUTIONAL` | Evet | **HAYIR** | `LIVE_OBSERVATION` |
| **Tsunami** | `ts_usgs_seismic_triggers` | USGS Offshore Sismik Tetikleyici | US Public Domain | `APPROVED_OPEN` | Hayır | **EVET** | `LIVE_EVENT_DETECTION` |
| **Tsunami** | `ts_ioc_slsmf_stations` | IOC UNESCO SLSMF Mareograf | IOC UNESCO Open Research | `APPROVED_OPEN` | Hayır | **EVET** *(Pilot 3)* | `LIVE_OBSERVATION` |
| **Tsunami** | `ts_koeri_neamtws_bulletins` | KOERI / UNESCO NEAMTWS Bülten | Resmî Uyarı Kanalı Yasak | `OFFICIAL_WARNING_PROHIBITED` | Evet | **HAYIR** | `LIVE_EVENT_DETECTION` |
| **Wildfire** | `wf_nasa_firms_viirs_nrt` | NASA FIRMS VIIRS NRT | NASA Open (`MAP_KEY` gerekli) | `AUTH_REQUIRED` | Evet | **HAYIR** | `LIVE_EVENT_DETECTION` |
| **Wildfire** | `wf_modis_active_fire` | NASA FIRMS MODIS C6.1 NRT | NASA Open (`MAP_KEY` gerekli) | `AUTH_REQUIRED` | Evet | **HAYIR** | `LIVE_EVENT_DETECTION` |
| **Wildfire** | `wf_fire_weather_open_meteo` | Open-Meteo Yangın Havası Girdisi | CC-BY-4.0 (Araştırma) | `RESEARCH_ONLY` | Hayır | **EVET** | `OPERATIONAL_FORECAST` |

**Özet:** Toplam **29** kaynak (`14` açık/araştırma izinli, `15` fail-closed kısıtlı/kimlik doğrulamalı/statik). Wildfire tarihsel Kaggle/Drive/Earthdata hattı tamamen izoledir.
