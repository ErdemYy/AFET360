# AFET360 — Taşkın Modülü Veri Kalitesi Özeti (`DATA_QUALITY.md`)

**Güncelleme:** 14 Aralık 2026

- **FL-1 Coğrafya:** 81/81 il (`ST_IsValid=true`, `0` çakışma, TR/EN bağımsız doğrulamalı), HydroBASINS L6 (`115` TR kesişim / `239` bbox, `11` onarımlı), L8 (`1.206` TR kesişim / `2.416` bbox, `36` onarımlı), HydroRIVERS (`40.424` TR kesişim / `49.900` bbox, `0` geçersiz).
- **FL-2B Gerçek Olaylar (`n = 63`, `1988–2023`):** `Q01–Q09` `63/63` PASS; `Q10` `61` `NOT_APPLICABLE` + `2` gerçek çelişki (`1` `MANUAL_REVIEW` çifti — `start_time`, `event_type`, `geometry` çelişkisi); `50` pozitif / `13` `NULL` can kaybı; `0` eksik tarih; `0` eksik geometri (`61` `BASIN_AREA`, `2` `APPROXIMATE_POINT`, `0` `EXACT_POLYGON`).
- **FL-3 Yeterlilik:** 5/5 denetimli ML kapısı karşılanmadı (`MODEL_NOT_TRAINED`); sıfır sentetik negatif etiket, sıfır sahte tahmin.
