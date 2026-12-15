# AFET360 — Sel ve Taşkın Bilimsel Veri Kaynak Sicili

**Sürüm:** 1.0 (Phase FL-0)  
**Son Doğrulama:** `2026-12-12T14:31:35Z` (29 sınırlı metadata/API probu, toplam `124.995 B` = `122,07 KiB`)  
**Makine-Okunur Sicil:** [flood_data_source_registry.json](contracts/flood_data_source_registry.json) · [JSON Schema](contracts/flood_data_source_registry.schema.json)

---

## 1. İzinli Doğrulama Statüleri

- `VERIFIED_AVAILABLE`: Anonim veya doğrudan veri/metadata API yanıtı HTTP 200 ve TLS doğrulamasıyla (veya açıkça belgelenmiş HTTP istisnasıyla) teyit edilmiş kaynak.
- `VERIFIED_METADATA_ONLY`: Portal veya katalog metadata yanıtı doğrulandı; gerçek veri dosyası/API erişimi henüz indirilmedi veya ek adım gerektiriyor.
- `AUTH_REQUIRED`: Katalog/metadata doğrulandı ancak veri indirmek için hesap, API anahtarı veya OAuth oturumu gerekiyor.
- `RESTRICTED`: Kurumsal protokol, resmî izin veya kapalı erişim gerektiren kaynak.
- `LICENSE_REVIEW_REQUIRED`: Erişim mevcut ancak yeniden dağıtım veya ticari/akademik lisans incelemesi tamamlanmamış.
- `UNAVAILABLE`: Prob sırasında HTTP 404 veya TLS/bağlantı hatası veren kaynak (TLS doğrulaması asla kapatılmaz).
- `UNVERIFIED`: Henüz problanmamış aday.

> **Kural:** Bir web sitesinin yalnızca açılması kaynağı `VERIFIED_AVAILABLE` yapmaz. Hiçbir kimlik bilgisi veya token depoya gömülmez.

---

## 2. Ulusal ve Küresel Veri Kaynakları Özet Tablosu

