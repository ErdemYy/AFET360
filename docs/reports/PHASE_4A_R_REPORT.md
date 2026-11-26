# AFET360 — Phase 4A-R Kimlik Doğrulamalı Tarihsel Veri Tamamlama, Uydu Gözlem Kapsamı ve Bilimsel Hazırlık Raporu

- **Tarih:** 26 Kasım 2026
- **Faz:** Phase 4A-R (Phase 4A devamı — kimlik doğrulamalı CDS, Earthdata, NWP ve bilimsel yeterlilik)
- **Aktif Geliştirme Ajanı:** Google Antigravity
- **Başlangıç `main` Checkpoint:** `01c7b99b243de47cac9e4471cf4b19e30781a492` (`PRIVATE` depo)
- **Review Dalı & Draft PR:** `antigravity/phase-4a-wildfire-historical-data` · https://github.com/ErdemYy/AFET360/pull/6
- **Durumlar:** Phase 0–3 `ACCEPTED / CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A / 4A-R **`REVIEW_REQUIRED`** · Phase 4B `NOT_STARTED`

## 1. Kimlik Doğrulama Sonuçları (Sırlar Gizli)

- **Copernicus CDS (`%USERPROFILE%\.cdsapirc`, `cdsapi==0.7.7`, `https://cds.climate.copernicus.eu/api`):** **BAŞARILI.** Hem `reanalysis-era5-single-levels` hem `reanalysis-era5-land` lisans onayları ve gerçek NetCDF indirmeleri doğrulandı.
- **NASA Earthdata (`EARTHDATA_TOKEN` in `.env`, host-kısıtlı Bearer yönlendirme):** **BAŞARILI.** Hem LP DAAC (`VJ114IMG`, `VNP14IMG`, `VNP13A1`) hem LAADS DAAC (`VJ103IMG`) korumalı bulut uç noktalarından 4 gerçek HDF5/NetCDF-4 granülü başarıyla indirildi; pre-signed CloudFront/S3 yönlendirmelerinde `Authorization` başlığı kesinlikle iletilmedi.
- **Ek kullanıcı müdahalesi:** CDS ve Earthdata kimlik doğrulaması için ek kullanıcı işlemi gerekmez.

## 2. Copernicus CDS ERA5 & ERA5-Land Pilotu ve Open-Meteo Karşılaştırması

| Veri Seti | Tarih (UTC) | Grid & Boyut | Değişkenler | Geçerli / Eksik Değer | Dosya Boyutu & SHA-256 (ilk 16) |
| --- | --- | --- | --- | --- | --- |
| **CDS `reanalysis-era5-single-levels`** | 2020-07-15 (24s) | 0,25° (`7×12 = 84` nokta) | `t2m, d2m, u10, v10, tp, ssrd, sp` (7) | `2.016 / 0` (tüm alan) | `122.039 B` · `519161f143e3de6a` |
| **CDS `reanalysis-era5-land`** | 2020-07-15 (24s) | 0,1° ~9 km (`15×28 = 420` nokta) | `t2m, d2m, u10, v10, tp, ssrd, stl1, swvl1, swvl2` (9) | `6.360` kara / `3.720` deniz NaN | `218.012 B` · `ef992d21be41ae79` |

- **Kritik ampirik bulgu 1 — Open-Meteo ERA5 vs. CDS ERA5 (`37.25°N, 28.25°E`, 2020-07-15, 24/24 saat):**
  - Rüzgâr hızı ortalama mutlak farkı: **`0,0228 m/s`**; yağış: `0,0 mm` vs. `0,0 mm`.
  - 2 m sıcaklık (`t2m`) ortalama mutlak farkı: **`1,9264 °C`** (maks `1,973 °C`). Open-Meteo 90 m DEM yükseklik düşüm düzeltmesi (lapse-rate) uygularken ham CDS ERA5 model orografisi sıcaklığını verir. Bu nedenle iki seri **asla sessizce birleştirilmez**; ayrı `SourceDataset`/`SourceRevision` olarak korunur.
- **Kritik ampirik bulgu 2 — ERA5 vs. ERA5-Land birikim ve kıyı farkı:**
  - `ssrd` maksimumu ERA5'te `3,63 MJ/m²` (1 saatlik aralık birikimi), ERA5-Land'de `30,60 MJ/m²` (00:00 UTC'den itibaren günlük kümülatif birikim, 01:00 UTC'de sıfırlanır) olarak ölçüldü; ayrı deaccumulation fonksiyonu test edildi.
  - ERA5-Land `420` noktanın `155` deniz pikselinde NaN üretir (kıyı/kara maskesi); ERA5 kara+deniz tam kapsar.
