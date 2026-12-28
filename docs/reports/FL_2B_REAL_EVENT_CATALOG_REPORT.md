# AFET360 — FL-2B Gerçek Tarihsel Olay Kataloğu Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl2-historical-events` · Draft PR #11  

---

## 1. Ayrıştırılmış Gerçek Olay ve Ürün Sayıları

| Metrik | Gerçek Ölçülen Değer | Not |
| --- | ---: | --- |
| Benzersiz kaynak olayı (Türkiye) | **63** | `61` DFO Global Flood Records v0.9.0 + `2` CEMS kamu aktivasyonu |
| Sınır aşan komşu ülke DFO olayı | **31** | Türkiye sınırıyla kesişen komşu ülke kayıtları — Türkiye sayımına katılmadı |
| CEMS kamu Türkiye taşkın aktivasyonu | **2** | `1.073` kamu aktivasyonu taranarak bulundu |
| CEMS toplam harita ürünü (`delineation`/`grading`/`reference`) | **6** | Ayrı olay sayısına katılmadı |
| Global Flood Database v1 raster olayı | **0** | GEE `AUTH_REQUIRED` — izinsiz indirme yapılmadı |
| Dry-run üretim aktarımı uygun kayıt | **63 / 63** | `0` reddedilen, `0` lisans engelli |
| Sentetik test kaydı (üretim kataloğunda) | **0** | Tamamen ayrılmış |
| Yerel kalıcı PostGIS DB yazımı | **`NOT_RUN / BLOCKED`** | Yerel Docker Desktop kapalı (`FL1-OPEN-01 / FL1-R17` kuralı gereği açılmadı); CI PostGIS 17-3.6 entegrasyon testinde şema, aktarım, Q09/Q10, evidence ve API uçtan uca doğrulanır |


---

> [!IMPORTANT]
> **FL-2C Düzeltme Notu (2026-12-15, Revizyon `FL-2C-v1` — Önceki Sayımları Geçersiz Kılar):**
> - Önceki `63 olay`, `39 RIVERINE_FLOOD / 24 FLASH_FLOOD`, `61 BASIN_AREA`, `19/25 resmî havza` ve `81 il` ifadeleri **SUPERSEDED** olarak işaretlenmiştir.
> - Doğrulanmış FL-2C muhasebesi: `source_record_count = 63` (`61` DFO + `2` CEMS), `source_product_count = 6`, `canonical_event_count = NULL` (`UNRESOLVED_MANUAL_REVIEW`: 1 çift `DFO-4764 / EMSR364`), `by_event_type = {"UNKNOWN": 63}` (`trigger_cause_raw` ayrı saklanır), `by_spatial_precision = {"COARSE_REGION": 61, "APPROXIMATE_POINT": 2}`, `authoritative_official_basins_assigned = 0`, `verified_affected_provinces = 0` (`81` aday kesişim).
> - Ayrıntılar: `docs/reports/FL_2C_SPATIAL_AND_EVENT_TYPE_SEMANTICS_REPORT.md` ve `docs/reports/FL_2C_CANONICAL_EVENT_AND_QA_REPORT.md`.
