# AFET360 Deprem Modülü — Temporal ETAS ve Kronolojik Değerlendirme Araştırma Protokolü (EQ-6)

**Algoritma:** `eq6.etas.temporal_mle.v1` · **Hipotez:** `EQ-H4`  
**Ön Kayıt Kuralı:** Eğitim/test pencereleri, metrikler, kararlılık kapıları ve reddetme ölçütleri sonuçlar görülmeden önce sabitlenmiştir.

---

## 1. Temporal ETAS Koşullu Yoğunluk ve Kararlılık Kapıları

$$\lambda(t \mid \mathcal{H}_t) = \mu + \sum_{t_i < t} \frac{K e^{\alpha (m_i - M_0)}}{(t - t_i + c)^p}$$

- **Parametreler ve Birimler:** $\mu > 0$ (`olay/gün`), $K > 0$ (`olay · gün^(p-1)`), $\alpha > 0$ (`1/mag`), $c > 0$ (`gün`), $p > 1$ (`boyutsuz`), referans büyüklük $M_0$.
- **Dallanma Oranı (Branching Ratio) & Fail-Closed Kapısı:** $\beta = b \ln 10$ olmak üzere $\alpha < \beta$ ve $p > 1$ için asimptotik dallanma oranı $\eta_\infty = \frac{K c^{1-p}}{p-1} \cdot \frac{\beta}{\beta - \alpha}$. $\eta_\infty \ge 1$ olan süperkritik çözümler `REJECTED_SUPERCRITICAL` olarak reddedilir ve simülasyonları engellenir.
- **Spatiotemporal ETAS:** EQ-6 kapsamında yalnızca **`FEASIBILITY_ONLY`** olarak değerlendirilir (mekânsal tetikleme çekirdeği, jeodezik normalizasyon, sınır düzeltmesi ve konum belirsizliği gereksinimleri belgelenir; temporal ETAS asla spatiotemporal ETAS olarak sunulmaz).

---

## 2. Kronolojik Değerlendirme ve `as_of_eligible = false` Sınırı

- **Pencereler:** `train = [0.1, 30.0]` gün (ana şok `t=0` prehistory olarak ETAS geçmişinde), `eval = [30.0, 90.0]` gün; Poisson, Omori–Utsu ve Temporal ETAS **birebir aynı değerlendirme olay kümesi** üzerinde kıyaslanır (`assert_no_chronological_leakage`).
- **Metrikler:** Held-out log-likelihood, Poisson'a göre olay başı bilgi kazancı (`IGPE`), beklenen olay sayısı hatası ve %95 tahmin aralığı kapsaması.
- **Retrospective vs Strict As-Of:** Revize edilmiş tarihsel kataloglar üzerinde kronolojik bölme, gerçek geçmiş anda kullanılabilir veriyle prospektif tahmin anlamına gelmez (`evaluation_mode = RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT`, `as_of_eligible = false`).