- **Open-Meteo ERA5 çok yıllı tamamlama ilerlemesi (mevcut checkpoint üzerinden, sıfır tekrar indirme):**
  - **2018 (`411.720`), 2019 (`411.720`), 2020 (`412.848`), 2021 (`411.720`)**: **4 tam yıl %100 `COMPLETED`** (kritik 2021 megayangın yılı tamamen tamamlandı!).
  - **2022 (`175.200`, 2/5 batch)**: `PARTIAL` (%100 tamlık); **2023–2025**: Open-Meteo saatlik kotası nedeniyle `PENDING_QUOTA_WINDOW` (kaldığı yerden tek komutla devam edilebilir veya CDS yıllık batch olarak ayrı indirilebilir).
  - Toplam gerçek Open-Meteo ERA5: **`1.823.208` saatlik satır / `20.055.288` değer (`0` eksik)**.

## 3. NASA Earthdata Gerçek Granül, Gözlem Kapsamı (Coverage) ve NDVI/EVI Pilotları

| Ürün | Platform | Granül Kimliği (2022-06-22 / 2022-05) | Boyut | SHA-256 (ilk 16) | Doğrulama Sonucu |
| --- | --- | --- | ---: | --- | --- |
| **`VJ114IMG`** | NOAA-20 | `VJ114IMG.A2022173.0100.002.2024088222000.nc` | `921.236 B` | `9bd7562cd656b3e8` | HDF5/NetCDF-4 `6432×6400`, `343` yangın pikseli |
| **`VJ103IMG`** | NOAA-20 | `VJ103IMG.A2022173.0100.021.2022173061720.nc` | `185,96 MB` | `d598db8df52991f4` | HDF5/NetCDF-4 I-band geolocation, `VJ114IMG` ile birebir eşleşti |
| **`VNP14IMG`** | Suomi-NPP | `VNP14IMG.A2022173.0012.002.2024076150922.nc` | `447.606 B` | `76cb3cfdc12d17a6` | HDF5/NetCDF-4 `6464×6400`, `296` yangın pikseli |
| **`VNP13A1`** | Suomi-NPP | `VNP13A1.A2022137.h20v05.002.2023039011910.h5` | `62,71 MB` | `db1054cd9e9af991` | HDF5 `2400×2400` 500 m 16g NDVI/EVI |

- **Gerçek piksel düzeyi Muğla gözlem kapsamı pilotu (`VJ114IMG` + `VJ103IMG`, 22 Haziran 2022 01:00–01:06 UTC gece geçişi):**
  - Muğla AOI v1 içinde **`94.332` adet 375 m swath pikseli** projekte edildi ve **`229 / 229` primary (10 km)** ile **`813 / 813` sensitivity (5 km)** hücresinin tamamı kapsandı.
  - Resmî VIIRS `fire mask` sınıf dağılımı: `clear_land (5)` = `46.306`, `nominal_confidence_fire (8)` = `48`, `high_confidence_fire (9)` = `2`, `clouds (4)` = `0`, `water (3)` = `24.446`, `bow_tie_deletion (1)` = `23.530`. Açık gözlem fırsatı oranı = **`1,0000`**.
  - **Kritik sınır:** Bu kanıt yalnızca pilot geçişi için geçerlidir; 2018–2025 geri kalan günlerinde `ObservationCoverage = UNKNOWN` korunur ve `0` negatif eğitim etiketi üretilmiştir.
- **Çok yıllı (2018–2025) coverage bütçesi:** ~16.000–20.000 Muğla geçişi için `14IMG` ~11–15 GiB, ancak ham `03IMG` geolocation **~2,6–3,4 TiB**'dir (yerel diskte ham saklanamaz). Uygulanabilir strateji: geçiş bazlı streaming indirme + anlık 229/813 grid Parquet özetleme + geçici `03IMG` temizliği (tepe geçici disk `< 500 MiB`) veya NASA Harmony sunucu tarafı kırpma.
- **NDVI / EVI pilotu (`VNP13A1`, 500 m, 16 günlük, ölçek `0.0001`, dolgu `-15000`):** `1.316.970` iyi kaliteli piksel (`NDVI` ort `0,3636`, medyan `0,3620`, min `-0,7899`, maks `0,9412`; `EVI` ort `0,2503`), `24.323` bulutlu, `263.725` kar/buz. 16 günlük bileşik ürün sızıntı kuralı kilitlidir.

## 4. Tarihsel NWP ve `as-of` Yayın Kanıtı Sonucu

