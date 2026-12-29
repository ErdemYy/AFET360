# AFET360 — LIVE-0 Veri Kalitesi, Birim Normalizasyonu ve Karantina Raporu

**Tarih:** 29 Aralık 2026  
**Kaynak Kod:** `apps/api/afet360_api/live/ingestion.py` · `apps/api/afet360_api/live/temporal.py`  
**Test Kanıtı:** `tests/integration/test_live0_foundation.py` (`6/6 PASS`) + `scripts/live0_isolated_pilots.py` (`3/3` gerçek pilot PASS).

---

## 1. Veri Kalitesi (QC) ve Şema Doğrulama Kapıları

| Kontrol Boyutu | Uygulama | Test / Pilot Kanıtı |
| --- | --- | --- |
| **Koordinat Doğrulaması** | Sonlu `lat in [-90, 90]`, `lon in [-180, 180]` kontrolü (`_validate_coordinates`) | `us7000badcoord (999, 999)` karantinaya alındı (`INVALID_COORDINATES`) |
| **Birim Normalizasyonu** | `normalize_unit`: `K ↔ degC`, `km/h ↔ m/s`, `m ↔ mm`, `cm ↔ m`; `NaN`/`Inf` ve bilinmeyen birim fail-closed `ValueError` | `test_unit_normalization_and_scheduler_safety` PASS |
| **Bozuk Payload Karantinası** | JSON parse veya zorunlu kök alan hatasında `MALFORMED_PAYLOAD` → `live0_quarantine.jsonl` + `health_status="DEGRADED"` | `test_pilot_duplicate_protection_malformed_quarantine_and_permission_block` PASS |
| **Duplicate Koruması & Watermark** | Kaynak bazlı `seen_keys` defteri + `watermark_before`/`watermark_after` + `ETag`/`If-Modified-Since` | USGS `HTTP 304`, Open-Meteo `48/48` skipped, IOC `39/39` skipped |
| **Veri Tazeliği (Freshness)** | `freshness_seconds` yalnızca gerçek `observation_time`/`forecast_reference_time`/`publication_time` üzerinden hesaplanır (`FRESH`, `STALE`, `NEVER_ACQUIRED`, `UNKNOWN`) | Open-Meteo'da uydurma `forecast_reference_time` yok (`as_of_eligible=False`) |
| **İmmutable Manifest & Audit** | Her koşu SHA-256, transfer baytı, okunan/kabul/atlanan/karantina sayılarıyla `live0_audit_log.jsonl` içine eklenir | 6 pilot koşusu + 3 fail-closed blok kaydedildi |
