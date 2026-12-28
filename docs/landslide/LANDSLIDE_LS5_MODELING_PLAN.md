# AFET360 — LS-5 Duyarlılık Modellemesi Hazırlık Planı (Eğitim Başlatılmadı)

**Tarih:** 2026-12-16  
**Durum:** `NOT_STARTED` (`MODEL_NOT_TRAINED`, `overall_readiness = NOT_MODEL_READY`)

---

## 1. Aday Model Aileleri (LS-5 Kapsamı İçin Tasarım)
1. **Frequency Ratio (FR):** Şeffaf tek-değişkenli bilimsel referans tabanı.
2. **Logistic Regression (L2 düzenli):** Doğrusal log-odds katsayı yorumlanabilirliği.
3. **Generalized Additive Model (GAM):** Eğim/yükseklik için doğrusal olmayan pürüzsüz tepki eğrileri.
4. **Random Forest** ve **LightGBM:** Yüksek etkileşimli tablo özellikleri için ağaç tabanlı adaylar (aşırı öğrenme korumalı, epizot ağırlıklı).

## 2. Pozitif-Etiketsiz (PU) vs Doğrulanmış Negatif Ayrımı
- Mevcut envanterde `negative_label_count = 0` olup yalnızca pozitif heyelan gözlemleri vardır; haritalama kapsam poligonu (`mapping coverage`) yoktur.
- Bu nedenle **pseudo-absence** (etiketlenmemiş arka plan) örnekleri asla "doğrulanmış heyelansız / güvenli alan" olarak adlandırılamaz.
- Doğrulanmış negatif etiketler veya bilinen örnekleme eğilimi (`propensity score`) olmadan **klasik denetimli olasılık kalibrasyonu (`P(landslide=1 | x)`) matematiksel olarak tanımlanamaz**; çıktılar yalnız **göreli duyarlılık sıralaması (relative susceptibility index / PU score)** olarak sunulmalıdır.

## 3. Doğrulama Tasarımı: Leave-One-Event-Out & Geographic Holdout
- **Epizot ağırlıklandırma:** `Dogankent_2020` (`%58,37`) baskınlığını engellemek için ters epizot boyutu ağırlıklandırması (`episode-group weighting`) zorunludur.
- **Mekânsal/epizot ayrımı:** Rastgele poligon bölmesi yasaktır; `leave-one-event-out` (LOEO) ve havza bazlı coğrafi holdout kullanılmalıdır.
- **Rize pilot sınırı:** Rize pilotu yalnızca 2 Kaptanpaşa epizodu (`2015`, `2017`) ve `2` Of kaydını içerdiğinden mevcut haliyle ulusal Türkiye genellemesi için **yetersizdir**. LS-5 eğitimi öncesinde `blocked` olan 6 hazırlık kapısının (özellikle yamaç birimi morfolojik doğrulaması ve çoklu havza DEM kapsamı) çözülmesi ve kullanıcı açık onayı gereklidir.
