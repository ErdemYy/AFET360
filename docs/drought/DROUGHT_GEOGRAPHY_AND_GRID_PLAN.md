# AFET360 Kuraklık Modülü — Türkiye Coğrafyası, Havza Fizibilitesi ve Grid Planı

**Kod Referansı:** `apps/api/afet360_api/drought/readiness.py` (`build_drought_geography_overview`)

## 1. İdari Sınırların Salt Okunur Yeniden Kullanımı

- Türkiye'nin **81 ili** (`geoBoundaries ADM1 TUR`, `780.043,46 km²`) Meteoroloji MET-1 modülünden salt okunur yeniden kullanılır; yeni indirme yapılmaz.
- **Bilimsel İlke:** Kuraklık yalnızca idari il sınırlarıyla analiz edilemez; hidrografik havzalar, tarım bölgeleri, arazi örtüsü ve yükseklik zonları zorunludur.

## 2. Çok Katmanlı Mekânsal Katmanlaşma Planı

1. **Türkiye'nin 25 Hidrografik Havzası:** Fırat–Dicle, Kızılırmak, Sakarya, Konya Kapalı Havzası, Gediz, Büyük Menderes, Seyhan, Ceyhan, Aras, Çoruh, Meriç–Ergene, Susurluk, Yeşilırmak vb.
   - **Açık Kaynak Fizibilitesi (DROUGHT-0'da büyük geometri indirilmedi):**
     - `HydroSHEDS HydroBASINS v1.c` (WWF / Lehner & Grill 2013): Seviye 4–8 küresel alt-havzalar; akademik/ticari olmayan araştırma için ücretsiz.
     - `EEA ECRINS`: Avrupa havza ağı; Doğu Türkiye kapsamı DROUGHT-1'de doğrulanmalı.
     - `SYGM / Tarım ve Orman Bakanlığı 25 Havza`: Resmî kaynak; kurumsal kullanım şartı doğrulaması gerekir.
2. **Tarım Bölgeleri ve Sulanan / Yağışa Bağlı Ayrım:** CORINE Land Cover (CLC 2018, EEA39 Türkiye tam kapsamlı) sınıf `211` (yağışa bağlı tarım) vs `212` (sürekli sulanan tarım) ayrımı zorunludur.
3. **Kar Depolama Bölgeleri ve Yükseklik Zonları:** Doğu Anadolu, Toroslar ve Kuzey Anadolu Dağları yükseklik bantları (SWE ≠ SNWD).
4. **Native Gridler ve Eşit Alanlı Araştırma Gridi:**
   - Meteorolojik native gridler: ERA5 `0,25°`, ERA5-Land `0,10°`.
   - Toprak nemi native gridleri: ERA5-Land `0,10°`, SMAP `9 km EASE-Grid 2.0`, ESA CCI `0,25°`.
   - Uydu native gridleri: MODIS `250 m / 1 km / 0,05° CMG`, Sentinel-2 `10 m`, Landsat `30 m`.
   - **Kritik Sınırlar:** Mevcut MET-1 provisional `10 km` `EPSG:3035` gridi kesin doğrulanmış kuraklık çözünürlüğü **değildir** (`provisional_10km_grid_is_final_drought_resolution=false`). Farklı ürünlerin yeniden örneklenmesi asla gerçek çözünürlük artışı değildir (`resampling_increases_true_resolution=false`).
