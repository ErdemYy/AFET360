# AFET360 — Wildfire Phase 4B Hazırlık Fizibilite Önerisi (`WF-4B-PREP`)

- **Durum:** Yalnızca salt-okunur dokümantasyon önerisi (`Wildfire Phase 4B = NOT_STARTED`)
- **Kapsam Sınırı:** Ana wildfire çalışma ağacı (`C:\Users\Erdem\Documents\AFET360`, `antigravity/phase-4a-wildfire-historical-data`, PR `#6`) **değiştirilmemiştir**. Hiçbir gerçek yangın eğitim veri seti oluşturulmamış, negatif eğitim etiketi üretilmemiş ve model eğitilmemiştir.
- **Referans (Salt-Okunur):** `PHASE_4A_R3_REPORT.md` (31 paketlik / çok yıllı edinim planı).

## 1. Özellik Mühendisliği (Feature Engineering) Bağımlılıkları

| Özellik Grubu | Kaynak | Phase 4A-R3 Durumu | Phase 4B Öncesi Gereksinim |
| --- | --- | --- | --- |
| Arazi & Topografya (DEM, eğim, bakı) | 6 DEM / 1.042 terrain özeti | `READY` | Statik ızgara hizalaması (`229` Muğla hücresi) |
| Arazi Örtüsü | ESA WorldCover 2021 (1.042 hücre) | `READY_STATIC_2021` | Statik varsayım sınırlaması metadata'da korunur |
| Tarihsel Meteoroloji | Open-Meteo ERA5 (2018–2023 kısmi) + CDS ERA5-Land (96 aylık kuyruk) | `PARTIAL_MULTIYEAR_IN_PROGRESS` | 2018–2025 tam meteoroloji + `ssrd`/`tp` 00:00→01:00 UTC sıfırlama doğrulaması; iki seri birleştirilmeden ayrı tutulur |
| Bitki Örtüsü (NDVI/EVI) | NASA VNP13A1 v002 (`h20v05`, 240 granül) | `PARTIAL_STREAMING_2021_2025_IN_PROGRESS` | Kalan granüllerin tamamlanması; VIIRS `v002` QA (`rank 8=snow_ice`, `rank 9=cloud`, çift `_FillValue=[-15000,-13000]`) |
| Retrospektif Tahmin | NOAA GFS 0.25° (`00Z`, `f012/f030/f054/f078`) | `PARTIAL_RETROSPECTIVE_GFS_IN_PROGRESS` | Mayıs–Ekim `920` gün (`12,35 GiB`) + sezon dışı kontrol (`~0,94 GiB`) kapsam onayı; `strict_as_of_eligible = 0` korunur |

## 2. Etiket Uygunluğu (Label Eligibility) ve Kapsam Gereksinimleri

- **Pozitif Gözlemler:** VIIRS aktif yangın termal kayıtları (`10.412` AOI / `14.691` bbox) ve EFFIS referansları (`156` olay) hazırdır.
- **Negatif Etiket Uygunluğu (`Coverage` Koşulu):** Bulut, düşük piksel veya uydu geçiş eksikliği olan hücreler asla "yangın yok (0)" kabul edilemez; yalnızca doğrulanmış VIIRS geçiş kapsaması (`194/229` gibi nitelikli hücreler, `33` düşük pikselli kıyı hücresi reddedilerek) altında `UNKNOWN` dışı kalan hücreler negatif etiket adayı olabilir.
- **Çok Yıllı Coverage Bağımlılığı:** 2021–2025 Mayıs–Ekim kesin 1-to-1 eşleşme envanteri (`7.613` çift, `1,268 TiB`) + Şubat kontrol bloğu (`580` çift, `99,07 GiB`) kullanıcı büyük transfer onayı olmadan eksiktir.

## 3. Zamansal Kesim, Eksik Veri Politikası ve Bilimsel Sızıntı Riskleri

1. **Zamansal Kesim (`Temporal Cutoff`):** Tüm eğitim/doğrulama/test ayrımları kesin kronolojik bloklarla (ör. 2021–2023 eğitim, 2024 doğrulama, 2025 kör test) yapılmalı; rastgele K-fold yasaklanmalıdır.
2. **Sızıntı Riskleri (`Leakage`):**
   - `ERA5` yeniden analiz verisi (reanalysis) ileriye dönük canlı tahmin (`strict_as_of`) olarak sunulamaz; yalnızca retrospektif açıklayıcı/fiziksel bağlamdır.
   - `GFS` S3 `Last-Modified` başlığı backfill'i dışlayamadığından `strict_as_of_eligible = 0` kalır.
   - `VNP13A1` 16 günlük bileşik ürünlerde yalnızca `valid_end <= forecast_issue_time` olan granüller özellik olarak kullanılabilir.
3. **Eksik Veri Politikası:** Eksik meteoroloji, bulutlu NDVI veya `UNKNOWN` coverage pencereleri asla `0` ile doldurulmaz; açık maske (`missingness_flag`) veya satır dışlama politikası uygulanır.

## 4. Taban Model, CPU Eğitimi ve Sentetik Fixture Fizibilitesi

- **Taban Modeller (Baseline):** Lojistik regresyon (L2), kalibre edilmiş Gradient Boosted Trees (LightGBM/XGBoost CPU, `n_jobs <= 4`) ve basit meteorolojik/mevsimsel taban (climatology baseline); değerlendirme metrikleri: PR-AUC, Brier Score, Reliability Curve ve mekânsal-zamansal hata analizi.
- **CPU Fizibilitesi:** `229` Muğla hücresi × `~1.000` yangın sezonu günü ≈ `~229.000` hücre-gün satırı; `<= 40` özellik ile tabular eğitim bellek ihtiyacı `< 500 MiB` RAM ve CPU üzerinde `< 2 dk` sürer (GPU gerekmez).
- **Sentetik Fixture Gereksinimi:** Gerçek çok yıllı coverage tamamlanmadan önce Phase 4B yazılım hattı (feature builder, chronological splitter, leakage detector, calibration metrics) yalnızca deterministik **sentetik fixture'lar** (`data_origin = SYNTHETIC`) ile birim/entegrasyon testlerinden geçirilmelidir.
