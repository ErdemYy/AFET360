# AFET360 Deprem Modülü — EQ-1 Kaynak Entegrasyonu ve Domain Temeli Raporu

**Tarih:** 27 Kasım 2026  
**Aktif Ajan:** Google Antigravity  
**Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** https://github.com/ErdemYy/AFET360/pull/7  
**EQ-0 Durumu:** `ACCEPTED / CLOSED` (Review CI `46025561711`, 19/19 PASS)  
**EQ-1 Durumu:** `REVIEW_REQUIRED` · **EQ-2 Durumu:** `NOT_STARTED`

---

## 1. Gerçek Çok Kaynaklı Canlı Pilot Sonuçları (2017 Bodrum–Kos Penceresi)

- **AOI:** `eq-aoi-mugla-offshore-v1` (`26.5–30.2°E, 35.8–38.0°N`)
- **Pencere:** `2017-07-20T22:25:00Z` – `2017-07-21T00:00:00Z` (`min_magnitude=4.0`)
- **Toplam Dış Veri Transferi:** **478.391 bayt (~467 KiB)** (50 MiB bütçesinin <%0,94'ü)
- **Uzlaştırma Sınırı:** 3 sağlayıcı kaydı (4 USGS + 5 EMSC + 11 ISC = 20 sağlayıcı kaydı) ayrı tutuldu; kesin canonical birleştirme yapılmadı (`EQ-2` kapsamı).

| Metrik | USGS (`usgs-neic-catalog`) | EMSC (`emsc-seismicportal-fdsn-v1`) | ISC (`isc-bulletin-fdsn-v1`, QuakeML XML) |
| --- | --- | --- | --- |
| **HTTP Durumu / TLS** | `200 OK` (katı TLS) | `200 OK` (katı TLS) | `200 OK` (katı TLS) |
| **Yanıt Boyutu** | 3.341 bayt | 2.847 bayt | 472.203 bayt |
| **İndirilen / Geçerli / Geçersiz** | 4 / 4 / 0 | 5 / 5 / 0 | 11 / 11 / 0 |
| **İzinli Saklama Sayısı** | 4 (`net=us`) | 5 (`CC BY 4.0`) | 11 (akademik atıf) |
| **Magnitüd Türleri** | `mb`, `mww` | `mb`, `ml`, `mw` | `MW`, `mb` (ana şokta 29 ajans magnitüdü, 20 alternatif orijin) |
| **Derinlik Değerleri (km)** | `7.0, 10.0, 10.0, 10.0` | `2.0, 10.0, 5.0, 11.0, 10.0` | `10.19, 4.48, 2.66, 1.87, 12.10, 15.58, 13.04, 17.05, 14.93, 13.27, 12.45` |
| **Kaynak Ajansları** | `us` | `EMSC`, `ISK` | `ISC` |
| **Eksik Metadata (Null Korundu)** | `depth_fixed`, `mag/hor/ver_unc`, `nst`, `published_at` (4/4) | Tüm belirsizlikler, `nst`, `gap`, `rms`, `published_at` (5/5) | `depth_fixed`, `ver_unc`, `nst`, `published_at` (11/11); `mag_unc` (1/11) |
| **Edinim Zamanı (UTC)** | `2026-11-27T15:44:23.536Z` | `2026-11-27T15:44:23.946Z` | `2026-11-27T15:44:25.175Z` |
| **Raw SHA-256 (ilk 16)** | `d5a3bbdfebe0888d` | `a67167eb9e67476f` | `ff7e9208aeae585d` |
| **Normalized SHA-256 (ilk 16)** | `8f1180b9886edd07` | `a6248f1700ecff88` | `56c0543cfdaae738` |
| **Duplicate Replay** | %100 idempotent (4/4 aynı UUIDv5) | %100 idempotent (5/5 aynı UUIDv5) | %100 idempotent (11/11 aynı UUIDv5) |

## 2. Uygulanan EQ-1 Bileşenleri

- **Domain & AOI:** `apps/api/afet360_api/earthquake/contracts.py` (`eq-aoi-aegean-v1`, `eq-aoi-mugla-offshore-v1`, `WGS84_GEODESIC`, `EarthquakeProviderRecord`, `CanonicalEarthquakeEvent`, `PROVIDER_READINESS_CATALOG`).
- **Güvenli HTTP İstemcisi:** `apps/api/afet360_api/earthquake/client.py`.
- **Adaptörler:** `usgs.py`, `emsc.py`, `isc.py`.
- **Saklama & Migration:** `storage.py`, `science/earthquake_models.py`, `infrastructure/alembic/versions/eq1_earthquake_source_foundation.{py,sql}`, `scripts/quality_recovery.py`.
- **Salt Okunur API:** `earthquake/routes.py` (6 yeni uç + mevcut 5 Phase 2D ucu korunur).
- **Testler:** `tests/api/test_earthquake_eq1.py`, `tests/api/test_security_gate.py`, `tests/api/test_earthquake_catalog.py`.
