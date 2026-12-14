# AFET360 — Taşkın Modülü Veri Kaynakları (`DATA_SOURCES.md`)

**Güncelleme:** 14 Aralık 2026 (FL-1 / FL-2R / FL-2A / FL-2B / FL-3)

- **Coğrafya (FL-1):** geoBoundaries `gbOpen TUR ADM1` (81 il), SYGM 25 Havza (metadata-only, `geometry_status=NOT_AVAILABLE`), WWF HydroSHEDS HydroBASINS v1c (L6/L8) & HydroRIVERS v10, Copernicus DEM GLO-30 DSM (4 pilot / 28 türev raster).
- **Tarihsel Olaylar — Edinilen (FL-2A):**
  - `dfo_global_flood_records_2026`: DFO Global Flood Records v0.9.0 (`10.5281/zenodo.19288171`, `5.503` küresel → `61` Türkiye + `31` sınır aşan komşu).
  - `cems_rapid_mapping`: Copernicus EMS Public Activations API (`1.073` kamu aktivasyonu → `2` Türkiye taşkın aktivasyonu / `6` ürün).
- **Tarihsel Olaylar — Metadata / Kısıtlı / Erişim Bekleyen:**
  - `dfo_global_flood_db`: Global Flood Database v1 (`2000–2018`, 913 MODIS 250 m, `README_GFD.pdf`; GEE `AUTH_REQUIRED`).
  - `tr_afad_tabb` (`UNAVAILABLE`), `tr_dsi_flood_records` (`RESTRICTED`), `tr_mgm_severe_events` (`RESTRICTED`), `tr_sygm_basin_plans` (`METADATA_VERIFIED_ONLY`), `copernicus_efas` (`AUTH_REQUIRED`), `gdacs_flood_alerts` (`LICENSE_REVIEW_REQUIRED`), `cred_emdat` (`AUTH_REQUIRED`), `peer_reviewed_tr_flood_lit` (`METADATA_VERIFIED_ONLY`).
