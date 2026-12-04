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

## EARTHQUAKE_MODULE_EQ2_CLOSURE_AND_EQ3_HANDOFF

- **Tarih ve ajan:** 27 Kasım 2026 · Google Antigravity · İzole worktree (`AFET360-Earthquake`) · Branch `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Durum:** `EQ-0`: `ACCEPTED / CLOSED` · `EQ-1`: `ACCEPTED / CLOSED` · `EQ-2`: `ACCEPTED / CLOSED` · `EQ-3`: `REVIEW_REQUIRED` · `EQ-4`: `NOT_STARTED` · Wildfire `Phase 4A`: `IN_PROGRESS / REVIEW_REQUIRED` (tamamen izole, dokunulmadı) · Wildfire `Phase 4B`: `NOT_STARTED` · Otomatik toplama: `DISABLED`.
- **EQ-2 Review Resolution (`81ae7f0`):** 230/230 payda muhasebesi (9 eksik çift `3 CONFIRMED × UNCERTAIN` + `6 PROBABLE × UNCERTAIN` olarak belgelendi), end-to-end recall `%93,02`, cluster-aware olay düzeyi Wilson CI üst sınırı `%3,13`, `371` çapraz-sağlayıcı + `180` aynı-ajans gerçek hard-negative çiftte `0` yanlış birleştirme, `EQ-H1 = NOT_YET_PROVEN` ve EQ-4 `M >= 3.5` tamlık uyarısı kaydedildi.
- **EQ-3 Aktif Faylar & Jeolojik Veri:** GEM GAF-DB (`56816508ad92`, `CC-BY-SA-4.0`, DOI `10.1177/8755293020944182`, `10,16 MiB` < `50 MiB` bütçe) edinildi; MTA/AFAD/KOERI/EFEHR engelleri korundu. `faults.py`, `eq3_earthquake_active_faults` (`science` `37` tablo / `87` science trigger / `101` toplam trigger), 7 yeni salt-okunur API uç noktası (toplam `26`), `215` tamponlu Ege segmenti (`181` Ege AOI, `47` Muğla offshore) ve `11.026` canonical olay toplu 2B yüzey WGS84 jeodezik yakınlık pilotu (`eq_h3_proven = false`) tamamlandı. Frontend (`apps/web/`) değişikliği `0`.
- **Sonraki adım:** Kullanıcı ve bağımsız Review CI incelemesi sonrası EQ-3 kabulü ve onay verilirse EQ-4 başlangıcı.

## EARTHQUAKE_MODULE_EQ3_CLOSURE_AND_EQ4_HANDOFF

- **Tarih ve ajan:** 27 Kasım 2026 · Google Antigravity · İzole worktree (`AFET360-Earthquake`) · Branch `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Durum:** `EQ-0..EQ-3`: `ACCEPTED / CLOSED` · `EQ-4`: `REVIEW_REQUIRED` · `EQ-5`: `NOT_STARTED` · Wildfire `Phase 4A`: `IN_PROGRESS / REVIEW_REQUIRED` (tamamen izole, dokunulmadı) · Wildfire `Phase 4B`: `NOT_STARTED` · Otomatik toplama: `DISABLED`.
- **EQ-3 Kapanışı (`6b0a410`):** CI `46038494269` (`19/19 PASS`) + atlanan `test_eq3_isolated_postgis_persistence_immutability_and_api` `skipif` düzeltmesi + hedefli jeodezik çapraz doğrulama.
- **EQ-4 Katalog Tamlığı & Sismisite Analitiği:** `eq4-mugla-offshore-lowmag-v1` (`21/21` paket, `9,44 MiB` ağ, `55,29 MiB` disk, `51.086` kayıt -> `43.872` canonical, `M >= 2.0`), `seismicity.py` (MAXC/GFT/MBS, acquisition censoring, Aki–Utsu MLE + Shi–Bolt + IID/blok bootstrap, zamansal/mekânsal $M_c$, derinlik, inter-event time), `eq4_earthquake_seismicity_analytics` (`science` `41` tablo / `95` science / `109` toplam trigger), 11 yeni salt-okunur `/analytics/*` API ucu (toplam `37`), `EQ-H2 = PARTIALLY_SUPPORTED`. Frontend (`apps/web/`) değişikliği `0`.


