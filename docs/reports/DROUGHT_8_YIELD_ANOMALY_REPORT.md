# AFET360 — DROUGHT-8 Tarımsal Verim Anomalileri (Sızıntısız Detrended) Raporu

- **Baseline ID:** `YIELD_REF_1991_2020_LINEAR_DETREND_V1` (`1991–2020` referans ortalaması `2605.47 kg/ha`, teknolojik trend eğimi `+47.0896 kg/ha/yıl`).
- **Sızıntı Koruması:** Doğrusal trend yalnızca `1991–2020` referansında fit edilmiştir; `2021–2024` değerlendirme yılları trendi etkilemez (`is_yield_forecast=false`).

| Yıl | Dönem | Verim (kg/ha) | Ref Ort. Sapma | Trendden Arındırılmış Anomali | Detrended Z-Skoru |
|---|---|---|---|---|---|
| `2001` | `REFERENCE` | `2178.3` | `-16.40%` | `-8.99%` | `-1.3815` |
| `2007` | `REFERENCE` | `2410.2` | `-7.49%` | `-9.94%` | `-1.7065` |
| `2008` | `REFERENCE` | `2601.3` | `-0.16%` | `-4.48%` | `-0.7823` |
| `2014` | `REFERENCE` | `2832.1` | `+8.70%` | `-5.78%` | `-1.1143` |
| `2021` | `EVALUATION` | `2918.5` | `+12.01%` | `-12.50%` | `-2.6752` |
| `2022` | `EVALUATION` | `3464.7` | `+32.98%` | `+2.43%` | `0.5278` |
| `2023` | `EVALUATION` | `3659.1` | `+40.44%` | `+6.69%` | `1.4732` |
