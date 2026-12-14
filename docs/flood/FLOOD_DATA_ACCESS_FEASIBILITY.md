# AFET360 — Veri Erişim Fizibilitesi ve Sınırlı Prob Raporu

**Sürüm:** 1.0 (Phase FL-0)  
**Prob Zamanı:** `2026-12-12T14:31:16Z` – `2026-12-12T14:31:35Z`  
**Toplam İstek:** 29 sınırlı HTTP HEAD / GET metadata isteği (uç nokta başına en fazla 64 KiB okuma, 12 sn zaman aşımı)  
**Toplam Ölçülen Ağ Transferi:** `124.995 B` (`122,07 KiB`) — sıfır toplu indirme, sıfır kimlik atlatma, sıfır TLS devre dışı bırakma.

---

## 1. Ölçülen Prob Sonuçları Özeti

| Kategori | Başarılı (HTTP 200) | Kısıtlı / Kimlik Gerekli | Hata / Erişilemez | Kritik Bulgu |
| --- | --- | --- | --- | --- |
| **Ulusal (Türkiye)** | 4/5 (`MGM`, `DSİ`, `SYGM`, `HGM` portal) | `MGM`, `DSİ` (veri API'si kapalı), `SYGM` (CBS kısıtlı) | `AFAD` (TLS issuer hatası) | Portallar ayakta ancak açık makine-okunur tarihsel debi/yağış/olay REST API'si yok |
| **Meteoroloji** | 6/8 (`Open-Meteo Archive`, `Open-Meteo Flood`, `CDS`, `EWDS`, `NOAA GFS S3`, `NASA CMR IMERG`) | `CDS`, `EWDS`, `NASA IMERG` (ücretsiz akademik hesap) | `ECMWF Open Data` (TLS chain hatası), `CHIRPS` (eski yol 404) | `Open-Meteo Archive` Bozkurt 2021-08-11 için `63,20 mm` döndü (kaba grid yumuşatma kanıtı) |
| **Hidroloji** | 3/4 (`HydroSHEDS`, `MERIT Hydro`, `EFAS`) | `EFAS` (batı TR kısmi + EWDS), `MERIT Hydro` (kayıt + CC BY-NC) | `GRDC` (TLS issuer hatası + kapalı politika) | `MERIT Hydro` yalnız HTTP (`tls_verified=false`); lisans ve TLS incelemesi şart |
| **Uydu Taşkın** | 6/6 (`CDSE STAC`, `Planetary Computer STAC`, `CEMS Rapid`, `CEMS GFM`, `JRC GSW`, `GFD`) | `CDSE` ve `GFM` (ücretsiz Copernicus hesabı) | 0 | `Planetary Computer STAC` ve `CDSE STAC` üzerinden pencere-okuma (COG) doğrulanabilir |
| **Arazi / Maruziyet** | 6/6 (`Copernicus DEM S3`, `ESA WorldCover S3`, `ISRIC SoilGrids WCS`, `Geofabrik TR`, `WorldPop`, `GHSL`) | 0 | 0 | `Geofabrik turkey-latest.osm.pbf` ölçülen boyutu `656.506.579 B` (`626,1 MiB`); DEM & WorldCover anonim S3 |

---

## 2. Önemli Ampirik Gözlemler

1. **Bozkurt (11 Ağustos 2021) Canlı Metadata Probu:**
   - `open_meteo_archive` (`41.97°K, 34.01°D`, `2021-08-11`): HTTP 200 (`291 B`), günlük toplam yağış `63,20 mm`. Hakemli literatürde yerel MGM istasyonlarının aynı olayda 300–400 mm'yi aşan yağış ölçtüğü raporlanmıştır (`FL-REF-49`). Bu ölçüm, reanaliz yağışının orografik ani sellerde ciddi alt-tahmin yaptığını doğrudan kanıtlar.
   - `open_meteo_flood` (`41.97°K, 34.01°D`): HTTP 200 (`287 B`), GloFAS günlük nehir debisi döndü. Küçük dik kıyı derelerinde (~5 km grid) ölçek uyumsuzluğu belgelenmiştir.
2. **TLS Güvenlik Bulguları (TLS Asla Kapatılmaz):**
   - `https://www.afad.gov.tr/` ve `https://grdc.bafg.de/`: `SSL: CERTIFICATE_VERIFY_FAILED (unable to get local issuer certificate)`.
   - `https://data.ecmwf.int/forecasts/`: `SSL: CERTIFICATE_VERIFY_FAILED (self-signed certificate in certificate chain)`.
   - `http://hydro.iis.u-tokyo.ac.jp/~yamadai/MERIT_Hydro/`: HTTPS yerine düz HTTP (`tls_verified=false`). Bu kaynaklar güvenlik kapısından geçmeden otomatik üretim akışına alınmaz.
3. **Ulusal Veri Engelleyicileri (Blockers):**
   - **DSİ AGİ gözlem debileri** ve **MGM yüksek çözünürlüklü istasyon/radar yağışları** açık API olarak erişilebilir değildir (`RESTRICTED`). Bu engel nedeniyle FL-1..FL-6 aşamalarında açık küresel ürünler (GloFAS, ERA5-Land, IMERG, MERIT Hydro, Copernicus DEM/GFM) birincil omurga olacak; ulusal istasyon kalibrasyonu `DATA_CONTINGENT` olarak işaretlenecektir.
