# AFET360 — AVALANCHE-8R Artifact Provenance ve Determinizm Raporu (`AVALANCHE_8R_ARTIFACT_PROVENANCE_REPORT`)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av8r.v2` (`supersedes_revision = av8.v1`, V1 korundu) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Fail-Closed Üst Artifact SHA-256 Doğrulaması

AV-8R V2 pipeline'ı (`scripts/avalanche_av8_pipeline.py`) hiçbir sayısal değeri sabit yazmaz; tüm üst artifact'ların varlığını, dosya SHA-256 özetini ve bilimsel payload SHA-256 özetini doğrulayıp uyuşmazlıkta fail-closed hata verir:

| Üst Artifact | Dosya Adı | Boyut (B) | Dosya SHA-256 | Scientific Payload SHA-256 | Durum |
| --- | --- | --- | --- | --- | --- |
| `av2r_historical_inventory` | `av2_inventory_summary.json` | 102.193 | `4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2` | — | `VERIFIED` |
| `av5r_dynamic_triggers` | `av5r_dynamic_triggers_summary.json` | 5.096.218 | `3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb` | — | `VERIFIED` |
| `av6r_v2_runout_modeling` | `av6r_v2_runout_modeling_summary.json` | 168.014 | `5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c` | `8d870b623875b977b3071380798b8b5428852a26d903af4c2410f4d343b3ef13` | `VERIFIED` |
| `av7r_v2_exposure_research` | `av7r_v2_exposure_research_summary.json` | 293.147 | `3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf` | `54c6ce1be2275162ed8be65642adf64edd9db418fe4b568a684a5f7d4f72e6a5` | `VERIFIED` |

## 2. Gerçek Artifact'lardan Dinamik Türetilen Sayılar

- **11** kanonik olay ve **13** ham kaynak kaydı (AV-2R).
- **18** pilot-epizot (`len(av5r["processed_episodes"])`), **4.320** saatlik gözlem (`av5r["observation_id_accounting"]["total_hourly_pilot_rows"]`), **26** geometrik bağlı ERA5-Land hücresi (`av5r["crosswalk_accounting"]["unique_meteo_cell_count"]`).
- **6** edinilmiş saatlik meteorolojik seri hücresi (`av6r["av5r_crosswalk_reconciliation"]["acquired_hourly_series_cell_count"]`), **379** meteorolojik destekli PRA (`av6r["av5r_crosswalk_reconciliation"]["unique_pras_intersecting_6_extracted_series_cells"]`), **643** toplam PRA (AV-5R ve AV-6R V2 çapraz mutabakatlı).

## 3. AV-8R V2 Dış Manifest ve Öz-Referanssız Hash Zinciri

V1 artifact (`.local/research/avalanche/av8/av8_model_verification_summary.json`) silinmeden korunmuştur. V2 çıktıları `.local/research/avalanche/av8/v2/` altında üretilmiştir:

- **Bilimsel payload SHA-256:** `eef8a0df07724c3a5bcb128d1eea4f5ca0b5b234095405f00e892e8bc68318ed`
- **Nihai özet dosya SHA-256 (`av8r_v2_model_verification_summary.json`):** `ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf` (hash sonrası dosya tekrar yazılmaz!)
- **Dış manifest SHA-256 (`av8r_v2_manifest.json`):** `177ada9785cd8c895c68a68a17d260d63fc51dba0e4e11f395ff77c2f7cca9f1` (ayrı `av8r_v2_manifest.sha256` dosyasında saklanır).
- **İki bağımsız koşu determinizm kanıtı (`--verify-determinism`):** `PASS` (hem `scientific_payload_sha256` hem `summary_file_sha256` bit-birebir aynı).
- **Kaynak bütçesi:** Yeni dış transfer `0 B`, yeni disk `57.354 B` (`56,01 KiB <= 512 MiB`), Peak OS RSS `75,51 MiB` (`<= 2.048 MiB`), süre `0,062 s`.
