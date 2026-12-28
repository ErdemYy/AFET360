# AFET360 — Ulusal Havza Sicili (SYGM 25 Resmî Havza vs. HydroBASINS)

**Tarih:** 14 Aralık 2026

## 1. Resmî 25 Nehir Havzası Metadata Sicili (`OFFICIAL_METADATA_ONLY`)
Tarım ve Orman Bakanlığı Su Yönetimi Genel Müdürlüğü (SYGM) sınıflandırmasındaki 25 nehir havzasının tamamı (`tr-basin-01` .. `tr-basin-25`) kod, Türkçe/İngilizce ad, baraj regülasyonu ve sınır aşan bağımlılık alanlarıyla `apps/api/afet360_api/flood/contracts.py` ve `flood.flood_basin_registry` şemasında kayıt altına alınmıştır.
- **Edinilen Resmî Dijital Poligon Sayısı:** **`0`** (SYGM/USBS ham poligonları kamuya açık indirilebilir değildir; sahte resmî geometri üretilmemiştir).
- **Sınır Aşan Havzalar (5):** `01 Meriç–Ergene` (memba dışarıda: Bulgaristan), `19 Asi` (memba dışarıda: Lübnan/Suriye), `21 Fırat–Dicle` (mansap: Suriye/Irak), `23 Çoruh` (mansap: Gürcistan), `24 Aras` (paylaşımlı).
- **Kapalı Havzalar (4):** `10 Burdur`, `11 Akarçay`, `16 Konya Kapalı`, `25 Van Gölü`.

## 2. Alternatif Açık Hidrolojik Havza Geometrileri (`ALTERNATIVE_GEOMETRY_AVAILABLE`)
- **Kaynak:** WWF HydroSHEDS `HydroBASINS v1c` (Europe/Middle East, 15 yay-saniye ~500 m, akademik/araştırma lisansı).
- **Kapsam (Türkiye + Sınır Aşan Memba Kutusu `23°D–48°D, 34°K–44°K`):**
  - **Seviye 6 (`hybas_eu_lev06_v1c.zip`, `12,74 MiB`):** **`239`** havza poligonu
  - **Seviye 8 (`hybas_eu_lev08_v1c.zip`, `31,89 MiB`):** **`2.416`** alt havza / su toplama poligonu
- Sınır aşan memba su toplama alanları Türkiye siyasi sınırından yapay olarak kesilmemiştir.
