# AFET360 — DROUGHT-7 Sıcak-Kurak, MODIS Pilot Örtüşmesi ve Çapraz Tehlike Handoff Raporu

- **Sıcak-Kurak (Compound Hot-Dry) Bağlamı:** MET-4R sıcaklık anomalisi bağlamıyla uyumlu; antropojenik atıf iddiası yoktur (`attribution_claim=false`).
  - W3 Değerlendirme (2021–2025): `15 / 60` ay sıcak-kurak.
  - W12 Değerlendirme (2021–2025): `15 / 60` ay sıcak-kurak.
- **MODIS C6.1 Pilot Örtüşmesi:** `2001–2020` ayrı referans dönemi korunmuştur; 5 pilot bölge (`is_national_wall_to_wall=false`), ulusal kaplama olarak sunulmaz.

### 4 Çapraz Tehlike Handoff Sözleşmesi (0 Runtime Değişikliği)

| Hedef Modül | Sözleşme ID | Durum | Paylaşılan Alanlar |
|---|---|---|---|
| `WILDFIRE` | `DR7_TO_WILDFIRE_COMPOUND_FUEL_DRYNESS_V1` | `RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING` | `compound_state, spei_3, ssmi_rootzone_1, t2m_anomaly_c, flash_drought_pilot_flag` |
| `LANDSLIDE` | `DR7_TO_LANDSLIDE_POST_DROUGHT_RECOVERY_V1` | `RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING` | `ssmi_rootzone_1, sri_1, drought_termination_flag, post_drought_wetting_transition` |
| `FLOOD` | `DR7_TO_FLOOD_DROUGHT_TO_FLOOD_WHIPLASH_V1` | `RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING` | `spi_1, spi_3, sri_1, compound_drought_termination_ym, soil_crusting_antecedent_dryness_context` |
| `METEOROLOGY` | `DR7_TO_METEOROLOGY_HEATWAVE_DROUGHT_V1` | `RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING` | `compound_hot_dry_flag, t2m_anomaly_c, spei_1, spi_1, met4r_heatwave_alignment_context` |
