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
- **Sonraki aşama:** Phase 3C Frontend (**NOT_STARTED** — Codex kullanım limiti yenilendiğinde [TERRAIN_FRONTEND_HANDOFF.md](TERRAIN_FRONTEND_HANDOFF.md) üzerinden yürütülecek). Phase 3 genel: `IN_PROGRESS`. Phase 4: `NOT_STARTED`.
