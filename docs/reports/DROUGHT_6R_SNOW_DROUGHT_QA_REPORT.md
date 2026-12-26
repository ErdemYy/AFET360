# AFET360 — DROUGHT-6R Kar Kuraklığı (JFM ve DJF — Toplam Yağış + T2m + SWE) QA Raporu

- **Bölge Tanımı:** `SWE_DEFINED_HIGH_SNOW_REGION_REF_MAR_SWE_GE_50MM` (`2355` hücre; sabit coğrafi kutu yerine gerçek referans Mart SWE `>= 50 mm w.e.` eşiği).
- **Bilimsel Düzeltme:** Kar yağışı tek başına toplam yağış kanıtı sayılmadı; DROUGHT-2R `00:00` UTC onarılmış `tp` ve ERA5-Land `t2m` birlikte kullanıldı; JFM ve DJF ayrı hesaplandı.

| Mevsim | Yıl | Pik SWE (mm w.e.) | Fiz. Derinlik (m) | Toplam Yağış Anomali | T2m Anomali | `sf/tp` Oranı | SWE Açığı | Mekanizma |
|---|---|---|---|---|---|---|---|---|
| `JFM` | `2021` | `98.85` | `0.414` | `12.88%` | `1.21 °C` | `0.7437` | `-44.39%` | `WARM_SNOW_DROUGHT_RESEARCH` |
| `JFM` | `2022` | `220.05` | `0.877` | `26.42%` | `-1.04 °C` | `0.8526` | `23.8%` | `NO_SNOW_DEFICIT` |
| `JFM` | `2023` | `33.83` | `0.135` | `-48.54%` | `1.61 °C` | `1.1278` | `-80.96%` | `COMPOUND_SNOW_DROUGHT_RESEARCH` |
| `JFM` | `2024` | `143.57` | `0.468` | `-16.66%` | `2.34 °C` | `0.9462` | `-19.23%` | `NO_SNOW_DEFICIT` |
| `JFM` | `2025` | `92.89` | `0.373` | `-31.05%` | `0.94 °C` | `0.7268` | `-47.74%` | `COMPOUND_SNOW_DROUGHT_RESEARCH` |
| `DJF` | `2021` | `81.02` | `0.39` | `-16.93%` | `2.23 °C` | `0.7751` | `-49.45%` | `COMPOUND_SNOW_DROUGHT_RESEARCH` |
| `DJF` | `2022` | `161.29` | `0.682` | `4.49%` | `0.49 °C` | `0.8211` | `0.64%` | `NO_SNOW_DEFICIT` |
| `DJF` | `2023` | `72.01` | `0.413` | `-70.79%` | `1.93 °C` | `1.6379` | `-55.06%` | `COMPOUND_SNOW_DROUGHT_RESEARCH` |
| `DJF` | `2024` | `131.97` | `0.496` | `-41.38%` | `3.23 °C` | `1.2308` | `-17.65%` | `NO_SNOW_DEFICIT` |
| `DJF` | `2025` | `88.93` | `0.432` | `-32.85%` | `0.38 °C` | `0.8558` | `-44.51%` | `DRY_SNOW_DROUGHT_RESEARCH` |
