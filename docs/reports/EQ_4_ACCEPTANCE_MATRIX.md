# AFET360 Deprem Modülü — EQ-4 Kabul Matrisi (37 Madde)

**Faz:** `EQ-4` · **Tarih:** 2026-11-27 · **Durum:** `REVIEW_REQUIRED`

| # | Kabul Kriteri | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | EQ-3 kapanış denetimi | **PASS** | `EQ_3_CLOSURE_REPORT.md`, `6b0a410` |
| 2 | Önceki skipped test açıklaması & düzeltmesi | **PASS** | `test_earthquake_eq3.py::test_eq3_isolated_postgis...` (`AFET360_RUN_SCIENCE_DB_TESTS`) |
| 3 | Wildfire izolasyonu | **PASS** | Başlangıç & final salt-okunur ana worktree denetimi |
| 4 | Mevcut `eq2-aegean-v1` katalog snapshot korundu | **PASS** | `19.582` kayıt / `11.026` canonical salt-okunur korundu |
| 5 | Mevcut `gem-gaf-db-harmonized-v1` fay snapshot korundu | **PASS** | `215` segment / `11.026` proximity değiştirilmedi |
| 6 | Düşük magnitüd katalog fizibilitesi | **PASS** | Resmî USGS/EMSC `/count` + ISC 2019 text probu |
| 7 | Ek edinim bütçesi (`<= 100 MiB` ağ, `<= 500 MiB` disk, `<= 2 GiB` RAM) | **PASS** | `9,44 MiB` ağ, `55,29 MiB` disk, `424,75 MiB` (edinim) / `594,84 MiB` (analiz) RAM |
| 8 | Lisans kapıları (AFAD/KOERI/MTA/EFEHR bloklu) | **PASS** | `seismicity.py`, `test_earthquake_eq4.py` |
| 9 | Checkpoint güvenliği & idempotent resume | **PASS** | `21/21` paket, `0` hata, `pending_count=0` |
| 10 | Magnitüd türü ayrımı (homojen ölçekler) | **PASS** | `normalize_magnitude_family`, `build_magnitude_type_inventory` |
| 11 | Acquisition censoring koruması | **PASS** | `LEFT_CENSORED` / `LOWER_BOUND_LIMITED` / `CENSORED_THRESHOLD_ONLY` |
| 12 | Analysis cohort versioning & checksum | **PASS** | `EarthquakeAnalysisCohort`, `input_checksum`, `output_checksum` |
| 13 | Magnitude-frequency distribution (artımlı + kümülatif) | **PASS** | `compute_mfd`, veri güdümlü `infer_rounding_increment` |
| 14 | MAXC | **PASS** | `estimate_mc_maxc` + düşük kestirim yanlılığı notu |
| 15 | GFT (%90 ve %95) | **PASS** | `estimate_mc_gft` + yakınsamama (`NO_CONVERGENCE`) koruması |
| 16 | MBS | **PASS** | `estimate_mc_mbs` + Shi–Bolt kararlılık penceresi |
| 17 | Gutenberg–Richter Aki–Utsu MLE | **PASS** | `estimate_gutenberg_richter` + $\Delta M / 2$ + kümülatif/yıllık $a$ ayrımı |
| 18 | Bootstrap uncertainty (IID + temporal block) | **PASS** | Deterministik seed + `ci95_iid` + `ci95_block` |
| 19 | $M_c$ belirsizlik duyarlılığı | **PASS** | `mc_sensitivity_b_min/max` + belirsiz kuyruk hariç tutma duyarlılığı |
| 20 | Temporal completeness (`2026_partial` korumalı) | **PASS** | `2000–2009`, `2010–2014`, `2015–2019`, `2020–2025`, `2026_partial` |
| 21 | Spatial completeness (deprem grid'i, sahte interpolasyon yok) | **PASS** | `eq4.spatial_grid.wgs84_deg.v1`, `UNCLASSIFIED_NO_VERIFIED_COASTLINE` |
| 22 | Sismisite hızı | **PASS** | `compute_seismicity_rate` + `is_partial_period` |
| 23 | Derinlik dağılımı (null/fixed/negatif ayrımı) | **PASS** | `compute_depth_distribution` |
| 24 | Inter-event time (geri sayım değil) | **PASS** | `compute_inter_event_times` |
| 25 | Sentetik parametre doğrulaması | **PASS** | `EARTHQUAKE_EQ4_SCIENTIFIC_VALIDATION.md` (gerçek veriden ayrı) |
| 26 | Gerçek 5-cohort bilimsel analiz | **PASS** | `eq2-aegean-v1` + `eq4-mugla-offshore-lowmag-v1` (14 cohort koşusu) |
| 27 | `EQ-H2` dürüst bilimsel değerlendirme | **PASS** | `PARTIALLY_SUPPORTED` (sınırlar açıkça belgelendi) |
| 28 | Yetersiz örneklem koruması (`N < 50`) | **PASS** | `INSUFFICIENT_SAMPLE` (C5 1970–1999 ve küçük hücreler) |
| 29 | Eksik veri / dejenere varyans koruması | **PASS** | `DEGENERATE_VARIANCE`, sıfır uydurma yok |
| 30 | Migration isolation (`eq4_earthquake_seismicity_analytics`) | **PASS** | `science` 41 tablo, 95 science / 109 toplam trigger |
| 31 | API geriye dönük uyumluluk (`26 + 11 = 37` uç) | **PASS** | Mevcut 26 uç korundu + 11 `/analytics/*` ucu |
| 32 | Security gates & secret scan (`0` bulgu) | **PASS** | Yerel gitleaks + Review CI |
| 33 | Frontend freeze (`apps/web/` = `0`) | **PASS** | `FRONTEND_CHANGES=0` |
| 34 | İzole Graphify güncellemesi | **PASS** | `AFET360-Earthquake/graphify-out/` |
| 35 | Review CI | **PASS** | GitHub Actions Run `46044872382` (`4a6092c8`, 19/19 kalite kapısı SUCCESS) |
| 36 | Otomatik scheduler `DISABLED` | **PASS** | `automatic_collection_enabled = false` |
| 37 | `EQ-5` `NOT_STARTED` | **PASS** | ETAS / DBSCAN / PSHA / tahmin yok |
