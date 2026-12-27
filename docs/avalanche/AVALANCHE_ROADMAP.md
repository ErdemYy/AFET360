# AFET360 — Türkiye Ulusal Çığ Araştırma Modülü Yol Haritası (`AVALANCHE_ROADMAP`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Aktif Faz:** `AVALANCHE-0` · **Sonraki Onay Bekleyen Faz:** `AV-1 (NOT_STARTED)`  
**Korunan Statüler:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_avalanche_warning=false` · `operational_avalanche_forecast=false` · `forecast_active=false`

## 1. Yönetici Özeti

Bu yol haritası, AFET360 Türkiye Ulusal Çoklu Afet Araştırma Platformu altında bağımsız **Çığ Araştırma Modülünün** aşamalı, bilimsel olarak doğrulanabilir ve kaynak bütçesine uygun geliştirme sırasını tanımlar. Hiçbir faz kullanıcı açık başlangıç onayı olmadan başlatılmaz.

## 2. Faz Yapısı ve Bilimsel Kapılar

| Faz | Başlık | Temel Kapsam ve Çıktılar | Ön Koşul / Kapı | Durum |
| --- | --- | --- | --- | --- |
| **AV-0** | Bilimsel Temel ve Mimari Foundation | 17 kavram taksonomisi, fail-closed kaynak sicili, değişken/yöntem sicili, 81 il + dağlık alan coğrafi tasarımı, kanonik 10 alanlı tarihsel olay sözleşmesi, `av_0001_foundation` migration, 11 salt okunur GET API, literatür/fizibilite/kabul belgeleri (`0 B` yeni dış transfer). | DROUGHT-10 PR #42 tabanı (`dr_0010_forecast_verification`) | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| **AV-1** | Ulusal Coğrafi ve Arazi Altyapısı | 81 il ulusal çerçevesi korunarak Doğu Anadolu, Doğu Karadeniz/Kaçkarlar, Toroslar ve diğer dağlık kütleler için Copernicus DEM GLO-30 (30 m) edinimi (Muğla + Rize mevcut paftaları tekrar indirilmeden salt okunur yeniden kullanılır), eğim/bakı/eğrilik/pürüzlülük türetimi, yükselti kuşakları ve `LOW_PHYSICAL_SUSCEPTIBILITY` vs `DATA_INSUFFICIENT_UNASSESSED` ayrımı. | AV-0 kabulü + açık AV-1 başlangıç onayı + bütçe onayı | `PLANNED_NOT_STARTED` |
| **AV-2** | Türkiye Tarihsel Çığ Olay Envanteri | Kanonik 10 alanlı şemaya uygun olarak lisans/izin denetimi tamamlanmış akademik Türkiye çığ kayıtlarının ve (izin alınırsa) AFAD TABB kayıtlarının normalize edilmesi, tekrar kayıt/belirsizlik muhasebesi, kanıt statüsü ayrımı; doğrulanmamış olayların eğitim etiketi dışı bırakılması. | AV-1 kabulü + kaynak izin denetimi | `PLANNED_NOT_STARTED` |
| **AV-3** | Kar Örtüsü ve Kar Depolama Araştırması | MODIS (`MOD10A1`/`MYD10A1` 500 m) günlük kar örtüsü, Sentinel-2 (10–20 m) yüksek çözünürlüklü doğrulama ve Sentinel-1 C-bant SAR ıslak kar izleme pilotları; DROUGHT-6R aylık ERA5-Land `sd`/`sde`/`rsn` verisinin yalnızca makro-klimatolojik bağlam olarak entegrasyonu. | AV-1/AV-2 + açık bütçe onayı | `PLANNED_NOT_STARTED` |
| **AV-4** | Çığ Başlangıç Alanı (PRA) ve Statik Duyarlılık | Bühler et al. (2018) / Sykes et al. (2022) tabanlı otomatik PRA (28°–55° eğim, eğrilik, pürüzlülük, ESA WorldCover 10 m orman maskesi) ve statik duyarlılık haritalaması. Aktif çığ olasılığı ve olay tespitinden kesin olarak ayrıdır. | AV-1 + AV-3 | `PLANNED_NOT_STARTED` |
| **AV-5** | Dinamik Meteorolojik Tetikleyiciler | MET-7 (`AvalancheMeteorologicalFeatureHandoff`) + hedefli saatlik ERA5-Land + (izin alınırsa) MGM yüksek irtifa istasyonları ile HN24/48/72 kar yüklemesi, rüzgârla kar taşınımı ortamı, ani ısınma (lodos), donma-erime ve yağmur-kar (RoS) analizi. | AV-3 + AV-4 | `PLANNED_NOT_STARTED` |
| **AV-6** | Çığ Hareketi ve Yayılım Araştırması | Açık kaynak **AvaFrame (`com1DFA`)** / Voellmy-Salm senaryo akış modellemesi ve Sentinel-1 SAR enkaz tespiti pilotları; belgelenmiş Türk vakaları (Üzengili, Yaylaönü, Bahçesaray) üzerinde geriye dönük (back-calculation) duyarlılık analizi. | AV-2 + AV-4 | `PLANNED_NOT_STARTED` |
| **AV-7** | Maruziyet ve Belgelenmiş Etkiler | OpenStreetMap (ODbL 1.0 uyumlu) kırsal yerleşim, bina, dağ karayolu/geçit (örn. Karabet Geçidi) ve enerji hattı katmanlarının PRA/yayılım zonlarıyla çakıştırılması; mekânsal maruziyetin can kaybı tahmini olmadığının korunması. | AV-4 + AV-6 | `PLANNED_NOT_STARTED` |
| **AV-8** | Tahmin ve Doğrulama Hazırlığı | Yalnızca yeterli doğrulanmış envanter, yüksek irtifa meteoroloji ve sızıntısız kronolojik/mekânsal holdout kapısı sağlandığında istatistiksel referans baseline, kalibrasyon ve belirsizlik doğrulama protokolü. Resmî uyarı üretmez. | AV-2 + AV-5 + AV-7 + bağımsız veri yeterlilik denetimi | `PLANNED_NOT_STARTED` |
| **AV-9** | Nihai Backend Denetimi | Tam OpenAPI parity, izole DB migration/recovery doğrulaması, bilimsel bütünlük denetimi ve Codex frontend devir paketi. | AV-8 kabulü | `PLANNED_NOT_STARTED` |
| **AV-FE-01** | Codex Frontend Geliştirmesi | Yalnızca Codex tarafından yürütülecek profesyonel UI/UX ve harita araştırma çalışma alanı geliştirmesi. | AV-9 kabulü + kullanıcı onayı | `PLANNED_NOT_STARTED` |

## 3. Fizibiliteye Dayalı Sıralama Gerekçesi

1. **AV-1 (DEM ve Arazi) ilk fiziki edinim fazıdır** çünkü Copernicus DEM GLO-30 açık lisanslıdır (`OPEN_VERIFIED`), Muğla ve Rize paftaları yerel olarak hazırdır ve Türkiye'nin gerçek çığ araştırma zonlarını (Doğu Anadolu, Doğu Karadeniz, Toroslar) tanımlamadan kar/tetikleyici/yayılım çalışması yapılamaz.
2. **AFAD TABB ve MGM yüksek irtifa istasyonları** `BLOCKED_PERMISSION_REQUIRED` statüsündedir; bu nedenle AV-2 ve AV-5 planları kurumsal izin alınamadığı durumda açık/hakemli ikincil yollar ile dürüst sınırlama raporlaması üzerine kuruludur.
3. **AV-0 aşamasında AV-1 başlatılmaz.**


## AVALANCHE-0R ve AVALANCHE-1 Güncellemesi (26 Aralık 2026)

- **AV-0R (`bb0c4997c761c8deb46a60a49d2b18cee9a4433b`, PR #43, CI `51952610647` SUCCESS):** Zamansal/mekânsal olay sözleşmesi (`av0r.contracts.v2`), 7 boyutlu fail-closed lisans/kimlik doğrulama/koşul allowlist kapısı ve 3 AV-0R QA raporu tamamlandı.
- **AV-1 (`antigravity/avalanche-av1-national-terrain`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** 81 il (`780.043,46 km²`), 19 Copernicus DEM GLO-30 paftası (`8` yeniden kullanım + `11` yeni = `401,47 MiB`), 3 yeni ESA WorldCover 2021 10 m paftası (`212,42 MiB`), toplam yeni transfer `615,888 MiB <= 700 MiB` (`0 B` retry), Peak OS RSS `989,38 MiB <= 2 GiB`, 8/8 analitik sayısal doğrulama PASS, `av_0002_national_terrain` migration (`22` tablo, `0 BYTEA`, `afet360_app` SELECT-only) ve `25` salt okunur GET API teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-2` (`PLANNED_NOT_STARTED` — `docs/avalanche/AVALANCHE_2_HISTORICAL_EVENT_ACQUISITION_PLAN.md`).