| `source_id` | Sağlayıcı | Veri Seti | Çözünürlük (Mekânsal / Zamansal) | Lisans | Kimlik | `as_of_eligibility` | Doğrulama Statüsü |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `tr_afad_flood_archive` | AFAD | TABB / Ulusal Afet Arşivi | Olay / İl-İlçe | Kurumsal (Açık İnceleme) | Evet / Portal | `false` | `UNAVAILABLE` *(TLS issuer hatası)* |
| `tr_mgm_observations` | MGM | Meteoroloji Yağış & Radar | İstasyon / Saatlik–Dakikalık | Kurumsal / Kısıtlı | Evet (Kurumsal) | `false` | `RESTRICTED` |
| `tr_dsi_agi_discharge` | DSİ | Akım Gözlem Yıllıkları (AGİ) | İstasyon / Günlük–Aylık | Kurumsal / Kısıtlı | Kurumsal / PDF | `false` | `RESTRICTED` |
| `tr_sygm_flood_plans` | SYGM | 25 Havza Taşkın Yönetim Planları | Havza / Plan Dönemi | Resmî Kamu Raporu | Portal / Kısıtlı CBS | `false` | `VERIFIED_METADATA_ONLY` |
| `tr_hgm_boundaries` | HGM | Ulusal İdari Sınırlar | Vektör | Resmî Kamu | Portal | `false` | `VERIFIED_METADATA_ONLY` |
| `open_meteo_era5_archive` | Open-Meteo | Historical Weather (ERA5/ERA5-Land) | ~9–25 km / Saatlik–Günlük | CC BY 4.0 (Akademik/Açık) | Hayır (Kota var) | `false` *(Reanaliz)* | `VERIFIED_AVAILABLE` |
| `open_meteo_glofas_flood` | Open-Meteo | Flood API (GloFAS v4 Proxy) | 0,05° (~5 km) / Günlük | CC BY 4.0 / Copernicus | Hayır (Kota var) | `false` *(Yayın kanıtı yok)* | `VERIFIED_AVAILABLE` |
| `cds_era5_land` | Copernicus CDS | ERA5-Land Hourly (1950–günümüz) | 0,1° (~9 km) / Saatlik | Copernicus Licence | Evet (`CDSAPI`) | `false` *(Reanaliz)* | `AUTH_REQUIRED` |
| `ewds_glofas_historical` | Copernicus EWDS | GloFAS v4 Historical & Forecast | 0,05° (~5 km) / Günlük | Copernicus Licence | Evet (`CDS/EWDS`) | `conditional` *(Forecast issue kanıtıyla)* | `AUTH_REQUIRED` |
| `noaa_gfs_025_aws` | NOAA / AWS Open Data | GFS 0.25° GRIB2 (2021–günümüz) | 0,25° / 3–6 saatlik | Public Domain (US Gov) | Hayır | `conditional` *(S3 timestamp var, strict=0)* | `VERIFIED_AVAILABLE` |
| `ecmwf_open_data` | ECMWF | IFS Open Data Forecasts | 0,25° / 3–6 saatlik | CC BY 4.0 | Hayır | `false` *(TLS chain hatası)* | `UNAVAILABLE` *(TLS chain hatası)* |
| `nasa_gpm_imerg_v07` | NASA GES DISC | GPM IMERG v07 (Half-Hourly) | 0,1° / 30 dk | NASA Open Data | Evet (`Earthdata`) | `false` | `AUTH_REQUIRED` |
| `ucsb_chirps` | UCSB CHC | CHIRPS Yağış Arşivi | 0,05° / Günlük | Public Domain | Hayır | `false` | `UNAVAILABLE` *(Eski URL 404)* |
| `hydrosheds_basins_rivers` | WWF / HydroSHEDS | HydroBASINS v1c & HydroRIVERS v10 | 15s (~500 m) / Statik | HydroSHEDS Licence (Akademik) | Hayır | `not_applicable` | `LICENSE_REVIEW_REQUIRED` |
| `merit_hydro_v1` | U. Tokyo (Yamazaki) | MERIT Hydro v1.0.1 | 3s (~90 m) / Statik | CC BY-NC 4.0 / ODbL | Evet (Kayıt) | `not_applicable` | `LICENSE_REVIEW_REQUIRED` *(HTTP-only)* |
| `efas_copernicus` | Copernicus EFAS | European Flood Awareness System | 1 arcmin / 6 saat–Günlük | Copernicus Licence | Evet (EWDS / Kısıtlı TR) | `false` | `AUTH_REQUIRED` |
| `grdc_discharge` | GRDC (BfG) | Global Runoff Data Centre | İstasyon / Günlük | GRDC Data Policy (Kısıtlı) | Evet (Başvuru) | `false` | `UNAVAILABLE` *(TLS + Kısıtlı)* |
| `cdse_sentinel1_stac` | Copernicus CDSE | Sentinel-1 GRD & Sentinel-2 L2A | 10 m / 6–12 gün | Copernicus Open | Evet (CDSE OAuth) | `conditional` | `AUTH_REQUIRED` |
| `mpc_stac_catalog` | Microsoft Planetary Computer | S1-RTC, S2, Landsat, DEM, JRC GSW | 10–30 m / Çoklu | Kaynak Bazlı | Hayır (SAS Token API) | `conditional` | `VERIFIED_AVAILABLE` |
| `cems_rapid_mapping` | Copernicus EMS | Rapid Mapping Flood Activations | Olay Vektör / Olay Bazlı | Copernicus Licence | Hayır (Portal) | `false` *(Post-event)* | `VERIFIED_METADATA_ONLY` |
| `cems_gfm` | Copernicus GFM | Global Flood Monitoring (S1) | 20 m / Sentinel-1 Geçişi | Copernicus Licence | Evet (API/Portal) | `conditional` | `VERIFIED_METADATA_ONLY` |
| `jrc_global_surface_water` | EC JRC | Global Surface Water (1984–2021) | 30 m / Aylık–Statik | Copernicus / JRC Open | Hayır | `not_applicable` | `VERIFIED_METADATA_ONLY` |
| `global_flood_database` | Cloud to Street / DFO | Global Flood Database v1 (2000–2018) | 250 m (MODIS) / Olay Bazlı | CC BY-NC 4.0 | Hayır (GEE/Portal) | `false` *(Post-event)* | `VERIFIED_METADATA_ONLY` |
| `copernicus_dem_glo30` | Copernicus / AWS | DEM GLO-30 COG | 30 m / Statik | Copernicus DEM Licence | Hayır | `not_applicable` | `VERIFIED_AVAILABLE` |
| `esa_worldcover_2021` | ESA / AWS | WorldCover 10m v200 (2021) | 10 m / Statik | CC BY 4.0 | Hayır | `not_applicable` | `VERIFIED_AVAILABLE` |
| `isric_soilgrids_v2` | ISRIC | SoilGrids 2.0 (Kil/Kum/Silt/pH) | 250 m / Statik | CC BY 4.0 | Hayır | `not_applicable` | `VERIFIED_AVAILABLE` |
| `osm_geofabrik_turkey` | OSM / Geofabrik | Türkiye OSM PBF (`626,1 MiB`) | Vektör / Günlük | ODbL 1.0 | Hayır | `not_applicable` | `VERIFIED_AVAILABLE` |
| `worldpop_turkey` | WorldPop | Türkiye Nüfus Yoğunluğu (100 m) | 100 m / Yıllık | CC BY 4.0 | Hayır | `not_applicable` | `VERIFIED_AVAILABLE` |
| `jrc_ghsl` | EC JRC | Global Human Settlement Layer | 10–100 m / Çoklu Dönem | CC BY 4.0 | Hayır | `not_applicable` | `VERIFIED_METADATA_ONLY` |

