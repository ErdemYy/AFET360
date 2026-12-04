# AFET360 — EQ-BE4 Kabul Matrisi

- **Faz:** EQ-BE4 (`REVIEW_REQUIRED`) · **Tarih:** 4 Aralık 2026

| # | Kriter | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-BE3 Live Runtime Acceptance & Closure | **PASS** | Commit `ca11d81`, `33/33` restart, `5/5` canlı API, **`28/28` canlı Edge PASS**, `EQ_BE3_CLOSURE_REPORT.md` |
| 2 | `SA[1.00s]` Gridded Map Recovery Attempt | **BLOCKED** | `0.5°×0.5°` ETH Zürich `/v1/maps/area` `HTTP 500` (`60.8 s`); GitLab toplu dosya yok; sahte raster üretilmedi (`8` COG + `84` `SA[1.00s]` eğri korundu) |
| 3 | MapLibre Numerical Hazard Tile Service | **PASS** | `/tilejson` + `/tiles/{z}/{x}/{y}.png` (`p50=19.61 ms`, `1.707 B`, `NoData` şeffaf, `422`/`403`/`404` korumalı) |
| 4 | Atlas Spatial Density Aggregation | **PASS** | `/canonical-events/density` Muğla v2 (`48.934`, `144` hücre, `reconciled=true`, `p50=82.78 ms`) & Ege (`11.026`, `513` hücre, `p50=49.98 ms`) |
| 5 | Bounded Local PostGIS Vector Tiles (MVT) | **PASS** | `/canonical-events/tiles/{z}/{x}/{y}.mvt` (`ST_AsMVT`, `z=6` `p50=65.08 ms`, `z=8` `p50=48.06 ms`, `LOCAL_RESEARCH_ONLY`, `private, no-store`) |
| 6 | STAI Early-Time Scientific Review | **PASS (FEASIBILITY_ONLY)** | `5` kohort tanı kalıcı (`4` `EMPIRICAL_DIAGNOSTIC_ONLY`, Denizli `INSUFFICIENT_SAMPLE`); parametrik düzeltme dürüstçe `FEASIBILITY_ONLY` |
| 7 | Omori–Utsu Joint NHPP Bootstrap Uncertainty | **PASS** | `4` geçerli kohortta `60/60` ortak `(K,c,p)` tekrar + 25-noktalı `p05..p95` bandı, Denizli `INSUFFICIENT_SAMPLE`, ETAS `REJECTED_SUPERCRITICAL` korundu |
| 8 | Pre-Defined Sensitivity & Declustering Scope | **PASS** | `5` kohort × `16` durum kalıcı (Sisam `60 km`/`70 km v2` korundu); Reasenberg `FEASIBILITY_ONLY` |
| 9 | Migration (`eq_be4_advanced_scientific`) & Restart | **PASS** | Ön yedek `383867b0...`, `15` çalışma idempotent, restart **`34/34` tablo & `17/17` SHA-256** %100 eşit |
| 10 | Live Frontend Regression & Quality Gates | **PASS** | `apps/web/` `0` değişiklik, canlı **`28/28` Earthquake Edge PASS**, Pytest, Ruff, Mypy, Vitest, Security `4/4` PASS, CI exact HEAD doğrulaması |
| 11 | Consolidated Codex Handoff, Graphify & PR #7 | **PASS** | `EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md`, `earthquake_openapi_eq_be4.json` (`82` GET), Graphify artımlı graf + manifest, Draft PR `#7` |
