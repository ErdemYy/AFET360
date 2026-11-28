# AFET360 — WF-4D-PREP Seçici Kaçınma (Selective Abstention) ve Risk–Coverage Eğrisi

## 1. Kaçınma Nedenleri Sözleşmesi (`AbstentionReason`)

Model yüksek belirsizlik, eksik/kalitesiz özellik, yetersiz gözlem geçmişi veya dağılım kayması altında zorla olasılık tahmini üretmek zorunda değildir. `EvaluationSample` sözleşmesi açık kaçınma kaydı (`abstained=True`) ile birlikte zorunlu neden kodu (`AbstentionReason`) ister:

- `MISSING_REQUIRED_FEATURES`
- `INVALID_DATA_QUALITY`
- `INSUFFICIENT_OBSERVATION_HISTORY`
- `DISTRIBUTION_SHIFT`
- `HIGH_MODEL_UNCERTAINTY`
- `UNSUPPORTED_EXPERIMENT_CLASS`
- `SCIENTIFIC_READINESS_BLOCKER`

`abstained=True` iken `abstention_reason=None` verilmesi Pydantic model doğrulamasında fail-closed reddedilir.

## 2. Kaçınılmış Örneklerin Muhasebesi

- Kaçınılmış örnekler **asla negatif tahmin ($\hat{y}=0$) veya negatif etiket ($y=0$) olarak işlenmez**.
- `EvaluationDenominatorReport` içerisinde `excluded_abstained` sayacında açıkça raporlanır.
- Bu sayede kaçınma üzerinden sahte yüksek doğruluk veya gizli kaçırılan yangın (missed positive) üretilmesi engellenir.

## 3. Risk–Coverage Eğrisi (`evaluate_risk_coverage`)

- **Belirsizlik vekili (proxy):** Kalibrasyona duyarlı karar sınırı uzaklığı $|p - 0.5|$.
  - **Bilimsel dürüstlük uyarısı:** $|p - 0.5|$ tam epistemik belirsizlik ölçüsü değil, kalibrasyona bağlı bir güven vekilidir (`uncertainty_proxy_caveat` her çıktıda zorunlu olarak taşınır).
- **Kapsama (Coverage):** Belirli bir güven eşiği $c \in \{0.0, 0.1, 0.2, 0.3, 0.4, 0.45\}$ için $|p - 0.5| \ge c$ koşulunu sağlayan örneklerin oranı.
- **Her noktada raporlananlar:**
  - `confidence_threshold`, `coverage`, `abstained_count`, `evaluated_sample_count`,
  - `positive_support`, `negative_support`,
  - `selective_error_rate` (sabit karar eşiği $\tau$ ile),
  - `selective_risk_brier` (kapsanan örnekler üzerinde ortalama Brier hatası).
- **Tam kaçınma / sıfır kapsama sınırı:** Tüm örneklerden kaçınıldığında (`coverage == 0.0`, `evaluated_sample_count == 0`) sıfıra bölme yapılmaz; `selective_error_rate = None` ve `selective_risk_brier = None` döndürülür (sentetik 72h XGBoost $c=0.45$ noktasında fiilen doğrulanmıştır).

## 4. H3 Hipotezi ile İlişki

Gerçek Phase 4D aşamasında H3 hipotezi ("Seçici kaçınma kabul edilebilir kaçırma toleransıyla yanlış alarmı azaltır mı?"), bu modülün ürettiği Risk–Coverage eğrisi ile no-abstention ve eşleştirilmiş kapsama rastgele tabanları karşılaştırılarak test edilecektir.
