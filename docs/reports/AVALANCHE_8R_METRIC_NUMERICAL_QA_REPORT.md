# AFET360 — AVALANCHE-8R Metrik Sayısal Doğrulama QA Raporu (`AVALANCHE_8R_METRIC_NUMERICAL_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av8r.model_verification.v2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Deterministik ve Kategorik Metrikler (R06)

- **Sıkı İkili Etiket Doğrulaması:** `compute_categorical_metrics()` ve `compute_probabilistic_metrics()` yalnızca tamsayı `0` ve `1` değerlerini kabul eder (`bool`, `-1`, `2`, `0.5`, `NaN`, `inf`, string `ValueError` ile reddedilir).
- **Deterministik Giriş QA:** `compute_deterministic_metrics()` non-finite (`NaN`, `±inf`) ve `bool`/sayısal olmayan girişleri `ValueError` ile reddeder; `None` değerleri `n_missing_skipped` altında raporlar.
- **Kesin F1 Tanımı:** `F1 = 2*TP / (2*TP + FP + FN)`. Örnek: `TP=0, FP=2, FN=2` durumunda payda `4 > 0` olduğundan geçerli `F1 = 0.0` döndürülür (yanlışlıkla `NULL` yapılmaz); yalnızca `2*TP + FP + FN == 0` olduğunda `NULL` döner.

## 2. Olasılıksal Metrikler, Tie-Aware PR ve Brier Skill Score (R07–R10)

- **Olasılık Aralığı (R07):** `[0.0, 1.0]` dışındaki veya non-finite olasılıklar sessizce kırpılmaz, doğrudan `ValueError` ile reddedilir. `n_bins >= 1` pozitif tamsayı zorunludur ve `reliability_bin_total_count == n_valid` birebir korunur.
- **Log Loss Epsilon Politikası:** `LOG_LOSS_EPSILON = 1e-12` (`CLIP_EXTREME_0_1_PROBABILITIES_BY_EPSILON_1E_12`) yalnız `0.0` ve `1.0` uç olasılıklarında `log(0)` tekilliğini önlemek için uygulanır ve çıktıda açıkça raporlanır.
- **Tie-Aware ROC-AUC ve Skor-Gruplu PR (R08):**
  - ROC-AUC Mann-Whitney U (`+0.5` eşitlik katkısı) ile sıradan bağımsızdır.
  - Eşit olasılık skorları aynı skor grubunda toplanır; **`average_precision`** (basamaklı AP) ile **`pr_auc_trapezoidal`** (trapezoidal alan) ayrı alanlarda raporlanır. Eşit skorlu örneklerin sırası değiştirildiğinde metrikler bit-birebir değişmez kalır.
- **Bağımsız Brier Skill Score Referansı (R09):** Held-out değerlendirme kümesinin kendi pozitif oranını referans alan sızıntı kaldırılmıştır (`in_sample_evaluation_base_rate_used_for_bss = False`). `reference_from_training_period=True`, geçerli `reference_prob`, `reference_artifact_id` ve `reference_baseline_version` sağlanmadıkça `brier_skill_score = NULL` döndürülür.
- **Kalibrasyon Eğimi/Kesimi Ayrımı (R10):** Olasılık ölçeğindeki OLS regresyonu `probability_scale_ols_slope` / `probability_scale_ols_intercept` olarak ayrılmıştır; gerçek lojistik kalibrasyon çalıştırılmadığından `logistic_calibration_slope = NULL`, `logistic_calibration_intercept = NULL`, `logistic_calibration_executed = False` korunur.
- **Analitik Referans Kontrolü:** Mevcut `numpy==2.5.5` ile Brier, Reference Brier, BSS ve OLS slope/intercept değerleri `abs_tol = 1e-5..1e-6` içinde doğrulandı (`test_r06_r07_r08_r09_r10_*` PASS). Yeni üretim bağımlılığı eklenmedi.

## 3. PRA / Runout Eksik & Sansürlü Geometri (R11) ve Cluster Bootstrap (R12)

- **6 Geometri Durumu:** Gözlenen geometri yok (`NOT_VALIDATED_NO_OBSERVED_*`), CRS uyuşmazlığı (`CRS_MISMATCH_REJECTED`), tahmin artifact'ı eksik (`PREDICTED_ARTIFACT_MISSING` -> tüm metrikler `NULL`, kesinlikle `IoU=0.0` değil), geçersiz geometri (`INVALID_GEOMETRY_REJECTED`), ortak mekânsal destek yok (`MISSING_SPATIAL_EVALUATION_SUPPORT`), geçerli boş tahmin (`VALID_EMPTY_PREDICTION_GEOMETRY` -> `IoU=0.0`). Sınır sansürlü runout (`boundary_censored=True`) durumunda endpoint ve along-track hatası `NULL` (`CENSORED_ENDPOINT_NOT_DIRECTLY_COMPARABLE`) döndürülür.
- **Cluster Bootstrap QA (R12):** Non-finite girdi, boş grup ID ve `< 10` tekrar reddedilir. Farklı grup büyüklüklerinde `POOLED_SAMPLE_MEAN` (`4.5`) ile `EQUAL_WEIGHT_GROUP_MEAN` (`9.0`) açıkça ayrılır. `10` bağımsız grup eşiği `AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD` olarak belgelenir; yöntem adı, tekrar sayısı, seed ve geçerli tekrar sayısı (`valid_replicates_count`) kaydedilir.
