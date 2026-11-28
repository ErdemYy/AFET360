# AFET360 — WF-4D-PREP Olasılık Kalibrasyonu ve Güvenilirlik Diyagramı Yöntemi

## 1. Kalibrasyon Sözleşmesi ve Sızıntı Koruması

Post-hoc kalibrasyon modülü (`apps/api/afet360_api/wildfire_ml/calibration.py`), yalnızca ham skorlardan iyi kalibre edilmiş olasılık haritalaması üretmek üzere tasarlanmıştır:

- **Sıkı bölüm kuralı:** Kalibratörler **yalnızca `EvaluationPartition.CALIBRATION`** bölümü üzerinde eğitilebilir.
- `TRAIN` veya `HELD_OUT_TEST` bölümü geçirildiğinde sistem `CalibrationLeakageError` fırlatarak fail-closed durur.
- Kalibrasyon yönteminin (`RAW_UNCALIBRATED`, `PLATT_SIGMOID`, `ISOTONIC`) seçimi **`EvaluationPartition.THRESHOLD_SELECTION`** bölümü üzerinde yapılır (`select_calibration_method_on_partition`); `HELD_OUT_TEST` kesinlikle seçim aşamasına girmez.
- Seçim kriteri önden kilitlidir (`EvaluationProtocol.calibration_selection_criterion = "brier_score_then_log_loss"`): en düşük Brier Score, eşitlikte en düşük Log Loss.

## 2. Desteklenen Kalibrasyon Yöntemleri

### 2.1 Platt Scaling (`PlattCalibrator` — Sigmoid)
- **Girdi türü:** `input_score_kind = "RAW_LOGIT"` (ağaç/doğrusal modellerin ham logit skorları veya kırpılmış olasılık log-odds dönüşümü).
- **Model:** $p_{\text{cal}} = \sigma(a \cdot z + b)$, L2-düzenlileştirilmiş L-BFGS lojistik regresyon ile fit edilir.
- **Minimum destek kapısı:** `min_calibration_samples = 40`, `min_calibration_positives = 5` (her iki sınıftan en az 5 örnek). Sağlanmazsa uydurma fit yapılmaz; `fit_status = "CALIBRATION_INSUFFICIENT_SAMPLE"` döndürülür.
- **Güvenli serileştirme:** `pickle` yasaktır; katsayılar (`coef`, `intercept`, `sha256`) saf JSON sözleşmesinde (`CalibrationRun`) saklanır.

### 2.2 Isotonic Regression (`IsotonicCalibrator`)
- **Girdi türü:** `input_score_kind = "UNCALIBRATED_PROB"` ($p \in [0, 1]$).
- **Model:** Monoton artan basamak fonksiyonu (`out_of_bounds="clip"`, `[0, 1]` aralığına sınırlı).
- **Minimum destek kapısı:** Aşırı uyumu (overfitting) önlemek için daha katı eşik uygulanır: `min_isotonic_samples = 120`, `min_isotonic_positives = 15`. Yetersiz veride `fit_status = "CALIBRATION_INSUFFICIENT_SAMPLE"` döndürülür.
- **Bilimsel dikkat notu:** Küçük örneklemlerde izotonik basamak fonksiyonu uç kutularda `0.0` veya `1.0` olasılık üretebilir; bu durum Brier Score'u iyileştirse bile `Log Loss` değerini keskin biçimde artırabilir. WF-4D-PREP sentetik 24h benchmark sonuçlarında (ör. `CLIMATOLOGY_BASELINE` ve `LOGISTIC_REGRESSION`) bu davranış açıkça gözlenmiş ve gizlenmeden raporlanmıştır. Gerçek faz deneylerinde Brier + Log Loss ikili izleme zorunludur.

## 3. Güvenilirlik Diyagramı (Reliability Diagram)

- **Fonksiyon:** `compute_reliability_diagram(y_true, y_prob, strategy, bin_count)` (`metrics.py`)
- **İki strateji zorunlu üretilir:**
  1. `UNIFORM_FIXED` (`[0.0, 0.1), [0.1, 0.2), ..., [0.9, 1.0]` sabit 10 kutu),
  2. `EQUAL_FREQUENCY` (kantil tabanlı eşit frekanslı kutular).
- **Boş kutu kuralı:** Örnek içermeyen kutular (`sample_count == 0`) için `is_empty=True`, `mean_predicted_probability=None`, `observed_positive_fraction=None`, `wilson_ci_lower=None`, `wilson_ci_upper=None` döner. Boş kutular asla `0.0` ile doldurulmaz.
- **Belirsizlik bandı:** Her dolu kutuda gözlenen pozitif oran için **Wilson %95 güven aralığı** (`wilson_ci_lower`, `wilson_ci_upper`) ve tüm kutular üzerinden ağırlıklı beklenen kalibrasyon hatası (`ece`) raporlanır.
