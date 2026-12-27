# AFET360 — AVALANCHE-4 Yöntem, Eşik ve Girdi Duyarlılık Analizi Raporu

**Tarih:** 27 Aralık 2026 · **Pilot Kapsamı:** `van_bahcesaray` (alpin, az orman) ve `rize_kackar` (yüksek orman/eğimli dağlık)

| Pilot | Boyut | Varyant | Referans Alan (km²) | Varyant Alan (km²) | Fark (km²) | Fark (%) | Mekânsal Uyum (IoU) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `van_bahcesaray` | `slope_range` | `BROAD_25_60` | `97.3219` | `101.0655` | `+3.7436` | `3.85` | `0.963` |
| `van_bahcesaray` | `slope_range` | `CORE_30_50` | `97.3219` | `93.6278` | `-3.6941` | `-3.8` | `0.962` |
| `van_bahcesaray` | `fuzzy_rule` | `FUZZY_GAMMA_0.80` | `97.3219` | `67.3667` | `-29.9551` | `-30.78` | `0.6922` |
| `van_bahcesaray` | `fuzzy_rule` | `FUZZY_AND_MIN` | `97.3219` | `51.5608` | `-45.7610` | `-47.02` | `0.5298` |
| `van_bahcesaray` | `score_threshold` | `THRESHOLD_0.40` | `97.3219` | `109.3864` | `+12.0645` | `12.4` | `0.8897` |
| `van_bahcesaray` | `score_threshold` | `THRESHOLD_0.60` | `97.3219` | `69.2412` | `-28.0807` | `-28.85` | `0.7115` |
| `van_bahcesaray` | `forest_attenuation` | `ALPHA_0.00` | `97.3219` | `103.1810` | `+5.8592` | `6.02` | `0.9432` |
| `van_bahcesaray` | `forest_attenuation` | `ALPHA_0.40` | `97.3219` | `99.3615` | `+2.0397` | `2.1` | `0.9795` |
| `van_bahcesaray` | `forest_attenuation` | `ALPHA_0.80` | `97.3219` | `96.7361` | `-0.5858` | `-0.6` | `0.994` |
| `van_bahcesaray` | `snow_climate_envelope` | `SWE_FULL_10MM` | `97.3219` | `97.3219` | `+0.0000` | `0.0` | `1.0` |
| `van_bahcesaray` | `snow_climate_envelope` | `SWE_FULL_50MM` | `97.3219` | `97.3219` | `+0.0000` | `0.0` | `1.0` |
| `van_bahcesaray` | `input_coverage` | `TERRAIN_MULTIVARIATE_NO_FOREST_SNOW` | `97.3219` | `67.0866` | `-30.2352` | `-31.07` | `0.6893` |
| `rize_kackar` | `slope_range` | `BROAD_25_60` | `101.7481` | `103.6619` | `+1.9138` | `1.88` | `0.9815` |
| `rize_kackar` | `slope_range` | `CORE_30_50` | `101.7481` | `99.4415` | `-2.3066` | `-2.27` | `0.9773` |
| `rize_kackar` | `fuzzy_rule` | `FUZZY_GAMMA_0.80` | `101.7481` | `61.3058` | `-40.4423` | `-39.75` | `0.6025` |
| `rize_kackar` | `fuzzy_rule` | `FUZZY_AND_MIN` | `101.7481` | `46.8617` | `-54.8864` | `-53.94` | `0.4606` |
| `rize_kackar` | `score_threshold` | `THRESHOLD_0.40` | `101.7481` | `107.7277` | `+5.9796` | `5.88` | `0.9445` |
| `rize_kackar` | `score_threshold` | `THRESHOLD_0.60` | `101.7481` | `64.4559` | `-37.2922` | `-36.65` | `0.6335` |
| `rize_kackar` | `forest_attenuation` | `ALPHA_0.00` | `101.7481` | `101.7633` | `+0.0152` | `0.01` | `0.9999` |
| `rize_kackar` | `forest_attenuation` | `ALPHA_0.40` | `101.7481` | `101.7597` | `+0.0116` | `0.01` | `0.9999` |
| `rize_kackar` | `forest_attenuation` | `ALPHA_0.80` | `101.7481` | `101.7395` | `-0.0087` | `-0.01` | `0.9999` |
| `rize_kackar` | `snow_climate_envelope` | `SWE_FULL_10MM` | `101.7481` | `101.7481` | `+0.0000` | `0.0` | `1.0` |
| `rize_kackar` | `snow_climate_envelope` | `SWE_FULL_50MM` | `101.7481` | `101.7481` | `+0.0000` | `0.0` | `1.0` |
| `rize_kackar` | `input_coverage` | `TERRAIN_MULTIVARIATE_NO_FOREST_SNOW` | `101.7481` | `62.2093` | `-39.5389` | `-38.86` | `0.6114` |
