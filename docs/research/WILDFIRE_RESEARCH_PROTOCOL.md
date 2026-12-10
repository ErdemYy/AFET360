# AFET360 — Orman Yangını Bilimsel Araştırma Protokolü (`wildfire-research-protocol.v1.0`)

- **Sürüm:** `v1.0` (Phase 4A kilitli araştırma kapsamı · 26 Kasım 2026)
- **Aktif Geliştirme Ajanı:** Google Antigravity
- **İlişkili Protokoller:** [LABELING_PROTOCOL.md](LABELING_PROTOCOL.md) · [DATASET_STRATEGY.md](DATASET_STRATEGY.md) · [FORECAST_TIME_INTEGRITY.md](FORECAST_TIME_INTEGRITY.md) · [SPATIOTEMPORAL_VALIDATION.md](SPATIOTEMPORAL_VALIDATION.md) · [SCIENTIFIC_BOUNDARIES.md](../SCIENTIFIC_BOUNDARIES.md)

> **Kapsam sınırı:** Bu belge Phase 4A araştırma kapsamını kilitler. Model hiperparametreleri, eğitim bölmeleri, negatif eğitim etiketleri, FWI hesaplaması veya araştırma tahmini üretimi bu protokol kapsamında değildir ve Phase 4B/4C onayını bekler.

## 1. Araştırma Sorusu ve Kesin Hedef Değişken

- **Araştırma sorusu:** Muğla araştırma bölgesi (`mugla-research:v1`) üzerinde, belirli bir tahmin başlangıç anından (`forecast_issue_time`) sonraki 24, 48 ve 72 saatlik hedef zaman pencerelerinde, ilgili 10 km ana (ve 5 km duyarlılık) grid hücresinde yeni uygun VIIRS termal anomali kümesi oluşumu hangi tarihsel meteorolojik, topografik, arazi örtüsü ve uydu gözlem kanıtlarıyla bilimsel olarak modellenebilir ve ne ölçüde sızıntısız değerlendirilebilir?
- **Kesin hedef değişken (Target Variable):** Belirli bir `forecast_issue_time` $t$ anından sonraki `[t, t + h)` hedef penceresinde ilgili grid hücresinde **ilk kez gözlenen yeni uygun VIIRS termal anomali kümesi (VIIRS active fire detection cluster)** oluşumu.
- **Kesin kavram ayrımları (korunur):**
  - Bu hedef **doğrulanmış yangın tutuşması değildir**.
  - **Yangının fiziksel yayılım sınırı değildir**.
  - **Yanmış alan büyüklüğü (burned area)** değildir.
  - **Operasyonel afet uyarısı** değildir; AFAD / MGM / OGM yetkili bildirimlerinin yerine geçmez.
  - Hedef tanımında sessiz değişiklik yapılmaz; olası bir değişiklik kullanıcı kararı gerektirir.

## 2. Mekânsal ve Zamansal Çözünürlük

| Boyut | Kilitli Tanım |
| --- | --- |
| **Ana araştırma bölgesi** | Muğla Research AOI v1 (`mugla-research`, OSM relation 223136 sürüm 78, ODbL 1.0 akademik pilot referansı, SHA-256 doğrulamalı) |
| **Analiz CRS** | `EPSG:32635` (WGS 84 / UTM Zone 35N) |
| **Primary grid** | 10 km (`cell_size_m = 10000`, `PROJECTED_SQUARE_V1`, **229 hücre**) |
| **Sensitivity grid** | 5 km (`cell_size_m = 5000`, `PROJECTED_SQUARE_V1`, **813 hücre**) |
| **Tahmin ufukları** | **24 saat**, **48 saat** ve **72 saat** (kümülatif `[t, t+24)`, `[t, t+48)`, `[t, t+72)` ayrı değerlendirilir) |
| **Zamansal çözünürlük** | Meteoroloji: saatlik UTC (`ERA5` 0,25° native grid); Termal tespit: uydu geçiş bazlı UTC (`acq_date` + `acq_time`); Hedef kesimi: günlük UTC `forecast_issue_time` |
| **Aday tarihsel dönem** | **2018-01-01 — 2025-12-31** (8 tam takvim yılı; yangın sezonları ve sezon dışı dönemler birlikte temsil edilir, yalnızca büyük yangın günleri seçilmez) |

## 3. Tahmin Başlangıç Anı, Hedef Penceresi ve Gözlem Uygunluğu

