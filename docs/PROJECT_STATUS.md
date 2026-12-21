# Proje durumu

Güncelleme 16 Aralık 2026.

| Faz | Durum | Açıklama |
| --- | --- | --- |
| Phase 0 | CLOSED | Kullanıcı 24 Kasım 2026'da Phase 0'ı ACCEPTED olarak onayladı. Kabul kaydedilerek kapatıldı. |
| Phase 0B | CLOSED | Kullanıcı 24 Kasım 2026 tarihinde ACCEPTED olarak onayladı. Python, Node, pnpm, uv, Graphify, WSL 2 ve Docker doğrulandı. Yerel Linux daemon ve hello-world smoke geçti. |
| Phase 1A | CLOSED | Teknik ve fonksiyonel ACCEPTED. Kullanıcının manuel QA sonucu 7/7 PASS. İlk yerel checkpoint `6f209f6777da` kaydedildi. |
| Phase 1A-R | CLOSED | 24 Kasım 2026 tarihinde ACCEPTED. Muğla, 10/5 km, 24/48/72 saat, H1/H2/H3/H5 önceliği ve H4/H6 koşullu kapsam onaylandı. |
| Phase 1B | CLOSED | 24 Kasım 2026 tarihinde kullanıcı teknik kapsamı ACCEPTED olarak onayladı. |
| Phase 1C | CLOSED | 24 Kasım 2026’da kabul koşulları doğrulandı ve ACCEPTED olarak kaydedildi. |
| Phase 1D | CLOSED | 24 Kasım 2026’da yerel kalite kayıtları doğrulandı ve ACCEPTED olarak kaydedildi. |
| Phase 1 genel | CLOSED | Yerel teknik temel ACCEPTED. Uzak CI sonucu GitHub kurulum raporunda izlenir. |
| Phase 2A | CLOSED | Kullanıcı talebindeki koşullara göre 24 Kasım 2026’da ACCEPTED olarak kaydedildi. Kaynak sicili, sınırlı erişim probları ve salt okunur provider readiness doğrulandı. |
| Phase 2B | CLOSED | 24 Kasım 2026'da ACCEPTED ve CLOSED olarak kaydedildi. Üç açıkça etiketlenmiş Muğla noktasında kontrollü Open-Meteo pilotu, 1.314 saatlik değer, çevrimdışı replay ve salt okunur meteoroloji API'si doğrulandı. `as_of_eligible=false` sınırlaması korunur. |
| Phase 2C | CLOSED | Bağımsız denetimle ACCEPTED. Üç canlı Muğla FIRMS yanıtı `EMPTY_VALID`. Pozitif gözlem saklama izole fixture ile doğrulandı. `coverage_status=UNKNOWN` ve `as_of_eligible=false` korunur. |
| Phase 2D | CLOSED | AFAD probu, izinli USGS pilotu ve salt okunur katalog. AFAD kalıcı saklama ve paylaşım hakkı açık. |
| Phase 2E | CLOSED | Kısıtlı tarihsel pilotlar, manifest ve karantina. Bilimsel as-of uygunluğu false. |
| Phase 2F | CLOSED | Bütünleşik doğrulama tamamlandı. |
| Phase 2 genel | CLOSED | Muğla OSM TR-48 sürüm 78 akademik pilot referansı onaylandı. |
| Phase 3 genel | CLOSED (PR #5 merge & Main CI koşuluyla) | Phase 3A, 3B/3B-R, 3C Backend ve 3C Frontend kullanıcı onayıyla tamamlandı. [Phase 3 nihai kabulü](reports/PHASE_3_FINAL_ACCEPTANCE.md) |
| Phase 3A | CLOSED | Onaylı matrise uygun review ve main CI, `aa89da497a88a20247d72dd03c6274320fe35a2c` merge checkpoint'inde doğrulandı. |
| Phase 3B | CLOSED | Kullanıcı 25 Kasım 2026'da Phase 3B ve 3B-R görsel teslimini onayladı. PR #3 merge (`dbb6b5bc`) ve Main CI (`45635620087`) 19/19 PASS ile kapatıldı. [Nihai kabul](reports/PHASE_3B_FINAL_ACCEPTANCE.md) · [Revizyon raporu](reports/PHASE_3B_R_REPORT.md) |
| Phase 3C Backend (3C.1–3C.4) | CLOSED | PR #4 merge (`b78ad1e7ce9139c68611b7054f07d4d8ae554795`) ve Main CI (`45658580522`) 19/19 PASS ile kapatıldı. Copernicus DEM GLO-30 (6 Muğla paftası), `EPSG:32635` 30 m 4 COG, 229+813=1.042 grid özeti, migration `0010_terrain_raster_foundation` ve salt okunur `/api/v1/terrain/*` API doğrulandı. [Rapor](reports/PHASE_3C_BACKEND_REPORT.md) · [80 maddelik matris](reports/PHASE_3C_BACKEND_ACCEPTANCE.md) |
| Phase 3C Frontend | CLOSED (PR #5 merge & Main CI koşuluyla) | Kullanıcı 25 Kasım 2026'da görsel teslimi onayladı. 3B Terrarium arazi, 5 topografya katmanı, Grid Topografya sekmesi, nokta örnekleme, SVG arazi profili, 19/19 kalite kapısı ve 20/20 canlı Muğla ekran görüntüsü doğrulandı. [Nihai kabul](reports/PHASE_3C_FINAL_ACCEPTANCE.md) · [Rapor](reports/PHASE_3C_FRONTEND_REPORT.md) · [45 maddelik matris](reports/PHASE_3C_FRONTEND_ACCEPTANCE_MATRIX.md) |
| Phase 3C genel | CLOSED (PR #5 merge & Main CI koşuluyla) | Backend ve Frontend kabul edildi. [Phase 3C nihai kabulü](reports/PHASE_3C_FINAL_ACCEPTANCE.md) |
| Phase 4 (Wildfire PR #6, #8, #9) | IN_PROGRESS (Bağımsız PR hatlarında) | Yerel birincil edinim tamamlandı (PR #6), ML hazırlığı donduruldu (PR #8), bulut edinim hattı aktif (PR #9); VIIRS Colab kullanıcı yönetiminde. |
| Phase 6 (Flood PR #10–#13) | REVIEW_REQUIRED / USER_VISUAL_ACCEPTED | Backend PR #10–#12 tamamlandı; Flood Frontend PR #13 (`77f5d853`) `USER_VISUAL_ACCEPTED`. |
| Phase 7 (Earthquake PR #7) | ACCEPTED / CLOSED (FROZEN) | `LOCAL_RESEARCH_READY` (`0b73b711`), dondurulmuştur. |
| Phase 8A–8B (Landslide PR #14–#18) | REVIEW_REQUIRED_WITH_LIMITATIONS | LS-0..LS-4 backend tamamlandı (PR #18 `44bc0b6d`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`); Codex bağımsız hatta `LS-FE-01` geliştirmektedir. |
| Phase 8C — Meteorology MET-0 / MET-0R | REVIEW_REQUIRED_WITH_LIMITATIONS | PR #19 (`f93b6779`, CI `49789727201` SUCCESS): 19 tehlike taksonomisi, 13 kavram ayrımı, 18 fail-closed kaynak, 28 değişken, timestamp-aware ERA5-Land deaccumulation, finite birimler, ensemble & strict as-of cutoff. [MET-0 Raporu](reports/MET_0_FOUNDATION_REPORT.md) · [MET-0R QA](reports/MET_0R_SCIENTIFIC_CONTRACT_QA_REPORT.md) |
| Phase 8C — Meteorology MET-1 / MET-1R | REVIEW_REQUIRED_WITH_LIMITATIONS | PR #20 (`aeb3bb89`, CI `49798074482` SUCCESS): 81 il (`780.043,46 km²`), `1.467` ERA5 `0,25°` + `8.285` provisional `10 km` `EPSG:3035` grid, `20.497` crosswalk, `59` GHCN/`150` ISD metadata (`78/81` il), `663.756` gerçek pilot gözlemi (`60,289 MiB`), MET-1R GHCN zamansal semantik/çatışma muhasebesi/ISD QC/yağış örtüşme sertleştirmesi, `met_0001_foundation` ve 15 API. [MET-1R QA](reports/MET_1R_STATION_SCIENTIFIC_QA_REPORT.md) |
| Phase 8C — Meteorology MET-2 | REVIEW_REQUIRED_WITH_LIMITATIONS | `antigravity/meteorology-met2-historical-inventory`: Tarihsel olay sözleşmeleri (`events.py`), MGM toplu özet ayrımı (`2023: 1.475`, `2025: 1.011`), fail-closed ESWD/AFAD/AMS lisans kapıları (`0 B` izinsiz indirme), `met_0002_historical_inventory` (11 tablo), 13 yeni salt okunur API (`37` toplam), MET-3 `derived-era5-single-levels-daily-statistics` planı (`MODEL_NOT_TRAINED`, `apps/web/` = 0). [MET-2 Kabul Matrisi](reports/MET_2_ACCEPTANCE_MATRIX.md) |
| Phase 5, 9–14 | Planlandı | İlgili faz başlangıç onayı beklenir. |

Onaylanan kapsam Muğla pilotu ve orman yangını tehlikesi, Next.js/TypeScript, MapLibre, FastAPI modüler monolit ve bağımsız işçiler, PostgreSQL/PostGIS, Python 3.12, Node.js 24 LTS, Docker Compose ve WSL 2, CPU önceliği, 24/48/72 saat, TR/EN ve proje kapsamlı Graphify. Bilimsel eşikler adaydır. FIRMS erişimi ile meteorolojik arşiv, yayın zamanı ve bilimsel geçerleme riskleri açıktır. [Teslim raporu](reports/PHASE_0_REPORT.md) · [Risk kaydı](RISK_REGISTER.md)

[Ortam kurulumu](ENVIRONMENT_SETUP.md) · [Phase 0B teslim raporu](reports/PHASE_0B_REPORT.md)

[Phase 1A teslim raporu](reports/PHASE_1A_REPORT.md)

[Phase 1A-R teslim raporu](reports/PHASE_1A_R_REPORT.md) · [Araştırma dizini](research/README.md)

[Phase 1B teslim raporu](reports/PHASE_1B_REPORT.md) · [Nihai doğrulama](reports/PHASE_1B_FINAL_VERIFICATION.md) · [Kabul kaydı](reports/PHASE_1B_ACCEPTANCE.md)

[Phase 1C teslimi](reports/PHASE_1C_REPORT.md) · [Kabul kaydı](reports/PHASE_1C_ACCEPTANCE.md) · [Yerel operasyon komutları](OPERATIONAL_RUNBOOK.md)

[Phase 1D teslimi](reports/PHASE_1D_REPORT.md) · [Phase 1 nihai kabulü](reports/PHASE_1_FINAL_ACCEPTANCE_REPORT.md) · [Phase 2 hazırlığı](PHASE_2_READINESS.md)

[Phase 2A teslimi](reports/PHASE_2A_REPORT.md) · [Kabul kaydı](reports/PHASE_2A_ACCEPTANCE.md) · [Provider readiness](PROVIDER_READINESS.md)

[Phase 2B teslimi](reports/PHASE_2B_REPORT.md) · [Kabul kaydı](reports/PHASE_2B_ACCEPTANCE.md) · [Open-Meteo entegrasyonu](OPEN_METEO_INTEGRATION.md)

[Phase 2C teslimi](reports/PHASE_2C_REPORT.md) · [Bağımsız denetim](reports/PHASE_2C_CODEX_AUDIT.md) · [Kabul kaydı](reports/PHASE_2C_ACCEPTANCE.md) · [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md) · [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md) · [Devir teslim](AGENT_HANDOFF.md)

[Phase 2D](reports/PHASE_2D_REPORT.md) · [Phase 2E](reports/PHASE_2E_REPORT.md) · [Phase 2F](reports/PHASE_2F_REPORT.md) · [Phase 2 kabul matrisi](reports/PHASE_2_FINAL_ACCEPTANCE.md)

[Muğla pilot referansı kabulü](MUGLA_PILOT_BOUNDARY.md). Phase 2 kapanış kayıtları PR #1 merge ve main kalite koşusunun başarısıyla yürürlüğe girer.

[Phase 3A teslimi](reports/PHASE_3A_REPORT.md) · [90 maddelik kabul kaydı](reports/PHASE_3A_ACCEPTANCE.md) · [Phase 3B nihai kabulü](reports/PHASE_3B_FINAL_ACCEPTANCE.md) · [Phase 3C hazırlığı](PHASE_3_READINESS.md)


## MET-2R + MET-3 Güncellemesi (2026-12-16)
- **PR #21 (`antigravity/meteorology-met2-historical-inventory`, MET-2R):** `HEAD: 2b219cedb2b6f1449958df75d6e0144e8f22f951`, Exact-Head CI **`49803320926` SUCCESS**. Olay zamanı (`EXACT_UTC`/`DAY`/`MONTH`/`YEAR`/`UNKNOWN`), hortum `F`/`EF`/`IF` regex, dolu eşik operatörü, coğrafi `within_turkiye_boundary='UNKNOWN'` varsayılanı, 5 kalite değerlendirme kapsamı ve etki/lisans sızıntı engelleri sertleştirildi.
- **MET-3 (`antigravity/meteorology-met3-climatology-extremes`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.
  - Genişletilmiş Türkiye GHCN-Daily arşivi **59/59** istasyon tamamlandı (`71,76 MiB` yeni transfer, `0` hata); WMO-No. 1203 uygunluk **`9/177`**, AFET360 konservatif **`0/177`**; gerçek 2024 ETCCDI örnekleri üretildi.
  - CDS `derived-era5-single-levels-daily-statistics` (`10.24381/cds.4991cf48`) smoke testi `1/3` parça doğrulandı (`smoke_tmax_2024_07.nc`, `27.686 B`, `0,25°` tam uyum); 2. istek ECMWF koruma kuyruğunda >5 dk bekledi; 35 yıllık ERA5 çekimi `PARTIAL`.
  - `met_0003_climatology_extremes` (9 tablo, `afet360_app` SELECT-only) ve 13 yeni salt okunur API (toplam 50 endpoint) eklendi. `apps/web/` değişikliği = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `provisional=true`.


## MET-3R + MET-4 Güncellemesi (2026-12-16)
- **PR #22 (`antigravity/meteorology-met3-climatology-extremes`, MET-3R):** `HEAD: fd36162b8fa952763f135a6e0d0964ccd7820baf`, Exact-Head CI **`49814957344` SUCCESS** (`19/19 PASS`). Çift yönlü baseline sızıntı koruması (`1991-01-01..2020-12-31`), `>=24/30` distinct baseline yılı, Hyndman-Fan R8 kuantil, Zhang et al. (2005) baz-içi bootstrap, yıllık eksik gün zorunlu uygulaması, değişken-duyarlı WMO-No.1203 ilhamlı hazırlık (`9/177`: `TMAX: 6`, `TMIN: 3`, `PRCP: 0`), resumable ERA5 CLI runner (`scripts/meteorology_era5_acquisition.py`), kalıcı transfer defteri (`75.273.766 B` devralındı) ve bağımsız Colab notebook (`notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`) tamamlandı.
- **MET-4 (`antigravity/meteorology-met4-temperature-extremes`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.
  - 13 kavram ayrımı, 10 araştırma epizot tanımı (`3/5/6` gün yerel yüzdelik + sabit `35 °C`/`0 °C` + bileşik gündüz/gece), cross-year soğuk hava dalgası politikası, EHF/Heat-Stress fizibilitesi (`temperature_extremes.py`).
  - 59 gerçek GHCN-Daily istasyonu (2021–2025): `20/59` `TX90p`, `24/59` `TN10p`, `19/59` bileşik uygun istasyon; `hw_tx90p_3d=398`, `cw_tn10p_3d=211` (`44` cross-year), `compound_tx90p_tn90p_3d=79`, `compound_tx90p_tr20_3d=37`.
  - Additive migration `met_0004_temperature_extremes` (6 tablo, `afet360_app` SELECT-only) ve 11 yeni salt okunur `/api/v1/meteorology/temperature/*` endpointi (`61` toplam). `apps/web/` değişikliği = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false`, `negative_label_count=0`.


## MET-4R + MET-5 Güncellemesi (2026-12-16)
- **PR #23 (`antigravity/meteorology-met4-temperature-extremes`, MET-4R):** `HEAD: 648ad7c80bfb829fad7a320a47f83a8f184e833a`, Exact-Head CI **`49821964640` SUCCESS** (`19/19 PASS`). Çelişkili mükerrer tarih/revizyon/kimlik/QC engelleri, 7-durumlu gün & 5-durumlu sınır sansürleme (`272` `CONFIRMED` / `126` `CENSORED/INTERRUPTED` `hw_tx90p_3d`), MET-3R uyumlu frost/ice/TR tamlığı (`26/295` strict tam istasyon-yılı, `0/295` 0-eksik-gün frost-free span), bileşik `Tmax >= Tmin` ve ayrı gündüz/gece aşımı, ERA5 provenance ve bileşik SHA-256 `episode_id` sertleştirildi.
- **MET-5 (`antigravity/meteorology-met5-precipitation-wind`):** `REVIEW_REQUIRED_WITH_LIMITATIONS`.
  - 17 kavram taksonomisi, 5 günlük yağış + 8 rüzgâr/hamle araştırma tanımı, çok süreli birikim (`1h..72h`, `6h` doğal minimumdan `1h/3h` üretilmedi), dairesel rüzgâr yönü (`calm` ayrı), bileşik rüzgâr–yağış adayları (`3` aday, `verified_storm=false`), GEV/GPD yeterlilik kapısı (`0` uydurma dönüş düzeyi) ve Flood/Landslide/Wildfire handoff (`precipitation_wind.py`).
  - Gerçek arşiv yeniden işleme (`0 B` yeni transfer, `292,33 s`, `234,84 MiB` peak traced): 59 GHCN (`1.594` `>=25mm` / `529` `>=50mm` epizot, `184` `>=50mm` / `22` `>=100mm` gün, `8/295` strict tam istasyon-yılı) + 7 ISD (`55.120` rüzgâr, `4.097` hamle, maks hamle `24,7 m/s`, `0` çatışma).
  - Additive migration `met_0005_precipitation_wind` (10 tablo, `afet360_app` SELECT-only) ve 15 yeni salt okunur endpoint (`76` toplam). `apps/web/` = **0**. `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false`.

- **2026-12-16 — Heyelan Frontend PR #25 (`codex/landslide-ls-fe-01-research-workspace`, `07c6f768015fbd85e3f1678522f093a440659709`, CI `49837185460` SUCCESS):** Kullanıcı görsel incelemesi tamamlandı — görsel durum `USER_VISUAL_ACCEPTED`, bilimsel/teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` (Heyelan frontend branch'ine müdahale edilmedi).
- **2026-12-16 — MET-5R (PR #24 `antigravity/meteorology-met5-precipitation-wind`, HEAD `e19017a33798874bae761a3913e9a224bbd37fcc`, CI `49846416438` SUCCESS):**
  - `precipitation_wind.py` bilimsel QA sertleştirmesi: `daily_max_included_in_valid_five_day_window` ile Giresun (`156,0 vs 131,5 mm`) ve Kütahya (`150,1 vs 91,0 mm`) eksik-gün adaları kanıtlandı (`85/295` istasyon-yılı); 4 ayrı yıllık toplam (`0/295` tam gözlenen, `8/295` ETCCDI uygun); gerçek ardışık `DJF_cross_year`; dürüst rüzgâr sürekliliği (`VERIFIED_CONTINUOUS_INTERVAL=0`); tanımsız dairesel ortalama (`R < 1e-3`); yarı-açık `(ws, we]` bileşik eşleşme (`3 -> 1` aday, `DAILY_COOCCURRENCE_ONLY`); EVT `AFET360_CANDIDATE_RESEARCH_CRITERIA`.
- **2026-12-16 — MET-6 (`antigravity/meteorology-met6-convective-environments`, stacked on PR #24, `REVIEW_REQUIRED_WITH_LIMITATIONS`):**
  - `convective_environments.py` (15 kavram, 21 değişken, $\Phi \to Z$ dönüşümü, yeraltı basınç dışlama, gerçek `0-6/0-1 km AGL` shear vs `10m-500hPa` proxy, 5 durumlu $0\,^\circ\text{C}$ donma seviyesi, Bunkers SRH çözünürlük kapısı, eksik girdisiz SCP/STP/EHI, uzaktan algılama/hazırlık kayıtları).
  - Kontrollü 4 vaka açık kaynak pilotu (Open-Meteo 12 basınç seviyesi, CC BY 4.0, non-CDS): `59.546 B` (%0,1136 / 50 MiB), `232,12 MiB` peak traced Python RAM, 231 yeraltı seviyesi dışlandı, 0 paralel CDS isteği. CDS `5c1d87e1-7f92-4246-9ead-00fc81c45d33` hâlâ `QUEUED` (`1/3` smoke, `0/105` ulusal ERA5).
  - Additive migration `met_0006_convective_environments` (10 tablo, `BYTEA` yok, `afet360_app` SELECT-only), `scripts/quality_recovery.py` güncellendi, 15 yeni salt okunur `/api/v1/meteorology/convection/*` endpoint (`91` toplam). `apps/web/` = **0**. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count=0`, `official_warning=false`.


## Meteoroloji & Heyelan Güncel Durum Özeti (16 Aralık 2026)
- **Landslide Frontend (PR #25, HEAD `e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, CI `49843771905` SUCCESS):** `USER_VISUAL_ACCEPTED` (16 Aralık 2026); bilimsel/teknik: `REVIEW_REQUIRED_WITH_LIMITATIONS`.
- **Meteorology PR #26 (MET-6 + MET-6R, HEAD `0cb3ddffe4479675b10f63d580147403a16a0de6`, CI `49853709870` SUCCESS):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Open-Meteo provenance, terrain/AGL, 1500m/600m dikey boşluk kapısı, CIN işaret çelişkisi, Bunkers sıfır-shear reddi, `ZERO_TEMPERATURE_LAYER`).
- **Meteorology MET-7 (`antigravity/meteorology-met7-winter-atmospheric-hazards`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (59 GHCN `SNOW 0/59`, `SNWD 43/59`; 14 ISD station-year present-weather/VIS/sis/toz; CAMS `AUTH_REQUIRED`; Çığ 16-özellik handoff; `met_0007_winter_atmosphere`; 16 salt okunur API; `0 B` ek dış transfer; `apps/web/` `0` değişiklik).
- **ERA5 CDS Checkpoint:** `5c1d87e1-7f92-4246-9ead-00fc81c45d33` hâlâ `accepted` (`QUEUED`), 1/3 smoke, 0/105 üretim, 75.273.766 B / 1,25 GiB.


## MET-7R & MET-8 Güncellemesi (16 Aralık 2026)
- **Meteorology PR #27 (MET-7 + MET-7R, HEAD `e1196c8250672ffa7d21f4ce57faa5a18c8e78c2`, CI `49861311284` SUCCESS):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (sis sürekliliği, SNWD yanlılığı, present-weather QC, VIS cap ve blizzard ortak süre kanıtı sertleştirildi).
- **Meteorology MET-8 (`antigravity/meteorology-met8-nwp-ensemble`):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (gerçek NOAA GFS `0,25°` 16 GRIB2 + GEFS `0,50°` 8/31 üye smoke pilotu `13,95 MiB / 50 MiB`, GDAL `3.12.2` decode, ECMWF TLS `HTTP 200`, `met_0008_nwp_ensemble`, 16 salt okunur API -> toplam `123` MET API, `apps/web/` `0` değişiklik).
- **ERA5 CDS & CAMS Checkpoint:** CDS Tmin `5c1d87e1` hâlâ `accepted` (`QUEUED`); CAMS ADS `AUTH_REQUIRED`. Landslide PR #25 (`e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, `USER_VISUAL_ACCEPTED`) korundu.


## MET-8R & MET-9 / MET-9R Durum Güncellemesi (17 Aralık 2026)

- **PR #28 (MET-8R):** HEAD `879a1fe6ca2ef732c3495e16ad14336d3d99b521`, CI `49869049643` **SUCCESS**.
- **PR #29 (MET-9 + MET-9R, `antigravity/meteorology-met9-verification-calibration`):**
  - MET-9R bilimsel QA sertleştirmesi (`met9r.verification_engine.v2`): pair UTC/±30 dk/yükseklik/birim/koordinat/duplicate koruması, `PersistenceReferenceRecord` zaman sızıntı muhasebesi, 31/31 `FULL_ROSTER` kimlik kanıtı & metadata homojenliği, kronolojik split hedef geçerlilik/duplicate koruması ve küçük cluster bootstrap uyarısı.
  - Gerçek pilot salt okunur yeniden doğrulama (`0 B` yeni NWP transferi): 12Z (`111/112`, %99,1) vs 00Z (`116/336`, %34,5; Siirt `0/48`) gözlem eksikliği seçilim etkisi belgelendi; 140 gerçek OpenAPI GET endpoint parity düzeltildi (`METEOROLOGY_FRONTEND_HANDOFF.md`).
  - ERA5 CDS kontrollü resume (orijinal MET-3 defteri): `smoke_tmin_2024_07.nc` (`5c1d87e1`, `27.559 B`, SHA-256 doğrulandı) → smoke **`2/3`**; `smoke_prcp_2024_07` (`8ce6edb5`) tek eşzamanlılıkla `QUEUED`; `0/105` ulusal üretim.
- **Kapanış Statüsü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`, `apps/web/` 0 değişiklik, Graphify `NOT_RUN`).


## DROUGHT-0 Kuraklık Araştırma Modülü Foundation Güncellemesi (17 Aralık 2026)

- **Branch / Worktree:** `antigravity/drought-dr0-foundation` (`AFET360-Drought-Foundation`, base = MET-9R `209b066399e12a8669e1b2c2537ce11a7f3f4b75`, CI `49992488408` SUCCESS).
- **Kapsam:** `apps/api/afet360_api/drought/` (12 kavramlı taksonomi, 30 fail-closed kaynak, 37 değişken, 16 indeks/yöntem, 14 typed contract, SPI/SPEI yeterlilik kapısı, 3'lü flash drought ailesi, bileşik sıcaklık–kuraklık sözleşmesi, 6 çapraz afet devri), additive PostGIS migration `dr_0001_foundation` (`down_revision = met_0009_verification`, `drought` şeması, 12 tablo, BYTEA yok, `afet360_app` yalnız `SELECT`), 13 salt okunur `/api/v1/drought/*` API endpoint'i, `tests/drought/test_dr0_foundation.py` ve 17 teknik belge/rapor.
- **Kapanış Statüsü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`, `apps/web/` = 0 değişiklik, yeni dış transfer = `0 B`, Graphify `NOT_RUN`).


## DROUGHT-0R + DROUGHT-1 Güncellemesi (17 Aralık 2026)

- **PR #31 (DROUGHT-0R):** Final HEAD `59746ddbaa4e95dfbedd1ad7442f38f706e7d64d`, Exact-Head CI **`50049168723` SUCCESS** (`19/19`).
- **MET-3 ERA5 Günlük Smoke:** `smoke_prcp_2024_07.nc` (`8ce6edb5`, `26.938 B`) indirildi ve doğrulandı → **3/3 `VERIFIED_COMPLETE`** (`0/105` ulusal üretim; MET-3 defteri ayrı).
- **DROUGHT-1 (`antigravity/drought-dr1-national-data-infrastructure`, worktree `AFET360-Drought-DR1`):**
  - Resumable 500 MiB acquisition motoru (`acquisition.py`, `scripts/drought_dr1_acquisition.py`), `national_data.py`, `dr_0002_national_data` additive PostGIS migration (11 yeni tablo + DROUGHT-0R SQL sertleştirmesi), +20 salt okunur endpoint (**33 toplam** `/api/v1/drought/*`).
  - Gerçek veri edinimi & QA (`21.833.212 B` / `20,82 MiB` <= `500 MiB`): ERA5-Land aylık Grup A (`tp`, `t2m`) **`444/444` ay (`1989–2025`)** `VERIFIED_COMPLETE` (warm-up `24/24`, reference `360/360`, eval `60/60`), `8.613` Türkiye `0,10°` hücresi (`8.258` kara), 81 il (`10.998` bağ) ve 115 HydroBASINS EU L6 (`11.391` bağ, `%99,9968` kapsama), 59 GHCN aylık denetim (`0/59` WMO PRCP korundu) ve 6 istasyon strict-tam kıyas (`r = 0,588..0,924`), CORINE 2018 `FEASIBILITY_ONLY_NOT_ACQUIRED` (0 sentetik maske), Grup B/C/D `NOT_ACQUIRED`.
- **Kapanış Statüsü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`, `apps/web/` = 0 değişiklik, Graphify `NOT_RUN`).


## DROUGHT-1R Bilimsel & Teknik QA Güncellemesi (18 Aralık 2026)

- **PR #32 (`antigravity/drought-dr1-national-data-infrastructure`, DROUGHT-1R):**
  - `verify_era5_land_netcdf()` sertleştirildi: tam `YYYY-MM`, duplicate/sırasız timestamp reddi, birim/shape/monotonicity/`0,1°` parity, CF `scale_factor`/`add_offset`, `_FillValue`, zamanla değişen maske ve 6 ayrı maske kategorisi (`LAND_VALID`, `OCEAN_MASKED`, `COASTAL_MASKED`, `MISSING_LAND_DATA`, `FAILED_QC`, `UNKNOWN_MASK`).
  - `acquisition.py` + `download_cds_package()`: disk alanı ön kontrolü, tek aktif istek kilidi, `provider_request_id` kalıcılığı, başarısız/yeniden deneme bayt muhasebesi, arşiv bombası `max_file_count = 512` ve şeffaf stream limiti notu.
  - `national_data.py`: `compute_grid_fingerprint()`, `canonical_era5_land_cell_id()`, `summarize_grid_coverage_areas()` (geometrik `%100,00` vs geçerli kara `%98,94`), `compute_area_conserving_crosswalk()` clamp öncesi örtüşme karantinası (`QUARANTINED_OVERLAP_EXCESS`) ve `evaluate_per_cell_monthly_readiness()` (memoize edilmiş 444 aylık per-cell denetimde `8.258/8.613` uygun, `355` hariç — `all_cells_eligible=false`).
  - Mevcut 5 Grup A arşivi `0 B` transferle yeniden doğrulandı (`81,49 s`, OS Peak RSS `1057,10 MiB`, Traced `400,01 MiB`, `5/5` SHA-256 PASS). 3 yeni DROUGHT-1R raporu teslim edildi.


## DROUGHT-1R + DROUGHT-2 G�ncellemesi (20 Aral�k 2026)

- **PR #32 (DROUGHT-1R):** HEAD `98fd083b72e851b4e6f4f39c6458a29ca8e6a7b2`, CI `50624323206` **SUCCESS**.
- **DROUGHT-2 (`antigravity/drought-dr2-meteorological-drought`):** SPI-1/3/6/9/12/24 (Gamma MLE + karma s�f�r olas�l���), ERA5-Land PRCP i�in �r�ne �zg� kontroll� baseline freeze (`8.258` uygun / `355` hari� h�cre; genel `baseline_frozen=false`), `dr_0003_meteorological_drought`, +20 salt okunur endpoint (toplam `53` drought GET), 8 ulusal SPI-12 ara�t�rma epizotu. CHIRPS/GPCC `NOT_ACQUIRED` (`0 B`). OS Peak RSS `435,9 MiB`, disk `73,1 MiB`. `apps/web/` = 0. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `official_drought_declaration=false`; Graphify `NOT_RUN`. Ba��ms�z do�rulama yoktur; 2023 SPI-12 sonu�lar� kuyruk k�rpma s�n�r�na dayan�r.


## DROUGHT-2R Critical Scientific Incident Recovery (21 Aral�k 2026)
- **PR #34 (ntigravity/drought-dr2-meteorological-drought, DROUGHT-2R):** ECMWF bilinen hatas� (DR2_ERA5L_ACCUMULATION_202209_202402, 2022-09..2024-02, 18 ay) 00:00 UTC monthly_averaged_reanalysis_by_hour_of_day ile onar�ld� (734.959 B <= 50 MiB; 2022-08 kontrol fark�  .0 mm, 2023-01 +20.35 mm).
- **Yeniden Do�rulanan Sonu�lar (ERA5_LAND_MONTHLY_PRCP_1991_2020_V2):** 2023 ulusal ya��� 416.29 -> 800.64 mm (+13.97%, MGM +11.9%); SPI-12 k�rpma 11.629 -> 0; il s�n�rda 29/81 -> 0/81; izole scipy==1.15.2 say�sal QA PASS (max_spi_abs_diff = 1.05e-10). OS Peak RSS 533.46 MiB, disk 82.96 MiB, 30/30 test PASS, pps/web/ = 0. CHIRPS/GPCC NOT_ACQUIRED (  B).
