# AFET360 — MET-1 Kabul Matrisi

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı kabulü olmadan `ACCEPTED`/`CLOSED` ilan edilmez.)

| # | Kabul Kriteri | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | MET-0R bilimsel sözleşme sertleştirmesi & PR #19 exact-head CI | PASS | `f93b6779c573bdbd5c08f27c104a7636a753a5a4`, CI `49789727201` SUCCESS |
| 2 | Stacked branch & worktree izolasyonu | PASS | `antigravity/meteorology-met1-national-infrastructure` · `AFET360-Meteorology-MET1` |
| 3 | 81 il geoBoundaries salt okunur yeniden kullanım (`SHA-256` teyidi) | PASS | `7f2bd35a...f938`, `81` il, `780.043,46 km²`, `0 B` yeniden indirme |
| 4 | Native ERA5 `0,25°` + Provisional `10 km` `EPSG:3035` + Crosswalk | PASS | `1.467` ERA5, `8.285` 10 km, `2.403` + `18.094` crosswalk, UTM 35N zorlanmadı |
| 5 | NOAA GHCN-Daily & ISD metadata doğrulaması (`TU Turkey`) | PASS | `59` GHCN (`54` il), `150` ISD (`71` il), `78/81` il, `69` alias (auto-merge=0) |
| 6 | Kontrollü gerçek GHCN (`14` ist.) + ISD (`7` ist., `14` yıl) + ERA5 (`7` ist.) | PASS | `663.756` normalize gözlem, `60,289 MiB <= 150 MiB`, Peak RSS `927,43 MiB` |
| 7 | `1991–2020` klimatoloji hazırlık analizi (baseline dondurulmadan) | PASS | `0/42` GHCN serisi WMO `>=24/30` tam yıl şartını sağladı (`baseline_frozen=false`) |
| 8 | Additive Alembic migration `met_0001_foundation` (12 tablo, `afet360_app` SELECT) | PASS | `infrastructure/alembic/versions/met_0001_foundation.{py,sql}`, `quality_recovery.py` |
| 9 | 9 MET-0 + 15 yeni canlı DB MET-1 salt okunur API & `CONNECTED_EMPTY`/`503` | PASS | `apps/api/afet360_api/meteorology/routes.py` |
| 10 | Frontend freeze (`apps/web/` = 0 değişiklik) & MET-2 planı | PASS | `git diff -- apps/web/` boş; `METEOROLOGY_MET2_ACQUISITION_PLAN.md` |
| 11 | Zorunlu dokümantasyon, testler ve MET-1 Draft PR exact-head CI | PENDING_FINAL_CI | Draft PR sonrası exact-head CI doğrulanacaktır |
