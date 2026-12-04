# AFET360 — MapLibre Sayısal Sismik Tehlike Tile Sözleşmesi (EQ-BE4)

- **Uç Noktalar (Salt-Okunur `GET`):**
  - `GET /api/v1/earthquakes/hazard/rasters/{raster_id}/tilejson`
  - `GET /api/v1/earthquakes/hazard/rasters/{raster_id}/tiles/{z}/{x}/{y}.png`
- **Kaynak:** Doğrulanmış **`8`** yerli `0.1°` `EPSG:4326` ESHM20 COG (`PGA` & `SA[0.20s]` × `475`/`2475` yıl × Ege & Muğla Offshore).

## 1. Teknik & Güvenlik Sözleşmesi (`hazard_tiles.py`)

- **Projeksiyon & Örnekleme:** Yalnızca görselleştirme için `EPSG:3857` `256×256` RGBA PNG; `Resampling.nearest` ile `0.1°` yerli bilimsel hücre sınırları korunur (yapay alt-ızgara hassasiyeti uydurulmaz).
- **NoData Şeffaflığı:** `NoData (-9999.0)` ve `NaN` hücreleri **`RGBA(0,0,0,0)`** (%100 şeffaf) boyanır — asla düşük tehlike rengiyle doldurulmaz.
- **Zoom & Boyut Koruması:** `4 <= z <= 11`, geçersiz `z/x/y` → `HTTP 422`, eksik raster → `HTTP 404`, path traversal → `HTTP 403`, karo boyutu tavanı `<= 256 KiB`.
- **Başlıklar:** `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, `X-AFET360-COG-SHA256`, `X-AFET360-Source-Revision`, `X-AFET360-Tile-Has-Data`, `X-AFET360-Source-License: CC-BY-4.0`.
- **Canlı Benchmark (`127.0.0.1:18087`, Muğla PGA 475 yıl `z=6/36/24`):** `p50 = 19.61 ms`, `max = 44.38 ms`, **`1.707` bayt**.
- **Bilimsel Sınır:** Referans kaya (`Vs30=800 m/s`) PSHA görselleştirmesidir; gözlenmiş sarsıntı, bina riski veya resmî erken uyarı değildir.
