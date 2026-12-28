# AFET360 — TSUNAMI-1 EMODnet Batimetri Raporu (`TSUNAMI_1_EMODNET_BATHYMETRY_REPORT.md`)

**Ürün ve Gerçek Sürüm:** **EMODnet Bathymetry DTM 2024** (`bathymetry_dtm_2024`, resmi ERDDAP `https://erddap.emodnet.eu/erddap/griddap/bathymetry_dtm_2024.nc`, Lisans: **CC-BY-4.0**, Dikey Datum: **Lowest Astronomical Tide — `CHART_DATUM_LAT`**, `SDN:P01::HGHTALAT`).  
**Gerçek Transfer:** **`188.779.504 B` (`180,034 MiB` <= `350 MiB` bütçe)** · **Not:** `downloads.emodnet-bathymetry.eu` doğrudan ZIP uç noktası `HTTP 403` döndürdüğü için resmi açık ERDDAP griddap uç noktası kullanılmıştır.

## 1. Dört Öncelikli Deniz Havzası Edinimi (Native 1/16 arc-min = 3,75 arc-sec)

| Öncelik | Bölge ID | Kapsam | Boyut (Satır × Sütun) | Geçerli Deniz Piksel Oranı | Merkez Geodezik Aralık (D-B × K-G) | 12-Kapı QA |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `marmara_and_straits` | `40,0°–41,35°N, 26,0°–30,05°E` | `1.297 × 3.889` | `%30,5` | `88,07 m × 115,67 m` | `12/12 PASS` |
| 2 | `aegean_izmir_coasts` | `36,5°–40,6°N, 25,8°–28,8°E` | `3.937 × 2.881` | `%38,0` | `90,80 m × 115,63 m` | `12/12 PASS` |
| 3 | `eastern_mediterranean_coasts` | `35,6°–37,2°N, 28,6°–36,3°E` | `1.537 × 7.393` | `%51,9` | `93,44 m × 115,59 m` | `12/12 PASS` |
| 4 | `black_sea_turkish_margin` | `40,8°–42,3°N, 27,8°–41,8°E` | `1.441 × 13.441` | `%61,2` | `86,91 m × 115,69 m` | `12/12 PASS` |

## 2. Bilimsel Sınırlar

- Yüksek çözünürlüklü veri bulunmayan kara/sığ kıyı piksellerinde GEBCO değerleri asla EMODnet verisiymiş gibi doldurulmamıştır (`NoData` korunmuştur).
- `3,75 arc-sec` (~87–116 m) grid çözünürlüğü gerçek hidrografik çok-ışınlı ölçüm yoğunluğuna eşit değildir; pek çok derin/kıyı hücresi enterpolasyon veya GEBCO dolgusu içerir (kaynak/enterpolasyon yardımcı katmanları ERDDAP `bathymetry_dtm_2024` tek-değişkenli akışında yer almadığından ayrıca edinilmemiştir).
- Dar boğazlar ve limanlar için çözünürlük yetersizdir (`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`).
