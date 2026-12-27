# AFET360 — AVALANCHE-6 Mekânsal Birleştirme ve Çift Sayım Koruması Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6.runout_modeling.v1` · **CRS:** WGS84 (`EPSG:4326`) + WGS84 Geodezik Alan (`pyproj.Geod`)

## 1. Çift Sayım Koruması (`unary_union`)

Örtüşen yayılım poligonlarının ham alanlarını doğrudan toplamak ciddi alan şişmesine yol açar. AV-6 tüm pilot ve il özetlerinde önce `shapely.ops.unary_union` ile geometrik birleştirme yapar, ardından WGS84 geodezik alanı hesaplar:
- `S1_ALPHA28`: `0,0536 km²` (iç) / `0,0660 km²` (tümü) çakışma giderildi.
- `S2_ALPHA24`: `1,2483 km²` (iç) / `1,3616 km²` (tümü) çakışma giderildi.
- `S3_ALPHA20`: `5,2806 km²` (iç) / `6,3700 km²` (tümü) çakışma giderildi.
- `S4_ALPHA18`: `9,0161 km²` (iç) / `11,3341 km²` (tümü) çakışma giderildi.

## 2. Ulusal Kapsam Ayrımı (Değerlendirilen vs Değerlendirilmemiş Payda)

- Türkiye'nin `780.043,462 km²` toplam alanı içinde AV-4R tam fiziksel arazi desteği yalnızca **`112.953,982 km²` (`%14,48`)** olup AV-6 yayılım senaryoları yalnızca 6 pilot bölgede (`6` ilde kısmi pilot pencereleri) çalıştırılmıştır.
- Kalan **`667.089,480 km²` (`%85,52`)** ve pilot dışı **75 il** kesin olarak **`DATA_INSUFFICIENT_UNASSESSED`** kalmaktadır; bu çalışma ulusal yüksek çözünürlüklü çığ yayılım haritası olarak sunulmaz.
