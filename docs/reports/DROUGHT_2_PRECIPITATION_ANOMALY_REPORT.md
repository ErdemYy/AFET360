# DROUGHT-2 — Yağış Anomalileri, Yüzdelikler ve Yağış Açığı Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Referans Dönemi:** `1991–2020` (360 ay, takvim ayına özgü ortalama ve medyan)
- **Değerlendirme Dönemi:** `2021–2025` (60 ay)

## 1. Yöntem ve Sıfır Bölme Koruması
`compute_precipitation_anomalies()` her takvim ayı ve pencere için:
- `observed_mm`, `reference_mean_mm`, `reference_median_mm`
- `absolute_anomaly_mm = observed - ref_mean`
- `percent_anomaly` ve `percent_of_normal`: yalnızca `reference_mean_mm > 0` ise hesaplanır; `reference_mean_mm == 0` olduğunda `NULL` döner (sıfıra bölme yasaktır).
- `empirical_percentile`: 1991–2020 referans örneklemi içindeki sıralı yüzdelik.
- `deficit_mm = max(0, ref_mean - observed)` (negatif olmayan açık konvansiyonu) ve `cumulative_deficit_mm` (eksik ay veya normal üstü yağışta sıfırlanır).

## 2. Ulusal Geçerli Kara Alanı 2021 İlk 6 Ay Örneği (ERA5-Land, mm/ay)

| Yıl-Ay | Gözlenen (mm) | Ref. Ort. (mm) | Ref. Medyan (mm) | Mutlak Anomali (mm) | Normalin %'si | Ampirik Yüzdelik | Açık (mm) | Kümülatif Açık (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021-01 | 106,94 | 81,55 | 79,35 | +25,39 | 131,13% | 83,33 | 0,00 | 0,00 |
| 2021-02 | 44,33 | 72,65 | 74,79 | −28,32 | 61,02% | 13,33 | 28,32 | 28,32 |
| 2021-03 | 108,10 | 81,28 | 79,06 | +26,83 | 133,01% | 90,00 | 0,00 | 0,00 |
| 2021-04 | 55,47 | 77,59 | 77,53 | −22,13 | 71,49% | 16,67 | 22,13 | 22,13 |
| 2021-05 | 34,80 | 74,31 | 69,27 | −39,51 | 46,83% | 0,00 | 39,51 | 61,64 |
| 2021-06 | 42,28 | 44,19 | 41,32 | −1,91 | 95,68% | 53,33 | 1,91 | 63,55 |

## 3. Yıllık Toplam Bağlamı (ERA5-Land)
1991–2020 ulusal yıllık yağış ortalaması yaklaşık `690 mm` iken, değerlendirme döneminde 2021 `630 mm`, 2022 `538 mm`, 2023 `400 mm`, 2024 `611 mm` ve 2025 `540 mm` olarak ölçülmüştür. Bu bulgu ERA5-Land yeniden analizine özgüdür ve bağımsız uydu/istasyon ürünüyle doğrulanmamıştır.
