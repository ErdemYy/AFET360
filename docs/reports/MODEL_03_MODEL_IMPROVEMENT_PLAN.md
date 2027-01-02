# AFET360 — MODEL-03 Model İyileştirme Planı

- **Tarih:** 1 Ocak 2027
- **Temel İlke:** Önce **mevcut verilerle (`0 B` yeni indirme)** yapılabilecek en yüksek bilimsel katkılı iyileştirmeler ayrıştırılır; yeni veri gerektiren iyileştirmeler açıkça ayrı tutulur. Mevcut bağımsız test setleri (`WF-P1` test, `DR-P1` `2021–2025` test, `MET` `2021–2025` test) hiperparametre veya eşik optimizasyonu için **asla tekrar kullanılmaz**. `LightGBM` güvenlik engeli korunur.

---

## 1. Mevcut Verilerle (`0 B` Yeni İndirme) Yüksek Katkılı İyileştirmeler

### A. Kuraklık (`DR-P2` — 81 İl + 115 Havza Ayrı Zaman Serisi Genişlemesi)
- **Mevcut Durum:** `DR-P1` yalnızca ulusal ortalama SPI-3 serisini modeller (`dr-p1-20261230T113914Z-a872cc2f`, korunacak).
- **Yapılacak İyileştirme (`0 B` yeni indirme):** Mevcut `DR-2R/3R/4R/7R` NPZ arşivlerinden `81` il ve `115` havza için ayrı **SPI-3/6, SPEI-3/6, SSMI, SRI** zaman serileri üretilip `1, 2, 3, 6` ay vadelerde Persistence, Seasonal Climatology, Damped Anomaly, AR/ARIMA ve güvenli `HistGradientBoosting` kıyaslanacaktır.
- **Sızıntı Koruması:** İndeks dağılımları yalnızca `1991–2015` eğitim penceresinde fit edilecek; `embargo >= max(L, k - 1)` ay uygulanacak; `2021–2025` test dönemi dokunulmadan saklanacaktır.

### B. Orman Yangını (`WF-P1R` — Mevcut `WF-DATASET-R3` Üzerinde Yöntemsel İyileştirmeler)
- **Korunan Referans:** `wf-p1-20261230T131038Z-33e26050` (`Random Forest`, `ROC-AUC=0,7734`, `PR-AUC=0,0143`, `Recall=0,1951`, `Precision=0,0271`, `F1=0,0476`, `ECE=0,1360`, `Event hit=0,1972`, Muğla pilot AOI).
- **Mevcut Veri ile (`0 B` yeni VIIRS) Yapılabilecekler:**
  1. **Sınıf Dengesizliği (`595` pos / `156.835` neg):** Eğitim-only maliyet-duyarlı ağırlıklandırma, olay-gruplu (`439` grup) dengeli örnekleme ve `focal`/weighted loss karşılaştırması (`excluded_uncertain = 69.738` asla negatif yapılmaz).
  2. **Olasılık Kalibrasyonu (`ECE = 0,1360` → hedef `< 0,03`):** Eğitim içindeki ayrı zamansal/olay-gruplu kalibrasyon diliminde **Platt Scaling (Sigmoid)** ve **Isotonic Regression** fit edilerek Brier/ECE iyileştirilmesi (test seti kalibrasyon fit'inde kullanılmaz).
  3. **Olay-Bazlı (Event-Level) Değerlendirme & Karar Eşiği:** Piksel/hücre bazlı F1 yerine olay yakalama oranı (`event_level_hit_rate`), uyarı alanı oranı (`alert_area_fraction`) ve yanlış alarm maliyeti eğrilerinin yalnızca **validation** setinde seçilmesi.
  4. **Gerçek Bellek Ölçümü:** Kaggle koşusunda `Peak RSS = 0` raporlayan ölçüm yerine `measure_peak_rss_mib()` zorunluluğu.
- **Yeni Veri Gerektiren WF İyileştirmeleri (Ayrı Onay Gerekli):**
  1. Eksik **VCI / VHI** (MODIS `M03-DATA-03`) bitki kuraklığı özellikleri.
  2. Çok yıllı prospektif **operasyonel NWP** (`M03-DATA-06`, `forecast_initialized_at` mühürlü).
  3. **Muğla dışı bağımsız coğrafi test alanları** (Antalya, İzmir, Çanakkale, Hatay).

### C. Deprem, Heyelan, Tsunami, Çığ ve Meteoroloji (Mevcut Veri ile Sınırlı İyileştirmeler)
- **Deprem (`EQ-P1/P2`):** Mevcut Ege/Muğla kataloğunda **ISC hariç temiz açık alt küme** (`AFAD+USGS+EMSC`) ayrımı ve zamansal ETAS başlangıç değer duyarlılık/profil olabilirlik analizi (`0 B`).
- **Heyelan (`LS-P1`):** Rize pilotunda `5` pozitif blok sınırı korunur; yeni bölge envanteri olmadan Rize'de daha karmaşık ML aramak aşırı öğrenme riski taşır — öncelik yeni bölge envanteridir.
- **Tsunami (`TS-P1/P2`):** Mevcut GEBCO 2020 üzerinde ek Doğu Akdeniz/Ege USGS tarihsel senaryoları ve enerji/dispersiyon hata analizi (`0 B`); `TS-P3` kıyı su basması engeli korunur.
- **Çığ (`AV-P1`):** `114/118` GLO-30 DEM üzerinde seçilmiş ek dağlık pilotların topografik PRA duyarlılığı (`0 B`); `AV-P2/P3/P4` engelleri korunur.
- **Meteoroloji (`MET-P1`):** Kullanıcı `run-loop` `105/105` ERA5'i tamamladığında ulusal `MET-P1` kapısı otomatik olarak açılır ve `81` il × `1991–2020` train-only klimatoloji + `2021–2025` bağımsız test çalıştırılır.