- **Forecast issue time ($t$):** UTC sabit kesim anı. Strict `as-of` deneylerinde tüm girdiler için `availability_time <= t` kanıtı zorunludur (`TEMPORAL_SEMANTICS.md`).
- **Outcome window:** `[t, t + h)` yarı-açık UTC aralığı (`h ∈ {24, 48, 72}` saat).
- **Observation eligibility (Üçlü etiket politikası — Phase 4A'da etiket üretilmez):**
  - `POSITIVE`: İlk uygun VIIRS küme ediniminin `[t, t + h)` penceresine düştüğü ve kalite/maske kabulünden geçen hücre-zaman birimi.
  - `OBSERVED_NEGATIVE`: Yalnızca gerçek uydu geçişi, sensör ayak izi, geolocation ve piksel düzeyi bulut/QA maskesiyle yeterli gözlem fırsatı kanıtlanmış ve yeni tespit bulunmayan hücre-zaman birimi.
  - `UNKNOWN`: Gözlem fırsatı kanıtlanamayan tüm hücreler. FIRMS tespit listesinin boş olması `OBSERVED_NEGATIVE` kanıtı değildir; `UNKNOWN` sessizce `0` yapılamaz.

## 4. Veri Kaynakları, Zamansal Geçerlilik ve Yayın Kanıtı

| Kaynak Sınıfı | Ürün | Veri Kökeni | Yayın Kanıtı | `as_of_eligible` |
| --- | --- | --- | --- | --- |
| Termal tespit arşivi | NASA FIRMS `VIIRS_SNPP_SP` (2018–2025), `VIIRS_NOAA20_SP` (2018-04–2025), `VIIRS_NOAA21_SP` (2023-03–2025) | `OBSERVED` | `UNKNOWN` (Area API `published_at` vermez) | `false` |
| Gözlem kapsamı & bulut | NASA CMR / LAADS DAAC (`VNP03IMG`, `VJ103IMG`, `VJ203IMG`, `CLDMSK_L2_VIIRS_*`, `VNP14IMG`, `VJ114IMG`, `VJ214IMG`) | `METADATA` (piksel `BLOCKED_USER_ACTION`) | `UNKNOWN` | `false` |
| Bağımsız çapraz kontrol | Copernicus EFFIS `ms:modis.ba.poly` (WFS) | `OBSERVED` | `UNKNOWN` | `false` |
| Meteoroloji — Reanalysis | Open-Meteo Archive `era5` (0,25° native grid, saatlik UTC, 2018–2025) | `REANALYSIS` | `UNKNOWN` | `false` (daima) |
| Meteoroloji — Historical Forecast | Open-Meteo Historical Forecast (2021–2025) & Previous Runs (2024–2025, 24/48/72s) | `FORECAST` | `UNKNOWN` | `false` |
| Arazi örtüsü | ESA WorldCover 10 m 2021 `v200` (`N36E027`, CC BY 4.0) | `STATIC_ASSET` | `DOCUMENTED_PROVIDER_POLICY` | `false` (2018–2021 için geriye dönük kullanılamaz) |
| Topografya | Copernicus DEM GLO-30 (Phase 3C, 2011–2015 DSM, `EGM2008`, 1.042 hücre özeti) | `STATIC_ASSET` | `DOCUMENTED_PROVIDER_POLICY` | Statik fiziksel ortak değişken (DSM/tarih sınırı belgeli) |

- **`retrieved_at` kuralı:** İndirme zamanı (`retrieved_at`) hiçbir koşulda `published_at` veya `forecast_initialized_at` yerine kullanılmaz.

## 5. Eksik Veri, Olay Gruplama, Sızıntı Önleme ve Değerlendirme Adayları

- **Eksik veri politikası:** Eksik meteorolojik saatlere veya uydu geçişlerine sahte değer doldurulmaz; eksik sayısı ve oranı her manifestte raporlanır.
- **Olay gruplama politikası (Phase 4B'de uygulanacak):** Çok günlük ve çok uydulu tespitler, aynı fiziksel yangın olayının farklı eğitim/test bölmelerine düşmesini önlemek amacıyla ortak projeksiyonda (`EPSG:32635`) mekân-zaman bağlantılı bileşenlerle gruplanacaktır. Farklı uyduların eşzamanlı tespitleri ham arşivde silinmez.
- **Sızıntı önleme:** Ayrıntılı kurallar [WILDFIRE_LEAKAGE_PREVENTION.md](../WILDFIRE_LEAKAGE_PREVENTION.md) belgesindedir.
- **Değerlendirme dönemi adayları (henüz kilitlenmedi — Phase 4B kararı):** 8 yıllık (2018–2025) arşiv, kronolojik sezon blokları (ör. eğitim 2018–2022, kalibrasyon 2023, tutulmuş test 2024–2025) için aday yapı sunar; ancak kesin split kararı piksel düzeyi coverage ve as-of NWP kapıları açıldıktan sonra Phase 4B'de verilecektir.

## 6. Bilinen Bilimsel Sınırlamalar

1. **Gözlem kapsamı (`ObservationCoverage = UNKNOWN`):** Piksel düzeyi bulut ve aktif yangın maskesi (`CLDMSK_L2_VIIRS_*`, `VNP14IMG`/`VJ114IMG`) ücretsiz NASA Earthdata Login beklediği için denetimli negatif sınıf üretilemez.
2. **Tarihsel NWP yayın zamanı eksikliği:** ERA5 reanalizi retrospektiftir; Open-Meteo Historical Forecast ve Previous Runs bağımsız sağlayıcı yayın zamanı kanıtı içermediğinden `as_of_eligible=false` kalır.
3. **Mekânsal destek farkı:** ERA5 0,25° (~28 km) çözünürlüğü 10 km ve 5 km gridlerden kabaktır; aynı ERA5 pikselini paylaşan hücreler bağımsız meteorolojik gözlem değildir.
4. **Statik raster zaman uyumu:** ESA WorldCover 2021 (referans 2021) 2018–2020 yılları için geçmişte biliniyormuş gibi kullanılamaz; Copernicus DEM 2011–2015 DSM'dir ve `EGM2008` datumundadır.
5. **Termal anomali ≠ yangın olayı:** Tespit satır sayısı bağımsız yangın olayı sayısı değildir; endüstriyel/tarımsal ısı kaynakları ve bulut/tarama kenarı etkileri bulunur.
