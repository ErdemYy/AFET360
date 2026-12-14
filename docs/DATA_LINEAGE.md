# AFET360 — Taşkın Modülü Veri Kökeni ve Akışı (`DATA_LINEAGE.md`)

**Güncelleme:** 14 Aralık 2026

1. **FL-1 Coğrafya:** Ham sınır/hidroloji/DEM dosyaları → `flood_fl1.py` & `flood_fl1_ingest.py` → PostGIS `flood.{flood_provinces,flood_national_boundary,flood_basin_registry,flood_basins,flood_river_reaches,flood_geographic_crosswalk,flood_pilot_areas,flood_terrain_assets,flood_coverage_metrics}` (SRID 4326, `ST_IsValid`, GiST).
2. **FL-2A Kontrollü Edinim:** Zenodo API (`19288171`) + CEMS Public API + GFD `README_GFD.pdf` → `.local/research/flood/fl2/acquisitions/` (SHA-256 doğrulamalı, Git dışı).
3. **FL-2B Normalizasyon, QA & PostGIS Kataloğu:** `FloodEventNormalizer` → `FloodEventDeduplicator` (Q09) → `FloodEventConflictDetector` (Q10) → `FloodEventValidator` (Q01–Q10) → `FloodEventIngestionService` (`--dry-run` varsayılan, `--commit --allow-production-ingest`) → `flood.{flood_historical_events,flood_event_sources,flood_event_source_records,flood_event_evidence,flood_event_impacts,flood_event_provinces,flood_event_basins,flood_event_rivers,flood_event_duplicates,flood_event_quality_checks}`.
4. **FL-3 Analiz & Yeterlilik:** Gerçek Türkiye kataloğu (`63` kayıt) → `evaluate_data_adequacy` (`MODEL_NOT_TRAINED`) + `run_haversine_dbscan` (`7` küme, `6` gürültü) → `/api/v1/flood/analysis/{adequacy,spatiotemporal,model-status}`.
