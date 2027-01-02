# AFET360 — MODEL-03B Ulusal Kuraklık Kapsama Matrisi (81 İl & 115 Havza)

- **Tarih:** 1 Ocak 2027 · **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`
- **Coğrafi Birim Toplamı:** `81` İl (`TR-01..TR-81`) + `115` HydroBASINS L6 Araştırma Havzası = **`196` birim** (`INSUFFICIENT_SPATIAL_SUPPORT = 0`, `INSUFFICIENT_TEMPORAL_SUPPORT = 0`, `VALIDATION_DATA_INSUFFICIENT = 0`; tüm birimlerde kalibrasyon durumu **`NOT_CALIBRATED`**).

---

## Ürün × Vade Bazında 81 İl ve 115 Havza Durum Dağılımı

| Ürün | Vade (Ay) | Seçilen Model (Val-Only) | `TRAINED_RESEARCH` İl (`81`) | `BASELINE_NOT_BEATEN` İl | `TRAINED_RESEARCH` Havza (`115`) | `BASELINE_NOT_BEATEN` Havza | Genel Paket Durumu |
| --- | :-: | --- | ---: | ---: | ---: | ---: | --- |
| `SPI-1` | 1 | `regularized_regression_panel` | 57 | 24 | 84 | 31 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-1` | 2 | `damped_anomaly_persistence` | 43 | 38 | 56 | 59 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-1` | 3 | `damped_anomaly_persistence` | 51 | 30 | 86 | 29 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-1` | 6 | `ar_arima_per_unit` | 41 | 40 | 56 | 59 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| **`SPI-3`** | **1** | **`regularized_regression_panel`** | **77** | **4** | **108** | **7** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`)** |
| **`SPI-3`** | **2** | **`regularized_regression_panel`** | **61** | **20** | **77** | **38** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`)** |
| `SPI-3` | 3 | `ar_arima_per_unit` | 40 | 41 | 50 | 65 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-3` | 6 | `damped_anomaly_persistence` | 71 | 10 | 95 | 20 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-6` | 1 | `regularized_regression_panel` | 27 | 54 | 40 | 75 | **`BASELINE_NOT_BEATEN`** (vs Pers) |
| `SPI-6` | 2 | `regularized_regression_panel` | 24 | 57 | 33 | 82 | **`BASELINE_NOT_BEATEN`** (vs Pers) |
| `SPI-6` | 3 | `regularized_regression_panel` | 42 | 39 | 53 | 62 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-6` | 6 | `ar_arima_per_unit` | 42 | 39 | 50 | 65 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SPI-12` | 1..6 | `regularized_regression_panel` | 4–29 | 52–77 | 10–36 | 79–105 | **`BASELINE_NOT_BEATEN`** (vs Pers) |
| **`SSMI-3`** | **1** | **`regularized_regression_panel`** | **74** | **7** | **103** | **12** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`)** |
| **`SSMI-3`** | **2** | **`ar_arima_per_unit`** | **73** | **8** | **99** | **16** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`)** |
| `SSMI-3` | 3 | `ar_arima_per_unit` | 59 | 22 | 89 | 26 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| `SSMI-3` | 6 | `damped_anomaly_persistence` | 54 | 27 | 84 | 31 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`) |
| **`SPEI-3`** | **1** | **`regularized_regression_panel`** | **81** | **0** | **114** | **1** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`, V2 overlap)** |
| **`SPEI-3`** | **2** | **`regularized_regression_panel`** | **78** | **3** | **107** | **8** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`, V2 overlap)** |
| `SPEI-3` | 3 | `hist_gradient_boosting_panel` | 59 | 22 | 88 | 27 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`, V2 overlap) |
| `SPEI-3` | 6 | `hist_gradient_boosting_panel` | 66 | 15 | 99 | 16 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`, V2 overlap) |
| **`SRI-3`** | **1** | **`regularized_regression_panel`** | **67** | **14** | **89** | **26** | **`TRAINED_RESEARCH` (`NOT_CALIBRATED`, V3 overlap)** |
| `SRI-3` | 2 | `regularized_regression_panel` | 62 | 19 | 86 | 29 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`, V3 overlap) |
| `SRI-3` | 3 | `regularized_regression_panel` | 53 | 28 | 84 | 31 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`, V3 overlap) |
| `SRI-3` | 6 | `hist_gradient_boosting_panel` | 48 | 33 | 80 | 35 | `TRAINED_RESEARCH` (`NOT_CALIBRATED`, V3 overlap) |

*(Birim bazlı tüm `196` kimliğin eksiksiz JSON kaydı `.local/model02_work/models/drought_national/dr-p2-national-20270101T131420Z-4c277c3f/dr_p2_national_study_results.json` içinde saklanır; referansı geçemeyen birimlere sahte başarı atanmamıştır.)*
