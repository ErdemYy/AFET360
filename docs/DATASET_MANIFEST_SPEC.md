# Veri seti manifesti v1

`operational.historical_acquisitions` kabul veya karantinaya dair immutable plan, iş ve manifest kaydı tutar. Zaman aralığı UTC, mekânsal kapsam ise istek bbox veya istek noktasıdır. Dönen model grid noktası ayrı alan taşır. Bbox gözlem fırsat maskesi sayılmaz.

Manifest ürün ve istenen sürümü, kaynakta kanıtlanan sürümleri, parser ve normalizasyon sürümünü, ham ve kanonik SHA-256 değerlerini, dış istek bütçesini, kaynak revizyonu ve provenance kimliklerini, atıf ve lisansı taşır. Fiilî değişkenler, beklenen birimler, eksik ve reddedilen satırlar ürün bazında kaydedilir. Kaynak model revizyonu kanıtlanmadığında liste boş kalır. Arşiv örnekleri retrospektif kullanımla sınırlıdır.

Kimlik, sürümlü normalize bilimsel içerik ve kalite bilgisinin kanonik hash'inden UUIDv5 olarak türetilir. Veri alınış saati, ham gövde kodlaması ve boyutu bilimsel kimliği değiştirmez. Parse edilemeyen yanıtlarda ham hash karantina kimliğine katılır. Aynı normalize içerik ve lineage ile ikinci manifest oluşmaz. Ham verinin özeti saklanır. API ham bayt, anahtar, URL ve kişisel yerel yol sunmaz.
