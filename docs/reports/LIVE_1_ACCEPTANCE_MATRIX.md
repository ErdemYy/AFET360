# AFET360 — LIVE-0R + LIVE-1 Kabul Matrisi

**Tarih:** 29 Aralık 2026  
**Dal:** `antigravity/live1-continuous-acquisition`  
**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı onayı olmadan `main` merge veya kesintisiz çalışma başlatılmaz)

---

| Kapı / Gereksinim | Gerçek Kanıt | Sonuç |
| --- | --- | :---: |
| Git güvenliği ve izolasyon | Yeni dal `antigravity/live1-continuous-acquisition`, worktree `AFET360-Live-1`, taban PR #68 `a49d2375`; `main`, diğer afet dalları, Wildfire Kaggle/Drive ve `apps/web/` (`0` fark) korundu | **PASS** |
| LIVE-0R HTTP sertleştirmesi | Streaming bütçe, Content-Length ön kontrol, failed/retried byte muhasebesi, decompression bomb, 429 Retry-After (saniye + HTTP-date), non-retryable 4xx, TLS/SSRF/post-redirect doğrulama, persistent rate-limit, pagination | **PASS** |
| Kalıcı DB & RBAC (`live_0001_continuous_acquisition`) | `10` tablo, `0` `BYTEA`, `afet360_app` SELECT-only (negatif INSERT bloklandı), `afet360_live_ingestor` 0 DELETE/TRUNCATE (negatif DELETE + immutability tetikleyici bloklandı), `upgrade -> downgrade -> re-upgrade` PASS | **PASS** |
| Duplicate, revizyon, out-of-order, late-arriving, 304 | Benzersiz kısıtlar + append-only `live.observation_revisions`; out-of-order & late-arriving & 304 gözlem zamanı koruma DB QA PASS; atomik ETag/watermark commit | **PASS** |
| Kaynak bazlı tazelik QA | 8 zaman alanı, 3 durum ekseni, afet sınıfına özel eşikler, istek anında dinamik UTC hesaplama, IOC katalog vs ölçüm ayrımı | **PASS** |
| Kontrollü zamanlayıcı & restart kurtarma | Varsayılan kapalı (`LIVE_SCHEDULER_ACTIVE=False`), sentetik saat yaşam döngüsü (backoff, circuit breaker, stale lease, owner validation, disk/bütçe kapısı) + konteyner restart paritesi 10/10 tablo PASS | **PASS** |
| Gerçek kontrollü pilot (3 kaynak) | USGS (`6` olay), Open-Meteo (`240` tahmin, 5 nokta), IOC SLSMF (`60` katalog + `1.425` gerçek deniz seviyesi ölçümü); 18/18 çağrı başarılı (`0` hata), `4,74 MiB <= 100 MiB`, `43,73 sn <= 2 sa`, `70,87 GiB >= 5 GiB`; pilot sonrası durduruldu | **PASS** |
| Ortak Canlı API | `756` GET (`748` korundu + `8` eklemeli, `0` mutasyon); 14/14 canlı `/api/v1/live/*` HTTP 200 (`afet360_app`), `404`/`422`/`503` korundu | **PASS** |
| Deprem regresyon kapanışı | Dolu izole DB (`359.491` bilimsel + `3.352` canlı satır) üzerinde **3/3** gerçek Playwright testi PASS (`16,9 sn`) + **15/15** artçı ayrıntı HTTP 200 PASS | **PASS** |
| Kod kalitesi ve testler | `pytest tests/integration/` **39/39 PASS**, `ruff` **0**, `mypy` **0** | **PASS** |
| Bilimsel sınırlar | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` korundu | **PASS** |
| Çalıştırılmayan / Kapsam dışı kontroller | Diğer 30 atlanan Playwright testi (bu fazda hedeflenmedi, PASS sayılmaz); büyük NWP arşiv indirmeleri (kapsam dışı); NASA FIRMS `MAP_KEY` (ayrı kullanıcı onayı gerekir); Graphify `NOT_RUN` | **LIMITATION** |
