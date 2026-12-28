# AFET360 — Sayısal Sismik Tehlike Raster / COG Protokolü (EQ-BE3)

- **Kaynak Izgara:** ESHM20 düzenli `0.1° × 0.1°` WGS84 (`EPSG:4326`, ~`9–11 km` yerli çözünürlük).
- **Kural:** Yerli çözünürlük yapay olarak yükseltilmez (no upsampling); PDF/görsel harita renklerinden sayısal raster üretilmez.

## 1. AOI Kırpımı ve NoData Semantiği

- Yalnızca onaylı araştırma AOI'leri kullanılır: `eq-aoi-aegean-v1` (`[25.0, 35.0, 31.5, 40.5]`) ve `eq-aoi-mugla-offshore-v1` (`[26.5, 35.8, 30.2, 38.0]`).
- AOI dışında kalan veya kaynakta boş olan hücreler açık **`NoData = -9999.0`** (`float32`) olarak yazılır.
- **NoData sıfır tehlike değildir:** `/hazard/rasters/{raster_id}/sample` ucu NoData hücreleri için `is_nodata: true, value: null` döner (`0.0` asla döndürülmez).

## 2. COG Teknik Profili (`build_native_hazard_cog`)

- Driver: `GTiff`, `tiled=True` (`64×64`), `compress=DEFLATE`, `predictor=3`, `dtype=float32`, `crs=EPSG:4326`.
- Overviews: `Resampling.nearest` (`[2, 4]`, yalnızca ızgara boyutu yeterliyse — `NONE_NATIVE_GRID_NEAREST_OVERVIEW`).
- Yayınlama: geçici `.tmp.tif` → atomik `replace()`, SHA-256 doğrulaması.
- Güvenlik: Nokta örnekleme (`sample_hazard_cog_windowed`) yalnızca veritabanında kayıtlı `object_ref` değerini izinli kök dizin altında `resolve()` ederek `1×1` pencere (windowed read) okur; path traversal ve keyfî dosya erişimi `HTTP 403` ile reddedilir.

## 3. Mekânsal Yorum Sınırları

Referans kaya (`Vs30 = 800 m/s`) PSHA haritası:
- Gerçek gözlenmiş sarsıntı haritası değildir.
- Gelecek belirli bir depremin yer hareketi haritası değildir.
- Bina hasar tahmini, mahalle risk puanı veya resmî erken uyarı değildir.
