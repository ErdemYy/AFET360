# AFET360 ajanlar arası devir teslim

25 Kasım 2026 · Son ajan Google Antigravity (Codex → Antigravity devri tamamlandı)

Phase 3 genel durumu IN_PROGRESS. Phase 3A CLOSED (`aa89da497a88a20247d72dd03c6274320fe35a2c`). Kullanıcı 25 Kasım 2026'da Phase 3B ve Phase 3B-R görsel teslimini açıkça onayladı; Phase 3B nihai kabulü PR #3 merge commit ve başarılı Main CI koşuluyla ACCEPTED/CLOSED olarak kapanır. Uygulama kökünde MapLibre çalışma alanı, `/system` altında sistem sağlık ekranı çalışır. Review dalı `codex/phase-3b-professional-map`. Phase 3C ve Phase 4 NOT_STARTED. [Phase 3B nihai kabulü](reports/PHASE_3B_FINAL_ACCEPTANCE.md) · [Phase 3B teslimi](reports/PHASE_3B_REPORT.md) · [Phase 3A kabulü](reports/PHASE_3A_ACCEPTANCE.md)

Phase 3B gerçek pilot kayıtlarını Next.js salt okunur araştırma rotası üzerinden gösteriyor. Otomatik veri toplama kapalı. Koyu ve açık vektör altlık ve nötr kesinti görünümü doğrulama kapsamına alındı. Tarihsel meteoroloji, manifest ve konum olarak, canlı tahminler saatlik seri olarak sunulur. [Frontend mimarisi](FRONTEND_ARCHITECTURE.md) · [Görsel QA](reports/PHASE_3B_VISUAL_QA.md)

Phase 3B-R, PR #3 üzerinde tablet navigasyon çakışmasını düzeltti. Gerçek VIIRS kayıt seçicisi, UTC meteoroloji grafiği, örnekleme analizi, filtrelenebilir sağlayıcı sicili ve kaynak bazlı zaman görünümü eklendi. Open-Meteo readiness, kayıtlı adaptör sürümünü yansıtır. Görsel kabul durumu REVIEW_REQUIRED. [Revizyon kanıtı](reports/PHASE_3B_R_REPORT.md)

Muğla araştırma AOI v1 ve EPSG:32635 üzerinde 229 primary/813 sensitivity hücre üretildi. Kontrollü komut ve salt okunur API kaynak revizyonu, provenance, ODbL ve UNKNOWN coverage bilgisini korur. 138 tarihsel FIRMS tespiti, 3 tahmin çalıştırması, 2 weather arşiv edinimi ve 1 tarihsel USGS episantrı iki çözünürlükte ilişkilendirildi. Migration `0009_geospatial_foundation`. Üretim yerel kabul edilmiş GeoJSON ile çevrimdışıdır. [Phase 3A raporu](reports/PHASE_3A_REPORT.md) · [Harita handoff](PHASE_3_READINESS.md)

AFAD TLS HTTP 200 metadata probu. Kalıcı saklama ve yeniden dağıtım yetkisi açık, gerçek AFAD kaydı yok. USGS izinli pilot bir olay/bir revizyon. NOAA-20 Standard 138 tarihsel termal gözlem. Open-Meteo tarihsel tahmin ve ERA5 ayrı ayrı 48 değer. Üç manifest, 10 SourceRevision ve 10 ProvenanceRecord. Önceki 1.314 canlı meteorolojik değer ve üç boş FIRMS makbuzu korundu. Kapsama UNKNOWN, as-of false ve negatif etiket sıfır.

Migration `0008_historical_acquisition`, aynı DB volume ve sıfır drift. API/web/worker/scheduler çalışır, otomatik toplama kapalı. 172 benzersiz backend testi, 5 Vitest, 1 Playwright, production build ve iki izole geri yükleme kapsamı geçti. Yerel Full 18 PASS, 1 araç edinimi BLOCKED. Pinned actionlint ayrı PASS. Grafik yerel artımlı yenilendi. [Phase 2F](reports/PHASE_2F_REPORT.md) · [Kabul matrisi](reports/PHASE_2_FINAL_ACCEPTANCE.md)

