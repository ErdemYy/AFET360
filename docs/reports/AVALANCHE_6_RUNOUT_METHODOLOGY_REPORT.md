# AFET360 — AVALANCHE-6 Çığ Yayılım Modellemesi Metodoloji Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6.runout_modeling.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yedi Ayrı Bilimsel Ürün Ayrımı

| # | Ürün | AV-6 Durumu | Bilimsel Sınır |
| --- | --- | --- | --- |
| 1 | `POTENTIAL_RELEASE_AREA` (PRA) | Girdi (`643` AV-4R poligonu: `535` iç + `108` AOI-sınır) | Aday başlangıç bölgesi; tarihsel olay değildir |
| 2 | `POTENTIAL_AVALANCHE_TRACK` | Üretildi (`643` D8 DEM güzergâhı) | Topoğrafik akış hattı; fiziksel hız/basınç içermez |
| 3 | `POTENTIAL_RUNOUT_ENVELOPE` | Üretildi (`2.572` senaryo koridoru) | Kalibre edilmemiş geometrik ulaşım zarfı |
| 4 | `RESEARCH_DEPOSITION_SCENARIO` | Üretildi (`< 15°` alt eğim uzunluğu) | Kalibre edilmemiş geometrik yavaşlama kesiti |
| 5 | `OBSERVED_AVALANCHE_FOOTPRINT` | **`NOT_AVAILABLE` (`0/11`)** | Gerçek kanıt olmadan üretilmez |
| 6 | `VALIDATED_DYNAMIC_SIMULATION` | **`DYNAMIC_SOLVER_NOT_RUN`** | Sahte hız, derinlik, basınç üretilmez |
| 7 | `OFFICIAL_AVALANCHE_HAZARD_ZONE` | **`PROHIBITED` (`false`)** | Resmî tehlike zonu veya tahliye sınırı değildir |

## 2. Başlangıç Alanı Bütünlüğü ve Sınır Sansürleme

- Tüm `643` PRA poligonunun geometri SHA-256, DEM revizyonu, geometri geçerliliği (`643/643` geçerli), geodezik alan, eğim, yükseklik ve sınır durumu doğrulanmıştır.
- AOI sınırına temas eden **`108` kısmi PRA poligonu** eksiksiz başlangıç bölgesi kabul edilmemiş; `BOUNDARY_CENSORED_SENSITIVITY_ONLY` grubunda `535` tam iç PRA poligonundan (`COMPLETE_INTERIOR_PRA_ELIGIBLE`) ayrı raporlanmıştır.

## 3. Sabit Sınırlar ve Değişmez Statüler

`REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `forecast_active=false` · `official_avalanche_warning=false` · `operational_avalanche_forecast=false` · `official_avalanche_hazard_zone=false` · `validated_runout_prediction=false` · `attribution_claim=false`.