---

## 3. Bilimsel ve Hukuki Notlar

1. **Reanaliz vs. Tarihsel Tahmin Ayrımı:** `open_meteo_era5_archive`, `cds_era5_land` ve `ewds_glofas_historical` geriye dönük reanalizdir; kesinlikle operasyonel tarihsel tahmin olarak etiketlenmez (`as_of_eligible = false`).
2. **Lisans İncelemesi Gerekenler:** `merit_hydro_v1` ticari olmayan (`CC BY-NC 4.0`) lisans taşır ve `http://` üzerinden sunulur; bu nedenle akademik araştırma kapsamı dışına (ticari üretim) lisans onayı olmadan taşınmaz. `hydrosheds_basins_rivers` akademik kullanım için açıktır ancak yeniden dağıtım sınırları FL-1 öncesi teyit edilmelidir.
3. **Tüm 29 kaynağın ayrıntılı şema uyumlu kayıtları** [flood_data_source_registry.json](contracts/flood_data_source_registry.json) dosyasındadır.


## FL-2C Kaynak Sicili ve Lisans Düzeltmesi (2026-12-15)
- `dfo_global_flood_records_2026` (Version DOI `10.5281/zenodo.19288171`, Concept DOI `10.5281/zenodo.19288170`, v0.9.0): Zenodo API `cc-by-4.0` ile paket içi `LICENSE.txt`/`CITATION.cff` (`CC0 1.0 Universal`) çelişkisi nedeniyle fail-closed **`LICENSE_REVIEW_REQUIRED`**, `production_ingest_allowed = False`.
- `dfo_global_flood_db` (Global Flood Database v1, MODIS 250 m, 2000–2018): **`CC BY-NC 4.0`**, Google Earth Engine **`AUTH_REQUIRED`**, `production_ingest_allowed = False`.
- `cems_rapid_mapping`: **`READY_FOR_APPROVED_INGESTION`**, `production_ingest_allowed = True` (yalnız kamu aktivasyonları; `sensitive=true` dışlanır; `eventTime` ile `activationTime` ayrıdır).
