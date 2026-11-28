# AFET360 — WF-4D-PREP Sentetik Değerlendirme Doğrulama Raporu (`v3`)

> [!WARNING]
> Bu belgedeki **tüm sayısal sonuçlar tamamen sentetik (`DataOrigin.SYNTHETIC`, `wf-4d-prep.synthetic-evaluation.v3`) verilerden** elde edilmiştir. Gerçek Muğla orman yangını modeli veya tez bulgusu değildir.

## 1. Sentetik v3 Değerlendirme Fikstürü (`synthetic_v3.py`)

Mevcut v1 (`WF-4B-PREP`) ve v2 (`WF-4C-PREP`) fikstürlerine dokunulmadan, 5-bölüm protokolünü ve mekânsal dışarıda bırakmayı (spatial holdout) doğrulamak için ayrı sürümlü `wf-4d-prep.synthetic-evaluation.v3` fikstürü oluşturulmuştur:

- **Hücre ağı:** 24 sentetik hücre, 6 mekânsal blok (1 tampon blok + 3 kıyı düşük piksel hücresi dahil).
- **Zaman kapsamı:** 2022–2025 arası 50 tarih (`wc2021` `valid_end = 2021-12-31` sonrası strict as-of uyumlu).
- **Beş ayrık kronolojik bölüm:** `TRAIN`, `MODEL_SELECTION_VALIDATION`, `CALIBRATION`, `THRESHOLD_SELECTION`, `HELD_OUT_TEST` (sınırlarda 24/48/72 saat ufuk temizliği ve küme ayrıklığı garantili).
- **Gerçekçi payda kirleticileri:** Her ufukta kontrollü oranda `UNKNOWN` ve `INSUFFICIENT_OBSERVATION` örnekleri içerir.

## 2. Payda Muhasebesi Özeti (`HELD_OUT_TEST`, `seed=2042`)

| Ufuk | Toplam Aday | Uygun (`eligible`) | Pozitif | Gözlenen Negatif | Prevalans | Dışlanan Toplam | `UNKNOWN` | `INSUFFICIENT_OBS` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **24h** | 168 | 138 | 17 | 121 | 0.1232 | 30 | 7 | 23 |
| **48h** | 168 | 142 | 36 | 106 | 0.2535 | 26 | 6 | 20 |
| **72h** | 168 | 143 | 44 | 99 | 0.3077 | 25 | 6 | 19 |

## 3. 15 Koşuluk Sentetik Değerlendirme Sonuçları (5 Model × 3 Ufuk, `seed=2042`, `replicates=200`)

### 3.1 24 Saat Ufku (`n=138`, `42` mekânsal-zamansal blok, `18` benzersiz hedef küme)

| Model | Seçilen Kalibrasyon | Raw AP | Trap PR-AUC | ROC-AUC | Cal AP | Raw Brier | Cal Brier | BSS vs Clim | Raw LogLoss | Cal LogLoss | Eşik (`MAX_F1`) | P / R / F1 | Olay Küme Recall | Epizot Prec |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `CLIMATOLOGY_BASELINE` | `ISOTONIC` | 0.3791 | 0.3822 | 0.6750 | 0.3569 | 0.1080 | 0.0956 | +0.0000 | 0.3829 | 1.6819 | 1.0000 | 1.000 / 0.118 / 0.211 | 0.1111 | 1.0000 |
| `LOGISTIC_REGRESSION` | `ISOTONIC` | 0.1614 | 0.1456 | 0.5741 | 0.1382 | 0.1766 | 0.1130 | -0.1815 | 0.5279 | 1.0647 | 0.1000 | 0.156 / 0.294 / 0.204 | 0.2778 | 0.1852 |
| `RANDOM_FOREST` | `ISOTONIC` | 0.2720 | 0.2641 | 0.5425 | 0.1881 | 0.1304 | 0.1075 | -0.1248 | 0.4314 | 0.3810 | 0.1300 | 0.188 / 0.176 / 0.182 | 0.1667 | 0.1875 |
| `XGBOOST_CPU` | `ISOTONIC` | 0.2100 | 0.1996 | 0.5970 | 0.1908 | 0.1085 | 0.1116 | -0.1671 | 0.3809 | 0.6280 | 0.1600 | 0.182 / 0.118 / 0.143 | 0.1111 | 0.1818 |
| `LIGHTGBM_CPU` | `RAW_UNCALIBRATED` | 0.2092 | 0.1977 | 0.5678 | 0.2092 | 0.1119 | 0.1119 | -0.1709 | 0.4178 | 0.4178 | 0.2238 | 0.286 / 0.118 / 0.167 | 0.1111 | 0.2857 |

### 3.2 48 Saat Ufku (`n=142`, `42` blok, `30` benzersiz hedef küme)

