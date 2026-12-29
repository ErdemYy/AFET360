# AFET360 — Orman Yangını Bilimsel Eğitim Veri Seti Şeması (WF-DATASET)

- **Şema Sürümü:** `afet360.wildfire.dataset_sample.v1`
- **Dosya Formatı:** Yıl/ay bölümlü (`partition_key = YYYY-MM`) **Parquet** (`pyarrow`, snappy) + deterministik **JSONL.gz** ve SHA-256 manifesti
- **Drive Hedefi:** `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/batches/`

## 1. Zorunlu Sütun ve Alan Sözleşmesi (`DatasetSampleRecord`)

| Alan | Tip | Açıklama ve Bilimsel Kural |
| --- | --- | --- |
| `sample_id` | `str` | Deterministik benzersiz örnek kimliği (`grid_id + cutoff + horizon`) |
| `grid_id` | `str` | `EPSG:32635` Muğla 10 km (`229`) veya 5 km (`813`) hücre kimliği |
| `spatial_support` | `dict` | CRS (`EPSG:32635`), çözünürlük, geçerli kara alanı, AOI SHA-256 |
| `observation_time` | `datetime (UTC)` | Hedef gözlem penceresi zaman damgası (`>= information_cutoff_time`) |
| `information_cutoff_time` | `datetime (UTC)` | Tahmin başlangıcı bilgi kesme zamanı (tüm girdiler `<= cutoff`) |
| `forecast_horizon` | `int` | Saat cinsinden ufuk (`0` statik/tespit; `24 / 48 / 72` dinamik tahmin) |
| `meteorological_features` | `dict[str, float \| None]` | Sıcaklık, nem, rüzgâr, öncül yağış, FWI girdileri (**sessiz 0 doldurma yasak**) |
| `drought_features` | `dict[str, float \| None]` | Tamamlanmış önceki ay SPI/SPEI/SSMI/bileşik V2 (**günlük çoğaltma yasak**) |
| `vegetation_features` | `dict[str, float \| None]` | VNP13A1 NDVI/EVI (tamamlanmış 16-günlük), WorldCover 2021 sınıf oranları |
| `terrain_features` | `dict[str, float \| None]` | Copernicus DEM GLO-30 yükseklik, eğim, bakı (sin/cos) |
| `fire_target` | `0 \| 1 \| None` | Yalnız `FIRE_DETECTED -> 1`, `VALID_OBSERVATION_NO_FIRE_DETECTED -> 0`, diğer 5 durum `None` |
| `observation_status` | `WildfireObservationStatus` | 7 durumlu taksonomi |
| `label_quality` | `LabelQualityGrade` | `HIGH_VERIFIED`, `MODERATE_VERIFIED`, `CENSORED_OR_PARTIAL`, `REJECTED_INSUFFICIENT` |
| `independent_event_id` | `str \| None` | Aynı yangının farklı uydu geçişlerini birleştiren olay kimliği |
| `source_revision` | `str` | Sağlayıcı ve arşiv revizyon kimliği |
| `provenance` | `dict` | 6-zaman-damgalı izlenebilirlik, algoritmik sürüm, kaynak hash'leri |
| `is_synthetic` | `bool` | Gerçek ve sentetik veri kesin ayrımı (`false` gerçek üretimde) |

## 2. Eksik Veri ve Sızıntı Kuralları

- Eksik gözlemler **asla sessizce `0` ile doldurulmaz** (`None` / `null` korunur).
- Tüm sayısal alanlar sonlu (`finite`) olmalıdır (`NaN`/`Inf` reddedilir).
- `information_cutoff_time > observation_time` Pydantic doğrulayıcı tarafından reddedilir.
