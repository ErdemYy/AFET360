# AFET360 ajanlar arasÄ± devir teslim



25 KasÄ±m 2026 Â· Son ajan Google Antigravity (Codex â†’ Antigravity devri tamamlandÄ±)



Phase 3 genel durumu IN_PROGRESS. Phase 3A CLOSED (`aa89da497a88a20247d72dd03c6274320fe35a2c`). KullanÄ±cÄ± 25 KasÄ±m 2026'da Phase 3B ve Phase 3B-R gÃ¶rsel teslimini aÃ§Ä±kÃ§a onayladÄ±; Phase 3B nihai kabulÃ¼ PR #3 merge commit ve baÅŸarÄ±lÄ± Main CI koÅŸuluyla ACCEPTED/CLOSED olarak kapanÄ±r. Uygulama kÃ¶kÃ¼nde MapLibre Ã§alÄ±ÅŸma alanÄ±, `/system` altÄ±nda sistem saÄŸlÄ±k ekranÄ± Ã§alÄ±ÅŸÄ±r. Review dalÄ± `codex/phase-3b-professional-map`. Phase 3C ve Phase 4 NOT_STARTED. [Phase 3B nihai kabulÃ¼](reports/PHASE_3B_FINAL_ACCEPTANCE.md) Â· [Phase 3B teslimi](reports/PHASE_3B_REPORT.md) Â· [Phase 3A kabulÃ¼](reports/PHASE_3A_ACCEPTANCE.md)



Phase 3B gerÃ§ek pilot kayÄ±tlarÄ±nÄ± Next.js salt okunur araÅŸtÄ±rma rotasÄ± Ã¼zerinden gÃ¶steriyor. Otomatik veri toplama kapalÄ±. Koyu ve aÃ§Ä±k vektÃ¶r altlÄ±k ve nÃ¶tr kesinti gÃ¶rÃ¼nÃ¼mÃ¼ doÄŸrulama kapsamÄ±na alÄ±ndÄ±. Tarihsel meteoroloji, manifest ve konum olarak, canlÄ± tahminler saatlik seri olarak sunulur. [Frontend mimarisi](FRONTEND_ARCHITECTURE.md) Â· [GÃ¶rsel QA](reports/PHASE_3B_VISUAL_QA.md)



Phase 3B-R, PR #3 Ã¼zerinde tablet navigasyon Ã§akÄ±ÅŸmasÄ±nÄ± dÃ¼zeltti. GerÃ§ek VIIRS kayÄ±t seÃ§icisi, UTC meteoroloji grafiÄŸi, Ã¶rnekleme analizi, filtrelenebilir saÄŸlayÄ±cÄ± sicili ve kaynak bazlÄ± zaman gÃ¶rÃ¼nÃ¼mÃ¼ eklendi. Open-Meteo readiness, kayÄ±tlÄ± adaptÃ¶r sÃ¼rÃ¼mÃ¼nÃ¼ yansÄ±tÄ±r. GÃ¶rsel kabul durumu REVIEW_REQUIRED. [Revizyon kanÄ±tÄ±](reports/PHASE_3B_R_REPORT.md)



MuÄŸla araÅŸtÄ±rma AOI v1 ve EPSG:32635 Ã¼zerinde 229 primary/813 sensitivity hÃ¼cre Ã¼retildi. KontrollÃ¼ komut ve salt okunur API kaynak revizyonu, provenance, ODbL ve UNKNOWN coverage bilgisini korur. 138 tarihsel FIRMS tespiti, 3 tahmin Ã§alÄ±ÅŸtÄ±rmasÄ±, 2 weather arÅŸiv edinimi ve 1 tarihsel USGS episantrÄ± iki Ã§Ã¶zÃ¼nÃ¼rlÃ¼kte iliÅŸkilendirildi. Migration `0009_geospatial_foundation`. Ãœretim yerel kabul edilmiÅŸ GeoJSON ile Ã§evrimdÄ±ÅŸÄ±dÄ±r. [Phase 3A raporu](reports/PHASE_3A_REPORT.md) Â· [Harita handoff](PHASE_3_READINESS.md)



AFAD TLS HTTP 200 metadata probu. KalÄ±cÄ± saklama ve yeniden daÄŸÄ±tÄ±m yetkisi aÃ§Ä±k, gerÃ§ek AFAD kaydÄ± yok. USGS izinli pilot bir olay/bir revizyon. NOAA-20 Standard 138 tarihsel termal gÃ¶zlem. Open-Meteo tarihsel tahmin ve ERA5 ayrÄ± ayrÄ± 48 deÄŸer. ÃœÃ§ manifest, 10 SourceRevision ve 10 ProvenanceRecord. Ã–nceki 1.314 canlÄ± meteorolojik deÄŸer ve Ã¼Ã§ boÅŸ FIRMS makbuzu korundu. Kapsama UNKNOWN, as-of false ve negatif etiket sÄ±fÄ±r.



Migration `0008_historical_acquisition`, aynÄ± DB volume ve sÄ±fÄ±r drift. API/web/worker/scheduler Ã§alÄ±ÅŸÄ±r, otomatik toplama kapalÄ±. 172 benzersiz backend testi, 5 Vitest, 1 Playwright, production build ve iki izole geri yÃ¼kleme kapsamÄ± geÃ§ti. Yerel Full 18 PASS, 1 araÃ§ edinimi BLOCKED. Pinned actionlint ayrÄ± PASS. Grafik yerel artÄ±mlÄ± yenilendi. [Phase 2F](reports/PHASE_2F_REPORT.md) Â· [Kabul matrisi](reports/PHASE_2_FINAL_ACCEPTANCE.md)



KullanÄ±cÄ± OSM TR-48 relation 223136 sÃ¼rÃ¼m 78 ve ODbL 1.0 akademik pilot referansÄ±nÄ± onayladÄ±. GeoJSON hash'i sabitlendi. Tile lisansÄ± Phase 3B Ã¶n koÅŸuludur. [MuÄŸla kabulÃ¼](MUGLA_PILOT_BOUNDARY.md) 30 KasÄ±m Open-Meteo grid deÄŸiÅŸikliÄŸi, swath/bulut maskesi, varsayÄ±lan kapalÄ± collection ve Phase 4 bilimsel hazÄ±rlÄ±k ayÄ±rÄ±mlarÄ± korunur. [AraÅŸtÄ±rma kapÄ±larÄ±](SCIENTIFIC_DATA_READINESS.md)



KalÄ±cÄ± rol paylaÅŸÄ±mÄ± AGENTS.md'dedir. Antigravity backend, veri ve altyapÄ±dan sorumludur. Codex frontend, gÃ¶rselleÅŸtirme, mimari deÄŸerlendirme ve baÄŸÄ±msÄ±z kod denetiminden sorumludur. Ortak Graphify becerisi ve gizli/graf dÄ±ÅŸÄ± dosya politikasÄ± korunur.



## CODEX_TO_ANTIGRAVITY_PHASE_3B_HANDOFF



- **Devir nedeni ve tarih:** 25 KasÄ±m 2026 tarihinde Codex kullanÄ±m limiti nedeniyle aktif proje geliÅŸtirme sorumluluÄŸu geÃ§ici olarak Google Antigravity'ye devredildi. KullanÄ±cÄ± Codex limitinin yenilendiÄŸini bildirdiÄŸinde devir teslim yeniden yapÄ±lacaktÄ±r.

- **GeÃ§ici geliÅŸtirme politikasÄ± ve gÃ¶rev paylaÅŸÄ±mÄ±:**

  - **Antigravity:** Backend (FastAPI), Python, veri edinimi, PostgreSQL/PostGIS, DEM ve raster iÅŸlemleri, bilimsel veri iÅŸleme, test ve gÃ¼venlik, GitHub ve dokÃ¼mantasyon.

  - **Codex:** Profesyonel frontend, UI/UX tasarÄ±mÄ±, harita gÃ¶rselleÅŸtirme, karmaÅŸÄ±k kullanÄ±cÄ± etkileÅŸimleri ve gerektiÄŸinde baÄŸÄ±msÄ±z kod denetimi.

  - Antigravity kendi baÅŸÄ±na geniÅŸ frontend redesign yapmaz ve onaylanmÄ±ÅŸ Phase 3B/3B-R gÃ¶rsel tasarÄ±mÄ±nÄ± deÄŸiÅŸtirmez. Ä°ki ajan aynÄ± Ã§alÄ±ÅŸma aÄŸacÄ±nda eÅŸzamanlÄ± deÄŸiÅŸiklik yapmaz.

- **BaÄŸÄ±msÄ±z doÄŸrulanan baÅŸlangÄ±Ã§ durumu:**

  - `main` / `origin/main`: `aa89da497a88a20247d72dd03c6274320fe35a2c`; review branch `codex/phase-3b-professional-map` / PR #3 head: `feaa5f741d591f708487a8c9a0d27ab699f3a9d6`; son baÅŸarÄ±lÄ± Codex Review CI: `45628687714`; GitHub depo gÃ¶rÃ¼nÃ¼rlÃ¼ÄŸÃ¼ `PRIVATE`.

  - Bilimsel veri bÃ¼tÃ¼nlÃ¼ÄŸÃ¼ doÄŸrulandÄ±: MuÄŸla AOI v1 (`EPSG:32635`), 229 primary 10 km / 813 sensitivity 5 km hÃ¼cre, 288 aktif mekÃ¢nsal iliÅŸki, 1.314 canlÄ± meteoroloji deÄŸeri, 96 tarihsel meteoroloji deÄŸeri, 138 tarihsel VIIRS tespiti, 3 FIRMS `EMPTY_VALID` makbuzu, 1 USGS olay / 1 revizyon, `ObservationCoverage=UNKNOWN`, `as_of_eligible=false`, 0 negatif etiket, 0 araÅŸtÄ±rma tahmini, 19/19 saÄŸlayÄ±cÄ±da otomatik toplama kapalÄ±, migration head `0009_geospatial_foundation`.

  - Korunan yerel varlÄ±klar: 2 referans PNG (`AFET360_Map_Dark.png.png`, `AFET360_Map_Light.png.png`), 22 ilk Phase 3B ekran gÃ¶rÃ¼ntÃ¼sÃ¼, 21 Phase 3B-R ekran gÃ¶rÃ¼ntÃ¼sÃ¼, ortak `graphify-out/` grafÄ± (devir baÅŸÄ±nda 191/191 hash doÄŸrulandÄ±), yerel `.venv` ve PostgreSQL volume.

