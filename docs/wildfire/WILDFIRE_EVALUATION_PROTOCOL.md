# AFET360 — WF-4D-PREP Bilimsel Değerlendirme Protokolü (`wf-4d-prep.evaluation.v1`)

> [!IMPORTANT]
> Bu protokol **yalnızca WF-4D-PREP sentetik hazırlık altyapısını** ve gelecekte kullanıcı onaylı gerçek deneylere (Phase 4B/4C/4D) geçiş için önden kilitlenmiş bilimsel değerlendirme kurallarını tanımlar.
> **Gerçek Wildfire Phase 4B başlatılmamıştır (`NOT_STARTED`).** Sentetik sonuçlar gerçek Muğla orman yangını araştırma bulgusu değildir ve tez hipotezlerini (H1–H6) kanıtlamaz.

## 1. Kapsam, Sürüm ve Bilimsel Sınırlar

- **Protokol sürümü:** `wf-4d-prep.evaluation.v1`
- **Uygulama modülleri:**
  - `apps/api/afet360_api/wildfire_ml/evaluation_contracts.py`
  - `apps/api/afet360_api/wildfire_ml/metrics.py`
  - `apps/api/afet360_api/wildfire_ml/calibration.py`
  - `apps/api/afet360_api/wildfire_ml/uncertainty.py`
  - `apps/api/afet360_api/wildfire_ml/synthetic_v3.py`
  - `apps/api/afet360_api/wildfire_ml/evaluator.py`
  - `scripts/wildfire_evaluation_prep.py`
- **Veri kökeni sınırı:** WF-4D-PREP aşamasında yalnızca `DataOrigin.SYNTHETIC` girdileri değerlendirilebilir. Gerçek (`OBSERVED`, `FORECAST`, `REANALYSIS`, `DERIVED`) girdiler `RealEvaluationBlockedError` ile fail-closed reddedilir (`evaluate-real` CLI çıkış kodu: `2`).
- **Bilimsel ayrım:** Resmî uyarı (AFAD/MGM/OGM) ile araştırma amaçlı olasılıksal çıktı birbirinden kesin olarak ayrıdır. Çıktılar operasyonel erken uyarı iddiası taşımaz (`operational_early_warning_claim=False`).

## 2. Beş Ayrık Bölüm (5-Partition) Protokolü ve Validation Reuse Koruması

WF-4C-PREP kapanış denetiminde tespit edilen `VALIDATION` bölümünün hem model seçimi hem kalibrasyon hem de karar eşiği seçimi için tekrar kullanılması (validation reuse / iyimserlik sızıntısı) riskini ortadan kaldırmak için WF-4D-PREP beş kronolojik ve ayrık bölüm uygular:

| Bölüm (`EvaluationPartition`) | Amaç | Kullanım Sınırı |
| --- | --- | --- |
| `TRAIN` | Ön işleme fit (`TrainingOnlyPreprocessor`) + model eğitimi | Kalibrasyon ve eşik seçimine kesinlikle kapalıdır (`CalibrationLeakageError`) |
| `MODEL_SELECTION_VALIDATION` | Model hiperparametre ve aile karşılaştırması | Test değerlendirmesinden izoledir |
| `CALIBRATION` | Post-hoc kalibrasyon fit (`PlattCalibrator`, `IsotonicCalibrator`) | `TRAIN` veya `HELD_OUT_TEST` üzerinde fit yasaktır |
| `THRESHOLD_SELECTION` | Kalibrasyon yöntemi seçimi (`RAW`/`PLATT`/`ISOTONIC`) + 5 karar eşiği politikası | `HELD_OUT_TEST` üzerinde eşik veya kalibratör seçimi yasaktır (`ThresholdLeakageError`) |
| `HELD_OUT_TEST` | Dondurulmuş (`TestFreezeManifest`) nihai değerlendirme | Sessiz yeniden ayarlama yasaktır (`TestFreezeViolationError`) |
| `PURGED_BUFFER` | Ufuk örtüşmesi veya mekânsal tampon temizlik bölgesi | Değerlendirme paydasından (denominator) daima dışlanır |

Her bölüm sınırında ufuk uzunluğuna (24/48/72 saat) göre zaman sızıntısını önleyen temizlik (horizon overlap purge) uygulanır; hiçbir hedef kümesi (`TargetClusterRecord`) aynı anda eğitim ve değerlendirme taraflarında paylaşılmaz.

## 3. Deterministik Değerlendirme Girdi Sözleşmesi (`EvaluationSample`)

- Tahminler ve gerçek gözlem etiketleri **asla liste sırasıyla eşleştirilmez**; yalnızca `sample_id` üzerinden deterministik birleştirme (`join_predictions_by_sample_id`) yapılır.
- Birleştirme kapısı şu hataları fail-closed reddeder (`EvaluationIntegrityError`):
  - Tekrarlı `sample_id` (etiket veya tahmin tarafında),
  - Ufuk uyuşmazlığı (`24h`/`48h`/`72h` karışımı yasaktır),
  - `dataset_checksum` uyuşmazlığı,
  - `NaN`, `Inf` veya `[0, 1]` dışı olasılık değeri.
- Eksik tahminler sessizce `0.0` veya negatif sınıf sayılmaz; `excluded_missing_prediction` sayacına yazılır.