## EARTHQUAKE_EQ7R_FINAL_FREEZE_HANDOFF

- **Tarih ve ajan:** 28 Kasım 2026 · Google Antigravity · İzole worktree (`AFET360-Earthquake`) · Branch `antigravity/earthquake-eq0-foundation` · Draft PR `#7` (`main` merge yapılmadı).
- **Kapanış Durumları:** `EQ-0..EQ-7`: `ACCEPTED / CLOSED` · **`EQ-7R`: `ACCEPTED / CLOSED`** · **`EQ-8`: `NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`** · **`EQ-9`: `NOT_STARTED`** · Wildfire `Phase 4A`: `IN_PROGRESS / REVIEW_REQUIRED` (dokunulmadı) · Wildfire `Phase 4B`: `NOT_STARTED` · Otomatik toplama: `DISABLED` · `apps/web/`: `0` dosya değişikliği.
- **Doğrulanan Kanıtlar:** Review head `bed0b22cd22b1f1bc7136b14c8514f0176c9cec7`, GitHub Review CI `46161331685` (**19/19 PASS**), `261/261` Pytest, `12/12` Vitest, `3/3` Playwright, `63/63` canlı API (`61` HTTP `200` + `2` beklenen boş Phase 2D `404`), `40.710` izinli EMSC+USGS revizyonu, `103.832` snapshot-bazlı kanonik üyelik (bağımsız benzersiz fiziksel deprem sayısı değildir), `11.026` Ege proximity, `215` GEM fay segmenti, `28/28` tablo idempotency ve `10/10` SHA-256 içerik özeti.
- **Son Lisans & Veri Bütünlüğü Denetimi:** 6 boyutlu ISC fail-closed değerlendirmesi (kamusal API sunumu fail-closed gerekli, yerel izole analiz izinli, `91.785` ham ISC satırı hariç), EQ-4 (`14` kohort vs `3` DB run) ve EQ-5 (`7` run vs `3` DB run) `NOT_PERSISTED_IN_DB (ARCHIVE_SUMMARY_ONLY)` ayrımı ve 2020 Sisam–İzmir `184` (`60 km`) vs `186` (`70 km`) yarıçap semantiği [`docs/earthquake/EARTHQUAKE_BACKEND_FREEZE.md`](earthquake/EARTHQUAKE_BACKEND_FREEZE.md) belgesine kaydedildi.
- **Codex EQ-8 Handoff:** [`docs/earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md`](earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md) ve [`scripts/earthquake_runtime.py`](../scripts/earthquake_runtime.py) donduruldu.

## EARTHQUAKE_EQ8A_CODEX_REVIEW_HANDOFF

- 1 Aralık 2026 · Codex · `AFET360-Earthquake`. EQ-0–EQ-7R ACCEPTED/CLOSED, EQ-8A REVIEW_REQUIRED, EQ-8B–EQ-8F ve EQ-9 NOT_STARTED.
- `/earthquake` tarihsel Genel Bakış, snapshot seçimi, AOI koordinat şeması, Mc özetleri, yetenek ve kaynak sicilini sunar. Yerel FastAPI ile bağlantı `AFET360_EARTHQUAKE_API_URL` üzerinden kurulur. EQ-7R bilimsel backend ve ISC fail-closed sınırı korunur.
- Orman yangını Phase 4A PAUSED/REVIEW_REQUIRED, WF-4B/4C/4D-PREP ACCEPTED/CLOSED, Cloud Real Pilot BLOCKED_AUTH/DEFERRED. Otomatik dış veri toplama DISABLED. Bu oturumda wildfire edinimi, model eğitimi, negatif etiket veya araştırma tahmini üretilmedi.
- Görsel kabul bekleniyor. Sonraki faz başlangıcı ayrı açık kullanıcı onayı gerektirir. [Teslim ve testler](reports/EQ_8A_REPORT.md) · [Kabul matrisi](reports/EQ_8A_ACCEPTANCE_MATRIX.md) · [EQ-8B fizibilitesi](earthquake/EQ_8B_FEASIBILITY.md)

