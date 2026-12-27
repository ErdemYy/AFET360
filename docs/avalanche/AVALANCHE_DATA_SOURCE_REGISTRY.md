# AFET360 — Çığ Araştırma Modülü Veri Kaynağı Sicili (`AVALANCHE_DATA_SOURCE_REGISTRY`)

**Sürüm:** `av0.foundation.v1` · **Yönetişim İlkesi:** Fail-Closed (`BLOCKED_PERMISSION_REQUIRED` varsayılan koruma; açık erişim ile yeniden dağıtım yetkisi kesin olarak ayrı tutulur).

| `source_id` | Sağlayıcı / Ürün | Lisans (`data_license`) | Erişim Koşulu (`access_terms`) | Edinim İzni (`acquisition_permission`) | Yeniden Dağıtım Yetkisi | Zamansal Kapsam | Mekânsal Çözünürlük | Gözlem Gecikmesi | AV-0 Edinim Durumu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `afad_tabb_avalanche_inventory` | AFAD TABB Tarihsel Çığ Kayıtları | Kurumsal kamu portalı; toplu indirme/yeniden dağıtım açık lisanslı değil | Web incelemesi; toplu programatik çekim için yazılı kurum izni gerekir | `BLOCKED_PERMISSION_REQUIRED` | `REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION` | Çok on yıllık tarihsel (döneme göre değişken) | Yerleşim / ilçe / karayolu koridoru | Günler–aylar | `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED` |
| `mgm_snow_temp_wind_stations` | MGM Kar, Sıcaklık, Rüzgâr İstasyonları | Kurumsal ulusal meteoroloji arşivi (protokol/ücretli) | Yazılı kurumsal protokol gerekir; web bültenleri açık arşiv değildir | `BLOCKED_PERMISSION_REQUIRED` | `REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION` | Çok on yıllık (2.000 m üzeri seyrek) | Nokta istasyon (vadi/kent ağırlıklı) | Arşiv talebine bağlı | `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED` |
| `era5_single_levels_reanalysis` | ECMWF C3S ERA5 | Copernicus Ürünleri Lisansı (atıfla ücretsiz/açık) | Ücretsiz CDS hesabı + lisans onayı; kuyruk limitli | `PERMITTED_AFTER_ACCOUNT_AND_TERMS` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 1940–günümüz (saatlik/günlük) | `0,25°` (~25–28 km) | ~5 gün (ERA5T) / 2–3 ay | `PARTIAL_PILOT_REUSED_LOCAL` (MET-3 3/3 smoke) |
| `era5_land_reanalysis` | ECMWF C3S ERA5-Land | Copernicus Ürünleri Lisansı (atıfla ücretsiz/açık) | Ücretsiz CDS hesabı + lisans onayı (2022-09..2024-02 bilinen birikim hatası notuyla) | `PERMITTED_AFTER_ACCOUNT_AND_TERMS` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 1950–günümüz (DR-6R aylık 1989–2025 yeniden kullanım; saatlik AV-3/5) | `0,10°` (~9 km, 8.258 kara hücresi) | ~5 gün / 2–3 ay | `REUSED_READONLY_FROM_AFET360` (aylık klimatoloji) |
| `copernicus_dem_glo30` | ESA Copernicus DEM GLO-30 Public | Copernicus DEM Lisansı (atıfla ücretsiz/açık) | Anonim HTTPS (AWS Open Data / CDSE) | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | Statik referans (2011–2015 TanDEM-X) | `1 arcsec` (~30 m DSM) | Statik | `PARTIAL_PILOT_REUSED_LOCAL` (Muğla + Rize) |
| `afet360_landslide_terrain_archive` | AFET360 Heyelan LS-3 + Phase 3C DEM Arşivi | Copernicus DEM Lisansı (üst kaynaktan miras) | Yerel salt okunur yeniden kullanım (tekrar indirme 0 B) | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | Statik 30 m pilot paftaları | 30 m (GLO-30 + `EPSG:32635` COG) | Anlık yerel | `REUSED_READONLY_FROM_AFET360` |
| `modis_snow_cover_mod10a1` | NASA NSIDC `MOD10A1`/`MYD10A1` v061 | NASA Earth Science Open Data Policy | NASA Earthdata veya Planetary Computer STAC/SAS | `PERMITTED_AFTER_ACCOUNT_AND_TERMS` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 2000–günümüz (günlük) | 500 m (NDSI) | 1–3 gün | `NOT_ACQUIRED_AV0` |
| `sentinel_1_sar_grd` | ESA Copernicus Sentinel-1 C-Bant SAR GRD | Copernicus Açık Veri Bildirimi (atıfla açık) | CDSE / AWS / Planetary Computer | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 2014–günümüz (6–12 gün tekrar) | 10 m piksel (~20 m) | Saatler–1 gün | `NOT_ACQUIRED_AV0` |
| `sentinel_2_optical_l2a` | ESA Copernicus Sentinel-2 MSI L2A | Copernicus Açık Veri Bildirimi (atıfla açık) | CDSE / Planetary Computer / AWS | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 2015–günümüz (5 gün tekrar) | 10 m VNIR / 20 m SWIR | Saatler–1 gün | `NOT_ACQUIRED_AV0` |
| `esa_worldcover_10m` | ESA WorldCover 2021 v200 | `CC-BY-4.0` | Zenodo / ESA / Planetary Computer | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | 2020–2021 statik | 10 m | Statik | `PARTIAL_PILOT_REUSED_LOCAL` (DR-5 5 pafta) |
| `openstreetmap_infrastructure` | OpenStreetMap (Geofabrik / Overpass) | `ODbL 1.0` | Açık erişim; türev veritabanı yeniden dağıtımı ODbL Share-Alike gerektirir | `PERMITTED_WITH_SHAREALIKE_COMPLIANCE` | `REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE` | Sürekli güncel | Vektör (bina, yol, geçit, yerleşim) | Günlük | `NOT_ACQUIRED_AV0` |
| `academic_turkiye_avalanche_inventories` | Hakemli Türkiye Çığ Yayınları | Karma yayıncı lisansları (NHESS `CC-BY`; diğerleri telifli) | Okuma/atıf açık; telifli tablo/poligonların toplu aktarımı izin gerektirir | `BLOCKED_PERMISSION_REQUIRED` | `DERIVED_PRODUCTS_ONLY_CHECK_TERMS` | 1950'ler–2021 seçilmiş vakalar | Vaka patikası – il düzeyi | Yayın döngüsü | `METADATA_REVIEWED_NOT_INGESTED` |
| `noaa_ghcn_isd_turkiye_met_reuse` | NOAA NCEI GHCN-Daily (59) & ISD (7) | ABD Kamu Malı (Public Domain) | MET-1/MET-3/MET-7 yerel salt okunur yeniden kullanım | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | Çok on yıllık GHCN; 2023–2024 ISD | Nokta istasyon (54/81 il; vadi yanlılığı) | Yerel anlık | `REUSED_READONLY_FROM_AFET360` |
| `geoboundaries_tur_adm1_81_provinces` | geoBoundaries ADM1 TUR (81 İl) | `CC-BY-4.0` | MET-1 yerel salt okunur yeniden kullanım (`780.043,46 km²`) | `PERMITTED_WITH_ATTRIBUTION` | `REDISTRIBUTION_PERMITTED_WITH_ATTRIBUTION` | Statik idari sınır | 81 il poligonu | Yerel anlık | `REUSED_READONLY_FROM_AFET360` |

