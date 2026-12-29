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


## WF_4B_PREP_DATASET_FOUNDATION_HANDOFF

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole worktree (`C:\Users\Erdem\Documents\AFET360-WildfireML`) · Branch `antigravity/wf-4b-prep-dataset-foundation` (baz: `806e8286e38c9b893eff4cf7ecbcef39458d754d`).
- **Durum:** `WF-4B-PREP` = **`REVIEW_REQUIRED`** · Gerçek `Phase 4A` = `IN_PROGRESS / REVIEW_REQUIRED` (ana worktree dokunulmadı) · Gerçek `Phase 4B` = **`NOT_STARTED`** · `WF-4C-PREP` = **`NOT_STARTED`** · Gerçek model eğitimi = **`NOT_STARTED`** · Gerçek negatif etiket = **`0`** · Gerçek araştırma tahmini = **`0`** · Frontend (`apps/web/`) = **`0` değişiklik**.
- **Teslimatlar:** `apps/api/afet360_api/wildfire_ml/` (9 modül, 46 sürümlü bilimsel özellik, 11 fail-closed sızıntı kuralı, 8 koşullu etiket uygunluğu, kronolojik & mekânsal split, 13+1 kapılı readiness, deterministik 15 senaryolu sentetik fixture), `scripts/wildfire_dataset_prep.py` (6 CLI komutu), `tests/wildfire/test_wf_4b_prep_dataset_foundation.py` (`11/11 PASSED`, `ruff` 0 hata) ve 12 Türkçe teknik belge (`docs/wildfire/`, `docs/reports/WF_4B_PREP_*`).
- **Sonraki Adım:** Kullanıcı incelemesi ve onayı sonrasında `WF-4C-PREP` (sentetik model boru hattı) başlatılabilir; gerçek veri seti/model eğitimi için Phase 4A kapanışı ve açık Phase 4B onayı beklenir.


## WF_4B_PREP_CLOSURE_AND_WF_4C_PREP_HANDOFF

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole worktree (`C:\Users\Erdem\Documents\AFET360-WildfireML`) · Branch `antigravity/wf-4b-prep-dataset-foundation` · Staged Draft PR `#8` (baz: `antigravity/phase-4a-wildfire-historical-data`).
- **WF-4B-PREP Kapanışı:** `ACCEPTED / CLOSED` — `a6dc19903710fb6889cffceb068f285c49bba98c` üzerinde gerçek Staged Review CI **`46164369242`** **`19/19 PASS`** (uzak `mypy` strict `PASS`, `210/210 pytest`, `gitleaks PASS`, `uv-audit PASS`), outcome-coverage leakage koruması (`LEAK_OUTCOME_COVERAGE_IN_FEATURES`) ve [WF_4B_PREP_CLOSURE_REPORT.md](reports/WF_4B_PREP_CLOSURE_REPORT.md) (`e9de47b41a2dcb036b8549ca68b098dd692ad14b`).
- **WF-4C-PREP Teslimi (`REVIEW_REQUIRED`):** İzole `.venv` (`Python 3.12.16`, `439,61 MiB`, `scikit-learn==1.9.1`, `xgboost-cpu==3.4.1`, `lightgbm==4.7.0`, `uv audit` `0` zafiyet, sıfır CUDA), 5 CPU model adaptörü (`n_jobs <= 2`, sıfır pickle), `TrainingOnlyPreprocessor`, `wf-4c-prep.synthetic.v2` fixture, 15/15 sentetik smoke run (`4,09 s`, tepe OS RSS `211,81 MiB`), 5/5 tekrar üretilebilirlik (`0,0` fark), `scripts/wildfire_model_prep.py` (8 CLI komutu, `train-real` exit `2`), `24/24` hedefli pytest ve 10 yeni Türkçe belge.
- **Korunan Sınırlar:** Ana wildfire worktree (`806e8286...`), PR `#6`, Earthquake freeze (`0ad7dd10...`, PR `#7`, `EQ-8` ertelenmiş), `apps/web/` (`0` değişiklik), `Phase 4B = NOT_STARTED`, `WF-4D-PREP = NOT_STARTED`, gerçek model = `0`, gerçek negatif etiket = `0`, gerçek tahmin = `0`, otomatik toplama = `DISABLED`.


