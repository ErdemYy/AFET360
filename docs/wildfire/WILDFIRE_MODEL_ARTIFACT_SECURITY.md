# AFET360 — Model Artifact Güvenlik Politikası (`WILDFIRE_MODEL_ARTIFACT_SECURITY`)

- **Kaynak Modül:** [`adapters.py`](../../apps/api/afet360_api/wildfire_ml/adapters.py)
- **Saklama Dizini (Gitignored & İzole):** `.local/research/wildfire_ml_prep/synthetic/` (ana wildfire bilimsel arşivine yazım `_safe_artifact_dir` tarafından `ArtifactSecurityError` ile engellenir).

## 1. Sıfır Pickle / Sıfır Güvenilmeyen Deserializasyon

Beş model ailesinin tamamı kütüphane-yerel ve/veya saf JSON serileştirme kullanır; hiçbir model için `.pkl`, `.pickle`, `.joblib` veya `.dill` kullanılmaz:

| Model Ailesi | Format | Güvenlik Özelliği |
| --- | --- | --- |
| `CLIMATOLOGY_BASELINE` | `JSON_NATIVE` | Saf JSON tablo; kod yürütme riski yok |
| `LOGISTIC_REGRESSION` | `JSON_NATIVE` | Saf JSON katsayı + kesme + `TrainingOnlyPreprocessor` JSON |
| `RANDOM_FOREST` | `JSON_NATIVE` | Tüm karar ağaçlarının saf JSON düğüm/eşik dizileri (sıfır pickle/joblib) |
| `XGBOOST_CPU` | `XGBOOST_JSON` | `booster.save_model(json)` yerel XGBoost JSON + meta JSON |
| `LIGHTGBM_CPU` | `LIGHTGBM_TXT` | `booster_.save_model(txt)` yerel LightGBM metin modeli + meta JSON |

## 2. Doğrulama Kapıları (`validate_artifact`)

- Yasaklı uzantılar (`.pkl`, `.pickle`, `.joblib`, `.dill`) anında `ArtifactSecurityError` fırlatır.
- Her yüklemeden önce dosya SHA-256 özeti `ModelArtifactMetadata.sha256` ile doğrulanır; 1 baytlık değişiklik dahi reddedilir.
- Dış kaynaktan rastgele model ağırlığı indirilmez ve hiçbir artifact Git'e eklenmez.
