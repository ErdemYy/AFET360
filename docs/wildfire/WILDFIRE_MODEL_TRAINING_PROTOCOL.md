# AFET360 — Wildfire Model Eğitim Protokolü (`WILDFIRE_MODEL_TRAINING_PROTOCOL`)

- **Kaynak Modüller:** [`trainer.py`](../../apps/api/afet360_api/wildfire_ml/trainer.py), [`predictive_policy.py`](../../apps/api/afet360_api/wildfire_ml/predictive_policy.py)

## 1. Ufuk Bazlı Ayrı Modelleme (Horizon Isolation)

- `24`, `48` ve `72` saat ufukları birbirinden ayrı `DatasetBuildResult` ve ayrı `ModelTrainingConfig` çalıştırmalarıyla eğitilir (`5 model × 3 ufuk = 15` sentetik çalıştırma adayı).
- Farklı ufukların tek eğitim tablosunda bağımsız satırlar gibi karıştırılması `TrainingGateError("Horizon isolation violated")` ile reddedilir.
- Multi-output / multi-task öğrenme bu fazda uygulanmaz.

## 2. Tahmin Özelliği İzin Listesi (Predictive Feature Allowlist)

Özellik sicilinde (`46` özellik) bulunmak otomatik model girdisi izni sağlamaz:
- `label`, `target_cluster_ids`, `outcome_coverage*`, `coverage_status`, `pass_count`, `valid_pixel_count`, `fire_mask_valid`, `negative_label_generation_blocked`, `split`, `cell_id` ve gelecek revizyon alanları `FeaturePolicyError` ile kesin olarak reddedilir.
- `STRICT_AS_OF_FORECAST_RESEARCH` deneyinde tüm reanalysis özellikleri (`ERA5`, `ERA5-Land`) ve doğrulanmış yayın kanıtı olmayan ürünler engellenir.
- Mekânsal holdout deneylerinde hücre/koordinat ezberleme (`latitude`, `longitude`, `cell_id`, `spatial_block`) engellenir.

## 3. Yalnız-Eğitim Ön İşleme ve Sınıf Dengesizliği

- `TrainingOnlyPreprocessor` mevcut `TrainingOnlyImputer` bileşenini yeniden kullanır; medyan, ortalama, standart sapma ve sabit-özellik tespiti yalnızca `split == "TRAIN"` üzerinde fit edilir (`VALIDATION`/`TEST` gelirse `PreprocessingLeakageError`).
- `UNKNOWN` ve `INSUFFICIENT_OBSERVATION` etiketleri eğitim paydasından dışlanır; asla negatif sınıf yapılmaz.
- Sınıf ağırlıklandırması (`NONE`, `BALANCED`, `BOUNDED_POS_WEIGHT <= 20.0`) yalnızca `TRAIN` dağılımından hesaplanır; `VALIDATION` ve `TEST` dağılımı değiştirilmez, SMOTE uygulanmaz ve ağırlıklı skorların kalibre olasılık olmadığı metadata'da korunur.

## 4. Hata Yönetimi (15 Fail-Closed Senaryo)

Boş eğitim split'i, tek-sınıf eğitim verisi (`INSUFFICIENT_SAMPLE`), eksik özellik, geçersiz `NaN/Inf`, yanlış özellik sırası, yanlış ufuk, dataset/split checksum uyuşmazlığı, sızıntı tespiti, desteklenmeyen deney sınıfı, yakınsamama (`MAX_ITER_REACHED`), süre/RAM aşımı, eksik kütüphane (`BLOCKED_DEPENDENCY`) ve bozuk artifact durumlarında sahte artifact veya varsayılan olasılık üretilmez.
