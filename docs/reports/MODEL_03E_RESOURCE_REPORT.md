# AFET360 — MODEL-03E: Kaynak Kullanımı ve Artifact SHA-256 Raporu

- **Tarih:** 2 Ocak 2027
- **Çalışma Ortamı:** İzole yerel CPU (`<= 2` thread, Kaggle kullanılmadı)

---

## 1. Kaynak ve Transfer Muhasebesi

| Kalem | Limit | Gerçekleşen | Durum |
| --- | ---: | ---: | :-: |
| Yeni harici veri indirmesi (VIIRS / DEM / GFS / heyelan) | `0 B` | **`0 B`** | **PASS** |
| CPU thread tavanı | `<= 2` | **`2`** | **PASS** |
| Gerçek OS Peak RSS | `<= 2.048 MiB` (`2 GiB`) | **`127,672 MiB`** | **PASS** |
| Toplam duvar süresi (`LS-P1R` 5 model + parite) | — | **`7,188 s`** | **PASS** |
| Maksimum uçtan uca reload paritesi (`<= 1e-6`) | `<= 1e-6` | **`5.5511e-16`** | **PASS** |

---

## 2. Yeni `LS-P1R` Artifact SHA-256 Kayıtları (`.local/model02_work/models/landslide_p1r/ls-p1r-20270102T104357Z-0541bede/`)

- `artifact_manifest.json`: SHA-256 `cca26fa181e2d67d554ab3b10dbdb4254ab8dacb4f35152f0a2e4171d7b98925`
- `pu_logistic_regression.model.npz` *(CV Rank AUC seçilen)*: SHA-256 `93f0bc22979767cbe2efd26589446d37ba65623265c79359a95a1ac9f20de8a2`
- `pu_bagging_rf.model.npz` *(Pooled OOF en yüksek)*: SHA-256 `8003b1e31b3b94a9...`
- `pu_random_forest.model.npz`: SHA-256 `d5c18255b0d66ac1...`
- `pu_hist_gradient_boosting.model.npz`: SHA-256 `6327739af78e4359...`
- `slope_frequency_ratio.model.npz`: SHA-256 `cdc1abb8cfc6172a...`
- `MODEL_CARD.md` + `ls_p1r_study_results.json` (tam SHA-256 manifest içinde kayıtlı).
