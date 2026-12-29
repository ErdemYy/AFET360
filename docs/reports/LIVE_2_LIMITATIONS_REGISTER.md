# AFET360 — LIVE-2 Açık Bilimsel ve Teknik Sınırlamalar Kaydı

**Tarih:** 29 Aralık 2026  
**Görsel Kabul:** **`USER_VISUAL_ACCEPTED`** (`f12f621a716967b1579eb4273db01ab12b5ace3c`, Full CI `52511986791` — SUCCESS, 19/19 PASS)  
**Bilimsel ve Teknik Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Bilimsel Sınırlamalar
1. **Model Durumu:** Tüm afet modüllerinde `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `operational_warning=false`.
2. **Meteoroloji Kapsamı:** Open-Meteo verileri yalnızca **5 ayrık pilot noktası** (İstanbul, Ankara, İzmir, Muğla, Erzurum) için 48 saatlik dış sağlayıcı tahminidir; ulusal grid veya AFET360 modeli değildir (`strict_as_of_eligible=false`).
3. **Deniz Seviyesi & Dikey Datum:** UNESCO IOC 60 istasyonluk kataloğun yalnızca 2 istasyonunda (`bodr`, `sino`) pilot gerçek ölçüm serisi edinilmiştir; dikey datumlar `UNVERIFIED_STATION_DATUM` olup birleştirilmez ve tsunami uyarısı üretmez.
4. **Deprem Olay Tespiti:** USGS ComCat kayıtları gerçek zamanlı olay tespitidir; deprem tahmini veya resmî erken uyarı değildir (`earthquake_prediction_active=false`).
5. **Kısıtlı Kurumsal Kaynaklar:** AFAD, KOERI, MGM, DSİ, GPM IMERG, GloFAS v4, C3S CDS, NASA SMAP ve NASA FIRMS (`MAP_KEY`) yetki/lisans kapısı altında fail-closed kilitlidir.

## 2. Teknik Sınırlamalar
1. **Zamanlayıcı Sürekli Çalışması Kapalı:** `LIVE_SCHEDULER_ACTIVE=False` (`runtime_state=STOPPED_CONFIG_DISABLED`). Kesintisiz üretim servisi başlatılmamıştır; aktivasyon ayrı kullanıcı onayı gerektirir.
2. **Wire Transfer Muhasebesi:** `live.acquisition_runs.wire_transfer_bytes` HTTP gövde akış byte'larını ölçer; TLS/TCP başlık ek yükünü içermez.
3. **Tekil Worker Lease & Uzun Süreli Çalışma:** Worker lease ve stale-recovery sentetik saat testleriyle doğrulanmıştır; 24+ saatlik kesintisiz soak testi ayrı faz/onay gerektirir.
4. **Graphify:** Tek-graf politikası gereği `NOT_RUN`; faz kabulü sonrası artırımlı güncelleme yapılmalıdır.
5. **Kullanıcı Görsel Onayı:** Proje sahibi 29 Aralık 2026 tarihinde PR #71 (`f12f621a716967b1579eb4273db01ab12b5ace3c`) görsel teslimini kabul etmiştir (`USER_VISUAL_ACCEPTED`); bilimsel ve teknik statü `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak korunur.
