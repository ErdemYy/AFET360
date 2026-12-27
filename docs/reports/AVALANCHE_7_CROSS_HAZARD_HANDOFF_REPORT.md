# AFET360 — AVALANCHE-7 Çapraz Afet Maruziyet Devir Sözleşmesi Raporu

**Tarih:** 27 Aralık 2026 · **Diğer Afet Modüllerinde Runtime Değişikliği:** `0` (`runtime_modification_to_target_module = false`)

## 1. Ortak Ulusal Maruziyet Sicili (National Exposure Registry) Hazırlığı

AV-7, tüm varlıklar için deterministik `nat_exp_osm_{osm_type}_{osm_id}` kimlik şemasını ve `source_revision` provenance bağlantısını tanımlayarak ileride kurulacak ortak Ulusal Maruziyet Siciline doğrudan uyum sağlar.

| Hedef Modül | Paylaşılan Kimlik Şeması | Uyumlu Geometri Tipleri | Devir Sözleşmesi Kapsamı |
| --- | --- | --- | --- |
| **Landslide** | `nat_exp_osm_{osm_type}_{osm_id}` | `Polygon`, `MultiPolygon`, `LineString`, `Point` | Dağlık karayolu, bina ve yerleşim maruziyet katmanları |
| **Flood** | `nat_exp_osm_{osm_type}_{osm_id}` | `Polygon`, `MultiPolygon`, `LineString`, `Point` | Vadi tabanı bina footprint, köprü ve WorldPop 100 m yerleşik nüfus |
| **Earthquake** | `nat_exp_osm_{osm_type}_{osm_id}` | `Polygon`, `MultiPolygon`, `LineString`, `Point` | Yapısal dayanım uydurmadan gelecekteki yapısal taksonomiye açık bina envanteri |
| **Meteorology** | `nat_exp_osm_{osm_type}_{osm_id}` | `LineString`, `Point`, `Polygon` | Dağ geçitleri, enerji iletim hatları ve MET-7 kış tehlike zonları |
| **Wildfire** | `nat_exp_osm_{osm_type}_{osm_id}` | `Polygon`, `MultiPolygon`, `LineString`, `Point` | Kırsal-orman arayüzü (WUI) binaları, yerleşimler ve enerji hatları |
