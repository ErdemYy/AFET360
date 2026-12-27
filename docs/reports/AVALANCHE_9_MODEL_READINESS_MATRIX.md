# AFET360 — AVALANCHE-9 Model Hazırlık Matrisi (`AVALANCHE_9_MODEL_READINESS_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Kaynak:** AV-8R V2 (`av8r_v2_model_verification_summary.json`, SHA-256 `ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf`)  
**Kural:** Tek birleşik yüzde puanı (`composite_percentage_prohibited=true`) yasaktır; sabit politika boyutları ile gerçek artifact ölçümleri ayrı raporlanır.

## 6 Bağımsız Bilimsel Ürün × 12 Hazırlık Boyutu

| Ürün (`product_id`) | Köken | Etiket & Negatif Hazırlığı | Sızıntı / Strict-as-of | Doğrulama & Kalibrasyon | Gerçek Ölçülen Artifact Değerleri | Operasyonel Statü |
| --- | --- | --- | --- | --- | --- | --- |
| `POTENTIAL_RELEASE_AREA_MODEL` | `AV-4R` | `0` gözlenmiş başlangıç poligonu, `0` negatif | Spatial-block CV sözleşmesi hazır | `NOT_VALIDATED` / `NOT_CALIBRATED` | `643` aday PRA, `%14,48` tam destek (`%85,52` `UNASSESSED`) | `NOT_OPERATIONAL_RESEARCH_CANDIDATE_ONLY` |
| `METEOROLOGICAL_TRIGGER_RESEARCH_ENGINE` | `AV-5R` | `0` doğrulanmış doğal tetikleme zaman damgası, `0` negatif | `STRICT_AS_OF_FAILED_RETROSPECTIVE_ERA5_ONLY` | `NOT_VALIDATED` / `NOT_CALIBRATED` | `18` pilot-epizot, `4.320` saat, `6/26` hücre, `379/643` PRA | `NOT_OPERATIONAL` |
| `SNOWPACK_AND_SNOW_COVER_INDICATORS` | `AV-3R` | `0` yer doğrulama kar profili | Sözleşme hazır | `NOT_VALIDATED` / `NOT_CALIBRATED` | `36` optik sahne, `444` ay ERA5-Land, `weak_layer_observed=false` | `NOT_OPERATIONAL` |
| `GEOMETRIC_RUNOUT_RESEARCH_MODEL` | `AV-6R V2` | `0` gözlenmiş yayılım poligonu | Leave-massif-out hazır | `NOT_VALIDATED` / `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` | `643` D8 güzergâhı, `632` β-noktası, `4` senaryo, `DYNAMIC_SOLVER_NOT_RUN` | `NOT_OPERATIONAL_NOT_OFFICIAL_HAZARD_ZONE` |
| `SPATIAL_EXPOSURE_ENGINE` | `AV-7R V2` | Hasar/kırılganlık eğrisi yok | Retrospektif çakıştırma | `GEOMETRIC_QA_PASS_IMPACT_NOT_VALIDATED` / `NOT_CALIBRATED` | `%0,1718` OSM kapsamı, `11` olay, `5` doğrulanmış etki | `EXPOSURE_RESEARCH_OVERLAY_ONLY` |
| `FUTURE_PROBABILISTIC_AVALANCHE_FORECAST_MODEL` | `PLANNED_FUTURE` | `0` eğitim etiketi, `0` negatif | Strict-as-of sözleşmesi hazır | `PROBABILISTIC_VERIFICATION_NOT_AVAILABLE` / `NOT_CALIBRATED` | `11` kanonik olay, `13` kaynak kaydı, `0` prospektif sezon | `FORECAST_ACTIVE_FALSE_PROHIBITED` |
