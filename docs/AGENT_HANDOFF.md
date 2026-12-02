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

## PHASE_4A_HANDOFF

- **Tarih ve ajan:** 26 Kasım 2026 · Google Antigravity (aktif geliştirme ajanı Antigravity olarak devam ediyor) · Review dalı `antigravity/phase-4a-wildfire-historical-data`.
- **Durum:** Phase 3 `ACCEPTED / CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A **`REVIEW_REQUIRED`** (bilimsel eğitim kapıları `BLOCKED`) · Phase 4B `NOT_STARTED`.
- **Tamamlanan yazılım ve bilimsel protokol kapsamı:**
  - Yeni modüller: `apps/api/afet360_api/wildfire/{catalog,manifests,grid,thermal_archive,meteorology_archive,coverage_feasibility,land_cover,readiness}.py`, `scripts/wildfire_phase4a.py`, `tests/wildfire/test_phase4a_wildfire.py` (10/10 deterministik çevrimdışı test PASS, Ruff + Mypy + Gitleaks + uv-audit PASS).
  - Kilitli protokol ve dokümantasyon: `docs/research/WILDFIRE_RESEARCH_PROTOCOL.md`, `docs/WILDFIRE_{HISTORICAL_DATA_SOURCES,THERMAL_ARCHIVE,OBSERVATION_COVERAGE,METEOROLOGY_ARCHIVE,LAND_COVER,DATA_READINESS,LEAKAGE_PREVENTION}.md`, `docs/reports/PHASE_4A_{REPORT,ACCEPTANCE_MATRIX}.md`.
- **Gerçek yerel Muğla edinimleri (`.local/research/wildfire/`, toplam `187,72 MiB`, Git ve Graphify dışı):**
  - **VIIRS Standard Archive (2018–2025):** 1.360/1.360 pencere (`0` hata), `14.691` bbox / `10.412` AOI içi tespit (`651` gün, `135/229` primary, `319/813` sensitivity, `0` mükerrer, `0` reddedilen).
  - **Open-Meteo ERA5 Reanalysis (0,25° native):** `47` benzersiz native piksel, `1.586.688` saatlik satır (`17.453.568` değer, %100 tamlık — 2018–2020 tam + 2021 4/5 batch; kalan 2022–2025 Open-Meteo saatlik kotasında `era5_checkpoint.json` üzerinden devam edilebilir).
  - **ESA WorldCover 2021 `v200` (`N36E027`, CC BY 4.0):** 93,39 MiB COG, `Resampling.nearest` (`EPSG:32635`), 229+813=1.042 hücre özeti + ayrı kara/deniz maskesi adayı.
  - **NASA CMR Coverage & NDVI + EFFIS:** 21 CMR granül eşleşmesi (`pixel_download_gate = BLOCKED_USER_ACTION`, NASA Earthdata Login gerekli); EFFIS `156` Muğla yanmış alan poligonu (CC BY 4.0).
- **Korunan sınırlar:** Migration head `0010_terrain_raster_foundation` (yeni migration gerekmedi), frontend freeze `44/44` dosya `0` değişiklik, `ObservationCoverage = UNKNOWN`, `as_of_eligible = false`, `0` negatif eğitim etiketi, `0` model eğitimi, FWI hesaplanmadı, otomatik dış veri toplama `DISABLED`. [Phase 4A raporu](reports/PHASE_4A_REPORT.md)

## PHASE_4A_R_HANDOFF

- **Tarih ve ajan:** 26 Kasım 2026 · Google Antigravity · Mevcut Review dalı `antigravity/phase-4a-wildfire-historical-data` · Draft PR #6.
- **Durum:** Phase 0–3 `ACCEPTED / CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A / 4A-R **`REVIEW_REQUIRED`** · Phase 4B `NOT_STARTED`.
- **Tamamlanan kimlik doğrulamalı edinimler (`439,22 MiB` yerel depolama, `20` değişmez SHA-256 manifesti, Git ve Graphify dışı):**
  - **Copernicus CDS (`cdsapi==0.7.7`, `h5py==3.16.0`):** `reanalysis-era5-single-levels` (`122.039 B`, 0,25°) ve `reanalysis-era5-land` (`218.012 B`, 0,1°) gerçek pilotları tamamlandı. Open-Meteo ERA5 ile 2020-07-15 karşılaştırmasında `1,9264 °C` DEM lapse-rate farkı ve ERA5-Land 00:00 UTC günlük kümülatif birikim farkı ampirik olarak kanıtlandı; iki seri ayrı `SourceDataset`/`SourceRevision` olarak korunur.
  - **Open-Meteo ERA5 checkpoint devamı:** 2018–2021 (4 tam yıl) `%100` tamamlandı + 2022 `2/5` batch (`1.823.208` saatlik satır / `20.055.288` değer, `0` eksik); Historical Forecast (2021–2025, `168/168`) & Previous Runs (2024–2025, 24/48/72s, `168/168`) pilotları tamamlandı.
  - **NASA Earthdata (`EARTHDATA_TOKEN`, host-kısıtlı yönlendirme):** `VJ114IMG` (`921.236 B`), `VJ103IMG` (`185,96 MB`), `VNP14IMG` (`447.606 B`) ve `VNP13A1` (`62,71 MB` NDVI/EVI) gerçek granülleri indirildi ve doğrulandı. 22 Haziran 2022 01:00 UTC NOAA-20 geçişinde Muğla'nın `229/229` primary ve `813/813` sensitivity hücresi piksel düzeyinde çözümlendi (`94.332` piksel: `46.306` açık kara, `50` aktif yangın, `0` bulut, `24.446` su, `23.530` bow-tie).
  - **Tarihsel NWP & `as-of`:** NOAA GFS 0,25° & GEFS 0,25° (AWS Open Data) 22 Haziran 2022 00Z `f024/f048/f072` indekslerinde aynı gün S3 yayın zaman damgası (`03:47–03:59 GMT`) doğrulandı; çok yıllı altküme henüz indirilmediğinden `STRICT_AS_OF_READY = BLOCKED` korunur.
