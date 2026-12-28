# AFET360 — TSUNAMI-1 GEBCO–EMODnet Batimetri Karşılaştırma Raporu (`TSUNAMI_1_BATHYMETRY_COMPARISON_REPORT.md`)

**Karşılaştırma Modu:** **`LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON`**  
**Dikey Datum Uyum Durumu:** `datum_compatible = false` (`GEBCO_2020 MEAN_SEA_LEVEL_MSL` vs `EMODnet DTM 2024 CHART_DATUM_LAT` — doğrulanmış dönüşüm artifact'ı bulunmadığından mutlak hata doğrulaması **DEĞİLDİR**).  
**Zorunlu Bilimsel Beyanlar:** `is_independent_ground_truth_validation = false` · `high_res_treated_as_absolute_truth = false` · `resampling_is_true_downscaling = false` · `seamless_inundation_readiness = NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`.

## 1. Dört Ortak Mekânsal Destekte GEBCO − EMODnet İstatistikleri (m)

| Bölge | Geçerli Örtüşme Alanı (km²) | NoData Oranı | Mean Fark (m) | Median Fark (m) | MAE (m) | RMSE (m) | p05 / p50 / p95 (m) | Sığ Su `0–50 m` MAE (m) | Derin Su `>200 m` MAE (m) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `marmara_and_straits` | `15.384,24` | `0,7006` | `-2,744` | `-0,657` | `5,780` | `12,292` | `-22,08 / -0,66 / +8,17` | `8,063` | `6,610` |
| `aegean_izmir_coasts` | `44.352,45` | `0,6276` | `-5,109` | `-2,210` | `9,578` | `19,996` | `-32,92 / -2,21 / +9,95` | `13,129` | `10,226` |
| `eastern_mediterranean_coasts` | `63.092,46` | `0,4859` | `-5,757` | `-2,366` | `9,324` | `17,506` | `-30,68 / -2,37 / +11,42` | `8,792` | `9,820` |
| `black_sea_turkish_margin` | `118.781,85` | `0,3901` | `+3,988` | `+0,333` | `8,574` | `27,838` | `-10,42 / +0,33 / +26,85` | `6,148` | `9,602` |

**Yorum:** Sığ kıyı bölgelerindeki (`0–50 m`) `6,1–13,1 m` MAE ve Ege/Karadeniz kıta yamacındaki yüksek RMSE (`20–28 m`), GEBCO 15s kaba ızgarasının dar kıyı morfolojisini düzleştirdiğini ve MSL–LAT datum farkının tek başına bu büyüklükte olmadığını gösterir; ancak iki ürün arasındaki kıyas bağımsız hidrografik ölçüm doğrulaması yerine geçmez.
