# AFET360 — Wildfire Makine Öğrenmesi Model Mimarisi (`WILDFIRE_MODEL_ARCHITECTURE`)

- **Faz:** `WF-4C-PREP` (`REVIEW_REQUIRED` — yalnızca deterministik sentetik veriler)
- **Gerçek Model Eğitimi:** **`NOT_STARTED`** (`real_models_trained = 0`)
- **Kaynak Modüller:** [`adapters.py`](../../apps/api/afet360_api/wildfire_ml/adapters.py), [`predictive_policy.py`](../../apps/api/afet360_api/wildfire_ml/predictive_policy.py), [`trainer.py`](../../apps/api/afet360_api/wildfire_ml/trainer.py)

## 1. Ortak Model Adapter Arayüzü (`WildfireModelAdapter`)

Tüm 5 model ailesi aynı `DatasetBuildResult` sözleşmesi üzerinden beslenir ve 7 standart işlemi uygular:
`validate_config`, `fit`, `predict_proba`, `get_training_metadata`, `get_feature_metadata`, `export_artifact`, `validate_artifact`.

## 2. Beş CPU Model Ailesi (İzole `.venv`, `cpu_threads <= 2`, GPU = `False`)

| # | Model Ailesi | Kütüphane & Sürüm | Lisans | Gerçek Durum | Artifact Formatı |
| --- | --- | --- | --- | --- | --- |
| 1 | `CLIMATOLOGY_BASELINE` | `stdlib-python-3.12` | PSF | `AVAILABLE_CPU` (`global` / `seasonal` / `cell_conditioned`, Laplace smoothing + unseen-cell fallback) | `JSON_NATIVE` |
| 2 | `LOGISTIC_REGRESSION` | `scikit-learn==1.9.1` | `BSD-3-Clause` | `AVAILABLE_CPU` (L2, train-only z-score scaling + imputer + missing indicators + convergence status) | `JSON_NATIVE` |
| 3 | `RANDOM_FOREST` | `scikit-learn==1.9.1` | `BSD-3-Clause` | `AVAILABLE_CPU` (`n_estimators <= 200`, `max_depth <= 16`, `n_jobs <= 2`) | `JSON_NATIVE` (saf JSON ağaç dışa aktarımı) |
| 4 | `XGBOOST_CPU` | `xgboost-cpu==3.4.1` | `Apache-2.0` | `AVAILABLE_CPU` (`binary:logistic`, `tree_method=hist`, `device=cpu`, sıfır CUDA, validation-only early stopping) | `XGBOOST_JSON` |
| 5 | `LIGHTGBM_CPU` | `lightgbm==4.7.0` | `MIT` | `AVAILABLE_CPU` (`objective=binary`, `device_type=cpu`, `deterministic=True`, `force_col_wise=True`) | `LIGHTGBM_TXT` |

Katsayı işaretleri (`LogisticRegression`) ve ağaç impurity/gain önem skorları (`RandomForest`, `XGBoost`, `LightGBM`) metadata'da açıkça **nedensellik kanıtı değildir** şeklinde işaretlenir.