Kullanıcı OSM TR-48 relation 223136 sürüm 78 ve ODbL 1.0 akademik pilot referansını onayladı. GeoJSON hash'i sabitlendi. Tile lisansı Phase 3B ön koşuludur. [Muğla kabulü](MUGLA_PILOT_BOUNDARY.md) 30 Kasım Open-Meteo grid değişikliği, swath/bulut maskesi, varsayılan kapalı collection ve Phase 4 bilimsel hazırlık ayırımları korunur. [Araştırma kapıları](SCIENTIFIC_DATA_READINESS.md)

Kalıcı rol paylaşımı AGENTS.md'dedir. Antigravity backend, veri ve altyapıdan sorumludur. Codex frontend, görselleştirme, mimari değerlendirme ve bağımsız kod denetiminden sorumludur. Ortak Graphify becerisi ve gizli/graf dışı dosya politikası korunur.

## CODEX_TO_ANTIGRAVITY_PHASE_3B_HANDOFF

- **Devir nedeni ve tarih:** 25 Kasım 2026 tarihinde Codex kullanım limiti nedeniyle aktif proje geliştirme sorumluluğu geçici olarak Google Antigravity'ye devredildi. Kullanıcı Codex limitinin yenilendiğini bildirdiğinde devir teslim yeniden yapılacaktır.
- **Geçici geliştirme politikası ve görev paylaşımı:**
  - **Antigravity:** Backend (FastAPI), Python, veri edinimi, PostgreSQL/PostGIS, DEM ve raster işlemleri, bilimsel veri işleme, test ve güvenlik, GitHub ve dokümantasyon.
  - **Codex:** Profesyonel frontend, UI/UX tasarımı, harita görselleştirme, karmaşık kullanıcı etkileşimleri ve gerektiğinde bağımsız kod denetimi.
  - Antigravity kendi başına geniş frontend redesign yapmaz ve onaylanmış Phase 3B/3B-R görsel tasarımını değiştirmez. İki ajan aynı çalışma ağacında eşzamanlı değişiklik yapmaz.
- **Bağımsız doğrulanan başlangıç durumu:**
  - `main` / `origin/main`: `aa89da497a88a20247d72dd03c6274320fe35a2c`; review branch `codex/phase-3b-professional-map` / PR #3 head: `feaa5f741d591f708487a8c9a0d27ab699f3a9d6`; son başarılı Codex Review CI: `45628687714`; GitHub depo görünürlüğü `PRIVATE`.
  - Bilimsel veri bütünlüğü doğrulandı: Muğla AOI v1 (`EPSG:32635`), 229 primary 10 km / 813 sensitivity 5 km hücre, 288 aktif mekânsal ilişki, 1.314 canlı meteoroloji değeri, 96 tarihsel meteoroloji değeri, 138 tarihsel VIIRS tespiti, 3 FIRMS `EMPTY_VALID` makbuzu, 1 USGS olay / 1 revizyon, `ObservationCoverage=UNKNOWN`, `as_of_eligible=false`, 0 negatif etiket, 0 araştırma tahmini, 19/19 sağlayıcıda otomatik toplama kapalı, migration head `0009_geospatial_foundation`.
  - Korunan yerel varlıklar: 2 referans PNG (`AFET360_Map_Dark.png.png`, `AFET360_Map_Light.png.png`), 22 ilk Phase 3B ekran görüntüsü, 21 Phase 3B-R ekran görüntüsü, ortak `graphify-out/` grafı (devir başında 191/191 hash doğrulandı), yerel `.venv` ve PostgreSQL volume.
