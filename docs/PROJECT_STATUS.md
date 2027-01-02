# Proje durumu



GÃ¼ncelleme 16 AralÄ±k 2026.



| Faz | Durum | AÃ§Ä±klama |

| --- | --- | --- |

| Phase 0 | CLOSED | KullanÄ±cÄ± 24 KasÄ±m 2026'da Phase 0'Ä± ACCEPTED olarak onayladÄ±. Kabul kaydedilerek kapatÄ±ldÄ±. |

| Phase 0B | CLOSED | KullanÄ±cÄ± 24 KasÄ±m 2026 tarihinde ACCEPTED olarak onayladÄ±. Python, Node, pnpm, uv, Graphify, WSL 2 ve Docker doÄŸrulandÄ±. Yerel Linux daemon ve hello-world smoke geÃ§ti. |

| Phase 1A | CLOSED | Teknik ve fonksiyonel ACCEPTED. KullanÄ±cÄ±nÄ±n manuel QA sonucu 7/7 PASS. Ä°lk yerel checkpoint `6f209f6777da` kaydedildi. |

| Phase 1A-R | CLOSED | 24 KasÄ±m 2026 tarihinde ACCEPTED. MuÄŸla, 10/5 km, 24/48/72 saat, H1/H2/H3/H5 Ã¶nceliÄŸi ve H4/H6 koÅŸullu kapsam onaylandÄ±. |

| Phase 1B | CLOSED | 24 KasÄ±m 2026 tarihinde kullanÄ±cÄ± teknik kapsamÄ± ACCEPTED olarak onayladÄ±. |

| Phase 1C | CLOSED | 24 KasÄ±m 2026â€™da kabul koÅŸullarÄ± doÄŸrulandÄ± ve ACCEPTED olarak kaydedildi. |

| Phase 1D | CLOSED | 24 KasÄ±m 2026â€™da yerel kalite kayÄ±tlarÄ± doÄŸrulandÄ± ve ACCEPTED olarak kaydedildi. |

| Phase 1 genel | CLOSED | Yerel teknik temel ACCEPTED. Uzak CI sonucu GitHub kurulum raporunda izlenir. |

| Phase 2A | CLOSED | KullanÄ±cÄ± talebindeki koÅŸullara gÃ¶re 24 KasÄ±m 2026â€™da ACCEPTED olarak kaydedildi. Kaynak sicili, sÄ±nÄ±rlÄ± eriÅŸim problarÄ± ve salt okunur provider readiness doÄŸrulandÄ±. |

| Phase 2B | CLOSED | 24 KasÄ±m 2026'da ACCEPTED ve CLOSED olarak kaydedildi. ÃœÃ§ aÃ§Ä±kÃ§a etiketlenmiÅŸ MuÄŸla noktasÄ±nda kontrollÃ¼ Open-Meteo pilotu, 1.314 saatlik deÄŸer, Ã§evrimdÄ±ÅŸÄ± replay ve salt okunur meteoroloji API'si doÄŸrulandÄ±. `as_of_eligible=false` sÄ±nÄ±rlamasÄ± korunur. |

| Phase 2C | CLOSED | BaÄŸÄ±msÄ±z denetimle ACCEPTED. ÃœÃ§ canlÄ± MuÄŸla FIRMS yanÄ±tÄ± `EMPTY_VALID`. Pozitif gÃ¶zlem saklama izole fixture ile doÄŸrulandÄ±. `coverage_status=UNKNOWN` ve `as_of_eligible=false` korunur. |

| Phase 2D | CLOSED | AFAD probu, izinli USGS pilotu ve salt okunur katalog. AFAD kalÄ±cÄ± saklama ve paylaÅŸÄ±m hakkÄ± aÃ§Ä±k. |

| Phase 2E | CLOSED | KÄ±sÄ±tlÄ± tarihsel pilotlar, manifest ve karantina. Bilimsel as-of uygunluÄŸu false. |

| Phase 2F | CLOSED | BÃ¼tÃ¼nleÅŸik doÄŸrulama tamamlandÄ±. |

| Phase 2 genel | CLOSED | MuÄŸla OSM TR-48 sÃ¼rÃ¼m 78 akademik pilot referansÄ± onaylandÄ±. |

