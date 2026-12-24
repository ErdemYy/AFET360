# AFET360 — DROUGHT-4 Kabul Matrisi

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| # | Kabul Kriteri | Kanıt / Ölçüm | Durum |
|---|---|---|---|
| 1 | DROUGHT-3R (PR #35) exact-head CI doğrulaması | HEAD `afe1b07bf453b9c627d50f61d5a71c03c37042b5`, Full CI `51598912648` **PASS** | `PASS` |
| 2 | İzole `AFET360-Drought-DR4` worktree & branch | `antigravity/drought-dr4-soil-moisture-agricultural-drought` (`afe1b07` tabanlı), `apps/web/` = `0` | `PASS` |
| 3 | Birincil literatür & kaynak incelemesi | ECMWF CKB, Hao & AghaKouchak 2014, ESA CCI, NASA SMAP/NSIDC, ISMN, JRC EDO, FAO-56, MGM | `PASS` |
| 4 | Kontrollü Grup C edinimi (`<= 150 MiB`, smoke `<= 20 MiB`) | 6/6 ERA5-Land `VERIFIED_COMPLETE`, smoke `0,18 MiB`, toplam `47,23 MiB` (`49.521.960 B`), `0 B` retry | `PASS` |
| 5 | ESA CCI & NASA SMAP dürüst durum kaydı | ESA CCI `BLOCKED_TERMS_OR_ACCESS` (`0 B`), SMAP `AUTH_REQUIRED / NOT_ACQUIRED` (`0 B`, kimlik uydurulmadı) | `PASS_WITH_LIMITATIONS` |
| 6 | 4 katman (`swvl1..4`) + kalınlık ağırlıklı kök bölgesi (`0–100 cm`) | `8.258 / 8.613` geçerli hücre, `0.07/0.21/0.72` ağırlık, `l4_excluded=true`, `is_plant_available_water=false` | `PASS` |
| 7 | 1991–2020 klimatoloji, anomali, yüzdelik & tie-aware SSMI-1/3/6/12 | Sıfır eval sızıntısı, 7 ayrı SHA-256 hash, 33 sabit hücre reddedildi | `PASS` |
| 8 | İzole SciPy 1.15.2 tie-aware SSMI sayısal doğrulama | `max_ssmi_abs_diff = 1,12e-07`, `production_deps_modified=false` | `PASS` |
| 9 | SPI–SPEI–SSMI lag-response & tarihsel analiz | L1 lag `0m`, RZ lag `1–2m`, L4 lag `5–7m`; 2023 ıslak yıl L1 `+0,12` vs L4 `-0,68` | `PASS` |
| 10 | 81 il & 115 HydroBASINS L6 çift aggregation & epizotlar | İki yöntem ayrı; L1 `23`, RZ `4`, L4 `2` epizot (`right_censored` korunarak) | `PASS` |
| 11 | Tarım/sulama/PAW hazırlık sınırları & 6 cross-hazard handoff | Cropland `FEASIBILITY_ONLY`, Irrigation `NOT_AVAILABLE`, PAW `INSUFFICIENT_INPUTS` | `PASS` |
| 12 | `dr_0005_soil_moisture_agricultural_drought` & +19 API (90 toplam) | 11 tablo, 0 `BYTEA`, `afet360_app` yalnız `SELECT`, `quality_recovery.py` güncellendi, 90 GET doğrulandı | `PASS` |
| 13 | Donanım bütçesi (`<= 2 GiB RSS`, `<= 2 GiB disk`, `<= 2` thread) | OS Peak RSS `1.553,87 MiB`, Traced `1.417,88 MiB`, Disk `94,91 MiB`, `220,48 s` | `PASS` |
| 14 | Test, lint, tip & Full CI | `ruff=0`, `mypy=0`, `pytest` `37/37 PASS`, Draft PR Full CI sonrası kesinleşecek | `READY_FOR_CI` |
| 15 | Değişmez statüler & Graphify | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_agricultural_drought_declaration=false`, Graphify `NOT_RUN` | `PASS` |
