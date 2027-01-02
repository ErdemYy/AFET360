# AFET360 — MODEL-03E-ACQ-01: Heyelan Envanteri Kalite Kontrol (QA) ve Kanonik Sınıf Ayrımı

- **Tarih:** 2 Ocak 2027
- **Uygulama Modülü:** [landslide_multi_region_acquisition.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/landslide_multi_region_acquisition.py) (`LandslideRecordClass`)

---

## 1. Edinilen Shapefile Katmanlarının CRS, Geometri ve Kapsam Denetimi

| Katman | Kaynak DOI | Kanonik Sınıf (`LandslideRecordClass`) | CRS | Toplam Kayıt | Türkiye İçi Pozitif | Toplam Heyelan Kaydı | `5 km` / `10 km` Pozitif Blok (`EPSG:3035`) |
| --- | --- | --- | --- | ---: | ---: | ---: | :---: |
| `TR_subbasins_1991_2020.shp` | `10.5281/zenodo.25707955` | **`SUBBASIN_ANNUAL_AGGREGATED_RECORD`** | `ED_1950_LCC` | `6.473` alt havza | **`1.870`** (`L_b > 0`) | **`8.265`** (`1991–2020`) | **`1.858` / `1.730`** |
| `Coseismic_landslide_with_ID_studyarea.shp` | `10.5281/zenodo.20532878` | **`VERIFIED_LANDSLIDE_POLYGON`** | `EPSG:32637` | `9.571` poligon | **`9.571`** | **`9.571`** (`2023` depremi) | **`389` / `173`** |
| `lithology_studyarea_classifief.shp` | `10.5281/zenodo.20532878` | Yardımcı Litoloji (`14` sınıf) | `EPSG:32637` | `14` poligon | `14` | — | `8` il kapsamı |

---

## 2. Zorunlu Etiket ve Geometri Ayrım Kuralları

- **Doğrulanmış Heyelan Poligonu (`VERIFIED_LANDSLIDE_POLYGON`) ≠ Alt-Havza Yıllık Toplam (`SUBBASIN_ANNUAL_AGGREGATED_RECORD`):** `25707955` içindeki `1.870` pozitif alt havza kesinlikle piksel-düzeyi heyelan poligonu olarak etiketlenmez; yalnızca alt-havza ölçekli uzay-zaman (1991–2020) modellemesi için kullanılır.
- **`L_b == 0` (`4.603` alt havza) ≠ Doğrulanmış Negatif:** Tüm kaynaklarda **`verified_negative_count = 0`**; kayıt olmayan alt havzalar veya yamaç birimleri `UNLABELED` kalır.
- **Eksik Tarih / Tetikleyici Sentetik Tamamlama Yasağı:** Eksik öznitelikler sentetik olarak üretilmemiştir; noktalardan poligon uydurulmamıştır.