## WF_4C_PREP_CLOSURE_AND_WF_4D_PREP_HANDOFF

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole WildfireML worktree · Branch `antigravity/wf-4b-prep-dataset-foundation` · Staged Draft PR `#8` (baz: `antigravity/phase-4a-wildfire-historical-data`).
- **WF-4C-PREP Kapanışı (`ACCEPTED / CLOSED` — commit `fa1d19de9a9243e647d13a5bb3763c628aff6d9b`):** Gerçek Review CI **`46167032762`** (`19/19 PASS`, `222/222 pytest`, strict `mypy PASS`), aday ve gözlem bazlı `DataOrigin.SYNTHETIC` anti-forgery sertleştirmesi, 5/5 model adaptöründe artefakt yuvarlak-yol (round-trip) yükleme ve 117 held-out sentetik örnekte `max_abs_diff = 0.000000000000 <= 1e-6` çıkarım paritesi, validation-reuse riskinin 5-bölüm tasarımıyla belgelenmesi ve [WF_4C_PREP_CLOSURE_REPORT.md](reports/WF_4C_PREP_CLOSURE_REPORT.md).
- **WF-4D-PREP Teslimi (`REVIEW_REQUIRED`):** Sentetik bilimsel değerlendirme, kalibrasyon ve belirsizlik motoru (`evaluation_contracts.py`, `metrics.py`, `calibration.py`, `uncertainty.py`, `synthetic_v3.py`, `evaluator.py`, `scripts/wildfire_evaluation_prep.py` 8 CLI komutu), 5-bölüm protokolü, sklearn-pariteli ($\le 10^{-8}$) AP / ayrı Trapezoidal PR-AUC / ROC-AUC / Brier / aynı-payda BSS / Log Loss (`eps=1e-15`), Platt & Isotonic kalibrasyon + Reliability Diagram (Wilson %95 GA), 5 eşik politikası, eşleştirilmiş mekânsal-zamansal blok bootstrap (`200` tekrar), küme-tekilleştirilmiş olay düzeyi değerlendirme, seçici kaçınma & Risk–Coverage eğrisi, `TestFreezeRegistry`, 24h `SPATIAL_BLOCK_HOLDOUT`, 15/15 sentetik değerlendirme paketi (`5,69 s`, tepe OS RSS `212,75 MiB`, `1,25 MiB` disk, `15/15` SHA-256 `PASS`), `evaluate-real` fail-closed (`exit 2`), `48/48` hedefli pytest (`12` WF-4B + `18` WF-4C + `18` WF-4D), 12 yeni Türkçe belge ([WF_4D_PREP_REPORT.md](reports/WF_4D_PREP_REPORT.md), [WF_4D_PREP_ACCEPTANCE_MATRIX.md](reports/WF_4D_PREP_ACCEPTANCE_MATRIX.md), [WILDFIRE_REAL_EXPERIMENT_HANDOFF.md](wildfire/WILDFIRE_REAL_EXPERIMENT_HANDOFF.md)) ve güncellenmiş izole `graphify-out/` odak alt-grafı.
- **Korunan Sınırlar:** Ana wildfire worktree (`806e8286...`), PR `#6`, Earthquake freeze (`0ad7dd10...`, PR `#7`, `EQ-0..EQ-7R = ACCEPTED/CLOSED`, `EQ-8 = NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`, `EQ-9 = NOT_STARTED`), `apps/web/` (`0` değişiklik), `Phase 4A = IN_PROGRESS / REVIEW_REQUIRED`, `Phase 4B = NOT_STARTED`, gerçek model eğitimi/değerlendirmesi = `0`, gerçek negatif etiket = `0`, gerçek araştırma tahmini = `0`, otomatik dış veri toplama = `DISABLED`.


