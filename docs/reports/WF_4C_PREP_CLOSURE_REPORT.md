# AFET360 — WF-4C-PREP Nihai Kapanış Raporu (Closure Report)

- **Faz:** `WF-4C-PREP` (**`ACCEPTED / CLOSED`**)
- **Review Head SHA:** `63c96caf0fd2f217f1d0b6f4ca9b93dcecc1d689` (Staged Draft PR `#8`, baz: `antigravity/phase-4a-wildfire-historical-data`)
- **Review CI Kanıtı:** GitHub Actions **`46167032762`** (`AFET360 quality` — **`19/19 PASS`**, `222/222 pytest`, `12/12 Vitest`, `3/3 Playwright`, strict `mypy PASS`, `gitleaks PASS`, `uv-audit PASS 63 paket / 0 zafiyet`)
- **Sonraki Faz:** `WF-4D-PREP` (sentetik değerlendirme, kalibrasyon ve belirsizlik motoru — kullanıcı onayıyla başlatıldı) · Gerçek `Phase 4B` = **`NOT_STARTED`**

## 1. Gerçek vs. Sentetik Eğitim Hazırlığı Açıklaması (Bölüm 6)

Önceki teslim özetindeki ifade netleştirilmiş ve kod düzeyinde güçlendirilmiştir:
- **`train_synthetic_model`:** Geçerli ve eksiksiz `DataOrigin.SYNTHETIC` veri setlerini **kabul eder** (`15/15` sentetik smoke run başarılıdır); buna karşın üst-düzey `config.data_origin`, `dataset.manifest.data_origin`, herhangi bir `candidate.data_origin` veya herhangi bir `FeatureObservation.data_origin` değeri `DataOrigin.SYNTHETIC` dışında ise **`RealTrainingBlockedError`** ile fail-closed reddeder (sahte üst-düzey manifest ile bypass girişimi `test_forged_manifest_cannot_bypass_real_training_block` testiyle kapatılmıştır).
- **`train-real` ve `build-real`:** Gerçek bilimsel veri seti ve gerçek model eğitimi için daima non-zero exit code **`2`** (`BLOCKED`) döndürür.

## 2. Beş Model Ailesi Artifact Round-Trip Doğrulaması (Bölüm 7)

Her model ailesi için `fit -> export_artifact -> SHA-256 doğrulama -> taze instance (load_adapter_from_artifact) -> aynı 117 sentetik held-out örnekte inference` karşılaştırması gerçekleştirildi (önceden kilitli tolerans `<= 1e-6`, sıfır `pickle`/`joblib`):

| Model Ailesi | Format | Artifact SHA-256 (ilk 16) | Karşılaştırılan Örnek | Maks. Mutlak Fark (`<= 1e-6`) | Durum |
| --- | --- | --- | ---: | ---: | --- |
| `CLIMATOLOGY_BASELINE` | `JSON_NATIVE` | `b4347d5d9023cd8c` | 117 | `0.000000000000` | `PASS` |
| `LOGISTIC_REGRESSION` | `JSON_NATIVE` | `669fe8fd86fc44b8` | 117 | `0.000000000000` | `PASS` |
| `RANDOM_FOREST` | `JSON_NATIVE` | `88169a4c7e91b570` | 117 | `0.000000000000` | `PASS` |
| `XGBOOST_CPU` | `XGBOOST_JSON` | `5438a61b978d713f` | 117 | `0.000000000000` | `PASS` |
| `LIGHTGBM_CPU` | `LIGHTGBM_TXT` | `b67137aa7b53b3ee` | 117 | `0.000000000000` | `PASS` |

> **Güvenlik Sınırı:** SHA-256 doğrulaması güvenilir manifest kaynağını gerektirir; `.pkl`/`.pickle`/`.joblib`/`.dill` dosyaları reddedilir. `XGBOOST_CPU` ve `LIGHTGBM_CPU` yan dosyaları (`.meta.json`) `best_iteration` ve `TrainingOnlyPreprocessor` JSON durumunu taşır.

## 3. Validation Reuse Riski ve WF-4D-PREP 5-Bölümlü Protokolü (Bölüm 8)

`XGBoostAdapter` validation-only early stopping kullandığından aynı validation kümesinin hem early stopping, hem kalibrasyon fit'i hem de karar eşiği seçimi için tekrar kullanımı iyimser değerlendirme yanlılığı üretir. Bu nedenle WF-4D-PREP için mevcut v1 (`288`) ve v2 (`2.160`) fixture'larını koruyarak 5 ayrık kronolojik bölümlü (`TRAIN`, `MODEL_SELECTION_VALIDATION`, `CALIBRATION`, `THRESHOLD_SELECTION`, `HELD_OUT_TEST`) ayrı `wf-4d-prep.synthetic-evaluation.v3` fixture'ı tasarlanmıştır; her bölüm sınırı horizon purge/embargo ve `TargetClusterRecord` tekilliği ile korunur.

## 4. 10 Maddelik WF-4C-PREP Kapanış Kapısı

| # | Kapanış Koşulu | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | Güncel Review CI doğrulandı | `PASS` | CI `46167032762` (`19/19 PASS`) |
| 2 | Kabul matrisi güncellendi | `PASS` | `WF_4C_PREP_ACCEPTANCE_MATRIX.md` madde 37 `PASS` |
| 3 | Beş model ailesi korunuyor | `PASS` | 5/5 CPU adaptörü `AVAILABLE_CPU` |
| 4 | Artifact round-trip doğrulandı | `PASS` | 5/5 model `max_abs_diff = 0.0 <= 1e-6`, `18/18` pytest |
| 5 | Gerçek dataset & training fail-closed | `PASS` | `RealDatasetBlockedError`, `RealTrainingBlockedError`, sahte manifest engeli |
| 6 | Validation reuse riski belgelendi | `PASS` | 5-partition ayrımı (Bölüm 3) |
| 7 | Wildfire acquisition izolasyonu korundu | `PASS` | `C:\Users\Erdem\Documents\AFET360` (`806e8286...`) `0` değişiklik |
| 8 | Earthquake freeze korundu | `PASS` | `0ad7dd10...`, PR `#7`, `EQ-8` ertelenmiş |
| 9 | Frontend freeze korundu | `PASS` | `apps/web/` `0` dosya değişikliği |
| 10 | Güvenlik kapıları başarılı | `PASS` | Sıfır pickle, `gitleaks PASS`, `uv-audit 0` zafiyet |