## Açık Erişim ile Yeniden Dağıtım Yetkisi Ayrımı

- **OpenStreetMap (`ODbL 1.0`)**: Erişim açıktır ancak türev veritabanının yeniden dağıtımı Share-Alike yükümlülüğü doğurur.
- **AFAD TABB ve MGM**: Web arayüzünden kamuya açık bilgi görüntülenebilmesi, toplu veri çekimi veya yeniden dağıtım izni anlamına **gelmez**.
- **Akademik Yayınlar**: Makalenin çevrimiçi okunabilir olması, telifli tablo veya şekillerin lisans denetimi olmadan veritabanına aktarılmasına izin vermez.


## AVALANCHE-0R ve AVALANCHE-1 Güncellemesi (26 Aralık 2026)

- **AV-0R Allowlist Sertleştirmesi:** Tüm 14 kaynak artık `data_license`, `license_status`, `acquisition_permission`, `redistribution_permission`, `authentication_status`, `terms_acceptance_status` ve `production_ingestion_eligible` boyutlarıyla fail-closed denetlenir. `modis_snow_cover_mod10a1` yerel hesap/koşul doğrulaması olmadığı için `BLOCKED_AUTH_NOT_VERIFIED:ACCOUNT_REQUIRED_NOT_CONFIGURED` statüsüne çekilmiştir.
- **AV-1 Gerçek Edinim:** `copernicus_dem_glo30` (`11` yeni pafta, `401,47 MiB`) + `esa_worldcover_10m` (`3` yeni pafta, `212,42 MiB`) + smoke (`2,00 MiB`) = `615,888 MiB <= 700 MiB`, `0 B` retry; mevcut 8 DEM + 5 WorldCover + geoBoundaries (`0 B` yeni transfer) salt okunur yeniden kullanılmıştır.


