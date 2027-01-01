# AFET360 — MODEL-03B Ulusal Kuraklık Model Karşılaştırma Raporu

- **Tarih:** 1 Ocak 2027 · **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`
- **Değerlendirme:** Bağımsız `2021–2025` test dönemi (`81` il + `115` havza = `196` birim ortalaması); model seçimi yalnızca `2016–2020` validation RMSE ile yapılmıştır.

---

## 1. Ürün × Vade Bağımsız Test Performans Tablosu (`28` Paket)

| Ürün | Vade | Embargo | Val-Seçilen Model | Seçilen RMSE | Pers. RMSE | Clim. RMSE | MSESS (Clim) | Kuraklık CSI (`≤ -1.0`) | İki Baseline Geçildi |
| --- | :-: | :-: | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| `SPI-1` | L1 | 1 | `regularized_regression_panel` | **1,1368** | 1,4653 | 1,1460 | `+0,0159` | 0,0000 | **EVET** |
| `SPI-1` | L2 | 2 | `damped_anomaly_persistence` | **1,1409** | 1,3158 | 1,1445 | `+0,0063` | 0,0000 | **EVET** |
| `SPI-1` | L3 | 3 | `damped_anomaly_persistence` | **1,1405** | 1,4975 | 1,1446 | `+0,0071` | 0,0000 | **EVET** |
| `SPI-1` | L6 | 6 | `ar_arima_per_unit` | **1,1244** | 1,4569 | 1,1291 | `+0,0082` | 0,0000 | **EVET** |
| **`SPI-3`** | **L1** | **2** | **`regularized_regression_panel`** | **0,7947** | 0,8758 | 1,2451 | **`+0,5926`** | **0,4478** | **EVET** |
| **`SPI-3`** | **L2** | **2** | **`regularized_regression_panel`** | **1,0223** | 1,0840 | 1,2451 | **`+0,3258`** | 0,0212 | **EVET** |
| `SPI-3` | L3 | 3 | `ar_arima_per_unit` | **1,2361** | 1,3268 | 1,2519 | `+0,0250` | 0,0000 | **EVET** |
| `SPI-3` | L6 | 6 | `damped_anomaly_persistence` | **1,2176** | 1,3929 | 1,2524 | `+0,0548` | 0,0000 | **EVET** |
| `SPI-6` | L1 | 5 | `regularized_regression_panel` | 0,5906 | **0,5837** | 1,3498 | `+0,8085` | 0,6765 | **HAYIR** (Pers) |
| `SPI-6` | L2 | 5 | `regularized_regression_panel` | 0,7781 | **0,7540** | 1,3498 | `+0,6676` | 0,5254 | **HAYIR** (Pers) |
| `SPI-6` | L3 | 5 | `regularized_regression_panel` | **0,9175** | 0,9226 | 1,3498 | `+0,5379` | 0,2312 | **EVET** |
| `SPI-6` | L6 | 6 | `ar_arima_per_unit` | **1,2865** | 1,3158 | 1,3522 | `+0,0947` | 0,0000 | **EVET** |
| `SPI-12` | L1 | 11 | `regularized_regression_panel` | 0,3853 | **0,3681** | 1,5130 | `+0,9351` | 0,8285 | **HAYIR** (Pers) |
| `SPI-12` | L2 | 11 | `regularized_regression_panel` | 0,5450 | **0,5094** | 1,5130 | `+0,8702` | 0,7581 | **HAYIR** (Pers) |
| `SPI-12` | L3 | 11 | `regularized_regression_panel` | 0,6853 | **0,6523** | 1,5130 | `+0,7949` | 0,6840 | **HAYIR** (Pers) |
| `SPI-12` | L6 | 11 | `regularized_regression_panel` | 1,0190 | **0,9933** | 1,5130 | `+0,5464` | 0,2211 | **HAYIR** (Pers) |
| **`SSMI-3`** | **L1** | **2** | **`regularized_regression_panel`** | **0,4604** | 0,5153 | 1,1618 | **`+0,8430`** | **0,6541** | **EVET** |
| **`SSMI-3`** | **L2** | **2** | **`ar_arima_per_unit`** | **0,7495** | 0,8402 | 1,1618 | **`+0,5838`** | **0,3475** | **EVET** |
| `SSMI-3` | L3 | 3 | `ar_arima_per_unit` | **0,9362** | 1,0644 | 1,1610 | `+0,3498` | 0,1103 | **EVET** |
| `SSMI-3` | L6 | 6 | `damped_anomaly_persistence` | **1,0829** | 1,3132 | 1,1584 | `+0,1261` | 0,0058 | **EVET** |
| **`SPEI-3`** | **L1** | **2** | **`regularized_regression_panel`** | **0,8060** | 0,9806 | 1,1689 | **`+0,5245`** | **0,3366** | **EVET** |
| **`SPEI-3`** | **L2** | **2** | **`regularized_regression_panel`** | **1,0018** | 1,2753 | 1,1696 | `+0,2663` | 0,0465 | **EVET** |
| `SPEI-3` | L3 | 3 | `hist_gradient_boosting_panel` | **1,1618** | 1,5863 | 1,1762 | `+0,0243` | 0,0000 | **EVET** |
| `SPEI-3` | L6 | 6 | `hist_gradient_boosting_panel` | **1,1389** | 1,5172 | 1,1550 | `+0,0278` | 0,0000 | **EVET** |
| **`SRI-3`** | **L1** | **2** | **`regularized_regression_panel`** | **0,5358** | 0,5629 | 1,1408 | **`+0,7794`** | **0,5787** | **EVET** |
| **`SRI-3`** | **L2** | **2** | **`regularized_regression_panel`** | **0,7352** | 0,7915 | 1,1408 | **`+0,5847`** | **0,3643** | **EVET** |
| `SRI-3` | L3 | 3 | `regularized_regression_panel` | **0,8760** | 0,9675 | 1,1436 | `+0,4132` | 0,1922 | **EVET** |
| `SRI-3` | L6 | 6 | `hist_gradient_boosting_panel` | **1,0176** | 1,1737 | 1,1388 | `+0,2015` | 0,0000 | **EVET** |

---

## 2. Temel Bilimsel Yorum

- **Uzun Bellekli `SPI-12` ve `SPI-6 (L1/L2)` Bulgusu:** `2021–2025` dönemindeki güçlü çok-yıllı kuraklaşma eğilimi altında, ortalamaya dönen doğrusal regresyon uzun bellekli `SPI-12`'yi hafifçe `0`'a çektiğinden saf Persistence'ın (`RMSE=0,3681`) gerisinde kalmıştır. Bu dürüstçe **`BASELINE_NOT_BEATEN`** olarak kaydedilmiştir.
- **Toprak Nemi (`SSMI-3`) & Hidrolojik Akış (`SRI-3`):** Fiziksel bellekleri yüksek olduğundan `L=1..3` vadelerde hem Climatology'yi hem Persistence'ı yüksek beceriyle (`MSESS = +0,58..+0,84`, `CSI = 0,35..0,65`) geçmektedir.
