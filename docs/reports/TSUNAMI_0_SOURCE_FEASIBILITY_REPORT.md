# AFET360 — TSUNAMI-0 Veri Kaynağı Fizibilite ve Canlı Erişim Doğrulama Raporu (`TSUNAMI_0_SOURCE_FEASIBILITY_REPORT.md`)

**Doğrulama Zamanı (UTC):** `2026-12-28T10:27:32Z` – `2026-12-28T10:31:00Z`
**Protokol:** Salt okunur HTTPS `HEAD` / küçük `GET` metadata probları, sıkı TLS doğrulaması (`ssl.create_default_context()`, `verify=True` asla kapatılmadı), sahte kimlik bilgisi sıfır.
**Gerçek Transfer Ölçümü:** **`7.217 B` (`7,05 KiB`)** ≤ `20 MiB` bütçe (`%0,034` kullanım) · **Süre:** `31,87 s` (21 hedef) + `1,9 s` (2 ek hedef) = **`33,8 s`**.

## 1. Kategori Bazlı Fizibilite Özeti (23 Aday Kaynak)

| Kategori | Toplam | HTTP 200 Doğrulanan | Fail-Closed / Engelli | Yerel Salt Okunur Yeniden Kullanım |
| --- | --- | --- | --- | --- |
| Tarihsel Tsunami | 5 | 3 (NOAA NCEI, IOC NEAMTWS, KOERI HTTP) | 3 (KOERI kurumsal/HTTP, AFAD TLS hatası, Akademik makale bazlı izin) | 0 |
| Deprem ve Kaynak Mekanizması | 4 | 4 (AFAD API, USGS, ISC, Global CMT) | 1 (AFAD API yeniden dağıtım izni belirsiz — Phase 2D politikası) | 1 (`usgs_comcat_fdsn` sözleşme/pilot) |
| Batimetri ve Kıyı Topografyası | 4 | 4 (GEBCO, EMODnet, ETOPO 2022, Copernicus GLO-30) | 0 | 1 (`copernicus_dem_glo30` Muğla 6 + Rize 2) |
| Deniz Seviyesi ve Tsunami Gözlemleri | 6 | 5 (IOC SLSMF, PSMSL, UHSLC, TUDES portal, CMEMS portal) | 3 (TUDES kurumsal kısıtlı, CMEMS hesap gerekli, NOAA DART HTTP 404 + Akdeniz'de 0 istasyon) | 0 |
| Kıyı Maruziyeti | 4 | 3 (OSM Overpass, WorldPop, GHSL) | 1 (`esa-worldcover.org` yerel TLS hatası — yerel COG'lar kullanılabilir) | 3 (WorldPop 2020 TUR 19,56 MiB, kısmi OSM & WorldCover) |

## 2. Kritik Fail-Closed Bulgular

1. **NOAA DART (`HTTP 404` + Coğrafi Boşluk):** Problanan iki NDBC/NCEI DART sayfası `HTTP 404` döndürdü; dahası Akdeniz, Ege, Marmara ve Karadeniz'de **sıfır** NOAA DART derin deniz şamandırası bulunmaktadır.
2. **AFAD Ana Portal & ESA WorldCover Portal (`SSL: CERTIFICATE_VERIFY_FAILED`):** Yerel sertifika zinciri doğrulaması başarısız oldu; TLS doğrulaması kesinlikle kapatılmadı ve fail-closed kaydedildi (`deprem.afad.gov.tr/apiv2` ayrı olarak `HTTP 200` döndü ancak Phase 2D lisans kısıtı korundu).
3. **KOERI-RETMC, AFAD TABB, HGM TUDES:** Kurumsal portalların erişilebilir olması toplu veri edinim veya yeniden dağıtım izni anlamına gelmez; tümü `BLOCKED_PERMISSION_REQUIRED` statüsünde kilitlidir.
4. **Copernicus Marine Service (CMEMS):** Ücretsiz hesap ve kullanım şartı onayı gerektirir (`NOT_ACQUIRED_TS0_AUTH_OR_TERMS_REQUIRED`).
5. **OpenStreetMap:** Açık erişim ile `ODbL 1.0` Share-Alike yeniden dağıtım yükümlülüğü kesin olarak ayrılmıştır.
