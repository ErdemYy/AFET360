# Phase 3C Backend teslim raporu

**Tarih:** 25 Kasım 2026 · **Ajan:** Google Antigravity · **Kapsam:** Phase 3C.1–3C.4 Backend (DEM edinimi, raster motoru, topografik türevler, 10/5 km grid özellikleri, Terrain API). Phase 3C Frontend (**NOT_STARTED**) ve Phase 4 (**NOT_STARTED**) bu oturumun dışındadır.

## 1. DEM kaynağı, lisans ve Muğla edinimi

- **Ürün:** Copernicus DEM GLO-30 Public (`COP-DEM_GLO-30-DGED`, `GLO-30-Public-COG-v1`), **DSM**, `EPSG:4326`, dikey datum **EGM2008** (`EPSG:3855`), TanDEM-X 2011–2015 edinimleri.
- **Erişim:** Anonim kamu HTTPS (`https://copernicus-dem-30m.s3.amazonaws.com/`), AWS hesabı veya API anahtarı gerekmedi. Resmi `readme.html` ve `tileList.txt` doğrulandı.
- **Gerçek Muğla AOI edinimi:** Onaylı Muğla AOI v1 sınırlarından hesaplanan **6 adet** 1° × 1° pafta (`N36_E027`, `N36_E028`, `N36_E029`, `N37_E027`, `N37_E028`, `N37_E029`) streaming indirildi ve doğrulandı (`175.105.454 B` / `167,0 MiB`).

## 2. Raster işleme, COG doğrulaması ve gerçek Muğla ölçümleri

- **Mosaic:** `10.800 × 7.200` (`EPSG:4326`, `168,8 MB`, `12,85 s`).
- **Projeksiyon & Türevler:** `EPSG:32635`, `30,0 m` piksel boyutu (`7.951 × 5.013`), bilinear yükseklik yeniden örneklemesi, 4 piksel halo tamponu, Horn (1981) pencereli eğim/bakı/hillshade, `PIXEL_CENTER_IN_CLIPPED` AOI maskelemesi (`35,33 s`).
- **COG doğrulaması (4/4 `cog_valid=true`, `issues=[]`, `DEFLATE`, overview `[2, 4, 8, 16, 32]`):**
  - `ELEVATION` (`51,96 MB`, `19.728.136` geçerli piksel): min `-3,258 m`, maks `3.012,471 m`, ortalama `418,423 m`, medyan `213,155 m`, p10 `0,0 m`, p90 `1.156,715 m`.
  - `SLOPE` (`60,97 MB`, `19.728.136` geçerli piksel): min `0,0°`, maks `72,409°`, ortalama `10,702°`, medyan `8,305°`, p90 `26,737°`.
  - `ASPECT` (`60,52 MB`, `13.800.044` yönlü piksel; `5.928.092` düz/deniz pikseli `ASPECT_NODATA` olarak ayrıldı, overview `NEAREST`).
  - `HILLSHADE` (`16,14 MB`, `uint8 1..255`, `0=NoData`, azimuth `315°`, altitude `45°`, `z=1`).
- **Çevrimdışı yeniden üretim:** `scripts.terrain run-all --offline` (`57,48 s`) sonucunda 4 COG'un hem `file_sha256` hem `content_sha256` değerleri birebir eşleşti; veritabanı `idempotent_replay=true` döndü.

## 3. Grid topografik özetleri, API ve kaynak kullanımı

- **10 km primary (229/229 `AVAILABLE`, `3,31 s`):** Hücre ortalama yüksekliği `0,0 m` – `2.550,121 m`, maks. ortalama eğim `27,264°`.
- **5 km sensitivity (813/813 `AVAILABLE`, `5,04 s`):** Hücre ortalama yüksekliği `-0,344 m` – `2.603,201 m`, maks. ortalama eğim `29,404°`.
- **Parent-child tutarlılığı (229 ebeveyn):** `max_pixel_count_delta = 0`, maks. ağırlıklı ortalama yükseklik farkı `0,000078 m`.
- **Terrain API gecikmeleri (gerçek Muğla verisi):** `/datasets` `6,40 ms`, `/grids/{10km}/summaries` `7,67 ms`, `/assets` `9,57 ms`, `/sample` (bilinear) `20,70 ms`, `/status` `50,10 ms`.
- **Disk ve bellek:** Toplam `.local/terrain/` kullanımı `364,7 MB` (üst sınır `20 GiB`), geçici tepe `257,0 MB`, Python `tracemalloc` tepe `3,27 GiB` (üst sınır `15 GiB`).

## 4. Veri bütünlüğü, frontend freeze ve migration

- **Migration:** `0010_terrain_raster_foundation` (ön yedek `.local/phase-3c-backend/pre-0010-backup.dump` alındı, mevcut DB kimliği korundu, sıfır şema drift).
- **Önceki bilimsel veriler:** 229/813 grid, 576 (288×2) mekânsal ilişki, 1.314 canlı meteoroloji, 139 gözlem (138 VIIRS + 1 USGS), 0 tahmin, 0 negatif etiket birebir korundu; yalnızca +1 `SourceRevision` ve +1 `ProvenanceRecord` (Copernicus DEM) eklendi.
- **Frontend freeze:** `apps/web/` altındaki **38/38** dosya başlangıç SHA-256 manifestiyle birebir eşleşti (`0` değişiklik).

[80 maddelik kabul matrisi](PHASE_3C_BACKEND_ACCEPTANCE.md) · [Muğla QA özeti](../qa/phase-3c-backend/mugla-verification-summary.json) · [Codex handoff](../TERRAIN_FRONTEND_HANDOFF.md)
