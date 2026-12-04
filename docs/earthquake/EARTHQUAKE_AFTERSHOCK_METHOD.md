# AFET360 Deprem Modülü — Artçı Deprem Modelleme ve Declustering Metodolojisi (EQ-6)

**Algoritmalar:** `eq6.decluster.gardner_knopoff_1974.v1`, `eq6.decluster.zaliapin_ben_zion_2013.v1`, `eq6.omori_utsu.mle.v1`, `eq6.poisson.homogeneous.v1`, `eq6.etas.temporal_mle.v1`, `eq6.bath_law.descriptive.v1`  
**Bilimsel Sınır:** Tüm EQ-6 çıktıları **yalnızca araştırma amaçlıdır** (`research_only = true`, `official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`, `deterministic_earthquake_prediction = false`). Kesin deprem tahmini, canlı alarm veya bina risk skoru üretilmez.

---

## 1. Declustering Yöntemleri ve Ham Katalog Koruması

1. **Gardner & Knopoff (1974) (`eq6.decluster.gardner_knopoff_1974.v1`):** Magnitüd bağımlı ampirik mekân (`km`, jeodezik Haversine) ve zaman (`gün`) pencereleriyle büyük olaydan küçüğe deterministik sınıflandırma yapar.
2. **Zaliapin & Ben-Zion (2013) (`eq6.decluster.zaliapin_ben_zion_2013.v1`):** Önceki olay $i < j$ için $\eta_{ij} = \Delta t_{ij} \cdot r_{ij}^{d_f} \cdot 10^{-b m_i}$ metriğiyle en yakın komşu sınıflandırması yapar.
3. **Reasenberg (1985):** Tam etkileşim bölgesi + kırık yarıçapı + zamansal bağlantı zinciri algoritması basitleştirilerek orijinal adıyla sunulmamıştır; EQ-6'da açıkça **`FEASIBILITY_ONLY`** olarak kaydedilmiştir.
4. **Kural:** Declustering sonucunda ayrılan olaylar ham katalogdan **asla silinmez**; sınıflandırma yalnızca istatistiksel ayrıştırmadır, fiziksel nedensellik kanıtı değildir.

---

## 2. Båth Yasası (Betimleyici İstatistik)

- Ana şok ile en büyük artçı arasındaki fark $\Delta M = M_{\text{main}} - M_{\text{max\_aftershock}}$ yalnızca **aynı magnitüd ailesi** (`normalize_magnitude_family`) içindeki olaylar arasında hesaplanır.
- Uyumsuz magnitüd ölçekleri arasında gerekçesiz çıkarma yapılmaz (`INCOMPATIBLE_MAGNITUDE_TYPES`, `delta_m = None`).
- Båth yasası bir sonraki artçı depremin kesin büyüklük tahmini olarak **kullanılmaz**.
