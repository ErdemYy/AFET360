# AFET360 — Wildfire Model Sicili ve Deney İzleme (`WILDFIRE_MODEL_REGISTRY`)

- **Kaynak Modül:** [`training_contracts.py`](../../apps/api/afet360_api/wildfire_ml/training_contracts.py)

## 1. Mevcut `science.research` Sicili ile Birebir Uyum

Yeni paralel bir model sicili oluşturulmamıştır. Her `ExperimentRunRecord` ve `ModelArtifactMetadata`:
- `to_science_model_version()` ile doğrudan mevcut `afet360_api.science.research.ModelVersion` sözleşmesine,
- `to_science_model_artifact()` ile doğrudan mevcut `afet360_api.science.research.ModelArtifact` sözleşmesine dönüşür.

## 2. Değişmez Konfigürasyon ve Çalıştırma Kimliği

- `ModelTrainingConfig.config_hash()`: model ailesi, algoritma sürümü, kütüphane sürümü, hiperparametreler, `dataset_id`, `dataset_checksum`, `feature_allowlist`, `feature_order`, `horizon`, `experiment_class`, `split_id`, `split_checksum`, `random_seed`, `cpu_threads` ve ağırlık stratejisinin deterministik SHA-256 özetidir. Kütüphane sürümü değiştiğinde yeni çalıştırma kimliği oluşur.
- `training_succeeded` ile `scientific_validation_succeeded` (`Literal[False]`) birbirinden ayrı tutulur; WF-4C-PREP içindeki tüm başarılı koşumlar **`RunStatus.SYNTHETIC_SMOKE_TEST`** olarak etiketlenir ve `CalibrationStatus.UNCALIBRATED` / `evaluation_status = "NOT_EVALUATED"` taşır.
