# AFET360 — TSUNAMI-1 Yedi Kıyı ve Kaynak Sistemi Raporu (`TSUNAMI_1_MARINE_BASIN_REPORT.md`)

**Sınır Statüsü:** Tüm 7 sistem poligonu resmî deniz yetki alanı sınırlandırması değildir; **`PROVISIONAL_RESEARCH_BOUNDARY`** olarak işaretlenmiştir.  
**Çift Sayım Koruması:** Çoklu deniz sistemine kıyısı olan illerde (örn. `TR-34` İstanbul, `TR-17` Çanakkale, `TR-10` Balıkesir, `TR-41` Kocaeli, `TR-48` Muğla) kıyı segmentleri birbirini dışlayan öncelik sırasıyla (Boğazlar → İç/Açık Denizler) atanmış, toplam kıyı uzunluğunda çift sayım önlenmiştir.

## 1. Yedi Sistem Özeti

| # | Sistem ID | Türkçe Adı | Geodezik Alan (km²) | Kıyı Uzunluğu (km) | İlişkili İl Sayısı | İlişkili İller | Bilimsel Kullanılabilirlik |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `marmara_sea` | Marmara Denizi | `18.062,36` | `1.215,753` | 7 | `TR-10, TR-16, TR-17, TR-34, TR-41, TR-59, TR-77` | `RESEARCH_EXPLORATORY_ONLY` |
| 2 | `istanbul_strait_bosphorus` | İstanbul Boğazı | `533,49` | `125,029` | 1 | `TR-34` | `INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION` |
| 3 | `canakkale_strait_dardanelles` | Çanakkale Boğazı | `937,82` | `187,527` | 1 | `TR-17` | `RESEARCH_EXPLORATORY_ONLY` (liman/su basması yetersiz) |
| 4 | `aegean_sea` | Ege Denizi | `184.975,49` | `3.318,330` | 6 | `TR-09, TR-10, TR-17, TR-22, TR-35, TR-48` | `RESEARCH_EXPLORATORY_ONLY` |
| 5 | `eastern_mediterranean` | Doğu Akdeniz | `272.592,36` | `1.827,203` | 5 | `TR-01, TR-07, TR-31, TR-33, TR-48` | `RESEARCH_EXPLORATORY_ONLY` |
| 6 | `black_sea` | Karadeniz | `505.079,43` | `1.778,743` | 15 | `TR-08, TR-28, TR-34, TR-37, TR-39, TR-41, TR-52, TR-53, TR-54, TR-55, TR-57, TR-61, TR-67, TR-74, TR-81` | `RESEARCH_EXPLORATORY_ONLY` |
| 7 | `transboundary_tsunami_sources` | Sınır Ötesi Tsunami Kaynak Bölgeleri | `2.642.503,37` | `0,000` | 0 | Sınır ötesi (Helenik Yay, Kıbrıs Yayı, Karadeniz kenarı) | `RESEARCH_EXPLORATORY_ONLY` |

GeoJSON geometrileri `ts1_marine_systems.geojson` ve PostGIS `tsunami.tsunami_marine_systems` tablosunda saklanır.
