# AFET360 — DROUGHT-3 İklimsel Su Dengesi (P − ET0) Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Denklem:** $D = P - ET_0$ (V2 onarılmış ERA5-Land yağışı ve FAO-56 aylık yaklaşık $ET_0$)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Ulusal Yıllık İklimsel Su Dengesi Özeti (8.258 Geçerli Kara Hücresi)

| Dönem / Yıl | Yağış $P$ (mm) | FAO-56 Yakl. $ET_0$ (mm) | İklimsel Su Dengesi $D = P - ET_0$ (mm) | 1991–2020 Normaline Göre Mutlak Sapma $\Delta D$ (mm) |
|---|---:|---:|---:|---:|
| **1991–2020 Referans** | 702,52 | 757,64 | **-55,13** | `0,00` |
| **2021** | 654,23 | 789,22 | **-135,00** | `-79,87` |
| **2022** | 633,30 | 776,26 | **-142,96** | `-87,83` |
| **2023** | 800,64 | 762,47 | **+38,17** | `+93,30` |
| **2024** | 686,83 | 793,72 | **-106,89** | `-51,76` |
| **2025** | 547,74 | 810,34 | **-262,60** | **`-207,47`** |

---

## 2. Bilimsel Yorumlama ve Korumalar

1. **Negatif Değerlerin Korunması:** Türkiye ulusal ortalamasında 1991–2020 normal su dengesi `-55,13 mm/yıl` olarak negatiftir; negatif $D$ değerleri hiçbir aşamada sıfıra kırpılmaz (`negative_water_balance_preserved = true`).
2. **Yüzde Anomali Yasağı:** $D$'nin uzun dönem ortalaması sıfıra yakın (veya negatif/pozitif geçişli) olduğundan yüzde anomali ($\Delta D / \bar{D} \times 100$) sayısal olarak yanıltıcıdır; yalnızca **mutlak sapma ($\Delta D$, mm)** ve **kümülatif açık (mm)** raporlanır (`misleading_zero_mean_percent_anomaly_omitted = true`).
3. **2023 Yağış Onarımı Tutarlılığı:** DROUGHT-2R'de onarılan V2 2023 yağışı (`800,64 mm`) sayesinde 2023 yılı `+38,17 mm` ile 2021–2025 arasındaki tek pozitif su dengesi yılıdır (hatalı V1 yağışı kullanılmamıştır).
4. **2025 Bileşik Su Açığı:** 2025 yılında hem yağışın `547,74 mm`'ye gerilemesi (`-154,78 mm`) hem de `ET0`'ın `810,34 mm`'ye yükselmesi (`+52,70 mm`) sonucunda ulusal su dengesi `-262,60 mm`'ye (normale göre `-207,47 mm` açık) inmiştir.
