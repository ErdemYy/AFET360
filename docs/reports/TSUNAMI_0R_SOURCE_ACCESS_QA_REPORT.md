# AFET360 — TSUNAMI-0R Kaynak Erişim Statüleri QA Raporu (`TSUNAMI_0R_SOURCE_ACCESS_QA_REPORT.md`)

**Kod Karşılığı:** `apps/api/afet360_api/tsunami/source_registry.py` (`SourceAccessStatus`, `ALL_SOURCE_ACCESS_STATUSES`, `summarize_source_access_statuses`)  
**Yeni Canlı Prob Transferi:** **`0 B`** (TSUNAMI-0 canlı prob kayıtları `7.217 B` değiştirilmeden muhasebeleştirildi)

## 1. On Ayrı Erişim Statüsü Muhasebesi (23 Kaynak)

| Statü | Anlam | TSUNAMI-0R Kaynak Sayısı |
| --- | --- | --- |
| `PORTAL_REACHABLE` | Web portalı HTTP 200 yanıtı verdi (tek başına ürün erişimi veya lisans kanıtı DEĞİLDİR) | 14 |
| `API_REACHABLE` | Programatik API uç noktası HTTP 200 yanıtı verdi | 5 |
| `PRODUCT_METADATA_VERIFIED` | Ürün/katalog metadata yanıtı doğrulandı | 4 |
| `DOWNLOAD_ENDPOINT_VERIFIED` | Doğrudan indirme uç noktası doğrulandı | 1 (`copernicus_dem_glo30_coastal`) |
| `LICENSE_VERIFIED` | Açık lisans şartları doğrulandı | 16 |
| `AUTH_REQUIRED` | Hesap veya kimlik doğrulama zorunlu | 1 (`copernicus_marine_service`) |
| `PERMISSION_REQUIRED` | Kurumsal yazılı izin veya makale bazlı izin denetimi zorunlu | 5 |
| `NOT_ACQUIRED` | TSUNAMI-0R itibarıyla tam ulusal edinim yapılmadı | 22 |
| `VERIFIED_COMPLETE` | Mevcut ulusal yerel kopya tam ve doğrulandı | 1 (`worldpop_coastal_population` yerel yeniden kullanım) |
| `TLS_OR_ACCESS_BLOCKED` | Sıkı TLS hatası veya problanan URL erişim hatası (fail-closed) | 3 (`afad_tsunami_and_disaster_portal`, `noaa_dart_tsunameter_network`, `esa_worldcover_coastal_roughness`) |

## 2. Fail-Closed ve HTTP 404 İlkeleri

- **Portal HTTP 200 ≠ Ürün Erişimi/Lisans:** GEBCO, EMODnet, ETOPO, PSMSL, UHSLC, GHSL ve Global CMT yalnızca `PORTAL_REACHABLE` taşır; gerçek indirme uç noktası (`DOWNLOAD_ENDPOINT_VERIFIED`) TSUNAMI-1 smoke doğrulamasıyla kanıtlanmadan işaretlenmez.
- **HTTP 404 ≠ Sağlayıcı Ürünlerinin Tamamen Yokluğu:** `noaa_dart_tsunameter_network` kaydında problanan URL'lerin `HTTP 404` döndürmesi yalnızca o URL'lerin geçersizliğini gösterir; NOAA'nın tüm DART ürünlerinin yokluğu iddia edilmez (Akdeniz/Marmara/Karadeniz'de 0 DART şamandırası bulunması ayrı coğrafi sınırlamadır).
- **Kısıtlı Kaynaklar:** KOERI, AFAD Portal, AFAD Deprem API, Akademik Kataloglar (makale bazlı denetim öncesi), HGM TUDES, CMEMS ve NOAA DART `is_tsunami_source_eligible_for_acquisition()` kapısından `False` (fail-closed) döner.
