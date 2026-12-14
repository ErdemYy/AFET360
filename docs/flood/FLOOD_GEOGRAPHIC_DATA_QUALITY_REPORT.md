# AFET360 — FL-1 Coğrafi Veri Kalitesi Raporu

**Tarih:** 14 Aralık 2026

| Veri Katmanı | Doğrulama Türü | Sonuç | Kritik Kalite Bulguları |
| --- | --- | --- | --- |
| **81 İl (`geoBoundaries TUR ADM1`)** | Gerçek Veri | **PASS** | `81/81` geçerli MultiPolygon, `0` onarım, `0` çakışma, `780.043,46 km²` geodezik = `EPSG:3035` |
| **SYGM 25 Havza Sicili** | Metadata | **PASS** | `25/25` benzersiz kod, 5 sınır aşan + 4 kapalı havza işaretli, 0 sahte resmî poligon |
| **HydroBASINS v1c (L6 & L8)** | Gerçek Veri | **PASS** | `239` L6 + `2.416` L8 poligon, `0` döngü, `0` öz-kenar, `0` eksik mansap |
| **HydroRIVERS v10** | Gerçek Veri | **PASS** | `49.900` segment (`226.429,07 km`), Strahler 1–7 tam dağılım |
| **İl ↔ Havza Crosswalk** | Gerçek Veri | **PASS** | `438` bağlantı (`433` geçerli, `5` sliver `<0,25 km²`), zorunlu %100 normalizasyon yok |
| **4 Pilot DEM & 28 Türev Raster** | Gerçek Veri | **PASS** | `28/28` SHA-256 doğrulandı; DSM ve kenar `hand_unresolved_cells` açıkça raporlandı |
| **Sentetik Analitik Arazi Testleri** | Fixture (Test) | **PASS** | 5 analitik test geçti; sentetik testler gerçek bilimsel doğrulama sayılmaz |
