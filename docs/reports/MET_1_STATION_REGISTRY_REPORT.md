# AFET360 — MET-1 Ulusal İstasyon Sicili ve Kapsama Raporu

**Tarih:** 2026-12-16 · **Kaynaklar:** NOAA NCEI GHCN-Daily (`CC0 1.0`, AWS NODD) ve NOAA NCEI ISD Global Hourly (`U.S. Public Domain`, AWS NODD; üçüncü taraf WMO/NMHS atıfları korunur).

## 1. Ülke Kodu ve Geometri Çapraz Doğrulaması
- Resmî `ghcnd-countries.txt` dosyasında Türkiye ülke kodu **`TU Turkey`** olarak doğrulanmıştır (ISO `TR` ile aynı değildir).
- `isd-history.csv` içinde FIPS ülke kodu **`TU`** + 81 il WGS84 poligon kesişimi birlikte uygulanmıştır.
- Gereksiz `36,4 MiB` küresel `ghcnd-inventory.txt` indirilmemiş; bounded metadata transferi **`14.389.373 B` (`13,72 MiB` <= `50 MiB`)** olarak tamamlanmıştır.

## 2. Ulusal Metadata ve Uzlaştırma (Reconciliation) Sayıları
| Metrik | Değer | Açıklama |
| --- | ---: | --- |
| GHCN-Daily Türkiye istasyon kaydı | `59` | `57` kayıt il geometrisi içinde (`54/81` ilde metadata) |
| ISD Global Hourly Türkiye istasyon kaydı | `150` | `138` kayıt il geometrisi içinde (`71/81` ilde metadata) |
| En az 1 NOAA istasyon metadata'sı bulunan il | `78 / 81` | `3` ilde açık NOAA istasyon metadata'sı yok |
| GHCN ↔ ISD aday alias çifti | `69` | `62` WMO ID eşleşmesi + `7` yalnız yakınlık (`<=5 km`) |
| Otomatik birleştirilen (auto-merged) çift | `0` | Yakın koordinat nedeniyle otomatik merge yasaktır |
| Doğrulanmış bağımsız fiziksel istasyon sayısı | `NULL` | Fiziksel saha/tarihçe doğrulaması olmadan varsayılmaz |

## 3. Coğrafi ve Yükseklik Yanlılığı Notları
- Metadata varlığı gerçek gözlem dosyasının indirildiği anlamına gelmez.
- İstasyon bulunmayan ilde meteorolojik olay oluşmadığı varsayılmaz.
- Havalimanı (`ICAO`) istasyonları bütün il arazisinin (özellikle dağlık iç kesimlerin) temsilcisi kabul edilmez; MGM MEVBİS (`PURCHASE_REQUIRED`) yüksek yoğunluklu ulusal yer gerçeği engeli korunur.
