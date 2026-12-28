# AFET360 Deprem Modülü — Mekânsal Yoğunluk (KDE), Otokorelasyon ve En Yakın Komşu Fizibilitesi (EQ-5)

**Algoritmalar:** `eq5.kde.equal_area.v1`, `eq5.morans_i.v1`, `eq5.zaliapin_nn.feasibility.v1`

---

## 1. Jeodezik Eşit-Alan Düzeltmeli KDE (`eq5.kde.equal_area.v1`)

- **Çekirdekler:** `GAUSSIAN_GEODESIC` ve `EPANECHNIKOV_GEODESIC` (`WGS84_HAVERSINE_KM`).
- **Eşit Alan & Birim Normalizasyonu:** Her ızgara hücresinin gerçek küresel yüzey alanı $A_i = R^2 \Delta\lambda |\sin\phi_n - \sin\phi_s|$ ($\text{km}^2$) ile hesaplanır; çıktı **`events_per_km2_per_year`** birimindedir.
- **Sınır (Edge) Düzeltmesi:** AOI sınırındaki hücrelerde çekirdek kütlesinin AOI dışına taşması `AOI_WEIGHT_RENORMALIZATION` ile düzeltilir ve her hücrede `is_aoi_edge` ile `edge_correction_factor` raporlanır.
- **Epistemolojik Sınır:** KDE çıktısı yalnızca **tarihsel olay yoğunluğudur**; olay olasılığı veya **gelecek deprem risk haritası değildir** (`official_warning = false`, `as_of_eligible = false`).

---

## 2. Küresel Moran's I Mekânsal Otokorelasyon (`eq5.morans_i.v1`)

- **Araştırma Sorusu:** Eşit-alan normalize edilmiş sismisite hızı (`events / km^2 / yr`) AOI ızgara hücreleri arasında mekânsal olarak otokorele midir?
- **Mekânsal Ağırlıklar:** Satır-standardize `QUEEN_CONTIGUITY`, `DISTANCE_BAND_KM` ve `KNN`.
- **Anlamlılık:** Deterministik sabit tohumlu (`seed=20261128`) `499` permütasyon testi; `< 9` hücre veya `< 5` sıfır dışı hücrede `INSUFFICIENT_SAMPLE` döndürülür.
- **Sınırlamalar:** Küresel Moran's I hem tektonik kümelenmeyi hem artçı sekansları hem de ağ tamlık gradyanlarını yansıtır; tek başına nedensellik kanıtı değildir.

---

## 3. Zaliapin–Ben-Zion En Yakın Komşu Declustering Fizibilitesi (`eq5.zaliapin_nn.feasibility.v1`)

- **Metrik:** Önceki olay $i < j$ için $\eta_{ij} = \Delta t_{ij} \cdot r_{ij}^{d_f} \cdot 10^{-b m_i}$ (`df = 1.6`, $\Delta t$ yıl, $r$ km, alt taban `0.1 km`).
- **Fail-Closed Kuralı:** $M_c$ sol-sansürlü (`LEFT_CENSORED`) veya magnitüd ölçeği karışık cohort'larda çıktı **`LIMITED_BY_CENSORED_MC_OR_SCALE_MIX`** olarak işaretlenir ve kesin declustering sonucu gibi sunulmaz.
- **Kapsam Sınırı:** Tam operasyonel artçı modellemesi ve ETAS kalibrasyonu **EQ-6** fazına bırakılmıştır.
