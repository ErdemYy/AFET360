# AFET360 — Kuraklık Evapotranspirasyon, İklimsel Su Dengesi ve SPEI API Sözleşmesi (DROUGHT-3)

**Faz:** DROUGHT-3  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Ön Ek (Prefix):** `/api/v1/drought`  
**Toplam Kuraklık GET Endpoint Sayısı:** 71 (53 mevcut + 18 yeni DROUGHT-3 salt okunur GET endpoint)  
**Yazma / Mutasyon Endpoint Sayısı:** 0 (`POST` / `PUT` / `PATCH` / `DELETE` yok)  
**Veritabanı Migration Bağımlılığı:** `dr_0004_evapotranspiration_spei` (ebeveyn: `dr_0003_meteorological_drought`)  
**Resmî Kuraklık İlanı:** `official_drought_declaration = false` | `operational_drought_declaration = false` | `MODEL_NOT_TRAINED` | `NOT_MODEL_READY`

---

## 1. Kapsam ve Geriye Uyumluluk

- DROUGHT-0R (13), DROUGHT-1R (+20 = 33) ve DROUGHT-2R (+20 = 53) kapsamındaki tüm mevcut 53 salt okunur GET endpoint sözleşmesi **kırılmadan korunmuştur**.
- DROUGHT-3 ile 18 yeni salt okunur GET endpoint eklenmiştir; toplam kuraklık API yüzeyi **71 GET endpoint** olmuştur.
- Tüm yeni endpoint'ler varsayılan olarak `include_synthetic = false` filtresini uygular; sentetik test verileri gerçek bilimsel araştırma çıktılarıyla karıştırılmaz.
- Sayfalama (`limit` ∈ [1, 200], `offset` ≥ 0) tüm satır döndüren endpoint'lerde `COUNT(*)` ile aynı `WHERE` koşullarını kullanır.
- Hiçbir endpoint ham ikili NetCDF/NPZ verisi (`BYTEA`) döndürmez; yalnızca metaveri, özet, zaman serisi, doğrulama ve kalite kayıtlarını sunar.

---

## 2. Yeni DROUGHT-3 Salt Okunur GET Endpoint Listesi (18 Endpoint)

