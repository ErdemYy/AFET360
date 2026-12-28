# AFET360 — Heyelan Modülü Ulusal Coğrafi API Sözleşmesi (LS-1)

**Sürüm:** `landslide-ls0.v1` (LS-0 + LS-1 eklemeli) · **Tarih:** 15 Aralık 2026  
**Güvenlik ve Bilimsel Kurallar:** Tüm uç noktalar salt okunurdur (`GET`). `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`, `research_only=true` değişmezdir. Veritabanı veya doğrulanmış geometri mevcut değilse canlı veri uydurulmaz; dürüst `NOT_AVAILABLE` / `METADATA_ONLY` zarfı döndürülür.

## 1. LS-0 Korunan Uç Noktalar (6)
- `GET /api/v1/landslide/capabilities`
- `GET /api/v1/landslide/sources`
- `GET /api/v1/landslide/taxonomy`
- `GET /api/v1/landslide/scientific-readiness`
- `GET /api/v1/landslide/geography/overview`
- `GET /api/v1/landslide/model-status`

## 2. LS-1 Ulusal Coğrafi Uç Noktalar (8)

| Uç Nokta | Parametreler & Limitler | Yanıt Özeti | Boş / Erişilemez Durum |
| --- | --- | --- | --- |
| `GET /api/v1/landslide/geography/provinces` | `region`, `utm_zone`, `bbox` (`max_lon<=30°`, `max_lat<=15°`), `limit` (`1..100`), `offset` (`0..81`) | 81 il ulusal referans sicili (plaka, ISO, bölge, UTM/TUREF zonu, bbox, WGS84 geodezik alan km², pilot rolü) | Eşleşme yoksa `record_count: 0` |
| `GET /api/v1/landslide/geography/provinces/{province_id}` | `TR-01`..`TR-81`, `01`..`81` veya `TR-PROV-XX` | Tekil il detayı (`CC BY-SA 2.0`, `NON_AUTHORITATIVE_OPEN`) | Geçersiz kod → `404` |
| `GET /api/v1/landslide/geography/provinces/{province_id}/geometry` | `province_id` | PostGIS doldurulduğunda il geometrisi; LS-1 salt metadata modunda bbox + beklenen SHA-256 | `capability_state: NOT_AVAILABLE`, `geometry_available: false` (geometri uydurulmaz) |
| `GET /api/v1/landslide/geography/coverage` | — | 81 il toplam geodezik alan, bölge/UTM dağılımı, read-only yeniden kullanılan artifact SHA-256 özetleri, litoloji/SoilGrids sınırları | `capability_state: PARTIAL` |
| `GET /api/v1/landslide/geography/pilot-areas` | — | Onaylı LS-1 bilimsel çalışma planı (Doğu Karadeniz, DAFZ, Batı Karadeniz holdout), yeniden üretilebilir puanlama ağırlıkları (`boundaries_frozen: false`) | `capability_state: RESEARCH_ONLY` |
| `GET /api/v1/landslide/geography/crs-zones` | — | `EPSG:4326`, `EPSG:3035`, `TR-LAEA`, UTM 35N–38N, TUREF TM zonları + canlı `pyproj` geodezik alan hata karşılaştırması | `capability_state: AVAILABLE` |
| `GET /api/v1/landslide/geography/crosswalk` | `province_id` (opsiyonel) | İl ↔ HydroBASINS L6 alternatif havza bağlantısı (WWF akademik lisans uyarılı) | PostGIS boşsa `capability_state: NOT_AVAILABLE`, `links: []` |
| `GET /api/v1/landslide/map/layers` | — | Codex `/landslide/atlas` için 5 kanonik katman tanımı, lisans, atıf ve bilimsel uyarılar | `capability_state: RESEARCH_ONLY` |

## 3. Hata ve Koruma Sınırları
- Geçersiz veya aşırı büyük `bbox`, `limit > 100`, `offset < 0` → `422` (`{"detail": "Invalid request"}`).
- İstek gövdesi gönderimi → `413` (`Request body not allowed`).
- Bilinmeyen `province_id` → `404`.
