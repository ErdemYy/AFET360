# AFET360 — Meteoroloji Veri Kaynakları Sicili ve Lisans Yönetişimi (MET-0)

**Sürüm:** `met0.sources.v1`  
**Politika:** Fail-Closed (`UNKNOWN`, `LICENSE_REVIEW_REQUIRED`, `PURCHASE_REQUIRED`, `AUTH_REQUIRED`, `PUBLIC_VIEW_ONLY_NO_BULK`, `TLS_OR_ACCESS_BLOCKED` durumları `production_ingestion_eligible=false` zorunlu kılar).  
**Kod Karşılığı:** `apps/api/afet360_api/meteorology/source_registry.py` (`18` kayıtlı kaynak, `GET /api/v1/meteorology/sources`).

---

## 1. Türkiye Kurumsal Kaynakları

| Dataset ID | Sağlayıcı | Ürün | Kapsam / Çözünürlük | Erişim ve Kimlik | Lisans Durumu | Edinim Durumu | Üretim Uygunluğu | Temel Bilimsel / Hukuki Sınır |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mgm_annual_disaster_reports` | MGM | Yıllık Meteorolojik Afetler Değerlendirmesi (2024–2025 aday) | 81 il toplu özet | Kamu PDF/web (scraping yasak) | `PUBLIC_VIEW_ONLY_NO_BULK` | `LICENSE_REVIEW_REQUIRED` | `False` | Yıllık/il toplamlarından olay koordinatı veya tarihi uydurulmaz |
| `mgm_mevbis_stations` | MGM | MEVBİS Yer Gözlem İstasyonları | Ulusal istasyon ağı, saatlik/günlük | Resmî talep / satın alma (e-Devlet) | `PURCHASE_REQUIRED` | `PURCHASE_REQUIRED` | `False` | Altın standart yer gerçeği; izinsiz erişim yasak |
| `mgm_radar_and_lightning` | MGM | Meteoroloji Radarı & Yıldırım Ağı | Türkiye (web görünümü) | Yalnız kamu web görüntüleyici | `PUBLIC_VIEW_ONLY_NO_BULK` | `LICENSE_REVIEW_REQUIRED` | `False` | Makine API yok; hortum/dolu/yıldırım yeteneği `NOT_AVAILABLE` |
| `mgm_meteouyari` | MGM | MeteoUYARI Resmî Hava Uyarıları | 81 il operasyonel | Kamu web (MET-0 `HEAD 200`, 0 B) | `PUBLIC_VIEW_ONLY_NO_BULK` | `LICENSE_REVIEW_REQUIRED` | `False` | Resmî uyarı entegrasyonu `INACTIVE`; scraping/uydurma yasak |
| `afad_disaster_inventories` | AFAD | TABB / Ulusal Afet Envanteri | 81 il olay kaydı | Web portalı / kurum talebi | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | `False` | Etki odaklı envanter; yeniden dağıtım hakkı `UNVERIFIED` |

---

## 2. Uluslararası Reanaliz, NWP, İstasyon, Uydu ve Olay Kaynakları

| Dataset ID | Sağlayıcı | Ürün | Doğal Çözünürlük / Kadans | Veri Kökeni | Lisans | Lisans Durumu | Edinim Durumu | Üretim Uygunluğu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ecmwf_era5_single_levels` | ECMWF / C3S | ERA5 Single Levels (1940+) | `0,25°`, saatlik | `REANALYSIS` | Copernicus Licence (CC BY 4.0 eşdeğer) | `AUTH_AND_TERMS_REQUIRED` | `DOC_VERIFIED_NOT_INGESTED` | `True` (CDS PAT ile) |
| `ecmwf_era5_land` | ECMWF / C3S | ERA5-Land (1950+) | `0,1°`, saatlik (00 UTC reset) | `REANALYSIS` | Copernicus Licence | `AUTH_AND_TERMS_REQUIRED` | `DOC_VERIFIED_NOT_INGESTED` | `True` (CDS PAT ile) |
| `ecmwf_era5_pressure_levels` | ECMWF / C3S | ERA5 Pressure Levels (1940+) | `0,25°`, 37 basınç seviyesi | `REANALYSIS` | Copernicus Licence | `AUTH_AND_TERMS_REQUIRED` | `DOC_VERIFIED_NOT_INGESTED` | `True` (hedefli altküme) |
| `ecmwf_open_data_ifs_ens` | ECMWF | IFS & ENS Open Data | `0,25°` / `0,1°`, 3–6s | `FORECAST` | `CC BY 4.0` | `OPEN_VERIFIED` | `TLS_OR_ACCESS_BLOCKED` | `False` (TLS çözülene kadar) |
| `ecmwf_efi` | ECMWF | Extreme Forecast Index (EFI) | `0,25°`, günlük/24–72s | `DERIVED` | ECMWF Data Policy (MARS kısıtlı) | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | `False` |
| `noaa_gfs_025_aws` | NOAA / NCEP | GFS 0.25° (AWS NODD) | `0,25°`, saatlik/3s | `FORECAST` | U.S. Public Domain | `OPEN_VERIFIED` | `METADATA_PROBED_ACCESS_VERIFIED` | `True` |
| `noaa_gefs_aws` | NOAA / NCEP | GEFS v12 (31 üye, AWS NODD) | `0,25°`/`0,50°`, 3–6s | `FORECAST` | U.S. Public Domain | `OPEN_VERIFIED` | `DOC_VERIFIED_NOT_INGESTED` | `True` |
| `noaa_isd_global_hourly` | NOAA / NCEI | ISD Global Hourly (SYNOP/METAR) | İstasyon noktası, saatlik/3s | `OBSERVED` | U.S. Public Domain | `OPEN_VERIFIED` | `DOC_VERIFIED_NOT_INGESTED` | `True` |
| `noaa_ghcn_daily` | NOAA / NCEI | GHCN-Daily (AWS NODD) | İstasyon noktası, günlük | `OBSERVED` | `CC0 1.0` | `OPEN_VERIFIED` | `METADATA_PROBED_ACCESS_VERIFIED` | `True` |
| `open_meteo_historical_weather` | Open-Meteo | Historical Weather (ERA5/Land) | `0,25°`/`0,1°`, saatlik | `REANALYSIS` | CC BY 4.0 (ücretsiz API ticari dışı) | `NON_COMMERCIAL_FREE_VERIFIED` | `METADATA_PROBED_ACCESS_VERIFIED` | `True` (kota/akademik sınırda) |
| `open_meteo_forecast` | Open-Meteo | Live Forecast API | Model bazlı (9–25 km), saatlik | `FORECAST` | CC BY 4.0 (ücretsiz API ticari dışı) | `NON_COMMERCIAL_FREE_VERIFIED` | `METADATA_PROBED_ACCESS_VERIFIED` | `True` (`as_of_eligible=False`) |
| `open_meteo_historical_forecast` | Open-Meteo | Historical Forecast API | Model bazlı, birleştirilmiş | `FORECAST` | CC BY 4.0 (ücretsiz API ticari dışı) | `NON_COMMERCIAL_FREE_VERIFIED` | `METADATA_PROBED_ACCESS_VERIFIED` | `True` (`as_of_eligible=False`) |
| `nasa_gpm_imerg` | NASA / JAXA | GPM IMERG V07B | `0,1°`, 30 dk | `OBSERVED` | NASA Open / CC BY 4.0 | `AUTH_AND_TERMS_REQUIRED` | `AUTH_REQUIRED` | `False` |
| `nasa_modis_atmosphere` | NASA LAADS | MODIS MOD04/MYD04 & MOD06 | 3–10 km, günlük geçiş | `OBSERVED` | NASA EOSDIS Open | `AUTH_AND_TERMS_REQUIRED` | `AUTH_REQUIRED` | `False` |
| `eumetsat_meteosat_mtg` | EUMETSAT | MSG SEVIRI & MTG FCI/LI | 1–4,5 km, 10–15 dk | `OBSERVED` | EUMETSAT / WMO Res. 1 | `LICENSE_REVIEW_REQUIRED` | `AUTH_REQUIRED` | `False` |
| `essl_eswd` | ESSL | European Severe Weather Database | Olay noktası (QC0–QC2) | `OBSERVED` | ESSL Terms (>25 kayıt anlaşma ister) | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | `False` |
| `copernicus_cams_global` | ECMWF / CAMS | CAMS EAC4 & Global Dust | `0,75°`/`0,4°`/`0,1°`, 3s | `REANALYSIS` | Copernicus Licence | `AUTH_AND_TERMS_REQUIRED` | `AUTH_REQUIRED` | `False` |
| `copernicus_cems_efas_glofas` | EU / CEMS | CEMS Rapid Mapping / GloFAS | Olay / `0,05°` günlük | `DERIVED` | CEMS / EU CC BY 4.0 | `AUTH_AND_TERMS_REQUIRED` | `DOC_VERIFIED_NOT_INGESTED` | `False` (Flood modülünde) |

