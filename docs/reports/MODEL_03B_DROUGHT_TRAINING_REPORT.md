# AFET360 — MODEL-03B Ulusal Kuraklık Model Eğitim Raporu (`DR-P2`)

- **Tarih:** 1 Ocak 2027
- **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`
- **Kapsam:** `81` İl + `115` HydroBASINS L6 Araştırma Havzası (`196` coğrafi birim) · `7` Kuraklık Ürünü × `4` Tahmin Vadesi (`1, 2, 3, 6` ay) = **`28` ürün-vade deney paketi**
- **Korunan Referans:** `DR-P1` ulusal toplulaştırılmış SPI-3 modeli (`dr-p1-20261230T113914Z-a872cc2f`) değiştirilmeden korundu.
- **Sınırlar:** `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `lightgbm_blocked=true` · `0 B` yeni indirme.

---

## 1. Eğitim ve Seçim Mimarisi

- **Karşılaştırılan 6 Yöntem:** `persistence`, `seasonal_climatology`, `damped_anomaly_persistence`, `ar_arima_per_unit`, `regularized_regression_panel` (ortak panel Ridge), `hist_gradient_boosting_panel` (saf NumPy histogram-binned GBR; LightGBM engelli).
- **Seçim Kuralı:** Model ailesi ve hiperparametreler **yalnızca `2016–2020` validation RMSE** üzerinden seçildi; `2021–2025` bağımsız test dönemi yalnızca son değerlendirmede bir kez kullanıldı.
- **Birim Bazlı vs Ortak Panel Değerlendirmesi:** Kısa vadede (`L=1, 2`) ortak panel `regularized_regression_panel` `196` birimin ortak otokorelasyon yapısını daha düşük varyansla öğrenerek en iyi sonucu verdi; orta/uzun vadede (`L=3, 6`) birim bazlı `ar_arima_per_unit`, `damped_anomaly_persistence` veya panel `hist_gradient_boosting_panel` öne çıktı.

---

## 2. Bağımsız `2021–2025` Test Özeti (28 Ürün-Vade Paketi)

- **`22 / 28` paket** bağımsız `2021–2025` testte **hem Persistence hem Seasonal Climatology** referanslarını geçti (`TRAINED_RESEARCH`).
- **`6 / 28` paket** (`SPI-6 L1/L2`, `SPI-12 L1/L2/L3/L6`) Climatology'yi çok büyük farkla geçmesine karşın (`MSESS = +0,5464..+0,9351`), `2021–2025` dönemindeki kalıcı çok-yıllı kuraklaşma eğilimi nedeniyle saf Persistence'ı geçemedi ve dürüstçe **`BASELINE_NOT_BEATEN`** olarak işaretlendi.
- **Öne Çıkan Kısa Vade (`L=1` ay) Sonuçları:**
  - `SPI-3` (Train-Only): `RMSE = 0,7947` (Pers `0,8758`, Clim `1,2451`, `MSESS = +0,5926`, `CSI = 0,4478`, `77/81` il & `108/115` havza).
  - `SSMI-3` (Train-Only): `RMSE = 0,4604` (Pers `0,5153`, Clim `1,1618`, `MSESS = +0,8430`, `CSI = 0,6541`, `74/81` il & `103/115` havza).
  - `SPEI-3` (V2, overlap açıklamalı): `RMSE = 0,8060` (Pers `0,9806`, Clim `1,1689`, `MSESS = +0,5245`, `81/81` il & `114/115` havza).
  - `SRI-3` (V3, overlap açıklamalı): `RMSE = 0,5358` (Pers `0,5629`, Clim `1,1408`, `MSESS = +0,7794`, `CSI = 0,5787`).

---

## 3. Model Kayıtları & Serialization Paritesi

- **Pickle-Free NPZ (`allow_pickle=false`):** `.local/model02_work/models/drought_national/dr-p2-national-20270101T131420Z-4c277c3f/dr_p2_national_models.npz`
  - **SHA-256:** `bbaf477fa8b21e69061e92cd3e3fa2531793f9c5d8fc106ff80ffa60f846b940`
  - **Round-Trip Reload Paritesi (`28/28` paket):** **`max_abs_diff = 0.0`** (`<= 1e-6` PASS).
- **Merkezi Sicil Sözleşmesi:** `artifact_manifest.json`, `MODEL_CARD.md`, `resource_usage.json` ve `dr_p2_national_study_results.json` üretildi; frontend veya operasyonel API aktivasyonu yapılmadı.
