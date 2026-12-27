# AFET360 — AVALANCHE-2R Before / After Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **Branch:** `antigravity/avalanche-av2-historical-inventory` (PR #46) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

| Denetim Boyutu | AV-2 (Önce — `32f4adca`) | AV-2R (Sonra) | Durum |
| --- | --- | --- | --- |
| Üzengili 1. ardışık olay zamanı | `1993-01-18T05:25:00Z` (uydurma dakika) | `event_time_utc=NULL`, `[05:00Z, 05:30Z]` aralığı, `relative_event_order=1` | DÜZELTİLDİ |
| `EXACT_DAY` (4 olay) zamanı | `00:00:00Z` gece yarısı | `event_time_utc=NULL`, IANA `Europe/Istanbul` UTC gün aralığı | DÜZELTİLDİ |
| `EXACT_HOUR` dakika koruması | Yok | Sıfır olmayan dakika reddedilir | EKLENDİ |
| `CORROBORATED_MULTI_SOURCE` sayısı | `1` (tek PDF içinden 2 atıf) | `0` (`>=2` bağımsız belge SHA-256 zorunlu) | DÜZELTİLDİ |
| Bağımsız edinilmiş belge sayısı | Ayrı raporlanmadı | `1` (`cited_upstream_source_count=4`) | EKLENDİ |
| Doğrulanmış tek-belge / doğrulanmamış / belirsiz | Karışık raporlama | `10` tek-belge / `1` doğrulanmamış / `1` belirsiz aday | AYRILDI |
| `quality_security.py` AV-2 istisnası | Geniş regex (`[a-z0-9_]+`) | Exact 10 satır SHA-256 hash allowlist | SERTLEŞTİRİLDİ |
| İzole PostGIS importer FK & `uncertainty`/`revisions` | Canlı DB'de FK hatası (`avalanche_dataset_revisions` eksik), `uncertainty` boş | Düzeltildi, `11/11` `uncertainty` + `11/11` `revisions` + SHA-256 doğrulama + idempotent PASS | DÜZELTİLDİ |
| `av_0003` zaman aralığı kolonları & downgrade parity | Eksik | 6 kolon eklendi; `upgrade -> downgrade -> upgrade` PASS | DÜZELTİLDİ |
| `release_slope_deg = NULL` (7 yerleşim eşleşmesi) | `0` ihlal | `0` ihlal | KORUNDU |
| Yeni dış veri transferi | `9,527 MiB` | `0 B` (`<= 10 MiB` AV-2R bütçesi) | PASS |
| Avalanche Pytest / Ruff / Mypy | `28` PASS | `32/32` PASS, `0` ruff, `0` mypy | PASS |
| `apps/web/` değişikliği | `0` | `0` | KORUNDU |
| Graphify durumu | `NOT_RUN` | `NOT_RUN` | KORUNDU |