---

## 3. ESSL ESWD Erişim, Kalite Seviyeleri ve Lisans Politikası

- **25 Kayıt Sınırı:** Standart ücretsiz ESWD kamu hesabı tek sorguda en fazla **25 kayıt** görüntülemeye izin verir; CSV/toplu dışa aktarım ve profesyonel/ticari kullanım yasaktır.
- **Toplu Erişim Yasağı:** 25 kayıt sınırını aşmak için tekrarlayan sorgularla izinsiz veri toplama **kesinlikle yasaktır**. Toplu Türkiye arşivi için ESSL ile resmî veri anlaşması (`LICENSE_REVIEW_REQUIRED`) gerekir.
- **Kalite Seviyeleri:**
  - `QC0`: Yeni girilmiş, henüz doğrulanmamış ham bildirim.
  - `QC0+`: Temel makuliyet denetiminden geçmiş, konum/zaman belirsizliği sürebilen kayıt.
  - `QC1`: Güvenilir kaynak veya ulusal meteoroloji servisi tarafından doğrulanmış kayıt (ESSL istatistiksel araştırma alt sınırı).
  - `QC2`: Ayrıntılı bilimsel vaka incelemesiyle doğrulanmış yüksek metadata'lı kayıt.
- **Raporlama Yanlılığı:** ESWD Türkiye kayıt sayıları gerçek fiziksel olay oluşum oranlarının eksiksiz ölçümü değildir.

