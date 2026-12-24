# AFET360 — DROUGHT-3 SPI ve SPEI Karşılaştırma Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Karşılaştırılan Ürünler:** DROUGHT-2R V2 SPI (`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`) vs DROUGHT-3 SPEI (`ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1`)  
**Nedensellik İddiası:** `attribution_claim = false` (gözlemsel istatistiksel ayrışma raporu)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Referans (1991–2020) vs Değerlendirme (2021–2025) SPI–SPEI Karşılaştırması

| Pencere | Dönem | Ortak Örnek | Pearson $r$ | Spearman $\rho$ | Ort. $(\text{SPEI} - \text{SPI})$ | Std. $(\text{SPEI} - \text{SPI})$ | Kuru Eşik Uyumu ($\le -1$) | SPEI Daha Kurak Oranı (`SPEI < SPI - 0.25`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **W1** | `1991–2020` (Ref) | 2.972.772 | 0,9384 | 0,9480 | `+0,0073` | 0,3480 | `%93,64` | `%13,05` |
| **W1** | `2021–2025` (Eval) | 494.211 | 0,9142 | 0,9339 | **`-0,0838`** | 0,4780 | `%90,73` | **`%23,19`** |
| **W3** | `1991–2020` (Ref) | 2.972.869 | 0,9598 | 0,9633 | `+0,0050` | 0,2814 | `%95,04` | `%11,39` |
| **W3** | `2021–2025` (Eval) | 494.842 | 0,9460 | 0,9478 | **`-0,1348`** | 0,3763 | `%91,20` | **`%27,17`** |
| **W6** | `1991–2020` (Ref) | 2.972.877 | 0,9655 | 0,9677 | `+0,0016` | 0,2605 | `%95,50` | `%13,12` |
| **W6** | `2021–2025` (Eval) | 494.982 | 0,9584 | 0,9634 | **`-0,1578`** | 0,3321 | `%90,93` | **`%34,01`** |
| **W9** | `1991–2020` (Ref) | 2.972.880 | 0,9659 | 0,9666 | `+0,0008` | 0,2593 | `%95,41` | `%13,97` |
| **W9** | `2021–2025` (Eval) | 495.396 | 0,9653 | 0,9693 | **`-0,1585`** | 0,2938 | `%89,70` | **`%36,95`** |
| **W12** | `1991–2020` (Ref) | 2.972.880 | 0,9649 | 0,9657 | `+0,0004` | 0,2631 | `%95,27` | `%14,69` |
| **W12** | `2021–2025` (Eval) | 495.422 | 0,9659 | 0,9712 | **`-0,1647`** | 0,2868 | `%89,72` | **`%37,59`** |
| **W24** | `1991–2020` (Ref) | 2.972.880 | 0,9601 | 0,9602 | `+0,0007` | 0,2803 | `%94,70` | `%16,36` |
| **W24** | `2021–2025` (Eval) | 495.454 | 0,9585 | 0,9626 | **`-0,2464`** | 0,2801 | `%85,76` | **`%47,52`** |

---

## 2. Temel Bilimsel Bulgular

1. **Referans Dönemi Sıfır Merkezli Tutarlılık:** 1991–2020 referansında tüm 6 pencerede ortalama $(\text{SPEI} - \text{SPI}) \approx 0,0004..0,0073$ ve korelasyon $r = 0,938..0,966$ olup iki indeks referans döneminde beklenen istatistiksel uyumu göstermektedir.
2. **2021–2025 Buharlaşma Talebi Kayması:** 2021–2025 değerlendirme döneminde artan yıllık atmosferik su talebi (`+4,83` ile `+52,70 mm/yıl`) nedeniyle tüm pencerelerde sistematik negatif $(\text{SPEI} - \text{SPI})$ kayması gözlenmektedir; bu fark pencere uzadıkça kümülatif olarak büyüyerek **W12'de `-0,1647`**, **W24'te `-0,2464`** değerine ulaşmaktadır.
3. **Kuru Tarafa Ayrışma Oranı:** 24 aylık ölçekte 2021–2025 hücre-ay gözlemlerinin **`%47,52`'sinde** SPEI, SPI'dan en az `0,25` standart sapma daha kurak sinyal vermektedir (1991–2020 referansında `%16,36`).
4. **Sınır Beyanı:** Bu istatistiksel ayrışma, antropojenik iklim değişikliği atıf (attribution) analizi veya tarımsal verim kaybı kanıtı olarak sunulmaz; yalnızca buharlaşma talebine duyarlı araştırma göstergesi olarak raporlanır.
