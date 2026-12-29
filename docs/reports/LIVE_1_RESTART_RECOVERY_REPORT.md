# AFET360 — LIVE-1 Yeniden Başlatma, İdempotency ve Revizyon Kurtarma Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Kalıcı Duplicate, Revizyon, Out-of-Order ve Late-Arriving Doğrulaması

Son 5.000 `record_key` ile sınırlı JSON defteri yerine sınırsız PostgreSQL benzersiz kısıtları ve append-only revizyon geçmişi devreye alınmıştır:
- **Benzersiz kısıtlar:** `uq_live_obs_source_event (source_id, provider_event_id)` güncel görünümde; `uq_live_obs_rev (source_id, provider_event_id, revision_id)` append-only revizyon geçmişinde; `uq_live_forecast_event_rev` tahmin tablosunda.
- **İzole PostgreSQL QA (`afet360_test_live1_qa`):**
  1. `ev1` olayı `rev2` (`mag=4.2`, `pub=T-10m`) eklendi (`records_inserted=1`).
  2. Aynı `ev1` için daha eski `rev1` (`mag=4.0`, `pub=T-25m`) geldiğinde mükerrer olarak silinmedi; `records_revised=1`, `records_out_of_order=1` olarak `live.observation_revisions` tablosuna eklendi, güncel `normalized_observations` görünümü daha yeni `rev2`'de korundu.
  3. Mevcut watermark'tan daha eski `ev0` olayı (`obs=T-3h`) geldiğinde `records_late_arriving=1` olarak işaretlendi ve watermark geriye alınmadı.
  4. `HTTP 304 Not Modified` yanıtında `last_accepted_observation_utc` korundu, yalnız `last_successful_http_retrieval_utc` ilerledi.
- **Atomik Checkpoint Kuralı:** `etag`, `last_modified`, `watermark_utc` ve sağlık alanları yalnızca aynı PostgreSQL `BEGIN ... COMMIT` transaction'ı başarıyla tamamlandığında güncellenir; hata hâlinde tüm değişiklikler geri alınır.

## 2. Worker Yeniden Başlatma ve DB Konteyner Restart Paritesi

| Kontrol | Kapsam | Sonuç |
| --- | --- | :---: |
| Worker 1 → `shutdown()` → Worker 2 (`activate()` + Pass 2) | `next_run_at_utc`, `consecutive_failures`, `circuit_state`, `etag`, `watermark` kurtarma + `1.470` mükerrer atlama (`0` ek satır) | **PASS** |
| Stale lease recovery + owner validation | TTL dolmuş lease devralma (`recovered_stale=true`) + eski sahibin `release_lease` reddi (`LeaseOwnershipError`) | **PASS** |
| `docker restart afet360_research_postgis` paritesi | 10/10 `live.*` tablosunda restart öncesi = restart sonrası birebir satır eşleşmesi (`1.491`, `1.491`, `240`, `30`, `30`, `30`, `18`, `18`, `4`, `0`) | **PASS** |
| Restart sonrası canlı API doğrulaması (`afet360_app`) | 14/14 `/api/v1/live/*` GET HTTP 200 + `404` / `422` hata ayrımları | **PASS** |