## EARTHQUAKE_EQ8B_CODEX_REVIEW_HANDOFF

- 2 Aralık 2026 · Codex. EQ-8A kullanıcı görsel kabulü, Windows Full 19/19 ve Review CI 46742065120 sonrasında ACCEPTED/CLOSED. EQ-8B REVIEW_REQUIRED. EQ-8C–EQ-8F ve EQ-9 NOT_STARTED.
- `/earthquake/atlas` aynı tema, navigasyon ve MapLibre altyapısında gerçek EQ-7R olayları, AOI, GEM GAF-DB fayları, yerel zaman çizelgesi ve olay/fay inceleyicisini sunar. İzole deprem runtime'ı `NOT_GENERATED` arazi manifesti döndürüyor. 3B geçişi onaylı ve kapsayan yerel Terrarium DEM varlığıyla açılır.
- Bilimsel backend freeze ve ISC local-only politikası korunur. Otomatik dış koleksiyon DISABLED. Wildfire Phase 4A PAUSED/REVIEW_REQUIRED, Cloud Real Pilot BLOCKED_AUTH/DEFERRED, WF-4B/4C/4D-PREP ACCEPTED/CLOSED.
- Sonraki başlangıç için görsel kabul ve ayrı açık kullanıcı onayı gerekir. [EQ-8A kapanış](reports/EQ_8A_CLOSURE_REPORT.md) · [Atlas testleri ve çalışma zamanı](reports/EQ_8B_REPORT.md) · [EQ-8C fizibilitesi](earthquake/EQ_8C_FEASIBILITY.md)

## EQ-8B çözümü ve EQ-8C inceleme devri

- 2 Aralık 2026 · Codex. EQ-8B ve EQ-8C **REVIEW_REQUIRED**. EQ-0–EQ-8A kabul ve kapanış durumları korunuyor. EQ-8D–EQ-8F ve EQ-9 **NOT_STARTED**.
- Muğla pilot COG’ları onaylı yerel arşivden hash doğrulamasıyla izole yerel depoya alındı. İzole API `DISPLAY_READY`, Atlas gerçek Terrarium döşemesini aldı. Atlas ölçeği ayrı backend tasarım devrine kaydedildi.
- Sismisite ve Mekânsal Kümelendirme arayüzleri 3021, izole salt okunur API 18087 üzerinde. Laboratuvar BFF’si açık yerel araştırma ayarı ve loopback ister. Kalıcı olmayan analizler ayrı durumla gösterilir. Otomatik dış bilimsel toplama kapalıdır.
- Sonraki faz görsel kabul ve açık başlangıç onayı gerektirir. [EQ-8B inceleme çözümü](reports/EQ_8B_CLOSURE_REPORT.md) · [EQ-8C teslim](reports/EQ_8C_REPORT.md) · [Kabul matrisi](reports/EQ_8C_ACCEPTANCE_MATRIX.md) · [EQ-8D fizibilitesi](earthquake/EQ_8D_FEASIBILITY.md)

## EQ-8B ve EQ-8C nihai kapanışı

- 2 Aralık 2026 · Codex. Kullanıcı görsel teslimi ve belgelenen kapsamı kabul etti. EQ-8B ve EQ-8C **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. EQ-8D başlangıcı onaylandı.
- PR #7 taslak ve açık. İnceleme referansı `e00a3e96` üzerinde Review CI 46886256530 başarılı. [Atlas kapanışı](reports/EQ_8B_CLOSURE_REPORT.md) · [Laboratuvar kapanışı](reports/EQ_8C_CLOSURE_REPORT.md) · [Birleşik backend devri](earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

## EQ-8D Artçı Deprem Laboratuvarı inceleme devri

