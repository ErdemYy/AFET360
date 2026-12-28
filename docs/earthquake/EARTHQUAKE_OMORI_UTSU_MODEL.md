# AFET360 Deprem Modülü — Modified Omori–Utsu Modeli ve STAI Duyarlılığı (EQ-6)

**Algoritma:** `eq6.omori_utsu.mle.v1` · **Model:** $n(t) = \frac{K}{(t + c)^p}$ (`t`: gün, $K > 0$, $c > 0$, $p > 0$)

---

## 1. Nokta Süreci Maksimum Olabilirlik (MLE) Formülasyonu

- Binned en küçük kareler (least-squares) **kullanılmaz**; kesin nokta süreci log-olabilirliği uygulanır:
  $$\ell(K, c, p) = N \ln K - p \sum_{i=1}^N \ln(t_i + c) - \int_{t_1}^{t_2} \frac{K}{(t + c)^p}\,dt$$
- **$p \to 1$ Sayısal Kararlılığı:** $|p - 1| < 10^{-6}$ bölgesinde integral $K \ln\left(\frac{t_2 + c}{t_1 + c}\right) \exp\!\left(-\frac{p-1}{2}\ln((t_2+c)(t_1+c))\right)$ analitik limiti ile hesaplanır (`test_omori_integral_p_near_one_numerical_stability`).
- **Belirsizlik ve Yakınsama:** Sınırlı optimizasyon (`c in [1e-4, 10]`, `p in [0.3, 2.5]`), sınır çözümlerinde `BOUNDARY_SOLUTION` işareti, dönüştürülmüş zaman KS kalıntı istatistiği ve deterministik bootstrap %95 güven aralıkları raporlanır.

---

## 2. Kısa Vadeli Artçı Eksikliği (STAI) Duyarlılığı

- Büyük ana şok sonrası ilk dakikalarda/saatlerde küçük artçıların kaydedilememesi $c$ parametresini yapay olarak büyütebilir veya bozabilir.
- Her gerçek sekans için `t_start = 0.0 d`, `0.1 d (2,4 saat)` ve `0.5 d (12 saat)` dışlama duyarlılığı ayrı raporlanır; kronolojik model karşılaştırmaları STAI tamponlu aynı pencere (`train = [0.1, 30.0] d`, `eval = [30.0, 90.0] d`) üzerinde yapılır.
