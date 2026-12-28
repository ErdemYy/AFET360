# AFET360 — FL-3R Mekânsal Hassasiyet-Duyarlı Analiz ve Kaba Bölge Betimleyici Özet Raporu

- **Faz:** FL-3R (Precision-Aware Spatiotemporal Analysis & Model Readiness Correction)
- **Dal / PR:** `antigravity/flood-fl3-analysis-modeling` (Draft PR #12 — OPEN / DRAFT, merge edilmedi)
- **İşleme Revizyonu:** `FL-3R-v1` (girdi: `FL-2C-v1`, taşınabilir `--input` parametresiyle çalıştırıldı)
- **Tarih:** 2026-12-15

---

## 1. Eski 7 Küme Sonucunun Geçersiz Kılınması (`SUPERSEDED`)

Önceki FL-3 analizinde üretilen **7 küme / 57 kümelenmiş kayıt / 6 gürültü (`eps_km=120`, `min_samples=3`)** çıktısı, 61 geniş DFO bölgesel çokgeninin (`COARSE_REGION`) `ST_PointOnSurface` ile temsili noktalara dönüştürülmesine dayanıyordu.

> **Resmî Statü:** `SUPERSEDED — COARSE REPRESENTATIVE POINT ARTIFACT`  
> Bu çıktı fiziksel taşkın sıcak noktası (hotspot) veya merkez noktası olarak sunulamaz; aktif analiz ve API yüzeylerinden kaldırılmıştır.

---

## 2. Hassasiyet-Duyarlı Nokta Kümeleme (`HAVERSINE_DBSCAN_PRECISION_AWARE`)

Kurallar:
- `EXACT_POINT` ve `APPROXIMATE_POINT` kohortları birbirinden kesin olarak ayrılır, asla karıştırılmaz.
- `COARSE_REGION`, `BASIN_AREA`, `ADMIN_AREA`, `EXACT_POLYGON`, `ACTIVATION_AOI` ve eksik/`UNKNOWN` hassasiyetli kayıtlar nokta kümelemesinden fail-closed dışlanır.
- `ST_PointOnSurface` veya centroid dönüşümü mekânsal hassasiyet sınıfını yükseltmez.
- `min_samples = 3` eşiği yapay olarak düşürülmez.

| Kohort / Metrik | `EXACT_POINT` Kohortu | `APPROXIMATE_POINT` Kohortu | Genel Sonuç |
|---|---|---|---|
| `eligible_count` | **0** | **2** (`EMSR364`, `EMSR277`) | **2** (karıştırılmaz) |
| `excluded_count` | **63** (`61` `COARSE_REGION_POLYGON`, `2` `APPROXIMATE_POINT`) | **61** (`COARSE_REGION_POLYGON`) | **61** kaba geometri dışlandı |
| `min_samples` | `3` | `3` | `3` |
| `analysis_status` | **`CLUSTERING_NOT_RUN`** | **`CLUSTERING_NOT_RUN`** | **`CLUSTERING_NOT_RUN`** |
| `status_reason` | **`INSUFFICIENT_PRECISE_LOCATIONS`** | **`INSUFFICIENT_PRECISE_LOCATIONS`** | **`INSUFFICIENT_PRECISE_LOCATIONS`** |
| `cluster_count` | **0** | **0** | **0** |

---

## 3. Kaba Bölge Betimleyici Özeti (`SOURCE_LEVEL_COARSE_REGION_DESCRIPTIVE_ONLY`)

- `eligible_count = 61` (`COARSE_REGION`), `excluded_count = 2` (`NON_COARSE_PRECISION_APPROXIMATE_POINT`).
- Aday il kesişimleri (`COARSE_REGION_INTERSECTION_CANDIDATE`): `81` farklı aday il, **`verified_affected_provinces = 0`**.
- Alternatif havza kesişimleri (`HYDROBASINS_L6_CANDIDATE_INTERSECTION`): `136` farklı HydroBASINS L6 adayı, **`authoritative_official_basins_assigned = 0`** (SYGM 25 resmî havza poligonu `NOT_AVAILABLE`).
- **Yasaklı Yorumlar:** `actual_flood_hotspot`, `physical_flood_center`, `verified_affected_province`, `flood_probability`, `forecast`, `flood_depth`, `return_period`.