---

## 4. MET-0 Sınırlı Metadata ve Örnek Prob Kaydı (2026-12-16 UTC)

Bütçe: Toplam `<= 50 MiB`, tekil `<= 5 MiB`, CPU-only. Gerçekleşen toplam transfer: **`12.726 B` (`12,43 KiB`, bütçenin `%0,024`'ü)**.

| Prob ID | Yöntem | HTTP | Boyut (B) | SHA-256 (İlk 16 hane) | Sonuç | Not |
| --- | --- | ---: | ---: | --- | --- | --- |
| `open_meteo_forecast_ankara` | GET | 200 | 1.396 | `b8ff800c10495bc5` | `ACCESS_VERIFIED` | 24 saatlik Ankara (`cape` dahil 5 değişken) |
| `open_meteo_era5_ankara` | GET | 200 | 1.302 | `3d4ced0941f03ce0` | `ACCESS_VERIFIED` | 24 saatlik `models=era5` (2024-07-15) |
| `open_meteo_hist_forecast_ankara` | GET | 200 | 1.146 | `68bbf4deb8d42360` | `ACCESS_VERIFIED` | 24 saatlik historical-forecast (2024-07-15) |
| `noaa_gfs_aws_metadata` | GET | 200 | 690 | `42340d4b66d4b3f5` | `ACCESS_VERIFIED` | S3 XML `prefix=gfs.` listelemesi |
| `ecmwf_open_data_index` | GET | — | 0 | `e3b0c44298fc1c14` | `ERROR_URLError` | Yerel Windows Python SSL zinciri hatası (`self-signed certificate in certificate chain`); fail-closed `TLS_OR_ACCESS_BLOCKED` |
| `noaa_ghcn_daily_stations_head8k` | GET | 206 | 8.192 | `3419fcf999e2c71b` | `ACCESS_VERIFIED` | `Last-Modified: Fri, 11 Dec 2026 12:18:12 GMT` |
| `mgm_meteouyari_head` | HEAD | 200 | 0 | `e3b0c44298fc1c14` | `ACCESS_VERIFIED` | Salt erişilebilirlik kontrolü; scraping yapılmadı |


## 5. MET-0R & MET-1 Güncellemesi (2026-12-16)
- `data_license`, `api_terms`, `acquisition_permission` ve `upstream_third_party_attribution_note` alanları ayrıştırıldı (Open-Meteo CC BY 4.0 vs ticari dışı API ve NOAA GHCN/ISD WMO/NMHS atıfları açık).
- MET-1 gerçek kontrollü edinimi (`60,289 MiB <= 150 MiB`): NOAA GHCN-Daily (`TU Turkey`, 59 ulusal istasyon metadata + 14 pilot istasyon CSV), NOAA ISD Global Hourly (`150` ulusal istasyon metadata + `7` istasyon × `2` yıl `2023–2024` = `14` istasyon-yılı) ve Open-Meteo `models=era5` (`7` istasyon 2024 karşılaştırması) tamamlandı.


## 6. MET-2 Güncellemesi (2026-12-16)
- Tarihsel şiddetli hava olayları kaynak probları (`0 B` izinsiz transfer, TLS açık): MGM (`HEAD 200`, `PUBLIC_VIEW_ONLY_NO_BULK`, yıllık toplu referanslar `2023: 1.475` / `2025: 1.011`), ESSL ESWD (`HEAD 200`, `LICENSE_REVIEW_REQUIRED`), AFAD TABB (`URLError`, `LICENSE_REVIEW_REQUIRED`), Kahraman & Markowski (2014) ve Kahraman et al. (2016) (`HEAD 403` AMS paywall; metadata-only).
- MET-3 için `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`) erişilebilir (`HEAD 200`) olarak doğrulandı.


