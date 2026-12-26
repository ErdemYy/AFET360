# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” Aday GeliÅŸtirme Yol HaritasÄ± (DROUGHT-0..DROUGHT-FE)



**StatÃ¼:** Aday Roadmap (DROUGHT-1 ve sonrasÄ± kullanÄ±cÄ± aÃ§Ä±k onayÄ± olmadan baÅŸlatÄ±lmaz)  

**Taban Checkpoint:** MET-9R (`209b066399e12a8669e1b2c2537ce11a7f3f4b75`, CI `49992488408` SUCCESS)



| Faz | AmaÃ§ ve Bilimsel Kapsam | Ã–n KoÅŸul / BaÄŸÄ±mlÄ±lÄ±k | Durum |

|---|---|---|---|

| **DROUGHT-0 / 0R** | Foundation & Contract QA: 12 kavramlÄ± taksonomi, 30 fail-closed kaynak (9 boyutlu yÃ¶netiÅŸim), 37 deÄŸiÅŸken, 16 indeks, 14 sertleÅŸtirilmiÅŸ contract, SPI/SPEI warm-up & yeterlilik kapÄ±sÄ±, `dr_0001_foundation` ve 13 API | MET-9R (`209b0663`) | `REVIEW_REQUIRED_WITH_LIMITATIONS` (PR #31 `59746dd`, CI `50049168723` SUCCESS) |

| **DROUGHT-1** | Ulusal coÄŸrafya (81 il + 115 HydroBASINS EU L6, %99,997 kapsama), CORINE 2018 fizibilitesi, resumable 500 MiB acquisition motoru, ERA5-Land aylÄ±k `0,10Â°` gerÃ§ek edinim (`1989â€“2025` warm-up/ref/eval), crosswalk, istasyon-grid QA, `dr_0002_national_data` (11 tablo) ve 33 salt okunur API | DROUGHT-0R (`59746dd`) + 500 MiB bÃ¼tÃ§e | `REVIEW_REQUIRED_WITH_LIMITATIONS` |

| **DROUGHT-2** | Meteorolojik kuraklÄ±k: donmuÅŸ 1991â€“2020 baseline Ã¼zerinde SPI-1/3/6/9/12/24, yaÄŸÄ±ÅŸ anomalisi, CDD entegrasyonu ve kuru-yaz sÄ±fÄ±r-yaÄŸÄ±ÅŸ belirsizliÄŸi | `baseline_frozen=true` (ERA5 1991â€“2020) + DROUGHT-1 | `NOT_STARTED` |

| **DROUGHT-3** | FAO-56 Penmanâ€“Monteith ET0, Hargreavesâ€“Samani/Thornthwaite karÅŸÄ±laÅŸtÄ±rmalÄ± PET, iklimsel su dengesi (`P - ET0`) ve SPEI-1/3/6/9/12/24 | ERA5-Land radyasyon/nem/rÃ¼zgÃ¢r + DROUGHT-2 | `NOT_STARTED` |

| **DROUGHT-4** | Toprak nemi ve tarÄ±msal kuraklÄ±k: ERA5-Land L1â€“L4 (`0â€“7`, `7â€“28`, `28â€“100`, `100â€“289 cm`), kÃ¶k bÃ¶lgesi (`0â€“100 cm`), SSMI ve ESA CCI/SMAP Ã§apraz kontrolÃ¼ | DROUGHT-1/3 + sulama/arazi Ã¶rtÃ¼sÃ¼ maskesi | `NOT_STARTED` |

| **DROUGHT-5** | Uydu bitki stresi: MODIS NDVI/EVI/LST (AppEEARS subset), VCI, TCI, VHI (soÄŸuk-bÃ¶lge enerji-kÄ±sÄ±tlÄ± maske ile) ve ESI | DROUGHT-4 + Earthdata kontrollÃ¼ bÃ¼tÃ§e | `NOT_STARTED` |

| **DROUGHT-6** | Hidrolojik kuraklÄ±k: GloFAS akÄ±m (SSI), ERA5-Land akÄ±ÅŸ (SRI), kar su eÅŸdeÄŸeri (SWE â‰  SNWD), JRC yÃ¼zey suyu alanÄ± (alan â‰  hacim) ve GRACE TWS (TWS â‰  yeraltÄ± suyu) | DROUGHT-1 + 25 havza geometrisi | `NOT_STARTED` |

| **DROUGHT-7** | Flash drought Ã§oklu-tanÄ±m ailesi (Ford & Labosier 2017, SESR, EDDI), ekolojik kuraklÄ±k ve MET-4 bileÅŸik sÄ±caklÄ±kâ€“kuraklÄ±k epizotlarÄ± | DROUGHT-3/4/5 + MET-4 epizotlarÄ± | `NOT_STARTED` |

| **DROUGHT-8** | Tarihsel kuraklÄ±k envanteri ve doÄŸrulanmÄ±ÅŸ etki veri kaynaklarÄ± (MGM/DSÄ°/TarÄ±m BakanlÄ±ÄŸÄ± lisans izinli veya hakemli akademik olay kataloÄŸu) | Lisans/izin doÄŸrulamasÄ± | `NOT_STARTED` |

| **DROUGHT-9** | KuraklÄ±k tahmini, C3S ECMWF SEAS5 mevsimsel ensemble hindcast doÄŸrulamasÄ± ve strict-as-of erken uyarÄ± araÅŸtÄ±rmasÄ± | DROUGHT-2..8 + strict-as-of protokolÃ¼ | `NOT_STARTED` |

| **DROUGHT-10** | Bilimsel doÄŸrulama, kalibrasyon hazÄ±rlÄ±ÄŸÄ±, cross-hazard entegrasyon denetimi ve backend final kapanÄ±ÅŸÄ± | DROUGHT-9 | `NOT_STARTED` |

| **DROUGHT-FE** | Codex frontend araÅŸtÄ±rma Ã§alÄ±ÅŸma alanÄ± devri (`apps/web/` sÄ±fÄ±r deÄŸiÅŸiklik kuralÄ± backend fazlarÄ±nda korunur) | DROUGHT-10 + OpenAPI parity sÃ¶zleÅŸmesi | `NOT_STARTED` |



> **Revizyon PolitikasÄ±:** Kaynak eriÅŸimi, veri lisansÄ±, bilimsel yeterlilik ve CPU-only donanÄ±m bÃ¼tÃ§esi (`<= 2 GiB RSS`) sonuÃ§larÄ±na gÃ¶re faz sÄ±rasÄ± veya kapsamÄ± gerekÃ§eli olarak revize edilebilir.





## DROUGHT-1R + DROUGHT-2 Durum Güncellemesi (21 Aralık 2026)

- **DROUGHT-1R (PR #32):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (HEAD `98fd083b`, CI `50624323206` SUCCESS).

- **DROUGHT-2 (PR #34 Draft):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — ulusal SPI-1/3/6/9/12/24 motoru, `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` ürüne özgü kontrollü freeze (genel `baseline_frozen=false`), `dr_0003_meteorological_drought`, +20 API (53 toplam), 11 DROUGHT-2 raporu. CHIRPS/GPCC `NOT_ACQUIRED` (`0 B`).

- **DROUGHT-3 (Aday / NOT_STARTED):** Bkz. [DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md](DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md) (kullanıcı açık onayı olmadan başlatılmaz).





## DROUGHT-2R Incident Recovery Kapanışı (21 Aralık 2026)

- PR #34 üzerinde ECMWF DR2_ERA5L_ACCUMULATION_202209_202402 onarımı, SciPy sayısal QA, V2 gerçek parametre artifact'ı ve ulusal SPI-1..24 yeniden hesaplaması tamamlandı (REVIEW_REQUIRED_WITH_LIMITATIONS). DROUGHT-3 kullanıcı onayı olmadan başlatılmaz.

## DROUGHT-2R Final QA + DROUGHT-3 Durum Güncellemesi (24 Aralık 2026)
- **DROUGHT-2R Final QA (PR #34):** Exact HEAD `744669eb7c15b648f8564e7b05584260f4cc2b39`, Full CI `50849503258` **SUCCESS**.
- **DROUGHT-3 (`antigravity/drought-dr3-evapotranspiration-spei`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — 17/17 Grup B (`103,43 MiB <= 250 MiB`), FAO-56 aylık yaklaşık ET0, sağlayıcı `pev` ayrımı, Thornthwaite keşifsel PET, `D = P - ET0`, SPEI-1/3/6/9/12/24 (`8.258` hücre, `594.576/594.576` fit, 5-hash provenance, izole SciPy 1.15.2 `PASS`), `dr_0004_evapotranspiration_spei` (11 tablo), 71 GET API.
- **DROUGHT-4 (Toprak Nemi ve Tarımsal Kuraklık):** `NOT_STARTED` (kullanıcı açık onayı olmadan başlatılmaz).

## DROUGHT-3R + DROUGHT-4 Durum Güncellemesi (24 Aralık 2026)
- **DROUGHT-3R (PR #35):** Exact HEAD `afe1b07bf453b9c627d50f61d5a71c03c37042b5`, Full CI `51598912648` **PASS** (`REVIEW_REQUIRED_WITH_LIMITATIONS`).
- **DROUGHT-4 (`antigravity/drought-dr4-soil-moisture-agricultural-drought`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` — ERA5-Land `swvl1..4` + `0–100 cm` kök bölgesi, 1991–2020 klimatoloji, tie-aware Gringorten SSMI-1/3/6/12, lag-response, `dr_0005_soil_moisture_agricultural_drought`, 90 GET API.
- **DROUGHT-5 (Uydu Bitki Stresi — MODIS NDVI/VHI/ESI):** `NOT_STARTED` (kullanıcı açık onayı olmadan başlatılmaz).

## DROUGHT-5 — Uydu Bitki Örtüsü Stresi ve Tarımsal Kuraklık Araştırması (Tamamlandı — `REVIEW_REQUIRED_WITH_LIMITATIONS`)

- Gerçek native Terra MODIS C6.1 (`MOD13A1.061` 500m + `MOD11A2.061` 1km) ve ESA WorldCover 2021 10m (`CC-BY-4.0`) 5 agro-iklim pilot bölgesi, `2001–2020` uydu klimatolojisi, VCI/TCI/VHI, sabit gecikmeli SPI/SPEI/SSMI çapraz doğrulama, `dr_0006_vegetation_stress` ve 14 yeni GET API (toplam `104`) teslim edildi.
- **DROUGHT-6 (Hidrolojik Kuraklık, Kar Depolama & Yeraltı Suyu):** `PLANNED_NOT_STARTED` (kullanıcı açık onayı beklenir).

## DROUGHT-6 — Ulusal Hidrolojik Kuraklık, Kar Depolama ve Yeraltı Suyu (Tamamlandı — `REVIEW_REQUIRED_WITH_LIMITATIONS`)

- Ulusal 444 aylık ERA5-Land Grup D runoff/snow, SRI-1/3/6/12/24, Warm/Dry kar kuraklığı, 5 göl/baraj JRC 30m yüzey suyu alanı, `dr_0007_hydrological_drought` ve `126` salt okunur GET API teslim edildi.
- **DROUGHT-7 (Bileşik Kuraklık, Flash Drought & Sosyoekonomik/Sistem Entegrasyonu):** `NOT_STARTED` (kullanıcı açık onayı beklenir).

### DROUGHT-7R & DROUGHT-8 Tamamlanma Notu
- **DROUGHT-7R:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (PR #39 `70bb4697`, CI `51936344969` PASS).
- **DROUGHT-8:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Stacked Draft PR #40, `dr_0009_historical_impacts`, `166` GET endpoint, ulusal tarihsel etki/tarımsal verim/ekonomik QA tamamlandı).
- **DROUGHT-9:** `PLANNED_NOT_STARTED` (taslak plan: `docs/drought/DROUGHT_9_FORECAST_VERIFICATION_RESEARCH_PLAN.md`).

### DROUGHT-8R & DROUGHT-9 Tamamlanma Notu
- **DROUGHT-8R:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (PR #40 `514ed6a7`, CI `51941139538` PASS).
- **DROUGHT-9:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Stacked Draft PR #41, `dr_0010_forecast_verification`, `190` GET endpoint, kronolojik split/embargo doğrulama ve kalibrasyon hazırlığı tamamlandı).
- **DROUGHT-10:** `PLANNED_NOT_STARTED` (`docs/drought/DROUGHT_10_FINAL_BACKEND_REVIEW_PLAN.md`).
