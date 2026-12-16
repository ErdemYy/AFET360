# AFET360 — MET-7 Veri Kalitesi ve Bilimsel Doğrulama Raporu

**Tarih:** 2026-12-16

## 1. Gerçek Arşiv Yeniden İşleme vs Sentetik Analitik Test Ayrımı
- **Gerçek Arşiv Çalıştırması (`0 B` ek dış transfer, `23,22 s` CPU, `7,90 MiB` traced peak memory):**
  - 59 GHCN-Daily istasyonu (`1991–2025`): `SNOW = 0/59` (`NOT_AVAILABLE`), `SNWD = 43/59` (`27.490` temiz + `312` QC reddedilen).
  - 7 ISD istasyonu / 14 istasyon-yılı (`2023–2024`, `55.167` satır): `53.792` geçerli VIS, `672` sensör-tavanı sansürlü, `703` eksik sentinel; `684` sis, `104` donan sis, `3` gerçek donan yağmur (`MW 66`), `14` gerçek toz (`MW 06/07`), `0` tipi/kar savrulması.
  - Kütahya `2024-11-26` (24 saat): `2` saat `FREEZING_RAIN_FAVORABLE_THERMAL_PROFILE`, `22` saat `UNKNOWN_PRECIPITATION_PHASE`.
- **Sentetik Analitik & Sözleşme Testleri (`tests/meteorology/test_met7_winter_atmospheric_hazards.py`):**
  - GHCN `mm -> cm` birim, eksik/sıfır/iz/QC, yıl-geçişli DJF, WMO 4677 `MW 67` vs WMO 4680 `AW 67` ayrımı, bilinmeyen kod reddi, VIS sansür/sentinel, sis vs ortam, düzensiz sis epizot boşluğu, rüzgâr+soğuk tipi reddi, sıcak burun vs doğrulanmış donan yağmur, Stull yaş termometre sınır dışı reddi, sıfır toplam AOD oran reddi, rain-on-snow faz kanıtı, 50 MiB bütçe aşımı ve 16 salt okunur API endpoint doğrulaması.
- **Graphify:** `NOT_RUN` (tek-graf politikası korundu). **Frontend (`apps/web/`):** `0` değişiklik.