- **10 hazır olma bayrağı:** `HISTORICAL_THERMAL_ARCHIVE_READY=READY`, `TERRAIN_FEATURES_READY=READY`, `LAND_COVER_READY=READY_STATIC_2021`, `COVERAGE_PILOT_READY=READY`, `HISTORICAL_METEOROLOGY_READY=PARTIAL_MULTIYEAR_AND_CDS_PILOT_VERIFIED`, `VEGETATION_DATA_READY=PILOT_READY_MULTIYEAR_NOT_ACQUIRED`, `MULTI_YEAR_COVERAGE_READY=NOT_ACQUIRED_STREAMING_PLAN_READY`, `HISTORICAL_FORECAST_READY=PILOT_VERIFIED_MULTIYEAR_NOT_ACQUIRED`, `STRICT_AS_OF_READY=BLOCKED`, `TRAINING_READINESS=NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION`. [Phase 4A-R raporu](reports/PHASE_4A_R_REPORT.md)

## PHASE_4A_R2_HANDOFF

- **Tarih ve ajan:** 26 Kasım 2026 · Google Antigravity (aktif geliştirme ajanı Antigravity) · Mevcut Review dalı `antigravity/phase-4a-wildfire-historical-data` · Draft PR #6.
- **Durum:** Phase 0–3 `ACCEPTED / CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A / 4A-R / 4A-R2 **`REVIEW_REQUIRED`** · Phase 4B `NOT_STARTED`.
- **Tamamlanan Phase 4A-R2 geliştirmeleri (`473,08 MiB` toplam yerel depolama, `28` değişmez SHA-256 manifesti, `0 B` geçici kalıntı, Git ve Graphify dışı):**
  - **Yeni üretim modülleri:** `apps/api/afet360_api/wildfire/{coverage_streaming,gfs_pilot,vegetation_aoi}.py` (`scripts/wildfire_phase4a.py` yeni alt komutlar: `cmr-inventory`, `streaming-pilot`, `gfs-pilot`, `ndvi-aoi`).
  - **Open-Meteo ERA5 devamı:** 2022 yılı `%100` (5/5 batch) tamamlandı; toplam **5 tam yıl (2018–2022)** = `2.059.728` saatlik nokta-satır / `22.657.008` değer (`0` eksik). 2023–2025 `PENDING_QUOTA_WINDOW`. CDS ERA5-Land pilot NetCDF doğrudan doğrulandı (`10.080` grid-time / `90.720` skaler, `57.240` geçerli kara, `ssrd` sıfırlama `01:00 UTC`).
  - **VIIRS Çok Yıllı Envanter, Harmony ve Streaming Pilotu:** 2018–2025 CMR envanteri = `23.602` bbox / tahmini `22.110` AOI çift (`%93,68` poligon kesişimi, `%6,32` bbox false-positive). NASA Harmony 7/7 VIIRS ürününde `spatial_subsetting=false`. 3 platform × 3 koşul streaming pilotu (`529,21 MiB` transfer <= `2 GiB`, pik geçici disk `178,70 MiB`, pik traced RAM `832,74 MiB`, çıktı `39,50 KiB`, `0` kalıntı). Çok yıllı çalıştırma için A/B/C seçenekleri kullanıcı kararına sunuldu.
  - **Gerçek NOAA GFS 0,25° GRIB2 Byte-Range Pilotu:** `2022-06-22 00Z` `f024/f048/f072` (`10,34 MiB`, 5 değişken, 96-hücre Muğla decode, efektif lead `20,21 / 44,15 / 68,02` sa), 2021–2025 yıllık GFS+GEFS `HTTP 200`, `strict_as_of_eligible_count = 0`.
  - **Muğla AOI-Only VNP13A1 (NDVI/EVI):** Tam `h20v05` paftası (`5.760.000` px) ile Muğla AOI v1 (`82.703` px, `27.115` good_data, NDVI ort `0,5097`, EVI ort `0,2968`) ayrıştırıldı; 2018–2025 `384` granül (`~22,5 GiB`).
- **Doğrulama:** `pytest tests/wildfire/test_phase4a_wildfire.py` **15/15 PASS**, `ruff` `0`, `mypy` `0` (17 dosya), frontend freeze `apps/web/` `0` değişiklik, otomatik dış veri toplama `DISABLED`. [Phase 4A-R2 raporu](reports/PHASE_4A_R2_REPORT.md)

## PHASE_4A_R3_HANDOFF

- **Tarih ve ajan:** 26 Kasım 2026 · Google Antigravity (aktif geliştirme ajanı Antigravity) · Mevcut Review dalı `antigravity/phase-4a-wildfire-historical-data` · Draft PR #6.
- **Durum:** Phase 0–3 `ACCEPTED / CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A / 4A-R / 4A-R2 / 4A-R3 **`REVIEW_REQUIRED`** · Phase 4B `NOT_STARTED`.
- **Tamamlanan Phase 4A-R3 kontrollü edinimleri (`493,05 MiB` toplam yerel depolama, `34` değişmez SHA-256 manifesti, `0 B` geçici kalıntı, `~3,63 GiB` toplam ek ağ transferi, Git ve Graphify dışı):**
  - **CDS ERA5-Land aylık üretim iş akışı (`cds_client.py`):** CDS v2 maliyet limitine uyumlu 5 değişken grubuyla (`<= 2` değişken/istek) artık yıl `2020-02` (`696` sa, `4,66 MiB`, `375.840` satır / `3.382.560` skaler, `ssrd` 29/29 ve `tp` 28/29 `00:00→01:00 UTC` sıfırlama doğrulamalı) tamamlandı; `2021-07` `1/5` grupta checkpoint'li. 96 ay tahmini `0,437 GiB`.
  - **Open-Meteo ERA5 checkpoint devamı:** 2023 `3/5` batch tamamlandı (`2.322.528` saatlik satır / `25.547.808` skaler, `%100` tamlık); kalan batch'ler kota sınırında korundu.
  - **NOAA GFS 0.25° deterministik üretim (`gfs_pilot.py`):** 2021–2025 `1.826/1.826` gün S3 arşiv erişimi doğrulandı; Temmuz 2021 `6` gün (`f012/f030/f054/f078`, `82,45 MiB → 39 KiB`) tamamlandı; `strict_as_of_eligible = 0`. 2021–2025 Mayıs–Ekim `12,35 GiB <= 20 GiB` (tüm 1.826 gün `24,50 GiB > 20 GiB`).
  - **NASA VNP13A1 NDVI/EVI streaming & QA denetimi (`vegetation_aoi.py`):** HDF5 `Legend` doğrulamasıyla önceki Mayıs `9.460` `snow_ice` sayımının MODIS/VIIRS rank-key farkından kaynaklandığı kanıtlandı (`rank 2 = Acceptable`, `rank 8 = Snow/Ice = 0`, `rank 9 = Cloud = 0`, çift fill `-15000/-13000`); `h20v05` tek pafta `240` granül (`13,812 GiB <= 15 GiB`), `20/240` granül streaming tamamlandı (`1,141 GiB → 91 KiB`).
  - **VIIRS kesin 1-to-1 sezonluk envanter & ardışık coverage bloğu (`coverage_streaming.py`):** 2021–2025 Mayıs–Ekim kesin `7.613` AOI çifti (`1,268 TiB`, `4` eksik geo, `6` eksik fire, `117` mükerrer fire) + Şubat kontrol `580` çift (`99,07 GiB`). `block_2021_fire_season_jul15_18` içinde `14` ardışık çift (`2,396 GiB → 109,94 KiB`, `4,85 MiB/s`, `7,5 s/çift`) ile 24/48/72s pencere sürekliliği (`194/193/191` nitelikli, `33` düşük pikselli kıyı hücresi reddi, `0` negatif etiket) doğrulandı.
