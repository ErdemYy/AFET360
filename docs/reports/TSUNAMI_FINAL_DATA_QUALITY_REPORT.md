# AFET360 — Tsunami Nihai Veri Kalitesi Raporu (`TSUNAMI_FINAL_DATA_QUALITY_REPORT.md`)

1. **Coğrafya ve Kıyı Şeridi:** 81 il `geoBoundaries ADM1 TUR` + `Natural Earth 10m` 8 sınıflı sınır ayrımı; `0,01°–0,05°` tolerans aralığında 28 kıyı ili `%100` kararlı; kıyı uzunluğu ölçek bağımlı (`7.896–9.092 km`, baz `8.933,968 km`).
2. **Batimetri ve DEM:** GEBCO_2020 (`12/12` QA PASS), EMODnet DTM 2024 4 havza (`12/12` QA PASS), Copernicus DEM GLO-30 (`51/51` pafta, `valid=1,000`, `DSM` uyarısı açık). Pencere tabanlı marine `< 0 m` maskesi ile kara ve NoData kesin ayrıldı.
3. **Tarihsel Olay & Deniz Seviyesi:** 273 olay (`-2000`–`2025`), kaba tarihlerde yapay UTC yok, `auto_merged=0`, `negative_label=0`, aylık PSMSL verisinden tsunami dalga metriği türetilmez, negatif çekilmeler korunur.
4. **Sismik & Non-Sismik Kaynak:** USGS ComCat 90 M>=6 + 2 moment tensörü; hiposantr/centroid ve NP1/NP2 ayrı; heyelan/volkanik/meteotsunami büyüklüğü uydurulmadı.
5. **Maruziyet:** WorldPop 2020 kütle-korunumlu toplam + OSM benzersiz ID WGS84 geodezik alan/uzunluk; yaz turizmi/geçici nüfus eksikliği beyan edildi.
