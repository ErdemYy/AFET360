# AFET360 — Model Tekrar Üretilebilirlik Raporu (`WILDFIRE_MODEL_REPRODUCIBILITY`)

- **Kaynak İşlev:** `verify_synthetic_reproducibility` ([`trainer.py`](../../apps/api/afet360_api/wildfire_ml/trainer.py))
- **Önceden Kilitli Sayısal Tolerans:** `1e-6` (`max_abs_prediction_diff <= 1e-6`)
- **Test Ortamı:** `C:\Users\Erdem\Documents\AFET360-WildfireML\.venv` (`Python 3.12.16`, `seed=1042`, `cpu_threads=2`, `horizon=24h`, `117` sentetik test örneği)

## 1. Gerçek Ölçülen Tekrar Üretilebilirlik Sonuçları (5/5 Model Ailesi)

| Model Ailesi | Karşılaştırılan Tahmin | Maks. Mutlak Fark | Tolerans (`<= 1e-6`) | Artifact SHA-256 Eşitliği |
| --- | ---: | ---: | --- | --- |
| `CLIMATOLOGY_BASELINE` | 117 | `0.0` | `PASS` | `True` (`b4347d5d9023cd8c...`) |
| `LOGISTIC_REGRESSION` | 117 | `0.0` | `PASS` | `True` (`669fe8fd86fc44b8...`) |
| `RANDOM_FOREST` | 117 | `0.0` | `PASS` | `True` (`88169a4c7e91b570...`) |
| `XGBOOST_CPU` | 117 | `0.0` | `PASS` | `True` (`5438a61b978d713f...`) |
| `LIGHTGBM_CPU` | 117 | `0.0` | `PASS` | `True` (`b67137aa7b53b3ee...`) |

Artifact SHA-256 eşitliği ile tahmin tekrar üretilebilirliği ayrı metrikler olarak izlenir; tüm 5 model ailesi hem tahmin farkı `0.0` hem de bit-birebir artifact SHA-256 eşitliği sağlamıştır.
