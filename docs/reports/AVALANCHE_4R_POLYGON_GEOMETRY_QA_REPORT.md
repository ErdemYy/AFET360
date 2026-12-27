# AFET360 — AVALANCHE-4R Poligon Geometrisi ve Sınır Kalite Güvence Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Dışbükey Zarf (`convex_hull`) Kaldırılması ve Kesin Raster Poligonizasyonu

AV-4 aşamasında `400` pikselden büyük bağlı bileşenler için kullanılan `MultiPoint(...).convex_hull` yaklaşımı **`pra_engine.py` içinden tamamen kaldırılmıştır**. AV-4R sürümünde tüm bağlı bileşenler büyüklüğünden bağımsız olarak GDAL/C tabanlı `rasterio.features.shapes(..., connectivity=8)` ile **kesin raster poligonizasyonundan** geçirilmektedir:

- `convex_hull_used_count = 0` (`643 / 643` poligon kesin raster poligonizasyonu).
- Aday olmayan iç boşluklar ve delikler korunur: **`117` poligonda toplam `2.602` iç delik (`interior_hole_count`)** korunmuştur.
- Konkav geometriler, çok parçalı (`MultiPolygon`) yapılar, hücre sınırları ve `EPSG:4326` CRS korunmuştur; tüm geometriler `geometry_valid = true`.
- Önceki AV-4 `114` poligon ve `artifacts/pilots/` arşivi silinmeden korunmuş, yeni revizyon `artifacts/v2r/pilots/` altında üretilmiştir.

## 2. Alan Türlerinin Ayrımı ve Piksel–Poligon Tutarlılığı

| Metrik (6 Öncelikli Dağlık Pilot Toplamı) | AV-4 (Önce) | AV-4R (Sonra) |
| --- | ---: | ---: |
| Poligonizasyon Yöntemi | `<=400 px union / >400 px convex_hull` | `EXACT_RASTER_POLYGONIZATION_RASTERIO_SHAPES` |
| Toplam Bağlı Bileşen (`total_component_count`) | Raporlanmamıştı | **2.151** |
| Alan Eşiği Uygun (`>= 10.000 m²`) | Raporlanmamıştı | **643** |
| Kaydedilen (`persisted_component_count`) | 114 | **643** |
| Kırpılan (`truncated_component_count`) | Raporlanmamıştı | **0** (`retained_area_fraction = 1,0`) |
| Planimetrik Piksel-Maske Alanı (km²) | 516,6868 | **233,3004** |
| Poligon Geodezik Alanı (WGS84, km²) | Hesaplanmamıştı | **233,3564** |
| Maks. Piksel vs Poligon Alan Farkı (%) | — | **`0,143%`** |
| 3B Yüzey Alanı (`planimetric / cos(slope)`, km²) | 596,4132 | **290,0559** |

## 3. Pilot AOI Sınırı ile DEM Pafta Sınırı Ayrımı

| Pilot Bölgesi | Toplam Bileşen | Uygun & Kaydedilen | Kırpılan | Pilot AOI Sınırına Değen | DEM Pafta Sınırına Değen | Uzlaştırma Statüsü |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `van_bahcesaray` (`N38E042`) | 533 | 150 | 0 | 31 | 0 | `RECONCILIATION_PENDING` (31 AOI sınırı) |
| `bayburt_uzengili` (`N40E040`) | 557 | 196 | 0 | 25 | 0 | `RECONCILIATION_PENDING` (25 AOI sınırı) |
| `rize_kackar` (`N40E041`) | 218 | 52 | 0 | 16 | 0 | `RECONCILIATION_PENDING` (16 AOI sınırı) |
| `erzurum_palandoken` (`N39E041`) | 433 | 139 | 0 | 6 | 0 | `RECONCILIATION_PENDING` (6 AOI sınırı) |
| `hakkari_cilo` (`N37E043`) | 102 | 25 | 0 | 11 | 0 | `RECONCILIATION_PENDING` (11 AOI sınırı) |
| `toroslar_aladaglar` (`N37E035`, Senaryo D) | 308 | 81 | 0 | 19 | 0 | `RECONCILIATION_PENDING` (19 AOI sınırı) |
| **Toplam** | **2.151** | **643** | **0** | **108** | **0** | **108 kesilmiş / 535 iç bütün** |

Pilot penceresine değen `108` poligon `touches_pilot_aoi_boundary = true`, `touches_dem_tile_boundary = false`, `geometry_is_spatially_truncated = true` ve `TRUNCATED_AT_PILOT_AOI_BOUNDARY_RECONCILIATION_PENDING` olarak işaretlenmiştir; tam fiziksel başlangıç alanı olarak sunulmamaktadır.
