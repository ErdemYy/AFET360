# AFET360 — WF-4D-PREP Sınıflandırma ve Olasılık Kalitesi Metrikleri

## 1. Nadir Olay Dengesizliğinde Metrik Hiyerarşisi

Orman yangını başlangıç/aktif termal anomali tahmininde pozitif sınıf nadirdir. Bu nedenle **doğruluk (accuracy) asla birincil bilimsel metrik değildir** (`accuracy_not_primary_warning` alanı her metrik çıktısında zorunlu olarak taşınır). Birincil ayrıştırma metriği **Average Precision (AP)**, birincil olasılık kalitesi metrikleri **Brier Score**, **Brier Skill Score (BSS)** ve **Log Loss** olarak belirlenmiştir.

## 2. Eşik-Bağımsız Ayrıştırma Metrikleri

### 2.1 Average Precision (Basamaklı / Recall-Ağırlıklı — Birincil)
- **Fonksiyon:** `compute_average_precision(y_true, y_score)` (`metrics.py`)
- **Formül:**
  $$\mathrm{AP} = \sum_{n} (R_n - R_{n-1}) P_n$$
  Burada noktalar benzersiz azalan skor eşiklerinde (`_precision_recall_curve_exact`) hesaplanır; eşit skorlar (ties) aynı eşikte topluca değerlendirilir ve `sklearn.metrics.average_precision_score` ile birebir ($\le 10^{-8}$) eşleşir.
- **Neden birincil?** Sabit olasılık tahmininde AP, gözlenen prevalansa eşit kalır; iyimser yamuk (trapezoid) interpolasyon yanlılığı üretmez.

### 2.2 Trapezoidal PR-AUC (Açıkça Ayrı Raporlanır)
- **Fonksiyon:** `compute_trapezoidal_pr_auc(y_true, y_score)` (`metrics.py`)
- **Tanım:** `(recall=0.0, precision=1.0)` başlangıç noktasıyla `sklearn.metrics.precision_recall_curve` + `auc(recall, precision)` formülüne birebir ($\le 10^{-8}$) eşdeğerdir.
- **Bilimsel uyarı:** Eşit/sabit skorlarda trapezoidal PR-AUC iyimser sapma gösterebilir (örneğin prevalansı $0.3333$ olan sabit skorda step AP $= 0.3333$ iken trapezoidal PR-AUC $= 0.6667$). Bu iki metrik asla aynı isim altında karıştırılmaz; her ikisi ayrı alanlarda raporlanır.

### 2.3 ROC-AUC
- **Fonksiyon:** `compute_roc_auc(y_true, y_score)` (`metrics.py`)
- **Tanım:** Orta-sıra (mid-rank) eşitlik çözümlemeli Mann–Whitney U istatistiği; `sklearn.metrics.roc_auc_score` ile birebir ($\le 10^{-8}$) uyumludur.
- **Tek sınıf / boş veri kuralı:** Pozitif veya negatif sınıf yoksa `None` döner ve `auc_status="UNDEFINED_SINGLE_CLASS"` (veya `"UNDEFINED_EMPTY"`) işaretlenir; asla `0.0` veya `1.0` uydurulmaz.

## 3. Olasılık Kalitesi Metrikleri

### 3.1 Brier Score
- **Formül:** $\mathrm{BS} = \frac{1}{N}\sum_{i=1}^N (p_i - y_i)^2$
- `sklearn.metrics.brier_score_loss` ile birebir ($\le 10^{-8}$) uyumludur.

### 3.2 Brier Skill Score (BSS)
- **Formül:** $\mathrm{BSS} = 1 - \frac{\mathrm{BS}_{\text{model}}}{\mathrm{BS}_{\text{baseline}}}$
- **Zorunlu kural:** Referans taban (`CLIMATOLOGY_BASELINE`) olasılıkları **birebir aynı `sample_id` paydası** üzerinden eşleştirilir (`baseline_probabilities_by_id`). Payda uyuşmazlığı `EvaluationIntegrityError` ile reddedilir.
- $\mathrm{BS}_{\text{baseline}} = 0$ durumunda sıfıra bölme yapılmaz: `brier_skill_score=None`, `bss_status="UNDEFINED_ZERO_BASELINE_BRIER"`.

### 3.3 Log Loss (Sürümlenmiş Kırpma)
- **Kırpma sabiti:** `eps = 1e-15` (`EvaluationProtocol.log_loss_eps`, her sonuç kaydında saklanır).
- **Formül:** $-\frac{1}{N}\sum_{i=1}^N \left[y_i \ln(\tilde{p}_i) + (1-y_i)\ln(1-\tilde{p}_i)\right]$, burada $\tilde{p}_i = \mathrm{clip}(p_i, \epsilon, 1-\epsilon)$.

### 3.4 Calibration-in-the-Large
- $\mathrm{CIL} = \bar{p} - \bar{y}$ (ortalama tahmin edilen olasılık eksi gözlenen pozitif oran). Pozitif değer aşırı tahmini, negatif değer eksik tahmini gösterir.

## 4. Eşik-Bağımlı Metrikler

Her eşik-bağımlı metrik kullanılan `threshold_used` değerine kilitlidir. Sınır kuralı: $p_i \ge \tau \Rightarrow \hat{y}_i = 1$ (tam eşitlik pozitif tahmin üretir).

Raporlanan metrikler: `tp`, `fp`, `tn`, `fn`, `precision`, `recall`, `f1`, `f2` ($\beta=2$, kaçırılan yangınlara yüksek ağırlık), `specificity`, `balanced_accuracy`, `fpr`, `fnr`. Paydası sıfır olan oranlar `None` döner (`threshold_metric_status="ZERO_DENOMINATOR_PARTIAL"`).

## 5. Referans Eşdeğerlik Doğrulaması

`tests/wildfire/test_wf_4d_prep_evaluation.py` içerisinde 6 bağımsız senaryoda (`perfect`, `inverted`, `constant`, `imbalanced`, `tied_scores`, `hand_verified`) tüm metriklerin `scikit-learn 1.9.1` referans fonksiyonlarıyla mutlak tolerans $\le 10^{-8}$ içinde eşleştiği doğrulanmıştır.