- **Doğrulama:** `pytest tests/wildfire/test_phase4a_wildfire.py` **20/20 PASS**, `ruff` `0`, `mypy` `0` (16 dosya), frontend freeze `apps/web/` `0` değişiklik, otomatik dış veri toplama `DISABLED`. [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md) · [Çok yıllı edinim planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md)

## PHASE_4A_PACKAGE_RUNNER_HANDOFF

- **Tarih ve ajan:** 26 Kasım 2026 · Google Antigravity · Review dalı `antigravity/phase-4a-wildfire-historical-data` · Draft PR #6.
- **Durum:** Phase 4A **`REVIEW_REQUIRED`** (tüm 31 paket tamamlanmadan `CLOSED` yapılmaz) · Phase 4B **`NOT_STARTED`**.
- **31 Paketlik Kontrollü Edinim Sistemi (`package_runner.py`, `scripts/wildfire_packages.py`, `scripts/afet360_acquire.ps1`):**
  - `pkg-01` (Meteoroloji ~0,50 GiB), `pkg-02` (GFS G1 990 gün ~13,29 GiB / cap 20 GiB), `pkg-03` (VNP13A1 240 granül ~13,81 GiB / cap 15 GiB), `pkg-04..pkg-29` (26 paket VIIRS Mayıs–Ekim 7.613 çift, <=50 GiB/paket), `pkg-30..pkg-31` (2 paket VIIRS Şubat 15–28 kontrol 580 çift, <=50 GiB/paket). Proje toplam üst sınırı `1.540 GiB`, VIIRS toplam üst sınırı `1.500 GiB`. Bir paket bitince otomatik durur; sonraki paket kullanıcı komutuyla başlar.
  - Bilimsel kapı düzeltmeleri: `2020-02` `tp` `28/29` resetinin eksik gün değil artık gün `2020-02-29 01:00 UTC` yağışının (`0,72264 mm`) önceki gün 24s toplamından (`0,68401 mm`) büyük olmasından kaynaklandığı kanıtlandı; `evaluate_outcome_window_continuity` kısmi bloklarda `window_temporal_completeness = INCOMPLETE_PARTIAL_BLOCK` ve `negative_label_generation_blocked = true` alanlarını ekledi.
  - **Yalnızca Paket 01 (`pkg-01`) çalıştırıldı:** Open-Meteo ERA5 **2023 %100 tamamlandı (6 tam yıl: 2018–2023)** + **2024 `1/5` batch** (`2.559.288` saatlik satır / `28.152.168` skaler, `%100` tamlık; kalan 9 batch kota sınırında checkpoint'li); CDS ERA5-Land `2021-07` `2/5` değişken grubuna (`g2_wind` tamam) ilerleyip güvenle checkpoint'lendi (`status = BLOCKED_QUOTA`, `auto_started_next_package = false`). Paket 02 başlatılmadı.
- **Doğrulama:** `pytest tests/wildfire/test_phase4a_wildfire.py` **21/21 PASS**, `ruff` `0`, `mypy` `0` (18 dosya), `apps/web/` `0` değişiklik, otomatik dış veri toplama `DISABLED`. [Çok yıllı edinim planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md)


## WF_4A_CLOUD_PREP_HANDOFF

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole CloudAcquisition worktree · Branch `antigravity/wf-4a-cloud-acquisition` (baz: `806e8286e38c9b893eff4cf7ecbcef39458d754d`).
- **Durum:** `WF-4A-CLOUD-PREP = REVIEW_REQUIRED` · Cloud real pilot = `NOT_STARTED` · `WF-4B/4C/4D-PREP = ACCEPTED/CLOSED (ML_PREPARATION_FREEZE, PR #8 CI 46173217646 19/19 PASS)` · `Earthquake EQ-0..EQ-7R = ACCEPTED/CLOSED`, `EQ-8 = DEFERRED_UNTIL_USER_CODEX_APPROVAL` · `Phase 4A = IN_PROGRESS / REVIEW_REQUIRED` · `Phase 4B = NOT_STARTED`.
- **Teslimatlar:** Taşınabilir bulut edinim motoru (`apps/api/afet360_api/wildfire/cloud_{contracts,security,runner}.py`), 10 komutlu CLI (`scripts/wildfire_cloud_acquire.py`), çıktısız/korumalı Colab & Kaggle notebook'ları (`notebooks/AFET360_Wildfire_Cloud_Acquisition_{Colab,Kaggle}.ipynb`), `8/8` çevrimdışı test (`tests/wildfire/test_wf_4a_cloud_prep.py`, `scripts/quality.py` kayıtlı), 12 Türkçe teknik belge ve adım adım Colab/Kaggle rehberi ([WF_4A_CLOUD_PREP_REPORT.md](reports/WF_4A_CLOUD_PREP_REPORT.md), [WF_4A_CLOUD_PREP_ACCEPTANCE_MATRIX.md](reports/WF_4A_CLOUD_PREP_ACCEPTANCE_MATRIX.md), [WILDFIRE_CLOUD_COLAB_KAGGLE_USER_GUIDE.md](wildfire/WILDFIRE_CLOUD_COLAB_KAGGLE_USER_GUIDE.md)) ve izole `graphify-out/` odak alt-grafı.
- **Korunan sınırlar:** Gerçek bilimsel toplu indirme `0 B`, yerel durmuş indirme yeniden başlatılmadı, gerçek model eğitimi `0`, gerçek negatif etiket `0`, gerçek araştırma tahmini `0`, otomatik dış veri toplama `DISABLED`, `apps/web/` `0` değişiklik, PR `#6/#7/#8` dokunulmadı.

## WF_4A_CLOUD_PILOT_ENABLEMENT_HANDOFF

- **Tarih ve ajan:** 1 Aralık 2026 · Google Antigravity · Review dalı `antigravity/wf-4a-cloud-acquisition` · Staged Draft PR #9.
- **Durum:**
  - `WF-4A-CLOUD-PREP`: **`ACCEPTED / CLOSED`** (Review CI `46174811239`, `19/19 PASS`, `206/206 pytest`, strict `mypy PASS`, `gitleaks 0`).
  - `WF-4A-CLOUD-PILOT-ENABLEMENT`: **`REVIEW_REQUIRED`**.
  - `Cloud Real Pilot`: **`READY_FOR_USER_EXECUTION`** (`Cloud Real Pilot Executed: false`, canlı Google Colab çalıştırması `NOT_RUN`).
  - `Phase 4A`: **`IN_PROGRESS / REVIEW_REQUIRED`** · `Phase 4B`: **`NOT_STARTED`** · `WF-4B/4C/4D-PREP`: **`ACCEPTED / CLOSED`** (`ML_PREPARATION_FREEZE`) · `Earthquake EQ-0..EQ-7R`: **`ACCEPTED / CLOSED`** · `EQ-8`: **`DEFERRED_UNTIL_USER_CODEX_APPROVAL`**.
- **Tamamlanan kapsam:**
  - Yeni bilimsel pilot motoru: `apps/api/afet360_api/wildfire/cloud_real_pilot.py` (8/8 readiness gate, exact transfer accounting dahil retry/partial/fail, Muğla 229/813 EPSG:32635 HDF5 işleme, atomik resume-safe checkpoint, doğrulanmış çıktı sonrası ham HDF5 temizliği, `OBSERVED` ZIP bundle export ve yalnızca izole karantinaya import).
  - Gerçek `pkg-04` pilot planı: `scripts/pilot_plans/pkg-04-pilot-s001.json` (`2021-05-01`, 5 gerçek VIIRS çifti, `867,87 MiB < 1 GiB`, yerel Temmuz 2021 pilotuyla 0 çakışma).
  - CLI ve kaynak paket üretici: `scripts/wildfire_cloud_acquire.py` (`APPROVED_REAL_PILOT` desteği + karantina import), `scripts/build_cloud_pilot_source_bundle.py` (yerel gitignored `AFET360_Cloud_Pilot_Source_Bundle.zip` + `.sha256`).
  - 16 hücreli sıfır-kodlama Google Colab notebook: `notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb` (`Run All` güvenli, `ENABLE_REAL_CLOUD_PILOT = False`, `ENABLE_REAL_CLOUD_ACQUISITION = False`, `0` çıktı, `0` sır).
  - Testler ve dokümantasyon: `tests/wildfire/test_wf_4a_cloud_real_pilot.py` (17 senaryo / 16 test fonksiyonu, `scripts/quality.py` kayıtlı), `docs/wildfire/WILDFIRE_CLOUD_COLAB_KAGGLE_USER_GUIDE.md`, `docs/reports/WF_4A_CLOUD_PILOT_ENABLEMENT_REPORT.md`, `docs/reports/WF_4A_CLOUD_PREP_ACCEPTANCE_MATRIX.md`.
- **Korunan sınırlar:** `0` frontend (`apps/web/`) değişikliği, `.local/research/wildfire/` arşivine `0` yazım, yerel otomatik toplu indirme `DISABLED`, `0` gerçek eğitim/negatif etiket/tahmin.

## WF_4A_CLOUD_EARTHDATA_AUTH_FIX_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9 (Codex `AFET360-Earthquake` worktree ile eş zamanlı tam izolasyon).
- **Kök neden (gerçek HTTP teşhisiyle doğrulandı):**
  - `data.lpdaac.earthdatacloud.nasa.gov` ve `data.laadsdaac.earthdatacloud.nasa.gov` Thin Egress App (TEA) uç noktaları geçersiz/iptal edilmiş EDL JWT token'a tam `25 B` `HTTP 401 {"error":"invalid_token"}` döndürmektedir (Colab'daki `50 B` = 2 koşu × `25 B`).
  - Colab notebook'ta Hücre 4 `resolved_secrets` belleğini yenilemeden kullandığı için kullanıcı Colab Secrets'ı güncelledikten sonra Hücre 4'ü tekrar çalıştırdığında eski/reddedilmiş token'ı tekrar göndermiş; canlı auth preflight olmadığı için pilot doğrudan indirmeye başlamış ve `FAILED_AUTH` hatasını yanlışlıkla `STOPPED_BUDGET` altında raporlamıştır.
  - Yerel `.env` token'ı (26 Kasım 2026 üretimli, `exp=2027-01-25`) artık hem LP DAAC hem LAADS DAAC tarafından `HTTP 401 {"error":"invalid_token"}` ile reddedilmektedir (iptal/yenileme kaynaklı); pilot planındaki `10/10` URL canlıdır (`HTTP 303` → CloudFront).