## AVALANCHE-1R ve AVALANCHE-2 Güncellemesi (26 Aralık 2026)

- **AV-1R (PR #45, HEAD `6664188b8d978ece94a237d9e79a03a65a7b6813`, Full CI `51976999424` SUCCESS):** `77` kalıcı GeoTIFF türetim katmanı (`11` öncelikli dağlık pafta, `512×512` GeoTIFF blok boyutu), kesin geodezik vs piksel-merkez alan muhasebesi, aynı maskeli `mean_slope/tri/relief`, tam raster kantiller, düz yüzey eğrilik `NaN`, kanıt temelli 21 seam QA (`78,045 m` Cilo–Sat profili), native `10 m` WorldCover (`2,22 milyar` piksel, `21` il, 5 DR-5 `.npz` hariç) ve `ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP` etiketi tamamlandı.
- **AV-2 (`antigravity/avalanche-av2-historical-inventory`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `10` kaynak denetlendi (`1` `CC-BY-3.0` tam metin PDF, `6` bibliyografik, `3` engelli — AFAD TABB & MGM `BLOCKED_PERMISSION_REQUIRED`), `13` `SOURCE_RECORD`, `4` `RECONCILIATION_CANDIDATE` (`0` belirsiz auto-merge), `11` `CANONICAL_AVALANCHE_EVENT`, `7` site-context AV-1R DEM eşleşmesi (`release_slope = NULL`), `0/11` pozitif eğitim adayı (3 hedef) ve `negative_label_count = 0`, `av_0003_historical_inventory` (`32` tablo) ve `39` GET API teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-3` (`PLANNED_NOT_STARTED` — `docs/avalanche/AVALANCHE_3_SNOW_DATA_ACQUISITION_PLAN.md`).


## AVALANCHE-2R ve AVALANCHE-3 Güncellemesi (27 Aralık 2026)

- **AV-2R (PR #46, HEAD `11405b9ef80ca7d08004c65b4cfb22fbc33ee64b`, Exact-Head Full CI `52084846342` SUCCESS):** Üzengili 1. ardışık olayındaki uydurma `05:25 UTC` kaldırıldı (`EXACT_HOUR` aralık), 4 `EXACT_DAY` olayında `00:00 UTC` yerine IANA `Europe/Istanbul` gün aralığı uygulandı, `CORROBORATED_MULTI_SOURCE` (`>=2` bağımsız belge SHA-256) kuralıyla `1 -> 0` düzeltildi (`1` bağımsız belge, `4` üst atıf), `quality_security.py` exact SHA-256 hash allowlist'e daraltıldı ve izole PostGIS importer + `av_0003` parity PASS doğrulandı.
- **AV-3 (`antigravity/avalanche-av3-snow-observations`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** 18 kar kavramı (`SNOW_CONCEPT_REGISTRY`), DROUGHT-6R 444 aylık ERA5-Land (`sd`, `sde`, `rsn`, `sf`, `smlt`, `0 B` ek transfer; 2021–2025 DJF `-40,81%`, JFM `-37,62%`), 6 dağlık pilotta `36` gerçek uydu sahnesi (`12` Sentinel-2 L2A + `12` MODIS Terra + `12` MODIS Aqua) + `6` Sentinel-1 IW GRD fizibilite çifti (`WET_SNOW_PROCESSING_NOT_READY`), `35,10 MiB <= 250 MiB` (smoke `2,68 MiB <= 20 MiB`), Peak RSS `787,26 MiB`, disk `30,64 MiB`, `av_0004_snow_observations` (`44` tablo, `0 BYTEA`, `afet360_app` SELECT-only) ve `58` salt okunur GET API teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-4` (`PLANNED_NOT_STARTED` — `docs/avalanche/AVALANCHE_4_RELEASE_AREA_SUSCEPTIBILITY_PLAN.md`).


## AVALANCHE-3R ve AVALANCHE-4 Güncellemesi (27 Aralık 2026)

- **AV-3R (PR #47, HEAD `6809b40f0025d00451e3bdef42f2d2f4b11b246f`, Exact-Head Full CI `52090190259` SUCCESS):** DROUGHT-2R/6R konservatif Türkiye kar maskesi (`8.613` kesişen / `8.258` geçerli kara hücresi; `1.505` Türkiye dışı/deniz hücresi elendi), gerçek cross-year DJF (`36,868 -> 21,207 mm`, `-42,48%`) ve JFM (`50,668 -> 31,156 mm`, `-38,51%`), ortak geçerli destekte SWE/derinlik/yoğunluk QA (`E[sd]=134,32` vs `E[sde*rsn]=135,14` vs `E[sde]*E[rsn]=113,79 mm`), 36 uydu sahnesinde konservatif piksel–AOI alan muhasebesi (`32/36 -> 0/36` taşma), Sentinel-2 grid/offset QA, MODIS/S2 çapraz kaynak QA (`NON_EQUIVALENT_EXPLORATORY_COMPARISON`), tarihsel eşleştirme QA (`8 PRE_SATELLITE_ERA_CONFIRMED`, `2 ARCHIVE_NOT_ACQUIRED`, `1 UNKNOWN_EVENT_TIME`) ve 8 AV-3R raporu tamamlandı.
- **AV-4 (`antigravity/avalanche-av4-release-susceptibility`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `pra_engine.py` (`av4.pra_susceptibility.v1`, 7 doğrulanmış DOI literatür, 3 eğim seti, 3B yüzey normali VRM, pozitif Terrain Openness, 4-azimut statik Winstral Sx, ESA WorldCover 10 m orman bağlamı, AV-3R kar klimatolojik zarfı, 5 PRA senaryosu A–E, sıfır sessiz ağırlık dağıtımı), `19` DEM paftası tam değerlendirmesi (`0 B` dış transfer, Peak RSS `1.304,48 MiB`, disk `4,67 MiB`, `114` aday poligon, `%15,05` tam fiziksel destek / `%84,95` `UNASSESSED`), `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE` (`0` ROC-AUC), `av_0005_release_susceptibility` (`56` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only) ve **`73`** salt okunur GET API (`+15`) teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-5` (`PLANNED_NOT_STARTED` — `docs/avalanche/AVALANCHE_5_DYNAMIC_TRIGGER_ACQUISITION_PLAN.md`).


## AVALANCHE-4R ve AVALANCHE-5 Güncellemesi (27 Aralık 2026)

- **AV-4R (PR #48, HEAD `291dc9a00c4ce14e57c67ed11c42f426c657c0c3`, Exact-Head Full CI `52101327789` SUCCESS):** Fiziksel eğim kapısı (`CONTINUOUS_TERRAIN_RESEARCH_SCORE` / `PHYSICAL_SLOPE_ELIGIBILITY` / `POTENTIAL_RELEASE_AREA_CANDIDATE`, ulusal Senaryo E PRA `73.840,486 -> 18.760,008 km²`, `52.398,354 km²` düz/uygunsuz arazi bastırıldı), fail-closed bulanık sözleşme ve mekânsal ızgara paritesi, `convex_hull` kaldırılarak kesin raster poligonizasyonu (`643` aday, `0` kırpılan, `2.602` korunan iç delik, `<= 0,143%` geodezik fark), pilot AOI vs DEM pafta sınırı ayrımı (`108` AOI / `0` DEM), kesin piksel–81 il kesişimi (`45.038,189 km²` Türkiye dışı hariç, `%14,48` tam destek / `%85,52` `UNASSESSED`), ERA5-Land `np.clip` kaldırılarak `57.540.960` alan dışı piksel maskelemesi, WorldCover `10/3` çözünürlük parite denetimi + ayrıştırılabilir konservatif sınıf alanı agregasyonu ve 6 AV-4R QA raporu tamamlandı.
- **AV-5 (`antigravity/avalanche-av5-dynamic-triggers`, `AFET360-Avalanche-AV5`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `dynamic_triggers_engine.py` (`av5.dynamic_triggers.v1`, 8 doğrulanmış DOI, MET-0R saatlik ERA5-Land deaccumulation, `SF_WE_6/12/24/48/72H` vs `HN=NULL`, kar depolama state/flux ayrımı, saatlik rüzgâr/dairesel yön/Winstral `Sx` fail-closed, `ΔT6/12/24` & donma-çözülme, fail-closed Rain-on-Snow, 6 ayrı bileşen + sıfır sessiz ağırlık dağıtımlı bileşik gösterge, strict as-of, AV-2R 11 olay eşleştirme), `0 B` MET-7 yeniden kullanımı (`59` GHCN + `14` ISD), `48,2615 MiB <= 250 MiB` (`0 B` retry, smoke `0,223 MiB`) `4/4 VERIFIED_COMPLETE` saatlik ERA5-Land (`6` pilot × `3` kış epizodu = `4.320` saatlik gözlem, `528` PRA–hava crosswalk), `av_0006_dynamic_triggers` (`68` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only), **`93`** salt okunur GET API (`+20`), `66/66` pytest PASS ve 20 yeni AV-5 raporu/AV-6 planı teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-6` (`PLANNED_NOT_STARTED` — `docs/reports/AVALANCHE_6_RUNOUT_MODELING_PLAN.md`).


## AVALANCHE-5R ve AVALANCHE-6 Güncellemesi (27 Aralık 2026)

- **AV-5R (PR #49, HEAD `5e50fd1e5a8b6d1ba6185ddd7ef68ff9c4767a02`, Exact-Head Full CI `52111409169` SUCCESS):** AV-4R Peak OS RSS `2.071,72 → 747,34 MiB`, `EPISODE_PERIOD_SUMMARY` vs `CO_TEMPORAL_TRIGGER_CONTEXT`, saatlik eş zamanlı rüzgâr-kar taşınımı, fail-closed RoS/ısınma, deterministik ID (`4.320`, `0` çakışma), tam `2.169` crosswalk (`643` PRA, `26` hücre) ve 6 AV-5R QA raporu tamamlandı.
- **AV-6 (`antigravity/avalanche-av6-runout-modeling`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `runout_engine.py` (`av6.runout_modeling.v1`, 8 DOI, `535` iç / `108` AOI-sınır PRA, `643` D8 DEM güzergâhı, `616` β-noktası, 4 geometrik ulaşım açısı senaryosu `28°/24°/20°/18°`, `unary_union` çift sayım koruması, `DYNAMIC_SOLVER_NOT_RUN`, `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`), `av_0007_runout_modeling` (`80` tablo, `0 BYTEA`, `afet360_app` SELECT-only), **`107`** salt okunur GET API (`+14`) ve 11 AV-6 raporu/sözleşmesi teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-7` (`PLANNED_NOT_STARTED` — Maruziyet ve Belgelenmiş Etkiler; kullanıcı açık onayı olmadan başlatılmaz).


## AVALANCHE-6R ve AVALANCHE-7 Güncellemesi (27 Aralık 2026)

- **AV-6R (PR #50, HEAD `a9aaace56b6bc79ba96e14b169fdf32da39e1879`, Exact-Head CI `52119863736` SUCCESS):** 4 mesafe ayrımı, Bakkehøi et al. (1983) `0,96β - 1,4°` (`632` β-noktası), sıkı aşağı yönlü D8 (`0` kenar sansürlü güzergâh), tarafsız 4 senaryo (`0,0°` tolerans, `0/1/2 px` duyarlılık), Hakkâri çoklu tohum QA, 81 gerçek il kesişimi (`9` il), `40` tam V2 artifact (`78,39 MiB`, determinizm `PASS`), AV-5R crosswalk uzlaştırması ve 7 AV-6R QA raporu tamamlandı.
- **AV-7 (`antigravity/avalanche-av7-exposure-impact`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `exposure_engine.py` (`EXPOSURE_RESEARCH_OVERLAY_ONLY`), 6 pilot OSM Overpass + WorldPop 2020 100 m (`27,10 MiB <= 150 MiB`, `0 B` DEM, determinizm `PASS`), 4 senaryo ayrı maruziyet, 3 ayrı ulusal kapsam (`%14,48` / `%0,0886` / `%0,1718`), `av_0008_exposure_research` (`92` tablo, `0 BYTEA`, SELECT-only), **`122`** salt okunur GET API (`+15`) ve 15 AV-7 raporu/AV-8 planı teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-8` (`PLANNED_NOT_STARTED` — `docs/reports/AVALANCHE_8_MODEL_VERIFICATION_PLAN.md`; kullanıcı açık onayı olmadan başlatılmaz).


## AVALANCHE-7R ve AVALANCHE-8 Güncellemesi (27 Aralık 2026)

- **AV-7R (PR #51, HEAD `041cf57c1f356c7f3545aafe969bd05fa4ce4f8d`, Exact-Head CI `52125958201` SUCCESS):** Ulusal birleşim WorldPop & 28°–24° kök neden (`%96,83` Palandöken 4 hücre), 4 raster destek statüsü, 5 OSM tamlık statüsü, 10-eksenli ID (`4.280`, `0` çakışma), `17` multipolygon iç halkası, 81 il × 4 senaryo × 2 grup, 5 tarihsel belirsizlik statüsü, V2 tam artifact (`54c6ce1b...`, `0 B` transfer) ve 7 QA raporu tamamlandı.
- **AV-8 (`antigravity/avalanche-av8-model-verification`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** `verification_engine.py` (`av8.model_verification.v1`), `av_0009_model_verification` (`104` tablo, `0 BYTEA`, SELECT-only), **`138`** salt okunur GET API (`+16`), `0 B` dış transfer, determinizm `PASS` (`61f33f36...`) ve 17 AV-8 raporu/sözleşmesi/AV-9 planı teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-9` (`PLANNED_NOT_STARTED` — `docs/reports/AVALANCHE_9_FINAL_BACKEND_REVIEW_PLAN.md`; kullanıcı açık onayı olmadan başlatılmaz).


## AVALANCHE-8R ve AVALANCHE-9 Nihai Backend Denetimi Güncellemesi (27 Aralık 2026)

- **AV-8R (PR #52, HEAD `69512f507656a2a5fd9bf4de5ccb738fa5c4043d`, Exact-Head Full CI `52130568224` SUCCESS):** `av8r.model_verification.v2` sertleştirmesi (R01–R16), gerçek artifact'lardan dinamik türetilen AV-8R V2 özeti + dış manifest (`eef8a0df...` / `ac9289d9...`), `0 B` transfer ve 7 AV-8R QA raporu tamamlandı.
- **AV-9 (`antigravity/avalanche-av9-final-backend-review`, `REVIEW_REQUIRED_WITH_LIMITATIONS`):** Nihai modül envanteri (`AV-0`–`AV-8R`), `8/8` aktif artifact SHA-256 doğrulaması, `av_0001`→`av_0009` (`104` tablo) izole PostGIS upgrade/downgrade/re-upgrade & idempotent gerçek import, `138/138` OpenAPI GET paritesi, 11 AV-9 final raporu ve 8 Codex `AV-FE-01` frontend devir belgesi (`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`) teslim edildi.
- **Sonraki Onay Bekleyen Faz:** `AV-FE-01` (Codex Frontend Geliştirmesi — kullanıcı açık onayı olmadan başlatılmaz).
