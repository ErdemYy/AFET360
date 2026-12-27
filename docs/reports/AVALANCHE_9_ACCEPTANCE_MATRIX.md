# AFET360 — AVALANCHE-9 Nihai Kabul Matrisi (`AVALANCHE_9_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Branch:** `antigravity/avalanche-av9-final-backend-review`  
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Frontend Devir Statüsü:** `READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`

| Kapı | Açıklama | Kanıt | Durum |
| --- | --- | --- | --- |
| **F01** | AV-8R kritik kabul kapıları PASS | PR #52 HEAD `69512f507656a2a5fd9bf4de5ccb738fa5c4043d`, Exact-Head Full CI `52130568224` (`SUCCESS`, 19/19), R01–R16 PASS | `PASS` |
| **F02** | AV-0–AV-8R faz envanteri | `AVALANCHE_9_FINAL_MODULE_INVENTORY.md` (tüm PR, HEAD, CI, migration, API, revizyon) | `PASS` |
| **F03** | Tüm aktif bilimsel artifact manifestleri | `8 / 8` aktif artifact (`AV-1R`..`AV-8R V2`) `AVALANCHE_9_ARTIFACT_VALIDATION_REPORT.md` | `PASS` |
| **F04** | SHA-256 ve parent artifact zinciri | `verify_active_manifest()` 8/8 SHA-256 + parent-child zinciri doğrulandı | `PASS` |
| **F05** | 81 il ve ayrı veri kapsamı paydaları | `%100` hedef / `%17,79` DEM / `%14,48` PRA / `%0,0886` runout AOI / `%0,1718` OSM / `%85,52` `UNASSESSED` | `PASS` |
| **F06** | Migration zinciri | `av_0001_foundation` → `av_0009_model_verification`, `104` tablo, `0 BYTEA`, `7 GiST`, `47 FK`, upgrade/downgrade/re-upgrade `PASS` | `PASS` |
| **F07** | PostGIS recovery ve SELECT-only güvenliği | İzole `afet360_test_av9`: `afet360_app` `INSERT` engellendi (`insert_blocked=True`), CI recovery kapısı dahil | `PASS` |
| **F08** | Güvenli artifact importer dry-run | `scripts/avalanche_av9_artifact_importer.py` varsayılan `DRY_RUN`, `8/8` SHA-256, `afet360_test_*` kilidi, lisans allowlist | `PASS` |
| **F09** | Gerçek artifact import durumunun dürüst raporlanması | İzole `afet360_test_av9` gerçek import + idempotency + rollback `PASS`; kalıcı DB'ye `0` yazım | `PASS` |
| **F10** | 138 gerçek OpenAPI GET paritesi | Çalışan `/openapi.json` → `138/138` salt okunur `GET` (`AVALANCHE_FRONTEND_API_PARITY_MATRIX.md`) | `PASS` |
| **F11** | Bağlı-boş DB, 503, 422 ve eksik veri davranışı | Canlı izole PostGIS `131/131` HTTP 200 (`23` populated, `108` empty), `422` & `503` `PASS` | `PASS` |
| **F12** | Aktif/superseded revision ayrımı | `8` aktif revizyon + `7` korunan V1 superseded; importer superseded'ı aktif akıştan reddeder | `PASS` |
| **F13** | Bilimsel sınırlama kayıtları | 14 değişmez statü (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `official_avalanche_warning=false` vb.) doğrulandı | `PASS` |
| **F14** | Çapraz afet devir sözleşmeleri | 6 afet modülü devri + merkezi platform gereksinimleri (`AVALANCHE_9_CROSS_HAZARD_HANDOFF_REPORT.md`, `0` runtime değişikliği) | `PASS` |
| **F15** | Prospective capture planı | 9 kaynak akışı `CONTRACT_ONLY_NOT_ACTIVE`, tahmini SLA şerhli (`AVALANCHE_9_LIVE_DATA_INTEGRATION_PLAN.md`) | `PASS` |
| **F16** | Codex frontend rota matrisi | 12 önerilen rota + gerçek GET endpoint eşlemesi (`AVALANCHE_FRONTEND_ROUTE_MATRIX.md`) | `PASS` |
| **F17** | Frontend harita, grafik ve API sözleşmeleri | 12 harita katmanı, 11 grafik, 14 UI veri durumu, 138 API paritesi (`docs/avalanche/AVALANCHE_FRONTEND_*.md`) | `PASS` |
| **F18** | Ortak tasarım sistemi referansları | Earthquake (#7), Flood (#13), Landslide (#25), Meteorology (#30), Drought (#44) bağlayıcı referans olarak belgelendi | `PASS` |
| **F19** | Kaynak bütçesi ve frontend izolasyonu | `0 B` dış transfer, `apps/web/` = `0` değişiklik, Graphify = `NOT_RUN`, diğer modüllerde `0` runtime değişikliği | `PASS` |
| **F20** | Exact-head Full CI 19/19 PASS | AV-9 stacked Draft PR üzerinde çalıştırılıp doğrulanacak | `PENDING_CI` |

> **Dürüst Bilimsel Not:** Gerçek veri yetersizliği nedeniyle çalıştırılamayan ampirik model eğitimi, kalibrasyon ve olasılıksal tahmin doğrulaması `NOT_RUN / NOT_VALIDATED` olarak raporlanır; hiçbir bilimsel eksiklik `PASS` olarak sunulmamıştır.
