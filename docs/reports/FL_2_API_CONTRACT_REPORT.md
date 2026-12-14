# AFET360 — FL-2 Tarihsel Olay API ve Frontend Sözleşme Raporu

**Tarih:** 14 Aralık 2026  
**Modül:** `apps/api/afet360_api/flood/event_routes.py` (bağlı olduğu router: `/api/v1/flood/*`)  
**Frontend Değişikliği:** `0` dosya (`apps/web/` dondurulmuş olarak korundu; aşağıda Codex frontend entegrasyonu için API sözleşmesi sunulmuştur).

---

## 1. PostGIS Tabanlı API Uç Noktaları

| Uç Nokta | Yöntem | Filtre / Parametreler | Çıktı | Not |
| --- | --- | --- | --- | --- |
| `/api/v1/flood/events` | GET | `start_date`, `end_date`, `province_id`, `basin_id`, `river_id`, `event_type`, `verification_status`, `source_id`, `severity`, `bbox`, `limit<=200`, `offset` | `FloodEnvelope` | Yalnız `is_production=TRUE AND is_synthetic=FALSE` |
| `/api/v1/flood/events/statistics` | GET | — | `FloodEnvelope` | `total_real_events`, `synthetic_records_excluded`, tür/doğrulama/hassasiyet kırılımları |
| `/api/v1/flood/events/geojson` | GET | `bbox`, `event_type`, `verification_status`, `limit<=200`, `offset` | `application/geo+json` (`FeatureCollection`) | Her feature üzerinde `spatial_precision` zorunlu |
| `/api/v1/flood/events/{event_id}` | GET | `id` veya `event_uid` | `FloodEnvelope` | İl, havza (`OFFICIAL_METADATA_ONLY` vs `ALTERNATIVE_GEOMETRY_AVAILABLE`) ve akarsu bağları dahil |
| `/api/v1/flood/events/{event_id}/sources` | GET | `id` veya `event_uid` | `FloodEnvelope` | Kaynak metadata + kanıt kayıtları (telif güvenli) |
| `/api/v1/flood/events/{event_id}/impacts` | GET | `id` veya `event_uid` | `FloodEnvelope` | `NULL` vs `explicit_zero_confirmed=true` korunur |
| `/api/v1/flood/events/{event_id}/geometry` | GET | `id` veya `event_uid` | `application/geo+json` (`Feature`) | Geometri yoksa `geometry: null` + `spatial_precision` |
| `/api/v1/flood/sources` | GET | `category`, `ingestion_status`, `limit<=200`, `offset` | `FloodEnvelope` | PostGIS `flood.flood_data_sources` sicili |
| `/api/v1/flood/data-quality` | GET | — | `FloodEnvelope` | `Q01`–`Q10` özetleri + mükerrerlik karar sayıları |

---

## 2. Gelecek Frontend (Codex) Görselleştirme Sözleşmesi

- **Harita Sembol Ayrımı (Zorunlu):**
  - `EXACT_POLYGON`: Yarı saydam taşkın izi dolgu + kesin sınır çizgisi (uydu/saha izi).
  - `EXACT_POINT`: Kesin konum işareti + doğrulama rozeti.
  - `ADMIN_AREA` / `BASIN_AREA`: **Asla kesin taşkın poligonu gibi çizilmez**; il/havza düzeyinde taralı/kesikli idari vurgu veya liste rozeti ile gösterilir.
  - `APPROXIMATE_POINT`: Belirsizlik çemberi (`location_uncertainty_m`) ile kesikli daire.
- **Zaman Çizelgesi & Rozetler:** `time_precision` (`DAY`, `MONTH`, `YEAR`, `DATE_RANGE`, `UNKNOWN`) kullanıcıya açıkça gösterilir; `DAY` hassasiyetindeki olay saatlik grafik noktası gibi gösterilmez.
- **Boş Katalog Durumu:** `total_real_events == 0` iken arayüz *"Henüz onaylı tarihsel taşkın veri seti aktarılmadı"* bilgisini gösterir; sahte/örnek kayıt üretmez.
