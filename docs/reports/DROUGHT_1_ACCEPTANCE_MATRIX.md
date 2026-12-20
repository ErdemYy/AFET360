# AFET360 DROUGHT-1 — Kabul ve Doğrulama Matrisi

**Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`).

| # | Kriter | Hedef / Kapı | Gerçek Ölçüm | Durum |
|---|---|---|---|---|
| 1 | DROUGHT-0R PR #31 | Contract QA + 9-boyutlu lisans yönetişimi + exact-head CI | `59746ddbaa4e95dfbedd1ad7442f38f706e7d64d`, CI `50049168723` **SUCCESS** | PASS |
| 2 | DROUGHT-1 Worktree İzolasyonu | `AFET360-Drought-DR1` / `antigravity/drought-dr1-national-data-infrastructure` | Oluşturuldu; PR #7/#13/#14–18/#25/#29/#30 korundu | PASS |
| 3 | MET-3 PRCP Smoke Resume | `8ce6edb5`, MET-3 ayrı defteri, 3/3 QA | `26.938 B`, SHA-256 `c3906d17...`, **3/3 `VERIFIED_COMPLETE`**, `0/105` ulusal | PASS |
| 4 | Transfer & Donanım Bütçesi | DROUGHT-1 `<= 500 MiB`, smoke `<= 50 MiB`, CPU `<=2` thr, RSS `<=2 GiB` | `21.833.212 B` (`20,82 MiB`), OS Peak RSS `401,79 MiB`, Traced `168,92 MiB` | PASS |
| 5 | Ulusal Coğrafya & Havzalar | 81 il + 25 resmî katalog (0 sahte poligon) + HydroBASINS QA | 81 il (`780.043,46 km²`), 115 HydroBASINS EU L6 (`%99,9968`, 45 sınır aşan, 16 kapalı) | PASS |
| 6 | CORINE 2018 Fizibilite | Kategorik sınıf sicili, 0 sentetik tarım maskesi | 16 öncelikli sınıf kayıtlı; tam Avrupa paketi bütçe gereği `FEASIBILITY_ONLY_NOT_ACQUIRED` | PASS (PARTIAL) |
| 7 | ERA5-Land Aylık Gerçek Edinim | 1989–2025 (444 ay) Grup A + birim/fizik QA | **444/444 ay** (`tp`, `t2m`) `VERIFIED_COMPLETE` (`20,82 MiB`); Grup B/C/D `NOT_ACQUIRED` | PASS (PARTIAL) |
| 8 | Native Grid & Crosswalk | `0,10°` hücreler + il/havza alan korunumu | `8.613` hücre (`8.258` kara); 81 il `10.998` & 115 havza `11.391` bağ (`%100,0`) | PASS |
| 9 | Pencere Bazlı SPI/SPEI Readiness | 1/3/6/9/12/24 ay, `baseline_frozen=false` | SPI-1..24 `30/30 CANDIDATE_QC_ELIGIBLE` (1989–90 warm-up ile); SPEI `INSUFFICIENT`; `frozen=false` | PASS |
| 10 | GHCN–ERA5-Land Kıyası | 59 istasyon aylık denetim + 6 istasyon strict-tam kıyas | `0/59` WMO PRCP korundu; 6 istasyon `r = 0,588..0,924` | PASS |
| 11 | Additive Migration `dr_0002_national_data` | `down_revision=dr_0001_foundation`, PostGIS GIST, 0 BYTEA, SELECT-only | 11 yeni tablo + `dr_0001` SQL sertleştirmesi + `quality_recovery.py` | PASS |
| 12 | Salt Okunur API (33 Endpoint) | 13 eski + 20 yeni, `CONNECTED_EMPTY`, `503`, bbox, pagination | 33/33 OpenAPI doğrulandı | PASS |
| 13 | Frontend Freeze & Güvenlik | `apps/web/` = 0, security config dokunulmadı, Graphify `NOT_RUN` | `apps/web/` = **0**; güvenlik kapıları korundu | PASS |
