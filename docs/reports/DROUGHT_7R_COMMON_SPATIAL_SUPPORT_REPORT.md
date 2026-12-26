# AFET360 — DROUGHT-7R Ortak Mekânsal Destek ve Sıcaklık NaN QA Raporu

- **Yöntem Ayrımı:** (1) Ortak hücre desteğinden alan ağırlıklı göstergeler (`SPI V2 + SPEI V2 + SSMI V2 + SRI V3`), (2) Ulusal toplulaştırılmış fiziksel değişkenlerden hesaplanan `AGGREGATED_RUNOFF_SRI`, (3) Keşifsel karşılaştırma.
- **Sıcaklık `nansum` Düzeltmesi:** Eksik hücreler sıfır sayılmaz; tamamen eksik sıcaklık verisinde `hot_stress_status = UNKNOWN`. Sabit/geçersiz korelasyonlar `NULL` (`None`) döner.

| Pencere | Yöntem 1 Ortak Hücre SRI (Eval) | Yöntem 2 Agg-Runoff SRI (Eval) | Ortak Hücre Üçlü Aylar (Eval) | T2m UNKNOWN Ay |
|---|---|---|---|---|
| `W1` | `-0.5712` | `-0.7394` | `5/60` | `0` |
| `W3` | `-0.6131` | `-0.8963` | `6/60` | `0` |
| `W6` | `-0.6636` | `-1.0276` | `11/60` | `0` |
| `W12` | `-0.7021` | `-1.097` | `12/60` | `0` |
