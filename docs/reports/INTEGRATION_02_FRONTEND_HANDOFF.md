# AFET360 — INTEGRATION-02 Frontend Devir Teslim Belgesi (Codex Handoff)

**Tarih:** 28 Aralık 2026  
**Gönderen Ajan:** Google Antigravity (INTEGRATION-01 Backend Consolidation)  
**Hedef Ajan:** Codex (INTEGRATION-02 Multi-Hazard Frontend Consolidation)  
**Backend Referans Dalı:** `antigravity/integration-01-multihazard-backend` (Draft PR stacked on PR #64)

## 1. Frontend Değişiklik Sayısı ve İzolasyon Kanıtı
- `INTEGRATION-01` kapsamında `apps/web/` altında **0 dosya** değiştirilmiştir (`git diff antigravity/tsunami-ts9-final-backend-review -- apps/web/` boş).
- `EQ_PR7` (`0b73b71101`) yalnızca backend dosyaları alınarak entegre edildiğinden, `INTEGRATION-02`'de Earthquake (`PR #7`), Flood (`PR #13`), Landslide (`PR #25`), Meteorology (`PR #30`), Drought (`PR #44`), Avalanche (`PR #54`) ve Tsunami (`PR #65`) frontend çalışma alanları tek birleşik Next.js uygulamasında çakışmasız birleştirilebilir.

## 2. Birleşik Backend API Hazırlık Özeti (`742` GET Endpoint)
- Tüm 7 afet router'ı + `/api/v1/integration/*` tek FastAPI çalışma zamanında çakışmasız (`0` duplicate route) aktiftir:
  - `/api/v1/earthquakes/*` (82 GET)
  - `/api/v1/flood/*` (32 GET)
  - `/api/v1/landslide/*` (45 GET)
  - `/api/v1/meteorology/*` (140 GET)
  - `/api/v1/drought/*` (190 GET)
  - `/api/v1/avalanche/*` (138 GET)
  - `/api/v1/tsunami/*` (60 GET)
  - `/api/v1/integration/*` (5 GET: `/status`, `/cross-hazard/contracts`, `/geography/registry`, `/model-readiness`, `/import-audit`)
  - Çekirdek platform (50 GET)
- **Çözülen önceki frontend teslim 503 hataları:**
  - Kuraklık 6 varsayılan sorgu (`IndeterminateDatatype`) -> `CAST(:param AS TEXT)` ile çözüldü (`6/6 HTTP 200`).
  - Kuraklık 10 uydu/bitki tablosu eksik `SELECT` yetkisi -> `int_0002_permissions_and_audit` ile çözüldü (`10/10 SELECT` aktif).
  - Çığ `/api/v1/avalanche/terrain/coverage` dolu DB 503 (`Query(None)` sızıntısı) -> `source_revision` iletimiyle çözüldü (`CONNECTED_POPULATED HTTP 200`).

## 3. INTEGRATION-02 İçin Zorunlu Bilimsel ve UX Sözleşmeleri
- Tüm ekranlarda `CONNECTED_POPULATED`, `CONNECTED_EMPTY`, `METADATA_ONLY`, `NOT_AVAILABLE`, `INSUFFICIENT_DATA` ve gerçek `HTTP 503` (DB kesintisi) ayrımı korunmalıdır.
- İçe aktarılmamış veriler `CONNECTED_EMPTY` olarak gösterilmeli; asla sahte sıfır risk veya güvenli bölge olarak sunulmamalıdır.
- Tüm modüllerde `forecast_active = false`, `official_warning = false`, `MODEL_NOT_TRAINED / NOT_MODEL_READY / NOT_CALIBRATED` rozetleri korunmalıdır.
- Cross-hazard görünümlerinde `/api/v1/integration/cross-hazard/contracts` kullanılmalı ve `causal_claim_prohibited = true` uyarısı görünür olmalıdır.
- Wildfire sekmesi mevcut izole Kaggle VIIRS hattı (`WAITING_FOR_VIIRS`) tamamlanana kadar ayrı tutulmalıdır.

## 4. INTEGRATION-01R Güncellemesi (28 Aralık 2026 — Gerçek Veri Doluluk ve Parity)
- Ortak importer (`artifact_registry.py` ve `importer.py`) sertleştirildi: `expected_sha256` ayrımı, fail-closed lisans allowlist, 6 artifact sınıfı, 0 BYTEA raster koruması, 28 canlı PostGIS doğrulamalı `DATASET_TABLE_CONTRACTS`, `LOADER_NOT_REGISTERED` / `EMPTY_SOURCE` / `IDEMPOTENT_NOOP` ayrımı, savepoint rollback ve `AuditWriteError`.
- İzole araştırma PostGIS DB'sine (`afet360_test_int01r`) 7 afet modülünün gerçek tarihsel arşivleri aktarıldı (**341.347** afet satırı, **96** dolu tablo, Pass 2 idempotency **+0** satır, `42 MiB` `pg_dump`/`pg_restore` doğrulamalı):
  - Earthquake `339.019` · Landslide `1.236` · Tsunami `580` · Flood `241` · Avalanche `141` · Meteorology `74` · Drought `56` (SPI→satellite yanlış eşlemesi kapatıldı, gerçek MODIS C6.1 aktarıldı).
- Canlı `742` GET API taraması (`afet360_app`): `104` `POPULATED`, `421` `EMPTY`, `110` `METADATA_ONLY`, `1` `404`, `6` `422`, **`0` `503`**, **`0` `500`**.
- `apps/web/` değişikliği hâlâ **0**'dır. Ayrıntılar: [INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md](INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md) · [INTEGRATION_01R_ARTIFACT_PARITY_REPORT.md](INTEGRATION_01R_ARTIFACT_PARITY_REPORT.md) · [INTEGRATION_01R_ACCEPTANCE_MATRIX.md](INTEGRATION_01R_ACCEPTANCE_MATRIX.md).
