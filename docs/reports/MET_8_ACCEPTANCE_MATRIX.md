# AFET360 — MET-7R + MET-8 Kabul Matrisi

**Tarih:** 2026-12-16 | **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` *(Kullanıcı açık kabulü olmadan `ACCEPTED` / `CLOSED` ilan edilmez)*

| Alan | Kapsam | Durum | Kanıt / Sınırlama |
|---|---|---|---|
| **MET-7R Scientific QA** | Sis sürekliliği, SNWD bütünlük/yanlılık, PW QC, VIS cap, blizzard | `PASS` | PR #27 HEAD `e1196c8`, exact-head CI `49861311284` SUCCESS |
| **ERA5 & CAMS Checkpoint** | Salt okunur durum kontrolü | `QUEUED / AUTH_REQUIRED` | CDS `5c1d87e1` `accepted`, CAMS `AUTH_REQUIRED` |
| **MET-8 NWP Kaynak & TLS** | NOAA GFS/GEFS, ECMWF IFS/ENS/AIFS, Open-Meteo, WF-4A | `PASS` | TLS `verify=True` 4/4 ana uç nokta `HTTP 200`, 20 Ekim 2026 0,1° IFS doğrulandı |
| **MET-8 Deterministik & Ensemble Smoke** | GFS `0,25°` (16 msg) + GEFS `0,50°` (`8/31` üye) | `PASS_SMOKE_PILOT` | `14,62 MB` (`13,95 MiB` / `50 MiB`), GDAL `3.12.2` decode, `strict_as_of = 0/24` |
| **MET-8 İstatistik & Aşım** | Min/max/mean/median/std/P10..P90 + ham eşik aşımı | `PASS_EXPLORATORY` | `EXPLORATORY_SMALL_SUBSET`, `NOT_CALIBRATED`, `is_calibrated_probability=false` |
| **Migration & API** | `met_0008_nwp_ensemble` (10 tablo) + 16 GET API | `PASS` | No BYTEA, `afet360_app` SELECT-only, toplam `123` MET API |
| **Frontend & Graphify** | `apps/web/` `0` değişiklik, tek-graf | `PASS / NOT_RUN` | Frontend `0` dosya; Graphify `NOT_RUN` |
