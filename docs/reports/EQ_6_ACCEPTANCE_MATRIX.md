# AFET360 Deprem Modülü — EQ-6 Kabul Matrisi (40 Madde)

**Faz:** `EQ-6` · **Tarih:** 2026-11-28 · **Durum:** `REVIEW_REQUIRED`

| # | Kabul Kriteri | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | EQ-5 review resolution | **PASS** | `EQ_5_REVIEW_RESOLUTION.md`, commit `50b32e73` |
| 2 | HDBSCAN doğrulaması | **PASS** | Exact O(N)-memory Prim MST, `ARI = 1,0000` |
| 3 | Magnitude threshold / Mc ayrımı | **PASS** | `M >= 3.0` → `MAGNITUDE_THRESHOLD_FILTERED` |
| 4 | GEM 215/216 açıklaması | **PASS** | Ham SHA-256 korundu; `PB_5446.0` bbox-only kanıtlandı (`215` gerçek kesişim) |
| 5 | EQ-H3 scientific review | **PASS** | Sekans düzeyi (`n=58`, Poisson `p=0,0080`, gürültü `p=0,0819`) + Moran 120 km/KNN-8 |
| 6 | EQ-5 kapanışı | **PASS** | `EQ-5 -> ACCEPTED / CLOSED` |
| 7 | Wildfire izolasyonu | **PASS** | Başlangıç & final salt-okunur ana worktree denetimi |
| 8 | Snapshot preservation | **PASS** | `eq2-aegean-v1`, `eq4-v1`, `eq4-v2`, `gem-gaf-db-harmonized-v1` değiştirilmedi |
| 9 | Scientific modelling protocol | **PASS** | `EARTHQUAKE_ETAS_RESEARCH_PROTOCOL.md` |
| 10 | Cohort eligibility | **PASS** | Her sekans için `snapshot`, `Mc`, `magnitude_type`, `sample_size` ayrıldı |
| 11 | Declustering | **PASS** | GK-1974 & ZBZ-2013 (`VALID`); Reasenberg-1985 (`FEASIBILITY_ONLY`) |
| 12 | Modified Omori–Utsu | **PASS** | Kesin nokta süreci MLE, $p \to 1$ kararlılığı, bootstrap CI, KS kalıntı |
| 13 | STAI sensitivity | **PASS** | `t_start = 0.0 / 0.1 / 0.5 d` + `M >= 2.0` vs `M >= 3.0` |
| 14 | Båth law | **PASS** | Aynı magnitüd ailesi kontrolü, `INCOMPATIBLE_MAGNITUDE_TYPES` koruması |
| 15 | Poisson baseline | **PASS** | Yalnızca eğitim penceresinden kestirim, %95 PI, held-out LL |
| 16 | Temporal ETAS | **PASS** | `eq6.etas.temporal_mle.v1`, prehistory politikası, integral doğrulaması |
| 17 | ETAS parameter stability | **PASS** | Dallanma oranı $\eta_\infty < 1$, süperkritik fail-closed reddi |
| 18 | Spatiotemporal ETAS feasibility | **PASS** | Açıkça `FEASIBILITY_ONLY` (temporal ETAS olarak karıştırılmadı) |
| 19 | Memory-bounded execution | **PASS** | Dense $N \times N$ yok; `74,2 s`, OS process RAM `< 2 GiB` |
| 20 | Chronological evaluation | **PASS** | `train=[0.1, 30] d`, `eval=[30, 90] d`, birebir aynı olay kümesi |
| 21 | Leakage prevention | **PASS** | `assert_no_chronological_leakage`, `as_of_eligible = false` |
| 22 | Synthetic parameter validation | **PASS** | `test_earthquake_eq6.py` (Poisson, Omori, $p=1$, ETAS, GMM, leakage) |
| 23 | Real sequence evaluation | **PASS** | 2017 Bodrum–Kos, 2020 Sisam–İzmir, 2017 Midilli, 2019 Denizli–Bozkurt |
| 24 | Scientific uncertainty | **PASS** | Bootstrap CI, %95 PI, $\tau / \phi / \sigma_{\text{total}}$, 16–84. yüzdelikler |
| 25 | EQ-H4 status | **PASS** | **`PARTIALLY_SUPPORTED`** (dürüst retrospektif değerlendirme) |
| 26 | ESHM20 source readiness | **PASS** | DataCite DOI `10.12686/eshm20-main-datasets` (`CC-BY-4.0`, katı TLS) |
| 27 | TLS and licence gates | **PASS** | `hazard.efehr.org = BLOCKED_TLS_CHAIN`, AFAD/KOERI/MTA bloklu korundu |
| 28 | GMM feasibility | **PASS** | Akkar et al. (2014) $R_{JB}$ + fail-closed `R_EPI_KM` reddi |
| 29 | Ground-motion scientific boundaries | **PASS** | `REFERENCE_ROCK_SCENARIO`, ölçülmüş PGA veya bina hasarı değil |
| 30 | PSHA scientific boundaries | **PASS** | `METADATA_AND_FEASIBILITY_ONLY`, sahte tehlike haritası yok |
| 31 | Migration isolation | **PASS** | `eq6_earthquake_aftershock` (`52` science tablo, `117` science trigger) |
| 32 | Read-only API | **PASS** | 14 yeni `/aftershocks/*`, `/research-models/*`, `/hazard/*` ucu |
| 33 | Backward compatibility | **PASS** | Mevcut `48` uç korundu → toplam `62` deprem API ucu |
| 34 | Resource budgets | **PASS** | `20,3 KiB` yeni ağ (`< 100 MiB`), `< 1 MiB` ek disk, OS RAM `< 2 GiB` |
| 35 | Security gates | **PASS** | `0` secret, `0` yeni bağımlılık, katı TLS korundu |
| 36 | Frontend freeze | **PASS** | `apps/web/` altında `0` değişiklik |
| 37 | Graphify | **PASS** | İzole `AFET360-Earthquake/graphify-out/` + tam 64 karakter SHA-256 |
| 38 | Review CI | **PASS** | GitHub Actions Run `46153795686` (`fb4ea8dc`, 19/19 kalite kapısı SUCCESS, 253/253 Pytest, 0 skipped) |
| 39 | Automatic scheduler DISABLED | **PASS** | `automatic_collection_enabled = false` |
| 40 | EQ-7 NOT_STARTED | **PASS** | Operasyonel alarm / frontend / EQ-7 başlatılmadı |