- **Yapılan güvenli düzeltmeler:**
  - `cloud_security.py`: `normalize_earthdata_token` (tırnak, boşluk, yanlışlıkla yapıştırılan `Bearer ` öneki temizliği), PII/sır içermeyen `inspect_earthdata_token_metadata` ve JWT/Authorization `redact_secrets` genişletmesi.
  - `cloud_real_pilot.py`: `verify_earthdata_authentication` (streaming `GET Range: bytes=0-63`, `<= 1 MiB` teşhis sınırı, LP DAAC + LAADS DAAC host doğrulaması, `urljoin` redirect çözümü, host-kısıtlı `Authorization`, `64 KiB` hata gövdesi üst sınırı), `earthdata_authentication_verified` readiness kapısı, dürüst durum sınıflandırması (`FAILED_AUTH`, `FAILED_FORBIDDEN`, `FAILED_NETWORK`, `FAILED_SOURCE`, `STOPPED_BUDGET`, `STOPPED_TIME_LIMIT`, `COMPLETED`), mevcut `50 B` checkpoint/bütçe koruması ve ayrı `diagnostic_transfer_bytes` muhasebesi.
  - `scripts/wildfire_cloud_acquire.py`: açık `auth-preflight` CLI komutu.
  - `notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb`: 5 hücreli Drive-first akış korundu; Hücre 2 `0 B` offline kalır; Hücre 4 Colab Secrets'tan taze `EARTHDATA_TOKEN` okur, önce canlı auth preflight çalıştırır ve doğrulama başarısızsa gerçek pilotu başlatmadan fail-closed durur.
