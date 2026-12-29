# AFET360 — LIVE-2 Zamanlayıcı ve Çalışma Zamanı Doğruluk Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Tespit Edilen Eksiklik ve Minimal Geriye Uyumlu Çözüm

LIVE-1 sonrasında `GET /api/v1/live/status` yalnızca sabit `live_scheduler_active: False` değerini döndürüyordu ve gerçek veritabanındaki `live.worker_leases` / `live.scheduler_job_state` / `live.source_health` kayıtlarından türetilen çalışma zamanı ayrımını sunmuyordu.

**Minimal Backend Düzeltmesi (`apps/api/afet360_api/live/routes.py`):**
- Mevcut `live_scheduler_active` ve `live_scheduler_default_active` alanları %100 geriye uyumlu olarak korundu (`False`).
- `_build_scheduler_runtime_summary(...)` yardımcısı eklenerek `GET /api/v1/live/status` ve `GET /api/v1/live/scheduler/jobs` yanıtlarına eklemeli `scheduler_runtime` nesnesi eklendi.
- Yeni endpoint, yeni migration veya güvenlik gevşetmesi yapılmadı.

## 2. Ayrıştırılan 7 Çalışma Zamanı Durumu (Canlı Doğrulama)

| # | Boyut | Canlı API Kanıtı (`afet360_research_postgis`) |
| :---: | --- | --- |
| 1 | Zamanlayıcı yazılımı mevcut | `scheduler_software_present = true` (`LIVE-1`) |
| 2 | Yapılandırma etkin | `scheduler_config_enabled = false` (varsayılan kapalı) |
| 3 | Yapılandırılmış / etkin / planlı işler | `jobs_configured_count = 30`, `jobs_enabled_count = 0`, `jobs_scheduled_count = 3` |
| 4 | Gerçek aktif worker lease | `active_worker_lease = false`, `active_worker_owner_id = null` |
| 5 | Güncel heartbeat | `latest_heartbeat_utc = 2026-12-29T10:50:51.818748+00:00`, `heartbeat_fresh = false` |
| 6 | Son başarılı veri edinimi | `last_successful_acquisition_utc = 2026-12-29T09:46:06.192260+00:00` |
| 7 | Nihai çalışma zamanı durumu | `runtime_state = STOPPED_CONFIG_DISABLED`, `continuous_operation_active = false` |

## 3. Otomatik Test Kanıtı
- `tests/integration/test_live1_continuous_acquisition.py::test_live2_scheduler_runtime_truthfulness_separates_all_states`: **PASS** (`UNKNOWN_DB_UNAVAILABLE`, `STOPPED_CONFIG_DISABLED`, `RUNNING_WITH_FRESH_HEARTBEAT`, `RUNNING_STALE_HEARTBEAT`).
- Toplam backend LIVE testi: **11/11 PASS**, `ruff = 0`, `mypy = 0`.
- Sürekli çalışan üretim servisi veya yeni uzun süreli edinim başlatılmamıştır; yeni zamanlayıcı aktivasyonu açık kullanıcı onayı gerektirir.
