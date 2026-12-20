# AFET360 DROUGHT-1 — CORINE Land Cover 2018 Araştırma ve Fizibilite Raporu

**Referans Yılı:** `2018` (`CLMS CORINE Land Cover 2018 v2020_20u1`)  
**Lisans:** Copernicus Open & Free Data Policy (`OPEN_VERIFIED`)  
**Native Çözünürlük / MMU:** `100 m` raster / `25 hektar` (0,25 km²) Minimum Mapping Unit (MMU), değişim katmanı `5 ha`.  
**DROUGHT-1 Edinim Durumu:** **`FEASIBILITY_ONLY_NOT_ACQUIRED`** (tam Avrupa raster/vektör paketi 100 m çözünürlükte `> 100 MiB`–`> 1 GiB` sıkıştırılmış/açılmış boyut taşıdığından ve doğrudan anonim Türkiye-altkümesi HTTP subset uç noktası bulunmadığından 85 MiB bütçesini aşmamak adına toplu Avrupa paketi indirilmemiştir; **sentetik ulusal tarım maskesi üretilmemiştir**).

## 1. Öncelikli Kategorik Sınıflar (`CORINE_2018_PRIORITY_CLASSES`)

- **`211` — Non-irrigated arable land** (Yağışa bağlı tarım alanları)
- **`212` — Permanently irrigated land** (Sürekli sulanan tarım alanları)
- **`213` — Rice fields** (Çeltik alanları)
- Diğer tarım (`221, 222, 223, 242, 243`), orman (`311, 312, 313`), mera (`231, 321`) ve sulak alanlar (`411, 412, 421`) `drought_land_cover_classes` tablosunda ve `/api/v1/drought/land-cover/classes` endpoint'inde kategorik olarak kayıtlıdır.

## 2. Zorunlu Bilimsel Sınırlar

- CORINE sınıfları **yalnız kategorik** işlenir; bilinear/küp enterpolasyonla sınıf kodu üretimi yasaktır (`categorical_only_no_bilinear_interpolation=true`).
- `211/212/213` sınıfları güncel sulama miktarı, güncel ürün çeşidi, su tüketimi veya doğrulanmış tarımsal kuraklık olayı değildir (`represents_actual_irrigation_volume=false`).
- Gelecek fazda (`DROUGHT-4/5`) CDSE / CLMS kimlik doğrulamalı sunucu-taraflı Türkiye AOI kırpma (`clip-to-Turkiye`) ile kontrollü edinim önerilir.
