# AFET360 — Taşkın Modülü Veri Kökeni ve Akışı (`DATA_LINEAGE.md`)

**Güncelleme:** 15 Aralık 2026 (FL-2C + FL-3R)

1. **FL-1 Coğrafya:** Ham sınır/hidroloji/DEM dosyaları → `flood_fl1.py` & `flood_fl1_ingest.py` → PostGIS `flood.{flood_provinces,flood_national_boundary,flood_basin_registry,flood_basins,flood_river_reaches,flood_geographic_crosswalk,flood_pilot_areas,flood_terrain_assets,flood_coverage_metrics}` (SRID 4326, `ST_IsValid`, GiST).
2. **FL-2A Kontrollü Edinim:** Zenodo API (`19288171`, Concept DOI `19288170`) + CEMS Public API + GFD `README_GFD.pdf` → `.local/research/flood/fl2/acquisitions/` (SHA-256 doğrulamalı, salt-okunur, Git dışı).
3. **FL-2B / FL-2C Normalizasyon, Semantik Düzeltme & PostGIS Kataloğu (`FL-2C-v1`, migration `fl_0004_flood_fl2c_semantics`):**
   - CEMS `eventTime` (`start_time`), `activationTime` (`activation_time`) ve `lastUpdate` (`source_last_updated_at`) ayrı sütunlarda saklanır; `sensitive=true` fail-closed dışlanır.
   - DFO geniş çokgenleri `COARSE_REGION / COARSE_REGION_POLYGON`, CEMS merkez noktaları `APPROXIMATE_POINT / ACTIVATION_CENTROID` olarak sınıflandırılır.
   - `assign_nearest_official_basin()` kaldırıldı (`authoritative_official_basins_assigned = 0`; SYGM 25 havza poligonları `NOT_AVAILABLE`); HydroBASINS L6 aday kesişimleri `HYDROBASINS_L6_CANDIDATE_INTERSECTION` olarak saklanır.
   - Ham `MainCause` değeri `trigger_cause_raw` alanında korunur; gözlenmiş taşkın alt türü kanıtı yoksa `event_type = UNKNOWN`.
4. **FL-3R Hassasiyet-Duyarlı Analiz & Model Hazırlığı:** `evaluate_data_adequacy` (5 sabit `FL3-ADEQ-01..05` kapısı → `MODEL_NOT_TRAINED`) + hassasiyet-duyarlı DBSCAN (`EXACT_POINT = 0`, `APPROXIMATE_POINT = 2 < min_samples=3` → `CLUSTERING_NOT_RUN / INSUFFICIENT_PRECISE_LOCATIONS`; kaba `COARSE_REGION` geometrileri nokta kümelemesinden dışlanır ve yalnız betimleyici özetlerde kullanılır) → `/api/v1/flood/analysis/{adequacy,spatiotemporal,model-status}`.
