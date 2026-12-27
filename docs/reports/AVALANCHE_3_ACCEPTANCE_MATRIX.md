# AFET360 — AVALANCHE-3 Kabul Matrisi (`AVALANCHE_3_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı onayı olmadan `ACCEPTED`/`CLOSED`/`FROZEN` ilan edilmez)

---

| Kabul Kapısı | Gereksinim | Gerçek Sonuç | Durum |
| --- | --- | --- | --- |
| **AV-2R Tabanı & CI** | PR #46 exact-head Full CI PASS | HEAD `11405b9ef80ca7d08004c65b4cfb22fbc33ee64b`, CI `52084846342` SUCCESS | **PASS** |
| **18 Bilimsel Kavram Ayrımı** | 18 kavram + eşdeğersizlik korumaları | `SNOW_CONCEPT_REGISTRY` (`18/18`) | **PASS** |
| **ERA5-Land Yeniden Kullanım** | `0 B` ek transfer, 444 ay, `00:00` UTC guard | `444` ay, `sd`/`sde`/`rsn`/`sf`/`smlt` doğrulandı (`0 B`) | **PASS** |
| **Gerçek Uydu Pilotu & Bütçe** | `<= 250 MiB`, Smoke `<= 20 MiB`, RSS `<= 2 GiB`, Disk `<= 2 GiB` | `36` sahne (`12` S2 + `12` Terra + `12` Aqua) + `6` S1 çifti; `35,10 MiB`, Smoke `2,68 MiB`, RSS `787,26 MiB`, Disk `30,64 MiB` | **PASS** |
| **Sentinel-1 Dürüst Fizibilite** | SNAP yoksa `WET_SNOW_PROCESSING_NOT_READY` | `6/6` pilot `WET_SNOW_PROCESSING_NOT_READY`, `0` sahte harita | **PASS** |
| **PostGIS Migration `av_0004`** | `12` tablo (`44` toplam), `0 BYTEA`, `afet360_app` SELECT-only | İzole PostGIS upgrade/downgrade/upgrade + idempotent import + SELECT-only **PASS** | **PASS** |
| **Salt Okunur API & OpenAPI** | `39` mevcut + `19` `/snow/*` = `58` GET | `58/58` GET doğrulandı; izole DB `CONNECTED_EMPTY` & `CONNECTED_POPULATED` **PASS** | **PASS** |
| **Testler, Lint, Tip** | Pytest, Ruff, Mypy | `41/41` avalanche pytest PASS, `0` ruff, `0` mypy | **PASS** |
| **Frontend & Graphify** | `apps/web/` = `0`, Graphify `NOT_RUN` | `apps/web/` = `0`, Graphify `NOT_RUN` | **PASS** |
| **Değişmez Statüler** | `MODEL_NOT_TRAINED`, `official_avalanche_warning=false`, `AV-4` başlatılmadı | Tümü korundu | **PASS** |