## WF_4D_PREP_FINAL_CLOSURE_AND_ML_FREEZE

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole WildfireML worktree · Branch `antigravity/wf-4b-prep-dataset-foundation` · Staged Draft PR `#8`.
- **Durum:** **`WF-4B-PREP = ACCEPTED/CLOSED`**, **`WF-4C-PREP = ACCEPTED/CLOSED`**, **`WF-4D-PREP = ACCEPTED/CLOSED`**, **`ML_PREPARATION_FREEZE`** ([WILDFIRE_ML_PREPARATION_FREEZE.md](wildfire/WILDFIRE_ML_PREPARATION_FREEZE.md)).
- **Kapanış doğrulamaları:** Madde 44 gerçek CI `46171695834` (`19/19 PASS`, `246/246 pytest`, strict `mypy PASS`) işlendi; 3 belgede hatalı `1 km` ifadesi onaylı Muğla AOI v1 (`EPSG:32635`, `229` 10 km primary / `813` 5 km sensitivity, `24/48/72h`) kapsamına düzeltildi; `TestFreezeRegistry` atomik kalıcı defter (`ledger_path`), çapraz-süreç kilit (`O_CREAT|O_EXCL`), snapshot kilidi ve kesintili koşu tespitiyle sertleştirildi.
- **Sonraki adım:** PR `#8` dondurulmuş kalır; bulut tabanlı taşınabilir veri edinim hazırlığı (`WF-4A-CLOUD-PREP`) ayrı worktree (`AFET360-CloudAcquisition`) ve ayrı Draft PR üzerinden yürütülür.


