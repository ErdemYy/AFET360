# AFET360 Meteoroloji — MET-9R Bilimsel QA ve Motor Sertleştirme Raporu

**Tarih:** 17 Aralık 2026  
**Branch / PR:** `antigravity/meteorology-met9-verification-calibration` (PR #29)  
**Başlangıç Checkpoint:** `b5f2bc5c16f2e8b77c45d437ee0ecdcc814ecd5b` (CI `49876476844` SUCCESS)  
**Motor Sürümü:** `met9r.verification_engine.v2` (`apps/api/afet360_api/meteorology/verification_engine.py`)  
**Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `official_warning=false`, `forecast_active=false`)

## 1. Kapsam ve Amaç

MET-9 GitHub incelemesinde tespit edilen 4 ana bilimsel bütünlük başlığı, mevcut HTTP API sözleşmelerini kırmadan (`apps/web/` = 0 değişiklik) ve yeni NWP transferi yapmadan (`0 B`) sertleştirilmiştir:
1. Forecast–Station pair bilimsel karşılaştırılabilirliği (`validate_pair_scientific_comparability`, `validate_pair_batch_integrity`, `classify_height_comparability`)
2. Persistence baz hattı zaman sızıntısı ve strict-as-of ayrımı (`PersistenceReferenceRecord`, `compute_baseline_skill`)
3. Ensemble doğrulama üye/roster ve metadata homojenlik bütünlüğü (`EnsembleCaseMetadata`, `_validate_ensemble_cases`, `compute_ensemble_crps`, `compute_rank_histogram`, `compute_spread_skill`, `compute_reliability_diagram`, `compute_fractions_skill_score`)
4. Kronolojik split sızıntı koruması ve başlatma-günü blok bootstrap doğrulaması (`validate_chronological_splits`, `compute_init_day_block_bootstrap_ci`)

## 2. Uygulanan Bilimsel Sertleştirmeler

### 2.1 Forecast–Station Pair Bütünlüğü
- **Naive Timestamp Reddi ve UTC Normalizasyonu:** `_normalize_utc()` tüm `initialization_time_utc`, `valid_time_utc` ve `observation_time_utc` alanlarında `tzinfo is None` veya `utcoffset() is None` değerlerini reddeder (`NAIVE_TIMESTAMP` / `NAIVE_OBSERVATION_TIMESTAMP`) ve zaman dilimli girdileri UTC'ye normalize eder.
- **Negatif Forecast Lead Reddi:** `forecast_lead_hours < 0` veya `(valid_utc - init_utc) < 0` durumları `NEGATIVE_FORECAST_LEAD` ile reddedilir.
- **Gerçek Farkın Yeniden Hesaplanması ve ±30 Dakika Tolerans:** `actual_diff_seconds = (obs_utc - valid_utc).total_seconds()` yeniden hesaplanır; `temporal_diff_seconds` ile uyumsuzluk (`> 1e-3 s`) `TEMPORAL_DIFF_INCONSISTENT`, `abs(actual_diff_seconds) > 1800.0 s` (`MAX_TEMPORAL_TOLERANCE_SECONDS`) ise `TEMPORAL_TOLERANCE_EXCEEDED` olarak reddedilir.
- **Değişken, Birim, Yükseklik ve Birikim Uyumu:** Opsiyonel `observation_variable_id`, `observation_unit`, `forecast_height_m`, `observation_height_m` alanları eklendi. `classify_height_comparability()` eşleşen, uyumsuz ve bilinmeyen yükseklik durumlarını (`MATCHED`, `MISMATCHED`, `UNKNOWN_*`, `INVALID_HEIGHT`) ayırır; `ACCUMULATION` tiplerinde her iki birikim penceresinin sonlu, pozitif ve eşit olması zorunludur.
- **Koordinat, QC, Provenance ve Mükerrer Koruması:** Enlem `[-90, 90]`, boylam `[-180, 180]`, sonlu yükseklikler, `VALID` QC, boş olmayan `source_revision` / `source_asset_hash` / `match_id` zorunlu kılındı. `validate_pair_batch_integrity()` mükerrer `match_id` (`DUPLICATE_MATCH_ID`) ve mükerrer `(station_id, model_id, variable_id, init_utc, valid_utc, forecast_lead_hours)` bileşik anahtarını (`DUPLICATE_STATION_FORECAST_KEY`) reddeder. `match_eligible=True` tek başına bilimsel geçerlilik sağlamaz.