- **Sonraki faz hazırlığı:** Phase 3C (DEM, raster ve topografik grid özetleri) için hazırlık değerlendirmesi [PHASE_3_READINESS.md](PHASE_3_READINESS.md#phase-3c-başlangıç-hazırlığı-dem-raster-ve-topografya) içinde kaydedildi. Phase 3C ve Phase 4 kod geliştirmesi kullanıcı açık başlangıç onayı olmadan başlatılmaz.

## PHASE_3C_BACKEND_HANDOFF

- **Tarih ve ajan:** 25 Kasım 2026 · Google Antigravity · Review dalı `antigravity/phase-3c-terrain-backend`.
- **Tamamlanan kapsam (Phase 3C.1–3C.4 Backend):**
  - Bağımlılıklar: `rasterio==1.5.2` (GDAL `3.12.2`), `pyproj==3.8.0` (PROJ `9.8.1`), `affine==3.0.1` (`uv.lock` kilitli).
  - Migration head: `0010_terrain_raster_foundation` (`science.raster_datasets`, `science.raster_assets`, `science.grid_terrain_summaries`; değişmez tetikleyiciler, `afet360_app` yalnız `SELECT`). Ön yedek alındı, mevcut DB kimliği korundu, sıfır şema drift.
  - Gerçek Muğla Copernicus DEM GLO-30 Public (AWS Open Data anonim HTTPS): 6 pafta (`175,1 MB`), `10.800×7.200` mosaic, `EPSG:32635` 30 m 4 doğrulanmış COG (`elevation`, `slope`, `aspect`, `hillshade`; toplam `189,6 MB`), 229 (10 km) + 813 (5 km) = 1.042 hücre topografik özeti (`max_pixel_count_delta=0`), çevrimdışı bit-birebir yeniden üretim ve `idempotent_replay=true` doğrulandı.
  - Salt okunur Terrain API: `/api/v1/terrain/{status,datasets,assets,grids/{id}/summaries,grids/{id}/cells/{cid},sample}` aktif; otomatik dış veri toplama kapalı (`DISABLED`).
  - Frontend freeze: `apps/web/` altındaki `38/38` dosya SHA-256 doğrulamasıyla değişmeden korundu.
- **Sonraki aşama:** Phase 3C Frontend — aşağıda kaydedilmiştir.

## PHASE_3C_FRONTEND_HANDOFF

- **Tarih ve ajan:** 25 Kasım 2026 · Google Antigravity (Codex kullanım limiti nedeniyle kullanıcının açık yetkisiyle yalnızca Phase 3C topografya entegrasyonu için).
- **Review dalı:** `antigravity/phase-3c-terrain-frontend` (başlangıç `main` checkpoint: `b78ad1e7ce9139c68611b7054f07d4d8ae554795`, Phase 3C Backend PR #4).
- **Durum:** **ACCEPTED / CLOSED** (PR #5 merge commit ve başarılı `main` CI koşuluyla). Kullanıcı 25 Kasım 2026 tarihinde Phase 3C Frontend teslimini ve görsel tasarımı açıkça onaylamıştır. Phase 3C genel ve Phase 3 genel: `ACCEPTED / CLOSED`. Phase 4 ve Phase 4A: `NOT_STARTED`.
- **Tamamlanan kapsam:**
  - Görselleştirme karo/profil/kontur servisi (`apps/api/afet360_api/terrain/display.py`, `routes.py`): `/api/v1/terrain/display/manifest`, `/api/v1/terrain/tiles/{dem-terrarium,elevation,slope,aspect,hillshade}/{z}/{x}/{y}.png` (disk önbellekli `.local/terrain/tiles/`), `/api/v1/terrain/profile`, `/api/v1/terrain/contours`.
  - Next.js same-origin allowlist proxy (`apps/web/app/api/research/[...path]/route.ts`) ve MapLibre 3B arazi (`raster-dem` Terrarium), 2B/3B eğim geçişi, dikey abartı (`1×..3×`), 5 topografya katmanı, sağ-alt hizalı topografya lejandı, Grid Inspector **Topografya / Terrain** sekmesi, nokta örnekleme, etkileşimli SVG arazi profili ve Copernicus DEM GLO-30 atıfı (`apps/web/app/workspace/{terrain.tsx,map-view.tsx,workspace.tsx,inspector.tsx,filters.tsx,strings.ts,workspace.css}`).
  - Mevcut Phase 3B / 3B-R tasarımı, 4 bilimsel COG SHA-256 özeti, 6 ham DEM paftası, 2 referans PNG ve 43 Phase 3B ekran görüntüsü değiştirilmeden korundu.
  - Doğrulama: `scripts.quality Full` **19/19 PASS** (198 Pytest, 12 Vitest, 3 Playwright, 0 ESLint uyarısı), canlı Muğla tarayıcı QA **20/20 ekran görüntüsü** (`.local/phase-3c-frontend/screenshots/`), `0` console/page/HTTP hatası, `140/140` karo `200 OK`, `14/14` responsive kombinasyonu `0` taşma, Review CI (`45670240890`) `PASS`.

## PHASE_3_CLOSURE_AND_ANTIGRAVITY_CONTINUATION

- **Aktif geliştirme ajanı (Plan değişikliği — 25 Kasım 2026):** Kullanıcı şimdilik Codex'e geçilmemesine karar vermiştir. **Google Antigravity** aktif geliştirme ajanı olarak kalacaktır ve Phase 4 bilimsel geliştirme alanlarını (tarihsel veri edinimi, veri kalitesi, meteorolojik veri hazırlığı, uydu gözlem kapsamı araştırması, bilimsel etiketleme, feature engineering, Fire Weather Index, referans modeller, makine öğrenmesi, kalibrasyon, belirsizlik analizi, mekânsal-zamansal doğrulama) yürütecektir.
- **Ortak ajan protokolünün korunumu:** Mevcut ortak Graphify grafı ve ajan devir teslim kuralları korunur; kullanıcı ileride talep ederse Codex bağımsız kod denetimi veya frontend geliştirmesi için yeniden devreye alınabilir.
- **Sonraki aşama:** Phase 4 ve Phase 4A **`NOT_STARTED`** (kullanıcı açık başlangıç onayı beklenir). [Phase 3 nihai kabulü](reports/PHASE_3_FINAL_ACCEPTANCE.md) · [Phase 3C nihai kabulü](reports/PHASE_3C_FINAL_ACCEPTANCE.md) · [Phase 4A hazırlığı](PHASE_4A_READINESS.md)

## LANDSLIDE_LS0_FOUNDATION_HANDOFF (2026-12-15)

- **Tarih ve ajan:** 15 Aralık 2026 · Google Antigravity · İzole dal `antigravity/landslide-ls0-foundation` (`main` `01c7b99` tabanlı, worktree `AFET360-Landslide`).
- **Durum:** **LS-0 (`REVIEW_REQUIRED_WITH_LIMITATIONS`)** · `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`.
- **Tamamlanan kapsam:**
  - Backend foundation (`apps/api/afet360_api/landslide/{__init__,taxonomy,contracts,source_registry,geography,capabilities,routes}.py`) ve minimum router kaydı (`main.py`).
  - 6 salt okunur endpoint (`/api/v1/landslide/{capabilities,sources,taxonomy,scientific-readiness,geography/overview,model-status}`).
  - 12 zorunlu doküman (`docs/landslide/*.md`, `docs/reports/LS_0_{FOUNDATION_REPORT,ACCEPTANCE_MATRIX}.md`) ve ortak dokümanlarda hedefli LS-0 güncellemeleri.
  - Sınırlı metadata probları (`191.131 B` / `186,65 KiB` toplam; `0 B` kalıcı ham arşiv). Copernicus EGMS `NO_TURKEY_COVERAGE`, MTA/MGM `PURCHASE_REQUIRED`, AFAD `LICENSE_REVIEW_REQUIRED`.
  - Alembic head `0010_terrain_raster_foundation` korundu (Flood PR #10–#12 `0011..0014` ile sıfır çakışma); `apps/web/` **0 değişiklik**.
- **Sonraki aşama:** Kullanıcı LS-0 kabulü, pilot bölge / mekânsal birim / çözünürlük onayı ve LS-1 başlangıç onayı beklenir. [LS-0 Raporu](reports/LS_0_FOUNDATION_REPORT.md) · [Frontend Handoff](landslide/LANDSLIDE_FRONTEND_HANDOFF.md)

## LANDSLIDE_LS0R_AND_LS1_HANDOFF (2026-12-15)

- **Tarih ve ajan:** 15 Aralık 2026 · Google Antigravity.
- **LS-0R (PR #14, `antigravity/landslide-ls0-foundation`):** HEAD `79631052809b5a8af96b049d58ac2bd17241472f`, CI `49593835636` **`19/19 PASS`** (kullanıcı onaylı minimum güvenlik yaması: `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `scripts/quality_security.py`; `CanonicalLandslideEvent` tarih/geometri sertleştirmesi; Zenodo `15017591` CC BY 4.0 vs `18532071`/`17662343` `LICENSE_REVIEW_REQUIRED`).
- **LS-1 (Stacked Dal `antigravity/landslide-ls1-national-geography`, worktree `AFET360-Landslide-LS1`):**
  - 81 il ulusal referans sicili (`provinces_ref.py`) — Flood raw artifact'ları SHA-256 doğrulamasıyla read-only yeniden kullanıldı (`0 B` gereksiz indirme).
  - Canlı `pyproj` WGS84 geodezik vs `EPSG:3035` / `TR-LAEA` / UTM 35N–38N alan hata analizi (`crs_analysis.py`).
  - İzole additive migration `ls_0001_landslide_foundation` (`landslide` şeması, 4 tablo, `afet360_app` yalnız `SELECT`, DB-düzeyi fail-closed lisans CHECK).
  - 8 yeni salt okunur coğrafi endpoint (`geography_routes.py`) + 6 LS-0 endpoint regresyonu; `apps/web/` **0 değişiklik**.
- **Sonraki aşama:** Kullanıcı LS-0R + LS-1 kabulü ve LS-2 kontrollü envanter edinim onayı beklenir. [LS-1 Raporu](reports/LS_1_NATIONAL_GEOGRAPHY_REPORT.md) · [LS-2 Edinim Planı](landslide/LANDSLIDE_LS2_ACQUISITION_PLAN.md)


---

## Oturum Devir Notu — Antigravity (LS-1R + LS-2, 2026-12-15)

- **Tamamlanan Checkpoint'ler:**
  - **PR #14 (`antigravity/landslide-ls0-foundation`):** `26a52ca87d14001c722602581e98ebd9c0ada492` | CI `49642804472` (`19/19 PASS`).
  - **PR #15 (`antigravity/landslide-ls1-national-geography`):** `43e5848aca3729be6b5441609c6708d1edc93202` | CI `49643963971` (`19/19 PASS`).
  - **LS-2 (`antigravity/landslide-ls2-historical-inventory`, worktree `AFET360-Landslide-LS2`):** Stacked Draft PR hazır; `ls_0003_historical_inventory`, `inventory_normalization.py`, `inventory_routes.py` (11 yeni salt okunur uç nokta), testler ve LS-2 raporları tamamlandı.
- **Gerçek Edinilen Karantina Verileri (Git/Graphify dışında `.local/landslide/quarantine/`):**
  - Zenodo `15017591` (`CC BY 4.0`, `5.677.777 B`, MD5 doğrulandı): `8` yağış epizodu, `10.206` poligon (`12` geçersiz `make_valid` onarılabilir), `10.206` eşleştirilmiş nokta, DBF'te yalnız `LS_ID` ve `Area_M2`.
  - SoilGrids 2.0 250 m Rize pilotu (`CC BY 4.0`, `24` GeoTIFF, `612.154 B`): kara maskeli `clay+sand+silt = %100,00`.
- **Açık Engeller:** NASA COOLR erişilemez (`ACCESS_UNREACHABLE_BLOCKED`), Kahramanmaraş `18532071`/`17662343` (`LICENSE_REVIEW_REQUIRED`, `license: null`), MTA (`PURCHASE_REQUIRED`), yerel Docker daemon kapalı (otomatik başlatılmadı).
- **Korunan Alanlar:** `apps/web/` (`0` değişiklik), `main`, PR #6–#13, yerel kalıcı DB, Docker volume'ları ve Wildfire Colab edinimi korunmuştur.


## LS-2R_AND_LS3_TERRAIN_CONDITIONING_HANDOFF (2026-12-16)

- **Tarih ve ajan:** 16 Aralık 2026 · Google Antigravity.
- **PR #16 (LS-2R — `antigravity/landslide-ls2-historical-inventory`):**
  - Exact HEAD: `4e8fb480c15e8162089674d13ff46fccb09dcf0b` · Exact-head CI: **`49734124826` (19/19 SUCCESS)**.
  - Düzeltmeler: 5 bağımsız boyutlu `CanonicalAccountingSummary` (`10.206 / 10.194 / 12` çift sayımsız), fail-closed geometri rol/tip + `GeometryCollection` politikası + sonlu/WGS84/alan kontrolü, ZIP erken iptal + sınırlı akış dekompresyonu + beklenen checksum yokluğunda `upstream_parity_verified=False`, additive `ls_0004_inventory_hardening` migrasyonu, tüm `/events*` ve `/inventory*` uç noktalarında birleşik lisans izolasyonu ve `soilgrids_validation.py` (`27.110` geçerli / `17.145` çözümlenmemiş sıfır-kodlu piksel ayrımı).
- **LS-3 (`antigravity/landslide-ls3-terrain-conditioning`, stacked on PR #16 HEAD `4e8fb480`):**
  - Gerçek Copernicus DEM GLO-30 Rize pilotu: `2` pafta (`N40_00_E040_00`, `N41_00_E040_00`), `42,52 MiB <= 100 MiB` bütçe, 2/2 ETag/MD5 + SHA-256 doğrulandı.
  - `EPSG:32637` `30 m` ızgarada `17` COG (`146,48 MiB <= 1 GiB`, `96,60 s`), Priority-Flood (`16.530` çukur), `4.449` havza/su-bölümü yamaç birimi (`0` geçersiz, `0` çakışma; `r.slopeunits` ortamda yok), `1.211 / 10.206` kapsamdaki footprint zenginleştirmesi (`800` `<4` px bayraklı, `8.995` dışarıda sıfır-doldurmasız), SoilGrids native `250 m` + GLO-30 deniz maskesi (`10.808` su / `6.337` çözümlenmemiş), ulusal `90 m` teorik tahmin (`~115` pafta, `~5,34 GiB`, `~60,1 dk`).
  - Migration `ls_0005_terrain_foundation` (`5` tablo, `afet360_app` yalnız `SELECT`), `9` yeni salt okunur LS-3 uç noktası (toplam `34`), `apps/web/` `0` değişiklik.
- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `negative_label_count = 0`, `forecast_active = false`, `official_warning = false`).

## LS-3R_AND_LS4_SPATIOTEMPORAL_TRIGGERS_HANDOFF (2026-12-16)

- **Tarih ve ajan:** 16 Aralık 2026 · Google Antigravity.
- **PR #17 (LS-3 + LS-3R — `antigravity/landslide-ls3-terrain-conditioning`):**
  - Exact HEAD: `3afdf24ade43565e15deddb821be70ce0b8eb70b` · Exact-head CI: **`49773110279` (19/19 SUCCESS)**.
  - LS-3R bilimsel QA: Resmi Copernicus DEM GLO-30 WBM (`112.609 B`, `2/2` hash doğrulandı) ile SoilGrids `10.855` `verified_water` ve `6.290` `verified_land_zero_coded` ayrımı (`elevation<=0` tek başına `candidate_water`), 14 metrikli yamaç birimi QA (`4.430` aday birim, `0` geçersiz, `0,0 km²` çakışma, `3.998` parçalı çoklu poligon), 5 sınıflı hidrolojik kenar durumu, dürüst chamfer mesafesi ve `O(N log N)` karmaşıklık, 7 metrikli kesirli piksel desteği (`1.209/1.211 < 4` efektif piksel), ölçülmüş Peak RSS (`783,04 MiB <= 2 GiB`) ve türetilmiş API lisans izolasyonu.
- **LS-4 (`antigravity/landslide-ls4-spatiotemporal-triggers`, stacked on PR #17 HEAD `3afdf24a`):**
  - `8` Doğu Karadeniz epizodu zaman kanıtı: `5` `EXACT_DATE` (`hopa_2015`, `persembe_2016`, `besikduzu_2016`, `kaptanpasa_2017`, `dogankent_2020`), `3` `YEAR`-only (`hopa_2012`, `kaptanpasa_2015`, `of_2020`, `24h/72h` öncül pencere bloklu).
  - Gerçek meteorolojik edinim (`.local/landslide/triggers/`, Git/Graphify dışı): Open-Meteo `models=era5` (`0,25°`, `CC BY 4.0`, `258.741 B`, `%100` saatlik doluluk, `as_of_eligible=false`, `is_station_observation=false`); toplam LS-3R+LS-4 dış transfer `630.087 B` (`0,60 MiB <= 100 MiB`). `models=era5_land` probunun `precipitation=null` döndüğü belgelendi.
  - Sıkı `< cutoff_utc` öncül pencereler (`24h/72h/7d/30d`, `event_period` ayrı, eksik saat sıfır doldurulmaz), pseudo-replication korumalı betimleyici analiz (`N=8`, `Dogankent_2020=%58,37`), Earthquake PR #7 salt okunur çapraz afet sözleşmesi (`Kahramanmaraş LICENSE_REVIEW_REQUIRED` korundu) ve 13 boyutlu fail-closed LS-5 hazırlık değerlendirmesi (`NOT_MODEL_READY`).
  - Migration `ls_0006_spatiotemporal_triggers` (`7` tablo, `afet360_app` yalnız `SELECT`), `11` yeni salt okunur LS-4 API uç noktası (toplam `45`), `apps/web/` `0` değişiklik.
- **Açık Engeller ve Korunan Sınırlar:** `NASA COOLR` (`ACCESS_UNREACHABLE_BLOCKED`), `Kahramanmaraş` (`LICENSE_REVIEW_REQUIRED`), `MTA`/`MGM` (`PURCHASE_REQUIRED`), `AFAD` (`LICENSE_REVIEW_REQUIRED`), `EGMS` (`NO_TURKEY_COVERAGE`), `GRASS r.slopeunits` yok, `confirmed_independent_event_count=NULL`, `negative_label_count=0`, `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`.
- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (kullanıcı kabulü ve LS-5 başlangıç onayı beklenir).

## 16 Aralık 2026 · Codex LS-FE-01

İzole dal `codex/landslide-ls-fe-01-research-workspace` PR #18’in `44bc0b6` ucunu baz alır. Yedi Heyelan araştırma rotası, salt okunur BFF ve TR/EN tema tercihleri hazır. Backend dosyalarında diff yok. Deprem ve Flood çalışma ağaçları temiz.

Görsel durum **`USER_VISUAL_ACCEPTED`**. Bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Erdem, 16 Aralık 2026 tarihinde yerel frontend’i görsel olarak kabul etti. İncelenen commit `07c6f768015fbd85e3f1678522f093a440659709`, [CI 49837185460](https://github.com/ErdemYy/AFET360/actions/runs/49837185460) **SUCCESS (19/19)**. [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25) açık ve taslak. Bu kayıt yalnız dokümantasyon içerir. Yedi ekran, ana harita bağlantısı, 45 GET API sözleşmesi ve üç bağlayıcı tasarım referansı korunur.

Dolu canlı PostGIS tarayıcı doğrulaması açık. Raster sunumu `METADATA_ONLY`. Üç hidrolojik faktörün ayrı API tanımı ve beş piksel desteği alanı eksik. Model durumu `MODEL_NOT_TRAINED` ve `NOT_MODEL_READY`. Bilimsel model doğrulaması ve tam WCAG AA denetimi açık. Graphify kapsam doğrulaması ve güncellemesi `NOT_RUN`. Tek-graf politikası korunur. [Testler ve kanıtlar](reports/LS_FE_01_FRONTEND_REPORT.md) · [Ortak tasarım standardı](FRONTEND_DESIGN_SYSTEM.md)