- **Doğrulama:** `35/35` hedefli pytest PASS, Ruff `0`, Mypy `0`, izole Linux Python 3.13 ZIP + notebook smoke testi doğrulandı, `graphify-out/scope-manifest.json` yalnızca CloudAcquisition worktree içinde güncellendi. Gerçek toplu edinim kapalıdır; `apps/web/`, diğer worktree'ler ve PR #6/#7/#8 değiştirilmemiştir.

## WF_4A_CLOUD_PILOT_CLOSURE_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9.
- **Durumlar:** `WF-4A-CLOUD-PREP = ACCEPTED/CLOSED` · `NASA Earthdata Authentication = VERIFIED_REAL_COLAB` · `Cloud Real Pilot = COMPLETED — 5/5` · `Pilot Local Quarantine Validation = PASS (8/8)` · `WF-4A-CLOUD-PILOT = ACCEPTED/CLOSED — REAL_COLAB_VALIDATED`.
- **Gerçek pilot kanıtı:** `AFET360_Real_Pilot_pkg-04-pilot-s001.zip` (`255.822 B`, SHA-256 `3fe7df2547d7fcb613c180a8105398f13bd8c2ef7990912af246727fec97ba72`) izole `.local/cloud_prep/real_pilot_quarantine` dizininde `8/8` kontrolle doğrulandı (`real_archive_modified=false`). `5/5` `OBSERVED` çift (`867,867 MiB`, `128 B` diagnostic, `50 B` önceki auth hatası korundu, `0` retry, `65,33 sn`, `~20,58 MiB/s`, pik RAM `1.011,36 MiB`, `0` ham kalıntı). Rapor: [WF_4A_CLOUD_PILOT_CLOSURE_REPORT.md](reports/WF_4A_CLOUD_PILOT_CLOSURE_REPORT.md).