### 2.2 Persistence Leakage ve Strict As-Of Ayrımı
- `compute_baseline_skill()` fonksiyonundaki `baseline_cutoff_valid=True` varsayılanı kaldırıldı (`baseline_cutoff_valid: bool | None = None`).
- `PersistenceReferenceRecord` sözleşmesi eklendi: `source_record_id`, `baseline_observation_time_utc`, `forecast_initialization_time_utc`, `decision_cutoff_time_utc`, `availability_time_utc`, `strict_as_of_availability_proven`.
- `PERSISTENCE` için `persistence_references` verilmeden sızıntısız beceri iddiası üretilmez (`baseline_eligible=False`, `cutoff_accounting_verified=False`, `mse_skill_score=None`).
- Başlatma zamanı veya karar kesim zamanı sonrasındaki gözlem (`obs_utc > init_utc` veya `obs_utc > cutoff_utc`) veya kesim sonrası erişilebilirlik (`avail_utc > cutoff_utc`) `ValueError` ile reddedilir.
- Arşiv gözlem zaman damgası tek başına `strict_as_of_eligible=True` vermez; gerçek tarihsel pilot `strict_as_of_eligible=False` olarak korunur.

### 2.3 Ensemble Verification Bütünlüğü
- `_validate_ensemble_cases()` tüm ensemble fonksiyonlarında (`compute_ensemble_crps`, `compute_rank_histogram`, `compute_spread_skill`) ortak olarak uygulanır:
  - Her vakada `len(ms) == 0` (boş üye) ve `len(ms) > expected_member_count` (üst sınır aşımı — değişken boyutlu setlerde dahi) reddedilir.
  - Tüm üye ve gözlem değerlerinde `math.isfinite` zorunludur (ayrıca `compute_reliability_diagram` ve `compute_fractions_skill_score` içine de eklendi).
  - Mükerrer veya boş üye kimlikleri reddedilir.
  - `EnsembleCaseMetadata` verildiğinde tüm vakaların `(model_id, forecast_lead_hours, native_grid_id, source_revision)` homojenliği doğrulanır.
  - Yalnızca üye sayısının eşit olması `FULL_ROSTER` kanıtı sayılmaz: roster kimlik kanıtı yoksa `UNVERIFIED_EQUAL_SIZE`, üye bileşimi vakalar arasında değişiyorsa `EXPLORATORY_VARIABLE_SIZE`, önceden seçilmiş sabit alt küme doğrulandıysa `CONSISTENT_SUBSET` atanır. `31/31 FULL_ROSTER` iddiası ancak tam 31 üye kimliğinin (`gec00, gep01..gep30`) her vakada birebir kanıtlanmasıyla (`roster_identity_verified=True`) mümkündür.

### 2.4 Chronological Split ve Blok Bootstrap
- `validate_chronological_splits()`: naive zaman damgası, negatif veya nonfinite `min_embargo_hours` / `forecast_horizon_hours`, split içi veya splitler arası mükerrer zaman damgaları ve `train_valid_times` / `validation_valid_times` hedef geçerlilik örtüşmeleri reddedilir.
- `compute_init_day_block_bootstrap_ci()`: `resamples < 1`, nonfinite girdi çiftleri ve nonfinite metrik çıktıları reddedilir. Küçük bağımsız cluster sayısında (`< 2` → `WITHHELD_TOO_FEW_CLUSTERS` ve `CI=None`; `2..7` → `LOW_CLUSTER_COUNT_EXPLORATORY` açık sınırlama notu; `>= 8` → `STANDARD`) güven aralığı dürüstçe etiketlenir.

## 3. Doğrulama Testleri

- `tests/meteorology/test_met9_verification_calibration.py` içine 4 yeni MET-9R bilimsel edge-case test grubu eklendi (`test_met9r_pair_scientific_comparability_hardening`, `test_met9r_persistence_leakage_and_strict_as_of_separation`, `test_met9r_ensemble_integrity_roster_and_metadata`, `test_met9r_chronological_split_and_bootstrap_hardening`).
- Tüm Meteoroloji regresyon paketi (`tests/meteorology/`): **59/59 PASS**.
