# AFET360 — MET-9 Kategorik Eşik Doğrulaması ve Olay Dengesizliği Raporu

**Kapsam:** `HISTORICAL_ARCHIVE_VERIFICATION` (`met9.threshold.v1`)  
**Bilimsel Sınır:** Eşik-altı meteorolojik gözlemler fiziksel afet negatif etiketi değildir (`negative_label_count = 0`).

## 1. 2×2 Kontenjans Tablosu Sonuçları (GFS `0.25°`, 2023–2024)

| Eşik Tanımı | Toplam (`n`) | Hit | Miss | FA | CN | Base Rate | POD | FAR | CSI | Freq. Bias | Specificity |
|-------------|--------------|-----|------|----|----|-----------|-----|-----|-----|------------|-------------|
| `T2m < 0 °C` | 227 | 9 | 4 | 1 | 213 | %5,73 | 0,692 | 0,100 | 0,643 | 0,769 | 0,995 |
| `T2m >= 30 °C` | 227 | 15 | 7 | 0 | 205 | %9,69 | 0,682 | 0,000 | 0,682 | 0,682 | 1,000 |
| `Wind 10m >= 10 m/s` | 228 | 0 | 0 | 3 | 225 | %0,00 | **NULL** | 1,000 | 0,000 | **NULL** | 0,987 |

## 2. Olay Dengesizliği ve Sıfır Payda Koruması

- `Wind >= 10 m/s` eşiğinde örneklemde hiç pozitif gözlem (`observed_positive_count = 0`) bulunmadığından `POD` ve `Frequency Bias` zorla `0,0` yapılmamış, dürüstçe `NULL` bırakılmıştır.
- `T2m >= 30 °C` ve `T2m < 0 °C` eşiklerinde `Frequency Bias < 1` (`0,682` ve `0,769`) GFS'nin ekstrem uçları bir miktar düşük sıklıkla tahmin ettiğini göstermektedir.
- Yüksek `Specificity` (`0,987–1,000`) nadir eşik olaylarında tek başına yüksek beceri kanıtı değildir.
