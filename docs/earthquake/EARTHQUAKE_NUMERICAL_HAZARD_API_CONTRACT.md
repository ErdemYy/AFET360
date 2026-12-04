# AFET360 — Sayısal Sismik Tehlike Read-Only API Sözleşmesi (EQ-BE3)

- **Toplam Deprem API Ucu:** **`76`** (`71` korunan + **`5`** eklemeli EQ-BE3 `GET` ucu)
- **Güvenlik:** Salt-okunur DB rolü (`afet360_app`), sınırlı sayfalama (`limit <= 50`), koordinat doğrulama, path-traversal korumalı windowed COG okuma, `research_only=true`, `official_warning=false`, `as_of_eligible=false`.
- **GMM/PSHA Ayrımı:** Mevcut `/hazard/ground-motion-scenarios` (3 EQ-7R ASB14 senaryosu) ve `/hazard/datasets`, `/hazard/curves`, `/hazard/readiness`, `/hazard/methodology` geriye dönük uyumlu korunur; ESHM20 PSHA sayısal sonuçları asla GMM çıktısıyla birleştirilmez.

## 1. Yeni Salt-Okunur `GET` Uç Noktaları (5)

| # | Yöntem | Yol | Parametreler | Dönüş Özeti |
| --- | --- | --- | --- | --- |
| 72 | `GET` | `/api/v1/earthquakes/hazard/products` | `aoi` (opsiyonel) | 3×2 ESHM20 ürün matrisi (`VERIFIED_AVAILABLE` / `PARTIAL_PRODUCT_COVERAGE` / `METADATA_ONLY`), DOI/lisans, PSHA/GMM ayrım notu |
| 73 | `GET` | `/api/v1/earthquakes/hazard/numerical-curves` | `aoi`, `location_label`, `imt` (`PGA`/`SA_0_2S`/`SA_1_0S`), `aggregation_type` (`arithmetic`/`ordinal`), `limit<=50`, `offset` | Doğrulanmış sayısal tehlike eğrileri (`curve_points` + ayrı `derived_poisson_points`, epistemik kantiller, yerli düğüm koordinatı, SHA-256) |
| 74 | `GET` | `/api/v1/earthquakes/hazard/numerical-curves/{curve_id}` | `curve_id` (`UUID`) | Tek doğrulanmış sayısal eğri detayı (`404` bulunamazsa) |
| 75 | `GET` | `/api/v1/earthquakes/hazard/rasters` | `aoi`, `imt`, `return_period_years`, `limit<=50` | MapLibre uyumlu COG metadata'sı (`bounds_wgs84`, `crs`, `native_resolution_deg`, `nodata_value`, `min/max/mean`, `legend_metadata`, `cog_sha256`, `attribution`) |
| 76 | `GET` | `/api/v1/earthquakes/hazard/rasters/{raster_id}/sample` | `lat` (`-90..90`), `lon` (`-180..180`) | İzinli kök dizin içinde `1×1` windowed COG nokta sorgusu; NoData → `is_nodata: true, value: null` (asla `0.0`); path traversal → `403`; eksik raster → `404` |
