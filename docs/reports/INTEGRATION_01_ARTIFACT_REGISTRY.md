# AFET360 — INTEGRATION-01 Bilimsel Artifact Sicili (Artifact Registry)

**Tarih:** 28 Aralık 2026  
**Keşif Kapsamı:** 43 mevcut yerel worktree salt okunur tarandı (`21.799` aday dosya; Wildfire ham/işlenmiş arşivleri kapsam dışı bırakıldı).  
**Doğrulama Yöntemi:** 1 MiB streaming SHA-256 (`apps/api/afet360_api/integration/artifact_registry.py`), aktif/superseded revizyon denetimi, sentetik/gerçek ayrımı.

## 1. Kanonik Aktif ve Superseded Artifact Envanteri (`24` Kayıt)

| Modül | Dataset ID | Revizyon | Durum | Boyut (B) | SHA-256 (İlk 12) | Lisans | Import Readiness |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `drought` | `drought_spi_national_v2` | `V2` | `VERIFIED` | 27.872 | `0aa55ca4d3a3` | CC-BY-4.0 | `READY` |
| `drought` | `drought_spi_national_v1_superseded` | `V1` | `SUPERSEDED_EXCLUDED` | 56.571 | `1192d76a74a1` | CC-BY-4.0 | `QUARANTINE_SUPERSEDED` |
| `drought` | `drought_spei_national_v2` | `V2` | `VERIFIED` | 17.169 | `191ad7aaec62` | CC-BY-4.0 | `READY` |
| `drought` | `drought_ssmi_national_v2` | `V2` | `VERIFIED` | 14.274 | `d81583f16adf` | CC-BY-4.0 | `READY` |
| `drought` | `drought_sri_national_v3` | `V3` | `VERIFIED` | 38.139 | `007df3c051ea` | CC-BY-4.0 | `READY` |
| `drought` | `drought_compound_v2` | `V2` | `VERIFIED` | 10.990 | `f4116bba326d` | CC-BY-4.0 | `READY` |
| `drought` | `drought_dr10_audit_summary` | `DR10-V1` | `VERIFIED` | 3.312 | `17c31a70c2df` | CC-BY-4.0 | `METADATA_ONLY` |
| `avalanche` | `avalanche_av1r_terrain_summary` | `AV1R-V1` | `VERIFIED` | 332.393 | `d57cce1de4cb` | Copernicus DEM | `READY` |
| `avalanche` | `avalanche_av1r_province_tile_crosswalk` | `AV1R-V1` | `VERIFIED` | 91.881 | `945ee5bd3970` | Copernicus/ODbL | `METADATA_ONLY` |
| `avalanche` | `avalanche_av6r_v2_runout_summary` | `AV6R-V2` | `VERIFIED` | 168.014 | `5a5139572ce8` | Copernicus DEM | `METADATA_ONLY` |
| `avalanche` | `avalanche_av7r_v2_exposure_summary` | `AV7R-V2` | `VERIFIED` | 293.147 | `3c68c4e642fd` | OSM/WorldPop | `METADATA_ONLY` |
| `avalanche` | `avalanche_av1_terrain_v1_superseded` | `AV1-V1` | `SUPERSEDED_EXCLUDED` | 145.211 | `ba76c9b3134d` | Copernicus DEM | `QUARANTINE_SUPERSEDED` |
| `tsunami` | `tsunami_ts1r_hardening_summary` | `TS1R-V1` | `VERIFIED` | 8.552 | `01654064137e` | GEBCO/EMODnet | `READY` |
| `tsunami` | `tsunami_ts2_sea_level_stations` | `TS2-V1` | `VERIFIED` | 71.019 | `872d3f5d3937` | IOC SLSMF | `READY` |
| `tsunami` | `tsunami_ts3_fault_scenarios` | `TS3-V1` | `VERIFIED` | 1.919 | `a36a13369c82` | Open Research | `READY` |
| `tsunami` | `tsunami_ts4_pilot_propagation_runs` | `TS4-V1` | `VERIFIED` | 13.046 | `6271bcacfa33` | Open Research | `READY` |
| `meteorology` | `meteorology_met1_pilot_summary` | `MET1-V1` | `VERIFIED` | 11.771 | `6100e836042d` | GHCN/Open-Meteo | `METADATA_ONLY` |
| `meteorology` | `meteorology_met3r_ghcn_qa_audit` | `MET3R-V1` | `VERIFIED` | 23.081 | `07eeb520b645` | NOAA GHCN | `METADATA_ONLY` |
| `meteorology` | `meteorology_met8_nwp_ensemble_pilot` | `MET8-V1` | `VERIFIED` | 29.634 | `15cfb32be0ad` | RESEARCH_ONLY | `METADATA_ONLY` |
| `meteorology` | `meteorology_met9_verification_manifest` | `MET9-V1` | `VERIFIED` | 264.114 | `182fa821e34f` | Open Research | `METADATA_ONLY` |
| `flood` | `flood_fl1_national_geography_summary` | `FL1-V1` | `VERIFIED` | 2.040 | `3485673dc1f3` | HydroSHEDS/ODbL | `METADATA_ONLY` |
| `flood` | `flood_fl2_cems_emdat_catalog` | `FL2B-V1` | `VERIFIED` | 367.695 | `9fb64a66c094` | CEMS CC-BY-4.0 | `METADATA_ONLY` |
| `landslide` | `landslide_ls3_terrain_summary` | `LS3R-V1` | `ARTIFACT_NOT_FOUND` | 0 | `NONE` | Copernicus DEM | `NOT_FOUND` |
| `earthquake` | `earthquake_eshm20_hazard_manifest` | `EQ-BE3-V1` | `ARTIFACT_NOT_FOUND` | 0 | `NONE` | EFEHR CC-BY-4.0 | `NOT_FOUND` |

## 2. Özet
- **Doğrulanmış Aktif Artifact:** `20` (tümü gerçek veri, `is_synthetic=false`, SHA-256 doğrulamalı).
- **Superseded Olarak Karantinaya Alınan:** `2` (`drought_spi_national_v1_superseded`, `avalanche_av1_terrain_v1_superseded`).
- **Bulunamayan (`ARTIFACT_NOT_FOUND`):** `2` (eksik dosyalar uydurulmamış, açıkça karantina ve sicile işlenmiştir).
- **Lisans Engelli Kaynaklar:** DFO Flood Records (`LICENSE_REVIEW_REQUIRED`), MTA 1:25.000 (`PURCHASE_REQUIRED`), MGM MEVBİS (`PURCHASE_REQUIRED`) üretime kapalıdır.
