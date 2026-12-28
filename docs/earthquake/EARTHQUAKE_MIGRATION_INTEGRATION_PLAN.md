# AFET360 — Alembic Migrasyon Entegrasyon Planı (EQ-R12)

Bu belge Earthquake dalı (`antigravity/earthquake-eq0-foundation`, PR `#7`) ile Wildfire dalı (`antigravity/phase-4a-wildfire-historical-data`, PR `#6`) arasındaki salt-okunur Alembic migrasyon grafiği karşılaştırmasını ve gelecekteki birleştirme protokolünü belgeler.

## 1. Salt-Okunur Migrasyon Grafiği Karşılaştırması

- **Ortak kabul edilmiş `main` tabanı (`01c7b99b243de47cac9e4471cf4b19e30781a492`):**
  `0001_scientific_foundation` → `0002_scientific_integrity` → `0003_operational_foundation` → `0004_provider_readiness` → `0005_weather_forecast` → `0006_firms_observations` → `0007_earthquake_catalog` → `0008_historical_acquisition` → `0009_geospatial` → `0010_terrain`
- **Wildfire Phase 4A (`C:\Users\Erdem\Documents\AFET360`, PR `#6` — salt-okunur incelendi):**
  - Son revizyon: `0010_terrain` (`0` yeni Alembic revizyonu).
- **Earthquake EQ-0..EQ-7 (`C:\Users\Erdem\Documents\AFET360-Earthquake`, PR `#7`):**
  - `0010_terrain` → `eq1_earthquake_source_foundation` → `eq2_earthquake_reconciliation` → `eq3_earthquake_active_faults` → `eq4_earthquake_seismicity_analytics` → `eq5_earthquake_spatiotemporal_clustering` → `eq6_earthquake_aftershock_hazard`.
  - Toplam şema kapsamı: `52` bilimsel tablo, `117` bilimsel tetikleyici, `131` toplam tetikleyici (Alembic drift = `0`).

## 2. Çakışma Durumu ve Birleştirme Stratejisi

| Senaryo | Çakışma Durumu | Önerilen Protokol |
| --- | --- | --- |
| Wildfire PR `#6` (mevcut durum) + Earthquake PR `#7` | **0 Alembic head çakışması** | Doğrusal zincir korunur; `alembic upgrade head` tek head (`eq6_earthquake_aftershock_hazard`) ile temiz çalışır. |
| Gelecekte Wildfire Phase 4B yeni revizyon eklerse | Çift Alembic head olasılığı (`EQ-R12`) | 1) Önce hangi dal `main`'e kabul edilirse diğeri için ya `down_revision` güncellenerek doğrusal rebase yapılır ya da tek boş `alembic merge heads` revizyonu eklenir. 2) Her iki durumda da `science.*` deprem tabloları `earthquake_*` / `canonical_earthquake_events` ad alanında izole olduğundan tablo/tetikleyici adı çakışması beklenmez. 3) Birleştirme sonrası tam `alembic upgrade head` + şema drift kontrolü + izole `pg_dump`/`pg_restore` testi zorunludur. |