## AVALANCHE-2 DOI ve Lisans Doğrulama Güncellemesi (26 Aralık 2026)

- **Doğrulanan ve Tam Metin Edinilen (`CC-BY-3.0`):** `aydin_2014_nhess` (`10.5194/nhess-14-1145-2014`, NHESS 2014, PDF `9,92 MiB`, SHA-256 doğrulamalı).
- **Crossref Bibliyografik Doğrulaması Yapılan (Lisans Beyansız -> Tam Metin Çekilmedi):** `10.46810/tdfd.1720942`, `10.17798/bitlisfen.1195607`, `10.5152/forestist.2021.20060`, `10.34753/HS.2022.4.4.310`, `10.5505/ejm.2021.86244`, `10.5080/u27191` (`PMC11375746`, `IS_OA: N`).
- **Engellenen Kaynaklar:** `afad_tabb_avalanche_inventory` (`BLOCKED_PERMISSION_REQUIRED`, `0 B`), `mgm_avalanche_bulletins_and_stations` (`BLOCKED_PERMISSION_REQUIRED`, `0 B`), `reliefweb_ocha_bahcesaray_2020` (`ACCESS_BLOCKED_HTTP_410`, `143 B`).


## AVALANCHE-3 Kaynak Lisans ve Erişim Güncellemesi (27 Aralık 2026)

- **ERA5-Land Aylık (DROUGHT-6R/DR4/DR1 yerel yeniden kullanım):** `0 B` yeni dış transfer, `444` ay (`1989-01..2025-12`), `2022-09..2024-02` `00:00` UTC onarımlı `sf`/`smlt`, SHA-256 doğrulandı.
- **MODIS `MOD10A1.061` & `MYD10A1.061` (Microsoft Planetary Computer STAC `modis-10A1-061`):** Açık anonim SAS (`/api/sas/v1/sign`, bellekte), `24` gerçek pilot sahnesi (`12` Terra + `12` Aqua, `1,54 MiB`). Doğrudan NASA Earthdata: `AUTH_REQUIRED`.
- **Sentinel-2 L2A (Microsoft Planetary Computer STAC `sentinel-2-l2a`):** Açık anonim SAS, `12` gerçek pilot sahnesi (`31,62 MiB`). Doğrudan CDSE: `AUTH_REQUIRED`.
- **Sentinel-1 IW GRD (Microsoft Planetary Computer STAC `sentinel-1-grd`):** `6` eşli kış/yaz referans çifti STAC metadata doğrulandı (`WET_SNOW_PROCESSING_NOT_READY`, `0` sahte ıslak kar haritası).
- **MGM Yüksek İrtifa Kar İstasyonları:** `BLOCKED_PERMISSION_REQUIRED` (`0 B`).


