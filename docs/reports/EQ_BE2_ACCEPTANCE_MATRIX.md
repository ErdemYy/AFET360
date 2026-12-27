# AFET360 — EQ-BE2 Kabul Matrisi

- **Faz:** EQ-BE2 (`REVIEW_REQUIRED`) · **Tarih:** 3 Aralık 2026

| # | Kriter | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-BE1 Final Closure | **PASS** | Ayrı commit `858fc37`, `EQ_BE1_CLOSURE_REPORT.md`, `PROJECT_STATUS.md` (`ACCEPTED / CLOSED`) |
| 2 | Worktree & Wildfire Isolation | **PASS** | Yalnız `AFET360-Earthquake`; diğer worktree'ler, PR `#6/#8/#9`, ana `.env`/`.venv` dokunulmadı |
| 3 | Pre-Change Backup & Persistent Volume | **PASS** | `pre_eq_be2_afet360_eq_runtime.dump` (`41.567.143` bayt); `afet360_eq_runtime_pgdata` korundu |
| 4 | Alembic Migration (`eq_be2_advanced_backend`) | **PASS** | `3` yeni değişmez tablo, `6` tetikleyici, `2` bileşik indeks, `REQUIRED_HEAD` güncel, downgrade korumalı |
| 5 | Atlas Server-Side Filters & Antimeridian Guard | **PASS** | `bbox` (antimeridyen `422`), `start/end`, `magnitude_type`, `depth` + `unknown_depth`, `provider_scope` (JSONB containment, sıfır çift sayım) |
| 6 | Atlas Exact Filtered Count & Stable Cursor | **PASS** | `total_filtered_count` (`48.934`, `16.661`, `23.570`, `365`, `0`); keyset cursor sayfa 2 çakışma `0`; `statement_timeout=8000ms` |
| 7 | Full-Catalog UTC Temporal Aggregation | **PASS** | `/canonical-events/temporal-aggregation` (`hour..year`, `max_buckets<=2000`), Ege `11.026` & Muğla v2 `48.934` `reconciled=true` |
| 8 | Atlas EXPLAIN ANALYZE & Benchmark | **PASS** | Bbox+zaman `0.128 ms`, 48.934 olay UTC agregasyon `18.280 ms`, canlı p50 `29.9–76.2 ms` |
| 9 | Tinti–Mulargia Discrete MLE Persistence | **PASS** | `3` eşleşmiş snapshot kestirimi (`1.8508`, `1.1436`, `1.0765`), Aki–Utsu korundu, fail-closed `INSUFFICIENT_SAMPLE` |
| 10 | Multi-Window Temporal Completeness ($M_c(t)$) | **PASS** | `30` örtüşmeyen UTC pencere (`15` Ege + `15` Muğla v2; `MAXC`/`GFT_90`/`MBS`), ISC lag notu, `EQ-H2` yükseltilmedi |
| 11 | Approximate HDBSCAN & Benchmark | **PASS** | `N=2000` benchmark `ARI=0.9850 / AMI=0.9897`; `11.026` Ege `APPROXIMATE_SPARSE_KNN_MST` (`117` küme, `3.112` gürültü, `34.01 MiB`) |
| 12 | Cluster Member & Noise Geometries | **PASS** | `/clustering/runs/{id}/members-geojson` (`26.052` kayıt, `ASSIGNED_MEMBER`/`NOISE` ayrımı) + `/clusters/{id}/details` (sahte hull yok) |
| 13 | Second Fault Null Model | **PASS** | `HOMOGENEOUS_SPATIAL_POISSON` (`seed=20261203`, `2.000` nokta, medyan `7.318` vs `12.156 km`, etki `-4.838 km`, `p=0.005`, `PARTIALLY_SUPPORTED`) |
| 14 | Aftershock Membership Persistence & API | **PASS** | `6.656` aday (`3.898` uygun + `2.758` $M_c$ altı), ana şok hariç, Sisam v2 `186` korundu |
| 15 | Observed Aftershock Time Series | **PASS** | `15` kalıcı seri (`5` kohort × `DAILY_1D`/`THREE_DAY_3D`/`SIX_HOUR_6H`), 5/5 `reconciled=true`, model eğrisinden ayrı |
| 16 | Source Provenance Lineage | **PASS** | `/provenance/lineage` 3 snapshot için `VERIFIED_LINK` (EMSC/USGS) + `RIGHTS_RESTRICTED` (ISC), AOI çıkarımı yok |
| 17 | Restart Persistence | **PASS** | Kontrollü `restart` öncesi/sonrası `31/31` tablo ve `14/14` SHA-256 özeti %100 eşleşti |
| 18 | Backward Compatibility & Frontend Preservation | **PASS** | `63` mevcut GET korundu (`71` toplam), `apps/web/` `0` değişiklik, **28/28 Earthquake Edge PASS** |
| 19 | Regression & Security Quality Gates | **PASS** | Pytest (EQ-BE2 dahil), Ruff, Mypy, Gitleaks (`0`), `uv-audit`, `pnpm-audit`, `actionlint` PASS; tam CI exact HEAD'de doğrulanır |
| 20 | Scientific Boundaries & ESHM20 Scope | **PASS** | `research_only=true`, `official_warning=false`, `as_of_eligible=false`; sayısal ESHM20 **EQ-BE3 (`NOT_STARTED`)** |
| 21 | Graphify, Docs, Codex Handoff & No Main Merge | **PASS** | Graphify güncel (`409` kaynak, `3.422` düğüm, `9.202` kenar, `193` topluluk; `graph.json` SHA-256 `675393676303c79a...`, `scope-manifest.json` SHA-256 `91350b43b800ccdb...`), 13 yeni + 7 güncel belge, Draft PR `#7` (main merge & public deployment `NOT_PERFORMED`) |