- **NOAA GFS 0,25° & GEFS 0,25° (AWS Open Data, kamu malı):** 22 Haziran 2022 00Z koşusu için `f024`, `f048`, `f072` indeks dosyaları `HTTP 200` döndü ve S3 `Last-Modified` zaman damgaları **aynı gün 03:47–03:59 GMT** (+3,8–4,0 saat) olarak doğrulandı (`VERIFIED_ARCHIVE_METADATA`). 2021–2025 için en güçlü açık `as-of` NWP adayıdır; ancak 2018–2020 bu S3 kovasının dışındadır ve çok yıllı GRIB altkümesi henüz indirilmemiştir.
- **ECMWF Open Data:** Yalnızca son ~4 günlük kayan pencereyi tutar (2018–2025 arşivi yok).
- **Open-Meteo Historical Forecast (2021–2025, `168/168`) & Previous Runs (2024–2025, 24/48/72s, `168/168`):** Gerçek pilot verileri indirildi; bağımsız yayın kanıtı olmadığından **`as_of_eligible = 0`** korunur.

## 5. 10 Ayrı Bilimsel Hazırlık Durumu (Bölüm 35)

| Hazırlık Bayrağı | Durum | Gerekçe |
| --- | --- | --- |
| `HISTORICAL_THERMAL_ARCHIVE_READY` | **`READY`** | 2018–2025 (8/8 yıl, 10.412 AOI / 14.691 bbox tespit, 3 platform, 0 hata) |
| `HISTORICAL_METEOROLOGY_READY` | **`PARTIAL_MULTIYEAR_AND_CDS_PILOT_VERIFIED`** | Open-Meteo ERA5 2018–2021 tam + 2022 %40 + CDS ERA5 & ERA5-Land pilotları tamam; 2022–2025 kalan batch'ler bekliyor |
| `TERRAIN_FEATURES_READY` | **`READY`** | Phase 3C 6 DEM, 4 COG, 1.042 özet korundu |
| `LAND_COVER_READY` | **`READY_STATIC_2021`** | ESA WorldCover 2021 v200 1.042 hücre + ayrı kara/deniz maskesi adayı |
| `VEGETATION_DATA_READY` | **`PILOT_READY_MULTIYEAR_NOT_ACQUIRED`** | VNP13A1 gerçek pilot çözümlendi; çok yıllı seri indirilmedi |
| `COVERAGE_PILOT_READY` | **`READY`** | Gerçek NOAA-20 `VJ114IMG`+`VJ103IMG` 229/813 hücre piksel kapsamı kanıtlandı |
| `MULTI_YEAR_COVERAGE_READY` | **`NOT_ACQUIRED_STREAMING_PLAN_READY`** | 2018–2025 streaming özetleme (16k–20k granül) henüz çalıştırılmadı |
| `HISTORICAL_FORECAST_READY` | **`PILOT_VERIFIED_MULTIYEAR_NOT_ACQUIRED`** | Open-Meteo HF/PR pilotu + NOAA GFS 2021+ S3 doğrulandı; çok yıllı altküme indirilmedi |
| `STRICT_AS_OF_READY` | **`BLOCKED`** | Çok yıllı doğrulanmış NWP altkümesi ve çok yıllı piksel coverage gerekli |
| `TRAINING_READINESS` | **`NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION`** | Yazılım boru hattı `READY`; bilimsel eğitim için çok yıllı coverage + 2022–2025 meteoroloji + as-of NWP kapıları beklenir |

## 6. Depolama, Bütünlük, Testler, Graphify ve Kabul Matrisi

- **Toplam yerel bilimsel depolama (`.local/research/wildfire/`):** **`439,22 MiB`** (`raw`: 356,81 MiB, `processed`: 82,37 MiB, `manifests`: 0,04 MiB — 20 GiB sınırının %2,1'i). **`20` değişmez SHA-256 manifesti**.
- **Donanım:** 15,25 GiB RAM (5,60 GiB boş), 300,74 GiB boş SSD.
- **Bütünlük & Freeze:** Migration head `0010_terrain_raster_foundation` korundu (yeni migration gerekmedi); `apps/web/` `44/44` dosya değişmedi (`0` fark); 156 EFFIS, 1.042 arazi örtüsü, 1.042 topografya, 6 DEM, 4 COG, 63 QA ekran görüntüsü ve 2 referans PNG korundu.
- **Testler & Güvenlik:** `12/12` Phase 4A + 4A-R birim testi, Ruff, Mypy, Gitleaks ve uv-audit doğrulandı.
- **32 Maddelik Kabul Matrisi:** [PHASE_4A_R_ACCEPTANCE_MATRIX.md](PHASE_4A_R_ACCEPTANCE_MATRIX.md)
