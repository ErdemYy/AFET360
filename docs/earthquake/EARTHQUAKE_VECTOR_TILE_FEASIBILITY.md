# AFET360 — PostGIS Vector Tile (MVT) Fizibilitesi ve Yerel Uygulaması (EQ-BE4)

- **Durum:** **`IMPLEMENTED_LOCAL_RESEARCH_ONLY`**
- **PostGIS Yeteneği:** PostgreSQL `17.11` / PostGIS `3.6.4` (`LIBPROTOBUF=1.5.1`, `WAGYU=0.5.0`) yerel `ST_AsMVT` ve `ST_AsMVTGeom` fonksiyonlarını destekler.
- **Uç Nokta:** `GET /api/v1/earthquakes/canonical-events/tiles/{z}/{x}/{y}.mvt`

## 1. Güvenlik, Haklar ve Zoom Kısıtları

- **ISC Hak Kapısı:** ISC katkılı kanonik kayıtlar kamuya açık vector tile olarak sunulamaz; başlıklar **`Cache-Control: private, no-store`** ve **`X-AFET360-Source-Scope: LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`** zorlar.
- **Zoom-Bağımlı Özellik Tavanı:** `4 <= z <= 14` (`z < 4` veya `z > 14` → `HTTP 422`); `z <= 6` → `500` özellik, `7 <= z <= 9` → `1.500` özellik, `z >= 10` → `3.000` özellik (en yüksek büyüklük öncelikli; düşük zoom'da tam katalog sayımı için `/canonical-events/density` kullanılmalıdır).
- **Zaman Aşımı:** `SET LOCAL statement_timeout = '8000ms'`, salt-okunur `afet360_app` rolü.

## 2. Canlı Benchmark (`127.0.0.1:18087`, `eq4-mugla-offshore-lowmag-v2`)

| Karo (`z/x/y`) | Özellik Tavanı | Boyut (Bayt) | `p50` | `max` |
| --- | ---: | ---: | ---: | ---: |
| `z=6/36/24` | `500` | `51.628 B` | **`65.08 ms`** | `99.65 ms` |
| `z=8/148/99` | `1.500` | `149.865 B` | **`48.06 ms`** | `53.16 ms` |
