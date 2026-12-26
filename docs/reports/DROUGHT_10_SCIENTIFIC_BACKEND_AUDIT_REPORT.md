# AFET360 — DROUGHT-10 Bilimsel Backend Denetim Raporu

- **ECMWF 2022-09..2024-02 Onarım Yayılımı:** DROUGHT-2R'de `00:00` UTC ile onarılan yağış ve DROUGHT-6R/7R'de onarılan akış/kar serileri tüm bağımlı ürünlere (SPI V2, SPEI V2, SRI V3, Bileşik Kuraklık, DROUGHT-8R/9R) yansıtılmıştır; V1 ürünler superseded olarak izole edilmiştir.
- **Sızıntı ve Strict-As-Of Bütünlüğü:** Referans (`1991–2020`) ve değerlendirme (`2021–2025`) ayrımı, fold-only `1991–2014` doğrulaması, 9-alanlı temporal envelope ve `RETROSPECTIVE_ARCHIVE` etiketlemesi doğrulanmıştır.
- **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_drought_declaration=false`, `operational_drought_declaration=false`, `global_system_baseline_frozen=false`.
