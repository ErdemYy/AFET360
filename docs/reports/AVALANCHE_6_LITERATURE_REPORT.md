# AFET360 — AVALANCHE-6 Çığ Yayılım Modellemesi Bilimsel Literatür Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6.runout_modeling.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Doğrulanmış Hakemli Literatür Sicili (8 Yayın)

| Referans ID | Yazar(lar) & Yıl | Yayın | DOI | AV-6 Kapsamı | Türkiye'ye Doğrudan Kalibrasyon |
| --- | --- | --- | --- | --- | --- |
| `lied_bakkehoi_1980_jg` | Lied & Bakkehøi (1980) | *J. Glaciol.*, 26(94) | `10.3189/S0022143000010704` | α–β topoğrafik ulaşım açısı ve 10° β-noktası tanımı | `FALSE` (Yalnız yabancı referans) |
| `bakkehoi_1983_ag` | Bakkehøi et al. (1983) | *Ann. Glaciol.*, 4 | `10.3189/S0260305500005188` | Boyuna profilde β-noktası çıkarımı ve belirsizlik | `FALSE` |
| `mcclung_1989_jg` | McClung et al. (1989) | *Ann. Glaciol.*, 13 | `10.3189/S0260305500007850` | 4 dağ kuşağında aşırı ulaşım açısı bölgesel değişkenliği | `FALSE` |
| `corominas_1996_cgj` | Corominas (1996) | *Can. Geotech. J.*, 33(2) | `10.1139/t96-005` | Geometrik ulaşım açısı (Fahrböschung, $\alpha = \arctan(H/L)$) | `FALSE` |
| `tarboton_1997_wrr` | Tarboton (1997) | *Water Resour. Res.*, 33(2) | `10.1029/96WR03137` | DEM tabanlı D8 / D∞ topoğrafik akış yönü yönlendirmesi | `FALSE` |
| `bartelt_1999_jg` | Bartelt et al. (1999) | *J. Glaciol.*, 45(150) | `10.3189/S002214300000174X` | Voellmy–Salm iki parametreli sürtünme ailesi ($\mu, \xi$) | `FALSE` |
| `tonnel_2023_gmd` | Tonnel et al. (2023) | *Geosci. Model Dev.*, 16 | `10.5194/gmd-16-6629-2023` | AvaFrame (`com1DFA`) açık kaynak dinamik çözücü mimarisi | `FALSE` |
| `buhler_2018_nhess` | Bühler et al. (2018) | *NHESS*, 18 | `10.5194/nhess-18-3235-2018` | 30 m PRA poligonlarının yayılım modeline bağlanması | `FALSE` |

## 2. Bilimsel Sınır

Yabancı dağ kuşaklarına (Norveç, Alpler, Kanada) ait ampirik katsayılar Türkiye'ye doğrudan aktarılmamıştır. Tüm geometrik ulaşım senaryoları `UNCALIBRATED_RESEARCH_SCENARIO` olarak işaretlidir ve basit geometrik algoritmalar asla fizik tabanlı dinamik model olarak adlandırılmaz.
