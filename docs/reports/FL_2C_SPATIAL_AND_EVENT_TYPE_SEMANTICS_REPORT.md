# AFET360 — FL-2C Mekânsal Hassasiyet, Geometri Rolü, Havza/İl İlişkileri ve Olay Türü Semantiği Raporu

- **Faz:** FL-2C
- **İşleme Revizyonu:** `FL-2C-v1`
- **Tarih:** 2026-12-15

---

## 1. Mekânsal Hassasiyet ve Geometri Rolü Ayrımı

| Kaynak | Kayıt Sayısı | FL-2B (Eski — Hatalı) | FL-2C `spatial_precision` | FL-2C `geometry_role` |
|---|---|---|---|---|
| `dfo_global_flood_records_2026` | 61 | `BASIN_AREA` | **`COARSE_REGION`** | **`COARSE_REGION_POLYGON`** |
| `cems_rapid_mapping` | 2 | `APPROXIMATE_POINT` (rol yok) | **`APPROXIMATE_POINT`** | **`ACTIVATION_CENTROID`** |
| **Toplam** | **63** | `61 BASIN_AREA / 2 APPROXIMATE_POINT` | **`61 COARSE_REGION / 2 APPROXIMATE_POINT`** | **`61 COARSE_REGION_POLYGON / 2 ACTIVATION_CENTROID`** |

- **`EXACT_POINT = 0`**, **`EXACT_POLYGON = 0`**, **`BASIN_AREA = 0`**.
- DFO'nun geniş çokgenleri (`MultiPolygon`) doğrulanmış havza sınırı veya taşkın ayak izi değildir; `COARSE_REGION` sınıfına alınmıştır.
- CEMS aktivasyon centroid'leri (`EMSR364`, `EMSR277`) taşkın ayak izi (`VERIFIED_FLOOD_FOOTPRINT`) değildir; `ACTIVATION_CENTROID` olarak etiketlenmiştir.
- Ham geometriler silinmemiş veya değiştirilmemiştir; `0014_flood_fl2c_semantics` migration'ı ile additive `geometry_role` sütunu ve güncellenmiş `spatial_precision` CHECK kısıtı eklenmiştir.

---

## 2. Resmî Havza ve İl İlişkileri Düzeltmesi

### Resmî 25 SYGM Havzası
- FL-1'de SYGM 25 resmî nehir havzasının dijital poligonları **`NOT_AVAILABLE`** durumundadır.
- Önceki FL-2B betiğinde `assign_nearest_official_basin()` ile en yakın merkez noktası atanarak *"19/25 resmî havza temsili"* raporlanmıştı. Bu **bilimsel olarak geçersiz** atama FL-2C ile kaldırılmıştır:
  - `authoritative_official_basins_assigned = 0` (`official_basin_codes = []` / veritabanında `NULL`).
  - Alternatif hidrolojik eşleşmeler yalnızca **`HYDROBASINS_L6_CANDIDATE_INTERSECTION`** (`63` aday kesişim) olarak etiketlenir.

### İl İlişkileri
- 61 geniş DFO çokgeninin 81 il ile kesişmesi, 81 ilin tamamında fiziksel taşkın yaşandığının kanıtı değildir.
- FL-2C bu ilişkileri açıkça ayırır:
  - `candidate_provinces_intersected = 81` (`COARSE_REGION_INTERSECTION_CANDIDATE` + `ACTIVATION_CENTROID_INTERSECTION_CANDIDATE`, `confidence = LOW`).
  - `verified_affected_provinces = 0`.

---

## 3. Tetikleyici Neden (`MainCause`) ≠ Gözlenmiş Taşkın Alt Türü (`event_type`)

Önceki FL-2B akışında DFO `MainCause` metni otomatik olarak `39 RIVERINE_FLOOD / 24 FLASH_FLOOD` olarak sınıflandırılmış, CEMS genel `"Flood"` kategorisi ise `RIVERINE_FLOOD` varsayılmıştı.

FL-2C'de bu varsayımlar kaldırılmıştır:
- Ham `MainCause` değeri **`trigger_cause_raw`** alanında eksiksiz korunur:
  - `Heavy rain`: 32
  - `Torrential rain`: 24
  - `Rain and snowmelt`: 3
  - `Snowmelt`: 1
  - `Monsoonal rain`: 1
- Açık taşkın alt türü kanıtı olmadığından tüm **63/63** kaynak kaydı için:
  - **`event_type = UNKNOWN`**
  - `classification_basis`: DFO için `TRIGGER_CAUSE_ONLY_NOT_OBSERVED_SUBTYPE`, CEMS için `CEMS_GENERIC_FLOOD_CATEGORY_NO_SUBTYPE`
  - `classification_confidence = UNKNOWN`
- `UNKNOWN` oranının %100'e yükselmesi bilimsel başarısızlık değil, doğrulanmamış kesinlik üretiminin engellenmesidir.
