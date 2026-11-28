# AFET360 Deprem Modülü — EQ-5 Kabul Matrisi (37 Madde)

**Faz:** `EQ-5` · **Tarih:** 2026-11-28 · **Durum:** `REVIEW_REQUIRED`

| # | Kabul Kriteri | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | EQ-4 review resolution | **PASS** | `EQ_4_REVIEW_RESOLUTION.md`, commit `ff92d52` |
| 2 | EMSC coverage recovery | **PASS** | `17/17` yıllık pencere `COVERAGE_COMPLETE` (`30.386` beklenen/dönen, `30.350` tekil, `+21.643` yeni) |
| 3 | Truncation regression protection | **PASS** | `test_emsc_truncation_regression_never_marks_completed` |
| 4 | Gutenberg–Richter scientific validation | **PASS** | Izgara hizalama + Tinti–Mulargia + 3.600 Monte Carlo (`18/18` hücre `%92,5–%97,5`) |
| 5 | Mc censoring protection | **PASS** | `is_conditional_censored_estimate`, çoklu eşik duyarlılığı (`2.0 / 3.2 / 3.3`) |
| 6 | EQ-H2 reassessment | **PASS** | `eq4-mugla-offshore-lowmag-v2` üzerinde `PARTIALLY_SUPPORTED` teyit edildi |
| 7 | Graphify manifest correction | **PASS** | `scripts/update_graphify_manifest.py`, tam 64 karakter SHA-256 |
| 8 | EQ-4 closure | **PASS** | 10/10 kapanış koşulu sağlandı → `ACCEPTED / CLOSED` |
| 9 | Wildfire isolation | **PASS** | Başlangıç & final salt-okunur ana worktree denetimi |
| 10 | Snapshot preservation | **PASS** | `eq2-aegean-v1`, `gem-gaf-db-harmonized-v1`, `eq4-mugla-offshore-lowmag-v1` değiştirilmedi |
| 11 | Analysis cohort eligibility | **PASS** | Ege ve Muğla birleştirilmedi; eksik/sansürlü dönemler açıklandı |
| 12 | DBSCAN | **PASS** | `eq5.dbscan.geodesic.v1`, deterministik, core/border/noise |
| 13 | HDBSCAN | **PASS** | `eq5.hdbscan.geodesic.v1`, persistence + membership strength (`0` yeni bağımlılık) |
| 14 | ST-DBSCAN | **PASS** | `eq5.st_dbscan.geodesic.v1`, ayrı `eps_km` & `eps_hours` |
| 15 | Geodesic spatial metric | **PASS** | `WGS84_HAVERSINE_KM`, `pyproj.Geod` ile `< %0,5` doğrulandı |
| 16 | Memory-bounded execution | **PASS** | Yoğun $N \times N$ yok; tepe kümelendirme RAM `32,88 MiB < 2 GiB` |
| 17 | Parameter protocol | **PASS** | `EARTHQUAKE_CLUSTERING_PARAMETER_PROTOCOL.md` |
| 18 | Synthetic cluster validation | **PASS** | 7 sentetik senaryo, ST-DBSCAN zamansal ayrım `ARI=1.0` |
| 19 | Poisson controls | **PASS** | Uniform Spatial & Temporal Poisson → `%100` gürültü / `0` sahte küme |
| 20 | Real reference sequences | **PASS** | 2017 Bodrum–Kos, 2020 Sisam–İzmir, 2017 Midilli, 2019 Denizli–Bozkurt + 3 rejim |
| 21 | Cluster stability | **PASS** | Parametre (`ARI=0,977`), zaman (`ARI=0,968`), `%85` alt-örneklem (`ARI=0,977`) |
| 22 | KDE | **PASS** | `eq5.kde.equal_area.v1`, `events_per_km2_per_year`, edge correction |
| 23 | Spatial autocorrelation | **PASS** | Moran's I Queen & 75 km (`p=0,006` Ege; `p=0,016` Muğla) |
| 24 | Nearest-neighbor feasibility | **PASS** | Zaliapin–Ben-Zion (`MW` `FEASIBLE_RESEARCH_ONLY`, `ML` `LIMITED_BY_CENSORED_MC_OR_SCALE_MIX`) |
| 25 | Active fault proximity | **PASS** | GEM GAF-DB `2D_SURFACE_TRACE_ONLY`, medyan `7,100 km` |
| 26 | EQ-H3 statistical evaluation | **PASS** | 2 null baseline (`-4,61 km` ve `-1,79 km`, `p=0,002`) → `PARTIALLY_SUPPORTED` |
| 27 | Scientific boundaries | **PASS** | `official_warning=false`, `causal_attribution=NOT_ESTABLISHED`, `as_of_eligible=false` |
| 28 | Migration isolation | **PASS** | `eq5_earthquake_clustering` (`47` science tablo, `107` science trigger) |
| 29 | Read-only API | **PASS** | 11 yeni `/api/v1/earthquakes/clustering/*` ucu (sayfalamalı, sınırlı) |
| 30 | Backward compatibility | **PASS** | Mevcut `37` uç korundu → toplam `48` deprem API ucu |
| 31 | Resource budgets | **PASS** | `15,82 MiB` ağ (`< 100 MiB`), `124,93 MiB` disk (`< 500 MiB`), `641 MiB` tepe RAM (`< 4 GiB`) |
| 32 | Security gates | **PASS** | `0` secret bulgusu, `0` yeni harici bağımlılık, strict TLS korundu |
| 33 | Frontend freeze | **PASS** | `apps/web/` altında `0` değişiklik |
| 34 | Graphify | **PASS** | İzole `AFET360-Earthquake/graphify-out/` + tam 64 karakter SHA-256 manifest |
| 35 | Review CI | **PASS** | GitHub Actions Run `46140559932` (`13e3f7aa`, 19/19 kalite kapısı SUCCESS, 244/244 Pytest) |
| 36 | Automatic collection DISABLED | **PASS** | `automatic_collection_enabled = false` |
| 37 | EQ-6 NOT_STARTED | **PASS** | ETAS / PSHA / risk skoru / kesin tahmin yok |
