# AFET360 Meteoroloji — İleriye Dönük (Prospective) Strict As-Of Yakalama Planı

## 1. Neden Tarihsel Arşiv Strict As-Of Değildir?

AWS S3 (`noaa-gfs-bdp-pds`, `noaa-gefs-pds`) veya benzeri tarihsel NWP arşivlerindeki `Last-Modified` üstbilgisi nesnenin son yazılma/kopyalanma zamanını gösterir; tahminin ilk kez kamuya açıldığı anı (`first_publication_time_utc`) kanıtlamaz. Bu nedenle 2023–2024 tarihsel doğrulama pilotundaki tüm kayıtlar dürüst biçimde:
- `verification_scope = "HISTORICAL_ARCHIVE_VERIFICATION"`
- `strict_as_of_eligible = false`

olarak sınıflandırılır.

## 2. Prospective Capture Mimarisi (Gelecek Faz Onayıyla)

Gerçek `STRICT_AS_OF_VERIFICATION` ve `PROSPECTIVE_VERIFICATION` kapsamına geçebilmek için:
1. **Canlı Erişilebilirlik Yakalama (Observed Available-At):** NOAA NOMADS / AWS NODD ve ECMWF Open Data akışları yayın penceresinde (ör. 00Z koşusu için 03:30–05:30Z) salt okunur kontrol edilir; nesne ilk kez `HTTP 200/206` döndürdüğü an `observed_available_at_utc` olarak kaydedilir.
2. **Değişmez Kanıt Manifesti:** Her yakalanan GRIB2 mesajı için `ETag`, `VersionId` (varsa), `Content-Range`, `SHA-256` özeti ve yakalama zamanı eklemeli (append-only) değişmez manifeste yazılır.
3. **Bağımsız Doğrulama Penceresi:** En az 90–365 gün boyunca 4 mevsimi kapsayacak şekilde ileriye dönük biriktirme yapılır; doğrulama eşleştirmesi ancak ilgili `valid_time_utc` geçtikten ve istasyon gözlemi QC'den geçtikten sonra çalıştırılır.
4. **Kalibrasyon Ön Koşulu:** İleriye dönük strict as-of arşiv ve kronolojik `Train < Validation < Holdout` (≥72 saat ambargo) ayrımı tamamlanmadan hiçbir üretim kalibrasyon modeli (`EMOS`, `Isotonic`, `Quantile Mapping`) eğitilmez.

> **Not:** Bu plan kapsamında herhangi bir arka plan zamanlayıcısı veya sürekli indirici (`daemon`) etkinleştirilmemiştir (`forecast_active = false`).