| Model | Seçilen Kalibrasyon | Raw AP | Trap PR-AUC | ROC-AUC | Cal AP | Raw Brier | Cal Brier | BSS vs Clim | Raw LogLoss | Cal LogLoss | Eşik (`MAX_F1`) | P / R / F1 | Olay Küme Recall | Epizot Prec |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `CLIMATOLOGY_BASELINE` | `RAW_UNCALIBRATED` | 0.4340 | 0.4386 | 0.5691 | 0.4340 | 0.2004 | 0.2004 | +0.0000 | 0.6202 | 0.6202 | 0.0738 | 0.254 / 1.000 / 0.404 | 1.0000 | 0.2667 |
| `LOGISTIC_REGRESSION` | `PLATT_SIGMOID` | 0.2948 | 0.2827 | 0.5613 | 0.2948 | 0.2276 | 0.2087 | -0.0415 | 0.6483 | 0.6475 | 0.0797 | 0.262 / 0.778 / 0.392 | 0.7667 | 0.2593 |
| `RANDOM_FOREST` | `PLATT_SIGMOID` | 0.3104 | 0.2977 | 0.5896 | 0.3104 | 0.1985 | 0.2141 | -0.0682 | 0.5848 | 0.6883 | 0.0660 | 0.286 / 0.667 / 0.400 | 0.7000 | 0.2836 |
| `XGBOOST_CPU` | `RAW_UNCALIBRATED` | 0.3105 | 0.2951 | 0.5718 | 0.3105 | 0.1974 | 0.1974 | +0.0149 | 0.5947 | 0.5947 | 0.1856 | 0.297 / 0.611 / 0.400 | 0.6333 | 0.2698 |
| `LIGHTGBM_CPU` | `RAW_UNCALIBRATED` | 0.3041 | 0.2891 | 0.5597 | 0.3041 | 0.2058 | 0.2058 | -0.0268 | 0.6353 | 0.6353 | 0.1127 | 0.272 / 0.694 / 0.391 | 0.7333 | 0.2740 |

### 3.3 72 Saat Ufku (`n=143`, `42` blok, `34` benzersiz hedef küme)

| Model | Seçilen Kalibrasyon | Raw AP | Trap PR-AUC | ROC-AUC | Cal AP | Raw Brier | Cal Brier | BSS vs Clim | Raw LogLoss | Cal LogLoss | Eşik (`MAX_F1`) | P / R / F1 | Olay Küme Recall | Epizot Prec |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `CLIMATOLOGY_BASELINE` | `RAW_UNCALIBRATED` | 0.5122 | 0.5237 | 0.6191 | 0.5122 | 0.2177 | 0.2177 | +0.0000 | 0.6371 | 0.6371 | 0.1100 | 0.308 / 1.000 / 0.471 | 1.0000 | 0.2952 |
| `LOGISTIC_REGRESSION` | `ISOTONIC` | 0.4006 | 0.3866 | 0.6116 | 0.3596 | 0.2304 | 0.2237 | -0.0271 | 0.6537 | 0.8727 | 0.2121 | 0.347 / 0.750 / 0.475 | 0.8235 | 0.3333 |
| `RANDOM_FOREST` | `PLATT_SIGMOID` | 0.4569 | 0.4409 | 0.6536 | 0.4569 | 0.2075 | 0.2156 | +0.0101 | 0.6046 | 0.6339 | 0.1674 | 0.378 / 0.636 / 0.475 | 0.6765 | 0.3387 |
| `XGBOOST_CPU` | `RAW_UNCALIBRATED` | 0.4661 | 0.4560 | 0.6201 | 0.4661 | 0.2069 | 0.2069 | +0.0498 | 0.6132 | 0.6132 | 0.3899 | 0.447 / 0.386 / 0.415 | 0.4706 | 0.4167 |
| `LIGHTGBM_CPU` | `PLATT_SIGMOID` | 0.4399 | 0.4241 | 0.6253 | 0.4399 | 0.2088 | 0.2193 | -0.0071 | 0.6293 | 0.6478 | 0.1943 | 0.521 / 0.568 / 0.544 | 0.6471 | 0.4762 |

## 4. Eşleştirilmiş Blok Bootstrap, Mekânsal Holdout ve Risk–Coverage Gözlemleri

- **Kalibrasyon etkisi (24h):** `LOGISTIC_REGRESSION` kalibrasyonu Brier skorunu `0.1766 -> 0.1130` iyileştirmiştir ($\Delta = -0.0636$, %95 GA `[-0.0976, -0.0288]`).
- **Ağaç modelleri vs Lojistik Regresyon (72h AP):** `XGBOOST_CPU` ($+0.1065$, GA `[+0.0330, +0.2240]`), `RANDOM_FOREST` ($+0.0973$, GA `[+0.0176, +0.2223]`), `LIGHTGBM_CPU` ($+0.0803$, GA `[+0.0071, +0.2029]`).
- **Mekânsal Dışarıda Bırakma (24h `SPATIAL_BLOCK_HOLDOUT`):** `1` tampon blok (`200` örnek) temizlenmiş (`TRAIN=600, VALIDATION=200, TEST=200, PURGED_BUFFER=200`), `CLIMATOLOGY_BASELINE` görülmemiş hücre fallback'i (`unseen_cell_fallback_verified=true`) doğrulanmıştır (`142` uygun / `58` dışlanan; `AP=0.1345`, `ROC-AUC=0.4899`, `Brier=0.1222`; `LOGISTIC_REGRESSION` `AP=0.1241`, `Brier=0.2615`).
- **Risk–Coverage (24h `XGBOOST_CPU`):** Kapsama `1.00 -> 0.92 -> 0.48` indikçe seçici hata `0.1739 -> 0.1181 -> 0.0909`, seçici Brier `0.1116 -> 0.1091 -> 0.0866` düşmüştür. 72h $c=0.45$ noktasında tam kaçınma (`coverage=0.0`, `risk=None`) sıfıra bölme hatası olmadan yönetilmiştir.
- **Kaynak ve süre:** Toplam 15 koşu + 30 kalibrasyon + 36 eşleştirilmiş bootstrap (200 tekrar) + mekânsal holdout = **5.69 s** duvar saati, tepe işlem belleği **212.75 MiB** (`<< 1 GiB` tercih / `2 GiB` sert sınır), CPU thread `2`, GPU `False`, disk **1.25 MiB** (`15/15` SHA-256 `PASS`).
