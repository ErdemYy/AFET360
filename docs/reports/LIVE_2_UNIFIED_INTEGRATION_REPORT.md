# AFET360 — LIVE-2 Birleşik Çoklu Afet Canlı Veri Entegrasyon Raporu

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/live2-unified-live-integration` · `C:/Users/Erdem/Documents/AFET360-Live-2`  
**Başlangıç Checkpoint:** PR #70 (`antigravity/live1-continuous-acquisition`, Exact HEAD `657ec5f23f1b05d04533b265d8cddf153c39eaff`, Full CI `52498147785` SUCCESS 19/19 PASS)  
**Görsel Referans:** PR #67 (`468746b89e12e06c48a39b3094c77d0cf441e18a`, `USER_VISUAL_ACCEPTED` — atasal doğrulama `git merge-base --is-ancestor 468746b HEAD = True`)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Kapsam ve Birleşik Ürün Yaklaşımı

LIVE-2, yeni bir bağımsız arayüz veya ayrı tasarım sistemi oluşturmadan, proje sahibi tarafından görsel olarak kabul edilmiş birleşik AFET360 uygulamasına (`apps/web/`) LIVE-0R ve LIVE-1'de geliştirilen 14 salt okunur canlı veri API'sini doğrudan entegre etmiştir:

- **Ortak Canlı İzleme ve Veri Kontrol Merkezi (`/live`):** Türkiye merkezli MapLibre haritası, katman aç/kapa kontrolleri, seçilebilir gerçek USGS deprem olayları ve revizyon geçmişi, Open-Meteo 5 ayrık pilot nokta 48 saatlik tahmin grafikleri, UNESCO IOC istasyon kataloğu vs gerçek deniz seviyesi ölçüm serileri, 30 kayıtlı kaynağın 3 eksenli sağlık ve 8 zaman alanlı tazelik matrisi, zamanlayıcı çalışma zamanı doğruluğu ve edinim denetim günlüğü.
- **Mevcut 7 Afet Modülüne Kontrollü Canlı Bağlantı (68 Ekran Korundu):**
  - `/earthquake`: Tarihsel katalogtan kesin olarak ayrılmış gerçek zamanlı USGS deprem olay tespiti ve revizyon çekmecesi.
  - `/meteorology` ve `/meteorology/forecasts`: Open-Meteo 5 ayrık pilot nokta 48 saatlik sağlayıcı tahmin grafikleri (`strict_as_of_eligible=false`, `NOT_CALIBRATED`).
  - `/tsunami` ve `/tsunami/sea-level`: UNESCO IOC 60 istasyon kataloğu vs 1.425 gerçek ölçüm (`bodr`, `sino`) ayrımı ve boşluk-duyarlı zaman serisi grafiği.
  - `/flood`, `/landslide`, `/drought`, `/avalanche`: Gerçek canlı kaynak hazırlık ve erişim durumu şeritleri (sahte tahmin/grafik yok).
  - **Orman Yangını (Wildfire):** NASA FIRMS `MAP_KEY` kullanıcı onayı kilitli; PR #69 ve Kaggle 8.189 çiftlik Muğla VIIRS SHA-256 denetimi tamamen izole korundu.
- **Minimal, Geriye Uyumlu, Salt Okunur Backend Çalışma Zamanı İyileştirmesi:**
  - `apps/api/afet360_api/live/routes.py`: `GET /api/v1/live/status` ve `GET /api/v1/live/scheduler/jobs` yanıtlarına gerçek PostgreSQL `live.worker_leases` + `live.scheduler_job_state` + `live.source_health` üzerinden hesaplanan eklemeli `scheduler_runtime` nesnesi eklendi; `GET /api/v1/live/sea-level/availability` yanıtına eklemeli `measurement_stations` özeti ve `GET /api/v1/live/observations` uç noktasına opsiyonel `location_key` filtresi eklendi.
  - **0 yeni endpoint** (`756` GET korundu, `0` mutasyon), **0 yeni migration** (`live_0001_continuous_acquisition` korundu), **0 güvenlik politikası gevşetmesi**, **0 yeni dış veri indirmesi (`0 B`)**.

## 2. Korunan Bilimsel ve Operasyonel Sınırlar

- `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`
- `forecast_active=false`, `official_warning=false`, `operational_warning=false`, `earthquake_prediction_active=false`
- `live_scheduler_active=false` (varsayılan kapalı, `runtime_state=STOPPED_CONFIG_DISABLED`)
- Kısıtlı kaynaklar (AFAD, KOERI, MGM, DSİ, GPM, GloFAS, NASA FIRMS) fail-closed kilitli korundu.
- Graphify tek-graf politikası korundu (`NOT_RUN` — yeni faz kabulü beklenir).
