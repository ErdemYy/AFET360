# AFET360 — WF-4D-PREP Kabul Matrisi (50 Kriter)

- **Durum:** `ACCEPTED / CLOSED` (`ML_PREPARATION_FREEZE`; Madde 44 gerçek Review CI `46171695834` `19/19 PASS` ile doğrulandı)
- **Worktree:** `C:\Users\Erdem\Documents\AFET360-WildfireML`
- **Branch / Draft PR:** `antigravity/wf-4b-prep-dataset-foundation` / PR `#8`

| # | Kriter | Durum | Gerçek Kanıt |
| ---: | --- | --- | --- |
| 1 | WF-4C-PREP kapanış denetimi | `PASS` | `docs/reports/WF_4C_PREP_CLOSURE_REPORT.md` + commit `fa1d19de9a9243e647d13a5bb3763c628aff6d9b` |
| 2 | WF-4C-PREP Review CI kanıtı | `PASS` | CI `46167032762` (`19/19 PASS`, `222/222 pytest`, strict `mypy PASS`) `WF_4C_PREP_ACCEPTANCE_MATRIX.md` Madde 37'ye işlendi |
| 3 | Sentetik/gerçek training ayrımı | `PASS` | `trainer.py` aday ve gözlem bazında `DataOrigin.SYNTHETIC` anti-forgery kilidi + `test_forged_manifest_cannot_bypass_real_training_block` PASS |
| 4 | Beş model artifact round-trip | `PASS` | `adapters.py` `load_adapter_from_artifact` + 5/5 modelde 117 held-out örnekte `max_abs_diff = 0.000000000000 <= 1e-6` |
| 5 | Validation reuse koruması | `PASS` | 5 ayrık kronolojik bölüm (`TRAIN`, `MODEL_SELECTION_VALIDATION`, `CALIBRATION`, `THRESHOLD_SELECTION`, `HELD_OUT_TEST`) + `CalibrationLeakageError` / `ThresholdLeakageError` |
| 6 | WF-4C-PREP kapanışı | `PASS` | `WF_4C_PREP_ACCEPTANCE_MATRIX.md` ve `WF_4C_PREP_CLOSURE_REPORT.md` `ACCEPTED / CLOSED` |
| 7 | Wildfire izolasyonu | `PASS` | Ana `AFET360` worktree `806e8286e38c9b893eff4cf7ecbcef39458d754d` temiz, `.venv`/`.env`/runner/checkpoint/PR `#6` dokunulmadı |
| 8 | Earthquake freeze | `PASS` | `AFET360-Earthquake` `0ad7dd10d52866acf09bddf8c080e9d808497d3d` temiz, PR `#7` dokunulmadı, EQ-8 `DEFERRED_UNTIL_USER_CODEX_APPROVAL` |
| 9 | Evaluation input contract | `PASS` | `EvaluationSample` + `join_predictions_by_sample_id` (deterministik `sample_id` birleştirme, tekrar/ufuk/checksum/geçersiz olasılık reddi) |
| 10 | Denominator accounting | `PASS` | `EvaluationDenominatorReport`: `total == eligible + excluded`; `UNKNOWN`, `INSUFFICIENT_OBS`, `NO_OPPORTUNITY`, `PURGED_BUFFER`, `abstained`, `feature_eligible=False` asla negatif olmaz |
| 11 | Average Precision | `PASS` | `compute_average_precision` (basamaklı recall-ağırlıklı), 6/6 sklearn paritesi $\le 10^{-8}$ |
| 12 | Trapezoidal PR-AUC | `PASS` | `compute_trapezoidal_pr_auc` AP'den ayrı raporlanır, `(0.0, 1.0)` ankrajıyla 6/6 sklearn paritesi $\le 10^{-8}$ |
| 13 | ROC-AUC | `PASS` | `compute_roc_auc` mid-rank tie çözümü, tek sınıfta `None` (`UNDEFINED_SINGLE_CLASS`), 6/6 sklearn paritesi $\le 10^{-8}$ |
| 14 | Threshold metrics | `PASS` | `tp/fp/tn/fn`, `precision`, `recall`, `f1`, `f2`, `specificity`, `balanced_accuracy`, `fpr`, `fnr`, tam sınır $p=\tau \Rightarrow \hat{y}=1$ |
| 15 | Brier Score | `PASS` | `compute_brier_score`, 6/6 sklearn paritesi $\le 10^{-8}$ |
| 16 | Brier Skill Score | `PASS` | Aynı `sample_id` paydasında `CLIMATOLOGY_BASELINE` referansı; payda uyuşmazlığı reddi, sıfır baseline Brier `UNDEFINED_ZERO_BASELINE_BRIER` |
| 17 | Log Loss | `PASS` | Sürümlenmiş `eps=1e-15` kırpma, 6/6 sklearn paritesi $\le 10^{-8}$ |
| 18 | Metric reference parity | `PASS` | `test_metric_reference_parity_with_sklearn` 6/6 parametrize senaryo PASS |
| 19 | Calibration contract | `PASS` | `CalibrationRun` saf JSON sözleşmesi (sıfır `pickle`), giriş skoru türü ve SHA-256 kaydı |
| 20 | Platt scaling | `PASS` | `PlattCalibrator` (`RAW_LOGIT`, $n\ge 40$, $\text{pos/neg}\ge 5$), 15/15 sentetik koşuda fit ve doğrulama PASS |
| 21 | Isotonic regression / insufficient-data | `PASS` | `IsotonicCalibrator` (`UNCALIBRATED_PROB`, $n\ge 120$, $\text{pos/neg}\ge 15$); $n=50$ testinde dürüst `CALIBRATION_INSUFFICIENT_SAMPLE` |
| 22 | Reliability diagram | `PASS` | `UNIFORM_FIXED` (10 kutu) + `EQUAL_FREQUENCY`, boş kutular `None`, dolu kutularda Wilson %95 GA + ECE |
| 23 | Threshold selection | `PASS` | 5 politika (`FIXED_05`, `MAX_F1`, `RECALL_CONSTRAINED`, `PRECISION_CONSTRAINED`, `COST_SENSITIVE`) + deterministik tie-breaker |
| 24 | Calibration leakage koruması | `PASS` | `TRAIN`/`HELD_OUT_TEST` üzerinde fit veya seçim `CalibrationLeakageError` / `ThresholdLeakageError` ile engellenir |
| 25 | Test-set freeze | `PASS` | `TestFreezeManifest` + atomik kalıcı `TestFreezeRegistry` (`ledger_path`, `O_CREAT|O_EXCL` kilit, süreç yeniden başlatma / değişen `experiment_id` / kesintili değerlendirme koruması) |
| 26 | Spatial-temporal block bootstrap | `PASS` | `block_bootstrap_metric` (`SPATIOTEMPORAL_BLOCK`, 200 tekrar, %95 GA, `<5` blokta `INSUFFICIENT_BLOCKS`) |
| 27 | Paired model comparison | `PASS` | `paired_block_bootstrap_comparison` aynı `sample_id` + aynı blok çekimi, `zero_in_ci_not_equivalence_note` ve `multiple_testing_note` |
| 28 | Event-level evaluation | `PASS` | `evaluate_event_level`: `TargetClusterRecord` küme tekilleştirme (`detected <= unique`), epizot hassasiyeti, `operational_early_warning_claim=False` |
| 29 | Horizon-specific evaluation | `PASS` | `24h`, `48h`, `72h` ayrı değerlendirilir; karışık ufuk `EvaluationIntegrityError` ile reddedilir |
| 30 | Spatial holdout | `PASS` | `24h` `SPATIAL_BLOCK_HOLDOUT`: `1` tampon blok (`200` örnek) temizlendi, `CLIMATOLOGY_BASELINE` unseen-cell fallback doğrulandı |
| 31 | Selective abstention | `PASS` | 7 nedenli `AbstentionReason`, kaçınılmış örnekler asla negatif sayılmaz (`excluded_abstained`) |
| 32 | Risk-coverage curve | `PASS` | `evaluate_risk_coverage` ($|p-0.5|$ vekili + uyarı notu), `coverage=0.0` noktasında sıfıra bölme yok (`None` risk) |
| 33 | Synthetic evaluation fixture | `PASS` | `synthetic_v3.py` (`wf-4d-prep.synthetic-evaluation.v3`), v1 ve v2 dokunulmadan korundu |
| 34 | Scientific hypothesis mapping | `PASS` | `WILDFIRE_EVALUATION_PROTOCOL.md` Bölüm 6: H1/H2/H3/H5 + koşullu H4/H6 eşlemesi (`NOT_EVALUATED_ON_REAL_DATA`) |
| 35 | Evaluation artifacts | `PASS` | `.local/research/wildfire_ml_prep/synthetic/evaluation/` altında 15 paket + özet JSON, `validate-evaluation-artifacts` `15/15 PASS`, gitignored |
| 36 | Failure handling | `PASS` | Tek sınıf, boş küme, NaN/Inf, sıfır baseline Brier, yetersiz kalibrasyon/blok, tam kaçınma, eksik tahminlerin tümü fail-closed/dürüst |
| 37 | Real evaluation fail-closed | `PASS` | `assert_real_evaluation_blocked` -> `RealEvaluationBlockedError`; CLI `evaluate-real` çıkış kodu `2` |
| 38 | CLI | `PASS` | `scripts/wildfire_evaluation_prep.py` 8/8 komut çalıştırıldı ve doğrulandı |
| 39 | Testler | `PASS` | `pytest`: **48/48 PASSED** (`12` WF-4B + `18` WF-4C + `18` WF-4D), `ruff check`: 0 hata, `scripts/quality.py` kayıtlı |
| 40 | Kaynak bütçesi | `PASS` | Ağ `0 B`, yeni dep `0 B`, disk `1.25 MiB` (`<=250 MiB`), RAM `212.75 MiB` (`<1 GiB`), CPU `2`, GPU `False`, süre `5.69 s` (`<15 dk`) |
| 41 | Graphify | `PASS` | İzole `AFET360-WildfireML/graphify-out/` odak alt-grafı (`FOCUSED_SUBGRAPH_WF4B_WF4C_WF4D_PREP`) + SHA-256 manifest güncellendi (ana graf dokunulmadı) |
| 42 | Security | `PASS` | Sıfır `pickle`, sıfır secret, `uv audit` 0 zafiyet, `.local/` ve artefaktlar Git/Graphify dışında |
| 43 | Frontend freeze | `PASS` | `apps/web/` 0 değişiklik (`git diff --stat 806e8286..HEAD -- apps/web/` boş) |
| 44 | Review CI | `PASS` | Uzak GitHub Actions `AFET360 quality` koşusu **`46171695834`** (`7d3605df57293e284d7af28032747f2ef2440495`): **`19/19 PASS`** (`246/246 pytest`, strict `mypy PASS`, `12/12 vitest`, `3/3 playwright`, `gitleaks/uv-audit/pnpm-audit PASS`) |
| 45 | Gerçek Phase 4B `NOT_STARTED` | `PASS` | Kod, özet JSON ve belgelerde `phase_4b_status = NOT_STARTED` kilitli |
| 46 | Gerçek model training `count=0` | `PASS` | `real_models_trained = 0`, `RealTrainingBlockedError` aktif |
| 47 | Gerçek negative label `count=0` | `PASS` | `real_negative_labels_generated = 0` |
| 48 | Gerçek research prediction `count=0` | `PASS` | `real_research_predictions_generated = 0`, `real_models_evaluated = 0` |
| 49 | Automatic collection `DISABLED` | `PASS` | Otomatik dış veri toplama / scheduler kapalı |
| 50 | Gerçek deney handoff hazır | `PASS` | `docs/wildfire/WILDFIRE_REAL_EXPERIMENT_HANDOFF.md` 12 adımlı geçiş yolu tamamlandı |
