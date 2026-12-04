# AFET360 Deprem Modülü — Gutenberg–Richter Parametre Kestirimi Metodolojisi (EQ-4)

**Algoritma Sürümü:** `eq4.gutenberg_richter.aki_utsu.v1` · **Sorumluluk:** İstatistiksel katalog betimlemesi (kesin deprem tahmini veya uyarı değildir)

---

## 1. Matematiksel Formülasyon

Kümülatif Gutenberg–Richter frekans-büyüklük ilişkisi:
$$\log_{10} N(M \ge m) = a - b \cdot m$$

- **Aki–Utsu Maksimum Olabilirlik Kestiricisi (MLE) + Yuvarlama Düzeltmesi ($\Delta M / 2$):**
  $$\hat{b}_{\text{AU}} = \frac{\log_{10} e}{\bar{M} - (M_c - \Delta M / 2)}$$
  Burada $\Delta M$, her cohort için gerçek magnitüd dağılımından veri güdümlü olarak incelenen yuvarlama aralığıdır (`infer_rounding_increment`; körlemesine `0.1` sabitlenmez).
- **Kesin Ayrık MLE (Tinti & Mulargia, 1987; Marzocchi & Sandri, 2003):**
  Kaba bin genişliklerinde ($\Delta M = 0.2$) Aki–Utsu'nun $O((\beta \Delta M)^2 / 12)$ sistematik aşağı yanlılığını ortadan kaldırmak için her kestirimle birlikte kesin ayrık MLE (`b_value_tinti_mulargia`) de hesaplanır:
  $$\hat{b}_{\text{TM}} = \frac{1}{\Delta M \ln 10} \ln\left(1 + \frac{\Delta M}{\bar{M} - M_c}\right)$$
  Sansürlü eşiklerde (`CENSORED_THRESHOLD_ONLY`) `is_conditional_censored_estimate = true` bayrağı zorunludur; bu sonuçlar tam katalogdan elde edilmiş geçerli GR kestirimi gibi sunulmaz.
- **Kümülatif vs. Yıllıklaştırılmış $a$-Değeri:**
  - Gözlem süresine bağlı kümülatif: $a_{\text{cum}} = \log_{10} N(M \ge M_c) + \hat{b} \cdot M_c$
  - Yıllıklaştırılmış sismisite hızı: $a_{\text{ann}} = \log_{10}(N / T_{\text{yıl}}) + \hat{b} \cdot M_c$ (`annual_rate_above_mc = N / T_yıl`)

---

## 2. Zorunlu Bilimsel ve Sayısal Güvenlik Kapıları

1. **Magnitüd Ölçeği Homojenliği:** `ML_FAMILY`, `MB_FAMILY`, `MW_FAMILY`, `MS_FAMILY`, `MD_FAMILY` ayrı ayrı analiz edilir; gerekçesiz dönüşüm formülleriyle farklı ölçekler tek GR regresyonunda birleştirilmez.
2. **Minimum Örneklem (`MIN_SAMPLE_GR = 50`):** Sonuçlar görülmeden önce sabitlenmiştir; $N < 50$ durumunda `INSUFFICIENT_SAMPLE` döndürülür ve $b$-değeri uydurulmaz (`b_value = None`).
3. **Dejenere Dağılım Koruması:** Payda $\le 10^{-9}$ veya magnitüd varyansı $\le 10^{-12}$ (ör. sabit magnitüd) ise `DEGENERATE_VARIANCE` döndürülür.
4. **Acquisition Censoring Koruması:** Kullanılan eşik veri edinim alt sınırına (`acquisition_magnitude_floor`) dayanıyorsa `scientific_status = "CENSORED_THRESHOLD_ONLY"` olarak etiketlenir.
5. **Bilimsel Sınır:** $b$-değeri zamansal veya mekânsal değişimleri tek başına yaklaşan büyük deprem kanıtı değildir (`official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`).