| Phase 3 genel | CLOSED (PR #5 merge & Main CI koÅŸuluyla) | Phase 3A, 3B/3B-R, 3C Backend ve 3C Frontend kullanÄ±cÄ± onayÄ±yla tamamlandÄ±. [Phase 3 nihai kabulÃ¼](reports/PHASE_3_FINAL_ACCEPTANCE.md) |

| Phase 3A | CLOSED | OnaylÄ± matrise uygun review ve main CI, `aa89da497a88a20247d72dd03c6274320fe35a2c` merge checkpoint'inde doÄŸrulandÄ±. |

| Phase 3B | CLOSED | KullanÄ±cÄ± 25 KasÄ±m 2026'da Phase 3B ve 3B-R gÃ¶rsel teslimini onayladÄ±. PR #3 merge (`dbb6b5bc`) ve Main CI (`45635620087`) 19/19 PASS ile kapatÄ±ldÄ±. [Nihai kabul](reports/PHASE_3B_FINAL_ACCEPTANCE.md) Â· [Revizyon raporu](reports/PHASE_3B_R_REPORT.md) |

| Phase 3C Backend (3C.1â€“3C.4) | CLOSED | PR #4 merge (`b78ad1e7ce9139c68611b7054f07d4d8ae554795`) ve Main CI (`45658580522`) 19/19 PASS ile kapatÄ±ldÄ±. Copernicus DEM GLO-30 (6 MuÄŸla paftasÄ±), `EPSG:32635` 30 m 4 COG, 229+813=1.042 grid Ã¶zeti, migration `0010_terrain_raster_foundation` ve salt okunur `/api/v1/terrain/*` API doÄŸrulandÄ±. [Rapor](reports/PHASE_3C_BACKEND_REPORT.md) Â· [80 maddelik matris](reports/PHASE_3C_BACKEND_ACCEPTANCE.md) |

| Phase 3C Frontend | CLOSED (PR #5 merge & Main CI koÅŸuluyla) | KullanÄ±cÄ± 25 KasÄ±m 2026'da gÃ¶rsel teslimi onayladÄ±. 3B Terrarium arazi, 5 topografya katmanÄ±, Grid Topografya sekmesi, nokta Ã¶rnekleme, SVG arazi profili, 19/19 kalite kapÄ±sÄ± ve 20/20 canlÄ± MuÄŸla ekran gÃ¶rÃ¼ntÃ¼sÃ¼ doÄŸrulandÄ±. [Nihai kabul](reports/PHASE_3C_FINAL_ACCEPTANCE.md) Â· [Rapor](reports/PHASE_3C_FRONTEND_REPORT.md) Â· [45 maddelik matris](reports/PHASE_3C_FRONTEND_ACCEPTANCE_MATRIX.md) |

| Phase 3C genel | CLOSED (PR #5 merge & Main CI koÅŸuluyla) | Backend ve Frontend kabul edildi. [Phase 3C nihai kabulÃ¼](reports/PHASE_3C_FINAL_ACCEPTANCE.md) |

| Phase 4 (Wildfire PR #6, #8, #9) | IN_PROGRESS (BaÄŸÄ±msÄ±z PR hatlarÄ±nda) | Yerel birincil edinim tamamlandÄ± (PR #6), ML hazÄ±rlÄ±ÄŸÄ± donduruldu (PR #8), bulut edinim hattÄ± aktif (PR #9); VIIRS Colab kullanÄ±cÄ± yÃ¶netiminde. |

| Phase 6 (Flood PR #10â€“#13) | REVIEW_REQUIRED / USER_VISUAL_ACCEPTED | Backend PR #10â€“#12 tamamlandÄ±; Flood Frontend PR #13 (`77f5d853`) `USER_VISUAL_ACCEPTED`. |

| Phase 7 (Earthquake PR #7) | ACCEPTED / CLOSED (FROZEN) | `LOCAL_RESEARCH_READY` (`0b73b711`), dondurulmuÅŸtur. |

| Phase 8Aâ€“8B (Landslide PR #14â€“#18) | REVIEW_REQUIRED_WITH_LIMITATIONS | LS-0..LS-4 backend tamamlandÄ± (PR #18 `44bc0b6d`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`); Codex baÄŸÄ±msÄ±z hatta `LS-FE-01` geliÅŸtirmektedir. |

| Phase 8C â€” Meteorology MET-0 / MET-0R | REVIEW_REQUIRED_WITH_LIMITATIONS | PR #19 (`f93b6779`, CI `49789727201` SUCCESS): 19 tehlike taksonomisi, 13 kavram ayrÄ±mÄ±, 18 fail-closed kaynak, 28 deÄŸiÅŸken, timestamp-aware ERA5-Land deaccumulation, finite birimler, ensemble & strict as-of cutoff. [MET-0 Raporu](reports/MET_0_FOUNDATION_REPORT.md) Â· [MET-0R QA](reports/MET_0R_SCIENTIFIC_CONTRACT_QA_REPORT.md) |

| Phase 8C â€” Meteorology MET-1 / MET-1R | REVIEW_REQUIRED_WITH_LIMITATIONS | PR #20 (`aeb3bb89`, CI `49798074482` SUCCESS): 81 il (`780.043,46 kmÂ²`), `1.467` ERA5 `0,25Â°` + `8.285` provisional `10 km` `EPSG:3035` grid, `20.497` crosswalk, `59` GHCN/`150` ISD metadata (`78/81` il), `663.756` gerÃ§ek pilot gÃ¶zlemi (`60,289 MiB`), MET-1R GHCN zamansal semantik/Ã§atÄ±ÅŸma muhasebesi/ISD QC/yaÄŸÄ±ÅŸ Ã¶rtÃ¼ÅŸme sertleÅŸtirmesi, `met_0001_foundation` ve 15 API. [MET-1R QA](reports/MET_1R_STATION_SCIENTIFIC_QA_REPORT.md) |

| Phase 8C â€” Meteorology MET-2 | REVIEW_REQUIRED_WITH_LIMITATIONS | `antigravity/meteorology-met2-historical-inventory`: Tarihsel olay sÃ¶zleÅŸmeleri (`events.py`), MGM toplu Ã¶zet ayrÄ±mÄ± (`2023: 1.475`, `2025: 1.011`), fail-closed ESWD/AFAD/AMS lisans kapÄ±larÄ± (`0 B` izinsiz indirme), `met_0002_historical_inventory` (11 tablo), 13 yeni salt okunur API (`37` toplam), MET-3 `derived-era5-single-levels-daily-statistics` planÄ± (`MODEL_NOT_TRAINED`, `apps/web/` = 0). [MET-2 Kabul Matrisi](reports/MET_2_ACCEPTANCE_MATRIX.md) |

| Phase 5, 9â€“14 | PlanlandÄ± | Ä°lgili faz baÅŸlangÄ±Ã§ onayÄ± beklenir. |



Onaylanan kapsam MuÄŸla pilotu ve orman yangÄ±nÄ± tehlikesi, Next.js/TypeScript, MapLibre, FastAPI modÃ¼ler monolit ve baÄŸÄ±msÄ±z iÅŸÃ§iler, PostgreSQL/PostGIS, Python 3.12, Node.js 24 LTS, Docker Compose ve WSL 2, CPU Ã¶nceliÄŸi, 24/48/72 saat, TR/EN ve proje kapsamlÄ± Graphify. Bilimsel eÅŸikler adaydÄ±r. FIRMS eriÅŸimi ile meteorolojik arÅŸiv, yayÄ±n zamanÄ± ve bilimsel geÃ§erleme riskleri aÃ§Ä±ktÄ±r. [Teslim raporu](reports/PHASE_0_REPORT.md) Â· [Risk kaydÄ±](RISK_REGISTER.md)



[Ortam kurulumu](ENVIRONMENT_SETUP.md) Â· [Phase 0B teslim raporu](reports/PHASE_0B_REPORT.md)



[Phase 1A teslim raporu](reports/PHASE_1A_REPORT.md)



[Phase 1A-R teslim raporu](reports/PHASE_1A_R_REPORT.md) Â· [AraÅŸtÄ±rma dizini](research/README.md)



[Phase 1B teslim raporu](reports/PHASE_1B_REPORT.md) Â· [Nihai doÄŸrulama](reports/PHASE_1B_FINAL_VERIFICATION.md) Â· [Kabul kaydÄ±](reports/PHASE_1B_ACCEPTANCE.md)



[Phase 1C teslimi](reports/PHASE_1C_REPORT.md) Â· [Kabul kaydÄ±](reports/PHASE_1C_ACCEPTANCE.md) Â· [Yerel operasyon komutlarÄ±](OPERATIONAL_RUNBOOK.md)



[Phase 1D teslimi](reports/PHASE_1D_REPORT.md) Â· [Phase 1 nihai kabulÃ¼](reports/PHASE_1_FINAL_ACCEPTANCE_REPORT.md) Â· [Phase 2 hazÄ±rlÄ±ÄŸÄ±](PHASE_2_READINESS.md)



[Phase 2A teslimi](reports/PHASE_2A_REPORT.md) Â· [Kabul kaydÄ±](reports/PHASE_2A_ACCEPTANCE.md) Â· [Provider readiness](PROVIDER_READINESS.md)



[Phase 2B teslimi](reports/PHASE_2B_REPORT.md) Â· [Kabul kaydÄ±](reports/PHASE_2B_ACCEPTANCE.md) Â· [Open-Meteo entegrasyonu](OPEN_METEO_INTEGRATION.md)



[Phase 2C teslimi](reports/PHASE_2C_REPORT.md) Â· [BaÄŸÄ±msÄ±z denetim](reports/PHASE_2C_CODEX_AUDIT.md) Â· [Kabul kaydÄ±](reports/PHASE_2C_ACCEPTANCE.md) Â· [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md) Â· [GÃ¶zlem modeli](WILDFIRE_OBSERVATION_MODEL.md) Â· [Devir teslim](AGENT_HANDOFF.md)



[Phase 2D](reports/PHASE_2D_REPORT.md) Â· [Phase 2E](reports/PHASE_2E_REPORT.md) Â· [Phase 2F](reports/PHASE_2F_REPORT.md) Â· [Phase 2 kabul matrisi](reports/PHASE_2_FINAL_ACCEPTANCE.md)



[MuÄŸla pilot referansÄ± kabulÃ¼](MUGLA_PILOT_BOUNDARY.md). Phase 2 kapanÄ±ÅŸ kayÄ±tlarÄ± PR #1 merge ve main kalite koÅŸusunun baÅŸarÄ±sÄ±yla yÃ¼rÃ¼rlÃ¼ÄŸe girer.



[Phase 3A teslimi](reports/PHASE_3A_REPORT.md) Â· [90 maddelik kabul kaydÄ±](reports/PHASE_3A_ACCEPTANCE.md) Â· [Phase 3B nihai kabulÃ¼](reports/PHASE_3B_FINAL_ACCEPTANCE.md) Â· [Phase 3C hazÄ±rlÄ±ÄŸÄ±](PHASE_3_READINESS.md)





## MET-2R + MET-3 GÃ¼ncellemesi (2026-12-16)

- **PR #21 (`antigravity/meteorology-met2-historical-inventory`, MET-2R):** `HEAD: 2b219cedb2b6f1449958df75d6e0144e8f22f951`, Exact-Head CI **`49803320926` SUCCESS**. Olay zamanÄ± (`EXACT_UTC`/`DAY`/`MONTH`/`YEAR`/`UNKNOWN`), hortum `F`/`EF`/`IF` regex, dolu eÅŸik operatÃ¶rÃ¼, coÄŸrafi `within_turkiye_boundary='UNKNOWN'` varsayÄ±lanÄ±, 5 kalite deÄŸerlendirme kapsamÄ± ve etki/lisans sÄ±zÄ±ntÄ± engelleri sertleÅŸtirildi.

- **MET-3 (`antigravity/meteorology-met3-climatology-extremes`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.

  - GeniÅŸletilmiÅŸ TÃ¼rkiye GHCN-Daily arÅŸivi **59/59** istasyon tamamlandÄ± (`71,76 MiB` yeni transfer, `0` hata); WMO-No. 1203 uygunluk **`9/177`**, AFET360 konservatif **`0/177`**; gerÃ§ek 2024 ETCCDI Ã¶rnekleri Ã¼retildi.

  - CDS `derived-era5-single-levels-daily-statistics` (`10.24381/cds.4991cf48`) smoke testi `1/3` parÃ§a doÄŸrulandÄ± (`smoke_tmax_2024_07.nc`, `27.686 B`, `0,25Â°` tam uyum); 2. istek ECMWF koruma kuyruÄŸunda >5 dk bekledi; 35 yÄ±llÄ±k ERA5 Ã§ekimi `PARTIAL`.

  - `met_0003_climatology_extremes` (9 tablo, `afet360_app` SELECT-only) ve 13 yeni salt okunur API (toplam 50 endpoint) eklendi. `apps/web/` deÄŸiÅŸikliÄŸi = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `provisional=true`.





## MET-3R + MET-4 GÃ¼ncellemesi (2026-12-16)

- **PR #22 (`antigravity/meteorology-met3-climatology-extremes`, MET-3R):** `HEAD: fd36162b8fa952763f135a6e0d0964ccd7820baf`, Exact-Head CI **`49814957344` SUCCESS** (`19/19 PASS`). Ã‡ift yÃ¶nlÃ¼ baseline sÄ±zÄ±ntÄ± korumasÄ± (`1991-01-01..2020-12-31`), `>=24/30` distinct baseline yÄ±lÄ±, Hyndman-Fan R8 kuantil, Zhang et al. (2005) baz-iÃ§i bootstrap, yÄ±llÄ±k eksik gÃ¼n zorunlu uygulamasÄ±, deÄŸiÅŸken-duyarlÄ± WMO-No.1203 ilhamlÄ± hazÄ±rlÄ±k (`9/177`: `TMAX: 6`, `TMIN: 3`, `PRCP: 0`), resumable ERA5 CLI runner (`scripts/meteorology_era5_acquisition.py`), kalÄ±cÄ± transfer defteri (`75.273.766 B` devralÄ±ndÄ±) ve baÄŸÄ±msÄ±z Colab notebook (`notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`) tamamlandÄ±.

- **MET-4 (`antigravity/meteorology-met4-temperature-extremes`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.

  - 13 kavram ayrÄ±mÄ±, 10 araÅŸtÄ±rma epizot tanÄ±mÄ± (`3/5/6` gÃ¼n yerel yÃ¼zdelik + sabit `35 Â°C`/`0 Â°C` + bileÅŸik gÃ¼ndÃ¼z/gece), cross-year soÄŸuk hava dalgasÄ± politikasÄ±, EHF/Heat-Stress fizibilitesi (`temperature_extremes.py`).

  - 59 gerÃ§ek GHCN-Daily istasyonu (2021â€“2025): `20/59` `TX90p`, `24/59` `TN10p`, `19/59` bileÅŸik uygun istasyon; `hw_tx90p_3d=398`, `cw_tn10p_3d=211` (`44` cross-year), `compound_tx90p_tn90p_3d=79`, `compound_tx90p_tr20_3d=37`.

  - Additive migration `met_0004_temperature_extremes` (6 tablo, `afet360_app` SELECT-only) ve 11 yeni salt okunur `/api/v1/meteorology/temperature/*` endpointi (`61` toplam). `apps/web/` deÄŸiÅŸikliÄŸi = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false`, `negative_label_count=0`.





## MET-4R + MET-5 GÃ¼ncellemesi (2026-12-16)

- **PR #23 (`antigravity/meteorology-met4-temperature-extremes`, MET-4R):** `HEAD: 648ad7c80bfb829fad7a320a47f83a8f184e833a`, Exact-Head CI **`49821964640` SUCCESS** (`19/19 PASS`). Ã‡eliÅŸkili mÃ¼kerrer tarih/revizyon/kimlik/QC engelleri, 7-durumlu gÃ¼n & 5-durumlu sÄ±nÄ±r sansÃ¼rleme (`272` `CONFIRMED` / `126` `CENSORED/INTERRUPTED` `hw_tx90p_3d`), MET-3R uyumlu frost/ice/TR tamlÄ±ÄŸÄ± (`26/295` strict tam istasyon-yÄ±lÄ±, `0/295` 0-eksik-gÃ¼n frost-free span), bileÅŸik `Tmax >= Tmin` ve ayrÄ± gÃ¼ndÃ¼z/gece aÅŸÄ±mÄ±, ERA5 provenance ve bileÅŸik SHA-256 `episode_id` sertleÅŸtirildi.

- **MET-5 (`antigravity/meteorology-met5-precipitation-wind`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.

  - 17 kavram taksonomisi, 5 gÃ¼nlÃ¼k yaÄŸÄ±ÅŸ + 8 rÃ¼zgÃ¢r/hamle araÅŸtÄ±rma tanÄ±mÄ±, Ã§ok sÃ¼reli birikim (`1h..72h`, `6h` doÄŸal minimumdan `1h/3h` Ã¼retilmedi), dairesel rÃ¼zgÃ¢r yÃ¶nÃ¼ (`calm` ayrÄ±), bileÅŸik rÃ¼zgÃ¢râ€“yaÄŸÄ±ÅŸ adaylarÄ± (`3` aday, `verified_storm=false`), GEV/GPD yeterlilik kapÄ±sÄ± (`0` uydurma dÃ¶nÃ¼ÅŸ dÃ¼zeyi) ve Flood/Landslide/Wildfire handoff (`precipitation_wind.py`).

  - GerÃ§ek arÅŸiv yeniden iÅŸleme (`0 B` yeni transfer, `292,33 s`, `234,84 MiB` peak traced): 59 GHCN (`1.594` `>=25mm` / `529` `>=50mm` epizot, `184` `>=50mm` / `22` `>=100mm` gÃ¼n, `8/295` strict tam istasyon-yÄ±lÄ±) + 7 ISD (`55.120` rÃ¼zgÃ¢r, `4.097` hamle, maks hamle `24,7 m/s`, `0` Ã§atÄ±ÅŸma).

  - Additive migration `met_0005_precipitation_wind` (10 tablo, `afet360_app` SELECT-only) ve 15 yeni salt okunur endpoint (`76` toplam). `apps/web/` = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false`.



- **2026-12-16 â€” Heyelan Frontend PR #25 (`codex/landslide-ls-fe-01-research-workspace`, `07c6f768015fbd85e3f1678522f093a440659709`, CI `49837185460` SUCCESS):** KullanÄ±cÄ± gÃ¶rsel incelemesi tamamlandÄ± â€” gÃ¶rsel durum `USER_VISUAL_ACCEPTED`, bilimsel/teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` (Heyelan frontend branch'ine mÃ¼dahale edilmedi).

- **2026-12-16 â€” MET-5R (PR #24 `antigravity/meteorology-met5-precipitation-wind`, HEAD `e19017a33798874bae761a3913e9a224bbd37fcc`, CI `49846416438` SUCCESS):**

  - `precipitation_wind.py` bilimsel QA sertleÅŸtirmesi: `daily_max_included_in_valid_five_day_window` ile Giresun (`156,0 vs 131,5 mm`) ve KÃ¼tahya (`150,1 vs 91,0 mm`) eksik-gÃ¼n adalarÄ± kanÄ±tlandÄ± (`85/295` istasyon-yÄ±lÄ±); 4 ayrÄ± yÄ±llÄ±k toplam (`0/295` tam gÃ¶zlenen, `8/295` ETCCDI uygun); gerÃ§ek ardÄ±ÅŸÄ±k `DJF_cross_year`; dÃ¼rÃ¼st rÃ¼zgÃ¢r sÃ¼rekliliÄŸi (`VERIFIED_CONTINUOUS_INTERVAL=0`); tanÄ±msÄ±z dairesel ortalama (`R < 1e-3`); yarÄ±-aÃ§Ä±k `(ws, we]` bileÅŸik eÅŸleÅŸme (`3 -> 1` aday, `DAILY_COOCCURRENCE_ONLY`); EVT `AFET360_CANDIDATE_RESEARCH_CRITERIA`.

- **2026-12-16 â€” MET-6 (`antigravity/meteorology-met6-convective-environments`, stacked on PR #24, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**

  - `convective_environments.py` (15 kavram, 21 deÄŸiÅŸken, $\Phi \to Z$ dÃ¶nÃ¼ÅŸÃ¼mÃ¼, yeraltÄ± basÄ±nÃ§ dÄ±ÅŸlama, gerÃ§ek `0-6/0-1 km AGL` shear vs `10m-500hPa` proxy, 5 durumlu $0\,^\circ\text{C}$ donma seviyesi, Bunkers SRH Ã§Ã¶zÃ¼nÃ¼rlÃ¼k kapÄ±sÄ±, eksik girdisiz SCP/STP/EHI, uzaktan algÄ±lama/hazÄ±rlÄ±k kayÄ±tlarÄ±).

  - KontrollÃ¼ 4 vaka aÃ§Ä±k kaynak pilotu (Open-Meteo 12 basÄ±nÃ§ seviyesi, CC BY 4.0, non-CDS): `59.546 B` (%0,1136 / 50 MiB), `232,12 MiB` peak traced Python RAM, 231 yeraltÄ± seviyesi dÄ±ÅŸlandÄ±, 0 paralel CDS isteÄŸi. CDS `5c1d87e1-7f92-4246-9ead-00fc81c45d33` hÃ¢lÃ¢ `QUEUED` (`1/3` smoke, `0/105` ulusal ERA5).

  - Additive migration `met_0006_convective_environments` (10 tablo, `BYTEA` yok, `afet360_app` SELECT-only), `scripts/quality_recovery.py` gÃ¼ncellendi, 15 yeni salt okunur `/api/v1/meteorology/convection/*` endpoint (`91` toplam). `apps/web/` = **0**. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count=0`, `official_warning=false`.





## Meteoroloji & Heyelan GÃ¼ncel Durum Ã–zeti (16 AralÄ±k 2026)

- **Landslide Frontend (PR #25, HEAD `e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, CI `49843771905` SUCCESS):** `USER_VISUAL_ACCEPTED` (16 AralÄ±k 2026); bilimsel/teknik: `REVIEW_REQUIRED_WITH_LIMITATIONS`.

- **Meteorology PR #26 (MET-6 + MET-6R, HEAD `0cb3ddffe4479675b10f63d580147403a16a0de6`, CI `49853709870` SUCCESS):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Open-Meteo provenance, terrain/AGL, 1500m/600m dikey boÅŸluk kapÄ±sÄ±, CIN iÅŸaret Ã§eliÅŸkisi, Bunkers sÄ±fÄ±r-shear reddi, `ZERO_TEMPERATURE_LAYER`).

- **Meteorology MET-7 (`antigravity/meteorology-met7-winter-atmospheric-hazards`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (59 GHCN `SNOW 0/59`, `SNWD 43/59`; 14 ISD station-year present-weather/VIS/sis/toz; CAMS `AUTH_REQUIRED`; Ã‡Ä±ÄŸ 16-Ã¶zellik handoff; `met_0007_winter_atmosphere`; 16 salt okunur API; `0 B` ek dÄ±ÅŸ transfer; `apps/web/` `0` deÄŸiÅŸiklik).

- **ERA5 CDS Checkpoint:** `5c1d87e1-7f92-4246-9ead-00fc81c45d33` hÃ¢lÃ¢ `accepted` (`QUEUED`), 1/3 smoke, 0/105 Ã¼retim, 75.273.766 B / 1,25 GiB.





## MET-7R & MET-8 GÃ¼ncellemesi (16 AralÄ±k 2026)

- **Meteorology PR #27 (MET-7 + MET-7R, HEAD `e1196c8250672ffa7d21f4ce57faa5a18c8e78c2`, CI `49861311284` SUCCESS):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (sis sÃ¼rekliliÄŸi, SNWD yanlÄ±lÄ±ÄŸÄ±, present-weather QC, VIS cap ve blizzard ortak sÃ¼re kanÄ±tÄ± sertleÅŸtirildi).

- **Meteorology MET-8 (`antigravity/meteorology-met8-nwp-ensemble`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (gerÃ§ek NOAA GFS `0,25Â°` 16 GRIB2 + GEFS `0,50Â°` 8/31 Ã¼ye smoke pilotu `13,95 MiB / 50 MiB`, GDAL `3.12.2` decode, ECMWF TLS `HTTP 200`, `met_0008_nwp_ensemble`, 16 salt okunur API -> toplam `123` MET API, `apps/web/` `0` deÄŸiÅŸiklik).

- **ERA5 CDS & CAMS Checkpoint:** CDS Tmin `5c1d87e1` hÃ¢lÃ¢ `accepted` (`QUEUED`); CAMS ADS `AUTH_REQUIRED`. Landslide PR #25 (`e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, `USER_VISUAL_ACCEPTED`) korundu.





## MET-8R & MET-9 / MET-9R Durum GÃ¼ncellemesi (17 AralÄ±k 2026)



- **PR #28 (MET-8R):** HEAD `879a1fe6ca2ef732c3495e16ad14336d3d99b521`, CI `49869049643` **SUCCESS**.

- **PR #29 (MET-9 + MET-9R, `antigravity/meteorology-met9-verification-calibration`):**

  - MET-9R bilimsel QA sertleÅŸtirmesi (`met9r.verification_engine.v2`): pair UTC/Â±30 dk/yÃ¼kseklik/birim/koordinat/duplicate korumasÄ±, `PersistenceReferenceRecord` zaman sÄ±zÄ±ntÄ± muhasebesi, 31/31 `FULL_ROSTER` kimlik kanÄ±tÄ± & metadata homojenliÄŸi, kronolojik split hedef geÃ§erlilik/duplicate korumasÄ± ve kÃ¼Ã§Ã¼k cluster bootstrap uyarÄ±sÄ±.

  - GerÃ§ek pilot salt okunur yeniden doÄŸrulama (`0 B` yeni NWP transferi): 12Z (`111/112`, %99,1) vs 00Z (`116/336`, %34,5; Siirt `0/48`) gÃ¶zlem eksikliÄŸi seÃ§ilim etkisi belgelendi; 140 gerÃ§ek OpenAPI GET endpoint parity dÃ¼zeltildi (`METEOROLOGY_FRONTEND_HANDOFF.md`).

  - ERA5 CDS kontrollÃ¼ resume (orijinal MET-3 defteri): `smoke_tmin_2024_07.nc` (`5c1d87e1`, `27.559 B`, SHA-256 doÄŸrulandÄ±) â†’ smoke **`2/3`**; `smoke_prcp_2024_07` (`8ce6edb5`) tek eÅŸzamanlÄ±lÄ±kla `QUEUED`; `0/105` ulusal Ã¼retim.

- **KapanÄ±ÅŸ StatÃ¼sÃ¼:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`, `apps/web/` 0 deÄŸiÅŸiklik, Graphify `NOT_RUN`).





## DROUGHT-0 KuraklÄ±k AraÅŸtÄ±rma ModÃ¼lÃ¼ Foundation GÃ¼ncellemesi (17 AralÄ±k 2026)



- **Branch / Worktree:** `antigravity/drought-dr0-foundation` (`AFET360-Drought-Foundation`, base = MET-9R `209b066399e12a8669e1b2c2537ce11a7f3f4b75`, CI `49992488408` SUCCESS).

- **Kapsam:** `apps/api/afet360_api/drought/` (12 kavramlÄ± taksonomi, 30 fail-closed kaynak, 37 deÄŸiÅŸken, 16 indeks/yÃ¶ntem, 14 typed contract, SPI/SPEI yeterlilik kapÄ±sÄ±, 3'lÃ¼ flash drought ailesi, bileÅŸik sÄ±caklÄ±kâ€“kuraklÄ±k sÃ¶zleÅŸmesi, 6 Ã§apraz afet devri), additive PostGIS migration `dr_0001_foundation` (`down_revision = met_0009_verification`, `drought` ÅŸemasÄ±, 12 tablo, BYTEA yok, `afet360_app` yalnÄ±z `SELECT`), 13 salt okunur `/api/v1/drought/*` API endpoint'i, `tests/drought/test_dr0_foundation.py` ve 17 teknik belge/rapor.

- **KapanÄ±ÅŸ StatÃ¼sÃ¼:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`, `apps/web/` = 0 deÄŸiÅŸiklik, yeni dÄ±ÅŸ transfer = `0 B`, Graphify `NOT_RUN`).





## DROUGHT-0R + DROUGHT-1 GÃ¼ncellemesi (17 AralÄ±k 2026)



- **PR #31 (DROUGHT-0R):** Final HEAD `59746ddbaa4e95dfbedd1ad7442f38f706e7d64d`, Exact-Head CI **`50049168723` SUCCESS** (`19/19`).

- **MET-3 ERA5 GÃ¼nlÃ¼k Smoke:** `smoke_prcp_2024_07.nc` (`8ce6edb5`, `26.938 B`) indirildi ve doÄŸrulandÄ± â†’ **3/3 `VERIFIED_COMPLETE`** (`0/105` ulusal Ã¼retim; MET-3 defteri ayrÄ±).

- **DROUGHT-1 (`antigravity/drought-dr1-national-data-infrastructure`, worktree `AFET360-Drought-DR1`):**

  - Resumable 500 MiB acquisition motoru (`acquisition.py`, `scripts/drought_dr1_acquisition.py`), `national_data.py`, `dr_0002_national_data` additive PostGIS migration (11 yeni tablo + DROUGHT-0R SQL sertleÅŸtirmesi), +20 salt okunur endpoint (**33 toplam** `/api/v1/drought/*`).

  - GerÃ§ek veri edinimi & QA (`21.833.212 B` / `20,82 MiB` <= `500 MiB`): ERA5-Land aylÄ±k Grup A (`tp`, `t2m`) **`444/444` ay (`1989â€“2025`)** `VERIFIED_COMPLETE` (warm-up `24/24`, reference `360/360`, eval `60/60`), `8.613` TÃ¼rkiye `0,10Â°` hÃ¼cresi (`8.258` kara), 81 il (`10.998` baÄŸ) ve 115 HydroBASINS EU L6 (`11.391` baÄŸ, `%99,9968` kapsama), 59 GHCN aylÄ±k denetim (`0/59` WMO PRCP korundu) ve 6 istasyon strict-tam kÄ±yas (`r = 0,588..0,924`), CORINE 2018 `FEASIBILITY_ONLY_NOT_ACQUIRED` (0 sentetik maske), Grup B/C/D `NOT_ACQUIRED`.

- **KapanÄ±ÅŸ StatÃ¼sÃ¼:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`, `apps/web/` = 0 deÄŸiÅŸiklik, Graphify `NOT_RUN`).





## DROUGHT-1R Bilimsel & Teknik QA GÃ¼ncellemesi (18 AralÄ±k 2026)



- **PR #32 (`antigravity/drought-dr1-national-data-infrastructure`, DROUGHT-1R):**

  - `verify_era5_land_netcdf()` sertleÅŸtirildi: tam `YYYY-MM`, duplicate/sÄ±rasÄ±z timestamp reddi, birim/shape/monotonicity/`0,1Â°` parity, CF `scale_factor`/`add_offset`, `_FillValue`, zamanla deÄŸiÅŸen maske ve 6 ayrÄ± maske kategorisi (`LAND_VALID`, `OCEAN_MASKED`, `COASTAL_MASKED`, `MISSING_LAND_DATA`, `FAILED_QC`, `UNKNOWN_MASK`).

  - `acquisition.py` + `download_cds_package()`: disk alanÄ± Ã¶n kontrolÃ¼, tek aktif istek kilidi, `provider_request_id` kalÄ±cÄ±lÄ±ÄŸÄ±, baÅŸarÄ±sÄ±z/yeniden deneme bayt muhasebesi, arÅŸiv bombasÄ± `max_file_count = 512` ve ÅŸeffaf stream limiti notu.

  - `national_data.py`: `compute_grid_fingerprint()`, `canonical_era5_land_cell_id()`, `summarize_grid_coverage_areas()` (geometrik `%100,00` vs geÃ§erli kara `%98,94`), `compute_area_conserving_crosswalk()` clamp Ã¶ncesi Ã¶rtÃ¼ÅŸme karantinasÄ± (`QUARANTINED_OVERLAP_EXCESS`) ve `evaluate_per_cell_monthly_readiness()` (memoize edilmiÅŸ 444 aylÄ±k per-cell denetimde `8.258/8.613` uygun, `355` hariÃ§ â€” `all_cells_eligible=false`).

  - Mevcut 5 Grup A arÅŸivi `0 B` transferle yeniden doÄŸrulandÄ± (`81,49 s`, OS Peak RSS `1057,10 MiB`, Traced `400,01 MiB`, `5/5` SHA-256 PASS). 3 yeni DROUGHT-1R raporu teslim edildi.





## DROUGHT-1R + DROUGHT-2 Güncellemesi (20 Aralık 2026)



- **PR #32 (DROUGHT-1R):** HEAD `98fd083b72e851b4e6f4f39c6458a29ca8e6a7b2`, CI `50624323206` **SUCCESS**.

- **DROUGHT-2 (`antigravity/drought-dr2-meteorological-drought`):** SPI-1/3/6/9/12/24 (Gamma MLE + karma sıfır olasılığı), ERA5-Land PRCP için ürüne özgü kontrollü baseline freeze (`8.258` uygun / `355` hariç hücre; genel `baseline_frozen=false`), `dr_0003_meteorological_drought`, +20 salt okunur endpoint (toplam `53` drought GET), 8 ulusal SPI-12 araştırma epizotu. CHIRPS/GPCC `NOT_ACQUIRED` (`0 B`). OS Peak RSS `435,9 MiB`, disk `73,1 MiB`. `apps/web/` = 0. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `official_drought_declaration=false`; Graphify `NOT_RUN`. Bağımsız doğrulama yoktur; 2023 SPI-12 sonuçları kuyruk kırpma sınırına dayanır.





## DROUGHT-2R Critical Scientific Incident Recovery (21 Aralık 2026)

- **PR #34 (ntigravity/drought-dr2-meteorological-drought, DROUGHT-2R):** ECMWF bilinen hatası (DR2_ERA5L_ACCUMULATION_202209_202402, 2022-09..2024-02, 18 ay) 00:00 UTC monthly_averaged_reanalysis_by_hour_of_day ile onarıldı (734.959 B <= 50 MiB; 2022-08 kontrol farkı  .0 mm, 2023-01 +20.35 mm).

- **Yeniden Doğrulanan Sonuçlar (ERA5_LAND_MONTHLY_PRCP_1991_2020_V2):** 2023 ulusal yağış 416.29 -> 800.64 mm (+13.97%, MGM +11.9%); SPI-12 kırpma 11.629 -> 0; il sınırda 29/81 -> 0/81; izole scipy==1.15.2 sayısal QA PASS (max_spi_abs_diff = 1.05e-10). OS Peak RSS 533.46 MiB, disk 82.96 MiB, 30/30 test PASS, pps/web/ = 0. CHIRPS/GPCC NOT_ACQUIRED (  B).

## DROUGHT-2R Final QA + DROUGHT-3 Durum Güncellemesi (24 Aralık 2026)
- **DROUGHT-2R Final QA (PR #34):** Exact HEAD `744669eb7c15b648f8564e7b05584260f4cc2b39`, Full CI `50849503258` **SUCCESS**.
- **DROUGHT-3 (`antigravity/drought-dr3-evapotranspiration-spei`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 17/17 Grup B ERA5-Land (`103,43 MiB <= 250 MiB`, 18 known-issue ayı `00:00` UTC), ulusal FAO-56 aylık yaklaşık ET0, sağlayıcı `pev` ayrımı, Thornthwaite keşifsel PET, `D = P - ET0`, SPEI-1/3/6/9/12/24 (`8.258` geçerli hücre, `594.576/594.576` fit, 5-hash provenance), izole SciPy 1.15.2 `PASS`, `dr_0004_evapotranspiration_spei` (11 tablo), 71 salt okunur GET API (`apps/web/` = 0), 18 yeni DROUGHT-3 belgesi.
- **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_drought_declaration=false`, Graphify `NOT_RUN`, DROUGHT-4 `NOT_STARTED`.

## DROUGHT-3R + DROUGHT-4 Durum Güncellemesi (24 Aralık 2026)
- **DROUGHT-3R (PR #35):** Exact HEAD `afe1b07bf453b9c627d50f61d5a71c03c37042b5`, Full CI `51598912648` **PASS** (`REVIEW_REQUIRED_WITH_LIMITATIONS`).
- **DROUGHT-4 (`antigravity/drought-dr4-soil-moisture-agricultural-drought`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 6/6 ERA5-Land Grup C (`swvl1..4`, `stl1`, `snowc`, `47,23 MiB <= 150 MiB`), 0–100 cm kalınlık ağırlıklı kök bölgesi, 1991–2020 klimatoloji/anomali/yüzdelik, tie-aware Gringorten SSMI-1/3/6/12 (7-hash provenance, izole SciPy 1.15.2 `PASS` `1,12e-07`), SPI–SPEI–SSMI lag-response (`L1: 0m`, `RZ: 1–2m`, `L4: 5–7m`), `dr_0005_soil_moisture_agricultural_drought` (11 tablo), 90 salt okunur GET API (`apps/web/` = 0).
- **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_drought_declaration=false`, `official_agricultural_drought_declaration=false`, `crop_yield_prediction_active=false`, `crop_loss_estimation_active=false`, Graphify `NOT_RUN`, DROUGHT-5 `NOT_STARTED`.

## DROUGHT-4R + DROUGHT-5 Durumu (24 Aralık 2026)

- **DROUGHT-4R (PR #36):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — HEAD `9c595a4ef97080645f95b786c07c7f4dc62e3b44`, Full CI `51606132704` **PASS**.
- **DROUGHT-5 (`antigravity/drought-dr5-satellite-vegetation-stress`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 60 gerçek native Terra MODIS C6.1 (`MOD13A1.061` + `MOD11A2.061`) + 5 gerçek ESA WorldCover 2021 10m pilot arşivi, `dr_0006_vegetation_stress` migration (10 tablo), `104` salt okunur kuraklık GET API (`+14`), `apps/web/` = `0`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `official_drought_declaration=false`, `crop_yield_prediction_active=false`, Graphify `NOT_RUN`.

## DROUGHT-5R + DROUGHT-6 Durumu (24 Aralık 2026)

- **DROUGHT-5R (PR #37):** HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, Full CI `51618574944` **PASS**.
- **DROUGHT-6 (`antigravity/drought-dr6-hydrological-groundwater`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 444 aylık ulusal ERA5-Land Grup D (`00:00` UTC onarımlı) + 5 göl JRC 30m (`62.471 MiB <= 250 MiB`), `dr_0007_hydrological_drought` (14 tablo), `126` salt okunur GET API, `apps/web/` = `0`, `MODEL_NOT_TRAINED`, `official_hydrological_drought_declaration=false`, Graphify `NOT_RUN`.

## DROUGHT-6R ve DROUGHT-7 Durumu

- **DROUGHT-6R (PR #38):** Exact HEAD `e4eb40d5d356ca346c586f3a2354abc22690f48d` · Full CI `51930691660` **PASS** (`0 B` transfer, konservatif Türkiye kesişim hacmi `138.880,43 mcm`, tam Empirical + Gamma-Zero SRI-1..24, 81 il & 115 HydroBASINS EU L6, JFM+DJF kar kuraklığı V2, JRC geodezik V2).
- **DROUGHT-7 (Stacked Draft PR #39):** Branch `antigravity/drought-dr7-compound-flash-drought` · Migration `dr_0008_compound_drought` (`12` yeni tablo, `afet360_app` `SELECT`-only, `0 BYTEA`) · **`146`** salt okunur Kuraklık GET endpoint'i (`126 + 20`) · Ulusal bileşik kuraklık (`8.613` hücre, `81` il, `115` HydroBASINS EU L6; Aralık 2025 üçlü bileşik kuraklık alanı `%48,37`) · Flash drought günlük CDS pilotu `PENDING_PROVIDER_QUEUE` (`0 B` transfer, uydurma olay yok) · EDDI/SESR `NOT_AVAILABLE` · `apps/web/` değişikliği `0`.
- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · Graphify `NOT_RUN`.

## DROUGHT-7R ve DROUGHT-8 Durumu

- **DROUGHT-7R (PR #39):** Exact HEAD `70bb469753bc8e50774ca5472cfac6aabb5d3c95` · Full CI `51936344969` **PASS** (`0 B` transfer, tam mekânsal SRI V3 `8.258` hücre × `5` pencere × Empirical+Gamma, `1991–2025` 420 aylık bileşik zaman serisi + 81 il + 115 havza, flash drought QA, atomik CDS kilidi).
- **DROUGHT-8 (Stacked Draft PR #40):** Branch `antigravity/drought-dr8-historical-impacts` · Migration `dr_0009_historical_impacts` (`14` yeni tablo, `afet360_app` `SELECT`-only, `0 BYTEA`) · **`166`** salt okunur Kuraklık GET endpoint'i (`146 + 20`) · Gerçek World Bank CC-BY-4.0 Türkiye `1991–2024` tahıl/verim/alan/sulama/TÜFE verisi (`48.177 B`) + 5 kanonik tarihsel kuraklık olayı uzlaştırması + sızıntısız detrended verim anomalileri + kuraklık–verim ilişkileri + 19 zorunlu rapor/sözleşme · `apps/web/` değişikliği `0`.
- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · Graphify `NOT_RUN` · DROUGHT-9 `PLANNED_NOT_STARTED`.

## DROUGHT-8R ve DROUGHT-9 Durumu

- **DROUGHT-8R (PR #40):** Exact HEAD `514ed6a7ac8bcf608115ab1291ef6e68af581e3a` · Full CI `51941139538` **PASS** (`0 B` transfer, belgesel SHA-256 kanıt QA, tie-aware Spearman `scipy` parity `0.0`, ekonomik bütünlük ve 9-alanlı strict-as-of envelope).
- **DROUGHT-9 (Stacked Draft PR #41):** Branch `antigravity/drought-dr9-forecast-verification` · Migration `dr_0010_forecast_verification` (`15` yeni tablo, `afet360_app` `SELECT`-only, `0 BYTEA`) · **`190`** salt okunur Kuraklık GET endpoint'i (`166 + 24`) · C3S SEAS5.1 erişim denetimi (`PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED`, `0` sahte üye) + gerçek `1991–2025` ERA5-Land SPI-1/3/6/12 kronolojik split/embargo 5 referans baseline doğrulaması + 23 zorunlu rapor/sözleşme · `apps/web/` değişikliği `0`.
- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `forecast_active=false` · Graphify `NOT_RUN` · DROUGHT-10 `PLANNED_NOT_STARTED`.


## AVALANCHE-0 (Türkiye Ulusal Çığ Araştırma Modülü Bilimsel Temeli — 26 Aralık 2026)

- **Taban Checkpoint:** DROUGHT-10 PR #42 (`6c1da32158be8e572ec5b27b49e1dfc577dc53ec`, Full CI `51944762041` SUCCESS, migration `dr_0010_forecast_verification`).
- **Branch / Worktree:** `antigravity/avalanche-av0-foundation` (`AFET360-Avalanche-Foundation`, PR #42 tabanlı stacked Draft PR).
- **Teslimatlar:** `apps/api/afet360_api/avalanche/` (17 ayrı bilimsel kavram, 5 ürün ayrımı, 14 fail-closed kaynak, 24 fiziksel değişken, 7 yöntem/EAWS yabancı eşik yasağı, kanonik 10 alanlı tarihsel olay sözleşmesi, 81 il + 4 dağlık araştırma alanı coğrafyası, 11 salt okunur GET `/api/v1/avalanche/*` endpoint'i), additive `av_0001_foundation` migration (`12` tablo, `0 BYTEA`, `afet360_app` yalnız `SELECT`), `tests/avalanche/test_av0_foundation.py` ve 12 zorunlu `AVALANCHE_*` belgesi/raporu.
- **Korunan Sınırlar:** Yeni dış transfer `0 B` (`<= 20 MiB`), `apps/web/` değişikliği `0`, diğer modüllerde runtime değişikliği `0`, kalıcı kullanıcı DB'sine migration uygulanmadı, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false`, `AV-1 PLANNED_NOT_STARTED`.


## AVALANCHE-0R ve AVALANCHE-1 Durumu (26 Aralık 2026)

- **AV-0R (PR #43):** Final HEAD `bb0c4997c761c8deb46a60a49d2b18cee9a4433b` · Exact-Head Full CI `51952610647` **SUCCESS** (zamansal/mekânsal/poligon/eğitim parity sertleştirmesi, 7 boyutlu fail-closed lisans allowlist kapısı, `modis_snow_cover_mod10a1` BLOCKED düzeltmesi, 3 AV-0R QA raporu).
- **AV-1 (Stacked Draft PR, `antigravity/avalanche-av1-national-terrain`, `AFET360-Avalanche-AV1`):**
  - 81 il (`780.043,46 km²`, `geoBoundaries` SHA-256 `7f2bd35a...`), 19 Copernicus DEM GLO-30 paftası (`8` yeniden kullanım + `11` yeni `401,47 MiB`), 3 yeni ESA WorldCover 2021 10 m paftası (`212,42 MiB`), toplam yeni transfer `615,888 MiB <= 700 MiB` (`0 B` retry), Peak OS RSS `989,38 MiB <= 2 GiB`, disk `804,14 MiB <= 5 GiB`.
  - Geçerli DEM: `138.735,43 km²` (`%17,79`), değerlendirilmemiş: `641.308,03 km²` (`74` il `DATA_INSUFFICIENT_UNASSESSED`), aday 28–55°: `22.390,88 km²` (`TERRAIN_RESEARCH_CANDIDATE_ONLY`), 21 pafta sınırı çifti QA, 8/8 analitik doğrulama PASS (`gdaldem` `NOT_RUN`).
  - Migration `av_0002_national_terrain` (`22` tablo, `0 BYTEA`, `afet360_app` SELECT-only), **`25`** salt okunur GET API (`+14`), `apps/web/` = `0`, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `AV-2 PLANNED_NOT_STARTED`.


## AVALANCHE-1R ve AVALANCHE-2 Durumu (26 Aralık 2026)

- **AV-1R (PR #45, `antigravity/avalanche-av1-national-terrain`):** Final HEAD `6664188b8d978ece94a237d9e79a03a65a7b6813` · Exact-Head Full CI `51976999424` **SUCCESS** (`0 B` yeni dış transfer, `77` kalıcı GeoTIFF türetim katmanı, `2.993,16 MiB` disk, `1.663,57 MiB` Peak RSS, kesin geodezik `138.738,7536 km²` vs iç türetim `138.590,6906 km²`, native `10 m` WorldCover `2,22 milyar` piksel / `21` il, `12/12` analitik test PASS, `6` AV-1R QA raporu).
- **AV-2 (Stacked Draft PR, `antigravity/avalanche-av2-historical-inventory`, `AFET360-Avalanche-AV2`):**
  - Gerçek kaynak denetimi (`9,527 MiB <= 50 MiB`, smoke `0,054 MiB <= 10 MiB`, Peak RSS `80,74 MiB <= 1 GiB`, disk `9,67 MiB <= 512 MiB`): `1` `CC-BY-3.0` tam metin PDF (`10.5194/nhess-14-1145-2014`), `6` bibliyografik doğrulama, `3` engelli kaynak (AFAD TABB & MGM `BLOCKED_PERMISSION_REQUIRED`, ReliefWeb v1 HTTP 410).
  - Envanter: `13` `SOURCE_RECORD`, `4` `RECONCILIATION_CANDIDATE` (`0` belirsiz auto-merge), `11` `CANONICAL_AVALANCHE_EVENT` (`1850s`–`2009`, `4` il), `7` AV-1R site-context DEM eşleşmesi (`release_slope = NULL`), `0/11` pozitif eğitim adayı (3 hedef) ve `negative_label_count = 0`.
  - Migration `av_0003_historical_inventory` (`32` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`39`** salt okunur GET API (`+14`), `apps/web/` = `0`, Graphify `NOT_RUN`, `REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `AV-3 PLANNED_NOT_STARTED`.


## AVALANCHE-2R ve AVALANCHE-3 Durumu (27 Aralık 2026)

- **AV-2R (PR #46, `antigravity/avalanche-av2-historical-inventory`):** Final HEAD `11405b9ef80ca7d08004c65b4cfb22fbc33ee64b` · Exact-Head Full CI `52084846342` **SUCCESS** (`0 B` yeni dış transfer, uydurma `05:25 UTC` & `00:00 UTC` kaldırıldı, IANA `Europe/Istanbul` gün/saat aralıkları, `1` bağımsız belge / `4` üst atıf / `0` `CORROBORATED_MULTI_SOURCE`, exact SHA-256 gitleaks allowlist, izole PostGIS importer & `av_0003` parity PASS, `5` AV-2R QA raporu).
- **AV-3 (Stacked Draft PR, `antigravity/avalanche-av3-snow-observations`, `AFET360-Avalanche-AV3`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - 18 kar kavramı (`snow_engine.py`), DROUGHT-6R 444 aylık ERA5-Land (`sd`/`sde`/`rsn`/`sf`/`smlt`, `0 B` ek transfer; 2021–2025 DJF `-40,81%`, JFM `-37,62%`), 6 dağlık pilotta `36` gerçek uydu sahnesi (`12` Sentinel-2 L2A + `12` MODIS Terra + `12` MODIS Aqua) + `6` Sentinel-1 IW GRD fizibilite çifti (`WET_SNOW_PROCESSING_NOT_READY`), `35,10 MiB <= 250 MiB` (smoke `2,68 MiB <= 20 MiB`), Peak RSS `787,26 MiB <= 2 GiB`, disk `30,64 MiB <= 2 GiB`.
  - Migration `av_0004_snow_observations` (`44` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`58`** salt okunur GET API (`+19`), izole PostGIS + 19 dolu API **PASS**, `41/41` avalanche pytest PASS, `apps/web/` = `0`, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `snowpack_stability_validated=false`, `weak_layer_observed=false`, `AV-4 PLANNED_NOT_STARTED`.


## AVALANCHE-3R ve AVALANCHE-4 Durumu (27 Aralık 2026)

- **AV-3R (PR #47, `antigravity/avalanche-av3-snow-observations`):** Final HEAD `6809b40f0025d00451e3bdef42f2d2f4b11b246f` · Exact-Head Full CI `52090190259` **SUCCESS** (`0 B` ek transfer, konservatif Türkiye ERA5-Land maskesi `8.613` kesişen / `8.258` geçerli kara hücresi, gerçek cross-year DJF `-42,48%` & JFM `-38,51%`, ortak destek SWE QA `E[sd]=134,32` vs `E[sde*rsn]=135,14 mm`, 36 uydu sahnesinde konservatif piksel–AOI kesişimi `0/36` taşma, Sentinel-2 grid/offset QA, MODIS/S2 `NON_EQUIVALENT_EXPLORATORY_COMPARISON`, tarihsel eşleştirme QA ve 8 AV-3R raporu).
- **AV-4 (Stacked Draft PR, `antigravity/avalanche-av4-release-susceptibility`, `AFET360-Avalanche-AV4`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - Fiziksel PRA & statik duyarlılık motoru (`pra_engine.py`, `av4.pra_susceptibility.v1`): 7 doğrulanmış DOI literatür, 3 eğim seti (Broad/Standard/Core), 3B yüzey normali VRM, pozitif Terrain Openness, 4-azimut statik Winstral `Sx`, 10 m WorldCover orman bağlamı, AV-3R 1991–2020 kar klimatolojik zarfı, 5 PRA senaryosu (A–E), sıfır sessiz ağırlık yeniden dağıtımı.
  - Gerçek hesaplama (`0 B` yeni dış transfer, Peak OS RSS `1.304,48 MiB <= 2 GiB`, disk `4,67 MiB <= 5 GiB`, `595,89 s`): `19` DEM paftası tam değerlendirildi (`11` kalıcı + `8` pencereli), `6` öncelikli pilot için `30` GeoTIFF + `6` GeoJSON (`114` `POTENTIAL_RELEASE_AREA_CANDIDATE` poligonu, `516,69 km²` planimetrik / `596,41 km²` yüzey alanı), ulusal tam fiziksel destek `%15,05` (`117.407,61 km²`), `UNASSESSED` `%84,95` (`662.635,86 km²`), `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE` (`0` ROC-AUC).
  - Migration `av_0005_release_susceptibility` (`56` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`73`** salt okunur GET API (`+15`), `54/54` avalanche pytest PASS, `18` yeni AV-4 raporu/planı, `apps/web/` = `0`, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `PRA_IS_RESEARCH_CANDIDATE_ONLY`, `STATIC_SUSCEPTIBILITY_IS_NOT_EVENT_PROBABILITY`, `AV-5 PLANNED_NOT_STARTED`.


## AVALANCHE-4R ve AVALANCHE-5 Durumu (27 Aralık 2026)

- **AV-4R (PR #48, `antigravity/avalanche-av4-release-susceptibility`):** Final HEAD `291dc9a00c4ce14e57c67ed11c42f426c657c0c3` · Exact-Head Full CI `52101327789` **SUCCESS** (`0 B` yeni dış transfer, zorunlu fiziksel eğim kapısı ile ulusal Senaryo E PRA `73.840,486 -> 18.760,008 km²`, fail-closed bulanık sözleşme ve mekânsal ızgara paritesi, `convex_hull` kaldırılarak `643` kesin raster-poligonize aday / `2.602` korunan iç delik / `0` kırpılan, pilot AOI vs DEM pafta sınırı ayrımı, kesin piksel–81 il kesişimi ile `45.038,189 km²` Türkiye dışı alan dışlandı, ERA5-Land `57.540.960` alan dışı piksel maskelemesi, WorldCover `10/3` parite + konservatif sınıf alanı agregasyonu ve 6 AV-4R QA raporu).
- **AV-5 (Stacked Draft PR, `antigravity/avalanche-av5-dynamic-triggers`, `AFET360-Avalanche-AV5`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - Dinamik meteorolojik tetikleyici motoru (`dynamic_triggers_engine.py`, `av5.dynamic_triggers.v1`): 8 doğrulanmış DOI, MET-0R ERA5-Land deaccumulation, `SF_WE_6/12/24/48/72H` (`hn24_cm=NULL`, sabit `10:1` SLR yok), kar depolama state vs flux ayrımı, saatlik rüzgâr/dairesel yön + AV-4R 4-azimut Winstral `Sx` (`ACTUAL_WIND_LOADING_NOT_VALIDATED`), `ΔT6/12/24` & donma-çözülme, fail-closed Rain-on-Snow, 6 ayrı bileşen + sıfır sessiz ağırlık dağıtımlı bileşik gösterge, strict as-of (`strict_as_of_eligible=false`) ve AV-2R 11 olay eşleştirmesi (`11/11 INSUFFICIENT_EVENT_SUPPORT`, `negative_label_count=0`).
  - Gerçek veri edinimi (`48,2615 MiB <= 250 MiB`, smoke `0,223 MiB <= 20 MiB`, `0 B` retry, Peak OS RSS `168,32 MiB <= 2 GiB`, disk `48,27 MiB <= 2 GiB`, `12,41 s`): `0 B` MET-7 yeniden kullanımı (`59` GHCN + `14` ISD), `4/4 VERIFIED_COMPLETE` saatlik ERA5-Land (`6` pilot × `3` kış epizodu = `4.320` saatlik gözlem, `528` PRA–hava crosswalk, `is_downscaling_model=false`, `native_resolution_preserved=true`).
  - Migration `av_0006_dynamic_triggers` (`68` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`93`** salt okunur GET API (`+20`), `66/66` avalanche pytest PASS, `20` yeni AV-5 raporu/AV-6 planı, `apps/web/` = `0`, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `AV-6 PLANNED_NOT_STARTED`.


## AVALANCHE-5R ve AVALANCHE-6 Durumu (27 Aralık 2026)

- **AV-5R (PR #49, `antigravity/avalanche-av5-dynamic-triggers`):** Final HEAD `5e50fd1e5a8b6d1ba6185ddd7ef68ff9c4767a02` · Exact-Head Full CI `52111409169` **SUCCESS** (`19/19`). AV-4R residual QA bellek düzeltmesi (`2.071,72 MiB → 747,34 MiB`, `36/36` pilot artifact SHA-256 bit-birebir), `EPISODE_PERIOD_SUMMARY` vs `CO_TEMPORAL_TRIGGER_CONTEXT` ayrımı, saatlik eş zamanlı rüzgâr-kar taşınımı (`snow_factor=0.5` kaldırıldı), fail-closed RoS/ısınma epizotları, deterministik kayıt kimlikleri (`4.320/4.320`, `0` çakışma), tam çok-hücreli crosswalk (`643` PRA, `26` native `0,1°` hücre, `723` benzersiz / `2.169` epizot-genişletilmiş ilişki), 4/4 NetCDF QA (`0 B` tekrar indirme) ve 6 AV-5R QA raporu tamamlandı.
- **AV-6 (Stacked Draft PR, `antigravity/avalanche-av6-runout-modeling`, `AFET360-Avalanche-AV6`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - `runout_engine.py` (`av6.runout_modeling.v1`, 8 DOI, 7 bilimsel ürün ayrımı, `535` tam iç vs `108` AOI-sınır PRA ayrımı, D8 metrik DEM güzergâh yönlendirmesi, `616/643` β-noktası, 4 kalibre edilmemiş geometrik ulaşım açısı senaryosu `28°/24°/20°/18°`, `unary_union` çift sayım koruması, `DYNAMIC_SOLVER_NOT_RUN` AvaFrame `2.2.1` fizibilitesi, `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS` doğrulama kapısı).
  - Gerçek hesaplama (`0 B` DEM, `0,91 MiB <= 180 MiB` transfer, `10,62 MiB <= 1,5 GiB` disk, Peak RSS `186,54 MiB <= 2.048 MiB`, `59,25 s`): `643/643` geçerli güzergâh, `2.572` senaryo zarfı (`S2_ALPHA24` tam iç birleşim `16,5017 km²` / tümü `23,2211 km²`; `S4_ALPHA18`'de `11,3341 km²` çift sayım önlendi), ulusal destek `%14,48` / `DATA_INSUFFICIENT_UNASSESSED` `%85,52`.
  - Migration `av_0007_runout_modeling` (`80` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`107`** salt okunur GET API (`+14`), `apps/web/` = `0`, Graphify `NOT_RUN`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `attribution_claim=false`, `AV-7 PLANNED_NOT_STARTED`.


## AVALANCHE-6R ve AVALANCHE-7 Durumu (27 Aralık 2026)

- **AV-6R (PR #50, `antigravity/avalanche-av6-runout-modeling`):** Final HEAD `a9aaace56b6bc79ba96e14b169fdf32da39e1879` · Exact-Head Full CI `52119863736` **SUCCESS** (`19/19`). Dört ayrı mesafe metriği (`along_track`, `horizontal_start_to_endpoint`, `vertical_drop`, `local_step`), Bakkehøi, Domaas & Lied (1983, n=206) `α = 0,96β - 1,4°` (`FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE`, `632/643` β-noktası), sıkı aşağı yönlü D8 (gizli `-0,05` tırmanma kaldırıldı, 6 sonlanma statüsü, `0` kenar sansürlü güzergâh), tarafsız 4 senaryo kimliği (`ANGLE_28/24/20/18_RESEARCH`, `0,0°` tolerans, `0/1/2 px` duyarlılık, `0` monotonluk ihlali), Hakkâri çoklu tohum QA (`0,5574×` / `0,6721×`), yönelim-güvenli geodezik alan + 81 gerçek il kesişimi (`9` il: 6 atanmış + Artvin, Kayseri, Trabzon taşmaları), `40` tam V2 artifact (`78,39 MiB`, `0 B` transfer, `495,07 MiB` RSS, determinizm round-trip `PASS`), AV-5R crosswalk uzlaştırması (`233,3564` vs `232,8547 km²`; `26` geometrik vs `6` serili hücre) ve 7 AV-6R QA raporu tamamlandı.
- **AV-7 (Stacked Draft PR, `antigravity/avalanche-av7-exposure-impact`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - `exposure_engine.py` (`av7.exposure_research.v1`, `EXPOSURE_RESEARCH_OVERLAY_ONLY`, 7 bilimsel ürün ayrımı, 6 DOI, STRtree mekânsal indeks, OSM `building:part`/relation çift sayım koruması, yüzey vs yeraltı tünel ayrımı, kütle-korunumlu WorldPop 100 m yerleşik nüfus, `RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY` ve 5 çapraz afet devir sözleşmesi).
  - Gerçek kontrollü edinim (`0 B` DEM, smoke `0,175 MiB <= 20 MiB`, toplam transfer `27,10 MiB <= 150 MiB`, `0 B` hata/retry, disk `27,65 MiB <= 2 GiB`, Peak RSS `491,93 MiB <= 2.048 MiB`, `75,28 s`, determinizm round-trip `PASS`): 6 pilot Overpass ODbL-1.0 (`4.482` bina, `274` yerleşim, `4.048` yol / `1.495,992 km`, `304` kritik altyapı) + WorldPop 2020 100 m constrained (`CC-BY-4.0`, `19,56 MiB`).
  - Dört senaryo ayrı maruziyet (`28° → 18°` tüm 643 PRA): `0 → 3 → 25 → 32` benzersiz bina, `4 → 9 → 28 → 35` yerleşim, `7,58 → 22,63 → 42,49 → 55,68 km` yüzey yolu (`0,00 m` tünel), `4 → 7 → 10 → 12` kritik altyapı, `18,52 → 1.417,80 → 1.482,10 → 1.509,04` tahmini yerleşik nüfus. Üç ayrı kapsam: AV-4R `%14,48` / AV-6R `%0,0886` / AV-7 `%0,1718` (`72/81` il `INSUFFICIENT_TERRAIN_SUPPORT`).
  - Migration `av_0008_exposure_research` (`92` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`122`** salt okunur GET API (`+15`), `apps/web/` = `0`, Graphify `NOT_RUN`, `AV-8 PLANNED_NOT_STARTED`.


## AVALANCHE-7R ve AVALANCHE-8 Durumu (27 Aralık 2026)

- **AV-7R (PR #51, `antigravity/avalanche-av7-exposure-impact`):** Final HEAD `041cf57c1f356c7f3545aafe969bd05fa4ce4f8d` · Exact-Head Full CI `52125958201` **SUCCESS** (`19/19`). Doğrudan ulusal birleşim WorldPop hesabı (`delta=0,000000`), 4 raster destek statüsü (`NO_RASTER_SUPPORT=NULL`), 28°–24° farkının hücre bazlı kök nedeni (`%96,83` Palandöken 4 BSGM hücresi), 5 OSM envanter tamlık statüsü (`hakkari_cilo = QUERY_SUCCESS_NO_MAPPED_ASSETS`), 10-eksenli deterministik kimlik (`4.280/4.280`, `0` çakışma), `17` multipolygon iç halkası, 81 il × 4 senaryo × 2 grup (`10` kısmi pilot destekli, `71` `INSUFFICIENT_TERRAIN_SUPPORT`), 5 tarihsel konumsal belirsizlik statüsü (`7 LOCATION_UNCERTAIN`, `4 MISSING_LOCATION`), V2 tam artifact (`54c6ce1b...`, `0 B` transfer, `1,62 MiB` disk, Peak RSS `515,86 MiB`, determinizm `PASS`) ve 7 QA raporu tamamlandı.
- **AV-8 (Stacked Draft PR, `antigravity/avalanche-av8-model-verification`, `AFET360-Avalanche-AV8`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - `verification_engine.py` (`av8.model_verification.v1`, `10` doğrulanmış literatür kaydı, 6 bağımsız bilimsel ürün, 11 kanonik olay / 13 kaynak kayıt etiketi denetimi: `0` mekânsal / `6` zamansal / `2` met / `0` runout / `5` etki, `0` doğrulanmış negatif -> `INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`, 9-alanlı strict-as-of `RETROSPECTIVE_RESEARCH_ONLY`, kronolojik/embargo + leave-massif-out/spatial-block leakage testleri, 7 baseline `fit_permitted=false`, PRA/runout/deterministik/kategorik/olasılıksal metrik QA, cluster/season/spatial-block bootstrap, 7 kalibrasyon yöntemi `NOT_CALIBRATED`, 6×12 model hazırlık matrisi ve 9 kategorili prospective capture planı).
  - Gerçek çalışma (`0 B` dış transfer, `0 B` DEM, `37,2 KiB` disk, Peak RSS `74,03 MiB`, `0,02 s`, determinizm `61f33f36...` `PASS`), `av_0009_model_verification` (`104` çığ tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`138`** salt okunur GET API (`+16`), `apps/web/` = `0`, Graphify `NOT_RUN`, 14 değişmez bilimsel statü korundu, `AV-9 PLANNED_NOT_STARTED`.


## AVALANCHE-8R ve AVALANCHE-9 Nihai Backend Denetimi Durumu (27 Aralık 2026)

- **AV-8R (PR #52 `antigravity/avalanche-av8-model-verification`):** Final HEAD `69512f507656a2a5fd9bf4de5ccb738fa5c4043d` · Exact-Head Full CI `52130568224` **SUCCESS** (`19/19`). `verification_engine.py` (`av8r.model_verification.v2`) ve `scripts/avalanche_av8_pipeline.py` üzerinde R01–R16 kritik kapıları geçirildi; gerçek AV-2R/AV-5R/AV-6R V2/AV-7R V2 artifact'larından dinamik türetilen AV-8R V2 özeti + dış manifest (`eef8a0df...` / `ac9289d9...` / `177ada97...`, 2 bağımsız koşu determinizm `PASS`, `0 B` transfer, `56,01 KiB` disk, `75,51 MiB` RSS) ve 7 AV-8R QA raporu teslim edildi.
- **AV-9 (`antigravity/avalanche-av9-final-backend-review`, `AFET360-Avalanche-AV9`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - `scripts/avalanche_av9_artifact_importer.py` (varsayılan `DRY_RUN`, `afet360_test_*` zorunlu izolasyon kilidi, `8/8` aktif artifact SHA-256 & lisans allowlist, aktif/superseded ayrımı, idempotent import & rollback).
  - Gerçek izole PostGIS (`afet360_test_av9`, `postgis/postgis:17-3.6`, `--rm`, `0` kalıcı DB yazımı): `av_0001_foundation` → `av_0009_model_verification` (`104` tablo, `0 BYTEA`, `7` GiST, `47` FK) `upgrade → downgrade → re-upgrade` `PASS`, `afet360_app` SELECT-only `PASS`, rollback atomikliği `PASS`, idempotent AV-9 + AV-2R gerçek import `PASS`, canlı API `131/131` HTTP `200` (`23` populated, `108` empty), `422` & `503` `PASS`.
  - Çalışan `/openapi.json` paritesi: **`138/138`** salt okunur `GET` endpoint'i korundu.
  - 11 zorunlu AV-9 final raporu + 8 zorunlu Codex `AV-FE-01` frontend devir belgesi (`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`) teslim edildi.
  - `apps/web/` = `0` değişiklik, diğer afet modüllerinde `0` runtime değişikliği, Graphify `NOT_RUN`, 14 değişmez bilimsel statü korundu, main merge yapılmadı.


## TSUNAMI-0 Ulusal Tsunami Bilimsel ve Teknik Temel Durumu (28 Aralık 2026)

- **Taban:** PR #53 (`antigravity/avalanche-av9-final-backend-review`, Exact HEAD `4167f9ebf00f963adbd51c4abee3fcfc800a15d9`, Full CI `52132446830` SUCCESS, `av_0009_model_verification`).
- **Branch / Worktree:** `antigravity/tsunami-ts0-foundation` (`AFET360-Tsunami-Foundation`, Stacked Draft PR → PR #53).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`TSUNAMI-1: PLANNED_NOT_STARTED`**.
- **Teslimat:** `apps/api/afet360_api/tsunami/` (26 kavram, 8 ürün sınıfı, 23 fail-closed kaynak, 28 dikey datum korumalı değişken, 13 fiziksel/sayısal yöntem, 20 alanlı kanonik tarihsel olay sözleşmesi, 81 il / 28 kıyı ili / 7 kıyı ve sınır ötesi kaynak sistemi, 4 salt okunur çapraz afet handoff'u, **`11`** salt okunur `/api/v1/tsunami/*` GET API), `ts_0001_foundation` additive migration (**`13`** tablo, `0 BYTEA`, `1` GiST, `afet360_app` SELECT-only), `tests/tsunami/test_ts0_foundation.py` (`33/33` TSUNAMI + regresyon pytest PASS, Ruff `0`, Mypy `0`), izole PostGIS `upgrade → downgrade → re-upgrade` & SELECT-only QA **PASS** (`17,56 s`, Peak OS RSS `103,90 MiB`), canlı metadata prob transferi `7.217 B` (`<= 20 MiB`, TLS `verify=True`), 13 zorunlu `TSUNAMI_*` dokümanı.
- **Korunan Sınırlar:** `apps/web/` = `0`, diğer tüm afet çalışma hatları (Earthquake PR #7, Flood PR #10–13, Landslide PR #14–18/#25, Meteorology PR #19–30, Drought PR #31–44, Avalanche PR #43–54, Wildfire Colab/Drive) ve kalıcı DB'ler korundu, Graphify `NOT_RUN`, tüm değişmez bilimsel statüler (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_tsunami_warning=false` vb.) korundu.


## TSUNAMI-0R + TSUNAMI-1 Ulusal Kıyı Coğrafyası ve Gerçek Batimetri/Topografya Durumu (28 Aralık 2026)

- **TSUNAMI-0R (PR #55 `antigravity/tsunami-ts0-foundation`):** Final HEAD `14e935054f461d427822590d1c8e191216a03e81` · Exact-Head Full CI **`52283597414` SUCCESS** (`0 B` yeni ham transfer, 12 alanlı dikey datum dönüşüm kanıtı, 34 alanlı tarihsel olay sözleşmesi, 10 erişim statüsü, `PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION`, `ts_0002_ts0r_hardening` additive migration, 4 QA raporu).
- **TSUNAMI-1 (`antigravity/tsunami-ts1-national-coastal-bathymetry`, worktree `AFET360-Tsunami-TS1`, base = `14e93505...`):**
  - **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`TSUNAMI-2: PLANNED_NOT_STARTED`**.
  - **Ulusal Kıyı Coğrafyası:** 81 il `geoBoundaries ADM1 TUR` + `Natural Earth 10m` (`5,17 MiB`) ile 8 sınıflı sınır ayrımı; **`28/81`** kıyı ili (`GEOMETRICALLY_RECONCILED_EXACT_MATCH`), tekilleştirilmiş WGS84 geodezik kıyı uzunluğu **`8.933,968 km`** (ölçek bağımlı), 7 deniz sistemi (`PROVISIONAL_RESEARCH_BOUNDARY`), 1/5/10 km araştırma tamponları.
  - **Gerçek Veri Edinimi (`765,28 MiB <= 1.000 MiB`, disk `872,81 MiB <= 3 GiB`, `0 B` retry/failed, `433,09 s`):** `GEBCO_2020` 15s (`30,41 MiB`), `EMODnet DTM 2024` 4 havza (`180,03 MiB`), `Copernicus DEM GLO-30` DSM (`9` yerel yeniden kullanım `0 B` + `25` yeni `549,62 MiB`, `17` eksik pafta raporlandı).
  - **QA & Dikey Datum:** 12-kapı sentetik+gerçek Raster QA PASS, GEBCO–EMODnet `LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON`, boğaz/liman `INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`, dikey datum `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` (`0` sabit offset), `88 × 9` ulusal kapsama matrisi.
  - **Altyapı & API:** `ts_0003_ts1_coastal_bathymetry` (**`24`** tablo, `0 BYTEA`, `3` GiST, `afet360_app` SELECT-only), **`25`** salt okunur GET API (`11` korunmuş + `14` yeni), 16 zorunlu TSUNAMI-1 raporu/TSUNAMI-2 planı.
  - **Korunan Sınırlar:** `apps/web/` = `0`, diğer afet çalışma hatları ve kalıcı DB'ler korundu, Graphify `NOT_RUN`, tüm 14 değişmez bilimsel statü korundu, main merge yapılmadı.


## TSUNAMI-1R → TSUNAMI-9 Master Backend Tamamlama Durumu (28 Aralık 2026)

- **Genel Statü:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Codex Frontend Devri (`TS-FE-01`):** **`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`**
- **Nihai Migration Head:** `ts_0010_ts8_verification` (`56` tsunami tablosu, `0 BYTEA`, `3` GiST, `17` FK, `afet360_app` SELECT-only)
- **Nihai Salt Okunur API:** **`60 / 60`** GET endpoint (`0` write route; izole PostGIS üzerinde `36` populated + `24` empty = `60/60` HTTP `200 OK`)
- **Yeni Master Transfer:** **`455,6387 MiB <= 1.000 MiB`** (`0 B` failed/retry); `30/30` disk artifact SHA-256 doğrulandı; `apps/web/` = `0`; Graphify = `NOT_RUN`; tüm değişmez bilimsel sınır bayrakları (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_tsunami_warning=false`, `INUNDATION_MODEL_BLOCKED_INPUTS`, `CONTRACT_ONLY_NOT_ACTIVE`) korundu.

| INTEGRATION-01 (Multi-Hazard Backend Consolidation) | REVIEW_REQUIRED_WITH_LIMITATIONS | 28 Aralık 2026: 7 afet backend modülü (`Earthquake PR #7 backend-only`, `Flood PR #12`, `Landslide PR #18`, `Meteorology PR #29`, `Drought PR #42`, `Avalanche PR #53`, `Tsunami PR #64`) tek izole dalda (`antigravity/integration-01-multihazard-backend`) birleştirildi. Tekil Alembic head `int_0002_permissions_and_audit` (69 revizyon, 9 şema, 488 tablo, 0 drift), 10 Kuraklık-5 uydu/bitki tablosu `SELECT` onarımı, kısıtlı `afet360_importer` rolü, `742` GET OpenAPI endpoint (`0` çakışma), Kuraklık 6 sorgu + Çığ `terrain/coverage` 503 çözümleri, ortak importer + idempotency, 11 cross-hazard sözleşmesi ve 81 il coğrafya sicili doğrulandı. `apps/web/` 0 değişiklik; Wildfire Kaggle hattı izole korundu. [Nihai Rapor](reports/INTEGRATION_01_FINAL_REPORT.md) |

| INTEGRATION-01R (Scientific Import Hardening & Historical DB Population) | REVIEW_REQUIRED_WITH_LIMITATIONS | 28 Aralık 2026: PR #66 üzerinde ortak importer (`artifact_registry.py`, `importer.py`) fail-closed manifest hash ayrımı, lisans allowlist, 6 artifact sınıfı, 28 canlı PostGIS doğrulamalı `DATASET_TABLE_CONTRACTS` (SPI→satellite yanlış eşlemesi kapatıldı), `LOADER_NOT_REGISTERED` / `EMPTY_SOURCE` / `IDEMPOTENT_NOOP` ayrımı, savepoint rollback ve `AuditWriteError` ile sertleştirildi. İzole `afet360_test_int01r` PostGIS'te 7 afet gerçek arşivi aktarıldı (**341.347** afet satırı, **96** dolu tablo, Pass 2 **+0** duplicate, `42 MiB` `pg_dump`/`pg_restore` PASS). Canlı `742` GET API taraması (`afet360_app`): `104` `POPULATED`, `421` `EMPTY`, `110` `METADATA_ONLY`, `0` `503/500`. `apps/web/` 0 değişiklik; `0 B` indirme. [Import Raporu](reports/INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md) · [Parity](reports/INTEGRATION_01R_ARTIFACT_PARITY_REPORT.md) · [Kabul Matrisi](reports/INTEGRATION_01R_ACCEPTANCE_MATRIX.md) |

## INTEGRATION-02 · 28 Aralık 2026 · Codex

REVIEW_REQUIRED_WITH_LIMITATIONS · [Taslak PR #67](https://github.com/ErdemYy/AFET360/pull/67) · [Birleşik frontend raporu](reports/INTEGRATION_02_FRONTEND_REPORT.md) · [Kabul matrisi](reports/INTEGRATION_02_ACCEPTANCE_MATRIX.md)

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır.

Görsel sürümün backend tabanı `1f174e4`. Teknik doğrulama için [PR #66](https://github.com/ErdemYy/AFET360/pull/66) INTEGRATION-01R sürümü `689ed627308e4c00b08adb4fc1473e735ed15ef9` kullanıldı. [Full CI 52337786134](https://github.com/ErdemYy/AFET360/actions/runs/52337786134) aynı SHA üzerinde SUCCESS, 19/19 PASS. Birleşik regresyon commit’i `4a95769c0c9199e17a87aa5bee4184306eaeaf62`. Görsel kabul HEAD’i değişmedi. Birleşik dalda 23/23 entegrasyon testi geçti. Dolu geçici DB ile ayrı deprem Playwright koşusunda 28 geçti, 3 başarısız, 1 atlandı. [Kümeleme ve ESHM20 eksikleri](reports/INTEGRATION_02_API_PARITY_REPORT.md) açık. Kalıcı bilimsel veri aktarımı, uzun süreli bellek kararlılığı ve model doğrulaması açık. PR #67 açık ve taslak. Yeni faz başlatılmadı.

| INTEGRATION-03 + LIVE-0 (Final Integration Hardening & National Live Data Foundation) | REVIEW_REQUIRED_WITH_LIMITATIONS | 29 Aralık 2026: PR #67 (`ae5b978`) tabanlı izole `antigravity/integration-03-live0-foundation` dalında EQ-BE2 (`APPROXIMATE_SPARSE_KNN_MST` 11.026 olay), EQ-BE3 (`252` ESHM20 eğri + `8` COG raster) ve EQ-BE4 (`15/15` artçı ayrıntı HTTP 200) eksik aktarımı kapatıldı. İzole kalıcı araştırma DB altyapısı (`compose.research.yaml`, `integration03_research_db_provision.py`) `359.471` afet satırı (`102` dolu tablo, `258,0 MiB`, `42,46 MiB` `pg_dump`/`pg_restore` `exact_parity=true`) ile doğrulandı. `742` mevcut + `6` eklemeli `/api/v1/live/*` = `748` GET tam muhasebe (`124` dolu, `0` 5xx). LIVE-0 ortak edinim motoru (`29` kaynak / 8 afet, 8 zaman alanı, `live_scheduler_active=false`) ve 3 izole pilot (USGS `4,48 KiB` Pass 2 `304`, Open-Meteo `3,23 KiB`, IOC `3,76 MiB`; toplam `3,77 MiB <= 30 MiB`) doğrulandı. `apps/web/` 0 değişiklik. [Regresyon](reports/INTEGRATION_03_REGRESSION_REPORT.md) · [DB](reports/INTEGRATION_03_DATABASE_READINESS_REPORT.md) · [API](reports/INTEGRATION_03_API_PARITY_REPORT.md) · [LIVE-0 Kabul](reports/LIVE_0_ACCEPTANCE_MATRIX.md) |

| LIVE-0R + LIVE-1 (Reliable Continuous Multi-Hazard Data Acquisition) | REVIEW_REQUIRED_WITH_LIMITATIONS | 29 Aralık 2026: PR #68 (`a49d2375`) tabanlı izole `antigravity/live1-continuous-acquisition` dalında LIVE-0R HTTP istemcisi (akış transfer bütçesi, Content-Length ön kontrol, failed/retried byte muhasebesi, decompression bomb, 429 Retry-After saniye+HTTP-date, non-retryable 4xx, TLS/SSRF/post-redirect doğrulama, persistent rate-limit, pagination) sertleştirildi. Additive `live_0001_continuous_acquisition` migration (`live` şeması, 10 tablo, 0 `BYTEA`, `afet360_app` SELECT-only, `afet360_live_ingestor` 0 DELETE/TRUNCATE, append-only immutability tetikleyicileri) ve varsayılan kapalı kontrollü `LiveAcquisitionScheduler` (sentetik saat + restart/stale-lease QA) teslim edildi. İzole `afet360_test_research` PostGIS üzerinde 3 izinli kaynakla kontrollü gerçek pilot (18/18 başarılı çağrı, `4,74 MiB <= 100 MiB`, `43,73 sn`, `70,87 GiB` boş disk; USGS `6` olay, Open-Meteo `240` tahmin/5 nokta, IOC SLSMF `60` katalog + `1.425` gerçek deniz seviyesi ölçümü; Pass 2 `1.470` mükerrer atlama, konteyner restart 10/10 tablo paritesi PASS) tamamlandı ve zamanlayıcı güvenle durduruldu. Toplam OpenAPI `756` GET (`748` korundu + `8` eklemeli, `0` mutasyon; 14/14 canlı `/api/v1/live/*` HTTP 200). Deprem regresyon kapanışı: dolu izole DB (`359.491` bilimsel + `3.352` canlı satır) üzerinde **3/3** gerçek Playwright testi PASS (`16,9 sn`) ve **15/15** artçı ayrıntı HTTP 200 PASS. `apps/web/` 0 değişiklik; Wildfire Kaggle/Drive izole; Graphify `NOT_RUN`. [LIVE-0R QA](reports/LIVE_0R_INGESTION_QA_REPORT.md) · [DB](reports/LIVE_1_DATABASE_REPORT.md) · [Gerçek Pilot](reports/LIVE_1_REAL_ACQUISITION_REPORT.md) · [Kabul](reports/LIVE_1_ACCEPTANCE_MATRIX.md) · [LIVE-2 Devir](reports/LIVE_2_FRONTEND_HANDOFF.md) |


## LIVE-2: Birleşik Çoklu Afet Canlı Veri Entegrasyonu ve Kontrol Merkezi (29 Aralık 2026)

- **Görsel Kabul:** **`USER_VISUAL_ACCEPTED`** (29 Aralık 2026 · Kabul edilen görsel HEAD: `f12f621a716967b1579eb4273db01ab12b5ace3c`, Exact-Head Full CI `52511986791` — SUCCESS, 19/19 PASS)
- **Bilimsel ve Teknik Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`PRODUCTION_READY` veya `CLOSED` ilan edilmez)
- **Dal / Worktree:** `antigravity/live2-unified-live-integration` · `AFET360-Live-2` (Taban: PR #70 `657ec5f23f1b05d04533b265d8cddf153c39eaff`, PR #67 `468746b` atasal doğrulamalı)
- **Teslimat:** Same-origin `/api/live/*` BFF proxy (14 GET allowlist), `/live` Canlı İzleme Merkezi (Türkiye haritası, 6 gerçek USGS deprem + revizyon, 5 ayrık Open-Meteo pilot noktası 48s grafikleri, UNESCO IOC 60 katalog vs 1.425 gerçek ölçüm serisi, 30 kaynak sağlık/tazelik matrisi, 7-boyutlu zamanlayıcı çalışma zamanı), mevcut 68 afet ekranı korunarak 7 afet modülüne canlı bağlantılar, minimal salt okunur `scheduler_runtime` / `measurement_stations` / `location_key` backend iyileştirmesi (`756` GET, `0` yeni migration, `0 B` yeni dış transfer).
- **Bilimsel Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `live_scheduler_active=false` (`STOPPED_CONFIG_DISABLED`), Wildfire Kaggle/PR #69 tam izole, Graphify `NOT_RUN`.
- **Raporlar:** `LIVE_2_UNIFIED_INTEGRATION_REPORT.md`, `LIVE_2_FRONTEND_REPORT.md`, `LIVE_2_API_PARITY_REPORT.md`, `LIVE_2_RUNTIME_STATUS_REPORT.md`, `LIVE_2_VISUAL_QA_REPORT.md`, `LIVE_2_CROSS_HAZARD_REGRESSION_REPORT.md`, `LIVE_2_ACCEPTANCE_MATRIX.md`, `LIVE_2_LIMITATIONS_REGISTER.md`, `MODEL_00_DATA_READINESS_HANDOFF.md`.


## MODEL-00: Ulusal Çoklu Afet Bilimsel Veri ve Model Yeterlilik Denetimi (29 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-01 NOT_STARTED`)
- **Dal / Worktree:** `antigravity/model00-national-data-readiness` · `AFET360-Model-00` (Taban: PR #71 görsel kabul checkpoint'i `363b66d21acc6d563eb42d75534d9df73d58abb4`)
- **Kapsam:** 8 afet × `34` ayrık bilimsel ürün denetimi, `39` kayıtlı artifact streaming SHA-256 doğrulaması, `81` il × `8` afet × `7` kapsam boyutu (`648` satır) matrisi, donanım ölçümü (`Ryzen 7 7735HS`, `15,25 GiB` RAM, `RTX 4050 6 GiB`, `66,70 GiB` boş disk), 14 zorunlu rapor + `model_00_readiness_matrix.{json,csv}` + `model_00_81_province_coverage.csv`.
- **Korunan Sınırlar:** `apps/web/` = `0`, `apps/api/` = `0`, migration = `0`, yeni ham transfer = `0 B`, Wildfire Kaggle/PR #69 tam izole, `main` merge yapılmadı, Graphify `NOT_RUN`.
- **Raporlar:** `MODEL_00_FINAL_DATA_READINESS_REPORT.md`, `MODEL_00_SCIENTIFIC_ARTIFACT_INVENTORY.md`, `MODEL_00_NATIONAL_81_PROVINCE_COVERAGE_REPORT.md`, `MODEL_00_LABEL_ADEQUACY_REPORT.md`, `MODEL_00_TEMPORAL_LEAKAGE_REPORT.md`, `MODEL_00_SPATIAL_GENERALIZATION_REPORT.md`, `MODEL_00_CROSS_HAZARD_FEATURE_MATRIX.md`, `MODEL_00_MODEL_CANDIDATE_REGISTRY.md`, `MODEL_00_VALIDATION_PROTOCOL.md`, `MODEL_00_SOURCE_LICENSE_GAP_REPORT.md`, `MODEL_00_TARGETED_ACQUISITION_PLAN.md`, `MODEL_00_COMPUTE_BUDGET_REPORT.md`, `MODEL_00_ACCEPTANCE_MATRIX.md`, `MODEL_01_IMPLEMENTATION_HANDOFF.md`.


## MODEL-01: Ulusal Ortak Veri Tamamlama ve Bilimsel Referans Model Hazırlığı (29 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`)
- **Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (Taban: PR #72 `d890435fa91e06f42359e23f402a275be5c5b186`, Full CI `52537249978` SUCCESS)
- **MODEL-01A (Ulusal ERA5 Edinimi & 13-Kapılı QA):** Smoke `3/3 VERIFIED_COMPLETE` (`0 B` tekrar); ulusal üretim `0/105` tamamlandı, `1/105` (`era5_tr_tmax_1991`, CDS ID `8b078231-32d7-40c8-ab24-217fd84a32e9`) ECMWF sunucusunda `RUNNING` (`MAX_CONCURRENT_CDS_REQUESTS=1`, `verify=True`, `PARTIAL / IN_PROGRESS_PROVIDER_QUEUE`). Kalıcı MET-3 defteri: `75.328.263 B` (`71,84 MiB`) kullanıldı; kalan `1.266.849.017 B` (`1,180 GiB`) toplam / `1.073.659.641 B` (`1.023,92 MiB`) `era5_core`. İndirilen `3/3` pakette 13/13 bilimsel QA PASS (`Tmax>=Tmin` `1.085/1.085`, `0` ihlal); `DROUGHT-2R` aylık provenance (`2a6ab492...`) korundu.
- **MODEL-01B (Ulusal DEM Envanteri & Planı — `0 B` indirme):** Türkiye 81 il `1°×1°` ayak izi `118` pafta; `63/118` (`%53,39`) benzersiz ham GLO-30 diskte mevcut (`18` tam il, `50` kısmi il, `13` paftasız il; `4` tekrarlı pafta = `120,06 MiB` fazlalık; `139` türev raster = `2.725,18 MiB`); `55` eksik pafta için `4` bölgesel paketlik `~1,44 GiB` GLO-30 / `~163,5 MiB` GLO-90 edinim planı üretildi (`PLANNED_NOT_STARTED_APPROVAL_REQUIRED`). `DSM` vs `DTM` ve `EGM2008` (`EPSG:3855`) ayrımı korundu.
- **MODEL-01C (Referans Model Hazırlığı — `0 B` transfer, `0` yeni ML eğitimi):** `DR-P1` (81 il / 115 havza, `1/2/3/6` ay vade, embargo $\max(L, k-1)$), `EQ-P1/P2` (`103.832` olay / `15` dizi), `LS-P1` (Rize PU + 5-katlı mekânsal blok CV, `0` sahte negatif), `AV-P1` (`643` PRA vs `0/11` eğitilebilir olay) ve `TS-P1/P2` (`90` USGS + Okada/LSWE) için `16/16` aktif artifact SHA-256 doğrulandı.
- **Korunan Sınırlar:** `apps/web/` = `0`, migration = `0`, `main` merge = `0`, Wildfire PR #69/Drive/VIIRS (`0 B`) tam izole, Peak RSS `200,15 MiB <= 2 GiB`, boş disk `65,68 GiB >= 5 GiB`, Graphify `NOT_RUN`.
- **Raporlar:** `MODEL_01_ERA5_ACQUISITION_REPORT.md`, `MODEL_01_ERA5_SCIENTIFIC_QA_REPORT.md`, `MODEL_01_SHARED_FEATURE_INVENTORY.md`, `MODEL_01_NATIONAL_DEM_PLAN.md`, `MODEL_01_RESEARCH_BASELINE_READINESS.md`, `MODEL_01_REMAINING_DATA_GAPS.md`, `MODEL_01_TRANSFER_AND_COMPUTE_REPORT.md`, `MODEL_01_ACCEPTANCE_MATRIX.md`, `MODEL_02_TRAINING_HANDOFF.md`.


## MODEL-01R: Ulusal Ortak Veri Tamamlama (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`)
- **Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73 · Başlangıç HEAD `6c30d2caa5604067d4fa4d00dc45fd38a1a2435c`, Full CI `52543268338` SUCCESS)
- **ERA5 Günlük Ulusal Arşiv:** `3/3` smoke `VERIFIED_COMPLETE` (`0 B` tekrar); **`2/105`** ulusal paket `VERIFIED_COMPLETE` (`era5_tr_tmax_1991` `8b078231-...` `1.517.688 B` + `era5_tr_tmin_1991` `9b960726-...` `1.544.259 B`; `Tmax>=Tmin` `778.545/778.545` `0` ihlal, `0` NaN/Inf, `DROUGHT-2R` aylık provenance izole); **`1/105`** `QUEUED` (`era5_tr_prcp_1991`, CDS ID `27df0cb6-2b05-4001-bacf-3d27020e20d7`); `102/105` `NOT_SUBMITTED`. MET-3 kalıcı defter: `78.390.210 B` (`74,76 MiB / 1,25 GiB`; `era5_core` `3,00 MiB / 1,00 GiB`).
- **Ulusal Copernicus DEM GLO-30 (`<= 1,6 GiB` Kesin Tavan):** Mevcut `63/118` pafta SHA-256 & QA PASS (`4` duplicate `120,06 MiB` `identical_sha256=true` yeniden indirilmedi). `N37E031` smoke kapısı PASS; **`43`** yeni GLO-30 paftası (`DEM-BATCH-1` `11/11`, `DEM-BATCH-2` `15/15`, `DEM-BATCH-3` `15/15`, `DEM-BATCH-4` `2/14`) `1.716.947.903 B` (**`1,5990 GiB <= 1,6000 GiB`**, `0 B` retry, GLO-90 fallback yok) ile indirildi ve doğrulandı. Toplam **`106 / 118` (`%89,83`)** pafta; 81 il gerçek geometrik kesişimi: **`65/81` tam** (`18→65`), **`14/81` kısmi**, **`2/81` eksik** (Ardahan, Iğdır); `DEM-BATCH-4`'teki son `12` pafta (`~0,50 GiB`) kullanıcı bütçe onayı olmadan indirilmedi.
- **Ortak Ulusal Arazi Özellikleri:** `106/106` pafta için sınırlı bellekli (`OS Peak RSS = 1.686,46 MiB <= 2 GiB`, `1.883,43 sn`, boş disk `47,38 GiB >= 5 GiB`) 6-bantlı 30 m GeoTIFF yığını (`8,57 GiB` `.local/` içinde, Git/BYTEA dışı) ve `shared_terrain_registry.json` (`8` afet tüketicisi, `358/424` halo kenarı, `0` kenar NoData, `DSM != DTM`, `EGM2008`, DEM tek başına ulusal model/tsunami su basması için yetersiz) üretildi.
- **Orman Yangını `WF-DATASET-R3` & 8 Afet Hazırlığı:** Kullanıcı Kaggle kanıtı (`8.189/8.189` VIIRS, `36/36` partisyon, `227.168` örnek, `595` pos / `156.835` neg / `69.738` hariç, `439` olay grubu, `0` sızıntı, `0 B` VIIRS) bağımsız Drive denetimi yapılmadığı notuyla kaydedildi; PR #69 ve LightGBM güvenlik engeli korundu.
- **Korunan Sınırlar & Teslimatlar:** `apps/web/` = `0`, migration = `0`, `main` merge = `0`, Graphify = `NOT_RUN`; 10 zorunlu `MODEL_01R_*` & `MODEL_02_TRAINING_HANDOFF.md` raporu + `scripts/model01r_national_completion.py` + `tests/integration/test_model01r_national_completion.py`.


## MODEL-01R-FINAL: Ulusal Arazi Tamamlama ve Kaggle Eğitim Devri (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`)
- **Ulusal Copernicus DEM GLO-30 (`<= 0,60 GiB` Ek Tavan):** Mevcut `106` pafta korundu (`0 B`); `8` yeni `DEM-BATCH-4` paftası (`325.996.720 B` / **`0,3036 GiB <= 0,6000 GiB`**, `0 B` retry) indirildi ve doğrulandı. Ermenistan/Azerbaycan sınırındaki `4` pafta (`N39E044`, `N40E043`, `N40E044`, `N41E043`) Copernicus DEM GLO-30 Public'te **`HTTP 404 Not Found`** (`UNAVAILABLE_UPSTREAM_404_GLO30_PUBLIC`, GLO-90 fallback yok). Toplam **`114 / 118` (`%96,61`)** = erişilebilir kamu GLO-30 paftalarının `%100`'ü; 81 il kapsamı **`76` tam / `5` kısmi** (Ardahan, Ağrı, Iğdır, Kars, Van) / **`0` eksik**.
- **Artımlı Ortak Arazi Özellikleri:** Yeni `8` pafta + komşu halo etkilenen `12` pafta = `20` pafta yeniden hesaplandı (`114/114` 6-bantlı 30 m GeoTIFF, `9,39 GiB` `.local/`, `396/456` halo kenarı, `452,15 sn`, OS Peak RSS `1.687,47 MiB <= 2 GiB`, boş disk `45,25 GiB`).
- **ERA5:** `2/105` ulusal + `3/3` smoke korundu; `era5_tr_prcp_1991` (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) CDS kuyruğunda (`QUEUED`), dürüst kısmi statü korundu.
- **MODEL-02 Kaggle Devri & Sınırlar:** `MODEL_01R_FINAL_REPORT.md` ve `MODEL_02_KAGGLE_TRAINING_HANDOFF.md` teslim edildi; `WF-DATASET-R3` (`227.168` örnek) yeniden üretilmedi (`0 B` VIIRS), Drive doğrulaması ve LightGBM güvenlik engeli korundu; `apps/web/` = `0`, migration = `0`, main merge = `0`, Graphify = `NOT_RUN`.


## MODEL-02R-WF: Gerçek Orman Yangını Eğitimi Öncesi Son Doğrulama ve DR-P1 Kaydı (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`, `raw_viirs_redownload=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`)
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74)
- **Tamamlanan Gerçek Kuraklık Eğitimi (DR-P1 — Korundu, Değiştirilmedi):**
  - Run ID: `dr-p1-20261230T113914Z-a872cc2f` · Durum: `COMPLETED_RESEARCH_RUN`
  - Kapsam: `NATIONAL_AGGREGATE_SPI3_BASELINE` (81 il için ayrı model eğitildiğini iddia etmez; Drive artifact bağımsız doğrulaması yapılmamıştır).
  - `20` model varyantı, `20/20` serialization round-trip PASS; 4 vadede validation üzerinden seçilen model: `AR/ARIMA`.
  - Test RMSE (Persistence 4 vadede geçildi): 1 ay `0.630393`, 2 ay `0.766904`, 3 ay `0.837766`, 6 ay `0.861767`.
- **WF-DATASET-R3 (Muğla Pilot AOI) Gerçek Veri & Feature Sözleşmesi:**
  - PR #69 (`ad8af8675e72368161779b40ad97aacc77e96655`) üreticisiyle 1-1 uyum: 36 Parquet partisyonu, `227.168` toplam örnek (`595` pozitif, `156.835` geçerli negatif, `69.738` hariç, `439` bağımsız olay grubu; ulusal model iddiası yasak).
  - `wf_r3_adapter.py`: 44 kanonik `met_*`, `drought_*`, `veg_*`, `terrain_*` JSON anahtarı, `checkpoint_latest.json` → sürümlü `checkpoint_vXXXX.json` → `batch_commit_journal` (zorunlu SHA-256 + satır sayısı doğrulaması), `r2_*_training_split_manifest.json` fail-closed tekil çözümleme, provenance zamansal sızıntı denetimi, boş sütun (`veg_vci`, `veg_vhi`) tespiti ve özellik doluluk oranı raporlaması.
  - `wildfire_trainer.py` & `metrics.py`: Prevalence, Logistic Regression, Random Forest, HistGradientBoosting; sınıf dengesizliği yalnızca eğitim verisinde; karar eşiği yalnızca validation'da; PR-AUC, ROC-AUC, Brier, precision, recall, F1, confusion matrix, ECE kalibrasyon ve ayrı `SPATIAL_HOLDOUT_TEST` raporu; yetersiz sınıfta fail-closed.
- **Kaggle Dağıtımı (Otomatik Unzip Çözümü):**
  - `afet360_model02_source_bundle.zip` (`53.822 B`, SHA-256 `3d66078bdb20e533caa9191d1e9afe1d351fc62588192749604c77b72d079911`)
  - `model02_bundle_base64.txt` (`71.766 B`, SHA-256 `4f35235f248e219d69189da88c17a44b16ad4a7a52f3eed06426434a554dc599`)
  - `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` (SHA-256 `a5cc8db3734407748ba813d45675e3297e245b8077eada8964acc032c1346aa1`, varsayılan `PRECHECK_ONLY`).
- **Doğrulama:** `15/15` pytest PASS, `ruff=0`, `mypy=0` (14 kaynak dosya). Uzak Kaggle WF-P1 eğitimi kullanıcı onayından önce başlatılmadı (`NOT_RUN`).


## MODEL-02R-EQ: Gerçek Deprem Araştırma Modelleri (EQ-P1/P2) ve WF-P1 Sonuç Kaydı (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`forecast_active=false`, `official_warning=false`, `NOT_CALIBRATED`, `as_of_eligible=false`, `deterministic_earthquake_prediction=false`, `lightgbm_blocked=true`, `raw_viirs_redownload=0 B`, `new_bulk_acquisition_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`)
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74)
- **Tamamlanan Gerçek WF-P1 Kaydı (Muğla Pilot AOI — Korundu, Tekrar Başlatılmadı):**
  - Run ID: `wf-p1-20261230T131038Z-33e26050` · Lifecycle: `TRAINED_RESEARCH` · Seçilen: `Random Forest` · Baseline beat: `true` · Kalibrasyon: `NOT_CALIBRATED`.
  - Metrikler: `ROC-AUC=0.7734459527`, `PR-AUC=0.0142799606`, `Spatial holdout PR-AUC=0.0274498924`, `Recall=0.1951219512`, `Precision=0.0271186441`, `F1=0.0476190476`, `Brier=0.0312867590`, `ECE=0.1360290866`, `Event-level hit rate=0.197183`, `TP=16, FN=66, FP=574, TN=27244`.
  - Artifact SHA-256: `e778c50ea8e1f45ca07db21c5d5964bf94e66f30bceb906271ac976fc22e238d` · CPU: `25.837 s` · Kaggle oturumu: `158.7 s` · `Peak RSS=0` gerçek bellek ölçümü olarak kabul edilmez.
  - Gelecekteki WF iyileştirme planı (sınıf dengesizliği, olay bazlı değerlendirme, olasılık kalibrasyonu, özellik yeterliliği, operasyonel NWP eksikleri; mevcut test seti tuning/eşik için yasak) [MODEL_02R_EQ_REPORT.md](reports/MODEL_02R_EQ_REPORT.md) içinde kaydedildi.
- **EQ-P1/P2 Gerçek Veri Hazırlığı & Provenance Düzeltmesi:**
  - `103.832` sayısı 3 örtüşen snapshot toplamıdır (`11.026` Ege `eq2-aegean-v1` + `43.872` Muğla v1 + `48.934` Muğla v2); çift sayımı önlemek için `eq2-aegean-v1` (`11.026`) ve `eq4-mugla-offshore-lowmag-v2` (`48.934`) ayrı kohortlar olarak işlendi (`6` doğrulanmış artçı kohortu, `4` fiziksel anaşok).
  - Kompakt paket: `.local/model02_packages/eq_p1_p2_compact_catalog_v1.npz` (`881.012 B`, `allow_pickle=False`, SHA-256 `f0f10a128392be96bac9bc2daa71195697f9968e7ed7749afeb5d294fef2520d`, hedef Drive: `AFET360_Cloud_Outputs/model_training/v1/shared_data/earthquake/eq_p1_p2_compact_catalog_v1.npz`).
- **EQ-P1 & EQ-P2 Motoru (`scripts/afet360_training/earthquake_study.py`) ve Kaggle Dağıtımı:**
  - Saf NumPy EQ-P1 ($M_c$ MAXC/GFT-90/GFT-95/MBS, Aki–Utsu & Tinti–Mulargia $b$-değeri MLE, IID & yıllık blok bootstrap, büyüklük ailesi ve mekânsal/zamansal duyarlılık, dürüst `INSUFFICIENT_SAMPLE`) + EQ-P2 (Homogeneous Poisson, Modified Omori–Utsu, Temporal ETAS, `[0.1, 30]` / `(30, 90]` sıfır-sızıntılı kronolojik değerlendirme, alt-kritik dallanma denetimi, `2019_Denizli_Bozkurt_M3.5` dürüst `INSUFFICIENT_SAMPLE`, gerçek OS `measure_peak_rss_mib()`).
  - Güncel Kaggle teslimatları: `afet360_model02_source_bundle.zip` (`70.844 B`, SHA-256 `f309b5747cbaee2cf56dc700c27f45bc4fc20098b9d0b1d2290bff176dbd74b0`), `model02_bundle_base64.txt` (`94.462 B`, SHA-256 `e482a23376ba3eea6222444220ddf54175cdaa97da5d976a374e614b625cdf93`), `AFET360_M02_Earthquake_EQP12_Statistical.ipynb` (SHA-256 `fed903e76a18b5e3b9d19a69da848c61358f52d8c589a48e4c830f9a0ba1f05e`, varsayılan `PRECHECK_ONLY`). Uzak Kaggle EQ-P1/P2 çalışması başlatılmadı (`NOT_RUN`).
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (16 dosya), `pytest` `21 PASS, 3 SKIPPED`. [MODEL_02R_EQ_REPORT.md](reports/MODEL_02R_EQ_REPORT.md)


### MODEL-02R-EQ Haklar Denetimi ve Resmi Yerel EQ-P1/P2 Tamamlama Kaydı (30 Aralık 2026)

- **Bulut Aktarım Denetimi (`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY`):** `eq_p1_p2_compact_catalog_v1.npz` paketindeki `59.960` kanonik kaydın **`48.340`**'ı (`%80,6`: Ege `6.444/11.026`, Muğla v2 `41.896/48.934`) ISC-tercihlidir (`LOCAL_ISOLATED_RESEARCH_ONLY` / `may_persist_isc=False`). Private Google Drive ve private Kaggle'a aktarım açıkça izinli olmadığı için fail-closed engellendi (`0 B` bulut aktarımı).
- **Resmi Yerel EQ-P1/P2 Çalışması (`COMPLETED_RESEARCH_RUN`):**
  - Run ID: `eq-p1-p2-20261230T140924Z-7172faa3` · Lifecycle: `TRAINED_RESEARCH` (`STATISTICAL_BASELINE`, ML değildir) · Ortam: Yerel CPU · Duvar süresi: `93.187 s` · Gerçek OS Peak RSS: **`74.941 MiB`** · Round-trip: `PASS` (`max_abs_diff=0.0`, `allow_pickle=false`).
  - Model artifact SHA-256: `9c352e85f24224c3a4a3206560c4c63e21c81ce9c5e7c22ee31105d81b0f9a4e` · Baseline beat (`Omori–Utsu` vs `Poisson` eval LL `-293.616` vs `-4043.915`): **`true`**.
  - Mevcut eğitilmiş `DR-P1` ve `WF-P1` çıktıları ile kod/notebook'lar değiştirilmeden korundu; yeni veri indirmesi = `0 B`.


## MODEL-02R-LS: Gerçek Heyelan Duyarlılık Modeli — Rize Pilotu PU (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`TRAINED_RESEARCH` Rize pilotu, `NOT_CALIBRATED`, `negative_label_count=0`, `lightgbm_blocked=true`, `forecast_active=false`, `official_warning=false`, `new_bulk_acquisition_bytes=0 B`, `raw_viirs_redownload=0 B`, `new_dem_download_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`)
- **Korunan Önceki Modeller:** `DR-P1`, `WF-P1` ve `EQ-P1/P2` (`eq-p1-p2-20261230T140924Z-7172faa3`) değiştirilmeden korundu.
- **Veri Denetimi (`scripts/model02_build_ls_package.py`):** `4.430` benzersiz yamaç birimi (`EPSG:4326` → `EPSG:32637`, `0` geçersiz geometri), `1.204` kesişen benzersiz Zenodo `15017591` (`CC BY 4.0`) heyelan poligonu (`112` çoklu-birim heyelan, `0` WKB kopyası) → **`43` benzersiz pozitif + `4.387` etiketsiz yamaç birimi** (`negative_label_count=0`). `29` gerçek özellik (`21` arazi `%100`, `8` SoilGrids 2.0 `%79,77`). Yerel paket `.local/model02_packages/ls_p1_rize_slope_units_v1.npz` (`718.853 B`, SHA-256 `03469ad36b4d49ce2eada0ee42402526bc118b275facc77f5ce3cbbfb0b66f00`).
- **Resmi Yerel CPU PU Çalışması (`scripts/afet360_training/landslide_pu.py`):**
  - Run ID: `ls-p1-20261230T143047Z-b8db2e14` · Ortam: İzole yerel CPU (`<=2` thread) · Duvar süresi: `61.406 s` · Gerçek OS Peak RSS: **`59.875 MiB`** (`<= 2 GiB`).
  - `5`-katlı `>= 5 km` mekânsal blok CV (`80` atomik blok, `5` pozitif blok: `32, 6, 2, 2, 1`, `landslide_geometry_leakage_count=0`, ayrı holdout: `INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`).
  - 4/4 model round-trip parity **`PASS`** (`max_abs_diff=0.0`, `allow_pickle=false`). Seçilen: **`pu_random_forest`** (SHA-256 `ed92a77667813373c08581a531963c710ddd60ef832f2a2b63e0928e13a1198e`, CV top-%20 enrichment `1.4660 ± 1.9825` vs `slope_frequency_ratio` `1.1655 ± 1.9418`, Pooled OOF enrichment `2.2093`, P-vs-U AUC `0.6840`).
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (16 dosya), `pytest` `23 PASS, 3 SKIPPED`. [MODEL_02R_LS_REPORT.md](reports/MODEL_02R_LS_REPORT.md)


## MODEL-02R-TS: Gerçek Tsunami Fiziksel Modelleme ve Bilimsel Doğrulama (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Sınıflandırma:** **`PHYSICAL_MODEL_RESEARCH_ARTIFACT`** *(ML eğitimi değildir)* · `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `official_tsunami_warning=false`, `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`, `ts_p3_inundation_blocked=true`, `new_bulk_acquisition_bytes=0 B`, `new_dem_download_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`.
- **Korunan Önceki 4 Afet & LS-P1 Sınırlama Sicili:** `DR-P1`, `WF-P1`, `EQ-P1/P2` ve `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`) korundu; LS-P1 için yalnızca `5` pozitif `5 km` bloğu bulunduğu ve bağımsız mekânsal holdout'un yetersiz olduğu (`INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`) `scripts/afet360_training/registry.py` sınırlamalar siciline kaydedildi.
- **Resmi Yerel CPU TS-P1/P2 Çalışması (`scripts/afet360_training/tsunami_physical.py`):**
  - Run ID: `ts-p1-p2-20261230T144814Z-9ab282d7` · Duvar süresi: `5.437 s` · Gerçek OS Peak RSS: **`100.973 MiB`** (`<= 2 GiB`, `<= 2` CPU thread) · Round-trip: `PASS` (`0.0`, `allow_pickle=false`).
  - TS-P1: `5/5` analitik Okada benchmark `PASS`; `4` USGS tarihsel senaryo (`2020 Samos NP1/NP2`, `2017 Bodrum-Kos NP1/NP2`) moment-tutarlı ($\Delta M_w = 0.0$), Kajiura su sütunu filtreli, parametre ve çözünürlük duyarlılığı raporlandı.
  - TS-P2: `7/8` TS-4 sayısal benchmark `PASS` (8. nonlineer inundation kapsam dışı), 4-grid yakınsama (`relative_mass_error = 0.0`), 8-hücreli sponge `%72,84` yansıma sönümlemesi; gerçek GEBCO 2020 MSL üzerinde `4/4` tarihsel senaryo `CONVERGED_STABLE` (`CFL_max = 0.4085`). `n = 3` keşifsel 2020 Sisam varış karşılaştırması genel doğrulama olarak sunulmaz.
  - Artifact SHA-256: NPZ `faa0241360823c65252c4965b7fae96ad6f72413607203ebf19155247b72e757` · Study JSON `30123ae5f003ac534aad9e29af0d17ceb9a00c8e28a880981c8381c533bcd9c2` · Manifest `8b4603048b6a8729a1acfc4ea410626260e893dbc5691488bc8a74862f5e571a`.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (16 dosya), `pytest` `26 PASS, 3 SKIPPED`. [MODEL_02R_TS_REPORT.md](reports/MODEL_02R_TS_REPORT.md)


## MODEL-02R-AV: Gerçek Çığ Topografik Duyarlılık ve Fiziksel Senaryo Araştırması (30 Aralık 2026)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Sınıflandırma:** **`PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT`** *(denetimli ML eğitimi değildir)* · `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `official_avalanche_warning=false`, `validated_runout_prediction=false`, `official_avalanche_hazard_zone=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`, `new_dem_download_bytes=0 B`, `new_bulk_acquisition_bytes=0 B`, `raw_viirs_redownload=0 B`, `cloud_transfer_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`.
- **Korunan Önceki 5 Afet & Tsunami Lineer Kapsam Ayrımı:** `DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1` ve `TS-P1/P2` (`ts-p1-p2-20261230T144814Z-9ab282d7`) değiştirilmeden korundu; `tsunami_physical.py` içinde lineer model kapsamı dışındaki 8. ıslanma/kuruma benchmark'ı dürüstçe `NOT_APPLICABLE_OUT_OF_LINEAR_SCOPE` olarak ayrıldı (`TS-P3` engeli korunur).
- **Salt Okunur Arşiv & PRA Denetimi (`scripts/afet360_training/avalanche_physical.py`):** 6/6 AV-4R..AV-8R arşivi SHA-256 ile doğrulandı; **`643`** PRA adayı (`535` tam iç + `108` pilot sınır sansürlü, `233,3564 km²` geodezik alan) doğrulandı; AV-4R ulusal tam destek oranı `%14,48` (`%85,52` değerlendirilmemiş; `114/118` ulusal DEM paftası ulusal çığ modeli yeterliliği anlamına gelmez).
- **Resmi Yerel CPU AV-P1 Çalışması:**
  - Run ID: `av-p1-20261230T151535Z-c47a86ca` · Duvar süresi: `0.719 s` · Gerçek OS Peak RSS: **`96.777 MiB`** (`<= 2 GiB`, `<= 2` CPU thread) · Round-trip: `PASS` (`0.0`, `allow_pickle=false`).
  - Sentetik topografik sırt benchmark'ı (`all_checks_passed=true`) gerçek 6 pilot GeoTIFF eşik duyarlılığından ayrı raporlandı (`score >= 0.50` tüm 6 pilotta `Jaccard = 1.000000`).
  - AV-6R V2 dört yayılım senaryosu (`ANGLE_28_RESEARCH` `7.9095 km²` → `ANGLE_24_RESEARCH` `17.6066 km²` → `ANGLE_20_RESEARCH` `28.5739 km²` → `ANGLE_18_RESEARCH` `34.1024 km²`) kesin monoton (`0` ihlal, `0` kopuk zarf, `DYNAMIC_SOLVER_NOT_RUN`, yabancı alfa–beta Türkiye için kalibre edilmemiştir). `AV-P2/P3/P4` engelleri korundu.
  - Artifact SHA-256: NPZ `ca6da114c6e92556df284fd42a0be838c236dc899b1b416f0e937a5c4e55c727` · Study JSON `f803188e988f9723088ff48e6e165fb7612b693a24118fc594abecf0481aa7f3` · Manifest `200a2c95bd2cf9d337ba2e681b51f43a9add042549883691388c4391927f60e4`.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (17 dosya), `pytest` `31 PASS, 3 SKIPPED`. [MODEL_02R_AV_REPORT.md](reports/MODEL_02R_AV_REPORT.md)


## MODEL-02R-MET: Ulusal Meteoroloji Veri Tamamlama ve Ayrıştırılmış İstasyon Pilotu (1 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · Ulusal **`MET-P1`:** **`BLOCKED / NOT_READY`** (`3 / 105` doğrulanmış günlük ERA5 paketi; `105 / 105` olmadan kapı kaldırılmaz) · `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`, `reanalysis_is_operational_nwp=false`, `new_viirs_dem_gfs_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`.
- **Korunan Önceki 6 Afet:** `DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1/P2` ve `AV-P1` değiştirilmeden korundu.
- **Gerçek ERA5 İlerlemesi (`era5_acquisition_state.json`):** Önceki aktif istek `era5_tr_prcp_1991` (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) yeniden gönderilmeden indirildi (`1.143.141 B`, SHA-256 `f66d21cfb0fa1da9dba33a81d6447d202fd10e81405e41d0ff07e641d685bf72`) ve **`VERIFIED_COMPLETE`** doğrulandı (**1991 3/3 tam**; `6/6` yerel NetCDF PASS). Sıradaki `era5_tr_tmax_1992` gönderildi ve **`QUEUED`** (`a0481472-0bab-40ed-890d-50aa2a7edd5e`); `101/105` `NOT_SUBMITTED`. ERA5 bütçe kullanımı: `4.287.271 B / 1.073.741.824 B` (`%0,40`).
- **81 İl & 1991 ERA5–GHCN Denetimi (`scripts/afet360_training/meteorology_study.py`):** `54` GHCN / `71` ISD / `78` toplam il metadata'sı (`3` il `0`); `59` GHCN CSV (`398.194` satır, `848` Q-flag karantina, `290` 29 Şubat). Gerçek 1991 ERA5–GHCN (`23` istasyon): `TMAX` `r=0.9715` (`bias=-1.7648 °C`), `TMIN` `r=0.9598` (`bias=-0.0870 °C`), `PRCP` `r=0.3966` (`RMSE=8.1310 mm`).
- **Ayrıştırılmış GHCN İstasyon Pilotu (`met-station-pilot-20270101T120906Z-e733eb82`, 6 uzun kayıtlı istasyon):**
  - Duvar süresi `15.219 s`, Peak OS RSS **`162.547 MiB`** (`<= 2 GiB`, `<= 2` CPU thread), NPZ round-trip **`0.0`** (`allow_pickle=false`), SHA-256 `5c897e0a3b5b88d0e535ca60f631b224c6330ae0eb70e5f73881e2001d7094c0`.
  - Bağımsız `2021–2025` test: `TMAX` `ar_seasonal_ridge` `RMSE=2.6259 °C` (vs Persistence `2.7951`, Climatology `4.3705`, GBR `2.7800`); `PRCP` `RMSE=5.3098 mm` (vs Climatology `5.7472`), ıslak gün (`>=1 mm`) `CSI=0.3530`, `BSS=+0.1567`.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (18 dosya), `pytest` `35 PASS, 3 SKIPPED`. [MODEL_02R_MET_REPORT.md](reports/MODEL_02R_MET_REPORT.md)


## MODEL-02R-FL + MET-RESUME + SECURITY-FIX (1 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4`: **`OPERATIONAL_BLOCKED`** (`supervised_training_permitted=false`) · Ulusal `MET-P1`: **`BLOCKED / NOT_READY`** (`4/105` ERA5) · `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`, `apps/web=0`, `migration=0`, `main_merge=0`.
- **Korunan Önceki 7 Afet:** `DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1/P2`, `AV-P1` ve ayrıştırılmış meteoroloji istasyon pilotu (`met-station-pilot-20270101T120906Z-e733eb82`) değiştirilmeden korundu.
- **Güvenlik Düzeltmesi (`MODEL_02_SECURITY_FIX_REPORT.md`):** CI Run `53136610907` `pnpm-audit` bulgusu (`1255210` / **`GHSA-2xrw-5p2q-h55j`**, `js-yaml@4.3.2`, `high`, `devDependency`) yalnızca `pnpm-lock.yaml` güncellenerek (`js-yaml@4.3.2 → 4.3.3`, `+4/-4` satır) giderildi; `pnpm audit` **`No known vulnerabilities found`** (`exit=0`); `package.json` ve `apps/web/` değişikliği `0`.
- **ERA5 Sürekli Edinim & Resume (`MODEL_02_MET_ACQUISITION_RESUME_GUIDE.md`):** `era5_tr_tmax_1992` (`a0481472-0bab-40ed-890d-50aa2a7edd5e`) indirildi ve **`VERIFIED_COMPLETE`** (`1.530.564 B`, SHA-256 `40be3d14d66ddcadc6ec99b055e4a55d681039d753b0c0a8c9190e97164eb194`) → **`4/105 VERIFIED_COMPLETE`**, `0 QUEUED`, `101 NOT_SUBMITTED`, `5.817.835 B / 1.073.741.824 B` (`%0,54`). `scripts/meteorology_era5_acquisition.py`'ye tek-işçi kilidi, atomik checkpoint, üstel geri çekilme ve güvenli durdurmalı `run-loop` / `stop` komutları eklendi.
- **Sel/Taşkın Denetimi & Fiziksel Hidrolojik Araştırma (`scripts/afet360_training/flood_hydrology.py`, `MODEL_02R_FL_REPORT.md`):** FL-1/FL-2/FL-3R salt okunur denetlendi (`239` HydroBASINS L6, `49.900` HydroRIVERS, `61` DFO lisans engelli & kaba poligon, `2` CEMS yaklaşık nokta, `0` onaylı olay, `0` negatif, `0` DSİ/GloFAS, `5/5` FL-3R kriteri FAIL). Ayrıştırılmış fiziksel morfometrik araştırma (`fl-hydro-research-20270101T122412Z-e6710f25`, `0.328 s`, Peak RSS `50.094 MiB`, round-trip `0.0`, NPZ SHA-256 `3f473626bdaa3c67ffa3c01909b28c148ae28899e1f823e6c625c42acea09608`) tamamlandı; 8 afetlik güncel yeterlilik matrisi ve yeni veri ihtiyaç listesi raporlandı.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (`19` dosya), `pytest` `39 PASS, 3 SKIPPED`, `pnpm audit=0`.


## MODEL-03A: MODEL-02 Kapanışı, Ulusal Veri Yeterliliği ve Bilimsel Kabul Planı (1 Ocak 2027)

- **Durum:** **`PLANNING_ONLY_NO_EXECUTION`** · `REVIEW_REQUIRED` *(Açık kullanıcı onayı olmadan yeni model eğitimi veya yeni büyük veri edinimi başlatılmaz; `0 B` yeni indirme, `apps/web=0`, `migration=0`, `main_merge=0`, `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`).*
- **MODEL-02 Kapanış Envanteri (`MODEL_02_FINAL_RESEARCH_INVENTORY.md`):** Sekiz afetin gerçek araştırma çıktıları yöntem sınıflarına (Denetimli/PU ML, İstatistiksel Zaman Serisi/Sismoloji, Fiziksel Simülasyon, Fiziksel Kural Tabanlı/Morfometrik) ayrılarak SHA-256, kapsam, performans ve açık sınırlamalarıyla kaydedildi; sekiz araştırma çıktısı operasyonel model olarak sunulmadı.
- **Aktif ERA5 Edinim İzolasyonu (Salt Okunur):** `4/105 VERIFIED_COMPLETE`, `1/105 QUEUED` (`era5_tr_tmin_1992`, `a96a1f69-a870-4db3-bc89-7d5b6142cc19`), `100/105 NOT_SUBMITTED`, `era5_worker.lease.json = True`. Aktif kullanıcı `run-loop` sürecine müdahale edilmedi.
- **MODEL-03 Planlama Belgeleri:**
  - [MODEL_02_FINAL_RESEARCH_INVENTORY.md](reports/MODEL_02_FINAL_RESEARCH_INVENTORY.md)
  - [MODEL_03_NATIONAL_EXPANSION_PLAN.md](reports/MODEL_03_NATIONAL_EXPANSION_PLAN.md) (`DR-2R..10` ile `0 B` yeni indirmeli 81 il + 115 havza genişleme fizibilitesi, `FL` GloFAS/CEMS vs kısıtlı DSİ/AFAD ayrımı, diğer 6 afetin ulusal fizibilitesi)
  - [MODEL_03_DATA_ACQUISITION_MATRIX.md](reports/MODEL_03_DATA_ACQUISITION_MATRIX.md) (P0–P3 öncelik, lisans, hacim, kabul kriteri, onay kapısı)
  - [MODEL_03_MODEL_IMPROVEMENT_PLAN.md](reports/MODEL_03_MODEL_IMPROVEMENT_PLAN.md) (`0 B` mevcut veri iyileştirmeleri — `DR-P2`, `WF-P1R` kalibrasyon/dengesizlik/olay-bazlı değerlendirme — ve yeni veri gerektiren iyileştirmeler ayrı)
  - [MODEL_03_SCIENTIFIC_ACCEPTANCE_GATES.md](reports/MODEL_03_SCIENTIFIC_ACCEPTANCE_GATES.md)
  - [MODEL_03_RESOURCE_BUDGET.md](reports/MODEL_03_RESOURCE_BUDGET.md)


## MODEL-03B: Ulusal Kuraklık Modeli — 81 İl ve 115 Havza Bilimsel Genişletme (`DR-P2`, 1 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · Run ID: `dr-p2-national-20270101T131420Z-4c277c3f` · `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`, `new_external_download_bytes=0 B`, `apps/web=0`, `migration=0`, `main_merge=0`.
- **Korunan Çalışmalar:** Mevcut 8 afet çıktısı, `DR-P1` (`dr-p1-20261230T113914Z-a872cc2f`) ve aktif kullanıcı ERA5 `run-loop` süreci değiştirilmeden korundu.
- **Gerçek Ulusal Veri & Eğitim (`scripts/afet360_training/drought_national.py`):**
  - Aktif V2/V3 arşivlerinden (`superseded_v1_excluded=true`) LAEA (`EPSG:3035`) eşit alanlı kesişim ağırlıklarıyla **`81/81` il + `115/115` HydroBASINS L6 havzası** (`196` birim, `444` ay `1989–2025`) üretildi (`dr_p2_national_81prov_115basin_v1.npz`, SHA-256 `31a6bfe65036ff99904c0522051cc8d2dbe144ee8345bad19858b4e5f5cc1a52`).
  - `SPI-1/3/6/12` ve `SSMI-3` ham aylık ERA5-Land `tp`/`swvl`'den yalnızca `1991–2015` eğitim döneminde yeniden fit edildi (`0` gelecek sızıntısı); `SPEI-3` (V2) ve `SRI-3` (V3) `1991–2020` referans örtüşmesi açıklandı (`SPI-3` val ort. sapma `0,1617`, test `0,6041`).
  - `7` ürün × `4` vade (`1, 2, 3, 6` ay) = `28` pakette `6` model ailesi (`embargo >= max(L, k-1)`) karşılaştırıldı: **`22/28` paket `TRAINED_RESEARCH`** (her iki baseline geçildi), **`6/28` paket** (`SPI-6 L1/L2`, `SPI-12 L1..L6`) dürüstçe **`BASELINE_NOT_BEATEN`** (2021–2025 kuraklaşma eğiliminde Persistence üstünlüğü). Rolling-origin backtesting (`2016..2020`): **`10/10` PASS**.
  - **Kaynak & Parite:** Yerel CPU (`<= 2` thread), `144,125 s`, gerçek OS Peak RSS **`392,855 MiB`** (`<= 2 GiB`), pickle-free NPZ round-trip **`0.0`** (`<= 1e-6`), model SHA-256 `bbaf477fa8b21e69061e92cd3e3fa2531793f9c5d8fc106ff80ffa60f846b940`.
- **Raporlar:** `MODEL_03B_DROUGHT_{DATASET,TRAINING,NATIONAL_COVERAGE_MATRIX,TEMPORAL_LEAKAGE,MODEL_COMPARISON,ACCEPTANCE_MATRIX,RESOURCE}_REPORT.md`.


## MODEL-03C: Orman Yangını `WF-P1R` İyileştirme, Kalibrasyon ve Kaggle Hazırlığı (1 Ocak 2027)

- **Durum:** **`READY_FOR_KAGGLE_APPROVAL_PRECHECK_ONLY`** *(Gerçek uzak Kaggle `WF-P1R` eğitimi kullanıcı onayı olmadan başlatılmadı; `0 B` yeni indirme, `0 B` ham VIIRS, `apps/web=0`, `migration=0`, `main_merge=0`, `lightgbm_blocked=true`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`).*
- **Korunan Çalışmalar:** Mevcut `WF-P1` (`wf-p1-20261230T131038Z-33e26050`), `DR-P1`, `DR-P2`, diğer 6 afet ve aktif ERA5 `run-loop` süreci değiştirilmeden korundu.
- **`WF-P1R` Motoru (`scripts/afet360_training/wildfire_p1r.py`):** 7 model ailesi (Climatological Prevalence, LR, Balanced LR, RF, Balanced RF, HGB, Undersampled RF + Bayes öncül-oran düzeltmesi; `0` sentetik yangın), `TRAIN` içi olay-gruplu 5-katlı OOF cross-fit Platt/Sigmoid + Isotonic PAV kalibrasyonu, validation-only `F1`/`F2` eşik seçimi, tam metrik + bootstrap %95 CI, gerçek OS Peak RSS, pickle-free NPZ parity (`<= 1e-6`) ve ayrı `models/wildfire_p1r/` çıktı klasörü.
- **Güncel Kaggle Teslimatları (`notebooks/model02/`):**
  - `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` (varsayılan `PRECHECK_ONLY`, SHA-256 `05ca90aceabe54ad83117656d01db377a4766c547bd4ebe2d682b1dec45636f7`)
  - `afet360_model02_source_bundle.zip` (`140.615 B`, SHA-256 `5b68ea194acbe86b4c37c7a45e30ff0ec908fe5d24865ad94fa8e3fb2c4fc80d`)
  - `model02_bundle_base64.txt` (`187.490 B`, SHA-256 `9961105f19a75ea4e9f05b46fa4c31845ad5108288b7e9d461901b5c498dbd43`)
- **6 Rapor:** `MODEL_03C_WILDFIRE_{IMPROVEMENT_REPORT,CALIBRATION_PROTOCOL,LEAKAGE_REPORT,VALIDATION_PROTOCOL,KAGGLE_GUIDE,ACCEPTANCE_MATRIX}.md`.
- **Doğrulama:** `ruff=0`, `mypy --strict=0` (`21` dosya), `pytest` `test_model03c_wildfire_p1r.py` `4/4 PASS`.


## MODEL-03D: Gerçek Sel/Taşkın Veri Edinimi ve Ulusal Hidrolojik Model Hazırlığı (1 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** (`supervised_training_permitted=false`) · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`
- **Paralel İzolasyon:** Aktif PowerShell ERA5 `run-loop` (lease/checkpoint/defter), aktif Kaggle `WF-P1R` (notebook/bundle/Drive/çıktılar) ve önceki 8 afet araştırma çıktısı ile `DR-P2` değiştirilmeden korundu.
- **Gerçek Veri Edinimi (`24,0952 MiB <= 50 MiB` bütçe; ilk smoke `1,7676 MiB <= 10 MiB`; `0 B` VIIRS/DEM/GFS; Peak OS RSS `72,5 MiB`, `<= 2` CPU thread):**
  - **Copernicus EWDS (`cems-glofas-historical`, `DOI: 10.24381/cds.a4fdd6b9`):** `version_5_0` (Operational) ve `version_4_0` (Legacy) katalog/form `HTTP 200`; doğrudan indirme `HTTP 403 POLICY_ACCEPTANCE_REQUIRED` (`https://ewds.climate.copernicus.eu/licences/terms-of-use-cems`) nedeniyle dürüstçe durduruldu ve kullanıcıya raporlandı.
  - **GloFAS v4 Pilot Smoke (`Open-Meteo Flood API`, `CC-BY-4.0`):** 4 FL-1 pilot havzasında `1997–2025` günlük `river_discharge` (`m³/s`, `10.592` geçerli gün/pilot, `0` negatif, `1984–1996` `4.749` eksik gün dürüstçe dışlandı; `glofas_v4_pilot_smoke.npz` SHA-256 `194950af531271655c20a39b0359922d27629c2469296abdd2b7459c81620324`). `HYDROLOGICAL_MODEL_REANALYSIS != DSI_GAUGE_OBSERVATION`.
  - **Copernicus EMS Rapid Mapping:** `1.075` canlı aktivasyon tarandı (`4` Türkiye/sınır aşan taşkın: `EMSR868`, `EMSR693`, `EMSR364`, `EMSR277`). `EMSR868` (Meriç/Evros sınır aşan koridoru, `2026-02-18`) `AOI01` (`9,1719 MiB`, `175` poligon, `891,19 km²` AOI) ve `AOI02` (`12,3944 MiB`, `608` poligon, `746,54 km²` AOI) açık vektör paketleri SHA-256 ile doğrulandı.
- **5-Sınıflı Bilimsel Etiket Sözleşmesi:** `FLOOD_OBSERVED`, `OBSERVED_NO_FLOOD`, `OUTSIDE_OBSERVATION_COVERAGE`, `UNCERTAIN_CLOUD_OR_QUALITY`, `MODEL_HYDROLOGICAL_THRESHOLD_EXCEEDANCE` (`scripts/afet360_training/flood_data_acquisition.py`).
- **Ayrıştırılmış GloFAS Pilot Araştırması (`fl-glofas-pilot-20270101T142303Z-bbe564f4`):** Kronolojik `Train 1997–2015 / Val 2016–2020 / Test 2021–2025` (`7` gün embargo), `6/8` pilot-vade çiftinde hem Persistence hem Seasonal Climatology geçildi (`pilot-02-meric-ergene` `2/8` `BASELINE_NOT_BEATEN`); pickle-free NPZ parity **`0.0`** (`SHA-256: 7f15ca7db5e35062ffddc8943616dbf051834c7647506156ed607a20069918ca`), `0,407 s`, Peak RSS `51,555 MiB`. `FL-P3` operasyonel modeli değildir.
- **Raporlar:** `docs/reports/MODEL_03D_{FLOOD_DATA_ACQUISITION_REPORT,GLOFAS_FEASIBILITY_REPORT,FLOOD_EVENT_INVENTORY,FLOOD_LABEL_CONTRACT,FLOOD_MODEL_READINESS,NATIONAL_ACQUISITION_PLAN,RESOURCE_REPORT,ACCEPTANCE_MATRIX}.md`.


## MODEL-03C-HOTFIX-02: Gerçek Kaggle WF-P1R Uçtan Uca Entegrasyon ve Tam Model Paritesi (1 Ocak 2027)

- **Düzeltilen Hatalar:**
  - `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb`: Var olmayan `resolve_folder_path`, yanlış `wildfire_dataset_r3` yolu, eksik `adapt_wf_r3_records(...)` argümanları, var olmayan `adapted.x_train`/`adapted.x_spatial_holdout` alanları ve ters `upload_file_verified(out_folder, local_file)` imzası düzeltildi; kanonik `ml_dataset/v1/{batches,reports,checkpoints}` + `resolve_unique_child` + `checkpoint_latest.json` → sürümlü `checkpoint_vXXXX.json` + `r2_*_training_split_manifest.json` + `36/36` Parquet SHA-256 + `upload_file_verified(local_file, out_folder_id, logical_path, verify_readback=True)` akışına geçirildi.
  - `scripts/afet360_training/wildfire_p1r.py`: 5-katlı OOF kalibrasyonda fold-içi imputation/scaling/sınıf öncülü izolasyonu, her aday için tek nihai model fit (VAL/TEST/SPATIAL_HOLDOUT üzerinde aynı model), tüm adayların (CART/HGB ağaçları, LR katsayıları, ön-işleme, prior-odds ve kalibratörler) tam pickle-free NPZ serileştirmesi, ham girdiden nihai kalibre tahmine kadar 3 kümede (`VAL`/`TEST`/`SPATIAL_HOLDOUT`) `<= 1e-6` reload paritesi ve üretimde eksik `scikit-learn` için fail-closed engel eklendi.
- **Temiz Python `3.13.18` (backend `afet360_api` olmadan) Uçtan Uca Notebook Testi:** 4/4 notebook hücresi `TRAINING_APPROVED` modunda gerçek `Model02DriveClient` + mock Drive v3 HTTP sunucusuyla yürütüldü (`7/7` gerçek `scikit-learn` adayı, `roundtrip_max_abs_diff = 0.0`, `34` artifact+sidecar readback SHA-256 upload doğrulaması, Peak RSS `190,348 MiB`).
- **Güncel Kaggle Teslimatları (`PRECHECK_ONLY` varsayılan):**
  - `notebooks/model02/afet360_model02_source_bundle.zip` (`158.848 B`, SHA-256 `194f18b18cd7093f8225dedc31ee8d2e461eb11aeddbe431d7e89eb0da0cac22`)
  - `notebooks/model02/model02_bundle_base64.txt` (`211.802 B`, SHA-256 `9630f3168881bb86a7ad8b7617819f0dd197cb793b2fa9c024b8874cb290a716`)
  - `notebooks/model02/AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` (`21.650 B`, SHA-256 `1d525ed71596ce5916f155ba15325cc1854d0178568de3ee5f2ccc32729ec921`)


## MODEL-03D-R: Ulusal Sel/Taşkın Veri Hazırlığı ve Hidrolojik Genişletme (1 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** · `0 B` yeni harici veri indirmesi · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`.
- **Arşiv & Kapsam:** Mevcut `10/10` arşiv bağımsız SHA-256 ile çevrimdışı doğrulandı (`4` GloFAS v4 pilotu `1997–2025` / `10.592` geçerli gün/pilot, `EMSR868 AOI01+AOI02`, `239` L6, `2.416` L8, `49.900` HydroRIVERS, `81` il). L6/L8 çift sayımı engellendi (`2.416/2.416` L8 Pfafstetter 6-hane ile L6 içinde); GloFAS temsil yeterliliği (`>= 500 km²`) L6'da `235/239 (%98,33)`, L8'de `1.789/2.416 (%74,05)`. `national_81_province_model_readiness = False`.
- **Etiket Kalite Kontrolü (`EMSR868`):** `783/783` geçerli poligon (`0` geçersiz), `AOI01+AOI02` tek fiziksel olay (`independent_physical_event_count = 1`), `84,4537 km²` `FLOOD_OBSERVED`, `1.553,2751 km²` `OBSERVED_NO_FLOOD`, toplam `1.637,7289 km²` doğrulanmış AOI; 5-sınıflı sözleşme korundu (`missing_record_is_never_negative = True`).
- **5-Model × 3-Vade (`1g`, `3g`, `7g`) Hidrolojik Araştırma (`fl-glofas-03dr-20270101T152854Z-2d2109c7`):** `Persistence`, `Seasonal Climatology`, `AR Ridge`, `Random Forest`, `HistGradientBoosting` karşılaştırıldı (`11/12` pilot-vade çiftinde referanslar geçildi; `pilot-02-meric-ergene 1g` `BASELINE_NOT_BEATEN`; `2021–2025` test penceresinin yeniden kullanıldığı açıkça beyan edildi; `25,843 s`, Peak RSS `165,027 MiB`, NPZ SHA-256 `0e6d0612387895255f197a94263309da391cd5af6e5e8882be906b388a7bd700`, parite `2.27e-13`).
- **Raporlar:** `docs/reports/MODEL_03DR_{FLOOD_DATA_READINESS_REPORT,NATIONAL_BASIN_COVERAGE,EWDS_SETUP_GUIDE_TR,FLOOD_LABEL_QA,HYDROLOGICAL_MODEL_REPORT,DATA_ACQUISITION_PLAN,ACCEPTANCE_MATRIX}.md`.


## MODEL-03D-ACQ-01: Ulusal GloFAS v5 Edinim Altyapısı, Smoke Doğrulaması & WF-P1R Gerçek Kaggle Sonuç Kaydı (1 Ocak 2027)

- **EWDS GloFAS v5 Durumu:** **`SMOKE_VERIFIED_NATIONAL_PAUSED_BUDGET_GATE`** (`1/1` smoke `VERIFIED_COMPLETE`, `0/46` ulusal yıllık paket `NOT_SUBMITTED`; `FL-P1..P4` **`OPERATIONAL_BLOCKED`**).
  - **Yetkilendirme & Şema (`0 B`):** Yalnızca `~/.ewdsapirc` ile `HTTP 200` doğrulandı (`.cdsapirc` ve aktif ERA5 `run-loop` korunuyor). `cems-glofas-historical` `version_5_0` desteklenen yıllar **`1980–2025`** (`46` tam yıl; `1979` yalnız `version_4_0`), zorunlu `timespan=["time_mean"]`, NetCDF değişkeni `avg_dis` (`m**3 s**-1`).
  - **Gerçek Pilot Smoke (`smoke_2024_07`):** EWDS Request `271d2f49-61b8-4454-b586-8f751b76ed5f`, **`2.123.014 B` (`2,0247 MiB` <= `10 MiB`)**, ZIP SHA-256 `69e1d4d0af571d45d96c825ec8041886d8a6e754cdbf2756b0d09f74e52470f3`, NetCDF SHA-256 `fc17af2f6983f78b0a3f61f16ed88b3188a9e8c96de97af5fe2dcd28c60d1b87`, `qa_passed=True` (`(31, 200, 500)`, `0,05°`, `0` negatif, `valid_land_fraction=0,6890`).
  - **Bütçe Kapısı & v4/v5 Farkı:** 46 yıllık (`1980–2025`) projeksiyon **`~1.097,37 MiB` (`~1,07 GiB`) > `300 MiB`**; kapsam sessizce küçültülmeden ulusal indirme durduruldu ve seçenekler kullanıcı onayına sunuldu. v4/v5 karşılaştırması `version_5_0` akarsu ağı hücre kaymasını kanıtladı (sürümler ayrı tutulur).
- **Tamamlanan `WF-P1R` Gerçek Kaggle Eğitimi (Kullanıcı Doğrulamalı Sonuç Kaydı — Uzak Drive Dosyaları Yerelde Yeniden Doğrulanmamıştır):**
  - Run ID: `wf-p1r-20270101T152426Z-48e16fb2` · `COMPLETED_WF_P1R_RESEARCH_RUN` · Seçilen algoritma: `random_forest_undersampled_prior_corrected` (`uncalibrated`) · `36/36` partisyon, `227.168` örnek, `34` Drive artifact, round-trip `1.4432899320127035e-15`.
  - Test PR-AUC `0,016808`, Spatial Holdout PR-AUC `0,038574`, F2 Recall `0,280488`, Precision `0,039049`, Brier Score `0,002912`, BSS `0,006385`. Muğla pilot araştırma statüsü, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` korunur.
- **Raporlar:** `docs/reports/MODEL_03D_ACQ01_{EWDS_ACCESS_REPORT,GLOFAS_ACQUISITION_REPORT,DATA_QUALITY_REPORT,NATIONAL_COVERAGE_REPORT,RESUME_GUIDE_TR,RESOURCE_REPORT,ACCEPTANCE_MATRIX}.md`.


## MODEL-03D-ACQ-02: Ulusal GloFAS v5 (`1980–2025`, `1,20 GiB`) Sürekli Edinim Devri (1 Ocak 2027)

- **Durum:** **`INCOMPLETE`** (`1/1` smoke `VERIFIED_COMPLETE` korundu, `glofas_v5_tr_dis24_1980` EWDS Request ID `ca2c674c-1bab-4d03-9ca0-75cc2c41f90d` **`RUNNING`** olarak checkpoint'e kaydedildi, `45/46` yıllık paket `NOT_SUBMITTED`; `FL-P1..P4` **`OPERATIONAL_BLOCKED`**).
- **Audit Kayıtlı Bütçe Geçişi:** `314.572.800 B` (`300 MiB`) → **`1.288.490.188 B` (`1,20 GiB`)** (`USER_OPTION_A_MODEL_03D_ACQ02`; kümülatif `2.123.014 B` smoke transferi sıfırlanmadan korundu; kalan bütçe `1.286.367.174 B`).
- **Dayanıklı Altyapı & PowerShell 5.1 Komutları:** `ewds_glofas_acquisition.py` ve `flood_glofas_ewds_acquisition.py` üzerine `verify`, disk/RAM preflight (`19,933 GiB` boş disk, `38,633 MiB` RSS), `30–300 s` geri çekilme, kanonik grid `(200, 500)` / artık yıl `365/366` (`16.802` gün) QA kapıları eklendi. ERA5 `.cdsapirc` ve PID `34732` dokunulmadı.
- **Raporlar:** `docs/reports/MODEL_03D_ACQ02_{NATIONAL_GLOFAS_REPORT,POWERSHELL_GUIDE_TR,ARCHIVE_QA,RESOURCE_REPORT}.md`.


## MODEL-03E: Ulusal Heyelan Veri Hazırlığı ve `LS-P1R` PU Öğrenme İyileştirmesi (2 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `national_81_province_landslide_readiness = False` · **`0 B`** yeni harici indirme · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `lightgbm_blocked=true`.
- **Mevcut `LS-P1` Korunumu & Arşiv Doğrulaması:** `ls-p1-20261230T143047Z-b8db2e14` (`pu_random_forest.model.npz` SHA-256 `ed92a776...`) ve `6` ham arşiv + `ls_p1_rize_slope_units_v1.npz` bağımsız SHA-256 ile doğrulandı ve değiştirilmeden korundu.
- **81 İl Ulusal Kapsam Matrisi:** `76` tam + `5` kısmi `30 m` DSM (`114/118` pafta; DSM ≠ bare-earth DTM; DEM kapsamı ≠ eğitim yeterliliği), `1/81` SoilGrids & etiket (Rize: `3` epizot, `%94,3` tek epizot), `0/81` MTA jeoloji/litoloji, `0/81` doğrulanmış negatif.
- **`LS-P1R` 5-Yöntemli PU Araştırması (`ls-p1r-20270102T104357Z-0541bede`, ayrı `models/landslide_p1r/`):**
  - `Slope Frequency Ratio`, `PU Logistic Regression` (CV Rank AUC **`0,6995 ± 0,1755`**), `PU Random Forest`, `PU HistGradientBoosting`, **`PU Bagging RF`** (Mordelet & Vert 2014: Pooled OOF Rank AUC **`0,7808`**, Top-%5/%10/%20 zenginleştirme **`6,03× / 4,19× / 2,33×`**).
  - `0` geometri/blok sızıntısı, nested CV / LOEO / `10 km` blok fail-closed raporlandı, `5` pozitif `5 km` bloğun `LS-P1`'den yeniden kullanıldığı açıkça beyan edildi.
  - Kaynaklar & parite: `7,188 s`, Peak OS RSS **`127,672 MiB`**, `<= 2` CPU thread, 5/5 modelde ham girdiden reload paritesi **`5.55e-16 <= 1e-6`**, manifest SHA-256 `cca26fa181e2d67d554ab3b10dbdb4254ab8dacb4f35152f0a2e4171d7b98925`.
- **Raporlar:** `docs/reports/MODEL_03E_{LANDSLIDE_DATA_AUDIT,NATIONAL_COVERAGE_MATRIX,LABEL_QUALITY_REPORT,PU_MODEL_IMPROVEMENT_REPORT,SPATIAL_VALIDATION_REPORT,DATA_ACQUISITION_PLAN,ACCEPTANCE_MATRIX,RESOURCE_REPORT}.md`.


## MODEL-03E-ACQ-01: Çok-Bölgesel Açık Akademik Heyelan Envanteri Edinimi ve Kalite Kontrolü (2 Ocak 2027)

- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`training_executed = False`** · **`national_operational_readiness = False`** · **`cloud_upload_performed = False`** · `NOT_CALIBRATED` · `forecast_active = false` · `official_warning = false` · `lightgbm_blocked = true`.
- **Kontrollü Gerçek Edinim (`22,0812 MiB <= 60 MiB`; Pilot `0,0701 MiB <= 5 MiB`; `0 B` VIIRS/DEM/GFS/SoilGrids/Sentinel; Peak OS RSS `89,895 MiB`, `148,375 s`, `<= 2` CPU thread):**
  - **Zenodo `25707955` (`DOI: 10.5281/zenodo.25707955`, Görüm vd. 2026, `CC-BY-4.0`):** `TR_Landslides_1991-2020_Data_Code.zip` (`73.495 B`, SHA-256 `9bf7c21e...`) + `TR_Landslides_1991-2020_Shapefile.zip` (`5.890.452 B`, SHA-256 `51a2a480...`). `6.473` alt-havza (`ED_1950_Lambert_Conformal_Conic`): **`1.870` aktif pozitif alt-havza (`L_b > 0`)**, **`8.265` heyelan kaydı (`1991–2020`)**, `81/81` aday il, `7/7` bölge, `1.858` `5 km` / `1.730` `10 km` pozitif blok (`SUBBASIN_ANNUAL_AGGREGATED_RECORD`; `4.603` `L_b = 0` alt-havza `UNLABELED` kalır).
  - **Zenodo `20532878` (`DOI: 10.5281/zenodo.20532878`, 2026, `CC-BY-4.0`):** `Coseismic_landslides.zip` (`11.316.091 B`, SHA-256 `3756de1f...`) + `lithology_studyarea.zip` (`5.873.803 B`, SHA-256 `49a157a0...`). **`9.571` doğrulanmış sismik heyelan poligonu** (`EPSG:32637`, 6 Şubat 2023 çift depremi tek ana epizodu, `10` aday il, `4` bölge, `389` `5 km` / `173` `10 km` pozitif blok, `VERIFIED_LANDSLIDE_POLYGON`) ve GD çalışma alanı için `14` sınıflı açık litoloji.
  - **Fail-Closed Hariç Tutulanlar:** `Zenodo 18532071` (`license=None`), `Zenodo 15017591` (yerel Rize arşivi mevcut — `0 B` tekrar indirme), `Zenodo 20683726` (`257 MiB > 60 MiB`), `Zenodo 15530717` (`15.9 GiB` ham S1 SAR), `Zenodo 25710031` (yalnız özet çıktı), `MTA/AFAD/MGM` (kısıtlı), `NASA GLC/COOLR` (`HTTP 404` / DNS hatası).
- **Bilimsel Sınırlar & Hazırlık:** Poligon ve alt-havza katmanları kesin ayrılır; `verified_negative_count = 0`; `SoilGrids` `1/81`, ulusal `MTA` jeoloji `0/81`, günlük `ERA5 105/105` devam etmektedir. Önceki `LS-P1`, `LS-P1R`, diğer 7 afet ve aktif ERA5/EWDS PowerShell süreçleri korundu.
- **Raporlar:** `docs/reports/MODEL_03E_ACQ01_{SOURCE_REGISTRY,ACQUISITION_REPORT,LANDSLIDE_INVENTORY_QA,EVENT_DEDUPLICATION_REPORT,NATIONAL_COVERAGE_MATRIX,TRAINING_READINESS,RESOURCE_REPORT,ACCEPTANCE_MATRIX}.md`.


## MODEL-03E-ACQ-03: Ulusal ISRIC SoilGrids 2.0 Edinimi ve Ortak Toprak Özellik Altyapısı (2 Ocak 2027)

- **Durum:** **`COMPLETE_81_PROVINCES_12_LAYERS_250M`** (Ulusal Toprak Arşivi) · **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Heyelan Model Hazırlığı) · **`training_executed = False`** · **`cloud_upload_performed = False`** · `NOT_CALIBRATED` · `forecast_active = false` · `official_warning = false` · `lightgbm_blocked = true`.
- **Mevcut Rize Arşivi Denetimi (`0 B` Tekrar İndirme):** `AFET360/.local/landslide/quarantine/soilgrids_2_0_ebs_pilot/` altındaki **`24 / 24`** GeoTIFF dosyası bağımsız SHA-256 ile doğrulandı (`612.154 B`).
- **Kontrollü Gerçek Edinim (`158,9796 MiB <= 160 MiB`; Pilot `1,8158 MiB <= 10 MiB`; `0 B` VIIRS/DEM/GFS/Sentinel; Peak OS RSS `226,258 MiB`, `579,469 s`, `<= 2` CPU thread):**
  - **Kahramanmaraş Pilotu (`12` GeoTIFF):** `1,8158 MiB`, `12/12 PASS`, `167.917` geçerli toprak pikselinde `clay + sand + silt` toplamı **`%100,00`** (`%99,9 – %100,1`).
  - **Ulusal Türkiye `250 m` IGH (`EPSG:152160`) Edinim (`408` GeoTIFF = `34` kara paftası × `12` katman):** `clay`, `sand`, `silt`, `bdod`, `soc`, `cfvo` × (`0-5cm`, `30-60cm`) **12/12 katman tamamlandı** (`420/420` başarılı, `0` hata; kalan bütçe `1,0204 MiB`; çözünürlük düşürülmedi). Belirsizlik katmanları (`Q0.05/Q0.95`, tahmini `~318–389 MiB`) edinilmedi (`uncertainty_layers_acquired = false`).
- **Ortak Ulusal Toprak Özellikleri (`bdod > 0` Kanonik Toprak Maskesiyle):**
  - **`81 / 81` Türkiye ili (`%100`)** ve **`139 / 239` HydroBASINS L6 havzası** (`%100` Türkiye içi `115` çekirdek havza dahil; kalan `100` havza Türkiye kuzey/doğu sınırı dışındaki sınır aşan Kafkasya/komşu havzalarıdır) için alan-ağırlıklı (native `250 m` eşit alanlı IGH) `mean`, `median`, `p10`, `p90`, `valid_fraction` hesaplandı (`province_81_soil_features.json` SHA-256 `3e65d073...`, `hydrobasins_l6_soil_features.json` SHA-256 `9ab30d50...`).
  - `fake_30m_downscaling_forbidden = true`, `missing_pixel_imputation_forbidden = true`, `soil_depth_is_not_bedrock_depth = true`.
- **Raporlar:** `docs/reports/MODEL_03E_ACQ03_{SOILGRIDS_SOURCE_REGISTRY,ACQUISITION_REPORT,SOIL_DATA_QA,NATIONAL_COVERAGE_MATRIX,SHARED_FEATURE_REGISTRY,LANDSLIDE_READINESS,RESOURCE_REPORT,ACCEPTANCE_MATRIX}.md`.


## MODEL-03D-ACQ-02R: EWDS HTTP 403 Asset Download Recovery & Kök Neden Doğrulaması (2 Ocak 2027)

- **Durum:** **`FAIL_CLOSED_2005_PERSISTENT_403_AWAITING_RESUBMIT_APPROVAL`** (`25/46` yıllık paket `1980–2004` + `smoke_2024_07` `VERIFIED_COMPLETE` korundu; kümülatif transfer `635,1332 MiB` / `1,20 GiB`; `lease_active = false`).
- **Kanıtlanmış Kök Neden:** `~/.ewdsapirc` kimlik doğrulaması (`HTTP 200`), `2005` işi (`558df7d5-e612-4ec3-b55e-18933d248d7b`, `status = successful`) ve `/results` (`HTTP 200`) sağlıklıdır; ancak `object-store.os-api.cci2.ecmwf.int` (`Ceph Object Gateway (squid)`, bucket `cci2-prod-cache-1`) nesnesi ilk `11:41Z` anından itibaren kesintisiz `HTTP 403 AccessDenied` döndürmektedir (`PERSISTENT_ASSET_403`).
- **Kalıcı Recovery Altyapısı:** `scripts/afet360_training/ewds_glofas_acquisition.py` içine sınırlı `_download_asset_with_recovery(...)`, `EwdsAssetDownloadError`, `Retry-After` desteği, üçüncü taraf host'lara `PRIVATE-TOKEN` izolasyonu, kısmi/başarısız transfer byte muhasebesi (`failed_transfer_bytes`) ve `tests/integration/test_model03d_acq02r_ewds_recovery.py` (`4` yeni HTTP fixture testi + `5` mevcut EWDS testi = `9/9 PASS`) eklendi.
- **Gerçek Doğrulama & Rapor:** `resume --max-packets 1` mevcut `2005` işini 3 sınırlı denemede yenileyip fail-closed durdurdu (`EXIT_CODE=2`, `failed_bytes=0`, `requires_new_request_approval=True`). Kullanıcı onayı olmadan yeni `2005` isteği gönderilmedi. Rapor: `docs/reports/MODEL_03D_ACQ02R_EWDS_403_RECOVERY_REPORT.md` ve güncellenmiş `docs/reports/MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md`.


## MODEL-03D-ACQ-02R2: Kullanıcı Onaylı GloFAS 2005 Yeni İstek Kurtarma ve CADS Cache-Hit Kanıtı (2 Ocak 2027)

- **Durum:** **`FAIL_CLOSED_2005_CADS_CACHE_HIT_403`** (`25/46` yıllık paket `1980–2004` + `smoke_2024_07` `VERIFIED_COMPLETE` korundu; kümülatif transfer `635,1332 MiB` / `1,20 GiB`; kalan `593,6668 MiB`; `lease_active = false`).
- **Yetkilendirme & Gerçek Sonuç:** `authorize_packet_resubmit(...)` ve `resubmit-packet` CLI komutu eklendi; eski `558df7d5-e612-4ec3-b55e-18933d248d7b` değişmez `resubmit_audit_log` içine alındı ve tek onaylı yeni istek **`c5c7defa-1197-41f7-bb74-b7bc22c23d4b`** gönderildi. Yeni istek `1` saniye içinde (`12:34:17Z → 12:34:18Z`) ECMWF CADS sunucu taraflı önbellek eşleşmesiyle `SUCCESSFUL` olup aynı `cci2-prod-cache-1` `HTTP 403` hatasını verdi ve motor fail-closed durdu (`EXIT_CODE=2`, `failed_bytes=0`, otomatik yeni iş gönderilmedi).
- **Sonraki Seçenekler:** (A) `2005` için yarı-yıllık `H1/H2` taze önbellek anahtarı ile `365` günlük birleştirme, veya (B) `--skip-blocked` ile `2006–2025` (`20` paket) devamı ve `2005` için önbellek TTL bekleme. Rapor: `docs/reports/MODEL_03D_ACQ02R2_REQUEST_RECOVERY_REPORT.md`.


## MODEL-03D-ACQ-02R3: GloFAS 2005 Yarıyıllık (H1+H2) Kurtarma ve Kanonik 365-Gün Birleştirme (2 Ocak 2027)

- **Durum:** **`26 / 46 VERIFIED_COMPLETE`** (`1980–2005` kesintisiz tamamlandı; `smoke_2024_07` korundu; kalan `20 / 46` paket `2006–2025` `NOT_SUBMITTED`; `lease_active = false`).
- **Gerçek Yarıyıllık Edinim:**
  - `glofas_v5_tr_dis24_2005_h1` (`181` gün): Request `d0d6e773-8817-4b7f-a1f5-25a2e9a668e8`, `15.794.901 B`, SHA-256 `471dd6c1...`, **`VERIFIED_COMPLETE`**.
  - `glofas_v5_tr_dis24_2005_h2` (`184` gün): Request `e1d9b434-fecc-4523-9d67-a747aba4d882`, `12.584.713 B`, SHA-256 `8d01b067...`, **`VERIFIED_COMPLETE`**.
- **Kanonik `2005` Birleştirmesi (`0 B` Ek Harici Transfer):** `365 / 365` ardışık günlük adım (`2005-01-02 .. 2006-01-01`), `(365, 200, 500)`, `valid_land_fraction = 0,6890`, `negative_count = 0`, `qa_passed = True`, ZIP SHA-256 `d9667d66...`, NetCDF SHA-256 `8c1488fa...`. Eski iki başarısız `2005` isteği (`558df7d5...`, `c5c7defa...`) audit kaydında korundu.
- **Bütçe:** Toplam **`662,1981 MiB`** (`694.365.018 B` / `1,20 GiB`), kalan **`566,6019 MiB`** (`594.125.170 B`). Rapor: `docs/reports/MODEL_03D_ACQ02R3_HALF_YEAR_RECOVERY_REPORT.md` ve güncellenmiş `MODEL_03D_ACQ02_POWERSHELL_GUIDE_TR.md`.