## 4. Payda Muhasebesi (`EvaluationDenominatorReport`)

Tüm değerlendirme çıktılarında tam payda muhasebesi zorunludur:

`total_candidates == eligible_total + excluded_total`

- **Uygun (`eligible_total`):** Yalnızca `POSITIVE` veya `OBSERVED_NEGATIVE` etiketli, `feature_eligible=True`, `abstained=False`, `scientific_blocker=None`, `PURGED_BUFFER` dışı ve geçerli `[0, 1]` tahminine sahip örnekler.
- **Dışlanan (`excluded_total`):**
  - `excluded_unknown` (`ObservationLabel.UNKNOWN`)
  - `excluded_insufficient_observation` (`INSUFFICIENT_OBSERVATION`, `EXCLUDED_NON_WILDFIRE_SOURCE`)
  - `excluded_no_opportunity` (`CoverageStatus.NO_OPPORTUNITY` ve pozitif değil)
  - `excluded_purged_buffer`
  - `excluded_missing_prediction` / `excluded_invalid_prediction`
  - `excluded_abstained`
  - `excluded_scientific_blocker` (`feature_eligible=False` veya bilimsel engel)
- Bilinmeyen, gözlenmemiş veya kaçınılmış örnekler **asla** negatif etikete dönüştürülmez. Yüksek dışlama oranında (`> %25`) otomatik `coverage_limitation_warning` üretilir.

## 5. Çekirdek Bilim Sözleşmesi Uyumluluğu

`ClassificationMetricResult.to_science_evaluation_record(...)` metodu, çekirdek `afet360_api.science.research.EvaluationRecord` şemasıyla tam uyumlu kayıt üretir (`evaluation_mode=EvaluationMode.SYNTHETIC`).

## 6. Araştırma Hipotezleri (H1–H6) ile Değerlendirme Eşlemesi

`docs/research/RESEARCH_HYPOTHESES.md` belgesindeki tez hipotezleri bu motorun ölçüm modüllerine şu şekilde eşlenir (sentetik koşular **yalnızca boru hattı doğrulamasıdır**, hiçbir hipotez henüz test edilmemiştir):

| Hipotez | Tez Sorusu | WF-4D-PREP Ölçüm Mekanizması | Mevcut Durum |
| --- | --- | --- | --- |
| **H1** | Çok kaynaklı girdiler (NWP + vejetasyon/topoğrafya) meteoroloji-only tabanına ek değer sağlar mı? | Ortak `sample_id` paydasında `paired_block_bootstrap_comparison` (`average_precision`, `brier_score`) + eksik-özellik ablasyon karşılaştırması | `NOT_EVALUATED_ON_REAL_DATA` |
| **H2** | ML modelleri mevsimsel/klimatoloji ve FWI tabanlarını aşar mı? | Aynı paydada `CLIMATOLOGY_BASELINE` (ve gerçek fazda FWI) ile `brier_skill_score`, `average_precision`, eşik `precision/recall/FPR` ve eşleştirilmiş blok bootstrap GA | `NOT_EVALUATED_ON_REAL_DATA` |
| **H3** | Seçici kaçınma (abstention) kabul edilebilir kaçırma toleransıyla yanlış alarmı azaltır mı? | `evaluate_risk_coverage` (Risk–Coverage eğrisi), sabit karar eşiğinde kapsama–seçici hata/Brier takası, kaçınılmış örneklerin ayrı muhasebesi | `NOT_EVALUATED_ON_REAL_DATA` |
| **H4** | Dış bölgeye (Muğla dışı izinli bölge) genelleme başarısı nedir? | `SPATIAL_BLOCK_HOLDOUT` + tampon blok dışlaması (`buffer_blocks_excluded`), mekânsal genelleme farkı ve prevalans raporlaması | `NOT_EVALUATED_ON_REAL_DATA` (Koşullu genişletme) |
| **H5** | Reanaliz (ERA5/ERA5-Land) ile yayımlanmış arşiv tahmini (strict as-of GFS) skorları farklı mı? | `ExperimentClass.RETROSPECTIVE_EXPLANATORY` ve `STRICT_AS_OF_FORECAST_RESEARCH` şerit ayrımı + ortak hücre/zaman penceresinde iki taraflı `paired_block_bootstrap_comparison` | `NOT_EVALUATED_ON_REAL_DATA` |
| **H6** | Yangın sonrası (post-fire) girdiler ikincil duyarlılığa bilgi katar mı? | Olay/havza düzeyinde blok bootstrap ve `event_level_evaluation` iskeleti (nedensel estimand kurulmaz) | `NOT_EVALUATED_ON_REAL_DATA` (Koşullu genişletme) |

İlgili belgeler: [Metrikler](WILDFIRE_CLASSIFICATION_METRICS.md) · [Kalibrasyon](WILDFIRE_CALIBRATION_METHOD.md) · [Eşik Seçimi](WILDFIRE_THRESHOLD_SELECTION.md) · [Blok Bootstrap](WILDFIRE_BLOCK_BOOTSTRAP_METHOD.md) · [Olay Düzeyi](WILDFIRE_EVENT_LEVEL_EVALUATION.md) · [Seçici Kaçınma](WILDFIRE_SELECTIVE_ABSTENTION.md) · [Test Freeze](WILDFIRE_TEST_SET_FREEZE.md)
