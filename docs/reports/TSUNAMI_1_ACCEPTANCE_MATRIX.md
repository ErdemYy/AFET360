# AFET360 — TSUNAMI-1 Kabul Matrisi (`TSUNAMI_1_ACCEPTANCE_MATRIX.md`)

**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Main Merge:** `YAPILMADI` · **TSUNAMI-2:** `PLANNED_NOT_STARTED`

| # | Kabul Kriteri | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | TSUNAMI-0R PR #55 exact-head CI PASS (taban checkpoint) | PASS | `14e935054f461d427822590d1c8e191216a03e81`, CI `52283597414` SUCCESS |
| 2 | İzole TSUNAMI-1 worktree & branch | PASS | `AFET360-Tsunami-TS1` / `antigravity/tsunami-ts1-national-coastal-bathymetry` |
| 3 | 81 il kıyı coğrafyası + 8 sınıflı sınır ayrımı + 28 kıyı ili uzlaşması | PASS | `28/81` `GEOMETRICALLY_RECONCILED_EXACT_MATCH`, `8.933,968 km` |
| 4 | 7 kıyı/kaynak sistemi + çift sayım koruması | PASS | `ts1_marine_systems.geojson` (`PROVISIONAL_RESEARCH_BOUNDARY`) |
| 5 | GEBCO bölgesel batimetri (`<= 80 MiB`) | PASS | `GEBCO_2020` `30,41 MiB`, `12/12` QA PASS |
| 6 | EMODnet DTM 2024 4 havza (`<= 350 MiB`) | PASS | `180,03 MiB`, `4/4` `12/12` QA PASS |
| 7 | Copernicus DEM GLO-30 reuse + yeni edinim (`<= 550 MiB`) | PASS_WITH_LIMITATIONS | `9` yeniden kullanım (`0 B`) + `25` yeni (`549,62 MiB`); `17` eksik pafta raporlandı |
| 8 | 12 sentetik + gerçek Raster QA | PASS | `test_ts1_12_gate_synthetic_raster_qa_fault_injection` PASS |
| 9 | GEBCO–EMODnet ortak destek karşılaştırması | PASS_WITH_LIMITATIONS | `LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON` (4 havza) |
| 10 | Dikey datum uzlaştırma dürüstlüğü | PASS_WITH_LIMITATIONS | `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`, sabit offset = `0` |
| 11 | Ulusal 9-metrik kapsama (81 il + 7 sistem) | PASS | `88` birim × `9` metrik gerçek pay/payda |
| 12 | Additive migration (`ts_0003_ts1_coastal_bathymetry`) & izole PostGIS QA | PASS | `24` tablo, `0 BYTEA`, `3` GiST, `afet360_app` SELECT-only |
| 13 | Salt okunur API paritesi | PASS | **`25`** GET route (`11` korunmuş + `14` yeni), `0` write route |
| 14 | Transfer (`<= 1.000 MiB`) & Disk (`<= 3 GiB`) bütçesi | PASS | `765,28 MiB` transfer, `872,81 MiB` disk, `0 B` retry/failed |
| 15 | Frontend (`apps/web/`) & diğer afet runtime değişikliği | PASS | **`0`** dosya değişikliği |
| 16 | Değişmez bilimsel statüler (14 bayrak) | PASS | Tümü `false` / `MODEL_NOT_TRAINED` / `NOT_MODEL_READY` / `NOT_CALIBRATED` |
