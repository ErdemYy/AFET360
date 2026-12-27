# AFET360 — AVALANCHE-7R Deterministik Maruziyet Kimliği ve Revizyon Bütünlüğü Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7r.exposure_research.v2`

## 1. 10-Eksenli Deterministik Maruziyet Kimliği Sözleşmesi

V1 kimlik üretiminde eksik olan analiz grubu ve mekânsal agregasyon eksenleri AV-7R'de `deterministic_exposure_record_id(...)` fonksiyonuna dahil edilmiştir:

```text
av7r_exp_<sha256(
  asset_id | asset_domain | source_revision | geometry_revision |
  scenario_id | analysis_group | spatial_aggregation_level |
  spatial_support_id | analysis_run_id | method_version
)[:24]>
```

- **Kaynak Kimliği vs Normalize Fiziksel Varlık Kimliği:**
  - `source_element_id`: `src_osm_<type>_<osm_id>@<source_revision>`
  - `asset_id`: `nat_exp_osm_<type>_<osm_id>`
- **Analiz Grubu Ayrımı:** `COMPLETE_INTERIOR_ONLY` ile `ALL_INCLUDING_BOUNDARY_SENSITIVITY` hiçbir zaman aynı kimliği üretemez.
- **Mekânsal Düzey Ayrımı:** `NATIONAL` (`TUR_NATIONAL`), `PILOT` (`<pilot_id>`) ve `PROVINCE` (`TR-XX`) kayıtları ayrı kimliklere sahiptir.

## 2. Gerçek Veri Doğrulama Sonuçları

| Denetim Kalemi | Sonuç |
| --- | --- |
| Tüm düzeylerde üretilen toplam maruziyet kaydı | `4.280` |
| Benzersiz `exposure_record_id` sayısı | `4.280` |
| Kimlik çakışma sayısı (`exposure_id_collision_count`) | **`0`** |
| Çapraz revizyon geometri çatışması (`cross_revision_geometry_conflicts_count`) | **`0`** |
| Sentetik çatışma algılama birim testi (`merge_cross_revision_assets`) | **PASS** (`CONFLICT_RECORDED_EXPLICIT_REVIEW_REQUIRED`) |
| Deterministik round-trip payload SHA-256 | **`54c6ce1be2275162ed8be65642adf64edd9db418fe4b568a684a5f7d4f72e6a5` (PASS)** |
