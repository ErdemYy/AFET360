# AFET360 — EQ-BE3 Kabul Matrisi

- **Faz:** EQ-BE3 (`ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION`) · **Tarih:** 4 Aralık 2026

| # | Kriter | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-BE2 Final Closure & Timeout Fix | **PASS** | Ayrı commit `c048eca`, `EQ_BE2_CLOSURE_REPORT.md`, `statement_timeout=8000ms` uzlaştırıldı |
| 2 | Worktree & Wildfire Isolation | **PASS** | Yalnız `AFET360-Earthquake`; diğer worktree'ler, PR `#6/#8/#9`, ana `.env`/`.venv` dokunulmadı |
| 3 | EFEHR TLS Root Cause & Strict TLS | **PASS** | `hazard.efehr.org` eksik `YE2` ara sertifikası kanıtlandı; `efehr-services.ethz.ch` `TLSv1.3` strict `certifi` PASS (`verify=False` yok) |
| 4 | Product License & Attribution Register | **PASS** | `CC-BY-4.0` + DOI `10.12686/a15`, `10.12686/eshm20-output`, `10.12686/eshm20-main-datasets` doğrulandı |
| 5 | Controlled Acquisition & Transfer Budget | **PASS** | `1.625.824` bayt (~1,55 MiB) << `1 GiB` cap, checkpoint/resume, SHA-256, `0` ham veri Git commit'i |
| 6 | Numerical Hazard Curves (`PGA`/`SA(0.2s)`/`SA(1.0s)`) | **PASS** | `252` doğrulanmış monoton eğri (`12` konum / `14` yerli düğüm, `mean` + `5` epistemik kantil, `Vs30=800 m/s`) |
| 7 | Numerical Hazard Rasters / COGs (`3×2` Matris) | **PARTIAL** | `4/6` ürün (`PGA` & `SA(0.20s)` × `475`/`2475` yıl → `8` doğrulanmış COG: Ege `3.082` + Muğla `792` hücre); `SA(1.00s)` harita ETH Zürich 5xx/timeout nedeniyle dürüstçe `BLOCKED` |
| 8 | Mathematical Validation & Cross-Check | **PASS** | `252/252` monotonluk, Poisson ayrımı, `48/48` eğri–harita çapraz kontrol medyan `%1,45` (maks `%5,66`) |
| 9 | Alembic Migration (`eq_be3_eshm20_numerical_hazard`) | **PASS** | `2` değişmez tablo, `4` tetikleyici, `afet360_app` yalnız `SELECT`, guarded `downgrade()`, CI `command.check()` |
| 10 | Read-Only Numerical Hazard API (`+5` GET → `76`) | **PASS** | `/hazard/products`, `/numerical-curves`, `/numerical-curves/{id}`, `/rasters`, `/rasters/{id}/sample` (`71` önceki uç korundu) |
| 11 | Source Access, Archive Safety & Scientific Tests | **PASS** | Yerel Pytest `254 passed, 38 DB-skipped` (tüm `292` test Linux CI'da çalışır), Ruff/Mypy/Vitest `31/31`/TS/ESLint/Build/Security `4/4` PASS |
| 12 | Local Live PostGIS Backup / Restart / Edge 28/28 | **PASS** | Docker `29.9.3` + `afet360_eq_runtime_pgdata` (`AutoRemove=false`), `pg_dump` SHA-256 `89cfb8726055d656...`, `252` eğri + `8` COG idempotent aktarım, restart **`33/33` tablo & `16/16` SHA-256** %100 eşit, canlı **`28/28` Earthquake Edge PASS** (`0` frontend değişikliği) |
| 13 | Frontend Preservation & Codex Handoff | **PASS** | `apps/web/` `0` dosya değişikliği; `EARTHQUAKE_BACKEND_CODEX_HANDOFF.md` ve `EARTHQUAKE_NUMERICAL_HAZARD_API_CONTRACT.md` güncel |
| 14 | Graphify, Docs & Draft PR #7 | **PASS** | Graphify güncel, 10 yeni + 7 güncel belge, Draft PR #7 (`main` merge & public deployment `NOT_PERFORMED`) |
