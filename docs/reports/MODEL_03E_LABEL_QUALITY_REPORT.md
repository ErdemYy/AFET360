# AFET360 — MODEL-03E: Heyelan Etiket Kalitesi, SCAR İhlali ve Sınıf Öncülü Duyarlılık Raporu

- **Tarih:** 2 Ocak 2027
- **Kapsam:** Rize Pilotu (`4.430` yamaç birimi, `43` pozitif, `4.387` etiketsiz, **`0` doğrulanmış negatif**)

---

## 1. Etiket Kalitesi ve SCAR Varsayımı Denetimi

- **Etiketsiz ≠ Negatif:** `4.387` etiketsiz yamaç birimi kesinlikle gerçek negatif olarak kabul edilmez; yapay heyelan veya güvenilir-negatif (pseudo-negative) üretilmez.
- **SCAR Varsayımı İhlali (`VIOLATED_STRONG_SPATIAL_CONCENTRATION_IN_KAPTANPASA`):** Pozitiflerin `32/43`'ü (`%74,4`) tek bir `5 km × 5 km` blokta (Kaptanpaşa vadisi) ve `1.135/1.204` poligon (`%94,3`) tek bir 2017 epizodunda toplanmıştır. Bu durum güçlü mekânsal örnekleme yanlılığı (mapping/event bias) yaratır; bu nedenle skorlar **kalibre edilmiş heyelan olasılığı değil**, yalnızca göreli PU sıralamasıdır (`NOT_CALIBRATED`).
- **Klasik Metrik Yasağı:** Gerçek negatif etiket olmadığından standart precision, specificity (TNR) veya kalibre edilmiş olasılık iddiası üretilmez.

---

## 2. Sınıf Öncülü ($\pi = P(y=1)$) Belirsizlik Duyarlılık Analizi

Gözlemlenen etiketli oran $s = 43 / 4.430 = 0,009707$ sabitken, bilinmeyen gerçek sınıf öncülü $\pi$ değiştikçe ima edilen etiketleme eğilimi $c = s / \pi$ ve etiketsiz kümedeki gizli pozitif kirliliği dramatik biçimde değişmektedir:

| Varsayılan Gerçek Öncül $\pi$ | İma Edilen Etiketleme Eğilimi $c = s/\pi$ | Etiketsiz Kümedeki Gizli Pozitif Oranı | Olasılık Ölçek Çarpanı ($1/c$) |
| ---: | ---: | ---: | ---: |
| `0,01` (`%1`) | `0,9707` | `%0,03` | `1,03×` |
| `0,02` (`%2`) | `0,4853` | `%1,04` | `2,06×` |
| `0,05` (`%5`) | `0,1941` | `%4,07` | `5,15×` |
| `0,10` (`%10`) | `0,0971` | `%9,12` | `10,30×` |
| `0,20` (`%20`) | `0,0485` | `%19,22` | `20,60×` |

**Sonuç:** $\pi$ bilinmeden olasılık ölçeği `1×` ile `20,6×` arasında belirsizdir; bu nedenle `LS-P1` ve `LS-P1R` kesinlikle **`NOT_CALIBRATED`** kalır.
