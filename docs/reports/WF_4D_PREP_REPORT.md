# AFET360 — WF-4D-PREP Bilimsel Değerlendirme, Kalibrasyon ve Belirsizlik Motoru Raporu

- **Durum:** `REVIEW_REQUIRED`
- **Çalışma ağacı:** `C:\Users\Erdem\Documents\AFET360-WildfireML` (izole worktree)
- **Branch:** `antigravity/wf-4b-prep-dataset-foundation`
- **Staged Draft PR:** `https://github.com/ErdemYy/AFET360/pull/8` (Base: `antigravity/phase-4a-wildfire-historical-data`)
- **Önceki Kapanış Commit'i (WF-4C-PREP Closure):** `fa1d19de9a9243e647d13a5bb3763c628aff6d9b` (`ACCEPTED / CLOSED`)
- **Veri Kapsamı:** Yalnızca sentetik (`DataOrigin.SYNTHETIC`, `wf-4d-prep.synthetic-evaluation.v3`)
- **Bilimsel Sınırlar:** Gerçek Phase 4B `NOT_STARTED`, gerçek model eğitimi `0`, gerçek model değerlendirmesi `0`, gerçek negatif eğitim etiketi `0`, gerçek araştırma tahmini `0`, otomatik dış veri toplama `DISABLED`, `apps/web/` değişikliği `0`.

## 1. Geliştirilen Mimari Bileşenler

| Modül | Sorumluluk |
| --- | --- |
| `apps/api/afet360_api/wildfire_ml/evaluation_contracts.py` | 15+ sıkı Pydantic sözleşmesi (`EvaluationSample`, `EvaluationDenominatorReport`, `ClassificationMetricResult`, `CalibrationRun`, `ThresholdSelectionResult`, `BootstrapConfidenceInterval`, `PairedModelComparison`, `EventLevelEvaluationResult`, `RiskCoverageCurve`, `TestFreezeManifest`) + çekirdek `EvaluationRecord` uyumu |
| `apps/api/afet360_api/wildfire_ml/metrics.py` | Deterministik `sample_id` birleştirme, tam payda muhasebesi, sklearn-pariteli ($\le 10^{-8}$) step AP, ayrı trapezoidal PR-AUC, ROC-AUC, Brier, aynı-payda BSS, sürümlenmiş Log Loss (`eps=1e-15`), Reliability Diagram (uniform & equal-frequency, Wilson %95 GA, boş kutu `None`), sentetik köken kilidi |
| `apps/api/afet360_api/wildfire_ml/calibration.py` | `PlattCalibrator` (`RAW_LOGIT`, $n\ge 40$, $\text{pos/neg}\ge 5$), `IsotonicCalibrator` (`UNCALIBRATED_PROB`, $n\ge 120$, $\text{pos/neg}\ge 15$), `CALIBRATION` dışına sızıntı kilidi (`CalibrationLeakageError`), `THRESHOLD_SELECTION` kalibrasyon seçimi ve 5 eşik politikası (`ThresholdLeakageError`) |
| `apps/api/afet360_api/wildfire_ml/uncertainty.py` | Mekânsal-zamansal blok bootstrap (`min_blocks=5`), ortak paydalı eşleştirilmiş model karşılaştırması, küme-tekilleştirilmiş olay düzeyi değerlendirme (`operational_early_warning_claim=False`), Risk–Coverage eğrisi ve sıfır-kapsama koruması, `TestFreezeRegistry` (sessiz mutasyon + gerçek tek-kullanım kilidi) |
| `apps/api/afet360_api/wildfire_ml/synthetic_v3.py` | v1/v2'ye dokunmadan 24 hücre, 6 blok (1 tampon + 3 kıyı düşük piksel), 50 tarih (2022–2025), 5 ayrık kronolojik bölümlü sentetik v3 fikstürü |
| `apps/api/afet360_api/wildfire_ml/evaluator.py` | `RealEvaluationBlockedError`, 15 koşuluk uçtan uca sentetik değerlendirme paketi + 24h `SPATIAL_BLOCK_HOLDOUT` + SHA-256 `validate_evaluation_artifacts` |
| `scripts/wildfire_evaluation_prep.py` | 8 CLI komutu (`describe-metrics`, `inspect-readiness`, `evaluate-synthetic`, `evaluate-synthetic-all`, `calibrate-synthetic`, `compare-synthetic-models`, `validate-evaluation-artifacts`, `evaluate-real`) |

## 2. Kalite, Test ve Doğrulama Özeti

- **Pytest (hedefli tüm wildfire hazırlık paketleri):** **48 / 48 PASSED** (`12` WF-4B-PREP + `18` WF-4C-PREP + `18` WF-4D-PREP; `8.65 s`).
  - 6/6 scikit-learn metrik referans eşdeğerlik testi (`perfect`, `inverted`, `constant`, `imbalanced`, `tied_scores`, `hand_verified`) $\le 10^{-8}$ mutlak toleransla geçti.
  - Test yazımı sırasında iki gerçek uç-durum yakalanıp düzeltildi: (1) `compute_trapezoidal_pr_auc` başlangıç noktası `sklearn.metrics.precision_recall_curve` ile tam uyumlu `(recall=0.0, precision=1.0)` olarak sabitlendi; (2) `compute_denominator_report` içinde `feature_eligible=False` örneklerinin `excluded_scientific_blocker` sayacına yönlendirilmesi sertleştirildi.
- **Ruff lint & format:** 0 hata.
- **AST strict-mypy tip açıklaması taraması:** Tüm WF-4D-PREP modüllerinde 0 eksik argüman/dönüş tipi (tam strict `mypy` uzak Linux CI'da doğrulanacaktır; yerel Windows WDAC kısıtı nedeniyle yerel `mypy` atlanmıştır).
- **Sentetik 15 koşuluk paket:** `15/15` değerlendirme, `30/30` kalibrasyon, `36/36` eşleştirilmiş blok bootstrap, `24h` mekânsal holdout, `15/15` SHA-256 artefakt doğrulaması `PASS`.
- **Gerçek değerlendirme fail-closed:** `evaluate-real` -> `BLOCKED (INSUFFICIENT_PUBLICATION_EVIDENCE)`, çıkış kodu `2`, `real_models_evaluated = 0`.
- **Kaynak kullanımı:** Harici ağ `0 B`, yeni bağımlılık `0 B`, ek değerlendirme disk `1.25 MiB` (`<= 250 MiB`), tepe işlem belleği `212.75 MiB` (`< 1 GiB` tercih / `< 2 GiB` sert sınır), CPU thread `2`, GPU `False`, toplam süre `5.69 s` (`<< 15 dk`).

## 3. Bilimsel Sınırlar ve Açık Riskler

- Sentetik v3 verisi küçük test örneklemi (`138–143` uygun örnek) içerdiğinden Isotonic kalibrasyon bazı 24h modellerde Brier skorunu iyileştirirken uç olasılıklar (`0`/`1`) yüzünden `Log Loss` değerini yükseltmiştir; gerçek fazda Platt vs Isotonic seçimi Brier + Log Loss birlikte izlenerek yapılmalıdır.
- Uzak Review CI sonucu final push sonrasında güncel commit SHA üzerinden ayrıca doğrulanacaktır.

Detaylı kanıtlar: [Kabul Matrisi](WF_4D_PREP_ACCEPTANCE_MATRIX.md) · [Sentetik Doğrulama](../wildfire/WILDFIRE_SYNTHETIC_EVALUATION_VALIDATION.md) · [Gerçek Deney Handoff](../wildfire/WILDFIRE_REAL_EXPERIMENT_HANDOFF.md)
