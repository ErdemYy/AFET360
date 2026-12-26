# AFET360 — DROUGHT-9R Tahmin Sızıntı (Leakage) QA Raporu

- **İki Deney Ayrımı:**
  1. `FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION` (`INDEX_REFERENCE_INCLUDES_2015_2020_RETROSPECTIVE_CAVEAT`)
  2. `FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION` (`TRAINING_FOLD_ONLY_INDEX_AND_PARAMETERS_LEAKAGE_GUARDED` — SPI Gamma parametreleri yalnız `1991–2014` onarılmış yağış üzerinden yeniden fit edildi; 1991–2020 ulusal klimatoloji ürününün yerine geçmez).
- **Validasyon Notu:** `2016–2019` validasyon dönemi hiperparametre ayarı için kullanılmadı (`tuned_on_validation=false`).
