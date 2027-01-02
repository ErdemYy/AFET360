# AFET360 — MODEL-03E: `LS-P1R` 5-Yöntemli PU Öğrenme İyileştirme Raporu

- **Tarih:** 2 Ocak 2027
- **Run ID:** `ls-p1r-20270102T104357Z-0541bede` *(Önceki `LS-P1` `ls-p1-20261230T143047Z-b8db2e14` korunarak ayrı `models/landslide_p1r/` dizinine kaydedildi)*
- **Yeniden Kullanılan Doğrulama Beyanı:** `5` pozitif `5 km` mekânsal blok `LS-P1`'den yeniden kullanılmıştır; **yeni görülmemiş bağımsız doğrulama verisi değildir**.
- **Sınırlar:** `LightGBM` engelli (`lightgbm_blocked=true`), `0` sentetik heyelan, `0` sahte negatif, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, Rize pilotu kapsamı.

---

## 1. 5 Yöntemin Mekânsal 5-Katlı CV ve Pooled OOF Karşılaştırması

| Yöntem | 5-Fold CV P-vs-U Rank AUC ($\mu \pm \sigma$) | CV Top-%5 Enr. | CV Top-%10 Enr. | CV Top-%20 Enr. ($\mu \pm \sigma$) | Pooled OOF Rank AUC | Pooled Top-%5 Enr. (Recall) | Pooled Top-%10 Enr. (Recall) | Pooled Top-%20 Enr. (Recall) | Reload Parity (`<=1e-6`) & SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `slope_frequency_ratio` *(Ref.)* | `0,4096 ± 0,3241` | `0,0000` | `2,3330` | `1,1655 ± 1,9418` | `0,3899` | `0,0000` (`0,0000`) | `0,2326` (`0,0233`) | `0,2326` (`0,0465`) | `0.0` · `cdc1abb8...` |
| **`pu_logistic_regression`** *(CV AUC En İyi)* | **`0,6995 ± 0,1755`** | `3,5151` | `1,9660` | **`1,4060 ± 1,9597`** | `0,5296` | `5,1048` (`0,2558`) | `2,7907` (`0,2791`) | `1,9767` (`0,3953`) | `0.0` · `93f0bc22...` |
| `pu_random_forest` | `0,5648 ± 0,2481` | `3,2674` | `2,1756` | `1,3747 ± 1,9506` | `0,6225` | `1,8563` (`0,0930`) | `1,8605` (`0,1860`) | `1,3953` (`0,2791`) | `5.55e-16` · `d5c18255...` |
| `pu_hist_gradient_boosting` | `0,6036 ± 0,1920` | `1,8195` | `1,7781` | `1,3747 ± 1,9506` | `0,5824` | `2,3203` (`0,1163`) | `2,0930` (`0,2093`) | `1,8605` (`0,3721`) | `0.0` · `6327739a...` |
| **`pu_bagging_rf`** *(Bagging PU, Pooled En İyi)* | `0,5621 ± 0,2770` | **`4,0106`** | **`2,5515`** | `1,3022 ± 1,6947` | **`0,7808`** | **`6,0329`** (`0,3023`) | **`4,1860`** (`0,4186`) | **`2,3256`** (`0,4651`) | `0.0` · `8003b1e3...` |

---

## 2. Dürüst Bilimsel Karşılaştırma (`LS-P1` vs `LS-P1R`)

- **Bagging PU (`pu_bagging_rf`, Mordelet & Vert 2014):** Pooled OOF Rank AUC'yi `0,7808`'e ve Top-%5/%10/%20 zenginleştirmesini **`6,03× / 4,19× / 2,33×`** düzeyine yükseltmiş, fold-arası Top-%20 varyansını (`± 1,6947`) düşürmüştür.
- **PU Logistic Regression (`pu_logistic_regression`):** Ağırlıksız 5-katlı ortalama CV Rank AUC'de en kararlı modeldir (`0,6995 ± 0,1755`), çünkü `1–2` pozitifli dış fold'larda doğrusal düzenlileştirme ağaç modellerine göre daha az aşırı uyum göstermektedir.
- **Nihai Bilimsel Karar:** Yalnızca `5` pozitif `5 km` bloğu bulunduğundan ve bunlar `LS-P1`'den yeniden kullanıldığından istatistiksel olarak kanıtlanmış yeni ulusal üstünlük iddia edilmez; hem `LS-P1` referansı hem `LS-P1R` araştırma artifact'ı ayrı olarak korunur.
