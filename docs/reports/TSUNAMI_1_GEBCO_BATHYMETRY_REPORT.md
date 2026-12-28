# AFET360 — TSUNAMI-1 GEBCO Bölgesel Batimetri Raporu (`TSUNAMI_1_GEBCO_BATHYMETRY_REPORT.md`)

**Ürün ve Gerçek Sürüm:** `GEBCO_2020` (15 arc-second küresel ızgara — NOAA CoastWatch açık ERDDAP aynası `https://coastwatch.pfeg.noaa.gov/erddap/griddap/GEBCO_2020.nc`, BODC/IHO/IOC Public Domain).  
**Gerçek Transfer:** **`31.883.968 B` (`30,407 MiB` <= `80 MiB` bütçe)** · **Not:** `GEBCO_2024/2025` tam küresel indirme (> 4 GiB) bütçe dışı olduğu için indirilmedi; edinilen gerçek sürüm (`GEBCO_2020`) dürüstçe raporlanmıştır.

## 1. Doğrulanan Raster Özellikleri (Native Grid Korundu)

- **Kapsam (`EPSG:4326`):** `20°E–43°E`, `33°N–45°N`
- **Boyut:** `2.881 × 5.521` piksel (`15.906.001` toplam piksel, `%100,0` geçerli)
- **Native Çözünürlük:** `15 arc-second` (`0,00416667° × 0,00416667°`) — sabit metre olarak sunulmaz; merkez enlemde (`39°N`) WGS84 geodezik aralık **`360,87 m (D-B) × 462,40 m (K-G)`** (enleme bağlı değişir).
- **İşaret ve Dikey Datum:** İmzalı yükseklik (`SIGNED_ELEVATION_NEGATIVE_UNDERWATER`, birim `m`), `MEAN_SEA_LEVEL_MSL`, NoData `-99999,0` (`0,0` ile karışmaz).
- **12 Kapılı Raster QA:** `12/12 PASS`.
- **TID (Type Identifier) Katmanı Fizibilitesi:** ERDDAP `GEBCO_2020` yalnızca `elevation` bandını sunar; `TID` katmanı yalnızca BODC tam küresel arşivinde bulunur (> 4 GiB bütçe dışı) -> `NOT_ACQUIRED_BUDGET_LIMIT`.

## 2. Alan Yeterliliği (Domain Adequacy) Değerlendirmesi

`20°E–43°E, 33°N–45°N` dikdörtgeni Marmara, Boğazlar, Ege, Doğu Akdeniz ve Türkiye Karadeniz kıyısını kapsar; ancak **tüm sınır ötesi kaynakların veya tüm Karadeniz'in eksiksiz kapsamı DEĞİLDİR**:
- Helenik Yay'ın batı uzantısı (`18°E–20°E`, İyon Denizi) ve Kuzey Karadeniz/Azak Denizi (`> 45°N`) alan dışındadır.
- Gelecekteki TSUNAMI-4 hidrodinamik yayılım modellemesinde sınır koşulları (open radiation boundary) veya genişletilmiş dış kaba grid gerekecektir.
