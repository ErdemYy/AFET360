# AFET360 — Phase 4A Çok Yıllı Orman Yangını Veri Kalitesi ve Hazırlık Değerlendirmesi

- **Değerlendirme Tarihi:** 26 Kasım 2026
- **Yazılım Boru Hattı Hazırlığı (`Software Pipeline Readiness`):** **`PARTIAL`** (VIIRS 8/8 yıl, WorldCover 1.042/1.042 hücre ve CMR/EFFIS tamamlandı; ERA5 3 tam + 1 kısmi yıl edinildi, 2022–2025 Open-Meteo saatlik kota penceresinde kaldığı yerden devam edilebilir)
- **Bilimsel Model Eğitim Hazırlığı (`Scientific Training Readiness`):** **`NOT_TRAINING_READY_BLOCKED_BY_COVERAGE_AND_AS_OF_GATES`**
- **Strict `as-of` Denetimli Eğitim Hazırlığı:** **`BLOCKED`**

> **Temel bilimsel ilke:** Satır sayısının yüksek olması (10.412 AOI içi VIIRS tespiti, 1,58 milyon ERA5 saatlik satırı) tek başına `TRAINING_READY` ilan etmek için yeterli değildir.

## 1. Yıllık Veri Kapsam Özet Tablosu (2018–2025)

| Yıl | VIIRS Standard (AOI İçi / Bbox) | VIIRS Platformları | ERA5 Reanalysis (47 Native Nokta) | Historical Forecast (Probed) | Previous Runs 24/48/72s (Probed) | VIIRS L2 Piksel Bulut Maskesi | ESA WorldCover 2021 Uygunluğu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **2018** | 150 / 405 (`COMPLETED`) | SNPP, NOAA-20 (Nis+) | **411.720 satır (%100)** `COMPLETED` | Yok | Yok | `BLOCKED_USER_ACTION` | Statik 2021 (as-of uygun **değil**) |
| **2019** | 446 / 656 (`COMPLETED`) | SNPP, NOAA-20 | **411.720 satır (%100)** `COMPLETED` | Yok | Yok | `BLOCKED_USER_ACTION` | Statik 2021 (as-of uygun **değil**) |
| **2020** | 195 / 557 (`COMPLETED`) | SNPP, NOAA-20 | **412.848 satır (%100)** `COMPLETED` | Yok | Yok | `BLOCKED_USER_ACTION` | Statik 2021 (as-of uygun **değil**) |
| **2021** | 7.374 / 7.974 (`COMPLETED`) | SNPP, NOAA-20 | **350.400 satır (40/47 nokta)** `PARTIAL` | 24/24 (prob, `as_of=false`) | Yok | `BLOCKED_USER_ACTION` | Referans yıl (Ekim 2022 yayını) |
| **2022** | 772 / 1.032 (`COMPLETED`) | SNPP, NOAA-20 | `PENDING_QUOTA_WINDOW` | 24/24 (prob, `as_of=false`) | Yok | `BLOCKED_USER_ACTION` (21 CMR metadata) | Statik 2021 |
| **2023** | 143 / 1.140 (`COMPLETED`) | SNPP, NOAA-20, NOAA-21 (Mar+) | `PENDING_QUOTA_WINDOW` | 24/24 (prob, `as_of=false`) | Yok | `BLOCKED_USER_ACTION` | Statik 2021 |
| **2024** | 628 / 1.772 (`COMPLETED`) | SNPP, NOAA-20, NOAA-21 | `PENDING_QUOTA_WINDOW` | 24/24 (prob, `as_of=false`) | 24/24 (prob, `as_of=false`) | `BLOCKED_USER_ACTION` | Statik 2021 |
| **2025** | 704 / 1.155 (`COMPLETED`) | SNPP, NOAA-20, NOAA-21 | `PENDING_QUOTA_WINDOW` | 24/24 (prob, `as_of=false`) | 24/24 (prob, `as_of=false`) | `BLOCKED_USER_ACTION` | Statik 2021 |

## 2. Veri Yeterliliği Yanıtları (Bölüm 34)

