# AFET360 — DROUGHT-10 Nihai Modül Envanteri (DROUGHT-0..9R)

| Faz | PR | Final Commit | Exact-Head CI | Migration | Kümülatif GET API | Aktif Bilimsel Ürün |
|---|---|---|---|---|---|---|
| DROUGHT-0R | PR #31 | `59746ddb` | `50049168723` PASS | `dr_0001_foundation` | `13` | Kaynak, lisans & sözleşme temeli |
| DROUGHT-1R | PR #32 | `98fd083b` | `50624323206` PASS | `dr_0002_national_data` | `33` | 81 il, 115 HydroBASINS L6, 0,10° grid, Grup A |
| DROUGHT-2R | PR #34 | `744669eb` | `50849503258` PASS | `dr_0003_meteorological_drought` | `53` | ECMWF 00:00 UTC onarılmış SPI-1..24 V2 |
| DROUGHT-3R | PR #35 | `afe1b07b` | `51598912648` PASS | `dr_0004_evapotranspiration_spei` | `71` | FAO-56 aylık yakl. ET0 & SPEI-1..24 V2 |
| DROUGHT-4R | PR #36 | `9c595a4e` | `51606132704` PASS | `dr_0005_soil_moisture_agri` | `90` | Kök bölgesi (0–100 cm) SSMI V2 |
| DROUGHT-5R | PR #37 | `273686ee` | `51618574944` PASS | `dr_0006_vegetation_stress` | `104` | MODIS C6.1 5-bölge pilotu (`2001–2020`) |
| DROUGHT-6R | PR #38 | `e4eb40d5` | `51930691660` PASS | `dr_0007_hydrological_drought` | `126` | Konservatif akış, SWE V2, JRC V2 |
| DROUGHT-7R | PR #39 | `70bb4697` | `51936344969` PASS | `dr_0008_compound_drought` | `146` | Tam SRI V3 (`8.258` hücre) + 1991–2025 bileşik seri |
| DROUGHT-8R | PR #40 | `514ed6a7` | `51941139538` PASS | `dr_0009_historical_impacts` | `166` | Tarihsel etki V2, WB `1991–2024` tarım, strict-as-of |
| DROUGHT-9R | PR #41 | `3ac727e8` | `51943939915` PASS | `dr_0010_forecast_verification` | `190` | Kronolojik split, fold-only SPI, 5 baseline doğrulama |
