# AFET360 Deprem Modülü — Sismisite Analitiği Raporu (EQ-4)

**Algoritma:** `eq4.seismicity_analytics.v1` · **Kapsam:** Gutenberg–Richter $a$/$b$, sismisite hızı, derinlik dağılımı, olaylar arası süre (inter-event time)

---

## 1. Gerçek Cohort Gutenberg–Richter ve Belirsizlik Sonuçları

| Cohort | Ölçek | $M_c$ | $N$ | $\hat{b}$ | IID %95 CI | Blok Bootstrap %95 CI | $a_{\text{ann}}$ | Bilimsel Durum |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | --- |
| **C1 Ege 2000+** | `ML_FAMILY` | `3.5` | 2.361 | `1,8236` | `[1,7677, 1,8894]` | `[1,7058, 1,9393]` | `8,3258` | `CENSORED_THRESHOLD_ONLY` *(yüksek $M$'de `Mw` geçişi nedeniyle dikleşmiş kuyruk)* |
| **C1 Ege 2000+** | `MB_FAMILY` | `4.3` | 380 | `2,1292` | `[1,9567, 2,3356]` | `[1,6861, 2,4185]` | `10,3054` | `VALID` |
| **C1 Ege 2000+** | `MW_FAMILY` | `3.5` | 2.367 | `0,6694` | `[0,6481, 0,6917]` | `[0,6267, 0,7211]` | `4,2871` | `CENSORED_THRESHOLD_ONLY` |
| **C4 Muğla M≥2** | `ML_FAMILY` | `2.0` | **35.116** | **`1,1380`** | `[1,1276, 1,1483]` | **`[1,0922, 1,1847]`** | `5,5935` | `CENSORED_THRESHOLD_ONLY` |
| **C4 Muğla M≥2** *(ambig. hariç)* | `ML_FAMILY` | `2.0` | **35.053** | **`1,1392`** | `[1,1304, 1,1491]` | **`[1,0937, 1,1856]`** | `5,5951` | `CENSORED_THRESHOLD_ONLY` (`Δb = +0,0012` kararlı) |
| **C4 Muğla M≥2** | `MB_FAMILY` | `3.5` | 336 | **`1,0541`** | `[0,9632, 1,1506]` | `[0,9661, 1,1361]` | `4,9875` | **`VALID`** |
| **C4 Muğla M≥2** | `MW_FAMILY` | `3.6` | 606 | **`0,8142`** | `[0,7618, 0,8765]` | `[0,7531, 0,8904]` | `4,4857` | **`VALID`** |
| **C5 1970–1999** | `MB`/`MS`/`MW` | `5.0–5.4` | `< 50` | `None` | `None` | `None` | `None` | `INSUFFICIENT_SAMPLE` |

---

## 2. Sismisite Hızı, Derinlik Semantiği ve Inter-Event Time Sınırları

- **Kısmi Yıl Koruması:** `2026_partial` dönemi (`2026-01-01..2026-11-27T16:00:00Z`) tüm hız serilerinde `is_partial_period = true` olarak ayrılır; tam yıllarla doğrudan kıyaslanmaz.
- **Declustering Ayrımı:** EQ-4 hız serileri artçı sekansları içerir (`aftershock_cluster_note`); declustering EQ-5/EQ-6 kapsamındadır.
- **Derinlik Semantiği:** `depth_fixed = true`, `depth_km = null`, `depth_fixed = null` ve negatif derinlikler ayrı sayılır; eksik derinlikler sıfır olarak kodlanmaz, negatif derinlikler sıfıra kırpılmaz.
- **Inter-Event Time:** Yalnızca tarihsel olaylar arası süre dağılımıdır; sıfır/saniye altı farklar hata olarak silinmez ve **asla deprem geri sayımı veya sonraki deprem tahmini değildir**.
