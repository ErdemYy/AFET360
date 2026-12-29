# AFET360 — LIVE-1 Kontrollü Zamanlayıcı Mimarisi

**Tarih:** 29 Aralık 2026  
**Modül:** `apps/api/afet360_api/live/scheduler.py` · `apps/api/afet360_api/live/repository.py`  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`LIVE_SCHEDULER_ACTIVE = False` varsayılan kapalı)

---

## 1. Varsayılan Kapalı Aktivasyon Kapısı

- `LIVE_SCHEDULER_ACTIVE = False` sabiti sistem başlangıcında hiçbir arka plan indirme işini otomatik başlatmaz.
- `LiveAcquisitionScheduler.activate()` yalnızca **hem** `SchedulerConfig.enabled=True` **hem** `SchedulerConfig.explicit_operator_approval=True` verildiğinde ve `enabled_sources` izin listesindeki tüm kaynaklar `ingestion_permitted=True` olduğunda çalışır. Aksi hâlde `SchedulerActivationError` fırlatarak fail-closed durur.

## 2. Bileşenler ve Güvenlik Kapıları

1. **Kaynak Bazlı Çizelge:** Her kaynak kendi `interval_minutes` aralığını kullanır (örn. `eq_usgs_comcat`: 10 dk, `met_open_meteo_forecast`: 60 dk, `ts_ioc_slsmf_stations`: 15 dk).
2. **Kalıcı İş Durumu (`live.scheduler_job_state`):** `next_run_at_utc`, `last_run_started_utc`, `last_run_finished_utc`, `last_run_id`, `last_outcome`, `consecutive_failures`, `circuit_state`, `circuit_cooldown_until_utc`, `backoff_until_utc`, `heartbeat_utc` ve `worker_owner_id` PostgreSQL'de kalıcı tutulur.
3. **Retry / Backoff ve Devre Kesici:** Ardışık hata sayacı arttıkça üstel backoff (`60s -> 120s -> ...`) uygulanır; 3. ardışık hatada devre `OPEN` olur (30 dk soğuma), soğuma bitince `HALF_OPEN` denemesi yapılır ve başarıda `CLOSED` durumuna döner.
4. **Tekil Worker Lease + Kaynak Bazlı Eşzamanlılık Kilidi (`live.worker_leases`):**
   - Küresel `live:scheduler:worker` lease'i ikinci zamanlayıcı örneğini engeller (`LeaseConflictError`).
   - Her kaynak için `live:source:<source_id>` kilidi aynı kaynağın çakışan iki işini önler.
   - TTL dolmuş eski lease'ler (`expires_at_utc <= now`) atomik olarak devralınır (`stale_recovery_count += 1`).
   - `renew_lease` ve `release_lease` hem `owner_id` hem `lease_token` doğrular (`LeaseOwnershipError`).
5. **Disk ve Transfer Kapıları:** Boş disk `< 5 GiB` veya toplam transfer `>= 100 MiB` ya da pilot süresi `>= 2 saat` olduğunda yeni edinim başlatılmaz.
6. **Zarif Kapanış (`shutdown()`):** Aktif işleri pasif işaretler ve worker lease'ini `UPDATE` ile (`DELETE` yetkisi gerekmeden) serbest bırakır.

## 3. Sentetik Saat Yaşam Döngüsü Doğrulaması

`tests/integration/test_live1_continuous_acquisition.py::test_scheduler_synthetic_clock_lifecycle_circuit_breaker_lease_and_restart` testi sentetik saatle şunları doğrulamıştır:
- Onaysız aktivasyon ve kısıtlı kaynak (`eq_afad_catalog`) reddi: **PASS**
- İkinci eşzamanlı worker reddi (`LeaseConflictError`): **PASS**
- Kaynak bazlı zamanlama (`T+0` her ikisi, `T+10 dk` yalnız USGS, Open-Meteo `NOT_DUE_YET`): **PASS**
- 3 ardışık hata → `OPEN` → soğuma beklemesi → `HALF_OPEN` → `CLOSED` kurtarma: **PASS**
- Zarif kapanış + TTL sonrası stale lease kurtarma + eski sahibin serbest bırakma denemesinin reddi (`LeaseOwnershipError`): **PASS**
- Disk kapasitesi `< 5 GiB` kapısı engellemesi: **PASS**
