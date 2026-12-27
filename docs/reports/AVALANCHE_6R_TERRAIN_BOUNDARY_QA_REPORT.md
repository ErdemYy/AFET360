# AFET360 — AVALANCHE-6R DEM Yönlendirme, Sonlanma ve Sınır QA Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6r.runout_modeling.v2`

## 1. Sıkı Aşağı Yönlü D8 ve 6 Sonlanma Statüsü

AV-6 (`v1`) kodundaki gizli `-0,05` (~`-2,86°`) yokuş yukarı eğim toleransı tamamen kaldırılmıştır (`uphill_tolerance_allowed = false`). Herhangi bir adımda en iyi komşu eğimi `< 0,0` ise güzergâh derhâl `LOCAL_TERRAIN_MINIMUM` ile sonlanır.

| Sonlanma Statüsü | Fiziksel Durma? | Gerçek 643 Güzergâh Sayısı |
| --- | --- | ---: |
| `TRAVEL_ANGLE_THRESHOLD_REACHED` | Evet (geometrik eşik) | **`376`** |
| `LOCAL_TERRAIN_MINIMUM` | Evet (yerel çukur / karşı eğim) | **`267`** |
| `FLAT_TERRAIN_LIMIT` | Evet (`>= 5` düz adım) | **`0`** |
| `BOUNDARY_CENSORED` | Hayır (kenar sansürü) | **`0`** |
| `INSUFFICIENT_TERRAIN_SUPPORT` | Hayır (eksik DEM / NaN) | **`0`** |
| `MAX_STEPS_REACHED` | Hayır (adım limiti kesmesi) | **`0`** |

- Maksimum adım sınırına ulaşan senaryolar `MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION` olarak işaretlenir (`test_av6r_strict_downhill_terminations_missing_neighbors_and_boundaries` ile kanıtlandı).
- Eksik (NaN) DEM komşusuyla karşılaşılan her adımda `missing_neighbor_uncertainty = true` ve `missing_neighbor_steps_count` kaydedilir (gerçek 643 güzergâhta `0` eksik komşu).

## 2. AOI Sınırı, Hesaplama Penceresi ve DEM Pafta Devamlılığı

- Hesaplama penceresi tamponu `0,03°` → **`0,06°`** (~6,6 km) genişletilmiş ve mevcut 19 DEM paftasında komşu pafta mevcutsa `rasterio.merge` ile kesintisiz pafta devamlılığı sağlanmıştır (`0 B` yeni DEM transferi).
- **Gerçek Pilot AOI vs Hesaplama Penceresi vs DEM Arşiv Sınırı Ayrımı:**
  - Pilot AOI sınırını geçen güzergâh (`crossed_pilot_aoi_boundary`): **`90 / 643`** (tamponlanmış DEM içinde kesintisiz devam etmiştir).
  - Hesaplama penceresi sınırına çarpan (`hit_compute_window_boundary`): **`0`** (AV-6 V1'de `1`).
  - DEM pafta arşiv kenarına çarpan (`hit_dem_tile_boundary`): **`0`**.
  - PRA başlangıç poligonu ayrımı korundu: **`535`** tam iç PRA + **`108`** AOI sınır duyarlılığı PRA (`643` toplam).

## 3. PRA Başlangıç Pikseli ve Hakkari Çoklu Tohum Duyarlılığı

- `643 / 643` PRA poligonunda başlangıç pikseli `HIGHEST_VALID_INTERIOR_PIXEL` ile seçildi (`0` representative-point fallback).
- `single_seed_represents_full_pra_polygon = false` bayrağı her güzergâhta zorunludur.
- **`hakkari_cilo` (25 PRA, `ANGLE_24_RESEARCH`) Çoklu Tohum Duyarlılığı:**
  - Medyan-kot başlangıç pikseli / en yüksek piksel zarf alanı medyan oranı: **`0,5574`**
  - Sentroide en yakın piksel / en yüksek piksel zarf alanı medyan oranı: **`0,6721`**
  - Bu sonuç, tek bir en yüksek pikselden üretilen D8 güzergâhının tüm PRA poligonunu fiziksel olarak temsil etmediğini nicel olarak kanıtlar.