## WF_4A_CLOUD_PRODUCTION_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9.
- **Durumlar:** `WF-4A-CLOUD-PREP = ACCEPTED/CLOSED` · `WF-4A-CLOUD-PILOT = ACCEPTED/CLOSED (REAL_COLAB_VALIDATED)` · `WF-4A-CLOUD-PRODUCTION = REVIEW_REQUIRED` · `Extended real validation (5 GiB) = NOT_STARTED` · `Bulk production acquisition = NOT_STARTED` · `Phase 4A = IN_PROGRESS/REVIEW_REQUIRED` · `Phase 4B = NOT_STARTED`.
- **Teslimatlar:** `apps/api/afet360_api/wildfire/cloud_production.py` (`APPROVED_REAL_PRODUCTION`, `ProductionDriveStore` tek aktif writer lease + write-ahead journal + kurtarma + `progress_summary.json`, `reconcile_pilot_outputs`, `compute_remaining_inventory`, `run_production_acquisition_session`, `export_production_bundle`), `notebooks/AFET360_Wildfire_Production_Acquisition_Colab.ipynb` (5 hücreli Drive-first `@param` kontrol panelli üretim notebook), `scripts/pilot_plans/pkg-04-validation-5gib.json`, `tests/wildfire/test_wf_4a_cloud_production.py` (`scripts/quality.py` kayıtlı), 7 Türkçe doküman ve güncellenmiş `AFET360_Cloud_Pilot_Source_Bundle.zip`.
- **Doğrulama:** `43/43` hedefli wildfire cloud pytest PASS, Ruff `0`, Mypy `0`, izole Linux Python 3.13.18 (`python:3.13-slim`) üretim notebook + ZIP uçtan uca doğrulama PASS (`LINUX_PY313_PRODUCTION_ISOLATED_PASS`), `graphify-out/scope-manifest.json` yalnızca CloudAcquisition worktree içinde güncellendi. `0` frontend değişikliği, `0` gerçek toplu edinim, `0` gerçek model eğitimi/negatif etiket/tahmin.

