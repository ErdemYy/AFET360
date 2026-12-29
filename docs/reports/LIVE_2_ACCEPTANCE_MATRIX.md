# AFET360 — LIVE-2 Kabul Matrisi

**Tarih:** 29 Aralık 2026  
**Dal:** `antigravity/live2-unified-live-integration`  
**Görsel Kabul Durumu:** **`USER_VISUAL_ACCEPTED`** (29 Aralık 2026 — Proje sahibi görsel onayı; kabul edilen görsel HEAD: `f12f621a716967b1579eb4273db01ab12b5ace3c`, Exact-Head Full CI: `52511986791` — SUCCESS, 19/19 PASS)  
**Bilimsel ve Teknik Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`PRODUCTION_READY` veya `CLOSED` ilan edilmez; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `live_scheduler_active=false`)

---

| Kapı / Gereksinim | Gerçek Kanıt | Sonuç |
| --- | --- | :---: |
| Git checkpoint, atasal doğrulama ve izolasyon | PR #70 (`657ec5f2`) tabanlı `antigravity/live2-unified-live-integration` / `AFET360-Live-2`; PR #67 `468746b` ata = `True`; `main` ve diğer afet dalları/worktree'ler korundu | **PASS** |
| Mevcut 68 afet ekranı ve tasarım sisteminin korunması | Mevcut 7 afet modülü ve Ana Harita tasarımı korundu; 0 yeni tasarım sistemi; `/live` mevcut AFET360 tasarım sistemini devraldı | **PASS** |
| Ortak Canlı İzleme Merkezi (`/live`) | Türkiye merkezli harita, katman aç/kapa, 6 sekme, TR/EN, açık/koyu tema, görünürlük-duyarlı polling | **PASS** |
| Gerçek canlı deprem entegrasyonu (USGS) | `6` gerçek olay harita+tabloda, olay ayrıntısı ve `/observations/{id}/revisions` geçmişi; `earthquake_prediction_active=false`, `official_warning=false` | **PASS** |
| Meteoroloji canlı tahmin entegrasyonu (Open-Meteo) | `5` ayrık pilot nokta (`240` tahmin, `48` saat), 5 grafik + tablo karşılığı; `strict_as_of_eligible=false`, `NOT_CALIBRATED`, ulusal grid iddiası yok | **PASS** |
| Deniz seviyesi & Tsunami entegrasyonu (UNESCO IOC) | `60` katalog vs `1.425` gerçek ölçüm (`bodr`, `sino`) ayrı; boşluk-duyarlı grafik, interpolasyon yok, `UNVERIFIED_STATION_DATUM`, `official_warning=false` | **PASS** |
| Diğer 5 afet canlı hazırlık bağlantısı | Sel, Heyelan, Kuraklık, Çığ gömülü canlı hazırlık şeritleri; Orman Yangını fail-closed + Kaggle/PR #69 tam izole | **PASS** |
| 14 LIVE API & 756 OpenAPI GET paritesi | `756` GET (`0` mutasyon), `14/14` FastAPI & Next.js BFF HTTP 200; `404`/`422`/`503` korundu; `0` yeni migration | **PASS** |
| Kaynak sağlığı & tazelik (30 kaynak) | 3 durum ekseni ve 8 zaman alanı ayrı, dinamik UTC, HTTP 304 koruması, kısıtlı kaynaklar fail-closed | **PASS** |
| Zamanlayıcı çalışma zamanı doğruluğu | `scheduler_runtime` 7 durumu gerçek DB lease/heartbeat üzerinden ayırır (`STOPPED_CONFIG_DISABLED`), varsayılan kapalı korundu | **PASS** |
| TypeScript, ESLint, Vitest, Pytest, Build | `tsc=0`, `eslint=0`, Vitest `75/75 PASS`, Pytest `11/11 PASS`, `ruff=0`, `mypy=0`, `next build` PASS | **PASS** |
| Responsive & Görsel QA | `320/390/768/1024/1440 px` `0 px` taşma, 0 `pageerror`, gerçek ekran görüntüleri alındı | **PASS** |
| Wildfire izolasyonu | Kaggle oturumu, Drive arşivi, PR #69 ve VIIRS denetimine `0` temas | **PASS** |
| MODEL-00 devir hazırlığı | `docs/reports/MODEL_00_DATA_READINESS_HANDOFF.md` oluşturuldu (8 afet envanteri; yeni model eğitimi başlatılmadı) | **PASS** |
| Kullanıcı görsel kabulü (PR #71) | Proje sahibi 29 Aralık 2026'da `f12f621a716967b1579eb4273db01ab12b5ace3c` (Full CI `52511986791`, 19/19 PASS) görsel teslimini onayladı (`USER_VISUAL_ACCEPTED`); bilimsel/teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` | **PASS** |
| Graphify & kapsam dışı kontroller | Graphify `NOT_RUN` (tek-graf politikası); kalıcı canlı zamanlayıcı ve model eğitimi kapalı | **LIMITATION** |
