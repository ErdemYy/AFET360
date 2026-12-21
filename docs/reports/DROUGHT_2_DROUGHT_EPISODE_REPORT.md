# DROUGHT-2 — Meteorolojik Kuraklık Epizot Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Epizot Yöntemi:** `mckee_1993_negative_run_reaching_neg1_v1.0`
- **Kategori:** `RESEARCH_INDICATOR_EPISODE` (resmî afet veya zarar envanteri değildir)

## 1. Epizot Tanımı ve Sınır Kuralları
- Ardışık `SPI < 0` dizisi içinde en az bir ay `SPI <= -1.0` eşiğine ulaşırsa epizot oluşur.
- Eksik ay (`NULL`/`NaN`) diziyi keser (`missing_data_interrupted=true`); eksik veri boyunca epizodun sürdüğü varsayılmaz.
- Başlangıç/bitiş sınırlarında `left_censored`, `right_censored` ve `recovery_confirmed` ayrı izlenir.
- Kuyruk kırpma sınırına (`|SPI| = 4.7534`) ulaşan aylar `tail_clipped_months` ve `min_spi_is_tail_clip_bound` alanlarıyla işaretlenir.
- Hücre, il, havza ve ulusal epizot sayıları ayrı mekânsal birimlerdir; hücre epizot sayısı Türkiye'deki bağımsız kuraklık afet sayısı olarak sunulamaz.

## 2. Ulusal Toplanmış Yağış SPI-12 Epizotları (`TR_NATIONAL_VALID_LAND`, 1991–2025)

Toplam **8** araştırma epizotu tespit edilmiştir (warm-up 1989–1990 ayları SPI değerlendirmesine dahil edilmez):

| # | Başlangıç | Bitiş | Süre (Ay) | Min SPI | Sol Sansür | Sağ Sansür | Kırpılan Ay | Kırpma Sınırı mı? |
| ---: | --- | --- | ---: | ---: | --- | --- | ---: | --- |
| 1 | 1991-01 | 1991-11 | 11 | −1,4423 | `true` | `false` | 0 | `false` |
| 2 | 1993-12 | 1994-11 | 12 | −1,8039 | `false` | `false` | 0 | `false` |
| 3 | 1999-11 | 2001-11 | 25 | −2,4341 | `false` | `false` | 0 | `false` |
| 4 | 2004-12 | 2005-09 | 10 | −1,3577 | `false` | `false` | 0 | `false` |
| 5 | 2006-12 | 2009-03 | 28 | −2,7807 | `false` | `false` | 0 | `false` |
| 6 | 2013-11 | 2014-11 | 13 | −2,5997 | `false` | `false` | 0 | `false` |
| 7 | 2020-06 | 2022-05 | 24 | −2,2931 | `false` | `false` | 0 | `false` |
| 8 | 2022-08 | 2025-12 | 41 | −4,7534 | `false` | `true` | 9 | `true` |

## 3. İl ve Havza Epizot Özeti
- **81 İl (toplanmış yağış SPI-12, 1991–2025):** Örnek olarak Adana 8, Adıyaman 8, Afyonkarahisar 10, Ağrı 8, Amasya 9 epizot üretmiştir; 29/81 ilde 2021–2025 en düşük SPI-12 değeri kuyruk kırpma sınırına (`-4.7534`) ulaşmıştır.
- **115 HydroBASINS EU L6 araştırma alt havzası:** Her alt havza için ayrı bölgesel yağış serisi ve ayrı SPI-12 fit'i ile epizot sayıları hesaplanmıştır (ör. `2060000360`: 10, `2060001220`: 9, `2060001360`: 9).
