# AFET360 — Bilimsel Sızıntı Koruma Protokolü (`WILDFIRE_LEAKAGE_PROTECTION`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/leakage.py`](../../apps/api/afet360_api/wildfire_ml/leakage.py)

## 1. Fail-Closed Sızıntı Kuralları

`detect_feature_leakage` ve `detect_split_leakage` aşağıdaki ihlalleri yakaladığında `build_wildfire_dataset` fail-closed `LeakageGateError` fırlatır:

| Kural ID | Şiddet | Engellenen Sızıntı Senaryosu |
| --- | --- | --- |
| `LEAK_CENTERED_ROLLING_WINDOW` | `CRITICAL` | Merkezli yuvarlanan pencere (`temporal_window_mode == "CENTERED"`) |
| `LEAK_FUTURE_OBSERVATION_TIME` | `CRITICAL` | Outcome penceresi içindeki hotspot'un feature olarak kullanılması (`observed_at >= forecast_issue_time`) |
| `LEAK_FUTURE_VALID_END` | `CRITICAL` | Gelecekte tamamlanacak NDVI bileşiğinin (`valid_end > forecast_issue_time`) kullanılması |
| `LEAK_FUTURE_FORECAST_RUN` | `CRITICAL` | `forecast_run_time > forecast_issue_time` |
| `LEAK_REANALYSIS_IN_STRICT_AS_OF` | `CRITICAL` | ERA5 / ERA5-Land yeniden analizinin `STRICT_AS_OF_FORECAST_RESEARCH` deneyine girmesi |
| `LEAK_MISSING_PUBLICATION_EVIDENCE` | `CRITICAL` | GFS veya NDVI için `VERIFIED_PUBLICATION_PROOF` yokken (ör. yalnızca S3 `Last-Modified`) strict-as-of kullanımı |
| `LEAK_POST_ISSUE_PUBLICATION` | `CRITICAL` | Yayın tarihi `forecast_issue_time` sonrasına düşen ürün (ör. Ekim 2022 yayımlı WorldCover 2021'in Temmuz 2022 strict-as-of deneyinde kullanımı) |
| `LEAK_TRAIN_OUTCOME_OVERFLOW` | `CRITICAL` | `TRAIN` örneğinin `outcome_end > train_end` taşması |
| `LEAK_VAL_OUTCOME_OVERFLOW` | `CRITICAL` | `VALIDATION` örneğinin `outcome_end > val_end` taşması |
| `LEAK_CLUSTER_CROSS_SPLIT` | `CRITICAL` | Aynı `EventCluster` kimliğinin birden fazla split'te yer alması |
| `LEAK_SPATIAL_GRID_HIERARCHY_OVERLAP` | `CRITICAL` | Aynı `10 km` fiziksel bölgenin (veya bağlı `5 km` alt hücrelerinin) farklı mekânsal split'lere düşmesi |

## 2. Ön-İşleme Sızıntısı Koruması

`TrainingOnlyImputer.fit()` yalnızca `TRAIN` satırlarını kabul eder; doğrulama/test satırı verildiğinde `PreprocessingLeakageError` fırlatır.