## AVALANCHE-5 Dinamik Meteoroloji Kaynak Güncellemesi (27 Aralık 2026)

| Kaynak Kimliği | Ürün / DOI | AV-5 Durumu | Transfer | Bilimsel Sınır |
| --- | --- | --- | ---: | --- |
| `ecmwf_era5_land_hourly_cds` | `reanalysis-era5-land` (`10.24381/cds.e2161bac`, `0,1°`, 12 saatlik değişken) | `VERIFIED_COMPLETE` (`4/4` istek, 6 pilot × 3 kış epizodu) | `48,2615 MiB` (`0 B` retry) | `RETROSPECTIVE_REANALYSIS`, `strict_as_of_eligible=false`, `is_downscaling_model=false` |
| `noaa_ghcn_daily_met7_reuse` | MET-1/MET-3 yerel `59` Türkiye istasyonu | `REUSED_LOCAL_ARCHIVE` | `0 B` | `0/59` istasyon `>= 2.000 m`; vadi/havalimanı ≠ yüksek irtifa kar paketi |
| `noaa_isd_hourly_met7_reuse` | MET-1 yerel `14` istasyon-yıl arşivi (`7` istasyon) | `REUSED_LOCAL_ARCHIVE` | `0 B` | Havalimanı/vadi sinoptik rüzgârı ≠ dağ yamacı rüzgârı |
| `mgm_high_elevation_stations` | MGM yüksek irtifa kar/rüzgâr | `BLOCKED_PERMISSION_REQUIRED` | `0 B` | Kurumsal izin alınmadan edinilmez |


## AVALANCHE-7 Maruziyet Veri Kaynakları Güncellemesi (27 Aralık 2026)

| Kaynak Kimliği | Sağlayıcı | Lisans | Transfer | Durum |
| --- | --- | --- | ---: | --- |
| `osm_overpass_pilot_extracts` (6 pilot) | OpenStreetMap / Overpass API | `ODbL-1.0` (atıf + Share-Alike türetilmiş DB yükümlülüğü) | `7,54 MiB` (`7.903.801 B`) | `ACQUIRED_PILOT_BOUNDED` |
| `worldpop_tur_2020_constrained_100m` | WorldPop (Univ. Southampton) | `CC-BY-4.0` | `19,56 MiB` (`20.513.098 B`) | `ACQUIRED_PILOT_BOUNDED` |
| `geofabrik_turkiye_pbf` | Geofabrik / OSM | `ODbL-1.0` | `0 B` | `NOT_ACQUIRED_ALTERNATIVE_SELECTED` |
| `jrc_ghsl_pop_built` | JRC GHSL | `CC-BY-4.0` | `0 B` | `NOT_ACQUIRED_ALTERNATIVE_SELECTED` |
| `turkiye_nonpublic_critical_infra` | Kısıtlı kamu operatörleri | Kısıtlı | `0 B` | `BLOCKED_PERMISSION_OR_SENSITIVITY` |


## AVALANCHE-9 Nihai Veri Kaynağı ve Canlı Veri Devir Özeti (27 Aralık 2026)

- **Aktif Artifact Lisans Allowlist Doğrulaması (`8/8`):** `COPERNICUS_OPEN_DATA`, `CC-BY-3.0`, `ECMWF_CC_BY_4_0`, `ODbL-1.0`, `OPEN_PUBLIC_DOMAIN` (superseded V1 artifact'ları korunur ancak aktif akışa alınmaz).
- **Canlı Veri Entegrasyonu:** `AVALANCHE_9_LIVE_DATA_INTEGRATION_PLAN.md` kapsamında 9 akış **`CONTRACT_ONLY_NOT_ACTIVE`** statüsünde tanımlanmıştır (`live_downloader_active=false`); `AFAD TABB` ve `MGM` yüksek irtifa istasyonları `BLOCKED_PERMISSION_REQUIRED` statüsünde kalır.
