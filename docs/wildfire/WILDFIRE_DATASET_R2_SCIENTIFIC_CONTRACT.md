# AFET360 — WF-DATASET-R2 Bilimsel Veri Seti ve Etiket Sözleşmesi

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Kaynak Modüller:** [`contracts.py`](../../apps/api/afet360_api/wildfire_archive/contracts.py) · [`dataset_pipeline.py`](../../apps/api/afet360_api/wildfire_archive/dataset_pipeline.py) · [`feature_store.py`](../../apps/api/afet360_api/wildfire_archive/feature_store.py)

## 1. Üç Ürün Ayrımı (Karşılıklı İkame Yasaktır)

1. `STATIC_WILDFIRE_SUSCEPTIBILITY`: Uzun dönem statik topografya/arazi örtüsü duyarlılığı (`horizons_hours=(0,)`).
2. `DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH`: Gelecek `[t_cutoff, t_cutoff + 24h)` (ve 48/72h) penceresinde doğrulanmış VIIRS aktif yangın kümesi tespit olasılığı; retrospektif reanaliz ile operasyonel NWP tahmin ayrımı zorunludur.
3. `ACTIVE_FIRE_DETECTION`: Uydu geçişi anındaki termal anomali tespiti; gelecek tahmini veya resmî uyarı olarak kullanılamaz.

## 2. 24 Saatlik Hedef Pencere, Devam Eden Yangın Ayrımı ve 7-Durumlu Etiketleme

- Her örnekte `target_window_start_utc = information_cutoff_time` ve `target_window_end_utc = information_cutoff_time + 24h` açıkça kaydedilir.
- Aynı hücrede önceki 48 saatte yangın tespiti varsa `prior_48h_fire_detected_in_cell = true` ve `target_event_type = "CONTINUING_FIRE_CANDIDATE"` işaretlenir; fiziksel tutuşma kataloğu olmadığından `new_ignition_onset_verified = false` korunur.
- Geçerli negatif (`fire_target = 0`, `VALID_OBSERVATION_NO_FIRE_DETECTED`) yalnızca `pass_count >= 2`, `valid_pixel_count >= 50`, `spatial_coverage >= 0.70`, `cloud_fraction <= 0.25`, `fire_mask_valid = true` ve `acquisition_complete = true` koşulları aynı anda sağlandığında üretilir.
- Eksik, bulutlu, yetersiz kapsama veya kısmi pencere gözlemleri `fire_target = None` (`NOT_OBSERVED`, `CLOUD_OBSCURED`, `INVALID_OBSERVATION`, `INSUFFICIENT_COVERAGE`, `UNKNOWN`) olarak kalır.
- Bağımsız yangın olayları (`cluster_independent_fire_events`, 48 saat boşluk kuralı) aynı yangının farklı uydu geçişlerini tek olayda birleştirir.

## 3. Zamansal ve Mekânsal Sızıntı Engeli (6 Zaman Damgası)

Her örnekte `validate_sample_temporal_leakage()` ile `information_cutoff_time`, `observation_time`, `valid_time`, `publication_time`, `revision_availability` ve aylık göstergelerde `period_end_time < information_cutoff_time` doğrulanır.
- Train/Validation/Test ayrımı rastgele yapılamaz (`random_split_prohibited = true`); kronolojik + `>=72h` temporal embargo + olay-gruplu + `%10` mekânsal blok holdout uygulanır.
- Ölçeklendirme, imputasyon, özellik seçimi ve eşik optimizasyonu yalnız `TRAINING_FOLD_ONLY` üzerinden fit edilir.

## 4. Kabul Eşikleri ve Güvenlik Engelleri

- Minimum bağımsız pozitif olay eşiği (`min_positive_events_for_training = 30`), sıfır sızıntı (`temporal == spatial == event_group == 0`), sıfır mükerrer `sample_id` ve gerçek (`is_synthetic == false`) veri şarttır; koşullar sağlanmazsa `MODEL_DATA_INSUFFICIENT` korunur.
- **Güvenlik Bloğu:** `lightgbm==4.7.0` paketinde yamalanmamış `CVE-2026-92786` / `GHSA-fhjh-xqqj-cjf5` açığı bulunduğu için LightGBM model yolu gelecek eğitim aşamasında bloke edilmiştir (`blocked_ml_models`).