| # | HTTP | Endpoint Yolu | Açıklama ve Temel Korumalar |
|---|---|---|---|
| 1 | `GET` | `/api/v1/drought/evapotranspiration/methods` | Kayıtlı 5 ET0/PET yöntemini ve hazırlık durumlarını (`APPROXIMATE_METHOD`, `READY_RESEARCH`, `INSUFFICIENT_INPUTS`) döndürür. `pev_equals_fao56_et0: false`. |
| 2 | `GET` | `/api/v1/drought/evapotranspiration/readiness` | Değişken bazlı girdi hazırlık matrisini (`drought_et_input_readiness`) listeler. `missing_inputs_never_claimed_complete: true`. |
| 3 | `GET` | `/api/v1/drought/evapotranspiration/summary` | Ulusal (`entity_type='NATIONAL'`) ET0/PET aylık özetlerini yöntem bazında döndürür (`method_id` filtresi). |
| 4 | `GET` | `/api/v1/drought/evapotranspiration/timeseries` | Varlık (`entity_id`), yöntem (`method_id`) ve tarih aralığı (`start_ym`, `end_ym`) bazında ET0/PET ve VPD zaman serisi. |
| 5 | `GET` | `/api/v1/drought/evapotranspiration/provider-pev` | Sağlayıcı tanımlı ERA5-Land `pev` (parametre `228251`, açık su/tava eşdeğeri, işaret çevrilmiş) zaman serisi. `is_fao56_reference_et0: false`. |
| 6 | `GET` | `/api/v1/drought/water-balance` | İklimsel su dengesi (`D = P - ET0`) kayıtlarını (`drought_climatic_water_balance`) aktif V2 yağış baseline'ı ile eşleştirilmiş olarak döndürür. `negative_water_balance_preserved: true`. |
| 7 | `GET` | `/api/v1/drought/water-balance/anomalies` | Referans ortalamasına göre mutlak su dengesi anomalisi (`anomaly_d_mm`) ve kümülatif açık (`cumulative_deficit_d_mm`). `misleading_zero_mean_percent_anomaly_omitted: true`. |
| 8 | `GET` | `/api/v1/drought/spei/baselines` | SPEI araştırma referans dönemlerini, 5 ayrı SHA-256 hash zincirini ve `global_system_baseline_frozen: false` bayrağını listeler. |
| 9 | `GET` | `/api/v1/drought/spei/timeseries` | SPEI-1/3/6/9/12/24 zaman serileri (`spei_baseline_id`, `entity_id`, `window_months`, `start_ym`, `end_ym` filtreleri). |
| 10 | `GET` | `/api/v1/drought/spei/spatial-summaries` | Mekânsal aggregation özetleri; `aggregation_approach` filtresi ile farklı yöntemleri ayırır ve çift payda (`total_target_area_km2`, `valid_data_area_km2`) raporlar. |
| 11 | `GET` | `/api/v1/drought/spei/provinces` | 81 il için SPEI özetleri (`entity_type='PROVINCE'`, `administrative_layer: "81_PROVINCES_REUSED"`). |
| 12 | `GET` | `/api/v1/drought/spei/basins` | 115 HydroBASINS EU L6 araştırma alt havzası için SPEI özetleri (`not_official_25_sygm_basins: true`). |
| 13 | `GET` | `/api/v1/drought/spei/episodes` | SPEI araştırma kuraklık epizotları (`episode_category: "RESEARCH_INDICATOR_EPISODE"`, sansürleme bayrakları: `left_censored`, `right_censored`, `missing_data_interrupted`, `recovery_confirmed`). |
| 14 | `GET` | `/api/v1/drought/spei/spi-comparison` | SPI–SPEI karşılaştırma istatistikleri (`period_tag`: `reference` vs `evaluation`, Pearson/Spearman, `mean_spei_minus_spi`, `dry_threshold_agreement_fraction`). `attribution_claim: false`. |
| 15 | `GET` | `/api/v1/drought/spei/validation` | Harici sayısal doğrulama (izole SciPy 1.15.2 vb.) sonuç kayıtlarını listeler. |
| 16 | `GET` | `/api/v1/drought/spei/data-quality` | Pencere bazında uygun/dışlanan hücre sayıları, başarılı/başarısız fitler, alt/üst kuyruk kırpma (`lower_tail_clipped`, `upper_tail_clipped`) ve `out_of_support_count`. |
| 17 | `GET` | `/api/v1/drought/spei/map/layers` | Harita katmanı metaverisi (`is_tile_endpoint: false`, il ve HydroBASINS L6 araştırma katmanları). |
| 18 | `GET` | `/api/v1/drought/spei/limitations` | ET0 yaklaşıklığı, `pev` ayrımı, Thornthwaite keşifsel ayrımı, out-of-support maskeleme ve bilimsel sınır beyanları. |

---

## 3. Bilimsel Güvenlik ve Revision Sözleşmesi

1. **Aktif Yağış Revision Kilidi:** `/water-balance` ve tüm `/spei/*` endpoint'leri yalnızca onarılmış V2 yağış referansına (`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`) bağlı SPEI baseline'larını varsayılan olarak sorgular (`ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1`). Hatalı V1 yağış evaluation çıktıları SPEI hesabına dahil edilmez.
2. **Yöntem Ayrımı:** FAO-56 aylık yaklaşık ET0, sağlayıcı açık su `pev` ve keşifsel Thornthwaite PET çıktıları aynı `method_id` veya `spei_baseline_id` altında birleştirilmez.
3. **Veritabanı Rolü:** `afet360_app` rolü tüm yeni `drought.*` tablolarında yalnızca `SELECT` yetkisine sahiptir.
