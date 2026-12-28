# AFET360 — LS-2 Tarihsel Heyelan Envanteri Keşif ve Normalizasyon Raporu

**Tarih:** 2026-12-15  
**Aşama:** LS-2 — Historical Landslide Inventory  
**Model Durumu:** `MODEL_NOT_TRAINED` | `forecast_active=false` | `official_warning=false` | `negative_label_count=0`

## 1. Zenodo 15017591 Gerçek Arşiv İçeriği ve Epizot Dağılımı

Kaynak: Çömert, Tanyaş, Lombardo, Görüm (2025), *Engineering Geology* (`10.1016/j.enggeo.2025.108258`), Zenodo `15017591` (`CC BY 4.0`).

Arşiv 8 ayrı yağış epizodu klasöründe **8 poligon katmanı** ve **8 eşleştirilmiş nokta katmanı** içerir:

| Yağış Epizodu Klasörü | Poligon Katmanı | Poligon Sayısı | Eşleştirilmiş Nokta Sayısı | Kaynak CRS | Geçersiz / Onarılan Poligon | Toplam Geodezik Alan (km²) | DBF Sütunları |
|---|---|---:|---:|---|---:|---:|---|
| `Besikduzu_2016` | `besikduzu_2016_landslide_poly.shp` | `719` | `719` | `WGS 84 / UTM 37N` + `VERTCS NVT1` (Compound WKT) | `5 / 5` | `0,57050` | `LS_ID`, `Area_M2` |
| `Dogankent_2020` | `dogankent_2020_landslide_poly.shp` | `5.957` | `5.957` | `EPSG:32637` | `0 / 0` | `2,31057` | `LS_ID`, `Area_M2` |
| `Hopa_2012` | `hopa_2012_landslide_poly.shp` | `26` | `26` | `EPSG:32637` | `0 / 0` | `0,06132` | `LS_ID`, `Area_M2` |
| `Hopa_2015` | `hopa_2015_landslide_poly.shp` | `1.367` | `1.367` | `EPSG:32637` | `2 / 2` | `0,86405` | `LS_ID`, `Area_M2` |
| `Kaptanpasa_2015` | `kaptanpasa_2015_landslide_poly.shp` | `67` | `67` | `EPSG:32637` | `0 / 0` | `0,04460` | `LS_ID`, `Area_M2` |
| `Kaptanpasa_2017` | `kaptanpasa_2017_landslide_poly.shp` | `1.142` | `1.142` | `EPSG:32637` | `5 / 5` | `0,36487` | `LS_ID`, `Area_M2` |
| `Of` (`of_2020`) | `of_2020_landslide_poly.shp` | `295` | `295` | `EPSG:32637` | `0 / 0` | `0,31012` | `LS_ID`, `Area_M2` |
| `Persembe` (`persembe_2016`) | `persembe_2016_landslide_poly.shp` | `633` | `633` | `EPSG:32637` | `0 / 0` | `0,36333` | `LS_ID`, `Area_M2` |
| **TOPLAM** | **8 poligon + 8 nokta katmanı** | **`10.206`** | **`10.206`** | Yatay: `EPSG:32637` | **`12 / 12`** (`0` boş) | **`4,88936`** | `LS_ID`, `Area_M2` |

## 2. Kritik Bilimsel Ayrım ve Muhasebe Bulguları

1. **Poligon + Nokta Çift Sayımı Engellendi:** Her epizotta poligon ve nokta sayıları birebir eşittir (`10.206` poligon, `10.206` nokta). Noktalar aynı heyelanların temsili/başlangıç konumlarıdır; toplam heyelan sayısı `20.412` değil **`10.206` eşleştirilmiş poligon ayak izidir**.
2. **Yağış Epizodu vs Heyelan Ayak İzi:** `8` yağış epizodu altında `10.206` heyelan ayak izi bulunmaktadır. Epizot sayısı ile heyelan sayısı ayrı metriklerdir.
3. **Zaman Hassasiyeti:** DBF tablolarında poligon başına saatlik/günlük tarih sütunu bulunmamaktadır. Klasör/dosya adlarındaki yıl bilgisi yalnız `YEAR` düzeyinde epizot bağlamı verir; her poligona yapay kesin `EXACT_TIMESTAMP` atanmaz.
4. **Taksonomi Korunumu:** DBF şemasında hareket türü, malzeme sınıfı veya aktivite durumu sütunu yoktur; dolayısıyla normalize alanlarda `movement_type=UNKNOWN`, `material_class=UNKNOWN`, `activity_state=UNKNOWN` korunur.
5. **Kapsam Poligonu Yokluğu ve Negatif Etiket Yasağı:** Arşiv içinde ayrı bir `mapping_coverage` (tarama kapsamı) poligonu bulunmamaktadır. Kayıt olmayan il veya yamaç birimleri asla negatif etiket kabul edilmez (`negative_label_count = 0`).
6. **Canonical Bağımsızlık Muhasebesi:** Kaynaklar arası çapraz tekilleştirme (ör. MTA / NASA COOLR) tamamlanmadığından `confirmed_independent_event_count = NULL` tutulur.

## 3. SoilGrids 2.0 (250 m) Doğu Karadeniz Pilot Özeti

- **Pilot BBox:** `40.40°E–41.00°E, 40.80°N–41.20°N` (Rize çekirdek alanı), `265×167` piksel (`~250 m` yerel çözünürlük korunmuştur).
- **Kara / Deniz Ayrımı:** WCS GeoTIFF başlığında `NODATA: None` gelmekte, Karadeniz pikselleri `0` kodlanmaktadır. `clay + sand + silt == 0` maskesiyle **`27.110 / 44.255` (`%61,3`)** kara pikseli ile **`17.145` (`%38,7`)** deniz/maskeli piksel kesin olarak ayrılmıştır; `0` değerleri asla `%0` toprak olarak yorumlanmamıştır.
- **Kara Maskeli Ortalama Değerler ve Kapanış:**
  - `0–5 cm`: Kil `%27,13`, Kum `%33,08`, Silt `%39,80` (Toplam **`%100,00`** `[99,9–100,1%]`), Hacim Ağırlığı `0,991 g/cm³` (Q05–Q95 belirsizlik bantları saklandı).
  - `30–60 cm`: Kil `%30,38`, Kum `%32,25`, Silt `%37,38` (Toplam **`%100,00`** `[99,9–100,1%]`), Hacim Ağırlığı `1,315 g/cm³`.
- **Bilimsel Sınır:** SoilGrids 2.0 istatistiksel yüzey toprağı tahminidir; kohezyon (`c'`), içsel sürtünme açısı (`φ'`) veya şev güvenlik faktörü (FoS) yerine kullanılamaz.
