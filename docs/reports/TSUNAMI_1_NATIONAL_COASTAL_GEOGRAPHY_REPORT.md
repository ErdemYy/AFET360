# AFET360 — TSUNAMI-1 Ulusal Kıyı Coğrafyası Raporu (`TSUNAMI_1_NATIONAL_COASTAL_GEOGRAPHY_REPORT.md`)

**Kaynaklar:** `geoBoundaries ADM1 TUR` (81 il, salt okunur yeniden kullanım) + `Natural Earth 1:10M Physical Coastline & Lakes` (Public Domain CC0, `5,168 MiB`).  
**Geodezik Yöntem:** `pyproj.Geod(ellps="WGS84")`.

## 1. Sekiz Sınıflı Sınır Ayrımı

İl poligonlarının tüm çevresi asla deniz kıyısı uzunluğu olarak hesaplanmamıştır. Her 81 ilin dış ve iç sınırları aşağıdaki 8 sınıfa ayrılmıştır:
1. `TRUE_MARINE_COASTLINE` (Açık deniz kıyısı)
2. `STRAIT_COASTLINE` (İstanbul ve Çanakkale Boğazları kıyısı)
3. `ISLAND_COASTLINE` (Ayrık ada kıyı şeritleri)
4. `PROVINCIAL_INTERNAL_BOUNDARY` (Komşu illerle iç idari sınır)
5. `INTERNATIONAL_LAND_BORDER` (Uluslararası kara sınırı)
6. `LAKE_OR_INLAND_WATER_BOUNDARY` (Göl ve iç su sınırı — Natural Earth 10m Lakes ile ayrıştırıldı)
7. `RIVER_BOUNDARY` (Akarsu sınırı ayrımı)
8. `AMBIGUOUS_COASTAL_SEGMENT` (Kıyı eşleştirme tolerans bandı `0,03°–0,06°` içindeki belirsiz segmentler)

## 2. Ulusal Geodezik Kıyı Uzunluğu ve Ölçek Bağımlılığı

- **Tekilleştirilmiş Ulusal Deniz Kıyı Uzunluğu (`WGS84`):** **`8.933,968 km`**
- **İl Bazlı Deniz Kıyı Uzunlukları Toplamı:** **`8.933,971 km`** (yuvarlama farkı `0,003 km`; sıfır havza çift sayımı)
- **81 İl Toplam Geodezik Kara Alanı:** **`780.043,46 km²`**
- **Ölçek Bağımlılığı Beyanı:** Kıyı uzunluğu, seçilen `geoBoundaries ADM1 TUR` ve `Natural Earth 1:10M` kaynak çözünürlüğü ile köşe yoğunluğuna doğrudan bağlıdır (Richardson/Mandelbrot kıyı paradoksu). Tek bir kesin ve ölçekten bağımsız ulusal kıyı uzunluğu iddia edilmemektedir.

## 3. Araştırma Amaçlı Kıyı Tamponları (Su Basma veya Tahliye Bölgesi DEĞİLDİR)

| Tampon Mesafesi | Yaklaşık Geodezik Alan (km²) | Sınıflandırma | Su Basma Sınırı mı? | Resmî Tahliye Bölgesi mi? |
| --- | --- | --- | --- | --- |
| `1 km` | `18.971,91 km²` | `RESEARCH_COASTAL_ANALYSIS_BUFFER_ONLY` | `false` | `false` |
| `5 km` | `85.541,30 km²` | `RESEARCH_COASTAL_ANALYSIS_BUFFER_ONLY` | `false` | `false` |
| `10 km` | `157.540,12 km²` | `RESEARCH_COASTAL_ANALYSIS_BUFFER_ONLY` | `false` | `false` |
