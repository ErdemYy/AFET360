# AFET360 — WF-4C-PREP Faz Raporu (Machine Learning Training Engine Foundation)

- **Fazlar:** `WF-4B-PREP` = **`ACCEPTED / CLOSED`** (CI `46164369242` `19/19 PASS`) · **`WF-4C-PREP` = `REVIEW_REQUIRED`** · `WF-4D-PREP` = **`NOT_STARTED`** · Gerçek `Phase 4B` = **`NOT_STARTED`**
- **İzole Worktree:** `C:\Users\Erdem\Documents\AFET360-WildfireML` (`antigravity/wf-4b-prep-dataset-foundation`, Staged Draft PR `#8` → `antigravity/phase-4a-wildfire-historical-data`)
- **İzolasyon:** Ana `C:\Users\Erdem\Documents\AFET360` (`806e8286...`, PR `#6`), ana `.venv`, aktif edinim süreçleri, Earthquake freeze (`0ad7dd10...`, PR `#7`, CI `46162614248`) ve `apps/web/` üzerinde **0 değişiklik**.

## 1. İzole ML Ortamı ve Bağımlılık Denetimi

- **Ortam:** `C:\Users\Erdem\Documents\AFET360-WildfireML\.venv` (`Python 3.12.16`, `uv 0.13.9`, `uv.lock` kilitli, disk boyutu **`439,61 MiB`** `<< 2 GiB`, GPU/CUDA/PyTorch/TensorFlow yok).
- **Eklenen CPU ML Paketleri:** `scikit-learn==1.9.1` (`BSD-3-Clause`), `scipy==1.18.1` (`BSD-3-Clause`), `xgboost-cpu==3.4.1` (`Apache-2.0`, sıfır NVIDIA/CUDA, `2,06 MiB` Win / `5,53 MiB` Linux wheel), `lightgbm==4.7.0` (`MIT`, `1,30 MiB` Win / `3,31 MiB` Linux wheel). Toplam indirme `~46,7 MiB << 300 MiB`.
- **Güvenlik Denetimi:** `uv audit --preview` → **`63` paket denetlendi, `0` zafiyet, `0` olumsuz durum**.

## 2. Uygulanan Modüller, CLI ve Doğrulama

- **Modüller (`apps/api/afet360_api/wildfire_ml/`):** `predictive_policy.py`, `training_contracts.py`, `synthetic_v2.py`, `adapters.py`, `trainer.py`.
- **5 CPU Model Ailesi (`n_jobs <= 2`, sıfır pickle):** `CLIMATOLOGY_BASELINE` (`JSON_NATIVE`), `LOGISTIC_REGRESSION` (`JSON_NATIVE`), `RANDOM_FOREST` (`JSON_NATIVE` saf ağaç JSON), `XGBOOST_CPU` (`XGBOOST_JSON`), `LIGHTGBM_CPU` (`LIGHTGBM_TXT`).
- **15 Sentetik Çalıştırma (`5 model × 3 ufuk`):** `15/15` başarılı (`0` başarısız), toplam süre `4,09 s`, OS çalışma kümesi `195,81 MiB`, tepe OS RSS **`211,81 MiB`** (`<< 1 GiB`), artifact dizini `1,35 MiB` (`15/15` SHA-256 doğrulandı), 5/5 modelde tekrar üretilebilirlik farkı **`0,0`** ve bit-birebir artifact eşitliği.
- **CLI ([`scripts/wildfire_model_prep.py`](../../scripts/wildfire_model_prep.py)):**
  ```powershell
  $py = "C:\Users\Erdem\Documents\AFET360-WildfireML\.venv\Scripts\python.exe"
  $cli = "C:\Users\Erdem\Documents\AFET360-WildfireML\scripts\wildfire_model_prep.py"
  & $py $cli list-models
  & $py $cli describe-model --family XGBOOST_CPU
  & $py $cli inspect-readiness
  & $py $cli train-synthetic --family LOGISTIC_REGRESSION --horizon 24
  & $py $cli train-synthetic-all --seed 1042 --cpu-threads 2
  & $py $cli validate-artifacts
  & $py $cli reproduce-synthetic --seed 1042 --cpu-threads 2
  & $py $cli train-real   # Fail-closed exit code 2
  ```
- **Testler:** `pytest tests/wildfire/test_wf_4b_prep_dataset_foundation.py tests/wildfire/test_wf_4c_prep_model_training.py` → **`24/24 PASSED`**, `ruff check` **0 hata**, `ruff format --check` temiz.
- **Gerçek Sınırlar:** `real_models_trained = 0`, `real_negative_labels_generated = 0`, `real_research_predictions_generated = 0`, `automatic_collection = DISABLED`, `WF-4D-PREP = NOT_STARTED`, `Phase 4B = NOT_STARTED`.