## WF_4A_CLOUD_PRODUCTION_READINESS_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9.
- **Durumlar:** `WF-4A-CLOUD-PREP = ACCEPTED/CLOSED` · `WF-4A-CLOUD-PILOT = ACCEPTED/CLOSED (REAL_COLAB_VALIDATED)` · `WF-4A-CLOUD-PRODUCTION = REVIEW_REQUIRED — READY_FOR_EXTENDED_VALIDATION` · `Extended real validation (5 GiB) = NOT_STARTED` · `Bulk acquisition = NOT_STARTED`.
- **Tamamlanan final readiness ve envanter materyalizasyonu:**
  - `scripts/pilot_plans/pkg-04_inventory.json` (`292` gerçek doğrulanmış VIIRS çifti, `49,835 GiB <= 50 GiB`, `2021-05-01..2021-06-15`, `5/5` pilot çiftiyle tam eşleşme, `287` yeni uygun çift, `29` yeni çift `4,961 GiB` ile 5 GiB sınırına sığar) üretildi ve Source Bundle ZIP içine dahil edildi; Hücre 2 `sync_bundled_inventories()` ile `production/inventory/` altına otomatik yerleştirir (uyuşmazlıkta asla ezmez). `pkg-05..pkg-31` için disk üzerinde yalnızca toplam envanter özeti (`7.613` sezonluk + `580` kontrol = `8.193`) bulunduğundan geniş 5 yıllık CMR taraması yapılmadı.
  - `cloud_production.py`: Benzersiz çift bazlı ilerleme (`reused_from_pilot` çiftleri çifte sayılmaz, kontrol paketleri sezonluktan düşülmez), tarihsel baseline transfer muhasebesi (`2,396 GiB` yerel + `910.024.787 B` pilot + `50 B` önceki auth hatası + `128 B` diagnostic), uzun oturum kira yenileme + ownership fencing (`15.000 sn` TTL + `renew_session_lease` + `assert_session_lease_held`), kalıcı çıktı provenance'ından türetilen `DataOrigin` ve karışık `OBSERVED`/`SYNTHETIC` reddi (`export_scope`: `PACKAGE_CUMULATIVE` / `SESSION_ONLY`), şeffaf pilot reuse tanısı (`PILOT_DIR = DRIVE_BASE / 'real_pilot'`).
  - `AFET360_Wildfire_Production_Acquisition_Colab.ipynb`: Hücre 2'de 8/8 ZIP güvenlik limiti, Hücre 4'te pilot-only fallback kaldırıldı (fail-closed) ve başlatma öncesi tam envanter/reuse özeti eklendi, Hücre 5'te `DRY_RUN` sırasında yeniden export engellendi.
- **Doğrulama:** `47/47` hedefli wildfire cloud pytest PASS (CI missing-AOI fallback dahil `12/12`), Ruff `0`, Mypy `0`, temiz Linux Python 3.13.18 izole ZIP + notebook doğrulaması PASS, `graphify-out/scope-manifest.json` güncellendi.

## WF_4A_CLOUD_EXTENDED_VALIDATION_AND_FULL_INVENTORY_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9.
- **Durumlar:** `WF-4A-CLOUD-PREP = ACCEPTED/CLOSED` · `WF-4A-CLOUD-PILOT = ACCEPTED/CLOSED` · `Extended 5 GiB validation = EXECUTED_COLAB (29 yeni + 5 reused = 34/292, local quarantine BLOCKED_MISSING_DOWNLOAD_FILE)` · `Full VIIRS Inventory Materialization = COMPLETED_28_PACKAGES (8.193 baz tam eşleşme, 4 overflow kaydı)` · `WF-4A-CLOUD-PRODUCTION = REVIEW_REQUIRED` · `10 GiB real resume = NOT_STARTED` · `25 GiB bulk = NOT_STARTED`.
- **Kritik bütçe sertleştirmesi:** 5 GiB oturumunda 30. çiftte oluşan `193.689 B` aşımın (`5.368.902.809 > 5.368.709.120 B`) kök nedeni (pair-level pre-admission eksikliği + 256 KiB chunk sonrası bütçe kontrolü) giderildi. `estimate_pair_admission_bytes` (%5 güvenlik payı) ile kalan bütçeye sığmayan çift başlatılmadan `STOPPED_BUDGET_BEFORE_NEXT_PAIR` (`session_failed_pairs=0`) duruşu eklendi; `download_granule_with_accounting` içine `Content-Length` ön-kontrolü ve uygulama-düzeyi streaming hard cap (`<= remaining_budget_bytes`, `0` retry) eklendi. Geçmiş `193.689 B` aşımı korunur.
- **Tam 28 VIIRS paket envanteri (`scripts/materialize_viirs_inventories.py`):** Resmî NASA CMR metadata API üzerinden `0 B` bilimsel veri indirerek `pkg-04..pkg-31` (`28` paket, `52` istek, `0` retry, `66,72 MiB` metadata, `67,39 sn`) materyalize edildi (`7.613` sezonluk + `580` kontrol = `8.193`, delta=`0`, `0` cross-package duplicate, `4` sezonluk overflow `inventory_overflow_plan.json` içinde ayrı onaylı). Tüm `28` envanter tek `AFET360_Cloud_Pilot_Source_Bundle.zip` (`~747 KiB`) içine paketlendi.
- **10/25 GiB preset uyumu:** `SESSION_PRESET_DEFAULT_PAIRS` (`1G->6`, `5G->30`, `10G->65`, `25G->160`) ve Hücre 3 `SESSION_MAX_PAIRS = 0` otomatik hizalama eklendi. `50/50` pytest PASS, Ruff lint+format `0`, Mypy `0`, temiz Linux Python 3.13.18 28-paket doğrulaması PASS.