## MET-7 Atmosferik Toz & Kış Gözlem Kaynakları (2026-12-16)
- **NOAA GHCN-Daily (59 Türkiye İstasyonu, Yerel Yeniden Kullanım `0 B`):** `SNWD` `43/59` istasyon (`27.490` temiz), `SNOW` `0/59` (`NOT_AVAILABLE`), Public Domain.
- **NOAA ISD Global Hourly (7 İstasyon / 14 İstasyon-Yılı, Yerel Yeniden Kullanım `0 B`):** `VIS`, `MW1/MW2` (WMO 4677), `AW1` (WMO 4680), Public Domain.
- **Copernicus CAMS ADS (`cams-global-reanalysis-eac4`, `cams-global-atmospheric-composition-forecasts`, `cams-european-air-quality-forecasts`):** Türkiye BBOX doğrulandı, CC BY 4.0 / Copernicus Lisansı, erişim durumu **`AUTH_REQUIRED` / `METADATA_ONLY`**.
- **T.C. ÇŞİDB Hava Kalitesi (PM10):** `LICENSE_REVIEW_REQUIRED` (mineral toz yerine ikame edilmez).
- **ERA5 CDS Checkpoint:** `5c1d87e1-7f92-4246-9ead-00fc81c45d33` salt okunur kontrolde hâlâ `accepted` (`QUEUED`); 1/3 smoke, 0/105 üretim, MET-3 defteri `75.273.766 B / 1,25 GiB`.


## MET-8 Sayısal Hava Tahmini (NWP) & Ensemble Kaynakları (2026-12-16)
- **NOAA GFS 0,25° (AWS `noaa-gfs-bdp-pds`, Public Domain):** `HTTP 200` / `206` byte-range doğrulandı; `2026-12-15 00Z` `f012/24/48/72` (`16` mesaj, `12,09 MiB`, `1.925` Türkiye hücresi, GDAL `3.12.2` decode).
- **NOAA GEFS 0,50° / 0,25° (AWS `noaa-gefs-pds`, Public Domain):** `31` üye (`gec00` + `gep01..30`); `2026-12-15 00Z` `f024` `8/31` üye smoke (`1,86 MiB`, `494` Türkiye hücresi).
- **ECMWF IFS / ENS (`0,10°` 20 Ekim 2026+ & `0,25°`) & AIFS (`0,25°`, CC BY 4.0):** `data.ecmwf.int` ve `ecmwf-forecasts.s3.eu-central-1.amazonaws.com` `verify=True` `HTTP 200` doğrulandı (`METADATA_ONLY`).
- **Open-Meteo Single Runs & Previous Runs (CC BY 4.0):** `Historical Weather` / `Historical Forecast`'ten ayrı kayıtlı (`METADATA_ONLY`).
- **Wildfire WF-4A GFS (`990/990` gün, Muğla AOI):** Salt okunur referans (`strict_as_of = 0` korundu).


## MET-9 Tarihsel Doğrulama Kaynak Kaydı (16 Aralık 2026)

- **NOAA GFS `0.25°` Tarihsel Arşiv (`noaa-gfs-bdp-pds`):** 2023–2024 16 katmanlı gün × 4 vade (`f012/24/48/72`) × 3 değişken (`TMP 2m`, `UGRD 10m`, `VGRD 10m`), 192 GRIB2 mesajı, `164.847.397 B` (`HTTP 206` byte-range, US Public Domain, `strict_as_of_eligible = false`).
- **NOAA GEFS `0.50°` Tam 31/31 Üye Tarihsel Arşiv (`noaa-gefs-pds`):** 2023–2024 8 katmanlı gün × 31 üye (`gec00` + `gep01..gep30`) × `f024` `TMP 2m`, 248 GRIB2 mesajı, `53.435.267 B` (`HTTP 206` byte-range, US Public Domain, `strict_as_of_eligible = false`).
- **ERA5 CDS & CAMS ADS Durumu:** ERA5 Tmin isteği `5c1d87e1-7f92-4246-9ead-00fc81c45d33` salt okunur kontrolde CDS tarafında `successful` gözlendi (MET-3 aktarım defteri `75.273.766 B / 1,25 GiB` korundu); CAMS ADS `AUTH_REQUIRED / METADATA_ONLY`.
