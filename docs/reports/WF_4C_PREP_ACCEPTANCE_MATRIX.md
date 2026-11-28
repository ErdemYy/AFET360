# AFET360 — WF-4C-PREP Kabul Matrisi (43 Madde)

- **Önceki Faz:** `WF-4B-PREP` (**`ACCEPTED / CLOSED`** — CI `46164369242` `19/19 PASS`)
- **Aktif Faz:** `WF-4C-PREP` (**`ACCEPTED / CLOSED`** — CI `46167032762` `19/19 PASS` on `63c96caf0fd2f217f1d0b6f4ca9b93dcecc1d689`, 5/5 artifact round-trip `0.0` fark) · **WF-4D-PREP:** Başlatıldı (kapanış sonrası) · **Gerçek Phase 4B:** `NOT_STARTED`

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | WF-4B-PREP regression testleri | `PASS` | `12/12 PASSED` (CI `46164369242` `210/210 pytest` + yerel `.venv`) |
| 2 | Staged CI desteği | `PASS` | `AFET360 quality` PR `#8` üzerinde `19/19 PASS` (`46164369242`) |
| 3 | Mypy doğrulaması | `PASS` | Uzak CI `mypy apps/api/afet360_api` strict `PASS` (`15,491 s`; yerel WDAC bypass edilmedi) |
| 4 | Outcome coverage leakage koruması | `PASS` | `LEAK_OUTCOME_COVERAGE_IN_FEATURES` + `test_outcome_coverage_and_future_prior_coverage_rejected` |
| 5 | WF-4B-PREP kapanışı | `PASS` | `WF_4B_PREP_CLOSURE_REPORT.md`, commit `e9de47b41a2dcb036b8549ca68b098dd692ad14b` (`ACCEPTED / CLOSED`) |
| 6 | Wildfire acquisition izolasyonu | `PASS` | Ana `C:\Users\Erdem\Documents\AFET360` (`806e8286...`), `.venv`, `.env`, süreçler ve PR `#6` `0` değişiklik |
| 7 | Earthquake freeze | `PASS` | `0ad7dd10...`, PR `#7` CI `46162614248` `SUCCESS`, `EQ-8` ertelenmiş, `0` değişiklik |
| 8 | İzole ML environment | `PASS` | `C:\Users\Erdem\Documents\AFET360-WildfireML\.venv` (`Python 3.12.16`, `439,61 MiB`, `uv.lock` kilitli) |
| 9 | Dependency security | `PASS` | `uv audit --preview`: `63` paket, `0` zafiyet; BSD-3/Apache-2.0/MIT; sıfır CUDA/PyTorch/TF |
| 10 | Model adapter contract | `PASS` | `WildfireModelAdapter` 7 metotlu ortak arayüz (`adapters.py`) |
| 11 | Climatology baseline | `PASS` | `ClimatologyBaselineAdapter`: global/seasonal/cell-conditioned, train-only, unseen-cell fallback |
| 12 | Logistic Regression | `PASS` | `LogisticRegressionAdapter` (`scikit-learn==1.9.1`, L2, train-only scaling, convergence takibi) |
| 13 | Random Forest | `PASS` | `RandomForestAdapter` (`scikit-learn==1.9.1`, `n_jobs <= 2`, saf JSON ağaç serileştirmesi) |
| 14 | XGBoost | `PASS` | `XGBoostAdapter` (`xgboost-cpu==3.4.1`, `hist/cpu`, validation-only early stopping, `XGBOOST_JSON`) |
| 15 | LightGBM | `PASS` | `LightGBMAdapter` (`lightgbm==4.7.0`, `deterministic=True`, `cpu`, `LIGHTGBM_TXT`) |
| 16 | Horizon-specific training | `PASS` | `24/48/72s` ayrı çalıştırmalar (`15/15` sentetik run) + `Horizon isolation violated` engeli |
| 17 | Predictive feature allowlist | `PASS` | `resolve_predictive_feature_allowlist`: etiket/outcome/memorization alanları fail-closed reddedilir |
| 18 | Train-only preprocessing | `PASS` | `TrainingOnlyPreprocessor` (`TrainingOnlyImputer` + z-score + sabit özellik + missing indicator) |
| 19 | Class imbalance handling | `PASS` | Train-only ağırlıklandırma, `VAL`/`TEST` değişmez, SMOTE yok, kalibrasyon uyarısı |
| 20 | Split leakage protection | `PASS` | Fit öncesi `detect_feature_leakage` + `detect_split_leakage` yeniden doğrulanır |
| 21 | Synthetic fixture | `PASS` | v1 (`288`) korundu + yeni `wf-4c-prep.synthetic.v2` (`24` hücre, 2 sezon, `24/48/72s`) |
| 22 | Training configuration | `PASS` | Değişmez `ModelTrainingConfig`, `config_hash()` kütüphane sürümüne duyarlı |
| 23 | Experiment tracking | `PASS` | `ExperimentRunRecord`: `SYNTHETIC_SMOKE_TEST`, `scientific_validation_succeeded=False` |
| 24 | Model registry | `PASS` | `to_science_model_version()` & `to_science_model_artifact()` ile `science.research` uyumu |
| 25 | Artifact security | `PASS` | Sıfır pickle across all 5 models, SHA-256 doğrulama, `.pkl/.joblib` reddi, arşiv yazma engeli |
| 26 | Reproducibility | `PASS` | 5/5 model ailesi `max_abs_prediction_diff = 0.0 <= 1e-6` ve `artifact_sha256_equal = True` |
| 27 | Synthetic inference | `PASS` | `SyntheticInferenceRecord` (`DataOrigin.SYNTHETIC`, `is_operational_fire_probability=False`) |
| 28 | Failure handling | `PASS` | Tek sınıf, boş split, checksum/order/horizon/NaN/tamper/leakage/nonconvergence test edildi |
| 29 | Real dataset fail-closed | `PASS` | `RealDatasetBlockedError` + `build-real` exit `2` |
| 30 | Real training fail-closed | `PASS` | `RealTrainingBlockedError` + `train-real` exit `2` (bypass edilemez) |
| 31 | CLI | `PASS` | `scripts/wildfire_model_prep.py` 8/8 komut doğrulandı |
| 32 | Regression testleri | `PASS` | `24/24 PASSED` (`12` WF-4B-PREP + `12` WF-4C-PREP), `ruff` `0` hata |
| 33 | Kaynak bütçesi | `PASS` | OS tepe RSS `211,81 MiB << 1 GiB`, `.venv` `439,61 MiB << 2 GiB`, indirme `~46,7 MiB << 300 MiB`, `4,09 s` |
| 34 | Graphify | `PASS` | İzole focused subgraph `AFET360-WildfireML/graphify-out/` güncellendi + tam SHA-256 doğrulandı |
| 35 | Security gates | `PASS` | `git diff --check`, secret scan `0`, `uv audit` `0` zafiyet, artifact/venv Git dışı |
| 36 | Frontend freeze | `PASS` | `apps/web/` = `0` dosya değişikliği |
| 37 | Review CI | `PASS` | GitHub Actions `46167032762` (`AFET360 quality`, **19/19 PASS**, `222/222 pytest`, strict `mypy PASS` on `63c96caf0fd2f217f1d0b6f4ca9b93dcecc1d689`) |
| 38 | WF-4D-PREP NOT_STARTED | `PASS` | Yalnızca fizibilite (`WF_4D_PREP_FEASIBILITY.md`); değerlendirme motoru yazılmadı |
| 39 | Phase 4B NOT_STARTED | `PASS` | Gerçek Wildfire Phase 4B başlatılmadı |
| 40 | Gerçek negative label count = 0 | `PASS` | `0` |
| 41 | Gerçek model training count = 0 | `PASS` | `0` (`15` yalnızca sentetik smoke run) |
| 42 | Gerçek research prediction count = 0 | `PASS` | `0` |
| 43 | Automatic collection DISABLED | `PASS` | `automatic_collection_enabled = false` |