- 2 Aralık 2026 · Codex. EQ-8D **REVIEW_REQUIRED**. EQ-8E, EQ-8F ve EQ-9 **NOT_STARTED**. Otomatik harici bilimsel toplama kapalı.
- Yerel API’de dört kayıtlı kohort, üç ayrı fiziksel dizi, Omori–Utsu, zamansal ETAS, Poisson ve Båth kayıtları ile Ege ayrıştırması doğrulandı. Sisam örneklem farkı, güncel holdout kaydı ve olay üyeliği backend takip kapsamında.
- Görsel inceleme `http://127.0.0.1:3021/earthquake/aftershocks`. EQ-8E için kullanıcı görsel kabulü ve ayrı başlangıç onayı gerekir. [Teslim ve testler](reports/EQ_8D_REPORT.md) · [Kabul matrisi](reports/EQ_8D_ACCEPTANCE_MATRIX.md) · [Backend devri](earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)
- Son tarayıcı paketi 14/14 PASS. `2d899af` Windows Full 18/19. Tüm Git referanslarını tarayan Gitleaks adımı, ayrı CloudAcquisition dalındaki `f99a7799` envanter kimliklerini işaretledi. Deprem dalı geçmişi ve izlenen dosyalar sıfır sınıflandırılmamış bulgu. EQ-8D uygulama SHA’sının Review CI’ı başarılı, son kontroller PR #7 üzerinden izlenir.

## EQ-8D görsel kabulü ve teknik kapanış incelemesi

- Kullanıcı EQ-8D görsel teslimini kabul etti ve EQ-8E başlangıcını onayladı. EQ-8D teknik durum **REVIEW_REQUIRED**. EQ-8C kalıcı çalışma geri yüklemesi ve güncel holdout kaydı açık. [Kapanış incelemesi](reports/EQ_8D_CLOSURE_REPORT.md)
- Tüm Git referansları taramasındaki envanter eşleşmeleri kesin fingerprint, immutable blob hash’i ve platform/UTC anahtar doğrulamasıyla deprem dalında çözüldü. Başka dal veya worktree kapsamı değiştirilmedi.

## EQ-8E inceleme devri