## WF_4A_CLOUD_EXPORT_SCALABILITY_HOTFIX_HANDOFF

- **Tarih ve ajan:** 2 Aralık 2026 · Google Antigravity · İzole `AFET360-CloudAcquisition` worktree · Branch `antigravity/wf-4a-cloud-acquisition` · Draft PR #9.
- **Gerçek 10 GiB resume doğrulaması ve paket incelemesi:**
  - `prod-20261202T160959Z-b8669fc5`: `58` yeni + `63` resumed/skipped = `121/292` `pkg-04` (`135/8.193` genel), `10.631.606.921 B` (`9,901 GiB < 10 GiB`, sıfır aşım, `STOPPED_BUDGET_BEFORE_NEXT_PAIR`, `failed_pairs=0`, `retries=2`, `temp_raw_files=0`, `pilot_reuse=5/5`).
  - `34`→`63` farkı gerçek `checkpoint_delta.json` üzerinden doğrulandı (uydurma yok): `prod-20261202T152349Z-313ff32b` paketinde `5` `PILOT_REUSED` + `58` tamamlanmış çift (`63` toplam, `64,280 MiB` açılmış, SHA-256 `d29f0b82a1758920e4da72a17d475ce796b782ec5acf03767991ff4056bdb942`) → izole karantina doğrulaması **PASS** (`71/71` dosya).
  - Monolitik `121` çiftlik `prod-20261202T160959Z-b8669fc5` ZIP'i (`4.789.803 B`, SHA-256 `a4126c1f704acf5c98c0f439d7a0be10d68591e38e5ef2576ebeea68f13141cf`): iç checksum'lar `128/128` tutarlı ve `100% OBSERVED`, ancak toplam açılmış boyut `128.969.238 B` (`122,995 MiB`, üye #104'te `105.906.450 B > 104.857.600 B`) olduğundan kanonik 100 MiB zip-bomb koruması korunarak `REJECTED_EXCEEDS_100MIB_ZIP_BOMB_GUARD` olarak işaretlendi.
- **Export ölçeklenebilirlik düzeltmesi (100 MiB güvenlik sınırı korunur):**
  - `cloud_production.py`: `export_production_bundle` için **validate-before-publish** (`tmp_zip` doğrulanmadan `output_zip` hedefine taşınmaz, hata halinde `.tmp` silinir); otomatik shard'lı `export_production_sharded_bundles` (`DEFAULT_EXPORT_SHARD_MAX_UNCOMPRESSED_BYTES = 80 MiB`, üst sınır `95 MiB < 100 MiB`, her shard bağımsız manifest/provenance/checksum/SHA-256 + sürüm kontrollü `_export_index.json` + `.sha256`); fail-closed `validate_and_import_sharded_export` (eksik/bozuk/mükerrer/karışık origin reddi, idempotent karantina); `last_session_error` ile `last_historical_error` ayrımı.
  - `AFET360_Wildfire_Production_Acquisition_Colab.ipynb`: Hücre 3'e `EXPORT_ONLY_RECOVER = False` (`0 B` NASA indirmesiyle mevcut tamamlanmış çiftlerin shard'lı kurtarma dışa aktarımı) ve `MAX_SHARD_UNCOMPRESSED_MIB = 80`; Hücre 4'te `already_completed_in_ledger` çıkarılarak doğru `eligible_new_pairs`; Hücre 5'te otomatik shard'lı export.
- **Doğrulama:** `58/58` wildfire cloud pytest PASS (121/160/292 çift ölçek testleri dahil), Ruff `0`, Mypy `0`, temiz Linux Python 3.13.18 izole konteyner doğrulaması PASS, `graphify-out/scope-manifest.json` güncellendi. `0` frontend değişikliği, `0` gerçek toplu edinim.