## WF_ARCHIVE_AND_DATASET_HANDOFF

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · İzole worktree (`C:/Users/Erdem/Documents/AFET360-Wildfire-Dataset`) · Branch `antigravity/wildfire-wf-archive-dataset` (baz: `b1e6f27`).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`MODEL_DATA_INSUFFICIENT`** · Canlı Google Drive bağımsız streaming SHA-256 denetimi ve Kaggle batch veri seti üretimi: **`NOT_RUN`** · Model eğitimi / tahmin aktivasyonu: **`NOT_STARTED`** · Frontend (`apps/web/`): **`0` değişiklik** · Ham VIIRS yeniden indirme: **`0 B`**.
- **Tamamlanan teknik ve bilimsel kapsam:**
  - `apps/api/afet360_api/wildfire_archive/` (5 modül): 7-durumlu yangın gözlem taksonomisi, 3 ayrı ürün sözleşmesi, salt okunur Google Drive API istemcisi (`ml_dataset/v1/` yazma allowlist + `0 B` Earthdata engeli), 1 MiB streaming bağımsız SHA-256 audit motoru, kesin `pair_key` küme farkı sayaç uzlaştırması (`8193` vs `8189` vs `8203`: 4 sezonluk taşma çifti `inventory_overflow_plan.json` ile kanıtlandı, `+14` `compute_remaining_inventory` kaynağı saptandı, canlı Drive küme farkı Kaggle Hücre 5'te doğrulanacak), 6-zaman-damgalı sızıntı denetleyicisi, kronolojik+embargo+olay-gruplu+mekânsal split üretici ve 15 metrikli `DatasetQualityReport`.
  - 11 hücreli Private CPU-only Kaggle notebook: `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` + `scripts/wildfire_archive_dataset.py` kaynak paket üreticisi.
  - 12 zorunlu Türkçe belge (`docs/wildfire/WILDFIRE_ARCHIVE_INTEGRITY_REPORT.md` .. `WILDFIRE_ARCHIVE_DATASET_ACCEPTANCE_MATRIX.md`).
- **Sonraki adım:** Kullanıcı `AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip` + `.sha256` dosyalarını `MyDrive/AFET360_Cloud_Outputs/source_bundle/` klasörüne yükleyip Kaggle notebook'u çalıştırır; gerçek bağımsız SHA-256, sayaç uzlaştırması ve Dataset QA sonuçları onaylanmadan model eğitimi başlatılmaz.


## WF_ARCHIVE_R_AND_DATASET_R_HANDOFF

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Branch `antigravity/wildfire-wf-archive-dataset` · Draft PR `#69`.
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`MODEL_DATA_INSUFFICIENT`** · Canlı Kaggle/Google Drive çalıştırması: **`NOT_RUN`** · Model eğitimi: **`NOT_STARTED`** · Frontend (`apps/web/`): **`0` değişiklik** · Ham VIIRS yeniden indirme: **`0 B`** · `main` merge: yapılmadı.
- **Giderilen kritik eksiklikler:**
  - **Hücre 9 & 10 gerçek üretim:** `run_batch_dataset_production` ve `run_dataset_qa_and_split` ile doğrulanmış coverage JSON'lardan hücre bazlı 7-durumlu etiketleme, eksik özellikleri uydurmadan mevcut arşiv eşleştirme, yıl/ay Parquet + JSONL.gz üretimi, SHA-256 doğrulamalı yükleme, geçici dosya temizliği, gerçek Parquet üzerinden Dataset QA + kronolojik/embargo/olay-gruplu/mekânsal split manifesti (SHA-256) ve `MODEL_DATA_INSUFFICIENT` fail-closed duruşu tamamlandı.
  - **Oturumlar arası gerçek Drive resume (`checkpoint_store.py`):** Drive `ml_dataset/v1/checkpoints/` altında sürümlü checkpoint (`checkpoint_v*.json` + `checkpoint_latest.json`), `manifest_fingerprint` + `source_bundle_sha256` doğrulaması, per-pair hash/sonuç, başarısız/bekleyen kayıtlar, `batch_commit_journal`, kesin `pair_key` küme eşitliği (`verify_audit_completion_set_equality`) ve tek oturum lease (`active_session_lease.json`) eklendi.
  - **Drive streaming güvenilirliği (`drive_readonly.py`):** Streaming GET HTTP 401 token yenileme, HTTP 429/5xx üstel geri çekilme + `Retry-After`, kesinti sonrası `Range` devam, upload SHA-256 & bayt doğrulama, duplicate dosya adı / çakışma tespiti, OAuth token endpoint allowlist ve gizli bilgi maskeleme tamamlandı.
  - **Audit & Coğrafi kapsam (`schema_adapters.py`, `integrity_audit.py`):** PR #9 şemaları (`PAIR_COMMITTED` commit journal, ledger, inventory, progress) birebir uyarlandı; Drive metadata hash uyuşmazlığı, bayt uyuşmazlığı, uzak dosya çakışması ve batch'ler arası duplicate durumlarında `PASS` üretilmesi engellendi; 32 MiB JSON tavanı ve kalıcı `archive_audit_records.jsonl.gz` artifact'ı eklendi; coğrafi kapsam sabit `229`/`813` ataması yerine gerçek hücre gözlemlerinden ayrı ayrı hesaplanır hale getirildi.
  - **Kaynak paketi (`bundle_security.py`, `scripts/wildfire_archive_dataset.py`):** Güvenli ZIP açma, sabit sürüm SHA-256 (`49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a`), sabitlenmiş bağımlılıklar (`httpx==0.28.1`, `pydantic==2.12.5`, `pyarrow==19.0.1`), ağır GIS bağımlılıklarından arındırılmış temiz Python import smoke testi ve 11/11 notebook hücresinin sentetik fixture ile sıralı çevrimdışı yürütme testi doğrulandı.
- **Açık güvenlik notları (ayrı onay gerektiren repo-geneli bağımlılıklar):**
  - `uv audit`: `lightgbm==4.7.0` (`GHSA-fhjh-xqqj-cjf5` / `CVE-2026-92786`, SHAP prediction out-of-bounds write — upstream fix sürümü henüz yok; mevcut `pyproject.toml`/`uv.lock` değiştirilmedi).
  - `pnpm audit`: `cross-spawn` (`>=7.0.0 <7.1.0`, `GHSA-ghv9-86vm-4v8m`, `apps/web` devDependency `eslint` altında — `apps/web` freeze ve ayrı repo-geneli onay gerektirdiği için dokunulmadı).


## WF_DATASET_R2_HANDOFF

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Branch `antigravity/wildfire-wf-archive-dataset` · PR `#69` (additive R2 tamamlaması, başlangıç HEAD `170d2dda60e3490fa0f3678162ba8d4b495998d3`).
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`MODEL_DATA_INSUFFICIENT`** · Canlı Kaggle/Drive R2 çalıştırması: **`NOT_RUN`** · Model eğitimi: **`NOT_STARTED`** · Frontend (`apps/web/`): **`0` değişiklik** · Ham VIIRS yeniden indirme: **`0 B`** · `main` merge: yapılmadı.
- **Tamamlanan WF-DATASET-R2 kapsamı:**
  - **5 Legacy `pkg-04` pilot uzlaştırması (`reconciliation.py`, `contracts.py`):** Orijinal `commit_journal.jsonl` değiştirilmeden ve `PAIR_COMMITTED` uydurulmadan, 11 sıkı koşulu sağlayan append-only `VERIFIED_LEGACY_PILOT_REUSE` artifact'ı + sahte uzlaştırma reddi tamamlandı.
  - **14 tarihsel kayıt farkı kanıtı (`8.203 - 8.189 = 14`):** Phase 4A-R3 `block_2021_fire_season_jul15_18` içindeki 14 `pair_key`'in tamamının (`14/14`) `pkg-05` manifestiyle örtüştüğü doğrulandı; `8.203` sessizce değiştirilmeden `canonical_archive_integrity_status` ve `historical_cumulative_counter_status` ayrı raporlanır hale getirildi.
  - **Checkpoint v34 geçişi & 0 B kanıt yeniden kullanımı (`checkpoint_store.py`, `integrity_audit.py`):** `APPROVED_PRIOR_BUNDLE_SHA256S` ile v34 → v3 güvenli geçiş, `verify_and_reuse_audit_evidence()` (`8.184` çift için `0 B` yeniden okuma, yalnız `5` pilot dosyası yeniden okuma/uzlaştırma) ve kalıcı `SpatialCoverageAccumulator` state eklendi.
  - **Gerçek Feature Bağlantısı (`feature_store.py`, `scripts/build_wildfire_feature_bundle.py`):** 229 Muğla hücresi için Open-Meteo ERA5 (2020–2025), Drought V2 (SPI/SPEI/SSMI/SRI, yalnız tamamlanmış önceki ay), NASA VNP13A1 v002 (232 granül), ESA WorldCover 2021 ve Copernicus DEM GLO-30 içeren `4,316 MiB` SHA-256 doğrulamalı Muğla Feature Bundle v1 (`bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952`) üretildi (`veg_vci`/`veg_vhi = None`).
  - **Resumable Chunked Dataset Production & 3 Modlu Kaggle Notebook:** Yıl-ay bölümlü bounded-RAM üretim, çok oturumlu resume (`already_committed_partitions`, `STOPPED_WALL_CLOCK_LIMIT != DATASET_COMPLETE`), tüm oturumlar üzerinden toplu QA, 3 ayrı Secret (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`) + `GDRIVE_OAUTH_JSON` destekli, `Save & Run All` uyumlu 3 modlu notebook ve R2 Source Bundle (`68.710 B`, SHA-256 `dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7`).
  - **9 Türkçe R2 raporu** (`docs/wildfire/WILDFIRE_ARCHIVE_R2_RECONCILIATION_REPORT.md` .. `WILDFIRE_KAGGLE_DATASET_GUIDE_TR.md`), `15/15` R2 pytest + `85/85` tüm wildfire pytest PASS, `ruff` `0`, strict `mypy` `0` (10 dosya).
- **Güvenlik Bloğu:** `lightgbm==4.7.0` (`CVE-2026-92786` / `GHSA-fhjh-xqqj-cjf5`, upstream fix yok) eğitim aşaması için bloke edilmiştir; `pnpm audit` `cross-spawn` `apps/web/` freeze kapsamındadır.


## WF_DATASET_R2_SPATIAL_RESUME_HOTFIX_HANDOFF

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Branch `antigravity/wildfire-wf-archive-dataset` · PR `#69`.
- **Gerçek Kaggle `FEATURE_PREFLIGHT_ONLY` Bulgusu ve Kök Neden:** Canlı Kaggle yürütümünde `FULLY_RECONCILED_BY_SET_PROOF`, `VERIFIED_CANONICAL_8189_COMPLETE`, `EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK`, `0` açıklanamayan fark, `0` eksik/mükerrer dosya ve `feature_preflight loaded=true` (229 crosswalk/terrain/land-cover, 165 drought, 47 meteorology, 232 vegetation) doğrulandı; ancak v34 checkpoint'inde hücre düzeyinde `spatial_coverage_state` bulunmadığı için `SpatialCoverageAccumulator` boş başladı, yalnızca yeniden okunan 5 `pkg-04` legacy pilot kaydını biriktirdi (`0/0` yangın, `199/650`, `2021-05-01`, `5.0/gün`) ve bunu tam kapsammış gibi raporladı.
- **Hotfix Kapsamı:**
  - `SpatialCoverageSummary` (`contracts.py`): Eksik veya kısmi mekânsal kapsamın tamamlanmış raporlanmasını engelleyen fail-closed doğrulayıcı + `coverage_completeness_status`, `spatial_coverage_complete`, `accumulated_pair_count`, `expected_total_pairs`, `missing_spatial_pair_count`, `reconstruction_source`, `completeness_notes`.
  - `SpatialCoverageAccumulator` (`integrity_audit.py`): `v2` durum şeması (`accumulated_pair_keys` idempotent gözlem kimliği takibi, O(1) `min/max_timestamp_utc`, `merge_from`, `merge_spatial_coverage_states`, `assess_completeness`); aggregate sayaçlardan hücre kimliği uydurmaz; resume sırasında önceki yangın hücrelerini, zaman aralığını ve gözlem kimliklerini korur.
  - `checkpoint_store.py`: `APPROVED_PRIOR_BUNDLE_SHA256S` listesine hem PR `#69` v34 (`49678f5a...`) hem R2 pre-hotfix (`dd807c95...`) eklendi; `merge_audit_records_into_checkpoint` monoton birleşim uygular; `assess_checkpoint_spatial_completeness` audit artifact'larından hücre kimliği geri kazanılamayacağını açıkça raporlar.
  - `dataset_pipeline.py` + `AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb`: `run_batch_dataset_production` zaten okuduğu doğrulanmış coverage JSON'lardan sınırlı bellekli tam mekânsal kapsamı `0` ek Drive okumasıyla yeniden oluşturur ve partition commit'inde checkpoint'e yazar; model etiket üretiminin bu regresyondan etkilenmediği hedefli testle doğrulandı.
  - **Güncel Teslimatlar:** Source Bundle ZIP (`71.638 B`, SHA-256 `c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f`), Feature Bundle v1 korundu (`4.525.882 B`, SHA-256 `bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952`), güncellenmiş Kaggle notebook.
  - **Doğrulama:** `pytest tests/wildfire/test_wf_archive_dataset.py` **18/18 PASS**, `ruff` `0`, `mypy --strict` `0` (10 dosya), `verify-bundle` PASS, `apps/web/` `0` değişiklik, ham VIIRS `0 B`, model eğitimi `NOT_STARTED`.
- **Açık CI & Güvenlik Bulguları (gizlenmeden raporlanır):**
  - **Kaggle Source Bundle bağımlılıkları (`httpx==0.28.1`, `pydantic==2.12.5`, `pyarrow==19.0.1`):** `httpx` ve `pydantic` temiz (`0` CVE); `pyarrow==19.0.1` için `PYSEC-2026-113` / `CVE-2026-25087` (IPC pre-buffering use-after-free, fix `>=23.0.1`) açık — pipeline yalnız Parquet okuma/yazma kullanır, ancak açık zafiyet olarak kayda geçirilir.
  - **Repo-geneli açık bağımlılık bulguları:** `uv audit` -> `lightgbm==4.7.0` (`CVE-2026-92786` / `GHSA-fhjh-xqqj-cjf5`, fix yok — model eğitimi bloke); `pnpm audit` -> `cross-spawn` (`GHSA-ghv9-86vm-4v8m`, `GHSA-m6qr-m48x-3xhh`, `GHSA-w3gc-668g-rf8f`) ve `minimatch` (`GHSA-3924-r96c-gp9w`, `apps/web/` freeze altında dokunulmadı).
  - **Gitleaks tarihçe bulguları:** Çalışma ağacı (`mode: dir`) `0` bulgu; Git tarihçesinde (`mode: git`) önceki `148` bulgunun tamamı doğrulanmış fixture / non-secret yanlış pozitifidir (`0` gerçek credential): `1` adet PR `#69` commit `50cae40` birim testi dummy OAuth fixture'ı (`c00d644` ile giderildi) + `147` adet repo-geneli mevcut geçmiş yanlış pozitifi (`pair_key`, `source_key`, `layer_slug` vb.).
  - **PR `#69` Final Checkpoint:** Hotfix commit'i yalnız `antigravity/wildfire-wf-archive-dataset` (PR `#69`) dalına push edilerek exact-head CI tetiklenir; `main` merge yapılmaz.


## WF_DATASET_R3_KAGGLE_DEPENDENCY_HARDENING_HANDOFF

- **Tarih ve ajan:** 29 Aralık 2026 · Google Antigravity · Branch `antigravity/wildfire-wf-archive-dataset` · PR `#69` (başlangıç checkpoint: `40e7f2fb7294e2ddd7a85b844501fed23009811b`).
- **Amaç ve Yapılan Değişiklik:**
  - Kaggle CPU-only Source Bundle bağımlılığı `pyarrow==19.0.1` (`PYSEC-2026-113` / `CVE-2026-25087`, IPC pre-buffering use-after-free) -> **`pyarrow==27.0.0`** (CPython 3.11/3.12 `manylinux_2_28_x86_64` & `win_amd64` wheel doğrulamalı) olarak güncellendi (`scripts/wildfire_archive_dataset.py`, Kaggle Notebook Hücre 2 `PINNED_DEPS` + `importlib.metadata` sürüm doğrulamalı `--upgrade` ve fail-closed `pyarrow==27.0.0` kontrolü).
  - `APPROVED_PRIOR_BUNDLE_SHA256S` (`checkpoint_store.py` & Notebook Hücre 2) listesine `c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f` eklendi; böylece önceki doğrulanmış `8.189` audit kanıtı (`49678f5a...`, `dd807c95...`, `c5bc9307...`) yeniden çalıştırılmadan R3 bundle sürümüne güvenle geçer.
  - **Yeni R3 Source Bundle:** `.local/wildfire_dataset_release/AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip` (`71.826 B`, SHA-256 `4c7016ec10d867894e244195f5362230c9bf7892a8bb57977cc7816299030160`) ve `.sha256` üretildi; Notebook `EXPECTED_RELEASE_BUNDLE_SHA256` güncellendi.
  - **Feature Bundle v1 korundu:** `AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip` (`4.525.882 B`, SHA-256 `bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952`) değiştirilmedi.
- **Bağımlılık Güvenlik Denetimi (`uv audit`):**
  - **Kaggle Source Bundle (`httpx==0.28.1`, `pydantic==2.12.5`, `pyarrow==27.0.0`):** **`0` zafiyet** (`12` çözümlenen paket temiz, exit `0`).
  - **Açık repo-geneli sınırlamalar (kurallar gevşetilmeden korunur):** `lightgbm==4.7.0` (`GHSA-fhjh-xqqj-cjf5` / `CVE-2026-92786`, fix yok — eğitim bloke), `pnpm audit` `cross-spawn` (`3` bulgu) + `minimatch` (`1` bulgu, `apps/web/` freeze), `gitleaks` (`mode: dir` = `0`, `mode: git` = `148` doğrulanmış fixture/non-secret yanlış pozitifi, `0` gerçek credential).
- **Korunan Sınırlar:** Ham VIIRS `0 B`, Drive `production/` dokunulmadı, model eğitimi `NOT_STARTED`, `apps/web/` `0` değişiklik, `main` merge yok, Kaggle üretimi kendiliğinden başlatılmadı.
