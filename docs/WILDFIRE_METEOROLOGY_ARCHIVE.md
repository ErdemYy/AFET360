# AFET360 — Phase 4A.3 Tarihsel Meteoroloji Arşivi ve As-Of Değerlendirmesi

- **Tarih:** 26 Kasım 2026
- **Kapsam:** Reanalysis (Sınıf A), Historical Forecast / Previous Runs (Sınıf B) ve Live Forecast (Sınıf C) kesin ayrımı. **Bu fazda FWI hesaplanmamıştır.**

## 1. Meteorolojik Kaynak Sınıfları ve Bilimsel Ayrım

| Sınıf | Ürün | Veri Kökeni | Yayın Kanıtı | `as_of_eligible` | Kullanım Sınırı |
| --- | --- | --- | --- | --- | --- |
| **A. Historical Reanalysis** | Open-Meteo Archive `era5` (ECMWF ERA5 0,25°, saatlik UTC) | `REANALYSIS` | `UNKNOWN` | **`false` (daima)** | Geçmiş atmosferin yeniden analizidir; operasyonel tahmin yerine geçmez. Yalnızca retrospektif fiziksel taban ve FWI duyarlılığı için kullanılır. |
| **B. Historical Forecast / Previous Runs** | Open-Meteo Historical Forecast (2021–2025) & Previous Runs (2024–2025, 24/48/72s) | `FORECAST` | `UNKNOWN` | **`false`** | Historical Forecast ardışık koşuların ilk saatlerinden derlenmiştir; Previous Runs 2024+ için 24/48/72 saatlik offset sunar ancak bağımsız sağlayıcı yayın zamanı (`published_at`) kanıtı yoktur. |
| **C. Live Forecast** | Phase 2B Open-Meteo `icon_global` (3 nokta, 1.314 değer — korundu) | `FORECAST` | `UNKNOWN` | **`false`** | Canlı pilot verisi; tarihsel arşivden ayrı tutulur. |

- **`retrieved_at` kuralı:** İndirme zamanı hiçbir zaman `published_at` veya `forecast_initialized_at` yerine kullanılmaz.
- **Open-Meteo `era5_land` vs `era5` doğrulama bulgusu:** Canlı probta Open-Meteo `era5_land` (0,1°) uç noktasının Muğla için `precipitation`, `surface_pressure`, `wind_speed_10m`, `wind_direction_10m`, `wind_gusts_10m` ve `shortwave_radiation` değişkenlerinde `0/48` dolu (tümü `null`) döndüğü; buna karşılık `era5` (0,25°) uç noktasının **11 temel değişkenin tamamında `48/48` (%100) dolu** döndüğü kanıtlandı. Doğrudan Copernicus CDS `reanalysis-era5-land` NetCDF erişimi ücretsiz CDS hesabı bekler (`BLOCKED_USER_ACTION`). Bu nedenle birincil açık araştırma arşivi olarak `era5` (0,25°) seçilmiştir.

## 2. Native 0,25° Mekânsal Örnekleme Stratejisi

- 229 primary (10 km) ve 813 sensitivity (5 km) hücresinin her biri için kör biçimde tekrarlayan API çağrısı yerine, Muğla AOI v1'i kapsayan **`47` benzersiz native 0,25° (~28 km) ERA5 grid noktası** hesaplanmıştır (`era5-native-mapping.v1`, en yakın native piksel eşleştirmesi).
- **Paylaşılan piksel şeffaflığı:** En fazla **`9` primary (10 km) hücresi** ve **`30` sensitivity (5 km) hücresi** aynı 0,25° ERA5 pikselini paylaşır. Eşleştirme tablosunda (`era5_native_grid_mapping.json`) her hücre için `requested_lat/lon`, `native_lat/lon`, `distance_km` ve `shared_cells_on_same_native_pixel` saklanır; aynı pikseli kullanan hücreler bağımsız meteorolojik ölçüm gibi sunulmaz.

## 3. Gerçek ERA5 Reanalysis Edinim Özeti (Muğla, 47 Native Nokta, 11 Değişken)