- **Sonraki faz hazÄ±rlÄ±ÄŸÄ±:** Phase 3C (DEM, raster ve topografik grid Ã¶zetleri) iÃ§in hazÄ±rlÄ±k deÄŸerlendirmesi [PHASE_3_READINESS.md](PHASE_3_READINESS.md#phase-3c-baÅŸlangÄ±Ã§-hazÄ±rlÄ±ÄŸÄ±-dem-raster-ve-topografya) iÃ§inde kaydedildi. Phase 3C ve Phase 4 kod geliÅŸtirmesi kullanÄ±cÄ± aÃ§Ä±k baÅŸlangÄ±Ã§ onayÄ± olmadan baÅŸlatÄ±lmaz.



## PHASE_3C_BACKEND_HANDOFF



- **Tarih ve ajan:** 25 KasÄ±m 2026 Â· Google Antigravity Â· Review dalÄ± `antigravity/phase-3c-terrain-backend`.

- **Tamamlanan kapsam (Phase 3C.1â€“3C.4 Backend):**

  - BaÄŸÄ±mlÄ±lÄ±klar: `rasterio==1.5.2` (GDAL `3.12.2`), `pyproj==3.8.0` (PROJ `9.8.1`), `affine==3.0.1` (`uv.lock` kilitli).

  - Migration head: `0010_terrain_raster_foundation` (`science.raster_datasets`, `science.raster_assets`, `science.grid_terrain_summaries`; deÄŸiÅŸmez tetikleyiciler, `afet360_app` yalnÄ±z `SELECT`). Ã–n yedek alÄ±ndÄ±, mevcut DB kimliÄŸi korundu, sÄ±fÄ±r ÅŸema drift.

  - GerÃ§ek MuÄŸla Copernicus DEM GLO-30 Public (AWS Open Data anonim HTTPS): 6 pafta (`175,1 MB`), `10.800Ã—7.200` mosaic, `EPSG:32635` 30 m 4 doÄŸrulanmÄ±ÅŸ COG (`elevation`, `slope`, `aspect`, `hillshade`; toplam `189,6 MB`), 229 (10 km) + 813 (5 km) = 1.042 hÃ¼cre topografik Ã¶zeti (`max_pixel_count_delta=0`), Ã§evrimdÄ±ÅŸÄ± bit-birebir yeniden Ã¼retim ve `idempotent_replay=true` doÄŸrulandÄ±.

  - Salt okunur Terrain API: `/api/v1/terrain/{status,datasets,assets,grids/{id}/summaries,grids/{id}/cells/{cid},sample}` aktif; otomatik dÄ±ÅŸ veri toplama kapalÄ± (`DISABLED`).

  - Frontend freeze: `apps/web/` altÄ±ndaki `38/38` dosya SHA-256 doÄŸrulamasÄ±yla deÄŸiÅŸmeden korundu.

- **Sonraki aÅŸama:** Phase 3C Frontend â€” aÅŸaÄŸÄ±da kaydedilmiÅŸtir.



## PHASE_3C_FRONTEND_HANDOFF



- **Tarih ve ajan:** 25 KasÄ±m 2026 Â· Google Antigravity (Codex kullanÄ±m limiti nedeniyle kullanÄ±cÄ±nÄ±n aÃ§Ä±k yetkisiyle yalnÄ±zca Phase 3C topografya entegrasyonu iÃ§in).

- **Review dalÄ±:** `antigravity/phase-3c-terrain-frontend` (baÅŸlangÄ±Ã§ `main` checkpoint: `b78ad1e7ce9139c68611b7054f07d4d8ae554795`, Phase 3C Backend PR #4).

- **Durum:** **ACCEPTED / CLOSED** (PR #5 merge commit ve baÅŸarÄ±lÄ± `main` CI koÅŸuluyla). KullanÄ±cÄ± 25 KasÄ±m 2026 tarihinde Phase 3C Frontend teslimini ve gÃ¶rsel tasarÄ±mÄ± aÃ§Ä±kÃ§a onaylamÄ±ÅŸtÄ±r. Phase 3C genel ve Phase 3 genel: `ACCEPTED / CLOSED`. Phase 4 ve Phase 4A: `NOT_STARTED`.

- **Tamamlanan kapsam:**

  - GÃ¶rselleÅŸtirme karo/profil/kontur servisi (`apps/api/afet360_api/terrain/display.py`, `routes.py`): `/api/v1/terrain/display/manifest`, `/api/v1/terrain/tiles/{dem-terrarium,elevation,slope,aspect,hillshade}/{z}/{x}/{y}.png` (disk Ã¶nbellekli `.local/terrain/tiles/`), `/api/v1/terrain/profile`, `/api/v1/terrain/contours`.

  - Next.js same-origin allowlist proxy (`apps/web/app/api/research/[...path]/route.ts`) ve MapLibre 3B arazi (`raster-dem` Terrarium), 2B/3B eÄŸim geÃ§iÅŸi, dikey abartÄ± (`1Ã—..3Ã—`), 5 topografya katmanÄ±, saÄŸ-alt hizalÄ± topografya lejandÄ±, Grid Inspector **Topografya / Terrain** sekmesi, nokta Ã¶rnekleme, etkileÅŸimli SVG arazi profili ve Copernicus DEM GLO-30 atÄ±fÄ± (`apps/web/app/workspace/{terrain.tsx,map-view.tsx,workspace.tsx,inspector.tsx,filters.tsx,strings.ts,workspace.css}`).

  - Mevcut Phase 3B / 3B-R tasarÄ±mÄ±, 4 bilimsel COG SHA-256 Ã¶zeti, 6 ham DEM paftasÄ±, 2 referans PNG ve 43 Phase 3B ekran gÃ¶rÃ¼ntÃ¼sÃ¼ deÄŸiÅŸtirilmeden korundu.

  - DoÄŸrulama: `scripts.quality Full` **19/19 PASS** (198 Pytest, 12 Vitest, 3 Playwright, 0 ESLint uyarÄ±sÄ±), canlÄ± MuÄŸla tarayÄ±cÄ± QA **20/20 ekran gÃ¶rÃ¼ntÃ¼sÃ¼** (`.local/phase-3c-frontend/screenshots/`), `0` console/page/HTTP hatasÄ±, `140/140` karo `200 OK`, `14/14` responsive kombinasyonu `0` taÅŸma, Review CI (`45670240890`) `PASS`.



## PHASE_3_CLOSURE_AND_ANTIGRAVITY_CONTINUATION



- **Aktif geliÅŸtirme ajanÄ± (Plan deÄŸiÅŸikliÄŸi â€” 25 KasÄ±m 2026):** KullanÄ±cÄ± ÅŸimdilik Codex'e geÃ§ilmemesine karar vermiÅŸtir. **Google Antigravity** aktif geliÅŸtirme ajanÄ± olarak kalacaktÄ±r ve Phase 4 bilimsel geliÅŸtirme alanlarÄ±nÄ± (tarihsel veri edinimi, veri kalitesi, meteorolojik veri hazÄ±rlÄ±ÄŸÄ±, uydu gÃ¶zlem kapsamÄ± araÅŸtÄ±rmasÄ±, bilimsel etiketleme, feature engineering, Fire Weather Index, referans modeller, makine Ã¶ÄŸrenmesi, kalibrasyon, belirsizlik analizi, mekÃ¢nsal-zamansal doÄŸrulama) yÃ¼rÃ¼tecektir.

- **Ortak ajan protokolÃ¼nÃ¼n korunumu:** Mevcut ortak Graphify grafÄ± ve ajan devir teslim kurallarÄ± korunur; kullanÄ±cÄ± ileride talep ederse Codex baÄŸÄ±msÄ±z kod denetimi veya frontend geliÅŸtirmesi iÃ§in yeniden devreye alÄ±nabilir.

- **Sonraki aÅŸama:** Phase 4 ve Phase 4A **`NOT_STARTED`** (kullanÄ±cÄ± aÃ§Ä±k baÅŸlangÄ±Ã§ onayÄ± beklenir). [Phase 3 nihai kabulÃ¼](reports/PHASE_3_FINAL_ACCEPTANCE.md) Â· [Phase 3C nihai kabulÃ¼](reports/PHASE_3C_FINAL_ACCEPTANCE.md) Â· [Phase 4A hazÄ±rlÄ±ÄŸÄ±](PHASE_4A_READINESS.md)





## MET_0_METEOROLOGY_FOUNDATION_HANDOFF (2026-12-16)



- **Tarih ve ajan:** 16 AralÄ±k 2026 Â· Google Antigravity Â· Ä°zole branch `antigravity/meteorology-met0-foundation` (`main` `01c7b99b` tabanlÄ±, baÄŸÄ±msÄ±z worktree).

- **Durum:** `MET-0`: **`REVIEW_REQUIRED_WITH_LIMITATIONS`** Â· `MODEL_NOT_TRAINED` Â· `NOT_MODEL_READY` Â· `operational_research_forecast=INACTIVE` Â· `official_warning_integration=INACTIVE`.

- **Korunan diÄŸer Ã§alÄ±ÅŸma hatlarÄ±:** PR #6/#8/#9 Wildfire (Colab/Drive dahil), PR #7 Earthquake (FROZEN), PR #10â€“#13 Flood (`77f5d853` `USER_VISUAL_ACCEPTED`), PR #14â€“#18 Landslide (`44bc0b6d`) ve Codex `LS-FE-01` mÃ¼dahale edilmeden korundu.

- **Teslimat kapsamÄ±:**

  - Backend domain (`apps/api/afet360_api/meteorology/`): `taxonomy.py` (19 tehlike, 13 kavram, 8 cross-hazard iliÅŸkisi), `contracts.py` (birim dÃ¶nÃ¼ÅŸÃ¼mleri, ERA5-Land deaccumulation, 7 zaman alanlÄ± `ForecastTemporalEnvelope`, strict as-of, `EnsembleSummaryContract`, tarihsel olay/kaynak kayÄ±t ayrÄ±mÄ±, resmÃ® uyarÄ± korumasÄ±), `source_registry.py` (18 fail-closed kaynak), `variable_registry.py` (27 deÄŸiÅŸken), `capabilities.py`, `scientific_readiness.py`, `routes.py` (9 salt okunur `/api/v1/meteorology/*` endpoint'i; mevcut `/api/v1/weather/*` korundu).

  - VeritabanÄ±: `DESIGN_ONLY_NO_MET0_MIGRATION` (12 tablo `meteorology` ÅŸemasÄ± tasarlandÄ±; `0010_terrain_raster_foundation` head korundu; kalÄ±cÄ± DB'ye yazÄ±lmadÄ±).

  - GÃ¼venlik tabanÄ±: PR #14'teki doÄŸrulanmÄ±ÅŸ `pnpm-workspace.yaml` scoped override, `pnpm-lock.yaml` ve `scripts/quality_security.py` Gitleaks verified false-positive politikasÄ± minimum diff ile uygulandÄ±.

  - SÄ±nÄ±rlÄ± metadata problarÄ±: 7 prob, toplam `12.726 B` (`12,43 KiB` <= `50 MiB` bÃ¼tÃ§e); 6/7 `ACCESS_VERIFIED`, `ecmwf_open_data_index` yerel SSL hatasÄ± nedeniyle fail-closed `TLS_OR_ACCESS_BLOCKED`.

  - DokÃ¼mantasyon: 14 `docs/meteorology/*.md` + 2 `docs/reports/MET_0_*.md` = 16 belge; `apps/web/` deÄŸiÅŸikliÄŸi `0`.

- **Sonraki adÄ±m:** KullanÄ±cÄ± MET-0 kabulÃ¼ ve `MET-1` (TÃ¼rkiye 81 il ulusal coÄŸrafya + aÃ§Ä±k NOAA GHCN-Daily/ISD istasyon + hedefli ERA5 altyapÄ±sÄ±) baÅŸlangÄ±Ã§ onayÄ±.





## MET_0R_AND_MET_1_HANDOFF (2026-12-16)



- **MET-0R (PR #19):** `f93b6779c573bdbd5c08f27c104a7636a753a5a4` Â· Exact-head CI **`49789727201` SUCCESS** (ERA5-Land timestamp-aware deaccumulation, finite birimler, `bulk_shear_10m_500hpa_proxy` vs `vertical_wind_shear_0_6km_agl`, tarihsel olay hassasiyeti, ensemble muhasebesi/kalibrasyon kÃ¶keni, strict as-of cutoff, PR #14 gÃ¼venlik baseline exact-diff denetimi = `0` ek fark).

- **MET-1 (`antigravity/meteorology-met1-national-infrastructure`, stacked on PR #19):**

  - 81 il geoBoundaries salt okunur yeniden kullanÄ±m (`SHA-256: 7f2bd35a...f938`, `780.043,46 kmÂ²`), `1.467` Native ERA5 `0,25Â°` hÃ¼cresi, `8.285` provisional `10 km` `EPSG:3035` hÃ¼cresi, `2.403` + `18.094` konservatif alan crosswalk.

  - NOAA GHCN-Daily (`TU Turkey`, `59` istasyon metadata, `54/81` il) + NOAA ISD Global Hourly (`150` istasyon metadata, `71/81` il; birleÅŸik `78/81` il; `69` aday alias, `auto_merged=0`).

  - KontrollÃ¼ gerÃ§ek pilot (`60,289 MiB <= 150 MiB`, Peak RSS `927,43 MiB`, `160,12 s`): `14` GHCN istasyonu (`319.547` gÃ¶zlem; `0/42` seri 1991â€“2020 WMO `>=24/30` tam yÄ±l ÅŸartÄ±nÄ± saÄŸladÄ±), `7` ISD istasyonu Ã— `2` yÄ±l (`344.209` gÃ¶zlem), `7` ERA5 2024 karÅŸÄ±laÅŸtÄ±rmasÄ± (Burdur `-294 m` yÃ¼kseklik farkÄ±nda `-2,115 Â°C` T2m sapmasÄ±).

  - Migration `met_0001_foundation` (12 tablo, `afet360_app` yalnÄ±z `SELECT`, `scripts/quality_recovery.py` gÃ¼ncellendi) + 15 yeni canlÄ± DB salt okunur `/api/v1/meteorology/*` endpoint'i; `apps/web/` = `0` deÄŸiÅŸiklik.

- **Sonraki adÄ±m:** KullanÄ±cÄ± MET-0R & MET-1 incelemesi ve aÃ§Ä±k onayÄ±yla **MET-2 (Historical Severe Weather Inventory)**.





## MET_1R_AND_MET_2_HANDOFF (2026-12-16)



- **MET-1R (PR #20):** `aeb3bb891c3e6e51ab2db78c8a9b836b50c9c825` Â· Exact-head CI **`49798074482` SUCCESS** (GHCN gÃ¼nlÃ¼k zamansal semantik, duplicate/Ã§atÄ±ÅŸma muhasebesi, ISD alan bazlÄ± QC [`9` kÃ¶rÃ¼ kÃ¶rÃ¼ne `VALID` deÄŸil], Ã¶rtÃ¼ÅŸmesiz yaÄŸÄ±ÅŸ birikimi, 2 MiB geometri limiti).

- **MET-2 (`antigravity/meteorology-met2-historical-inventory`, stacked on PR #20):**

  - `apps/api/afet360_api/meteorology/events.py` (11 olay kavramÄ±, 8 coÄŸrafi hassasiyet sÄ±nÄ±fÄ±, hortum `F`â‰ `EF`, dolu bilinmeyen Ã§apâ‰ `0`, duplicate `auto_merged=False`, etki para birimi/fiyat yÄ±lÄ± korumasÄ±, MGM toplu Ã¶zetler `2023: 1.475` & `2025: 1.011`, istasyon-olay eÅŸleÅŸtirme, 15 boyutlu kalite kapÄ±sÄ±).

  - Migration `met_0002_historical_inventory` (11 yeni tablo, toplam `23` meteorology tablosu, `afet360_app` yalnÄ±z `SELECT`, `scripts/quality_recovery.py` gÃ¼ncellendi) + 13 yeni canlÄ± DB salt okunur API endpoint'i (`37` toplam); `apps/web/` = `0` deÄŸiÅŸiklik.

  - Kaynak problarÄ± (`0 B` izinsiz transfer, TLS aÃ§Ä±k): ESWD/AFAD/MGM PDF/AMS fail-closed korundu; MET-3 iÃ§in `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`) doÄŸrulandÄ±.

- **Sonraki adÄ±m:** KullanÄ±cÄ± MET-1R & MET-2 incelemesi ve aÃ§Ä±k onayÄ±yla **MET-3 (Climatology & Extreme Indices)**.





## MET-2R + MET-3 Oturum Devir Ã–zeti (2026-12-16)

- **PR #21 (MET-2R):** `2b219cedb2b6f1449958df75d6e0144e8f22f951` â€” CI `49803320926` **SUCCESS**.

- **MET-3 Branch:** `antigravity/meteorology-met3-climatology-extremes` (stacked on PR #21).

  - Yeni modÃ¼ller: `climatology_acquisition.py`, `climatology_engine.py`, `met_0003_climatology_extremes.{py,sql}`, 13 yeni API (toplam 50).

  - GerÃ§ek veriler (`.local/` â€” Git/Graphify dÄ±ÅŸÄ±): 59/59 TÃ¼rkiye GHCN-Daily (`71,76 MiB`, WMO-No.1203 `9/177`, AFET360 `0/177`), CDS smoke `1/3` (`smoke_tmax_2024_07.nc`, `27.686 B`, `0,25Â°` tam uyum; 35 yÄ±llÄ±k ERA5 Ã§ekimi ECMWF koruma kuyruÄŸu nedeniyle `PARTIAL`).

  - Frontend (`apps/web/`): **0** deÄŸiÅŸiklik. Graphify: **`NOT_RUN`** (tek-graf politikasÄ±).

  - Sonraki adÄ±m: KullanÄ±cÄ± onayÄ± ile ECMWF CDS kuyruÄŸu rahatladÄ±ÄŸÄ±nda 35 yÄ±llÄ±k chunked ERA5 Ã§ekiminin tamamlanmasÄ± ve MET-4 baÅŸlatma kararÄ±.





## MET-3R + MET-4 Devir Teslimi (2026-12-16 â€” Google Antigravity)

- **PR #22 (MET-3R):** `HEAD: fd36162b8fa952763f135a6e0d0964ccd7820baf`, Exact-Head CI **`49814957344` SUCCESS** (`19/19 PASS`).

  - Bilimsel QA sertleÅŸtirmesi: Ã§ift yÃ¶nlÃ¼ `1991â€“2020` baseline sÄ±zÄ±ntÄ±/mÃ¼kerrer/sÄ±ralama/QC/kimlik korumasÄ±, `>=24/30` distinct baseline yÄ±lÄ±, Hyndman-Fan R8 (`median_unbiased`), Zhang et al. (2005) leave-one-year-out bootstrap, yÄ±llÄ±k eksik gÃ¼n (`>15/yÄ±l` veya `>3/ay` â†’ `PARTIAL`, `value=None`), deÄŸiÅŸken-duyarlÄ± `WMO_INSPIRED_RESEARCH_CRITERIA` (`9/177`: `TMAX 6`, `TMIN 3`, `PRCP 0`), geniÅŸ+dar GHCN otomatik normalize edici.

  - Resumable ERA5 runner (`scripts/meteorology_era5_acquisition.py`, dry-run varsayÄ±lan, tek eÅŸzamanlÄ± istek, `get_remote` kurtarma, streaming SHA-256, kalÄ±cÄ± transfer defteri `75.273.766 B`) ve baÄŸÄ±msÄ±z Colab notebook (`notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`, `MyDrive/AFET360_Meteorology_Outputs/`). `smoke_tmax_2024_07.nc` `VERIFIED_COMPLETE`, `smoke_tmin_2024_07` (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`) ECMWF sunucusunda `QUEUED`, `smoke_prcp_2024_07` `NOT_SUBMITTED`.

- **MET-4 (`antigravity/meteorology-met4-temperature-extremes`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.

  - `temperature_extremes.py`, `met_0004_temperature_extremes` (6 tablo, `afet360_app` SELECT-only), 11 yeni salt okunur `/api/v1/meteorology/temperature/*` API (`61` toplam), `test_met4_temperature_extremes.py` ve 7 yeni teknik rapor/plan teslim edildi.

  - `apps/web/` deÄŸiÅŸikliÄŸi = **0**. KalÄ±cÄ± yerel DB'ye yazma/migration yapÄ±lmadÄ±. Wildfire Colab/Drive, Earthquake PR #7, Flood PR #13 ve Landslide PR #14â€“#18 korundu.

  - Sonraki adÄ±m: KullanÄ±cÄ± incelemesi, ERA5 `3/3` smoke tamamlanmasÄ± (`resume` / Colab) ve kullanÄ±cÄ± aÃ§Ä±k onayÄ±yla MET-5 ÅŸiddetli yaÄŸÄ±ÅŸ ve rÃ¼zgÃ¢r fazÄ±na geÃ§iÅŸ.





## MET-4R + MET-5 Devir Teslimi (2026-12-16 â€” Google Antigravity)

- **PR #23 (MET-4R):** `HEAD: 648ad7c80bfb829fad7a320a47f83a8f184e833a`, Exact-Head CI **`49821964640` SUCCESS** (`19/19 PASS`).

- **MET-5 (`antigravity/meteorology-met5-precipitation-wind`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.

  - `precipitation_wind.py`, `met_0005_precipitation_wind` (10 tablo, `afet360_app` SELECT-only), 15 yeni salt okunur API (`76` toplam), `test_met5_precipitation_wind.py` ve 10 yeni teknik rapor/plan teslim edildi.

  - CDS `smoke_tmin_2024_07` (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`) resmÃ® read-only kontrolÃ¼nde hÃ¢lÃ¢ `QUEUED` (`1/3` smoke PASS, `0/105` ulusal ERA5).

  - `apps/web/` deÄŸiÅŸikliÄŸi = **0**. KalÄ±cÄ± yerel DB'ye yazma yapÄ±lmadÄ±. Wildfire Colab/Drive, Earthquake PR #7, Flood PR #13 ve Landslide PR #14â€“#18 korundu.

  - Sonraki adÄ±m: KullanÄ±cÄ± incelemesi, ERA5 `3/3` smoke tamamlanmasÄ± ve kullanÄ±cÄ± aÃ§Ä±k onayÄ±yla MET-6 ÅŸiddetli konvektif fÄ±rtÄ±na/hortum/dolu/yÄ±ldÄ±rÄ±m fazÄ±na geÃ§iÅŸ.



- **2026-12-16 â€” Antigravity (MET-5R + MET-6):**

  - PR #24 (`antigravity/meteorology-met5-precipitation-wind`) Ã¼zerinde MET-5R bilimsel QA sertleÅŸtirmesi tamamlandÄ± ve exact-head CI `49846416438` PASS doÄŸrulandÄ± (`e19017a33798874bae761a3913e9a224bbd37fcc`).

  - Stacked `antigravity/meteorology-met6-convective-environments` worktree'sinde MET-6 ÅŸiddetli konvektif ortam motoru (`convective_environments.py`), `met_0006_convective_environments` migration (10 tablo, `afet360_app` SELECT-only), 15 yeni salt okunur `/convection/*` endpoint (`91` toplam), `test_met6_convective_environments.py`, kontrollÃ¼ 4 vaka Open-Meteo pilotu (`59.546 B`, non-CDS) ve 12 teknik rapor/plan (MET-7 planÄ± dahil) teslim edildi.

  - Landslide Frontend PR #25 (`codex/landslide-ls-fe-01-research-workspace`, `07c6f768015fbd85e3f1678522f093a440659709`): kullanÄ±cÄ± gÃ¶rsel kabulÃ¼ `USER_VISUAL_ACCEPTED` (bilimsel/teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`) olarak kaydedildi; PR #25'e dokunulmadÄ±.

  - CDS `5c1d87e1-7f92-4246-9ead-00fc81c45d33` hÃ¢lÃ¢ `QUEUED` (`1/3` smoke, `0/105` ulusal ERA5); paralel CDS isteÄŸi gÃ¶nderilmedi.

  - `apps/web/` = **0** deÄŸiÅŸiklik. Graphify `NOT_RUN`. Wildfire Colab/Drive, Earthquake PR #7, Flood PR #13 ve Landslide PR #14â€“#18 / PR #25 korundu.

  - Sonraki adÄ±m: KullanÄ±cÄ± incelemesi, ERA5 `3/3` smoke tamamlanmasÄ± ve kullanÄ±cÄ± aÃ§Ä±k onayÄ±yla MET-7 (kar/tipi/donan yaÄŸmur/sis/toz) fazÄ±na geÃ§iÅŸ.





## MET_6R_AND_MET_7_HANDOFF (2026-12-16)

- **Tarih ve ajan:** 16 AralÄ±k 2026 Â· Google Antigravity.

- **PR #26 (MET-6R):** `antigravity/meteorology-met6-convective-environments`, final HEAD `0cb3ddffe4479675b10f63d580147403a16a0de6`, exact-head CI `49853709870` **SUCCESS**.

- **MET-7 Stacked Branch:** `antigravity/meteorology-met7-winter-atmospheric-hazards` (worktree `AFET360-Meteorology-MET7`, base = PR #26 `0cb3ddffe4479675b10f63d580147403a16a0de6`).

- **Teslimatlar:** `winter_hazards.py`, `atmospheric_dust.py`, `met_0007_winter_atmosphere` migration (10 tablo, `afet360_app` SELECT-only), 16 yeni salt okunur MET-7 API (toplam 107 MET endpoint), `test_met7_winter_atmospheric_hazards.py`, 14 yeni rapor/sÃ¶zleÅŸme + MET-8 NWP araÅŸtÄ±rma planÄ±.

- **GerÃ§ek Kaynak & BÃ¼tÃ§e:** `0 B` ek dÄ±ÅŸ transfer (59 GHCN + 14 ISD + KÃ¼tahya MET-6 yeniden kullanÄ±mÄ±), `23,22 s` CPU, `7,90 MiB` traced peak memory. CAMS ADS: `AUTH_REQUIRED` / `METADATA_ONLY`. ERA5 CDS Tmin smoke `5c1d87e1-7f92-4246-9ead-00fc81c45d33`: `accepted` (`QUEUED`).

- **Korunan SÄ±nÄ±rlar:** `apps/web/` `0` deÄŸiÅŸiklik, Landslide PR #25 (`e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, CI `49843771905` SUCCESS, `USER_VISUAL_ACCEPTED`) korundu, Wildfire Colab/Drive mÃ¼dahale edilmedi, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count = 0`, `official_warning = false`.

- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`. Sonraki onay bekleyen faz: MET-8 (NWP & Ensemble).





## MET_7R_AND_MET_8_HANDOFF (2026-12-16)

- **Tarih ve ajan:** 16 AralÄ±k 2026 Â· Google Antigravity.

- **PR #27 (MET-7R):** `antigravity/meteorology-met7-winter-atmospheric-hazards`, final HEAD `e1196c8250672ffa7d21f4ce57faa5a18c8e78c2`, exact-head CI `49861311284` **SUCCESS**.

- **MET-8 Stacked Branch:** `antigravity/meteorology-met8-nwp-ensemble` (worktree `AFET360-Meteorology-MET8`, base = PR #27 `e1196c8250672ffa7d21f4ce57faa5a18c8e78c2`).

- **Teslimatlar:** `nwp_ensemble.py`, `nwp_acquisition.py`, `met_0008_nwp_ensemble` migration (10 tablo, `afet360_app` SELECT-only), 16 yeni salt okunur MET-8 API (toplam 123 MET endpoint), `test_met8_nwp_ensemble.py`, 14 yeni rapor/sÃ¶zleÅŸme + MET-9 doÄŸrulama planÄ±.

- **GerÃ§ek Smoke Pilot & BÃ¼tÃ§e:** `14.622.885 B` (`13,95 MiB / 50 MiB`, `%27,9` â€” GFS `12,09 MiB` + GEFS `1,86 MiB`, MET-3 defterinden ayrÄ±), `47,44 s` CPU, `OS Peak RSS = 161,13 MiB`, `traced peak = 17,86 MiB`. GFS `16/16` (`1.925` hÃ¼cre) & GEFS `8/31` (`494` hÃ¼cre) GDAL `3.12.2` ile decode edildi. ECMWF `data.ecmwf.int` ve AWS S3 mirror `verify=True` `HTTP 200`. `strict_as_of_eligible = 0/24`.

- **Korunan SÄ±nÄ±rlar:** `apps/web/` `0` deÄŸiÅŸiklik, Landslide PR #25 (`USER_VISUAL_ACCEPTED`) korundu, Wildfire Colab/Drive mÃ¼dahale edilmedi, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `forecast_active = false`, `official_warning = false`, `negative_label_count = 0`.

- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`. Sonraki onay bekleyen faz: MET-9 (Forecast Verification & Calibration).





## Oturum Devri â€” Antigravity (MET-8R + MET-9, 16 AralÄ±k 2026)



- **Tamamlananlar:**

  - **PR #28 (MET-8R):** NWP/ensemble bilimsel bÃ¼tÃ¼nlÃ¼k QA'sÄ± (`nwp_ensemble.py`, `nwp_acquisition.py`, `MET_8R_NWP_SCIENTIFIC_QA_REPORT.md`), HEAD `879a1fe6ca2ef732c3495e16ad14336d3d99b521`, exact-head CI `49869049643` **SUCCESS**.

  - **MET-9 (`antigravity/meteorology-met9-verification-calibration`):** `verification_engine.py`, `met_0009_verification` Alembic migration (13 tablo), `routes.py` +17 salt okunur endpoint (toplam 140), `test_met9_verification_calibration.py`, kontrollÃ¼ 2023â€“2024 gerÃ§ek GFS (`16` gÃ¼n, `n=227` T2m, `n=228` rÃ¼zgÃ¢r) + tam `31/31` Ã¼yeli GEFS (`8` gÃ¼n, `n=20`, CRPS `1,614 Â°C`, Spread/Skill `0,207`) pilotu (`222.195.380 B` / `211,90 MiB`), 16 yeni MET-9/devir belgesi ve 7 gÃ¼ncellenmiÅŸ proje belgesi.

- **Korunan SÄ±nÄ±rlar:** `apps/web/` 0 deÄŸiÅŸiklik; `main` ve diÄŸer afet branch'leri dokunulmadÄ±; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`; Graphify `NOT_RUN`.

- **Sonraki AdÄ±m (KullanÄ±cÄ± OnayÄ±yla):** Codex iÃ§in MET-FE (12 sayfalÄ±k Meteoroloji frontend devri, bkz. `docs/meteorology/METEOROLOGY_FRONTEND_HANDOFF.md`) veya ERA5/Prospective Capture geniÅŸletmesi.





## Oturum Devri â€” Antigravity (MET-9R, 17 AralÄ±k 2026)



- **Tamamlananlar (PR #29 `antigravity/meteorology-met9-verification-calibration`):**

  - `verification_engine.py` (`met9r.verification_engine.v2`): Forecastâ€“Station pair UTC/Â±30 dk/yÃ¼kseklik/birim/koordinat/duplicate korumasÄ±, `PersistenceReferenceRecord` zaman sÄ±zÄ±ntÄ±sÄ± ve strict-as-of ayrÄ±mÄ±, `EnsembleCaseMetadata` 31/31 roster kimlik kanÄ±tÄ± & metadata homojenliÄŸi, kronolojik split hedef geÃ§erlilik/duplicate korumasÄ± ve kÃ¼Ã§Ã¼k cluster bootstrap uyarÄ±sÄ±.

  - Salt okunur pilot yeniden doÄŸrulamasÄ± (`0 B` yeni NWP transferi): 12Z (`111/112`) vs 00Z (`116/336`, Siirt `0/48`) gÃ¶zlem seÃ§ilim etkisi, 140 gerÃ§ek `/openapi.json` GET endpoint parity dÃ¼zeltmesi (`METEOROLOGY_FRONTEND_HANDOFF.md`, sahte alias=0, breaking change=0).

  - KontrollÃ¼ ERA5 CDS resume (orijinal MET-3 defteri): `smoke_tmin_2024_07.nc` (`5c1d87e1`, `27.559 B`, SHA-256 doÄŸrulandÄ±) â†’ smoke **`2/3`**; `smoke_prcp_2024_07` (`8ce6edb5`) tek eÅŸzamanlÄ±lÄ±kla `QUEUED`; `0/105` ulusal Ã¼retim.

  - Yeni belgeler: `MET_9R_VERIFICATION_SCIENTIFIC_QA_REPORT.md`, `MET_9R_PILOT_REVALIDATION_REPORT.md`, `MET_9R_FRONTEND_API_PARITY_REPORT.md`.

- **Korunan SÄ±nÄ±rlar:** `apps/web/` 0 deÄŸiÅŸiklik; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`; Graphify `NOT_RUN`.





## Oturum Devri â€” Antigravity (MET-9R + DROUGHT-0, 17 AralÄ±k 2026)



- **PR #29 (MET-9R):** Final HEAD `209b066399e12a8669e1b2c2537ce11a7f3f4b75`, exact-head CI `49992488408` **SUCCESS** (`19/19`).

- **DROUGHT-0 (`antigravity/drought-dr0-foundation`, worktree `AFET360-Drought-Foundation`):**

  - Yeni paket: `apps/api/afet360_api/drought/{__init__,contracts,taxonomy,source_registry,variable_registry,indicator_registry,readiness,routes}.py`.

  - Additive migration: `dr_0001_foundation` (`down_revision = met_0009_verification`, `drought` ÅŸemasÄ±, 12 tablo, lisans allowlist, BYTEA yok, `afet360_app` SELECT-only) ve `scripts/quality_recovery.py` gÃ¼ncellemesi.

  - 13 salt okunur `/api/v1/drought/*` endpoint'i (`CONNECTED_EMPTY`, `503`, bounded pagination, 5000 ms timeout) ve `tests/drought/test_dr0_foundation.py`.

  - 12 `docs/drought/*.md` + 5 `docs/reports/DROUGHT_0_*.md` teslim edildi.

- **Korunan SÄ±nÄ±rlar:** `apps/web/` = `0` deÄŸiÅŸiklik; diÄŸer tÃ¼m afet branch/worktree'leri ve Colab/Drive hattÄ± dokunulmadÄ±; DROUGHT-0 yeni dÄ±ÅŸ transfer = `0 B` (`<= 25 MiB`); ERA5 smoke = `2/3` (`smoke_tmin` `27.559 B` doÄŸrulandÄ±, `smoke_prcp` kuyrukta, `0/105` ulusal Ã¼retim); `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_drought_declaration=false`; Graphify `NOT_RUN`.

- **Sonraki AdÄ±m (KullanÄ±cÄ± OnayÄ±yla):** DROUGHT-0 incelemesi ve `DROUGHT-1` (25 TÃ¼rkiye havza geometrisi + CORINE 211/212 + ERA5-Land aylÄ±k klimatoloji, Ã¶nerilen `<= 500 MiB` bÃ¼tÃ§e) baÅŸlangÄ±Ã§ onayÄ±.





## Oturum Devri â€” Antigravity (DROUGHT-0R + DROUGHT-1, 17 AralÄ±k 2026)



- **PR #31 (DROUGHT-0R):** Final HEAD `59746ddbaa4e95dfbedd1ad7442f38f706e7d64d`, CI `50049168723` **SUCCESS**.

- **MET-3 ERA5 GÃ¼nlÃ¼k Smoke:** `smoke_prcp_2024_07.nc` (`8ce6edb5`, `26.938 B`) **3/3 `VERIFIED_COMPLETE`** (MET-3 defteri `75.328.263 B / 1,25 GiB`, `0/105` ulusal Ã¼retim).

- **DROUGHT-1 (`antigravity/drought-dr1-national-data-infrastructure`, worktree `AFET360-Drought-DR1`):**

  - Yeni modÃ¼ller: `acquisition.py`, `national_data.py`, `scripts/drought_dr1_acquisition.py`, `dr_0002_national_data.{py,sql}`, +20 API (**33** toplam `/api/v1/drought/*`), `test_dr1_national_data.py`, 11 DROUGHT-1 raporu + `DROUGHT_2_METEOROLOGICAL_DROUGHT_PLAN.md`.

  - GerÃ§ek edinim (`21.833.212 B` / `20,82 MiB` <= `500 MiB`; OS Peak RSS `401,79 MiB`; Traced `168,92 MiB`): ERA5-Land aylÄ±k Grup A (`tp`, `t2m`) `444/444` ay (`1989â€“2025`), `8.613` native `0,10Â°` hÃ¼cresi (`8.258` kara), 81 il + 115 HydroBASINS EU L6 crosswalk (`%100,0`), SPI-1..24 `30/30 CANDIDATE_QC_ELIGIBLE` (`baseline_frozen=false`), 6 GHCN istasyonâ€“grid kÄ±yasÄ± (`r = 0,588..0,924`).

- **Korunan SÄ±nÄ±rlar:** `apps/web/` = 0; Meteorology PR #30 (`USER_VISUAL_ACCEPTED`) ve tÃ¼m diÄŸer PR/worktree'ler korundu; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_drought_declaration=false`; Graphify `NOT_RUN`.

- **Sonraki AdÄ±m (KullanÄ±cÄ± OnayÄ±yla):** DROUGHT-2 (SPI-1..24, yaÄŸÄ±ÅŸ anomalileri, kontrollÃ¼ `ERA5_LAND_MONTHLY_1991_2020` baseline freeze Ã¶nerisi ve CHIRPS/GPCC Ã§apraz kontrolÃ¼).





## Oturum Devri â€” Antigravity (DROUGHT-1R, 18 AralÄ±k 2026)



- **Tamamlananlar (PR #32 `antigravity/drought-dr1-national-data-infrastructure`):**

  - `scripts/drought_dr1_acquisition.py` (`verify_era5_land_netcdf`, `download_cds_package`), `apps/api/afet360_api/drought/acquisition.py` (`max_file_count`, disk check, single-request lock), `apps/api/afet360_api/drought/national_data.py` (`grid_fingerprint`, `canonical_era5_land_cell_id`, `summarize_grid_coverage_areas`, pre-clamp crosswalk quarantine, `evaluate_per_cell_monthly_readiness`) ve `tests/drought/test_dr1_national_data.py` sertleÅŸtirildi.

  - 0-byte yeniden doÄŸrulama (`81,49 s`, OS Peak RSS `1057,10 MiB`, Traced `400,01 MiB`): 5/5 SHA-256 PASS, `8.613` kesiÅŸen hÃ¼creden `8.258` kara hÃ¼cresi 444 ay tam/uygun (`771.766,61 kmÂ²`, `%98,94`), `355` hÃ¼cre hariÃ§ (`284` `COASTAL_MASKED` + `71` `MISSING_LAND_DATA` iÃ§ kara/gÃ¶l), `0` negatif `tp`.

  - Yeni raporlar: `DROUGHT_1R_NATIONAL_DATA_QA_REPORT.md`, `DROUGHT_1R_GRID_CROSSWALK_QA_REPORT.md`, `DROUGHT_1R_ACQUISITION_QA_REPORT.md`.

- **Korunan SÄ±nÄ±rlar:** `apps/web/` = 0; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_drought_declaration=false`; Graphify `NOT_RUN`.

- **Sonraki AdÄ±m:** `AFET360-Drought-DR2` worktree'sinde (`antigravity/drought-dr2-meteorological-drought`) DROUGHT-2 uygulamasÄ±.





## Oturum Devri — Antigravity (DROUGHT-2, 20 Aralık 2026)



- **Yeni:** `meteorological_drought.py` (skaler + vektörleştirilmiş SPI motoru, epizot, anomali, freeze artifact), `scripts/drought_dr2_spi_engine.py`, `scripts/drought_dr2_multisource_pilot.py`, `dr_0003_meteorological_drought.{py,sql}`, 20 `/meteorological/*` endpoint, `test_dr2_meteorological_drought.py`, `docs/drought/DROUGHT_SPI_*`, `DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md` ve 4 `DROUGHT_2_*` raporu.

- **Açık engeller:** CHIRPS/GPCC uç noktaları doğrulanıp bağımsız karşılaştırma yapılmalı; migration yalnız CI'da doğrulandı/doğrulanacak; harici referans SPI paketiyle karşılaştırma `NOT_RUN`; 2023 SPI-12 sonuçları kırpma sınırına dayanıyor.

- **Sonraki adım (kullanıcı onayıyla):** DROUGHT-3 (ET0/SPEI).





## Oturum Devri — Antigravity (DROUGHT-2R Incident Recovery, 21 Aralık 2026)

- **Tamamlananlar (PR #34):** source_issues.py, drought_dr2r_repair_acquisition.py, drought_dr2r_recompute.py, sertleştirilmiş meteorological_drought.py (true Newton convergence, NaN incomplete gamma, split lower/upper clipping, true reference-only parameter artifact), additive API alanları (53 GET korunarak), 	est_dr2r_incident_recovery.py (30/30 PASS), izole scipy==1.15.2 QA PASS, 8 DROUGHT_2R_* raporu ve 9 belge güncellemesi.

- **Açık Sınırlamalar:** CHIRPS (HTTP 429) ve GPCC (yerel SSL) NOT_ACQUIRED; Graphify NOT_RUN; pps/web/ = 0.

- **Sonraki Adım (Kullanıcı Onayıyla):** DROUGHT-3 (DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md, 250 MiB önerilen bütçe, 00:00 UTC known-issue korumalı Grup B).


## Oturum Devri — Antigravity (DROUGHT-2R Final QA + DROUGHT-3 Tamamlandı, 24 Aralık 2026)

- **DROUGHT-2R Final QA (PR #34, TAMAMLANDI):** Exact HEAD `744669eb7c15b648f8564e7b05584260f4cc2b39`, GitHub Full CI `50849503258` **SUCCESS**.
- **DROUGHT-3 (`antigravity/drought-dr3-evapotranspiration-spei`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - **Gerçek Veri Edinimi:** 17/17 Grup B paketi `VERIFIED_COMPLETE` (`108.459.299 B` / `103,43 MiB <= 250 MiB`, smoke `358.350 B <= 50 MiB`, `0 B` retry, 18 ECMWF known-issue ayı `2022-09..2024-02` doğrudan `00:00` UTC).
  - **Ulusal Motor & Sonuçlar:** `8.258 / 8.613` ortak geçerli kara hücresi (11/11 değişken), `594.576 / 594.576` başarılı GLO unbiased-PWM fit (`0` başarısız), 5 ayrı SHA-256 hash (`fitted_spei_parameter_artifact_sha256 = ddfd76805e65e8c2e4d6eae6f51e99e7dd0492327daf681098deb1fda4aec0d8`), 1991–2020 ulusal normal (`P=702,52`, `FAO56_approx_ET0=757,64`, `Thornthwaite=689,06`, `ERA5L_pev=1.716,67`, `Actual_E=542,24`, `D=-55,13 mm/yıl`), 2025 su dengesi `-262,60 mm`, SPI–SPEI `2021–2025` `W12=-0,1647` / `W24=-0,2464`, 9 ulusal SPEI-12 epizotu, 81 il ve 115 HydroBASINS EU L6 özeti.
  - **Donanım & Doğrulama:** OS Peak RSS `1.547,96 MiB <= 2 GiB`, Traced `1.403,25 MiB`, Disk `189,38 MiB <= 3 GiB`, `80,76 s`, CPU-only `<= 2` thread; izole SciPy 1.15.2 `PASS` (`max_cdf_abs_diff = 3,33e-16`), R `SPEI` `NOT_RUN`; `ruff=0`, `mypy=0`, `pytest` 35/35 PASS.
  - **Altyapı & Belgeler:** `dr_0004_evapotranspiration_spei` (11 tablo, 0 `BYTEA`, `afet360_app` yalnız `SELECT`), +18 salt okunur GET API (71 toplam), 18 yeni DROUGHT-3 raporu/sözleşmesi, 6 güncellenmiş proje belgesi.
- **Korunan Sınırlar:** `apps/web/` = 0; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_drought_declaration=false`; Graphify `NOT_RUN`; DROUGHT-4 `NOT_STARTED` (kullanıcı açık onayı beklenir).

## Oturum Devri — Antigravity (DROUGHT-3R + DROUGHT-4 Tamamlandı, 24 Aralık 2026)
- **DROUGHT-3R (PR #35):** Exact HEAD `afe1b07bf453b9c627d50f61d5a71c03c37042b5`, Full CI `51598912648` **PASS**.
- **DROUGHT-4 (`antigravity/drought-dr4-soil-moisture-agricultural-drought`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - Edinim: 6/6 ERA5-Land Grup C (`49.521.960 B` / `47,23 MiB <= 150 MiB`, smoke `0,18 MiB`, `0 B` retry); ESA CCI `BLOCKED_TERMS_OR_ACCESS` (`0 B`), NASA SMAP `AUTH_REQUIRED` (`0 B`).
  - Motor & Sonuçlar: `8.258/8.613` geçerli hücre (`swvl1..4` + `0–100 cm` kök bölgesi), 2021–2025 derinlikle artan kuruma (`L1 z=-0,24`, `RZ z=-0,47`, `L4 z=-0,71`), lag-response (`L1: 0m`, `RZ: 1–2m`, `L4: 5–7m`), L1 `23` / RZ `4` / L4 `2` epizot, 81 il & 115 havza çift aggregation, izole SciPy 1.15.2 `PASS` (`1,12e-07`), OS Peak RSS `1.553,87 MiB <= 2 GiB`, Disk `94,91 MiB <= 2 GiB`, `220,48 s`.
  - Altyapı: `dr_0005_soil_moisture_agricultural_drought` (11 tablo, 0 `BYTEA`, `afet360_app` SELECT-only), 90 salt okunur GET API, `apps/web/` = 0, `ruff=0`, `mypy=0`, `pytest` 37/37 PASS.
- **Sonraki Faz (Onay Bekler):** DROUGHT-5 (`NOT_STARTED` — uydu bitki stresi MODIS NDVI/EVI/LST, VCI/TCI/VHI/ESI).

## Oturum Devri — Antigravity (DROUGHT-4R + DROUGHT-5 Tamamlandı, 24 Aralık 2026)

- **DROUGHT-4R (PR #36):** Exact HEAD `9c595a4ef97080645f95b786c07c7f4dc62e3b44`, GitHub Full CI `51606132704` **PASS**.
- **DROUGHT-5 (`antigravity/drought-dr5-satellite-vegetation-stress`, worktree `AFET360-Drought-DR5`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - NASA Earthdata `AUTH_REQUIRED` (`MOD13C2`/`MOD11C3` ve `ALEXI ESI` edinilmedi). Microsoft Planetary Computer açık SAS COG üzerinden native çözünürlük (`overview_level=None`) ile **60 gerçek Terra MODIS C6.1 (`MOD13A1.061` + `MOD11A2.061`)** + **5 gerçek ESA WorldCover 2021 10m (`CC-BY-4.0`)** arşivi edinildi. Smoke `7.589 MiB <= 20 MiB`, doğrudan defter `50.769 MiB`, muhafazakâr uzlaştırılmış toplam `~132.8 MiB <= 150 MiB`.
  - Motor & QA: `MODIS_TERRA_C61_VEGETATION_2001_2020_V1` (`2001–2020` sıfır leakage), VCI/TCI/keşifsel VHI (`alpha=0.5`), Konya Ovası `2025-05 VCI=2.97`, `2025-07 VCI=9.64`, SPI/SPEI/SSMI sabit gecikmeli çapraz doğrulama (`M05 SPEI-6 ref r=0.8680`, `M05 SPI-3 eval r=0.7589`, `M07 SPI-6 eval r=0.8106`), float64 round-trip `PASS` (`0.0`), izole `scipy==1.15.2` `PASS`, OS Peak RSS `53.05 MiB <= 2 GiB`.
  - Altyapı: `dr_0006_vegetation_stress` (10 additive tablo), +14 salt okunur GET API (`104` toplam), `apps/web/` = `0`, `ruff=0`, `mypy=0`, `pytest` `46/46 PASS`, 21 `DROUGHT_5_*.md` / `DROUGHT_6_*` raporu + API sözleşmesi.
- **Sonraki Faz (Onay Bekler):** DROUGHT-6 (`PLANNED_NOT_STARTED` — hidrolojik kuraklık, kar depolama ve yeraltı suyu).

## Oturum Devri — Antigravity (DROUGHT-5R + DROUGHT-6 Tamamlandı, 24 Aralık 2026)

- **DROUGHT-5R (PR #37):** Exact HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, GitHub Full CI `51618574944` **PASS**.
- **DROUGHT-6 (`antigravity/drought-dr6-hydrological-groundwater`, worktree `AFET360-Drought-DR6`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - **Gerçek Edinim (`62.471 MiB <= 250 MiB`, smoke `0.2995 MiB <= 30 MiB`):** 10/10 ulusal 444 aylık ERA5-Land Grup D (`ro`, `sro`, `ssro`, `sf`, `smlt` 2022-09..2024-02 `00:00` UTC onarımlı + `sd`, `sde`, `rsn`) + 5/5 JRC Global Surface Water 30m göl/baraj ROI. GloFAS v4 EWDS `CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED`, GRACE `AUTH_REQUIRED`, DSİ `NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`, 25 SYGM `OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`.
  - **Motor & QA:** `8258` geçerli kara hücresi, `ro ≈ sro + ssro` `PASS`, SRI-1/3/6/12/24 (Aralık 2025 SRI-12 `-1.8094`), Doğu Anadolu kar kuraklığı, sabit gecikmeli yayılım, float64 round-trip `PASS`, Peak OS RSS `892.82 MiB <= 2 GiB`.
  - **Altyapı:** `dr_0007_hydrological_drought` (14 tablo), `126` salt okunur GET API (`+22`), `apps/web/` = `0`, 24 yeni DROUGHT-6 raporu/sözleşmesi.
- **Sonraki Faz (Onay Bekler):** DROUGHT-7 (`NOT_STARTED`).

## DROUGHT-6R + DROUGHT-7 Oturum Kapanış Özeti

- **DROUGHT-6R (PR #38):** `e4eb40d5d356ca346c586f3a2354abc22690f48d` · Full CI `51930691660` **PASS**.
- **DROUGHT-7 (PR #39 Draft, base: DROUGHT-6R):** `antigravity/drought-dr7-compound-flash-drought` · Migration `dr_0008_compound_drought` · `146` salt okunur GET endpoint · Ulusal bileşik kuraklık (SPI V2 + SPEI V2 + SSMI V2 + SRI V2 + T2m anomalisi) + duyarlılık analizi + 4 çapraz tehlike handoff sözleşmesi + Ford & Labosier (2017) pentad flash drought motoru (günlük CDS pilotu `PENDING_PROVIDER_QUEUE`, uydurma olay yok).
- **Korunan Hatlar:** `main`, PR #7, #10–13, #14–18, #25, #19–30, #31–38, `apps/web/` (`0` değişiklik).
- **Sonraki Adım:** Kullanıcı incelemesi sonrası onaylanırsa DROUGHT-8; onay olmadan yeni faza geçilmeyecek.

## DROUGHT-7R + DROUGHT-8 Oturum Kapanış Özeti

- **DROUGHT-7R (PR #39):** `70bb469753bc8e50774ca5472cfac6aabb5d3c95` · Full CI `51936344969` **PASS**.
- **DROUGHT-8 (Stacked Draft PR #40, base: DROUGHT-7R):** `antigravity/drought-dr8-historical-impacts` · Migration `dr_0009_historical_impacts` · `166` salt okunur GET endpoint · Tarihsel kuraklık envanteri, gerçek ulusal tarımsal verim/alan/üretim QA, sızıntısız detrended anomaliler, kuraklık–verim ilişkileri, ekonomik/nominal-real QA ve label readiness sözleşmesi.
- **Korunan Hatlar:** `main`, PR #7..#39, `apps/web/` (`0` değişiklik).
- **Sonraki Adım:** Kullanıcı incelemesi sonrası açık onay verilirse DROUGHT-9; onay olmadan başlatılmaz.

## DROUGHT-8R + DROUGHT-9 Oturum Kapanış Özeti

- **DROUGHT-8R (PR #40):** `514ed6a7ac8bcf608115ab1291ef6e68af581e3a` · Full CI `51941139538` **PASS**.
- **DROUGHT-9 (Stacked Draft PR #41, base: DROUGHT-8R):** `antigravity/drought-dr9-forecast-verification` · Migration `dr_0010_forecast_verification` · `190` salt okunur GET endpoint · Mevsimsel tahmin doğrulama, referans becerisi (5 istatistiksel baseline), kronolojik split/embargo, deterministik/kategorik/olasılıksal metrikler, başlatma-yılı bootstrap GA, kalibrasyon hazırlığı (`NOT_CALIBRATED`) ve prospective capture protokolü.
- **Korunan Hatlar:** `main`, PR #7..#40, `apps/web/` (`0` değişiklik).
- **Sonraki Adım:** Kullanıcı incelemesi sonrası açık onay verilirse DROUGHT-10 nihai backend denetimi; onay olmadan başlatılmaz.


## AVALANCHE-0 Oturum Kapanış Özeti (26 Aralık 2026 — Google Antigravity)

- **Taban:** DROUGHT-10 PR #42 (`6c1da32158be8e572ec5b27b49e1dfc577dc53ec`, CI `51944762041` SUCCESS, `dr_0010_forecast_verification`).
- **Branch / Worktree:** `antigravity/avalanche-av0-foundation` (`AFET360-Avalanche-Foundation`, stacked Draft PR).
- **Tamamlananlar:** `apps/api/afet360_api/avalanche/` (17 kavram, 14 fail-closed kaynak, 24 değişken, 7 yöntem, kanonik 10 alanlı tarihsel olay sözleşmesi, 11 salt okunur GET API), `av_0001_foundation` additive migration (`12` tablo, `0 BYTEA`, `afet360_app` SELECT-only), `scripts/quality_recovery.py` head güncellemesi, `tests/avalanche/test_av0_foundation.py` ve 12 zorunlu `AVALANCHE_*` belgesi.
- **Korunan Hatlar & Sınırlar:** `main`, Codex Kuraklık frontend ve diğer tüm afet modülleri/worktree'leri dokunulmadan korundu; `apps/web/` = `0`; yeni dış transfer = `0 B`; kalıcı DB'ye migration uygulanmadı; Graphify `NOT_RUN`; `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false`.
- **Sonraki Adım:** Kullanıcı incelemesi sonrası açık onay verilirse `AV-1` (Ulusal Coğrafi ve Arazi Altyapısı — `docs/avalanche/AVALANCHE_1_ACQUISITION_PLAN.md`); onay olmadan başlatılmaz.


## AVALANCHE-0R + AVALANCHE-1 Oturum Kapanış Özeti (26 Aralık 2026 — Google Antigravity)

- **AV-0R (PR #43 `antigravity/avalanche-av0-foundation`):** Final HEAD `bb0c4997c761c8deb46a60a49d2b18cee9a4433b`, Exact-Head Full CI `51952610647` **SUCCESS**.
- **AV-1 (`antigravity/avalanche-av1-national-terrain`, worktree `AFET360-Avalanche-AV1`, base = `bb0c4997...`):**
  - Gerçek veri edinimi (`615,888 MiB <= 700 MiB`, smoke `2,00 MiB <= 20 MiB`, `0 B` retry, Peak OS RSS `989,38 MiB <= 2 GiB`, disk `804,14 MiB <= 5 GiB`): 11 yeni + 8 yeniden kullanılan Copernicus DEM GLO-30 paftası (`138.735,43 km²` geçerli DEM, `%17,79`), 3 yeni + 5 yeniden kullanılan ESA WorldCover 2021 10 m (`147.227,09 km²`), 81 il gerçek sınır kesişimleri (`4 HIGH_PRIORITY_ALPINE_RESEARCH`, `3 MODERATE_MOUNTAIN_RESEARCH`, `0 LOW`, `74 DATA_INSUFFICIENT_UNASSESSED`), `22.390,88 km²` `28°–55°` `TERRAIN_RESEARCH_CANDIDATE_ONLY`.
  - Altyapı: `terrain_engine.py`, `acquisition.py`, `av_0002_national_terrain` (`22` tablo, `0 BYTEA`, `afet360_app` SELECT-only), `25` salt okunur GET endpoint, `15/15` avalanche pytest PASS, 13 yeni AV-1 raporu + AV-2 planı.
- **Korunan Sınırlar:** `apps/web/` = `0`, PR #44 Kuraklık frontend ve diğer tüm afet hatları korundu, kalıcı kullanıcı DB'sine migration uygulanmadı, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `AV-2 PLANNED_NOT_STARTED`.


## AVALANCHE-1R + AVALANCHE-2 Oturum Kapanış Özeti (26 Aralık 2026 — Google Antigravity)

- **AV-1R (PR #45 `antigravity/avalanche-av1-national-terrain`):** Final HEAD `6664188b8d978ece94a237d9e79a03a65a7b6813`, Exact-Head Full CI `51976999424` **SUCCESS**. `77` kalıcı GeoTIFF türetim katmanı (`11` öncelikli dağlık pafta, `512×512` GeoTIFF blok boyutu), kesin geodezik vs piksel-merkez alan muhasebesi, aynı maskeli `mean_slope/tri/relief`, tam raster kantiller, düz yüzey eğrilik `NaN`, kanıt temelli 21 seam QA, native `10 m` WorldCover (`2,22 milyar` piksel, `21` il) ve `ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP` etiketi tamamlandı.
- **AV-2 (`antigravity/avalanche-av2-historical-inventory`, worktree `AFET360-Avalanche-AV2`, base = `6664188b...`):**
  - `10` kaynak denetlendi (`1` `CC-BY-3.0` tam metin PDF `9,527 MiB <= 50 MiB`, `6` bibliyografik, `3` engelli — AFAD TABB & MGM `BLOCKED_PERMISSION_REQUIRED`); `13` `SOURCE_RECORD`, `4` `RECONCILIATION_CANDIDATE` (`0` belirsiz auto-merge), `11` `CANONICAL_AVALANCHE_EVENT` (`1850s`–`2009`, `4` il), `7` site-context AV-1R DEM eşleşmesi (`release_slope = NULL`), `0/11` pozitif eğitim adayı (3 hedef) ve `negative_label_count = 0`.
  - Altyapı: `historical_inventory.py`, `av_0003_historical_inventory` (`32` tablo, `0 BYTEA`, `afet360_app` SELECT-only), `39` salt okunur GET API (`+14`), `28/28` avalanche pytest PASS, `15` yeni AV-2 raporu/planı ve 7 güncellenmiş proje belgesi.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı kullanıcı DB'sine migration uygulanmadı, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `AV-3 PLANNED_NOT_STARTED`.


## AVALANCHE-2R + AVALANCHE-3 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-2R (PR #46 `antigravity/avalanche-av2-historical-inventory`):** Final HEAD `11405b9ef80ca7d08004c65b4cfb22fbc33ee64b`, Exact-Head Full CI `52084846342` **SUCCESS**. Temporal precision (uydurma `05:25 UTC` ve `00:00 UTC` kaldırıldı, IANA `Europe/Istanbul` aralıkları), kaynak bağımsızlığı (`1` bağımsız belge, `4` üst atıf, `0` `CORROBORATED_MULTI_SOURCE`), exact SHA-256 gitleaks allowlist, izole PostGIS importer FK & `av_0003` parity PASS ve 5 AV-2R QA raporu tamamlandı.
- **AV-3 (`antigravity/avalanche-av3-snow-observations`, worktree `AFET360-Avalanche-AV3`, base = `11405b9e...`):**
  - `snow_engine.py` (18 kavram, MODIS C6.1 native QA, Sentinel-2 L2A NDSI + duyarlılık, Sentinel-1 10-kapılı fizibilite `WET_SNOW_PROCESSING_NOT_READY`, çift paydalı alan muhasebesi, kar hattı, SWE/yoğunluk tutarlılığı, çapraz kaynak & tarihsel eşleştirme).
  - Gerçek veri edinimi (`35,10 MiB <= 250 MiB`, smoke `2,68 MiB <= 20 MiB`, Peak RSS `787,26 MiB <= 2 GiB`, disk `30,64 MiB <= 2 GiB`): DROUGHT-6R 444 aylık ERA5-Land yeniden kullanımı (`0 B`; DJF `-40,81%`, JFM `-37,62%`), 6 dağlık pilotta `36` gerçek uydu sahnesi (`12` Sentinel-2 L2A + `12` MODIS Terra + `12` MODIS Aqua) + `6` Sentinel-1 GRD fizibilite çifti, `96` yerel GeoTIFF (`30,64 MiB`), `81` il veri yeterliliği matrisi.
  - Altyapı: `av_0004_snow_observations` (`44` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), `58` salt okunur GET API (`+19`), izole PostGIS + 19 dolu API PASS, `41/41` avalanche pytest PASS, `17` yeni AV-3 raporu/planı ve 8 güncellenmiş proje belgesi.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı kullanıcı DB'sine migration uygulanmadı, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `snowpack_stability_validated=false`, `weak_layer_observed=false`, `AV-4 PLANNED_NOT_STARTED`.


## AVALANCHE-3R + AVALANCHE-4 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-3R (PR #47 `antigravity/avalanche-av3-snow-observations`):** Final HEAD `6809b40f0025d00451e3bdef42f2d2f4b11b246f`, Exact-Head Full CI `52090190259` **SUCCESS**. Konservatif Türkiye ERA5-Land maskesi (`8.613` kesişen / `8.258` geçerli kara), gerçek cross-year DJF (`-42,48%`) / JFM (`-38,51%`), ortak geçerli destek SWE QA (`E[sd]=134,32` vs `E[sde*rsn]=135,14` vs `E[sde]*E[rsn]=113,79 mm`), 36 uydu sahnesi konservatif piksel–AOI kesişimi (`0/36` taşma), Sentinel-2 grid/offset QA, MODIS/S2 çapraz kaynak QA (`NON_EQUIVALENT_EXPLORATORY_COMPARISON`), tarihsel eşleştirme QA ve 8 AV-3R raporu tamamlandı.
- **AV-4 (`antigravity/avalanche-av4-release-susceptibility`, worktree `AFET360-Avalanche-AV4`, base = `6809b40f...`):**
  - `pra_engine.py` (`av4.pra_susceptibility.v1`, 7 doğrulanmış DOI literatür, 3B yüzey normali VRM, pozitif Terrain Openness, 4-azimut statik Winstral Sx, 3 eğim seti, WorldCover 10m orman bağlamı, AV-3R kar klimatolojik zarfı, 5 PRA senaryosu A–E, deterministik poligonizasyon, empirik doğrulama kapısı).
  - Gerçek hesaplama (`0 B` dış transfer, Peak RSS `1.304,48 MiB`, disk `4,67 MiB`, `595,89 s`): `19` DEM paftası değerlendirildi, `6` pilotta `30` GeoTIFF + `6` GeoJSON (`114` aday poligon), `81` il alan muhasebesi (`%15,05` tam fiziksel destek, `%84,95` `UNASSESSED`), `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE`.
  - Altyapı: `av_0005_release_susceptibility` (`56` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), `73` salt okunur GET API (`+15`), `54/54` avalanche pytest PASS, `18` yeni AV-4 raporu/planı ve 6 güncellenmiş proje belgesi.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı kullanıcı DB'sine migration uygulanmadı, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `PRA_IS_RESEARCH_CANDIDATE_ONLY`, `STATIC_SUSCEPTIBILITY_IS_NOT_EVENT_PROBABILITY`, `AV-5 PLANNED_NOT_STARTED`.


## AVALANCHE-4R + AVALANCHE-5 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-4R (PR #48 `antigravity/avalanche-av4-release-susceptibility`):** Final HEAD `291dc9a00c4ce14e57c67ed11c42f426c657c0c3`, Exact-Head Full CI `52101327789` **SUCCESS**. Fiziksel eğim kapısı (`73.840,486 -> 18.760,008 km²`), fail-closed fuzzy & grid parity, kesin raster poligonizasyonu (`643` aday, `0` convex hull, `2.602` iç delik, `0` truncated), pilot AOI vs DEM pafta sınırı (`108 / 0`), kesin piksel–81 il kesişimi (`45.038,189 km²` Türkiye dışı hariç, `%14,48` tam destek / `%85,52` `UNASSESSED`), ERA5-Land strict out-of-domain (`57.540.960` piksel), WorldCover konservatif sınıf alanı agregasyonu ve 6 AV-4R QA raporu tamamlandı.
- **AV-5 (`antigravity/avalanche-av5-dynamic-triggers`, worktree `AFET360-Avalanche-AV5`, base = `291dc9a0...`):**
  - `dynamic_triggers_engine.py` (`av5.dynamic_triggers.v1`, 8 DOI, MET-0R deaccumulation, `SF_WE_6..72H`, `HN=NULL`, kar depolama state/flux, saatlik rüzgâr/dairesel yön + AV-4R 4-azimut `Sx`, `ΔT6..24` & donma-çözülme, fail-closed Rain-on-Snow, 6 bileşen + sıfır sessiz ağırlık dağıtımı, strict as-of, AV-2R 11 olay eşleştirmesi).
  - Gerçek edinim & hesaplama (`48,2615 MiB <= 250 MiB`, smoke `0,223 MiB <= 20 MiB`, `0 B` retry, Peak RSS `168,32 MiB`, disk `48,27 MiB`, `12,41 s`): `0 B` MET-7 yeniden kullanımı (`59` GHCN + `14` ISD), `4/4 VERIFIED_COMPLETE` saatlik ERA5-Land (`6` pilot × `3` epizot = `4.320` saatlik gözlem, `528` PRA–hava crosswalk).
  - Altyapı: `av_0006_dynamic_triggers` (`68` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), `93` salt okunur GET API (`+20`), `66/66` avalanche pytest PASS, `20` yeni AV-5 raporu/AV-6 planı ve 8 güncellenmiş proje belgesi.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı kullanıcı DB'sine migration uygulanmadı, yerel Docker kapalı (`NOT_RUN`), Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `actual_wind_loading_validated=false`, `dynamic_trigger_indicator_is_event_probability=false`, `AV-6 PLANNED_NOT_STARTED`.


## AVALANCHE-5R + AVALANCHE-6 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-5R (PR #49 `antigravity/avalanche-av5-dynamic-triggers`):** Final HEAD `5e50fd1e5a8b6d1ba6185ddd7ef68ff9c4767a02`, Exact-Head Full CI `52111409169` **SUCCESS** (`19/19`). AV-4R Peak OS RSS `2.071,72 → 747,34 MiB` (`36/36` bit-birebir), eş zamanlı `CO_TEMPORAL_TRIGGER_CONTEXT`, saatlik rüzgâr-kar taşınımı, fail-closed RoS/ısınma, deterministik ID (`0` çakışma), tam `2.169` crosswalk (`643` PRA, `26` hücre), 4/4 NetCDF QA (`0 B`) ve 6 QA raporu tamamlandı.
- **AV-6 (`antigravity/avalanche-av6-runout-modeling`, worktree `AFET360-Avalanche-AV6`, base = `5e50fd1e...`):**
  - `runout_engine.py` (`av6.runout_modeling.v1`, 8 DOI, `535` tam iç / `108` AOI-sınır PRA, `643/643` D8 DEM güzergâhı, `616` β-noktası, 4 geometrik senaryo `28°/24°/20°/18°`, `unary_union` çift sayım koruması, `DYNAMIC_SOLVER_NOT_RUN`, `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`).
  - Gerçek kaynaklar: `0 B` DEM, `0,91 MiB` transfer, `10,62 MiB` disk, Peak RSS `186,54 MiB`, `59,25 s`, `av6_runout_modeling_summary.json` SHA-256 `45f413e1...`.
  - Altyapı: `av_0007_runout_modeling` (`80` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`107`** salt okunur GET API (`+14`), 11 AV-6 raporu/sözleşmesi ve güncellenmiş proje belgeleri.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı DB'ye migration uygulanmadı, yerel Docker kapalı (`NOT_RUN`), Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `attribution_claim=false`, `AV-7 PLANNED_NOT_STARTED`.


## AVALANCHE-6R + AVALANCHE-7 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-6R (PR #50 `antigravity/avalanche-av6-runout-modeling`):** Final HEAD `a9aaace56b6bc79ba96e14b169fdf32da39e1879`, Exact-Head Full CI `52119863736` **SUCCESS** (`19/19`). 4 mesafe metriği ayrımı, Bakkehøi et al. (1983) α–β (`632` β-noktası), sıkı aşağı yönlü D8 (`0` kenar sansürü), 4 tarafsız senaryo (`0,0°` tolerans, `0/1/2 px` duyarlılık), Hakkâri çoklu tohum QA, 81 gerçek il kesişimi (`9` il: +Artvin, Kayseri, Trabzon), `40` tam V2 artifact (`78,39 MiB`, `0 B` transfer, `495,07 MiB` RSS, determinizm `PASS`), AV-5R crosswalk uzlaştırması (`26` vs `6` hücre) ve 7 QA raporu tamamlandı.
- **AV-7 (`antigravity/avalanche-av7-exposure-impact`, stacked Draft PR, base = `a9aaace5...`):**
  - `exposure_engine.py` (`av7.exposure_research.v1`, `EXPOSURE_RESEARCH_OVERLAY_ONLY`), kontrollü 6 pilot OSM Overpass (ODbL-1.0) + WorldPop 2020 100 m constrained (CC-BY-4.0) edinimi (`27,10 MiB <= 150 MiB`, smoke `0,175 MiB <= 20 MiB`, `0 B` DEM, `27,65 MiB` disk, `491,93 MiB` RSS, determinizm `PASS`).
  - `4.482` bina, `274` yerleşim, `4.048` yol (`1.495,992 km`), `304` kritik altyapı; 4 senaryo ayrı maruziyet (`0–32` bina, `7,58–55,68 km` yüzey yolu, `4–12` altyapı, `18,52–1.509,04` tahmini yerleşik nüfus); 3 ayrı kapsam (`%14,48` / `%0,0886` / `%0,1718`); `av_0008_exposure_research` (`92` tablo, `0 BYTEA`, SELECT-only); **`122`** salt okunur GET API (`+15`); 15 yeni AV-7 raporu/sözleşmesi/AV-8 planı.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı DB'ye migration uygulanmadı, yerel Docker kapalı (`NOT_RUN`), Graphify `NOT_RUN`, tüm 14 değişmez bilimsel statü korundu, `AV-8 PLANNED_NOT_STARTED`.


## AVALANCHE-7R + AVALANCHE-8 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-7R (PR #51 `antigravity/avalanche-av7-exposure-impact`):** Final HEAD `041cf57c1f356c7f3545aafe969bd05fa4ce4f8d`, Exact-Head Full CI `52125958201` **SUCCESS** (`19/19`). Ulusal birleşim WorldPop + 4 raster statüsü + 28°–24° Palandöken 4 hücre kök nedeni (`%96,83`), 5 OSM tamlık statüsü, 10-eksenli ID (`4.280/4.280`, `0` çakışma), `17` multipolygon iç halkası, 81 il × 4 senaryo × 2 grup, 5 tarihsel belirsizlik sınıfı, V2 tam artifact (`54c6ce1b...`, `0 B` transfer, `515,86 MiB` RSS, determinizm `PASS`) ve 7 QA raporu tamamlandı.
- **AV-8 (`antigravity/avalanche-av8-model-verification`, stacked Draft PR, base = `041cf57c...`):**
  - `verification_engine.py` (`av8.model_verification.v1`), `av_0009_model_verification` (`104` çığ tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`138`** salt okunur GET API (`+16`), `test_av8_model_verification.py`, `scripts/avalanche_av8_pipeline.py` (`0 B` transfer, `74,03 MiB` RSS, determinizm `61f33f36...` `PASS`) ve 17 zorunlu AV-8 raporu/sözleşmesi/AV-9 planı teslim edildi.
- **Korunan Sınırlar:** `apps/web/` = `0`, `main` ve diğer tüm afet hatları/worktree'leri korundu, kalıcı DB'ye migration uygulanmadı, yerel Docker kapalı (`NOT_RUN`), Graphify `NOT_RUN`, tüm 14 değişmez bilimsel statü (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false` vb.) korundu, `AV-9 PLANNED_NOT_STARTED`.


## AVALANCHE-8R + AVALANCHE-9 Oturum Kapanış Özeti (27 Aralık 2026 — Google Antigravity)

- **AV-8R (PR #52 `antigravity/avalanche-av8-model-verification`):** Final HEAD `69512f507656a2a5fd9bf4de5ccb738fa5c4043d`, Exact-Head Full CI `52130568224` **SUCCESS** (`19/19`). R01–R16 bilimsel QA sertleştirmesi (`av8r.model_verification.v2`), gerçek artifact'lardan dinamik türetim (`11/13/18/4320/26/6/379/643`), dış manifest SHA-256 (`eef8a0df...` / `ac9289d9...`), `0 B` transfer, `99/99` avalanche pytest ve 7 AV-8R QA raporu tamamlandı.
- **AV-9 (`antigravity/avalanche-av9-final-backend-review`, worktree `AFET360-Avalanche-AV9`, stacked Draft PR, base = `69512f50...`):**
  - `scripts/avalanche_av9_artifact_importer.py` + `tests/avalanche/test_av9_final_backend_review.py` + 11 AV-9 nihai denetim raporu + 8 Codex `AV-FE-01` frontend devir belgesi (`docs/avalanche/AVALANCHE_FRONTEND_*.md`).
  - Gerçek izole PostGIS (`afet360_test_av9`, `--rm`): `9` migration (`104` tablo, `0 BYTEA`, `7` GiST, `47` FK) upgrade/downgrade/re-upgrade `PASS`, `afet360_app` SELECT-only `PASS`, rollback atomikliği `PASS`, idempotent AV-9 + AV-2R import `PASS`, canlı `131/131` GET HTTP `200` (`23` populated, `108` empty), `138/138` OpenAPI GET paritesi doğrulandı.
- **Korunan Sınırlar:** `apps/web/` = `0`, diğer tüm afet modülleri/worktree'leri ve kalıcı DB dokunulmadan korundu, `0 B` yeni dış transfer, Graphify `NOT_RUN`, tüm 14 değişmez bilimsel statü (`REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false` vb.) korundu.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** Codex **`AV-FE-01`** (`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS` — `docs/avalanche/AVALANCHE_FRONTEND_HANDOFF.md`); kullanıcı açık onayı olmadan başlatılmaz.


## TSUNAMI-0 Oturum Kapanış Özeti (28 Aralık 2026 — Google Antigravity)

- **Taban:** PR #53 (`antigravity/avalanche-av9-final-backend-review`, Exact HEAD `4167f9ebf00f963adbd51c4abee3fcfc800a15d9`, Full CI `52132446830` SUCCESS, `av_0009_model_verification`).
- **Branch / Worktree:** `antigravity/tsunami-ts0-foundation` (`AFET360-Tsunami-Foundation`, Stacked Draft PR → PR #53).
- **Tamamlananlar:** `apps/api/afet360_api/tsunami/` (`__init__`, `taxonomy`, `contracts`, `source_registry`, `variable_registry`, `method_registry`, `readiness`, `routes`), `ts_0001_foundation` additive PostGIS migration (`13` tablo, `0 BYTEA`, `1` GiST, `afet360_app` SELECT-only), `scripts/quality_recovery.py` head güncellemesi, **`11`** salt okunur `/api/v1/tsunami/*` GET API (`CONNECTED_EMPTY`, `503`, `422`, OpenAPI paritesi), `tests/tsunami/test_ts0_foundation.py` (`33/33` TSUNAMI + çoklu afet regresyon pytest PASS, Ruff `0`, Mypy `0`), izole PostGIS `upgrade → downgrade → re-upgrade` & rol QA **PASS** (`17,56 s`, Peak OS RSS `103,90 MiB`), 23 kaynak TLS doğrulaması (`7.217 B <= 20 MiB`) ve 13 zorunlu `TSUNAMI_*` dokümanı.
- **Korunan Hatlar & Sınırlar:** `apps/web/` = `0`, `main`, PR #54 (yalnız görsel referans) ve diğer tüm afet worktree/PR'ları ile kalıcı DB'ler korundu; Graphify `NOT_RUN`; `REVIEW_REQUIRED_WITH_LIMITATIONS`; `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `operational_tsunami_forecast=false`, `official_tsunami_warning=false`, `official_tsunami_hazard_zone=false`, `official_evacuation_zone=false`, `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** `TSUNAMI-1` (`PLANNED_NOT_STARTED` — `docs/tsunami/TSUNAMI_1_ACQUISITION_PLAN.md`, önerilen `<= 1.000 MiB` kıyı coğrafyası + GEBCO/EMODnet batimetri + kıyı Copernicus DEM bütçesi); kullanıcı açık onayı olmadan başlatılmaz.


## TSUNAMI-0R + TSUNAMI-1 Oturum Kapanış Özeti (28 Aralık 2026 — Google Antigravity)

- **TSUNAMI-0R (PR #55 `antigravity/tsunami-ts0-foundation`):** Başlangıç `f59ecc8d12c332b7a4847537dae3defeb527a4a4` → Final HEAD `14e935054f461d427822590d1c8e191216a03e81`, Exact-Head Full CI **`52283597414` SUCCESS** (`0 B` yeni ham transfer, 12 alanlı dikey datum dönüşüm kanıtı, 34 alanlı tarihsel olay sözleşmesi, 10 erişim statüsü, `PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION`, `ts_0002_ts0r_hardening` additive migration, 4 QA raporu).
- **TSUNAMI-1 (`antigravity/tsunami-ts1-national-coastal-bathymetry`, worktree `AFET360-Tsunami-TS1`, base = `14e93505...`):**
  - Ulusal kıyı coğrafyası: `81` il `geoBoundaries ADM1 TUR` (salt okunur) + `Natural Earth 10m` (`5,17 MiB`) ile 8 sınıflı sınır ayrımı; **`28/81`** kıyı ili (`GEOMETRICALLY_RECONCILED_EXACT_MATCH`), tekilleştirilmiş WGS84 geodezik kıyı uzunluğu **`8.933,968 km`** (ölçek bağımlı), 7 deniz sistemi (`PROVISIONAL_RESEARCH_BOUNDARY`), 1/5/10 km araştırma tamponları.
  - Gerçek veri edinimi (`765,28 MiB <= 1.000 MiB`, disk `872,81 MiB <= 3 GiB`, `0 B` failed/retry, `433,09 s`): `GEBCO_2020` 15s (`30,41 MiB`, `2881×5521`), `EMODnet DTM 2024` 4 öncelikli havza (`180,03 MiB`), `Copernicus DEM GLO-30` DSM (`9` yerel yeniden kullanım `0 B` + `25` yeni `549,62 MiB`, `17` eksik Karadeniz paftası bütçe kilidiyle raporlandı).
  - QA & Dikey Datum: 12 kapılı sentetik+gerçek Raster QA PASS, 4 havza GEBCO–EMODnet `LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON`, boğaz/liman `INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`, dikey datum `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` (`0` sabit offset), `88 × 9` ulusal kapsama matrisi.
  - Altyapı: `ts_0003_ts1_coastal_bathymetry` (`24` tablo, `0 BYTEA`, `3` GiST, `afet360_app` SELECT-only), **`25`** salt okunur GET API (`11` korunmuş + `14` yeni), 16 zorunlu TSUNAMI-1 raporu/TSUNAMI-2 planı.
- **Korunan Sınırlar:** `apps/web/` = `0`, diğer tüm afet modülleri/worktree'leri ve kalıcı DB'ler korundu, Graphify `NOT_RUN`, tüm 14 değişmez bilimsel statü korundu, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `TSUNAMI-2 PLANNED_NOT_STARTED`, main merge yapılmadı.


## TSUNAMI-1R → TSUNAMI-9 Master Backend Tamamlama Özeti (28 Aralık 2026 — Google Antigravity)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Codex `TS-FE-01` Devir Statüsü:** **`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`** · **Main Merge:** `YAPILMADI` · **`apps/web/`:** `0` değişiklik.
- **Stacked Draft PR Zinciri & Exact-Head CI:**
  - PR #55 (`ts0-foundation`): `14e93505...` · CI `52283597414` **SUCCESS**
  - PR #56 (`ts1-national-coastal-bathymetry`, TS1R): `916de91b...` · CI `52293498075` **SUCCESS** (`51/51` DEM `441,50 MiB`, pencere tabanlı marine `<0 m` maskesi, Peak OS RSS `1.002,55 MiB`)
  - PR #57 (`ts2-historical-inventory`): `3cb9db52...` · CI `52294516121` **SUCCESS** (`273` olay, `56` doğrulanmış, `814` run-up/`298` TR, `131` IOC/PSMSL istasyon)
  - PR #58 (`ts3-source-characterization`): `82458b73...` · CI `52295723453` **SUCCESS** (Okada/Tanioka-Satake/Kajiura `5/5`, `90` USGS M>=6, 2020/2017 MT)
  - PR #59 (`ts4-wave-propagation`): `90bb7577...` · CI `52295908350` **SUCCESS** (2B LSWE `7/7` + 5 GEBCO pilotu, water-only seyahat süresi, GeoClaw `DYNAMIC_SOLVER_NOT_RUN`)
  - PR #60 (`ts5-coastal-inundation`): `4e63eedf...` · CI `52296350959` **SUCCESS** (`INUNDATION_MODEL_BLOCKED_INPUTS` + 3 pilot 12 hidrolik bağlantılı DSM taraması)
  - PR #61 (`ts6-coastal-exposure`): `9be754a4...` · CI `52296810405` **SUCCESS** (WorldPop 2020 `0 B` + 3 pilot OSM `10,18 MiB`, `NON_SCENARIO`)
  - PR #62 (`ts7-monitoring-readiness`): `3fbb42c5...` · CI `52297619553` **SUCCESS** (`CONTRACT_ONLY_NOT_ACTIVE`, 6 adaptör, sinyal replay QC, 11 alanlı bülten)
  - PR #63 (`ts8-verification-uncertainty`): `825b287f...` · CI `52297632815` **SUCCESS** (9 doğrulama sınıfı, 11 belirsizlik ekseni, 8B ML matrisi)
  - PR #64 (`ts9-final-backend-review`): `ts_0010_ts8_verification` head, **`56`** tablo, **`60/60`** canlı GET API PASS (`36` populated, `24` empty), `30/30` disk artifact SHA-256 eşleşti, 18 final/Codex devir belgesi.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** Codex **`TS-FE-01`** (`docs/tsunami/TSUNAMI_FRONTEND_HANDOFF.md`).


## INTEGRATION_01_MULTIHARD_BACKEND_CONSOLIDATION_HANDOFF (2026-12-28)

- **Tarih ve ajan:** 28 Aralık 2026 · Google Antigravity · Dal `antigravity/integration-01-multihazard-backend` (stacked on `antigravity/tsunami-ts9-final-backend-review`, PR #64).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (kullanıcı açık onayı olmadan `ACCEPTED` veya `CLOSED` ilan edilmez).
- **Birleştirilen 7 Afet Backend Modülü:**
  - Taban: `TS_PR64` (`87472a0062`) — halihazırda `main` + `Meteorology (PR #29)` + `Drought (PR #42)` + `Avalanche (PR #53)` + `Tsunami (PR #64)` zincirini içerir.
  - Birleştirilen dallar: `Flood (PR #12, 50812c04f2)`, `Landslide (PR #18, 44bc0b6d00)`, `Earthquake (PR #7, 0b73b71101 — yalnız backend dosyaları, 0 apps/web/ farkı)`.
  - `Wildfire`: İzole korundu (Kaggle/Drive/lease/ledger/raw arşivlere 0 müdahale).
- **Birleşik Veritabanı ve RBAC:**
  - Tekil Alembic head: `int_0002_permissions_and_audit` (`69` revizyon, `9` şema, `488` tablo, `0` drift, `upgrade -> base -> head` PASS, `pg_dump -> pg_restore` PASS).
  - Kuraklık-5 `10` uydu/bitki tablosu eksik `SELECT` yetkisi onarıldı; `afet360_importer` (`NOLOGIN`, `NOSUPERUSER`, `DELETE=False`) ve `integration.{import_audit_journal,import_quarantine}` eklendi.
- **Birleşik API & 503 Çözümleri:**
  - `742` GET endpoint (`0` duplicate, `0` mutasyon), `637+5` canlı GET taramasında `0` hatalı 503 (`6` Kuraklık `CAST(:param AS TEXT)` + `1` Çığ `terrain/coverage` `source_revision` iletimi çözüldü; kapalı DB'de gerçek `HTTP 503` korundu).
- **Doğrulama:** `478` birleşik Python testi (`424` 7-afet + `54` Deprem) `0` hata; `scripts.quality Security` `4/4 PASS` (`gitleaks`, `uv-audit`, `pnpm-audit`, `actionlint`); `ruff` `0`, `mypy` `0`; `apps/web/` `0` değişiklik; `0 B` yeni büyük veri indirmesi; pik bellek `19,21 MiB`; izole PostGIS `45,44 MiB`.
- **Sonraki Adım:** Kullanıcı onayı sonrası **INTEGRATION-02 (Frontend Consolidation)** için Codex devri hazırdır ([INTEGRATION_02_FRONTEND_HANDOFF.md](reports/INTEGRATION_02_FRONTEND_HANDOFF.md)).


## INTEGRATION_01R_SCIENTIFIC_IMPORT_HARDENING_HANDOFF (2026-12-28)

- **Tarih ve ajan:** 28 Aralık 2026 · Google Antigravity · Dal `antigravity/integration-01-multihazard-backend` (PR #66 · Başlangıç HEAD `1f174e4bf719a13de6974aa699eda1791ec2a6c7`).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**.
- **Sertleştirilen Ortak Importer & Artifact Registry:**
  - `artifact_registry.py`: `expected_sha256` vs `computed_sha256` ayrımı (`DISCOVERED_UNVERIFIED` asla `VERIFIED` sayılmaz), fail-closed hash uyuşmazlığı, fail-closed lisans allowlist (`ALLOWED_LICENSE_STATUSES` + `BLOCKED_LICENSE_ID_TOKENS`), 6 artifact sınıfı (`METADATA`, `SCIENTIFIC_RESULT`, `FITTED_PARAMETER`, `OBSERVATION`, `RASTER`, `GEOMETRY`), aktif/superseded/sentetik koruması ve genişletilmiş 7-afet yerel kayıt defteri (keşfedilen `eshm20_numerical_bundle.json` ve `AFET360/.local/landslide/` arşivleri eklendi; bulunamayan `ls3r_terrain_summary.json` uydurulmadan `ARTIFACT_NOT_FOUND` korundu).
  - `importer.py`: 28 canlı PostGIS `information_schema.columns` doğrulamalı `DATASET_TABLE_CONTRACTS` (SPI→`drought_satellite_products` yanlış eşlemesi kalıcı olarak kapatıldı), `validate_scientific_record`, `RegisteredLoader`, `LOADER_NOT_REGISTERED` fail-closed, `EMPTY_SOURCE` vs `IDEMPOTENT_NOOP` ayrımı, `BatchLoadStats` muhasebe değişmezi, savepoint rollback ve fail-closed `AuditWriteError`.
- **İzole Araştırma DB Doldurma & Doğrulama (`afet360_test_int01r`, port `55492`, 0 kalıcı DB teması):**
  - `scripts/integration01r_research_db_populate.py` (checkpoint/resume, `afet360_test_*` kilidi, `0 B` yeni indirme, CPU-only `<=2` thread): **341.347** gerçek afet satırı (`96` dolu tablo; önceki `2` satırdan artış — Earthquake `339.019`, Landslide `1.236`, Tsunami `580`, Flood `241` [`61` DFO reddedildi], Avalanche `141`, Meteorology `74`, Drought `56`), Pass 2 idempotency **+0** satır, DB boyutu `247,36 MiB`, `42 MiB` `pg_dump`→`pg_restore` tam parite PASS.
  - Canlı `742` GET API taraması (`afet360_app`): `104` `POPULATED`, `421` `EMPTY`, `110` `METADATA_ONLY`, `1` `404`, `6` `422`, `0` `503`, `0` `500`.
- **Kalite ve Güvenlik Kapıları:** `ruff` 0, `mypy` 0, `pytest tests/integration/` `23/23 PASS`, `scripts.quality Security` `4/4 PASS` (`gitleaks`, `uv-audit`, `pnpm-audit`, `actionlint`), `apps/web/` `0` değişiklik, Graphify `NOT_RUN`.
- **Raporlar:** [INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md](reports/INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md) · [INTEGRATION_01R_ARTIFACT_PARITY_REPORT.md](reports/INTEGRATION_01R_ARTIFACT_PARITY_REPORT.md) · [INTEGRATION_01R_ACCEPTANCE_MATRIX.md](reports/INTEGRATION_01R_ACCEPTANCE_MATRIX.md).

## INTEGRATION-02 · 28 Aralık 2026 · Codex

REVIEW_REQUIRED_WITH_LIMITATIONS · [Taslak PR #67](https://github.com/ErdemYy/AFET360/pull/67) · [Birleşik frontend raporu](reports/INTEGRATION_02_FRONTEND_REPORT.md) · [Kabul matrisi](reports/INTEGRATION_02_ACCEPTANCE_MATRIX.md)

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır.

Görsel sürümün backend tabanı `1f174e4`. Teknik doğrulama için [PR #66](https://github.com/ErdemYy/AFET360/pull/66) INTEGRATION-01R sürümü `689ed627308e4c00b08adb4fc1473e735ed15ef9` kullanıldı. [Full CI 52337786134](https://github.com/ErdemYy/AFET360/actions/runs/52337786134) aynı SHA üzerinde SUCCESS, 19/19 PASS. Birleşik regresyon commit’i `4a95769c0c9199e17a87aa5bee4184306eaeaf62`. Görsel kabul HEAD’i değişmedi. Birleşik dalda 23/23 entegrasyon testi geçti. Dolu geçici DB ile ayrı deprem Playwright koşusunda 28 geçti, 3 başarısız, 1 atlandı. [Kümeleme ve ESHM20 eksikleri](reports/INTEGRATION_02_API_PARITY_REPORT.md) açık. Kalıcı bilimsel veri aktarımı, uzun süreli bellek kararlılığı ve model doğrulaması açık. PR #67 açık ve taslak. Yeni faz başlatılmadı.


## INTEGRATION_03_AND_LIVE_0_HANDOFF (2026-12-29)

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Dal `antigravity/integration-03-live0-foundation` (Worktree `AFET360-Integration-03`, taban PR #67 `ae5b978266f809c6501c8a2fcaeec343980ff6bd`, PR #66 `689ed627308e4c00b08adb4fc1473e735ed15ef9` atasal doğrulamalı).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`live_scheduler_active=false`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`).
- **Kapatılan Deprem Regresyonları:** `integration01r_research_db_populate.py` içine gerçek EQ-BE2 (`APPROXIMATE_SPARSE_KNN_MST` `11.026` olay, `6.656` üye, `15` gözlem serisi), EQ-BE3 (`252` ESHM20 sayısal eğri + `8` COG raster) ve EQ-BE4 (`15/15` STAI/Omori/duyarlılık çalışması) eklendi; `15/15` artçı ayrıntı HTTP 200 (önce 15/15 HTTP 404), Deprem statik dolu GET `20 -> 39`. 33 atlanan Playwright testi tek tek sınıflandırıldı (`32` `AFET360_EQ_E2E_URL` + `1` `AFET360_METEOROLOGY_QA`).
- **İzole Kalıcı Araştırma DB & API Parity:** `infrastructure/research-db/compose.research.yaml` + `scripts/integration03_research_db_provision.py` ile `359.471` afet satırı (`102` dolu tablo, `258,0 MiB`), `42,46 MiB` `pg_dump`/`pg_restore` `exact_parity=true`. `742` mevcut + `6` eklemeli `/api/v1/live/*` = `748` GET (`648/648` statik muhasebe, `124` dolu, `0` 5xx).
- **LIVE-0 Ortak Canlı Veri Temeli:** `apps/api/afet360_api/live/{temporal,source_registry,ingestion,scheduler,routes}.py` (0 yeni bağımlılık, 8 afet / 29 kaynak, 8 zaman alanı, fail-closed lisans/TLS/bütçe/lease) ve 3 izole pilot (USGS `4,48 KiB` Pass 2 `304`, Open-Meteo `3,23 KiB` `48/48` dup, IOC `3,76 MiB` `39/39` dup; toplam `3,77 MiB <= 30 MiB`).
- **Korunan Sınırlar:** `apps/web/` `0` değişiklik, `main`/PR #66/PR #67 dokunulmadı, Wildfire Kaggle/Drive izole, kalıcı kullanıcı DB'lerine 0 yazma, Graphify `NOT_RUN`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** `LIVE-1` (`PLANNED_NOT_STARTED` — [LIVE_1_ACQUISITION_PLAN.md](reports/LIVE_1_ACQUISITION_PLAN.md)).


## LIVE_0R_AND_LIVE_1_HANDOFF (2026-12-29)

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Dal `antigravity/live1-continuous-acquisition` (Worktree `AFET360-Live-1`, taban PR #68 `a49d23750ab8bceb8e1f52cad1a56c41d37ff27e`).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`LIVE_SCHEDULER_ACTIVE=False`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, kesintisiz çalışma yok).
- **LIVE-0R & LIVE-1 Teslimatları:**
  - `apps/api/afet360_api/live/{ingestion,freshness,repository,scheduler,adapters,routes}.py` + `scripts/live1_controlled_pilot.py` + `tests/integration/test_live1_continuous_acquisition.py`.
  - Additive migration `live_0001_continuous_acquisition` (`70` toplam revizyon, `live` şeması `10` tablo, `0` `BYTEA`, `afet360_app` SELECT-only, `afet360_live_ingestor` 0 DELETE/TRUNCATE, append-only `observation_revisions` & `acquisition_manifests` tetikleyicileri, `scripts/quality_recovery.py` head güncellendi).
  - Kontrollü 2 geçişli gerçek pilot (`18/18` başarılı çağrı, `0` hata, `4,7368 MiB <= 100 MiB`, `43,73 sn`, `70,87 GiB` boş disk): USGS `6` deprem olayı, Open-Meteo `240` tahmin (`5` pilot nokta, `strict_as_of_eligible=false`), IOC SLSMF `60` katalog + `1.425` gerçek deniz seviyesi ölçümü; Pass 2 `1.470` mükerrer atlama; `docker restart afet360_research_postgis` 10/10 tablo birebir parite PASS; 304/out-of-order/late-arriving/downgrade-reupgrade DB QA PASS.
  - Ortak Canlı API: `756` GET (`748` korundu + `8` eklemeli, `0` mutasyon), `14/14` canlı `/api/v1/live/*` HTTP 200 (`afet360_app`).
  - Deprem regresyon kapanışı: Dolu izole DB (`359.491` bilimsel + `3.352` canlı satır) üzerinde **3/3** gerçek Playwright testi (`earthquake-integration.spec.ts:53`, `earthquake-integration.spec.ts:98`, `earthquake-research.spec.ts:27`) PASS (`16,9 sn`) ve **15/15** artçı ayrıntı HTTP 200 PASS.
  - 10 zorunlu `LIVE_0R_*` / `LIVE_1_*` / `LIVE_2_FRONTEND_HANDOFF.md` belgesi teslim edildi.
- **Korunan Sınırlar:** `apps/web/` = `0` değişiklik, `main` ve önceki afet dalları dokunulmadı, Wildfire Kaggle/Drive izole, kalıcı kullanıcı DB'lerine 0 yazma, Graphify `NOT_RUN`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** Codex **`LIVE-2`** (`READY_FOR_LIVE2_FRONTEND_WITH_LIMITATIONS` — [LIVE_2_FRONTEND_HANDOFF.md](reports/LIVE_2_FRONTEND_HANDOFF.md)); onay olmadan başlatılmaz.


## LIVE_2_UNIFIED_LIVE_INTEGRATION_HANDOFF (2026-12-29)

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Dal `antigravity/live2-unified-live-integration` (Worktree `AFET360-Live-2`, taban PR #70 `657ec5f23f1b05d04533b265d8cddf153c39eaff`, PR #67 `468746b` atasal doğrulamalı).
- **Durum:** Görsel kabul **`USER_VISUAL_ACCEPTED`** (29 Aralık 2026 · Kabul edilen görsel HEAD: `f12f621a716967b1579eb4273db01ab12b5ace3c`, Exact-Head Full CI `52511986791` — SUCCESS, 19/19 PASS) · Bilimsel ve teknik durum: **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`live_scheduler_active=false`, `runtime_state=STOPPED_CONFIG_DISABLED`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`).
- **Teslimatlar:**
  - Same-origin Next.js BFF proxy (`apps/web/app/api/live/[...path]/route.ts`, 14 GET allowlist, `404`/`422`/`503`, özel alan temizliği) + `apps/web/lib/live.ts` (`downsampleMinMax`, TTL önbellek, tekilleştirme, görünürlük-duyarlı polling) + `apps/web/lib/live.test.ts` (`5/5 PASS`).
  - Ortak `/live` Canlı İzleme ve Veri Kontrol Merkezi (`apps/web/app/live/*`: Türkiye haritası, 6 gerçek USGS deprem + revizyon geçmişi, 5 ayrık Open-Meteo pilot noktası 48s grafikleri + tablo, UNESCO IOC 60 katalog vs 1.425 gerçek ölçüm serisi, 30 kaynak 3-eksenli sağlık & 8-zamanlı tazelik matrisi, 7-boyutlu zamanlayıcı çalışma zamanı & edinim günlüğü).
  - Mevcut 68 afet ekranı ve Ana Harita tasarımı korunarak 7 afet modülüne kontrollü canlı bağlantılar eklendi (`EarthquakeLiveSection`, `MeteorologyLiveForecastSection`, `TsunamiLiveSeaLevelSection`, `HazardLiveReadinessBanner`).
  - Minimal geriye uyumlu salt okunur backend iyileştirmesi (`apps/api/afet360_api/live/routes.py`): `scheduler_runtime` gerçek DB lease/heartbeat özeti, `sea-level/availability` `measurement_stations` özeti ve `observations` `location_key` filtresi (`756` GET korundu, `0` yeni migration, `0 B` yeni dış transfer).
  - 8 zorunlu `LIVE_2_*` raporu + `MODEL_00_DATA_READINESS_HANDOFF.md` + `PROJECT_STATUS.md`, `AGENT_HANDOFF.md`, `FRONTEND_DESIGN_SYSTEM.md` güncellendi.
- **Doğrulama:** `tsc=0`, `eslint=0`, Vitest `75/75 PASS`, `next build` PASS, Pytest `11/11 PASS`, `ruff=0`, `mypy=0`, `14/14` FastAPI & BFF HTTP 200, canlı önizleme (`http://127.0.0.1:3184`) 9/9 rota HTTP 200, `0` pageerror, `320/390/768/1024/1440 px` `0 px` taşma.
- **Korunan Sınırlar:** `main`, PR #67/#68/#69/#70 ve tüm afet worktree'leri dokunulmadı; Wildfire Kaggle/Drive tam izole; Graphify `NOT_RUN`.
- **Sonraki Adım:** Proje sahibi görsel kabulü sonrası ayrı worktree (`AFET360-Model-00`, dal `antigravity/model00-national-data-readiness`) üzerinde **`MODEL-00`** (Genel Bilimsel Veri ve Model Yeterlilik Denetimi — [MODEL_00_DATA_READINESS_HANDOFF.md](reports/MODEL_00_DATA_READINESS_HANDOFF.md)); `main` merge yapılmadı.


## MODEL_00_NATIONAL_DATA_READINESS_AUDIT_HANDOFF (2026-12-29)

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Dal `antigravity/model00-national-data-readiness` (Worktree `AFET360-Model-00`, taban PR #71 görsel kabul checkpoint'i `363b66d21acc6d563eb42d75534d9df73d58abb4` — `f12f621` Full CI `52511986791` 19/19 PASS, `USER_VISUAL_ACCEPTED`).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `new_external_transfer_bytes=0`, `MODEL-01 NOT_STARTED`).
- **Teslimatlar:**
  - Salt okunur denetim aracı (`scripts/model00_readiness_audit.py`) + hedefli testler (`tests/integration/test_model00_readiness_audit.py`, `5/5 PASS`).
  - Makine okunabilir matrisler: `docs/reports/model_00_readiness_matrix.{json,csv}` (8 afet × `34` ayrık bilimsel ürün) ve `docs/reports/model_00_81_province_coverage.csv` (`81` il × `8` afet × `7` kapsam boyutu = `648` satır).
  - 14 zorunlu rapor: `MODEL_00_FINAL_DATA_READINESS_REPORT.md`, `MODEL_00_SCIENTIFIC_ARTIFACT_INVENTORY.md`, `MODEL_00_NATIONAL_81_PROVINCE_COVERAGE_REPORT.md`, `MODEL_00_LABEL_ADEQUACY_REPORT.md`, `MODEL_00_TEMPORAL_LEAKAGE_REPORT.md`, `MODEL_00_SPATIAL_GENERALIZATION_REPORT.md`, `MODEL_00_CROSS_HAZARD_FEATURE_MATRIX.md`, `MODEL_00_MODEL_CANDIDATE_REGISTRY.md`, `MODEL_00_VALIDATION_PROTOCOL.md`, `MODEL_00_SOURCE_LICENSE_GAP_REPORT.md`, `MODEL_00_TARGETED_ACQUISITION_PLAN.md`, `MODEL_00_COMPUTE_BUDGET_REPORT.md`, `MODEL_00_ACCEPTANCE_MATRIX.md`, `MODEL_01_IMPLEMENTATION_HANDOFF.md`.
- **Kritik Bulgular:**
  - `0 B` ek transferle hemen başlanabilir araştırma baseline'ları: **Kuraklık (`DR-P1`, 81/81 il)**, **Deprem (`EQ-P1/P2/P3`)**, **Tsunami (`TS-P1/P2`)**, **Heyelan Rize pilotu (`LS-P1`)** ve **Çığ pilot PRA (`AV-P1`)**.
  - **Orman Yangını (`WF-P1`)** `PENDING_WILDFIRE_DATASET` (WF-DATASET-R2 beklenir; Kaggle `8.189` çift izole korundu).
  - En yüksek çoklu-afet kaldıraçlı eksik ortak veri: **35 yıllık ulusal günlük ERA5 (`1,1–1,25 GiB`, 6 afete hizmet)**.
  - Diskte bağımsız yakalanan tutarsızlık: `drought_spi_national_v2_params_npz` kayıt yolu hatalı (`ARTIFACT_NOT_FOUND`), gerçek aktif dosya `era5_land_prcp_1991_2020_v2_fitted_parameters.npz` (`8,75 MiB`).
- **Korunan Sınırlar:** `apps/web/` = `0`, `apps/api/` = `0`, migration = `0`, `main` merge yapılmadı, Wildfire PR #69/Kaggle/Drive ve tüm worktree/DB'ler korundu, Graphify `NOT_RUN`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** **`MODEL-01`** ([MODEL_01_IMPLEMENTATION_HANDOFF.md](reports/MODEL_01_IMPLEMENTATION_HANDOFF.md)); onay olmadan başlatılmaz.



## MODEL_01_NATIONAL_SHARED_DATA_HANDOFF (2026-12-29)

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Dal `antigravity/model01-national-shared-data` (Worktree `AFET360-Model-01`, taban PR #72 `d890435fa91e06f42359e23f402a275be5c5b186`, Full CI `52537249978` SUCCESS).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`).
- **Teslimatlar:**
  - `scripts/model01_shared_data_prep.py` (CPU-only `<=2` thread, Peak RSS `200,15 MiB`, `12,037 sn`, boş disk `65,68 GiB`) + `tests/integration/test_model01_shared_data.py`.
  - **MODEL-01A (ERA5):** `3/3` smoke `VERIFIED_COMPLETE` (`0 B` tekrar); `0/105` ulusal tamamlandı, `1/105` (`era5_tr_tmax_1991`, CDS ID `8b078231-32d7-40c8-ab24-217fd84a32e9`) ECMWF CDS sunucusunda `RUNNING` (`MAX_CONCURRENT_CDS_REQUESTS=1`, `verify=True`, `PARTIAL / IN_PROGRESS_PROVIDER_QUEUE`). Kalan MET-3 bütçesi: `1,180 GiB` toplam / `1.023,92 MiB` `era5_core`. `3/3` pakette 13/13 QA PASS (`Tmax>=Tmin` `1.085/1.085`, `0` ihlal); `DROUGHT-2R` aylık provenance (`2a6ab492...`) izole korundu.
  - **MODEL-01B (Ulusal DEM Planı — `0 B` indirme):** `63/118` (`%53,39`) benzersiz GLO-30 paftası mevcut (`18` tam, `50` kısmi, `13` paftasız il; `4` duplicate = `120,06 MiB` fazlalık); `55` eksik pafta (`~1,44 GiB` GLO-30) için 4 bölgesel paketlik onay bekleyen plan oluşturuldu (`DSM` vs `DTM`, `EGM2008`).
  - **MODEL-01C (Referans Model Hazırlığı — `0 B` transfer, `0` yeni ML eğitimi):** `DR-P1`, `EQ-P1/P2`, `LS-P1`, `AV-P1`, `TS-P1/P2` için `16/16` aktif artifact SHA-256 doğrulandı; `WF-P1` (`PENDING_WILDFIRE_DATASET`, PR #69 / Drive / VIIRS `0 B`) tam izole korundu.
  - 9 zorunlu teslim belgesi (`MODEL_01_ERA5_ACQUISITION_REPORT.md` .. `MODEL_02_TRAINING_HANDOFF.md`) + `PROJECT_STATUS.md` & `AGENT_HANDOFF.md` güncellendi.
- **Korunan Sınırlar:** `apps/web/` = `0`, migration = `0`, `main` merge = `0`, Wildfire PR #69/Kaggle/Drive dokunulmadı, Graphify `NOT_RUN`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** ERA5 CDS `8b078231-32d7-40c8-ab24-217fd84a32e9` resume / Colab seri çekim + **`MODEL-02`** ([MODEL_02_TRAINING_HANDOFF.md](reports/MODEL_02_TRAINING_HANDOFF.md)); kullanıcı açık onayı olmadan model eğitimi veya yeni büyük veri indirmesi başlatılmaz.


## MODEL_01R_NATIONAL_SHARED_DATA_COMPLETION_HANDOFF (2026-12-30)

- **Tarih ve ajan:** 30 Aralık 2026 · Google Antigravity · Dal `antigravity/model01-national-shared-data` (Worktree `AFET360-Model-01`, PR #73 · Başlangıç HEAD `6c30d2caa5604067d4fa4d00dc45fd38a1a2435c`, Full CI `52543268338` SUCCESS).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`).
- **Teslimatlar:**
  - `scripts/model01r_national_completion.py` + `tests/integration/test_model01r_national_completion.py` (`7/7 PASS`).
  - **ERA5 Günlük Ulusal Arşiv:** `3/3` smoke (`0 B` tekrar) + **`2/105`** ulusal (`era5_tr_tmax_1991` `8b078231-...` + `era5_tr_tmin_1991` `9b960726-...`; `3.061.947 B`, `Tmax>=Tmin` `778.545/778.545` `0` ihlal) `VERIFIED_COMPLETE`; **`1/105`** `QUEUED` (`era5_tr_prcp_1991`, `27df0cb6-2b05-4001-bacf-3d27020e20d7`); `102/105` `NOT_SUBMITTED`; MET-3 defteri `78.390.210 B / 1,25 GiB`.
  - **Ulusal Copernicus DEM GLO-30:** `63/63` mevcut pafta SHA-256 doğrulandı (`4` duplicate `120,06 MiB` tekrar indirilmedi); `N37E031` smoke kapısı PASS; **`43`** yeni GLO-30 paftası (`1.716.947.903 B` / **`1,5990 GiB <= 1,6000 GiB`**, `0 B` retry, GLO-90 fallback yok) indirildi; toplam **`106 / 118` (`%89,83`)** pafta; 81 il kapsamı **`65` tam / `14` kısmi / `2` eksik** (Ardahan, Iğdır); kalan `12` `DEM-BATCH-4` paftası (`~0,50 GiB`) için kullanıcı onayı beklenir.
  - **Ortak Ulusal Arazi Özellikleri:** `106/106` pafta 6-bantlı 30 m GeoTIFF (`8,57 GiB` `.local/`, `358/424` halo, `0` kenar NoData, Peak OS RSS `1.686,46 MiB <= 2 GiB`, boş disk `47,38 GiB >= 5 GiB`, `1.883,43 sn`) + `shared_terrain_registry.json` (`8` afet, `DSM != DTM`, `EGM2008`).
  - **Wildfire `WF-DATASET-R3` & 8 Afet:** Kullanıcı Kaggle kanıtı (`227.168` örnek, `595` pos, `156.835` neg, `69.738` hariç, `439` olay grubu, `0` sızıntı, `0 B` VIIRS) `drive_files_independently_verified=false` notuyla kaydedildi; PR #69 ve LightGBM güvenlik engeli korundu.
  - **10 Zorunlu Belge:** `MODEL_01R_ERA5_COMPLETION_REPORT.md`, `MODEL_01R_NATIONAL_DEM_REPORT.md`, `MODEL_01R_TERRAIN_FEATURE_REPORT.md`, `MODEL_01R_SHARED_ARTIFACT_REGISTRY.md`, `MODEL_01R_WILDFIRE_DATASET_EVIDENCE_REPORT.md`, `MODEL_01R_EIGHT_HAZARD_READINESS_MATRIX.md`, `MODEL_01R_REMAINING_DATA_GAPS.md`, `MODEL_01R_RESOURCE_USAGE_REPORT.md`, `MODEL_01R_ACCEPTANCE_MATRIX.md`, `MODEL_02_TRAINING_HANDOFF.md`.
- **Korunan Sınırlar:** `apps/web/` = `0`, migration = `0`, `main` merge = `0`, Graphify = `NOT_RUN`, kalıcı kullanıcı DB yazımı = `0`.
- **Sonraki Adım (Kullanıcı Açık Onayıyla):** (1) Kalan `12` DEM paftası (`~0,50 GiB`) ve/veya ERA5 seri devamı (`27df0cb6-...`), (2) **`MODEL-02`** ([MODEL_02_TRAINING_HANDOFF.md](reports/MODEL_02_TRAINING_HANDOFF.md)) başlangıç onayı.


## MODEL_01R_FINAL_HANDOFF (2026-12-30)

- **Tarih ve ajan:** 30 Aralık 2026 · Google Antigravity · Dal `antigravity/model01-national-shared-data` (PR #73 · Başlangıç `e31fa066ea9d17a0703faec9717014ef3ee2fb5f`, CI `52723479698` SUCCESS).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`).
- **Ulusal DEM & Artımlı Arazi:** `8` yeni `DEM-BATCH-4` paftası (`0,3036 GiB <= 0,6000 GiB`, `0 B` retry) + `4` upstream `404` sınır paftası (`N39E044`, `N40E043`, `N40E044`, `N41E043`, GLO-90 fallback yok) → **`114 / 118` (`%96,61`)** = erişilebilir kamu GLO-30 `%100`; 81 il **`76` tam / `5` kısmi / `0` eksik**. Artımlı `20` pafta (`8` yeni + `12` etkilenen komşu halo) üretildi → `114/114` 6-bantlı 30 m yığın (`9,39 GiB` `.local/`, `396/456` halo, Peak RSS `1.687,47 MiB`, boş disk `45,25 GiB`).
- **ERA5:** `3/3` smoke + `2/105` ulusal korundu; `era5_tr_prcp_1991` (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) CDS `QUEUED`.
- **MODEL-02 Kaggle Devri:** [MODEL_01R_FINAL_REPORT.md](reports/MODEL_01R_FINAL_REPORT.md) ve [MODEL_02_KAGGLE_TRAINING_HANDOFF.md](reports/MODEL_02_KAGGLE_TRAINING_HANDOFF.md) teslim edildi; `0 B` VIIRS, `0 B` GFS, `apps/web/` = `0`, migration = `0`, main merge = `0`, Graphify = `NOT_RUN`.
- **Sonraki Adım:** Kullanıcı açık onayıyla **`MODEL-02`** (Kaggle merkezi eğitim oturumları).


## MODEL_02_MULTIHARZARD_KAGGLE_TRAINING_HANDOFF (2026-12-30)

- **Tarih ve ajan:** 30 Aralık 2026 · Google Antigravity · Dal `antigravity/model02-multihazard-kaggle-training` (Worktree `AFET360-Model-02`, taban PR #73 `b9cc592a3a1bd9937bf27bbf260658e50da1acb9`, Full CI `52729416332` SUCCESS).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `apps/web=0`, `migration=0`, `main_merge=0`, `Graphify=NOT_RUN`).
- **Teslimatlar:**
  - Güncel veri gerçekliği düzeltildi (`GLO-30 114/118`, `76/81` tam, `5/81` kısmi, `0/81` paftasız, `4` upstream `404`; `ERA5 2/105`, CDS `27df0cb6-2b05-4001-bacf-3d27020e20d7`; `VIIRS 8.189`; `WF-DATASET-R3 227.168`).
  - Merkezi eğitim motoru (`scripts/afet360_training/{contracts,security,registry,splits,metrics,engine}.py`) + deterministik kaynak paketi (`notebooks/model02/afet360_model02_source_bundle.zip`, `16.766 B`, SHA-256 `0ecb7313b4399c1616a5899a4d6bd7e69b9b4ea3d659c91e79ca023409686ab2`).
  - 8 üretim Kaggle notebook'u (`notebooks/model02/AFET360_M02_*.ipynb` + `.sha256`), varsayılan `PRECHECK_ONLY`, LightGBM güvenlik engeli, pickle-free serileştirme ve Google Drive `model_training/v1/` salt-okunur koruması.
  - 12 zorunlu `docs/reports/MODEL_02_*.md` raporu ve hedefli pytest + çevrimdışı notebook yürütme smoke testleri (`tests/integration/test_model02_training_framework.py`).
- **Sonraki Adım:** Kullanıcı tarafından Kaggle'da ilk eğitim oturumlarının (`DR-P1` ve Drive SHA-256 doğrulamalı `WF-P1`) başlatılması; bağımsız doğrulama ve kalibrasyon `MODEL-03`'te devam edecektir.

## Oturum Devri — Antigravity (MODEL-02R Real Executable Training Pipelines, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74).
- **Düzeltilen Kritik Kusur:** Önceki MODEL-02 `TRAINING_FRAMEWORK_SCAFFOLD_ONLY` olarak düzeltildi; tüm 8 notebook gerçek veri doğrulama, eğitim/simülasyon, pickle-free tam model serileştirme, zorunlu round-trip parity kontrolü ve Google Drive doğrulamalı kayıt akışına bağlandı.
- **Yeni Modüller:** `scripts/afet360_training/{drive_client,serialization,drought_trainer,wildfire_trainer,hazard_entrypoints}.py`, `notebooks/model02/requirements-kaggle-model02.txt`, `tests/integration/test_model02r_executable_pipelines.py`, `docs/reports/MODEL_02R_EXECUTABLE_PIPELINES_REPORT.md`.
- **Doğrulama:** `10/10` pytest PASS, `ruff=0`, `mypy=0` (13 kaynak dosya). Uzak Kaggle eğitimi: `NOT_RUN`.
- **Korunan Sınırlar:** `apps/web/` = 0, migration = 0, `raw_viirs_redownload_bytes = 0`, `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active = false`, `official_warning = false`, `lightgbm_blocked = true`.

## Oturum Devri — Antigravity (MODEL-02R-FINAL Real Dataset Compatibility, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74).
- **Kapsam:** 17 sütunlu gerçek WF-DATASET-R3 adaptörü (`wf_r3_adapter.py`), kanonik Drive kök çözümleyici (`resolve_archive_root_folder_id`), gerçek DR-P1 kompakt paketi (`.local/model02_packages/drp1_compact_timeseries_v1.npz`, `15.714 B`, `NATIONAL_AGGREGATE_SPI3_BASELINE`), `pyarrow==27.0.0`, fail-closed üretim `scikit-learn` koruması ve tam `.model.npz` manifest bağlantısı.
- **Doğrulama:** `14/14` pytest PASS, `ruff=0`, `mypy=0`. Uzak Kaggle eğitimi: `NOT_RUN`.


## Oturum Devri — Antigravity (MODEL-02R-WF Wildfire Pre-Training Final Verification, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74).
- **Tamamlanan DR-P1 Kaydı (Korundu):** `dr-p1-20261230T113914Z-a872cc2f` (`COMPLETED_RESEARCH_RUN`, `NATIONAL_AGGREGATE_SPI3_BASELINE`, 20/20 round-trip PASS, AR/ARIMA seçildi, Test RMSE: 1m `0.630393`, 2m `0.766904`, 3m `0.837766`, 6m `0.861767`, Persistence 4 vadede geçildi; 81 il ayrı model iddiası yok; Drive bağımsız doğrulaması yapılmadı).
- **WF-DATASET-R3 & Kaggle Düzeltmeleri:**
  - `wf_r3_adapter.py`: PR #69 (`ad8af8675e72368161779b40ad97aacc77e96655`) kanonik 44 `met_*`/`drought_*`/`veg_*`/`terrain_*` feature eşlemesi, `checkpoint_latest.json` → `checkpoint_vXXXX.json` → `batch_commit_journal` (SHA-256 + satır sayısı), `r2_*_training_split_manifest.json` fail-closed tekil çözümleme, provenance zamansal sızıntı denetimi.
  - `wildfire_trainer.py` + `metrics.py`: Validation-only eşik seçimi, confusion matrix + ECE kalibrasyon, ayrı `SPATIAL_HOLDOUT_TEST` değerlendirmesi, yetersiz sınıf fail-closed.
  - `model02_build_notebooks_and_bundle.py`: `model02_bundle_base64.txt` (SHA-256 `4f35235f248e219d69189da88c17a44b16ad4a7a52f3eed06426434a554dc599`) + ZIP (SHA-256 `3d66078bdb20e533caa9191d1e9afe1d351fc62588192749604c77b72d079911`) + `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` (SHA-256 `a5cc8db3734407748ba813d45675e3297e245b8077eada8964acc032c1346aa1`, varsayılan `PRECHECK_ONLY`, otomatik `/kaggle/input` keşfi).
- **Doğrulama:** `15/15` pytest PASS, `ruff=0`, `mypy=0`. Uzak Kaggle WF-P1 eğitimi kullanıcı onayı olmadan başlatılmadı.
- **Korunan Sınırlar:** `raw_viirs_redownload=0 B`, `apps/web/=0`, migration `0`, main merge yok, `lightgbm_blocked=true`, `forecast_active=false`, `official_warning=false`, `NOT_CALIBRATED`.

## Oturum Devri — Antigravity (MODEL-02R-WF-FIX Random Forest Serialization Parity Hotfix, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74).
- **Kök Neden (Kanıtlandı):** Gerçek Kaggle WF-P1 koşusunda (`wf-p1-20261230T121422Z-e7cf0d97`, başarısız koşu doğrulanmış model olarak kaydedilmedi) oluşan `ModelParityError` (`max_abs_diff=1.857e-02 > 1.000e-06`), scikit-learn CART ağaçlarının (`sklearn.tree._tree.DTYPE = np.float32`) tahmin sırasında girdi matrisini `float32`'ye dönüştürüp `float64` eşiklerle (`<=`) karşılaştırmasından, `ReloadedModel._predict_cart_tree`'nin ise `float64` girdi kullanmasından kaynaklanmıştır. Eşik sınırındaki `float64`/`float32` yuvarlama farkı 2–3 ağacın dal değiştirmesine yol açmıştır.
- **Kalıcı Düzeltme & HGB Denetimi:**
  - `scripts/afet360_training/serialization.py`: `extract_sklearn_cart_arrays` `input_dtype="float32"`, `missing_go_to_left` ve `classes_` pozitif indeks çözümlemesiyle güncellendi; `ReloadedModel` CART/HGB vektörize edildi; `extract_sklearn_hgb_arrays` `input_dtype="float64"` (`X_DTYPE = np.float64`), ikili sınıf ve kategorik bölünme fail-closed denetimleriyle doğrulandı. Tolerans `1e-6` ve pickle-free NPZ/JSON sözleşmesi korundu.
  - `scripts/afet360_training/wildfire_trainer.py`: Round-trip parity kontrolü `validation`, `test` ve `spatial_holdout` setlerinin tamamında `1e-6` toleransla zorunlu kılındı.
  - `scripts/afet360_training/wf_r3_adapter.py`: `embargo=0` nedeni doğrulandı (PR #69 `build_event_grouped_chronological_split` yangın sezonları arası kış boşluğunda sınır kesimi yaptığında embargo penceresine düşen satır `0` olur); bağımsız zamansal embargo sınır/boşluk saatleri (`train_to_val_gap_hours`, `val_to_test_gap_hours`) ve mekânsal holdout `grid_id` ayrımı (`spatial_leakage_count`) fail-closed eklendi.
- **Yeni Kaggle Teslimatları (Varsayılan `PRECHECK_ONLY`):**
  - `afet360_model02_source_bundle.zip` (`55.649 B`, SHA-256 `b3020fceb49713c85b264903bfe58224af404868f5b3188090a1cdfd9ecf25a4`)
  - `model02_bundle_base64.txt` (`74.202 B`, SHA-256 `9e03e037857a05f6ed771451f8f52a1247f4de3c0294e5585897dd2979bd853a`)
  - `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` (SHA-256 `859e0635347da15a54b67b70f5a50c7d83504eaacdb97b2e4c7c2c151e0cf898`)
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (16 dosya), gerçek `scikit-learn==1.6.1` ile `19/19` pytest PASS (4 WF-P1 algoritması uçtan uca dahil), Python 3.13 Linux bağımlılık çözümlemesi PASS.
- **Korunan Sınırlar:** `raw_viirs_redownload=0 B`, `WF-DATASET-R3` ve `DR-P1` korundu, başarısız WF-P1 koşusu kaydedilmedi, `apps/web/=0`, migration `0`, `lightgbm_blocked=true`, main merge yok, uzak Kaggle eğitimi başlatılmadı.


## Oturum Devri — Antigravity (MODEL-02R-EQ Gerçek Deprem Araştırma Modelleri ve WF-P1 Kaydı, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · mevcut `AFET360-Model-02` worktree'si).
- **Kaydedilen Gerçek WF-P1 Sonucu (Tekrar Çalıştırılmadı):** `wf-p1-20261230T131038Z-33e26050` (`TRAINED_RESEARCH`, `Random Forest`, `baseline_beat=true`, `ROC-AUC=0.7734459527`, `PR-AUC=0.0142799606`, `Spatial PR-AUC=0.0274498924`, `Recall=0.1951219512`, `Precision=0.0271186441`, `F1=0.0476190476`, `Brier=0.0312867590`, `ECE=0.1360290866`, `Event hit=0.197183`, `TP=16/FN=66/FP=574/TN=27244`, SHA-256 `e778c50ea8e1f45ca07db21c5d5964bf94e66f30bceb906271ac976fc22e238d`, CPU `25.837 s`, Kaggle `158.7 s`, `NOT_CALIBRATED`, Muğla pilot AOI, `Peak RSS=0` gerçek ölçüm kabul edilmedi). Gelecekteki WF iyileştirme planı kaydedildi; test seti izole korundu.
- **EQ-P1/P2 Veri & Motor Teslimatları:**
  - `scripts/model02_build_eq_package.py`: Salt okunur yerel arşiv doğrulaması (`11.026` + `43.872` + `48.934` = `103.832` snapshot üyeliği kanıtlandı; çift sayım olmadan `eq2-aegean-v1` [`11.026`] + `eq4-mugla-offshore-lowmag-v2` [`48.934`] + `6` doğrulanmış artçı kohortu) → `.local/model02_packages/eq_p1_p2_compact_catalog_v1.npz` (`881.012 B`, SHA-256 `f0f10a128392be96bac9bc2daa71195697f9968e7ed7749afeb5d294fef2520d`, hedef Drive `AFET360_Cloud_Outputs/model_training/v1/shared_data/earthquake/eq_p1_p2_compact_catalog_v1.npz`).
  - `scripts/afet360_training/earthquake_study.py` + `engine.py` (`measure_peak_rss_mib()`): Saf NumPy EQ-P1 ($M_c$, Aki–Utsu & Tinti–Mulargia $b$-değeri MLE, IID/blok bootstrap, büyüklük ailesi, mekânsal/zamansal duyarlılık, dürüst `INSUFFICIENT_SAMPLE`) + EQ-P2 (Homogeneous Poisson, Modified Omori–Utsu, Temporal ETAS, sıfır-sızıntılı kronolojik değerlendirme, alt-kritik dallanma denetimi, pickle-free round-trip `max_abs_diff=0.0`).
  - Kaggle teslimatları: `afet360_model02_source_bundle.zip` (`70.844 B`, SHA-256 `f309b5747cbaee2cf56dc700c27f45bc4fc20098b9d0b1d2290bff176dbd74b0`), `model02_bundle_base64.txt` (`94.462 B`, SHA-256 `e482a23376ba3eea6222444220ddf54175cdaa97da5d976a374e614b625cdf93`), `AFET360_M02_Earthquake_EQP12_Statistical.ipynb` (SHA-256 `fed903e76a18b5e3b9d19a69da848c61358f52d8c589a48e4c830f9a0ba1f05e`, varsayılan `PRECHECK_ONLY`).
  - Rapor: `docs/reports/MODEL_02R_EQ_REPORT.md`; Testler: `tests/integration/test_model02r_eq_statistical.py` (`21 PASS, 3 SKIPPED`, `ruff=0`, `mypy --strict=0`).
- **Korunan Sınırlar:** `new_bulk_acquisition_bytes=0 B`, `raw_viirs_redownload=0 B`, DR-P1 & WF-P1 çıktıları korundu, `apps/web/=0`, migration `0`, main merge yok, uzak Kaggle EQ-P1/P2 çalışması başlatılmadı (`NOT_RUN`), `forecast_active=false`, `official_warning=false`.


## Oturum Devri — Antigravity (MODEL-02R-EQ Haklar Denetimi ve Resmi Yerel EQ-P1/P2 Tamamlandı, 30 Aralık 2026)

- **Haklar & Bulut Aktarım Kararı:** `eq_p1_p2_compact_catalog_v1.npz` içinde `48.340 / 59.960` (`%80,6`) ISC-tercihli kayıt (`LOCAL_ISOLATED_RESEARCH_ONLY` / `LOCAL_RESEARCH_ONLY`) ve `9.072` EMSC (`CC-BY-4.0`, toplu aynalama izne tabi) bulunduğu doğrulandı. Private Google Drive ve private Kaggle'a aktarım **`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY`** olarak engellendi (`0 B` bulut aktarımı).
- **Resmi Yerel EQ-P1/P2 Çalışması:** Run ID `eq-p1-p2-20261230T140924Z-7172faa3` (`COMPLETED_RESEARCH_RUN`, `TRAINED_RESEARCH`, `STATISTICAL_BASELINE`), duvar süresi `93.187 s`, gerçek OS Peak RSS `74.941 MiB`, round-trip `PASS` (`max_abs_diff=0.0`, `allow_pickle=false`), model SHA-256 `9c352e85f24224c3a4a3206560c4c63e21c81ce9c5e7c22ee31105d81b0f9a4e`, study JSON SHA-256 `5c39733e8211e1c52f115e79569d144ca333b491d1fd80ba3988026dcf6d6373`, manifest SHA-256 `4201fcf05a6fe29683e0baf205077b452505f9317fede8f4400b44ac3e3f21cd`.
- **Korunan Sınırlar:** Mevcut `DR-P1` ve `WF-P1` modelleri ve kodları değiştirilmedi, `0 B` yeni veri indirmesi, `0 B` bulut aktarımı, `apps/web/=0`, migration `0`, main merge yok, `forecast_active=false`, `official_warning=false`, `NOT_CALIBRATED`, `as_of_eligible=false`.


## Oturum Devri — Antigravity (MODEL-02R-LS Gerçek Heyelan Duyarlılık Modeli — Rize Pilotu PU, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç `f97f2c617efbac63aa8ce9ccdff8c51ad76a3a2b`).
- **Teslimatlar:** `scripts/model02_build_ls_package.py`, `scripts/afet360_training/landslide_pu.py`, `tests/integration/test_model02r_ls_pu.py`, `docs/reports/MODEL_02R_LS_REPORT.md`.
- **Veri & Lisans Denetimi:** Tüm aktif kaynaklar açık (`CC BY 4.0` Zenodo `15017591`, SoilGrids 2.0, Open-Meteo ERA5; Copernicus DEM GLO-30). `4.430` benzersiz yamaç birimi, `1.204` kesişen benzersiz heyelan poligonu (`112` çoklu-birim), `43` pozitif + `4.387` etiketsiz (`negative_label_count=0`), `29` özellik (`21` arazi `%100`, `8` SoilGrids `%79,77`).
- **Resmi Yerel CPU Çalışması:** Run ID `ls-p1-20261230T143047Z-b8db2e14`, `61.406 s`, Peak RSS `59.875 MiB <= 2 GiB`, `<=2` CPU thread. 5-katlı `5 km` mekânsal blok CV (`landslide_geometry_leakage=0`, ayrı holdout `INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`), 4/4 model round-trip `PASS` (`0.0`, `allow_pickle=false`), seçilen `pu_random_forest` (SHA-256 `ed92a77667813373c08581a531963c710ddd60ef832f2a2b63e0928e13a1198e`).
- **Korunan Sınırlar:** `DR-P1`, `WF-P1` ve `EQ-P1/P2` korundu; `0 B` yeni veri/VIIRS/DEM indirmesi; `apps/web/=0`; migration `0`; main merge yok; ulusal yeterlilik iddia edilmedi; `forecast_active=false`, `official_warning=false`, `NOT_CALIBRATED`, `lightgbm_blocked=true`.


## Oturum Devri — Antigravity (MODEL-02R-TS Gerçek Tsunami Fiziksel Modelleme ve Doğrulama, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç `19c2390aca2ac620614363deaef1cd3eeb1e5a59`).
- **Teslimatlar:** `scripts/afet360_training/tsunami_physical.py`, `tests/integration/test_model02r_ts_physical.py`, `docs/reports/MODEL_02R_TS_REPORT.md`, `scripts/afet360_training/registry.py` (LS-P1 5-pozitif-blok / yetersiz mekânsal holdout sınırlaması kaydedildi).
- **Resmi Yerel CPU Çalışması:** Run ID `ts-p1-p2-20261230T144814Z-9ab282d7` (`PHYSICAL_MODEL_RESEARCH_ARTIFACT`, ML değil), `5.437 s`, Peak RSS `100.973 MiB <= 2 GiB`, `<= 2` CPU thread. `5/5` Okada analitik benchmark, `7/8` TS-4 sayısal benchmark, `0.0` bağıl kütle hatası, `%72,84` sponge sönümlemesi, gerçek GEBCO 2020 MSL üzerinde `4/4` tarihsel senaryo `CONVERGED_STABLE` (`CFL_max = 0.4085`), NPZ SHA-256 `faa0241360823c65252c4965b7fae96ad6f72413607203ebf19155247b72e757`.
- **Korunan Sınırlar:** Önceki 4 afet (`DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`) korundu; `TS-P3` inundation engeli korundu; `0 B` yeni veri/DEM indirmesi; `apps/web/=0`; migration `0`; main merge yok; `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `official_tsunami_warning=false`, `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`.


## Oturum Devri — Antigravity (MODEL-02R-AV Gerçek Çığ Topografik Duyarlılık ve Fiziksel Senaryo Araştırması, 30 Aralık 2026)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç `52ed969099d756a8c5f76d96934d84a14e895dec`).
- **Teslimatlar:** `scripts/afet360_training/avalanche_physical.py`, `scripts/afet360_training/__init__.py`, `scripts/afet360_training/tsunami_physical.py` (8. nonlineer ıslanma/kuruma benchmark'ı `NOT_APPLICABLE_OUT_OF_LINEAR_SCOPE`), `tests/integration/test_model02r_av_physical.py`, `docs/reports/MODEL_02R_AV_REPORT.md`.
- **Resmi Yerel CPU Çalışması:** Run ID `av-p1-20261230T151535Z-c47a86ca` (`PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT`, ML değil), `0.719 s`, Peak RSS `96.777 MiB <= 2 GiB`, `<= 2` CPU thread. `6/6` AV-4R..AV-8R arşivi SHA-256 doğrulandı; `643` PRA (`535` tam iç + `108` sınır sansürlü), `6/6` pilot GeoTIFF eşik duyarlılığı (`score >= 0.50` `Jaccard=1.0`), `4` AV-6R V2 senaryosu kesin monoton (`7.9095 < 17.6066 < 28.5739 < 34.1024 km²`, `0` ihlal, `DYNAMIC_SOLVER_NOT_RUN`), NPZ round-trip `0.0` (`allow_pickle=false`), NPZ SHA-256 `ca6da114c6e92556df284fd42a0be838c236dc899b1b416f0e937a5c4e55c727`.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (17 dosya), `pytest` `31 PASS, 3 SKIPPED`.
- **Korunan Sınırlar:** Önceki 5 afet (`DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1/P2`) korundu; `AV-P2/P3/P4` ve `TS-P3` engelleri korundu; `0 B` yeni DEM/harici/VIIRS indirmesi ve `0 B` bulut aktarımı; `apps/web/=0`; migration `0`; main merge yok; `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `official_avalanche_warning=false`, `validated_runout_prediction=false`, `official_avalanche_hazard_zone=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`.


## Oturum Devri — Antigravity (MODEL-02R-MET Ulusal ERA5 Tamamlama ve Ayrıştırılmış İstasyon Pilotu, 1 Ocak 2027)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç `213dfd5dd44eb1731ec27e0e46fe2a70abfbfd4a`).
- **Gerçek ERA5 İlerlemesi:** `era5_tr_prcp_1991` (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) indirildi ve **`VERIFIED_COMPLETE`** (`1.143.141 B`, SHA-256 `f66d21cfb0fa1da9dba33a81d6447d202fd10e81405e41d0ff07e641d685bf72`) → **`3/105`** ulusal paket tam (1991 tam) + `3/3` smoke (`6/6` NetCDF QA PASS). `era5_tr_tmax_1992` gönderildi ve **`QUEUED`** (`a0481472-0bab-40ed-890d-50aa2a7edd5e`); `101/105` `NOT_SUBMITTED`. ERA5 defteri: `4.287.271 B / 1.073.741.824 B` (`%0,40`).
- **Ulusal `MET-P1` & Ayrıştırılmış Pilot:** Ulusal `MET-P1` kapısı **`NOT_READY` (`allowed_to_train=false`)** olarak korundu (`registry.py`). Ayrıştırılmış 6-istasyonlu GHCN pilot çalışması (`scripts/afet360_training/meteorology_study.py`, run `met-station-pilot-20270101T120906Z-e733eb82`, `15.219 s`, Peak RSS `162.547 MiB`, round-trip `0.0`, NPZ SHA-256 `5c897e0a3b5b88d0e535ca60f631b224c6330ae0eb70e5f73881e2001d7094c0`) tamamlandı.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (18 dosya), `pytest` `35 PASS, 3 SKIPPED`. Rapor: `docs/reports/MODEL_02R_MET_REPORT.md`.
- **Korunan Sınırlar:** Önceki 6 afet korundu; `apps/web/=0`; migration `0`; main merge yok; yeni ham VIIRS/DEM/GFS `0 B`; `lightgbm_blocked=true`; `forecast_active=false`; `official_warning=false`; `NOT_CALIBRATED`; `reanalysis_is_operational_nwp=false`.


## Oturum Devri — Antigravity (MODEL-02R-FL + MET-RESUME + SECURITY-FIX, 1 Ocak 2027)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç `12f020cd54397f49fa8a13c872cab2fd88726ae6`).
- **Güvenlik Düzeltmesi:** `GHSA-2xrw-5p2q-h55j` (`js-yaml@4.3.2 → 4.3.3`, `high`, `devDependency`) yalnızca `pnpm-lock.yaml` güncellenerek (`+4/-4` satır) giderildi; `pnpm audit` `0` zafiyet; `apps/web/=0`, `package.json=0`.
- **ERA5 Resume:** `era5_tr_tmax_1992` (`a0481472-0bab-40ed-890d-50aa2a7edd5e`) **`VERIFIED_COMPLETE`** (`4/105` tam, `0` kuyrukta, `101` gönderilmemiş). `scripts/meteorology_era5_acquisition.py`'ye tek-işçi kilidi, atomik checkpoint, üstel geri çekilme ve güvenli `stop` destekli `run-loop` eklendi.
- **Sel/Taşkın (`FL`):** `FL-P1..P4` kesin **`OPERATIONAL_BLOCKED`** korundu (`5/5` FL-3R kriteri FAIL, `61` DFO lisans engelli, `0` negatif, `0` DSİ/GloFAS). Ayrıştırılmış fiziksel morfometrik araştırma (`scripts/afet360_training/flood_hydrology.py`, run `fl-hydro-research-20270101T122412Z-e6710f25`, `0.328 s`, Peak RSS `50.094 MiB`, round-trip `0.0`, NPZ SHA-256 `3f473626bdaa3c67ffa3c01909b28c148ae28899e1f823e6c625c42acea09608`) tamamlandı.
- **Raporlar:** `docs/reports/MODEL_02_SECURITY_FIX_REPORT.md`, `docs/reports/MODEL_02_MET_ACQUISITION_RESUME_GUIDE.md`, `docs/reports/MODEL_02R_FL_REPORT.md` (8-afet matrisi + yeni veri ihtiyaç listesi dahil).
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (19 dosya), `pytest` `39 PASS, 3 SKIPPED`, `pnpm audit=0`, frontend lint/typecheck/vitest/build PASS.
- **Korunan Sınırlar:** Önceki 7 afet korundu; `apps/web/=0`; migration `0`; main merge yok; yeni ham VIIRS/DEM/GFS `0 B`; `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`.


## Oturum Devri — Antigravity (MODEL-03A Kapanış Envanteri, Ulusal Genişleme & Kabul Planı, 1 Ocak 2027)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · `d16cec73ab0fbe03b154ee73b9cdb85b8285c541` hotfix üzeri).
- **Teslim Edilen 6 Plan/Envanter Belgesi (`docs/reports/`):** `MODEL_02_FINAL_RESEARCH_INVENTORY.md`, `MODEL_03_NATIONAL_EXPANSION_PLAN.md`, `MODEL_03_DATA_ACQUISITION_MATRIX.md`, `MODEL_03_MODEL_IMPROVEMENT_PLAN.md`, `MODEL_03_SCIENTIFIC_ACCEPTANCE_GATES.md`, `MODEL_03_RESOURCE_BUDGET.md`.
- **ERA5 İzolasyonu (Salt Okunur):** `4/105 VERIFIED_COMPLETE`, `1/105 QUEUED` (`era5_tr_tmin_1992`), `100/105 NOT_SUBMITTED`, `lease=True`. Aktif kullanıcı `run-loop` sürecine dokunulmadı.
- **Korunan Sınırlar:** Mevcut 8 afet araştırma çıktısı korundu; yeni eğitim veya yeni büyük veri edinimi başlatılmadı (`0 B`); `apps/web/=0`; migration `0`; main merge yok; `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`.
- **Sonraki Adım (Kullanıcı Onayıyla):** En yüksek `0 B` getirili adım olan `DR-P2` (81 il + 115 havza ayrı SPI/SPEI/SSMI/SRI zaman serisi, train-only refit + embargo) veya `WF-P1R` (mevcut veriyle kalibrasyon + dengesizlik + olay-bazlı değerlendirme) yahut P1 açık veri edinimlerinden birinin (`M03-DATA-02..04`) onayı.


## Oturum Devri — Antigravity (MODEL-03B Ulusal Kuraklık `DR-P2` 81 İl + 115 Havza Eğitimi, 1 Ocak 2027)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · `a884ce702f405da58cb1e544f9c27d7800501144` üzeri).
- **Teslimatlar:** `scripts/afet360_training/drought_national.py`, `tests/integration/test_model03b_drought_national.py` ve 7 `MODEL_03B_DROUGHT_*.md` raporu.
- **Resmi Yerel CPU Çalışması:** Run ID `dr-p2-national-20270101T131420Z-4c277c3f`, `144.125 s`, Peak RSS `392.855 MiB <= 2 GiB`, `<= 2` CPU thread, `0 B` yeni indirme. `81/81` il + `115/115` havza (`196` birim) × `7` ürün × `4` vade (`28` paket): `22/28` `TRAINED_RESEARCH`, `6/28` dürüst `BASELINE_NOT_BEATEN` (`SPI-6 L1/L2`, `SPI-12 L1..L6`), rolling-origin backtesting `10/10` PASS, pickle-free NPZ round-trip `0.0`, model SHA-256 `bbaf477fa8b21e69061e92cd3e3fa2531793f9c5d8fc106ff80ffa60f846b940`.
- **Korunan Sınırlar:** `DR-P1`, diğer 7 afet ve aktif kullanıcı ERA5 `run-loop` süreci korundu; `apps/web/=0`; migration `0`; main merge yok; `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`.


## Oturum Devri — Antigravity (MODEL-03C Orman Yangını `WF-P1R` Kalibrasyon & Kaggle Hazırlığı, 1 Ocak 2027)

- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · `8b015431d2e4447b1b40e73c39ba85e3b372920f` üzeri).
- **Teslimatlar:** `scripts/afet360_training/wildfire_p1r.py`, `notebooks/model02/AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` (SHA-256 `05ca90aceabe54ad83117656d01db377a4766c547bd4ebe2d682b1dec45636f7`, varsayılan `PRECHECK_ONLY`), güncel `afet360_model02_source_bundle.zip` (`140.615 B`, SHA-256 `5b68ea194acbe86b4c37c7a45e30ff0ec908fe5d24865ad94fa8e3fb2c4fc80d`) + `model02_bundle_base64.txt` (`187.490 B`, SHA-256 `9961105f19a75ea4e9f05b46fa4c31845ad5108288b7e9d461901b5c498dbd43`), `tests/integration/test_model03c_wildfire_p1r.py` (`4/4 PASS`) ve 6 `MODEL_03C_WILDFIRE_*.md` raporu.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (`21` dosya), `pytest` PASS. Uzak Kaggle `WF-P1R` eğitimi kullanıcı onayı olmadan başlatılmadı.
- **Korunan Sınırlar:** `WF-P1`, `DR-P1`, `DR-P2`, diğer tüm afetler ve aktif ERA5 `run-loop` korundu; `0 B` yeni indirme / ham VIIRS; `apps/web/=0`; migration `0`; main merge yok; `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`.


## MODEL_03D_FLOOD_DATA_AND_READINESS_HANDOFF (2027-01-01)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `5e37b45` checkpoint'inden devam).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** (`FL3-ADEQ-01..05` 5/5 ulusal FAIL) · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`.
- **Tamamlanan Kapsam:**
  - `scripts/afet360_training/flood_data_acquisition.py`, `scripts/model03d_flood_acquisition.py`, `tests/integration/test_model03d_flood_acquisition.py` ve 8 adet `docs/reports/MODEL_03D_*.md` raporu üretildi.
  - Gerçek sınırlı edinim (`24,0952 MiB <= 50 MiB`; ilk smoke `1,7676 MiB <= 10 MiB`; `0 B` VIIRS/DEM/GFS; Peak OS RSS `72,5 MiB`, `<= 2` CPU thread): EWDS `cems-glofas-historical` (`HTTP 403` politika kabulü gerekli → `https://ewds.climate.copernicus.eu/licences/terms-of-use-cems`), Open-Meteo GloFAS v4 (`1997–2025`, 4 FL-1 pilotu, `glofas_v4_pilot_smoke.npz`), CEMS `EMSR868` `AOI01` + `AOI02` açık vektör paketleri (`783` taşkın poligonu, `1.637,73 km²` doğrulanmış AOI).
  - Ayrıştırılmış GloFAS pilot araştırma çıktısı: `fl-glofas-pilot-20270101T142303Z-bbe564f4` (`6/8` baseline beat, `2/8` `BASELINE_NOT_BEATEN`, pickle-free NPZ parity `0.0`).
- **Korunan Sınırlar:** Aktif PowerShell ERA5 `run-loop`, aktif Kaggle `WF-P1R`, önceki 8 afet araştırma çıktısı + `DR-P2`, `0` frontend / `0` migration değişikliği ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı Kararı:** (1) EWDS Terms of Use rev. 11 kabulü ile `M03D-NAT-01` ulusal GloFAS v5.0 edinim onayı, (2) DSİ/AFAD/MGM kurumsal veri erişim protokolleri, (3) aktif Kaggle `WF-P1R` ve ERA5 `run-loop` sonuçlarının kaydı.


## MODEL_03C_HOTFIX_02_HANDOFF (2027-01-01)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `777b3e2` `MODEL-03D` checkpoint'i korunarak).
- **Tamamlanan Düzeltmeler:**
  - `scripts/afet360_training/wildfire_p1r.py`: Per-fold OOF preprocessing/prior izolasyonu, aday başına tek nihai fit, tam pickle-free model+kalibratör NPZ serileştirmesi, `VAL`/`TEST`/`SPATIAL_HOLDOUT` uçtan uca ham-girdi→kalibre-tahmin paritesi (`<= 1e-6`), tutarlı Validation Brier Score seçimi, üretimde eksik `scikit-learn` fail-closed.
  - `scripts/model02_build_notebooks_and_bundle.py`: `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` kanonik `ml_dataset/v1/{batches,reports,checkpoints}` + `resolve_unique_child` + tam `adapt_wf_r3_records` + gerçek split maskeleri + `upload_file_verified(..., verify_readback=True)` ile güncellendi; bundle ZIP (`158.848 B`), Base64 (`211.802 B`) ve `.sha256` dosyaları yeniden üretildi.
  - Temiz Python `3.13.18` (`afet360_api` olmadan) ortamında gerçek 4 notebook hücresi `TRAINING_APPROVED` modunda uçtan uca geçti (`roundtrip_max_abs_diff=0.0`, `34` dosya readback doğrulamalı upload).
- **Korunan Sınırlar:** `MODEL-03D`, aktif ERA5 `run-loop`, `WF-P1` ve önceki modeller, `0 B` yeni veri indirmesi, `0` frontend / `0` migration değişikliği, `LightGBM` engeli, `PRECHECK_ONLY` varsayılanı ve `main` merge yasağı korundu.


## MODEL_03DR_FLOOD_READINESS_HANDOFF (2027-01-01)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `8230b39` checkpoint'inden devam).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** · **`0 B`** yeni harici indirme · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`.
- **Teslimatlar:** `scripts/afet360_training/flood_readiness_expansion.py`, `tests/integration/test_model03dr_flood_readiness.py` ve 7 adet `docs/reports/MODEL_03DR_*.md` raporu (`EWDS_SETUP_GUIDE_TR` dahil). `fl-glofas-03dr-20270101T152854Z-2d2109c7` (`4` pilot × `5` model × `1/3/7g`, `11/12` referans üstünlüğü, `RMSE/MAE/NSE/KGE/P95`, `2.27e-13` parite, `165,03 MiB` RSS).
- **Korunan Sınırlar:** Aktif ERA5 `run-loop`/`~/.cdsapirc`, Kaggle `WF-P1R` paketleri, önceki modeller, `0` frontend / `0` migration ve `main` merge yasağı eksiksiz korundu.
- **Sonraki Kullanıcı Adımları:** (1) EWDS Terms of Use rev. 11 + `cems-glofas-historical` lisans kabulü ve ayrı `~/.ewdsapirc` kurulumu (`docs/reports/MODEL_03DR_EWDS_SETUP_GUIDE_TR.md`), (2) `M03DR-ACQ-01..05` ulusal veri edinimi için ayrı onay, (3) aktif Kaggle `WF-P1R` ve ERA5 `run-loop` sonuçlarının kaydı.


## MODEL_03D_ACQ01_AND_WFP1R_RECORD_HANDOFF (2027-01-01)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `657fe4c` checkpoint'inden devam).
- **Durum:** **`SMOKE_VERIFIED_NATIONAL_PAUSED_BUDGET_GATE`** (`1/1` EWDS smoke `VERIFIED_COMPLETE`, `0/46` ulusal yıllık paket `NOT_SUBMITTED`; toplam transfer `2,0247 MiB <= 300 MiB`; `FL-P1..P4` **`OPERATIONAL_BLOCKED`**).
- **Teslimatlar:** `scripts/afet360_training/ewds_glofas_acquisition.py`, `scripts/flood_glofas_ewds_acquisition.py`, `tests/integration/test_model03d_acq01_ewds.py`, 7 adet `docs/reports/MODEL_03D_ACQ01_*.md` raporu ve `WF-P1R` gerçek Kaggle sonucu (`wf-p1r-20270101T152426Z-48e16fb2`) envanter kaydı.
- **Korunan Sınırlar:** Aktif ERA5 `run-loop`/`.cdsapirc`, önceki modeller ve Kaggle artifact'ları, `0 B` VIIRS/DEM/GFS, `0` frontend / `0` migration, `LightGBM` engeli, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `validated_inundation_prediction=false` ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı Kararı:** 46 yıllık (`1980–2025`) GloFAS v5 ulusal arşivi için `~1,07 GiB` (`1,20 GiB` tavan) bütçe onayı veya `<= 300 MiB` (`2014–2025`, `12` yıl) kapsam seçimi.


## MODEL_03D_ACQ02_NATIONAL_GLOFAS_HANDOFF (2027-01-01)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `583b7c5` checkpoint'inden devam).
- **Durum:** **`INCOMPLETE`** (`smoke_2024_07` `VERIFIED_COMPLETE` `2,0247 MiB`; `glofas_v5_tr_dis24_1980` `RUNNING` Request ID `ca2c674c-1bab-4d03-9ca0-75cc2c41f90d`; `45/46` yıllık paket `NOT_SUBMITTED`; bütçe `1,20 GiB` audit kayıtlı; `lease_active=false`).
- **Teslimatlar:** Güncellenen `ewds_glofas_acquisition.py`, `flood_glofas_ewds_acquisition.py` (`run-loop`, `status`, `stop`, `resume`, `verify`), genişletilmiş `test_model03d_acq01_ewds.py` ve 4 adet `docs/reports/MODEL_03D_ACQ02_*.md` raporu.
- **Korunan Sınırlar:** Aktif ERA5 `run-loop` (PID `34732`), `.cdsapirc`, önceki modeller ve Kaggle `WF-P1R` artifact'ları, `0 B` VIIRS/DEM/GFS/Sentinel-1, `0` frontend / `0` migration, `FL-P1..P4` `OPERATIONAL_BLOCKED` ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı İşlemi:** Ayrı PowerShell 5.1 penceresinde `MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md` içindeki `resume`/`run-loop` komutunu başlatmak ve `46/46` tamamlandığında `verify` çalıştırmak.


## MODEL_03E_LANDSLIDE_READINESS_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `2892f82` checkpoint'inden devam).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `national_81_province_landslide_readiness=False` · **`0 B`** yeni harici indirme · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `lightgbm_blocked=true`.
- **Teslimatlar:** `scripts/afet360_training/landslide_national_readiness.py`, `tests/integration/test_model03e_landslide_readiness.py` ve 8 adet `docs/reports/MODEL_03E_*.md` raporu. `LS-P1R` (`ls-p1r-20270102T104357Z-0541bede`) ayrı `models/landslide_p1r/` altına kaydedildi (`pu_bagging_rf` Pooled AUC `0,7808`, `pu_logistic_regression` CV AUC `0,6995`, parite `5.55e-16`, `127,67 MiB` RSS).
- **Korunan Sınırlar:** Aktif ERA5 ve EWDS GloFAS süreçleri, önceki `LS-P1` ve tüm diğer afet modelleri, `0` frontend / `0` migration ve `main` merge yasağı eksiksiz korundu.
- **Sonraki Kullanıcı Seçenekleri:** `MODEL_03E_DATA_ACQUISITION_PLAN.md` içindeki `M03E-ACQ-01` (açık çok-bölgesel akademik envanterler, `20–60 MiB`), `M03E-ACQ-03` (80 il SoilGrids, `80–160 MiB`) ve kısıtlı MTA/AFAD protokolleri için onay.


## MODEL_03E_ACQ01_MULTI_REGION_LANDSLIDE_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `ecd4c74` checkpoint'inden devam).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `training_executed = False` · `national_operational_readiness = False` · `cloud_upload_performed = False` · `NOT_CALIBRATED` · `forecast_active = false` · `official_warning = false` · `lightgbm_blocked = true`.
- **Tamamlanan Gerçek Edinim (`22,0812 MiB <= 60 MiB`; Pilot `0,0701 MiB <= 5 MiB`; `0 B` VIIRS/DEM/GFS/SoilGrids/Sentinel; Peak OS RSS `89,895 MiB`, `148,375 s`):**
  - `Zenodo 25707955` (`CC-BY-4.0`, Görüm vd. 2026): `TR_subbasins_1991_2020.shp` (`1.870` `L_b > 0` aktif alt-havza, `8.265` kayıt `1991–2020`, `81` il, `7` bölge, `1.858` `5 km` blok; `SUBBASIN_ANNUAL_AGGREGATED_RECORD`; `4.603` `L_b=0` `UNLABELED`).
  - `Zenodo 20532878` (`CC-BY-4.0`, 2026): `9.571` doğrulanmış 2023 Kahramanmaraş sismik heyelan poligonu (`10` il, `4` bölge, `389` `5 km` blok; `VERIFIED_LANDSLIDE_POLYGON`) + GD çalışma alanı `14` sınıflı açık litoloji.
  - `4/4` MD5 ve SHA-256 doğrulandı; lisanssız (`Zenodo 18532071`) ve kısıtlı (`MTA/AFAD/MGM`) kaynaklar fail-closed hariç tutuldu.
- **Teslimatlar:** `scripts/afet360_training/landslide_multi_region_acquisition.py`, `tests/integration/test_model03e_acq01_landslide.py`, `.local/research/landslide/model03e_acq01/processed/{source_manifest,event_manifest,data_readiness_report}.json` ve 8 adet `docs/reports/MODEL_03E_ACQ01_*.md` raporu.
- **Korunan Sınırlar:** Aktif ERA5 (`run-loop`) ve EWDS GloFAS v5 süreçleri, önceki `LS-P1` / `LS-P1R` ve diğer 7 afet modeli, `0` frontend / `0` migration ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı Kararı:** (1) `0 B` yeni indirmeyle `1991–2020` alt-havza PU araştırma modeli (Seçenek A), veya (2) `M03E-ACQ-03` (`80–160 MiB`, `80` il SoilGrids) onayı.


## MODEL_03E_ACQ03_NATIONAL_SOILGRIDS_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `84b65bb` checkpoint'inden devam).
- **Durum:** **`COMPLETE_81_PROVINCES_12_LAYERS_250M`** (Ulusal Toprak Arşivi) · `training_executed = False` · `cloud_upload_performed = False` · `NOT_CALIBRATED` · `forecast_active = false` · `official_warning = false` · `lightgbm_blocked = true`.
- **Tamamlanan Gerçek Edinim (`158,9796 MiB <= 160 MiB`; Pilot `1,8158 MiB <= 10 MiB`; `0 B` VIIRS/DEM/GFS/Sentinel; Peak OS RSS `226,258 MiB`, `579,469 s`):**
  - Mevcut Rize SoilGrids `24/24` GeoTIFF SHA-256 doğrulandı (`0 B` tekrar indirme).
  - Kahramanmaraş pilotu (`12` GeoTIFF, `1,8158 MiB`, `12/12 PASS`, tekstür toplamı `%100,00`) + Ulusal Türkiye native `250 m` IGH (`34` kara paftası × `12` katman = `408` GeoTIFF; toplam `420/420` başarılı, `0` hata; `clay`, `sand`, `silt`, `bdod`, `soc`, `cfvo` × `0-5cm`, `30-60cm`).
  - `bdod > 0` kanonik toprak maskesiyle **`81/81` il** ve **`139/239` L6 havza** (`%100` Türkiye içi çekirdek havzalar) toprak özellikleri üretildi; `250 m` çözünürlük ve `soil_depth != bedrock_depth` sınırı korundu.
- **Teslimatlar:** `scripts/afet360_training/soilgrids_national_acquisition.py`, `tests/integration/test_model03e_acq03_soilgrids.py`, `.local/research/soil/model03e_acq03/processed/*.json` ve 8 adet `docs/reports/MODEL_03E_ACQ03_*.md` raporu.
- **Korunan Sınırlar:** Aktif ERA5 (`run-loop`) ve EWDS GloFAS v5 süreçleri, önceki `LS-P1`/`LS-P1R` ve diğer 7 afet modeli, `0` frontend / `0` migration ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı Kararı:** `0 B` yeni harici indirmeyle `114/118` DEM + `81/81` SoilGrids 2.0 (`12` katman) + `1991–2020` alt-havza envanteri üzerinde ulusal alt-havza PU heyelan duyarlılık araştırması başlatma onayı.


## MODEL_03D_ACQ02R_EWDS_403_RECOVERY_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `5430b81` checkpoint'inden devam).
- **Durum:** **`FAIL_CLOSED_2005_PERSISTENT_403_AWAITING_RESUBMIT_APPROVAL`** (`25/46` yıllık paket `1980–2004` + `smoke_2024_07` `VERIFIED_COMPLETE` korundu; `635,1332 MiB` / `1,20 GiB`; `lease_active = false`; `21/46` kalan paket).
- **Kök Neden:** EWDS auth ve `/results` `HTTP 200`; `object-store.os-api.cci2.ecmwf.int` (`Ceph Object Gateway`, `cci2-prod-cache-1`) `2005` işi (`558df7d5-e612-4ec3-b55e-18933d248d7b`) için kalıcı `HTTP 403 AccessDenied` döndürüyor.
- **Teslimatlar:** `ewds_glofas_acquisition.py` (sınırlı 403/429/5xx recovery, `Retry-After`, token izolasyonu, kısmi transfer byte muhasebesi, fail-closed `EwdsAssetDownloadError`), `flood_glofas_ewds_acquisition.py`, `tests/integration/test_model03d_acq02r_ewds_recovery.py`, `docs/reports/MODEL_03D_ACQ02R_EWDS_403_RECOVERY_REPORT.md` ve güncellenmiş `MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md`.
- **Korunan Sınırlar:** Aktif ERA5 süreci, `.cdsapirc`/`.ewdsapirc`, `MODEL-03E-ACQ-03` SoilGrids arşivi, `25/46` tamamlanmış GloFAS paketi, önceki tüm afet modelleri, `0` frontend / `0` migration ve `main` merge yasağı korundu.
- **Sonraki Kullanıcı Kararı:** Kalıcı `403` veren `glofas_v5_tr_dis24_2005` için mevcut `request_id`'nin audit kaydıyla sıfırlanıp taze EWDS isteği gönderilmesi onayı.


## MODEL_03D_ACQ02R2_AUTHORIZED_2005_RECOVERY_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `072d728` checkpoint'inden devam).
- **Durum:** **`FAIL_CLOSED_2005_CADS_CACHE_HIT_403`** (`25/46` yıllık paket `1980–2004` + `smoke_2024_07` `VERIFIED_COMPLETE`; `635,1332 MiB` / `1,20 GiB`; kalan `21/46` paket; `lease_active = false`).
- **Gerçek Yürütme:** `authorize_packet_resubmit` ile eski `558df7d5-e612-4ec3-b55e-18933d248d7b` immutable audit log'a alındı; tek onaylı yeni istek `c5c7defa-1197-41f7-bb74-b7bc22c23d4b` gönderildi; `1` saniyede ECMWF CADS cache-hit ile `SUCCESSFUL` olup `3/3` denemede aynı `HTTP 403` (`PERSISTENT_ASSET_403`) verdi ve fail-closed durdu (`EXIT_CODE=2`, `failed_bytes=0`).
- **Teslimatlar:** `authorize_packet_resubmit` (`ewds_glofas_acquisition.py`), `resubmit-packet` (`flood_glofas_ewds_acquisition.py`), genişletilmiş `test_model03d_acq02r_ewds_recovery.py` (`10/10 PASS`), `docs/reports/MODEL_03D_ACQ02R2_REQUEST_RECOVERY_REPORT.md` ve güncel `MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md`.
- **Sonraki Kullanıcı Kararı:** (A) `2005` için yarı-yıllık `H1/H2` taze CADS önbellek anahtarı ile `365` günlük birleştirme onayı, veya (B) `--skip-blocked` ile `2006–2025` devamı onayı.


## MODEL_03D_ACQ02R3_HALF_YEAR_RECOVERY_HANDOFF (2027-01-02)

- **Ajan / Dal / PR:** Google Antigravity · `antigravity/model02-multihazard-kaggle-training` (PR #74 · `999fadb` checkpoint'inden devam).
- **Durum:** **`26 / 46 VERIFIED_COMPLETE`** (`1980–2005` kesintisiz tamamlandı; `2006–2025` `20` paket `NOT_SUBMITTED`; kümülatif `662,1981 MiB` / `1,20 GiB`, kalan `566,6019 MiB`; `lease_active = false`).
- **Gerçek Yürütme:** `glofas_v5_tr_dis24_2005_h1` (`d0d6e773...`, `181`g, `15.794.901 B`) ve `h2` (`e1d9b434...`, `184`g, `12.584.713 B`) sırayla indirilip doğrulandı; `merge_glofas_half_year_zips` ile `365` günlük kanonik `2005` (`d9667d66...`, `qa_passed = True`, `0 B` ek transfer) oluşturuldu.
- **Teslimatlar:** `ewds_glofas_acquisition.py` (`register_half_year_recovery_packets`, `merge_glofas_half_year_zips`, `merge_half_year_packets_to_canonical_year`), `tests/integration/test_model03d_acq02r3_half_year_recovery.py`, `docs/reports/MODEL_03D_ACQ02R3_HALF_YEAR_RECOVERY_REPORT.md` ve güncellenmiş `MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md`.
- **Sonraki Kullanıcı İşlemi:** Ayrı PowerShell 5.1 penceresinde `resume --max-packets 20` komutuyla `2006–2025` paketlerini tamamlamak ve `46/46` sonunda `verify` çalıştırmak.