- EQ-8E **REVIEW_REQUIRED**. Yer Hareketi Araştırmaları ve Bilimsel Kaynak Merkezi yerel üretim frontend’inde. EQ-8F ve EQ-9 **NOT_STARTED**.
- ESHM20 metadata ve iki PGA aşılma tanımı canlı. Güncel GMM senaryosu ve sayısal tehlike eğrisi eksik. Kayıt kimliği ve kaynak hakları için backend devri açık. Dış bilimsel toplama kapalı.
- Windows Full 19/19. EQ-8E Edge 7/7 ve önceki 14 kontrol PASS. Dört EQ-8C veri önkoşulu açık. [Teslim](reports/EQ_8E_REPORT.md) · [Kabul matrisi](reports/EQ_8E_ACCEPTANCE_MATRIX.md) · [API kullanılabilirliği](earthquake/EARTHQUAKE_HAZARD_API_AVAILABILITY.md)
- Uzak CI’da PR olayı koşu oluşturmadığında, yalnız deprem dalı için kalite push tetikleyicisi eklendi. Uygulama ve tetikleyici SHA’sı `e07f805` için 19/19 PASS doğrulandı. [CI koşusu](https://github.com/ErdemYy/AFET360/actions/runs/46934513150)

## EQ-8F inceleme devri

- 3 Aralık 2026 · Codex. EQ-8E **VISUAL_ACCEPTED**. EQ-8D ve EQ-8E teknik incelemesi açık. EQ-8F **REVIEW_REQUIRED**. EQ-9 ve Antigravity backend geliştirmeleri **NOT_STARTED**.
- Yerel görsel inceleme port 3021, izole API port 18087 ve PostGIS 55439. İzinli yerel arşiv replay’i kullanıldı. Dört EQ-8C koşulu, Sisam, güncel holdout, GMM ve sayısal ESHM20 açık. Bağımsız bilimsel değerlendirme ayrı.
- Son kullanıcı kontrolü mobil araştırma menüsü, kesit geçmişi, grafik klavye noktası, Atlas zaman/harita inceleyicisi ve Kaynak Merkezi lisans görünümü. [Teslim ve doğrulama](reports/EQ_8F_REPORT.md) · [Backend devri](earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

## EQ-BE1 bilimsel backend kurtarma ve kalıcılık devri

- 3 Aralık 2026 · Google Antigravity · İzole deprem çalışma ağacı · Dal `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Faz Durumları:** EQ-8F kullanıcı kabulü kaydedildi (sınırlamalar korunur); **EQ-BE1 `REVIEW_REQUIRED`**; **EQ-BE2, EQ-BE3, EQ-BE4, EQ-9 `NOT_STARTED`**. Wildfire acquisition Google Colab oturumunda bağımsız sürer; otomatik harici toplama `DISABLED`; `main` merge ve public deployment yapılmadı.
- **Kök Neden & Kalıcılık:** Önceki `--rm` geçici konteyner ve özet-only arşiv ayrımı giderildi. İzole PostGIS adlandırılmış kalıcı volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`) üzerine taşındı; `apps/api/afet360_api/earthquake/recovery.py` atomik/idempotent/fail-closed kurtarma protokolü eklendi. Kontrollü restart doğrulaması: `28/28` tablo satır sayısı ve `11/11` SHA-256 içerik özeti %100 eşleşti.
- **Kurtarılan Bilimsel Kapsam:** `11.026` Ege fay yakınlığı, `3` EQ-4 sismisite çalışması + `15` mekânsal tamlık hücresi, `3` EQ-5 kümelendirme çalışması (`162` küme, `15.026` üyelik) + kararlılık/KDE/Moran/fay-küme, `5` artçı kohortu (çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2` dahil), `5` retrospektif holdout değerlendirmesi (`[0.1, 30]` / `(30, 90]`, `as_of_eligible=false`), `3` EQ-7R ASB14 GMM senaryosu, `1` ESHM20 dataset + `2` PGA aşılma tanımı ve Codex Muğla 3B arazi COG metadata'sı (`4` `raster_assets`).
- **Frontend & Testler:** `apps/web/` altında `0` dosya değişikliği. Önceden engelli 4 EQ-8C testi dahil **28/28 Earthquake Edge PASS**, **239/239** birim/regresyon Pytest (+13 yeni EQ-BE1 testi, toplam 276 test), Security 4/4 PASS (Gitleaks 0 bulgu), Ruff/Mypy/Vitest/Build PASS. [EQ-BE1 Raporu](reports/EQ_BE1_REPORT.md) · [Kabul Matrisi](reports/EQ_BE1_ACCEPTANCE_MATRIX.md) · [Codex Devri](earthquake/EARTHQUAKE_BACKEND_CODEX_HANDOFF.md)

## EQ-BE2 gelişmiş coğrafi ve bilimsel backend devri

- 3 Aralık 2026 · Google Antigravity · İzole deprem çalışma ağacı · Dal `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Faz Durumları:** **EQ-BE1 `ACCEPTED / CLOSED`** (`858fc37`, Review CI `47095329513` & Push CI `47095322085` `SUCCESS`) · **EQ-BE2 `REVIEW_REQUIRED`** · **EQ-BE3, EQ-BE4, EQ-9 `NOT_STARTED`**. Wildfire Colab edinimi bağımsız sürer; otomatik dış toplama `DISABLED`; `main` merge ve public deployment yapılmadı.
- **Şema & Kalıcılık:** Tersine çevrilebilir migrasyon `eq_be2_advanced_backend` canlı kalıcı volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`) üzerine uygulandı (`31` deprem tablosu, `2` Atlas bileşik indeksi, `3` değişmez yeni tablo). Ön yedek alındı; kontrollü restart doğrulamasında **`31/31` tablo satır sayısı ve `14/14` SHA-256 içerik özeti %100 eşleşti**.
- **Gelişmiş Atlas & Bilimsel Uzantılar:** Mevcut `63` GET ucu geriye dönük uyumlu korundu ve **8 yeni salt-okunur GET ucu** eklendi (toplam **`71`**). Sunucu tarafı bbox/sağlayıcı/derinlik/keyset cursor (`0.128 ms` SQL), tam katalog UTC zaman agregasyonu (`48.934` Muğla v2 → `203` ay, `18.28 ms`), Tinti–Mulargia (`3` snapshot), örtüşmesiz zamansal $M_c(t)$ (`30` pencere), Approximate HDBSCAN (`11.026` Ege olayı, `117` küme; `N=2000` doğrulama `ARI=0.9850` / `AMI=0.9897`), küme üye+gürültü GeoJSON & detay, ikinci fay null modeli (`HOMOGENEOUS_SPATIAL_POISSON`, `p=0.005`), artçı üyeleri (`5` kohort / `6.656` aday) & gözlenen seriler (`15` seri, `5/5 reconciled=true`) ve doğrulanmış FK/manifest lineage kalıcı hale getirildi.
- **Frontend & Doğrulama:** `apps/web/` altında **`0` dosya değişikliği**. Mevcut frontend ile **28/28 Earthquake Edge PASS**, **245 passed / 37 DB-skipped** yerel Pytest (tam 282+ test CI'da çalışır), Security 4/4 PASS (Gitleaks 0 bulgu), Ruff/Mypy PASS. [EQ-BE1 Kapanışı](reports/EQ_BE1_CLOSURE_REPORT.md) · [EQ-BE2 Raporu](reports/EQ_BE2_REPORT.md) · [EQ-BE2 Kabul Matrisi](reports/EQ_BE2_ACCEPTANCE_MATRIX.md) · [Codex Devri](earthquake/EARTHQUAKE_BACKEND_CODEX_HANDOFF.md) · [EQ-BE3 Fizibilitesi](earthquake/EQ_BE3_FEASIBILITY.md)

## EQ-BE2 kapanışı ve EQ-BE3 ESHM20 sayısal sismik tehlike edinimi devri

- 4 Aralık 2026 · Google Antigravity · İzole deprem çalışma ağacı · Dal `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Faz Durumları:** **EQ-BE2 `ACCEPTED / CLOSED`** (`c048eca`, `statement_timeout=8000ms` uzlaştırıldı) · **EQ-BE3 `REVIEW_REQUIRED`** · **EQ-BE4, EQ-9 ve Codex Frontend Integration `NOT_STARTED`**. Wildfire Colab edinimi bağımsız sürer; otomatik harici toplama `DISABLED`; `main` merge ve public deployment `NOT_PERFORMED`.
- **TLS & Resmî Kaynak:** `hazard.efehr.org` sunucusunun `CN=YE2` ara sertifikasını eksik göndermesi nedeniyle Python OpenSSL altında `BLOCKED_TLS_CHAIN` olduğu kanıtlandı (`verify=False` kullanılmadı). Resmî birleşik ETH Zürich REST servisi `https://efehr-services.ethz.ch/hazard/api/v1` (`TLSv1.3`, strict `certifi` PASS, `CC-BY-4.0`, DOI `10.12686/a15` & `10.12686/eshm20-output`) doğrulandı.
- **Sayısal Edinim & Doğrulama:** Toplam `1.625.824` bayt (~`1,55 MiB` / `1 GiB` cap) ile **`252` doğrulanmış sayısal tehlike eğrisi** (`12` referans konum → `14` yerli ESHM20 düğümü × `PGA`/`SA[0.20s]`/`SA[1.00s]` × mean+5 epistemik kantil, `rock_vs30_800ms-1`, `Vs30=800 m/s`) ve **`8` doğrulanmış `0.1°` `EPSG:4326` COG raster** (`PGA` & `SA[0.20s]` × `475`/`2475` yıl × Ege & Muğla Offshore; `NoData=-9999.0`) edinildi. `SA[1.00s]` `/v1/maps/area` ETH Zürich 5xx/zaman aşımı nedeniyle dürüstçe `BLOCKED` bırakıldı. `48/48` eğri–harita düğüm çapraz kontrolünde medyan bağıl fark `%1,45` (maks `%5,66`).
- **Şema, API & Testler:** Migrasyon `eq_be3_eshm20_numerical_hazard` (`2` değişmez tablo, `4` tetikleyici, `57` science / `33` deprem tablosu), **`5` yeni salt-okunur GET ucu** (toplam **`76`**, önceki `71` uç ve `3` EQ-7R GMM senaryosu korundu). `apps/web/` altında **`0` değişiklik**; yerel Pytest **`254 passed, 38 DB-skipped`** (tam `292` test CI'da), Vitest **`31/31`**, Ruff/Mypy/TS/ESLint/Next Build/Security **`4/4` PASS** (`gitleaks 0`). Yerel Docker Desktop daemon bu oturumda kapalı olduğu için canlı yerel PostGIS backup/restart/Edge testleri `NOT_RUN` olarak kaydedildi; tam izole PostGIS doğrulaması GitHub Actions Review CI & Push CI üzerinde yürütülür. [EQ-BE2 Kapanışı](reports/EQ_BE2_CLOSURE_REPORT.md) · [EQ-BE3 Raporu](reports/EQ_BE3_REPORT.md) · [EQ-BE3 Matrisi](reports/EQ_BE3_ACCEPTANCE_MATRIX.md) · [Codex Devri](earthquake/EARTHQUAKE_BACKEND_CODEX_HANDOFF.md) · [EQ-BE4 Fizibilitesi](earthquake/EQ_BE4_FEASIBILITY.md)

## EQ-BE3 canlı kabulü/kapanışı ve EQ-BE4 ileri coğrafi & bilimsel backend tamamlama devri

- 4 Aralık 2026 · Google Antigravity · İzole deprem çalışma ağacı · Dal `antigravity/earthquake-eq0-foundation` · Draft PR `#7`.
- **Faz Durumları:** **EQ-BE1 & EQ-BE2 `ACCEPTED / CLOSED`** · **EQ-BE3 `ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION`** (`ca11d81`) · **EQ-BE4 `REVIEW_REQUIRED`** · **Codex Frontend Integration & EQ-9 `NOT_STARTED`** · Frontend `PRESERVED` (`0` değişiklik) · Otomatik dış toplama `DISABLED` · Main merge / Public deployment `NOT_PERFORMED`.
- **EQ-BE3 Canlı Kapanışı:** Docker `29.9.3` & kalıcı volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`), ön yedek SHA-256 `89cfb8726055d656...`, `252` eğri + `8` COG idempotent aktarım, restart `33/33` tablo & `16/16` SHA-256, `5/5` canlı sayısal API ve canlı **`28/28` Earthquake Edge PASS** doğrulandı.
- **EQ-BE4 Kapsamı:** `SA[1.00s]` `0.5°×0.5°` küçük pencere ETH `HTTP 500` (`60.8 s`) ile dürüstçe `BLOCKED_UPSTREAM` kaydedildi (`8` COG + `84` `SA[1.00s]` eğri korundu); MapLibre hazard PNG tile (`/tilejson`, `/tiles/{z}/{x}/{y}.png`, `p50=19.61 ms`, `NoData` şeffaf), Atlas density (`/canonical-events/density`, Muğla v2 `48.934` `reconciled=true`, `p50=82.78 ms`), yerel PostGIS `ST_AsMVT` vector tile (`/canonical-events/tiles/{z}/{x}/{y}.mvt`, `p50=48–65 ms`, `LOCAL_RESEARCH_ONLY`), migrasyon `eq_be4_advanced_scientific` (`34` deprem tablosu, `58` science tablosu, `143` tetikleyici) ve **`15` kalıcı bilimsel çalışma** (`5` STAI tanı [`FEASIBILITY_ONLY` düzeltme], `5` Omori–Utsu ortak NHPP bootstrap belirsizlik [`4` geçerli `60/60`, Denizli `INSUFFICIENT_SAMPLE`], `5` 16-durumlu duyarlılık ızgarası) tamamlandı.
- **Doğrulama & Final Codex Devri:** Kontrollü restart sonrası **`34/34` tablo & `17/17` SHA-256** %100 eşleşti, canlı **`28/28` Edge PASS**, yerel Pytest **`258 passed / 38 DB-skipped`** (`296` CI Pytest), Security **`4/4` PASS** (`gitleaks 0`), **`82` salt-okunur GET ucu** (`docs/earthquake/contracts/earthquake_openapi_eq_be4.json`), gerçek Graphify AST güncellemesi (`3.522` düğüm, `9.483` kenar, `226` topluluk, `graph.json` SHA-256 `39c4b831f9eceafd...`). Nihai birleşik Codex devri: [EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md](earthquake/EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md) · [EQ-BE3 Kapanışı](reports/EQ_BE3_CLOSURE_REPORT.md) · [EQ-BE4 Raporu](reports/EQ_BE4_REPORT.md) · [EQ-BE4 Matrisi](reports/EQ_BE4_ACCEPTANCE_MATRIX.md)

## EQ-BE4 kapanışı

- 4 Aralık 2026 · Codex · EQ-BE4 `ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS`. Draft PR #7, iki başarılı CI çalışması ve canlı salt okunur API, dondurulan `81086e7` backend referansında doğrulandı. [Kapanış](reports/EQ_BE4_CLOSURE_REPORT.md)

## EQ-FI kullanıcı incelemesi

- 4 Aralık 2026 · Codex · EQ-FI `REVIEW_REQUIRED`. Sekiz deprem araştırma yüzeyi canlı EQ-BE1–EQ-BE4 kayıtlarını kullanıyor. Graf ve kaynak SHA-256’ları yerel Graphify kapsam manifestinde, tarayıcı kanıtları `.local/eq-fi-review/` altında. [Teslim raporu](reports/EQ_FI_REPORT.md) · [Kabul matrisi](reports/EQ_FI_ACCEPTANCE_MATRIX.md)
- Kalıcı PostGIS ve `eq_be4_advanced_scientific` korunur. Kullanıcı incelemesi frontend 3021, API 18087 ve PostGIS 55439. Üretim Edge regresyonu ve yeni canlı kontroller, TypeScript/ESLint, Vitest, Security ve Axe sonuçları rapordadır. Frontend’de Atlas MVT ve ESHM20 PNG istekleri yalnız doğrulanmış yerel karo yollarını kullanır.
- Kullanıcı incelemesinde Atlas yoğunluk/MVT/3B, artçı eğitim/ortak belirsizlik penceresi, ESHM20 raster/hücre ve kaynak bağlarının açıklığı önceliklidir. Bilimsel bağımsız doğrulama, gerçek ekran okuyucu ve fiziksel mobil cihaz kontrolü ayrı kalır. EQ-9 `NOT_STARTED`. Main merge ve public deployment uygulanmadı.

## EQ-FI kapanışı ve EQ-9 başlangıç onayı

- 4 Aralık 2026 · Codex · Kullanıcı EQ-FI görsel teslimini kabul etti ve EQ-9 hazırlığını başlattı. EQ-FI **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. [Kapanış](reports/EQ_FI_CLOSURE_REPORT.md)

## EQ-9 nihai kabul hazırlığı

- 4 Aralık 2026 · Codex · **EQ-9 REVIEW_REQUIRED**, yerel deprem araştırma modülü **READY_FOR_FINAL_ACCEPTANCE**. Bilimsel dondurma korunuyor. 9/9 hedefli Edge, ayrı Ana Harita gidiş-dönüşü, 82 canlı GET ve 34/34 tablo ile 17/17 içerik özeti doğrulandı. [Nihai rapor](reports/EQ_9_REPORT.md) · [Kabul matrisi](reports/EQ_9_ACCEPTANCE_MATRIX.md)
- Yerel inceleme frontend 3021 ve API 18087 üzerinde çalışır. EQ-FI erişilebilirlik ve performans sınırları sürer. Bağımsız bilimsel doğrulama, ekran okuyucu ve fiziksel cihaz kontrolü NOT_RUN. Main merge ve dış yayın yetkisi ayrı. Wildfire entegrasyon adımları ve salt okunur dal incelemesi [platform devrinde](earthquake/EARTHQUAKE_FINAL_PLATFORM_INTEGRATION_HANDOFF.md).

## EQ-9 nihai kabulü ve modül dondurma

- 4 Aralık 2026 · Codex · Kullanıcının EQ-9 nihai kabulü kaydedildi. **EQ-9 ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**, deprem geliştirmesi `FROZEN`, yerel modül `LOCAL_RESEARCH_READY`. Kabul edilen ürün `8df260d`. [Kapanış raporu](reports/EQ_9_CLOSURE_REPORT.md)
- Bilimsel kod, frontend, migration, arşiv ve kalıcı volume korunur. Açık yayın `NOT_AUTHORIZED`, main birleşimi `NOT_PERFORMED`. Wildfire geçişi `WAITING_FOR_WILDFIRE_COMPLETION`. [Platform devri](earthquake/EARTHQUAKE_FINAL_PLATFORM_INTEGRATION_HANDOFF.md)