Değişkenler: `temperature_2m` (°C), `relative_humidity_2m` (%), `dew_point_2m` (°C), `precipitation` (mm — önceki saat toplamı, birikimli değil), `surface_pressure` (hPa), `wind_speed_10m` (km/h → `wind_speed_10m_ms` m/s), `wind_direction_10m` (° → türetilmiş `u10_ms`, `v10_ms`), `wind_gusts_10m` (km/h), `soil_moisture_0_to_7cm` (m³/m³), `soil_temperature_0_to_7cm` (°C), `shortwave_radiation` (W/m²).

*Not: FWI için gerekli 4 girdi (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`, `precipitation`) eksiksiz mevcuttur; ancak Phase 4A kapsamı gereği FWI hesaplanmamıştır.*

| Yıl | Durum | Tamamlanan Batch (47 nokta = 5 batch) | Saatlik Nokta Satırı | Değişken Değeri | Tamlık (%) | Sıkıştırılmış Boyut | SHA-256 (ilk 16) |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| **2018** | `COMPLETED` | 5 / 5 | 411.720 | 4.528.920 | 100,00 | 16,52 MiB | `2f4a0d7f78ca951f` |
| **2019** | `COMPLETED` | 5 / 5 | 411.720 | 4.528.920 | 100,00 | 16,51 MiB | `1a544ba07211988c` |
| **2020** | `COMPLETED` | 5 / 5 | 412.848 | 4.541.328 | 100,00 | 16,54 MiB | `1197887dd678243e` |
| **2021** | `PARTIAL` | 4 / 5 (40 / 47 nokta) | 350.400 | 3.854.400 | 100,00 (edinilenlerde) | 14,05 MiB | `59831b0d19294db8` |
| **2022–2025** | `PENDING_QUOTA_WINDOW` | 0 / 5 (yıl başı) | 0 | 0 | — | — | — |
| **Toplam (Gerçek Edinilen)** | **Kısmi (3 tam + 1 kısmi yıl)** | **19 / 40** | **1.586.688** | **17.453.568** | **100,00** | **63,62 MiB** | — |

- **Kota açıklaması:** Open-Meteo ücretsiz ticari olmayan saatlik ağırlıklı kotası (5.000 ağırlıklı çağrı/saat) 19. batch sonunda dolmuştur (`HTTP 429`). `era5_checkpoint.json` sayesinde sonraki saatlik kota penceresinde `python -m scripts.wildfire_phase4a meteorology` yeniden çalıştırıldığında 2018–2021'in tamamlanmış 19 batch'i tekrar indirilmeden kalan 21 batch (2021 son batch + 2022–2025) kaldığı yerden tamamlanabilir. Kısmi edinim tamamlanmış 8 yıl olarak gösterilmemiştir.

## 4. Historical Forecast & Previous Runs (24 / 48 / 72 Saat) ve 30 Kasım 2026 ICON Takibi

- **Canlı erişim doğrulaması (`provider_probe_results.json`, saatlik kota öncesi):**
  - `historical-forecast-api` (Muğla merkez): **2021, 2022, 2023, 2024 ve 2025** Temmuz örneklerinin tamamında `HTTP 200` ve 4 çekirdek değişkende `24/24` dolu değer döndü.
  - `previous-runs-api` (Muğla merkez): **2024 ve 2025** Temmuz örneklerinde `temperature_2m`, `previous_day1` (24s), `previous_day2` (48s) ve `previous_day3` (72s) için `HTTP 200` ve `24/24` dolu değer döndü.
  - 2018–2020 dönemi için Historical Forecast / Previous Runs NWP arşivi mevcut değildir; 2024–2025 Previous Runs kayıtlarında dahi bağımsız `published_at` kanıtı bulunmadığından **`as_of_eligible = false` (0 uygun kayıt)** korunur.
- **30 Kasım 2026 Open-Meteo DWD ICON Native Grid Değişikliği:** Henüz gerçekleşmemiştir (`UPCOMING_NOT_YET_OCCURRED`). 30 Kasım 2026 itibarıyla `dwd_icon_global`/`eu`/`d2` düzenli enlem-boylam ızgarasından native üçgensel/ikosahedral ızgaraya geçecektir; model/grid sürüm metadata'sı ayrı korunur ve farklı sürümler sessizce aynı bilimsel seriye karıştırılmaz.


## 5. Phase 4A-R2 Güncellemesi — 2018–2022 Tamamlama, CDS Denetimi ve NOAA GFS 0,25° GRIB2 Pilotu

- **Open-Meteo ERA5 (2018–2022 Tamamlandı):** 2022 yılı 5/5 batch tamamlanarak **5 tam yıl (2018–2022)** = **`2.059.728` saatlik nokta-satır / `22.657.008` değer** (`%100` tamlık, `0` eksik) arşive alındı. 2023–2025 `PENDING_QUOTA_WINDOW` olarak checkpoint'te bekler.
- **CDS ERA5-Land Pilot Denetimi:** `2020-07-15` NetCDF dosyasında `420 × 24 = 10.080` grid-time örneği (`6.360` geçerli kara + `3.720` deniz NaN) = `90.720` toplam skaler (`57.240` geçerli kara skaler) ve `ssrd` günlük birikiminin **`01:00 UTC`** saatinde sıfırlandığı doğrudan doğrulandı. Open-Meteo vs CDS `1,9264 °C` sıcaklık farkı, bağımsız orografi doğrulaması yapılana kadar DEM lapse-rate hipotezi olarak sınıflandırılmıştır.
- **Gerçek NOAA GFS 0,25° GRIB2 Byte-Range Pilotu (`2022-06-22 00Z`):** `f024/f048/f072` lead'lerinde 5 hedef mesaj (`TMP`, `RH`, `UGRD`, `VGRD`, `APCP`) `10,34 MiB` transferle indirilip 96-hücrelik Muğla ızgarasında decode edildi (`efektif lead: 20,21 / 44,15 / 68,02 sa`). 2021–2025 yıllık GFS+GEFS `HTTP 200` doğrulandı; S3 `Last-Modified` backfill'i kriptografik olarak dışlayamadığından `strict_as_of_eligible_count = 0` korunur. [Phase 4A-R2 raporu](reports/PHASE_4A_R2_REPORT.md)

## 5. Phase 4A-R3 CDS ERA5-Land Aylık Üretim, Open-Meteo 2023 Devamı ve GFS Üretim Bulguları

- **CDS ERA5-Land Aylık Üretim (`cds_client.py`):** CDS v2 istek maliyet sınırı nedeniyle 9 değişken 5 grup (`<= 2` değişken/istek) halinde edinildi. Artık yıl **`2020-02`** (`696` sa, `4,66 MiB`, `18×30=540` ızgara noktası / `332` geçerli kara + `208` deniz NaN, `375.840` grid-time satır / `3.382.560` toplam skaler / `2.079.648` geçerli kara skaler, `ssrd` 29/29 ve `tp` 28/29 `00:00→01:00 UTC` sıfırlama doğrulamalı) tamamlandı; `2021-07` `1/5` grupta checkpoint'li. 96 ay tahmini **`0,437 GiB`**. Reanalysis olduğu için `as_of_eligible=false` korunur.
- **Open-Meteo ERA5 2023–2025 Devamı:** 2023 `3/5` batch tamamlanarak toplam arşiv **`2.322.528` saatlik satır / `25.547.808` skaler değer** (`%100` tamlık, `0` eksik) oldu. Kalan batch'ler resmî kota sınırında checkpoint'te korunur; CDS verisi üzerine yazılmaz.
- **NOAA GFS 0,25° Deterministik Üretim (`gfs_pilot.py`):** 2021–2025 AWS S3 günlük arşiv erişimi **`1.826/1.826` gün (`%100`)** doğrulandı. `06:00 UTC` aday issue time için `00Z` `f012/f030/f054/f078` ile Temmuz 2021'den `6` tam gün (`2021-07-01..06`, `120` mesaj, `82,45 MiB → 39 KiB`, `APCP` birikim aralığı korunarak) edinildi; GEFS hariç tutuldu ve `strict_as_of_eligible = 0` korundu. 4 lead × 5 değişkenle tüm 1.826 gün `24,50 GiB` (>20 GiB sınırı), 2021–2025 Mayıs–Ekim (`920` gün) **`12,35 GiB <= 20 GiB`** olarak ölçüldü. [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md)
