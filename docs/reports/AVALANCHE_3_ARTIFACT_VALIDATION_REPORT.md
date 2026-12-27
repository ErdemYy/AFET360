# AFET360 — AVALANCHE-3 Artifact Doğrulama ve Provenance Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av3.snow_observations.v1`

---

- **Yerel Artifact Deposu:** `.local/research/avalanche/av3/artifacts/` (Git ve Graphify dışında).
- **Toplam Kalıcı GeoTIFF:** `96` dosya (`30,64 MiB`), `36` birincil/türetilmiş artifact metadata kaydı (`avalanche.avalanche_snow_observation_assets`).
- **AV-3 Özet Manifest SHA-256 (`av3_snow_summary.json`):** `fced273941526210fb39a761aa9e515fb81d3dc9ad7641a1302cd0aa1826e1d0`
- **Örnek Gerçek Artifact SHA-256 Doğrulamaları:**
  - `av3_modis_aqua_van_bahcesaray_2024-02-20`: `41eb102d8448b5cec058f54fabf4018aed2f3dd36776d08b25fb57e5a27d8f57`
  - Tüm `36/36` artifact için `source_id`, `stac_item_id`, `product_id`, `acquisition_time_utc` (MODIS günlük bileşikte nullable), `retrieval_time_utc`, `native_resolution`, `processing_resolution`, `crs`, `shape`, `parent_artifact_hashes`, `output_sha256`, `output_bytes`, `license` ve `scientific_limitations` kaydedilmiştir.
- **Sıfır BYTEA ve Sıfır Sahte Render URL:** Raster dosyaları PostgreSQL `BYTEA` kolonlarına gömülmemiştir; `/map/layers` üzerinde `tile_url = NULL`, `fake_raster_urls_emitted = false` korunur.
