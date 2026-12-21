# DROUGHT-2 — Mekânsal Toplama ve Çift Paydalı Alan Özeti Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Referans Alanlar:** Türkiye 81 il toplam jeodezik alanı = `780.043,4620 km²`; 444 ay geçerli ERA5-Land kara alanı = `771.766,6081 km²` (`%98,9389`); maskeli/eksik alan = `8.276,8539 km²` (`%1,0611`).

## 1. İki Ayrı Bilimsel Mekânsal Toplama Yaklaşımı
1. **`CELL_SPI_AREA_WEIGHTED_SUMMARY`:** Hücre düzeyinde hesaplanan SPI değerlerinin alan ağırlıklı ortalaması ve şiddet alan yüzdeleri.
2. **`AGGREGATED_PRECIPITATION_SPI`:** Önce hedef bölge (ulusal / il / havza) için alan ağırlıklı aylık yağış serisi oluşturulur, ardından bu bölgesel yağış serisi üzerinde bağımsız 12 takvim-ayı Gamma fit'i yapılır.

İki yaklaşım aynı bilimsel değişken değildir ve API / DB şemasında (`aggregation_approach` sütunu) birbirinden ayrılmıştır. Örneğin Aralık 2025 için Adana'da `CELL_SPI_AREA_WEIGHTED_SUMMARY = -2.5385`, `AGGREGATED_PRECIPITATION_SPI = -2.7529` olarak ayrışmıştır.

## 2. Çift Payda Kuralı (Toplam Hedef Alan vs Geçerli Veri Alanı)
Her ulusal/bölgesel kurak alan yüzdesinde iki payda birlikte raporlanır:
- `dry_pct_of_total_target_area` (`total_target_area_km2` bazlı)
- `dry_pct_of_valid_data_area` (`valid_data_area_km2` bazlı)

| Pencere | Örnek Ay | Ort. Hücre SPI | Kurak Alan / Toplam Alan | Kurak Alan / Geçerli Alan | Geçerli Alan (km²) |
| --- | --- | ---: | ---: | ---: | ---: |
| SPI-3 | 2023-01 | −3,3262 | 98,9389% | 100,0000% | 771.766,61 |
| SPI-3 | 2023-02 | −3,5859 | 98,9389% | 100,0000% | 771.766,61 |
| SPI-12 | 2023-03 | −3,3461 | 98,9389% | 100,0000% | 771.766,61 |
| SPI-12 | 2023-08 | −3,6703 | 98,9389% | 100,0000% | 771.766,61 |

## 3. 81 İl ve 115 HydroBASINS EU L6 Kapsamı
- **81 İl:** Tümü için özet üretilmiştir; il bazında en düşük geçerli kara kapsama oranı `%83,19` (kıyı geometrileri nedeniyle).
- **115 HydroBASINS EU L6:** Araştırma alt havzalarıdır; resmî 25 SYGM havzası yerine geçmez. Sınır aşan havzalarda `transboundary = true` ve `turkiye_area_km2` ayrı saklanır (ör. `2060000360`, `2060001220`, `2060001230`, `2060001320`).
- Yeniden örnekleme ile yapay çözünürlük artışı yapılmamıştır; native `0,10°` ERA5-Land ızgarası korunmuştur.