- **Kaç yıl veri bulundu?** VIIRS Standard: **8 tam yıl** (2018–2025); ERA5 Reanalysis: **3 tam yıl (2018–2020) + 1 kısmi yıl (2021, 40/47 nokta)** edinildi (2022–2025 saatlik kota penceresinde devam edilebilir).
- **Kaç yangın sezonu temsil ediliyor?** **8 tam yangın sezonu** (2018–2025) + sezon dışı dönemler (Kasım–Nisan: 1.924 tespit; Mayıs–Ekim: 12.767 tespit).
- **Kaç termal tespit mevcut?** Bbox toplam **`14.691`**; Muğla AOI v1 içi **`10.412`** (`0` reddedilen, `0` mükerrer). *(Bağımsız yangın olayı sayısı değildir.)*
- **Kaç farklı acquisition günü mevcut?** Bbox **`1.288`** gün; Muğla AOI v1 içi **`651`** gün.
- **Kaç platform mevcut?** **3 platform:** Suomi-NPP (`6.728`), NOAA-20 (`6.539`), NOAA-21 (`1.424`).
- **Kaç primary / sensitivity grid hücresinde tespit var?** Primary 10 km: **`135 / 229`** (%58,95); Sensitivity 5 km: **`319 / 813`** (%39,24).
- **Historical forecast kaç yılı ve hangi ufukları destekliyor?** Open-Meteo Historical Forecast **2021–2025** (derlenmiş yakın vade), Previous Runs **2024–2025** (`24/48/72` saatlik offset); her ikisinde de doğrulanmış yayın zamanı kanıtı yoktur (`as_of_eligible = 0`).
- **Coverage metadata ve bulut/yangın maskesi:** NASA CMR'de **21 granül** eşleştirildi; piksel düzeyi bulut/yangın maskesi **`BLOCKED_USER_ACTION`** (ücretsiz NASA Earthdata Login gerekli); `ObservationCoverage = UNKNOWN` korundu.
- **Arazi örtüsü ve NDVI/EVI:** ESA WorldCover 2021 `v200` (`N36E027`) ve ayrı kara/deniz maskesi adayı **gerçek edinildi** (1.042 hücre). NDVI/EVI (`VNP13A1`, `MOD13Q1`) CMR fizibilitesi doğrulandı, piksel indirmesi `BLOCKED_USER_ACTION`.
- **EFFIS bağımsız çapraz kontrol:** `156` Muğla yanmış alan poligonu gerçek edinildi (`CC BY 4.0`).

## 3. Model Eğitimine Engel Olan Bilimsel Eksikler

1. **`OBSERVATION_COVERAGE_AND_CLOUD_MASK` (`BLOCKED_USER_ACTION`):** NASA Earthdata Login olmadan piksel düzeyi VIIRS bulut/yangın maskesi (`VNP14IMG`/`VJ114IMG`/`CLDMSK_L2_VIIRS_*`) indirilemediğinden `OBSERVED_NEGATIVE` eğitim etiketi üretilemez.
2. **`HISTORICAL_AS_OF_FORECAST_PUBLICATION_EVIDENCE` (`BLOCKED_SCIENTIFIC_EVIDENCE`):** ERA5 reanalizi retrospektiftir; Open-Meteo Historical Forecast / Previous Runs bağımsız sağlayıcı yayın zamanı (`published_at`) kanıtı taşımadığından katı `as-of` (H5) değerlendirmesi için ya ileriye dönük (prospective) kayıt toplama ya da doğrulanmış yayın metadata'lı NWP arşivi gereklidir.
3. **ERA5 2022–2025 kalan batch'leri (`PENDING_QUOTA_WINDOW`):** Open-Meteo saatlik kotası yenilendiğinde `python -m scripts.wildfire_phase4a meteorology` tek komutla kaldığı yerden tamamlayabilir.


## 4. Phase 4A-R2 Güncel 10-Bayraklı Hazırlık Özeti

- **Software Pipeline Readiness:** **`READY`**
- **Scientific Training Readiness:** **`NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION`**
- **Strict `as-of` Readiness:** **`BLOCKED`** (`strict_as_of_eligible_count = 0`)
- **Tamamlananlar:** VIIRS 2018–2025 (`READY`), Terrain 1.042 hücre (`READY`), WorldCover 2021 (`READY_STATIC_2021`), 3-platform × 3-koşul Streaming Coverage Pilot (`READY`), Open-Meteo ERA5 2018–2022 5 tam yıl (`2.059.728` satır), CDS ERA5 & ERA5-Land pilotları, NOAA GFS 0,25° GRIB2 pilotu, Muğla-only VNP13A1 NDVI/EVI ayrıştırması (`82.703` px).
- **Kalan Bilimsel Kapılar:** (1) Çok yıllı VIIRS gözlem kapsamı çalıştırması (Seçenek A/B/C kullanıcı kararı), (2) 2023–2025 meteoroloji tamamlama (Open-Meteo kota veya CDS 8-yıllık `~0,63 GiB` batch), (3) 2021–2025 NOAA GFS GRIB2 altküme indirimi ve `as-of` yayın politikası kararı. [Phase 4A-R2 raporu](reports/PHASE_4A_R2_REPORT.md)

## 5. Phase 4A-R3 Güncel 10-Bayraklı Hazırlık Özeti

- **Software Pipeline Readiness:** **`READY`**
- **Scientific Training Readiness:** **`NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION`**
- **Strict `as-of` Readiness:** **`BLOCKED`** (`strict_as_of_eligible_count = 0`)
- **Phase 4A-R3 İlerlemeleri:** Open-Meteo ERA5 `2.322.528` satır / `25.547.808` skaler (2018–2022 tam + 2023 3/5); CDS ERA5-Land aylık üretim `2020-02` tamam (`4,66 MiB`, 96 ay tahmini `0,437 GiB`); NOAA GFS `1.826/1.826` gün S3 doğrulaması + Temmuz 2021 `6` gün üretim altkümesi (`12,35 GiB` Mayıs–Ekim bütçe içi); VNP13A1 resmî v002 QA düzeltmesi (`snow_ice=0`) + `20/240` granül streaming (`1,141 GiB → 91 KiB`); VIIRS 2021–2025 Mayıs–Ekim kesin `7.613` AOI çifti + `14` ardışık doğrulama çifti (`2,396 GiB → 109,94 KiB`, `194/193/191` nitelikli hücre, `0` negatif etiket). [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md) · [Çok yıllı edinim planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md)
