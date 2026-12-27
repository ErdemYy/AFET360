# AFET360 — AVALANCHE-9 Bilimsel Artifact Envanteri ve SHA-256 Doğrulama Raporu (`AVALANCHE_9_ARTIFACT_VALIDATION_REPORT`)

**Tarih:** 27 Aralık 2026 · **Denetim Yöntemi:** Salt okunur disk SHA-256 doğrulaması (`0 B` dış transfer, `scripts/avalanche_av9_artifact_importer.py`)

## 1. Aktif Bilimsel Artifact Final Manifesti (8/8 `VERIFIED`)

| Product ID | Aktif Revizyon | Dosya Adı | Boyut (B) | SHA-256 | Lisans | Üst Artifact Zinciri | Import Readiness | Bilimsel Statü |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `AV-1R_NATIONAL_TERRAIN` | `av1r.v2` | `av1r_terrain_summary.json` | 332.393 | `d57cce1de4cbaeb2fc53e7fcd9e59bb58aadb33d01e4ec982bc0429d401eeb9e` | `COPERNICUS_OPEN_DATA` | Kök (DEM + WorldCover + geoBoundaries) | `READY` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-2R_HISTORICAL_INVENTORY` | `av2r.v2` | `av2_inventory_summary.json` | 102.193 | `4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2` | `CC-BY-3.0` | `AV-1R` | `READY_IMPORTED_ISOLATED` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-3R_SNOW_OBSERVATIONS` | `av3r.v2` | `av3r_snow_summary.json` | 353.991 | `f8e2eb3e9886158665b4dff4f322abf6448fe51adf196815690c0e9c23e577cf` | `ECMWF_CC_BY_4_0` | `AV-1R`, `AV-2R` | `READY` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-4R_RELEASE_SUSCEPTIBILITY` | `av4r.v2` | `av4r_pra_susceptibility_summary.json` | 10.575.893 | `5dbc896b8795f212e9a393f8a85a799a218a1e7290490cf4ff048f7a8cd0201d` | `COPERNICUS_OPEN_DATA` | `AV-1R`, `AV-3R` | `READY` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-5R_DYNAMIC_TRIGGERS` | `av5r.v2r` | `av5r_dynamic_triggers_summary.json` | 5.096.218 | `3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb` | `ECMWF_CC_BY_4_0` | `AV-2R`, `AV-4R` | `READY` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-6R_V2_RUNOUT_MODELING` | `av6r.v2` | `av6r_v2_runout_modeling_summary.json` | 168.014 | `5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c` | `COPERNICUS_OPEN_DATA` | `AV-4R`, `AV-5R` | `READY` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-7R_V2_EXPOSURE_RESEARCH` | `av7r.v2` | `av7r_v2_exposure_research_summary.json` | 293.147 | `3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf` | `ODbL-1.0` | `AV-2R`, `AV-6R V2` | `READY_IMPORTED_ISOLATED` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| `AV-8R_V2_MODEL_VERIFICATION` | `av8r.v2` | `av8r_v2_model_verification_summary.json` | 56.027 | `ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf` | `OPEN_PUBLIC_DOMAIN` | `AV-2R`, `AV-5R`, `AV-6R V2`, `AV-7R V2` | `READY_IMPORTED_ISOLATED` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |

- **AV-8R V2 Dış Manifest (`av8r_v2_manifest.json`):** `1.238 B`, SHA-256 `177ada9785cd8c895c68a68a17d260d63fc51dba0e4e11f395ff77c2f7cca9f1`, `scientific_payload_sha256 = eef8a0df07724c3a5bcb128d1eea4f5ca0b5b234095405f00e892e8bc68318ed`.

## 2. Korunan Superseded V1 Artifact'lar (Varsayılan API Sorguları Dışı)

| Faz | Revizyon | Dosya Adı | Boyut (B) | SHA-256 | Durum |
| --- | --- | --- | --- | --- | --- |
| AV-1 | `av1.v1` | `av1_terrain_summary.json` | 145.211 | `ba76c9b3134dc022d97a2c0159cef76a1ebf6fbad2e9575f367b25251336580b` | `SUPERSEDED_PRESERVED` |
| AV-3 | `av3.v1` | `av3_snow_summary.json` | 299.380 | `fced273941526210fb39a761aa9e515fb81d3dc9ad7641a1302cd0aa1826e1d0` | `SUPERSEDED_PRESERVED` |
| AV-4 | `av4.v1` | `av4_pra_susceptibility_summary.json` | 1.107.666 | `5def7973e4f27de5462606560975fec46f5f6b34ee0180a294cd216d510b42ed` | `SUPERSEDED_PRESERVED` |
| AV-5 | `av5.v1` | `av5_dynamic_triggers_summary.json` | 4.629.898 | `7d960e1a15060a5da669ff00b309e2618e455d8246edfc5eedc2505915df0378` | `SUPERSEDED_PRESERVED` |
| AV-6 | `av6.v1` | `av6_runout_modeling_summary.json` | 85.721 | `45f413e195138fc7daa1a982f9f626333d77bbeb0f83251d8c1f364e4707b85e` | `SUPERSEDED_PRESERVED` |
| AV-7 | `av7.v1` | `av7_exposure_research_summary.json` | 150.580 | `1cd2e5a3b58fc92f738a8f52737a50639ce9d0913335b38bfb5b5e25e3009650` | `SUPERSEDED_PRESERVED` |
| AV-8 | `av8.v1` | `av8_model_verification_summary.json` | 37.350 | `86d99d06af649ed2f738a8f52737a50639ce9d0913335b38bfb5b5e25e3009650` (bkz. manifest) | `SUPERSEDED_PRESERVED` |

## 3. Eksik / Edinilmemiş Bilimsel Artifact'lar (`NOT_AVAILABLE`)

- Kalan `99 / 118` ulusal Copernicus DEM GLO-30 paftası (`NOT_AVAILABLE — bütçe/onay dışı`).
- `N37E035` ve `N38E041` paftaları için yerel 10 m WorldCover (`NOT_AVAILABLE`).
- AFAD TABB tarihsel çığ envanteri ve doğrulanmış başlangıç/yayılım poligonları (`NOT_AVAILABLE — BLOCKED_PERMISSION_REQUIRED`).
- MGM yüksek irtifa (`>= 2.000 m`) saatlik meteoroloji ve kar profili/stratigrafi gözlemleri (`NOT_AVAILABLE — BLOCKED_PERMISSION_REQUIRED`).
- Dinamik fiziksel yayılım çözücü (AvaFrame `com1DFA`) çıktıları (`NOT_AVAILABLE — DYNAMIC_SOLVER_NOT_RUN`).
- Sentinel-1 RTC ıslak kar işleme çıktıları (`NOT_AVAILABLE — WET_SNOW_PROCESSING_NOT_READY`).
- Eğitimli ML model ağırlıkları ve kalibrasyon artifact'ları (`NOT_AVAILABLE — MODEL_NOT_TRAINED / NOT_CALIBRATED`).
