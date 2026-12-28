# Deprem araştırma arayüzü · EQ-FI

Sekiz araştırma yüzeyi mevcut araştırma menüsü, açık/koyu tema, TR/EN tercihleri ve MapLibre ile çalışır. Deprem kataloğu, sismisite, kümelendirme, artçı modelleri, PSHA ve GMM bağımsız araştırma bağlamlarına sahiptir. Genel Bakış ve Bilimsel Yetenekler canlı kayıt sayısını gösterir. API envanteri EQ-BE4 OpenAPI sözleşmesinden hesaplanır.

## Bağlanan servisler

| Yüzey | Yeni veya genişletilen okumalar |
| --- | --- |
| Atlas | Kanonik olay filtreleri ve keyset cursor, UTC agregasyonu, katalog yoğunluğu, MVT |
| Sismisite | Tinti–Mulargia ve zamansal tamamlılık |
| Kümelendirme | Yaklaşık HDBSCAN listesi, üye/gürültü GeoJSON, genişletilmiş küme bilgisi, kayıtlı ikinci fay null modeli |
| Artçı | Üyeler, gözlenen seri, STAI, ortak belirsizlik ve duyarlılık; mevcut retrospektif holdout |
| Tehlike | Ürün matrisi, sayısal eğri listesi ve ayrıntısı, raster listesi, TileJSON, PNG, hücre örneği; mevcut GMM |
| Kaynak ve Genel Bakış | FK/manifest kökeni, kaynak kapıları, koşu/kohort/eğri/raster envanteri |

82 GET tüm backend envanteridir. Yukarıdaki kapsama 19 yeni GET yolu ve üç mevcut okumanın genişletilmesi (kanonik olay, küme çalışmaları, fay ilişkisi) girer. Diğer mevcut frontend okumaları ilgili ekranlarda sürer.

BFF yalnız tanımlı amaçlara yönelik yolları kabul eder. İstek aynı origin ve loopback ile, yerel araştırma ayarı açıkken çalışır. JSON yapısı bilimsel bayraklarla kontrol edilir. PNG ve MVT ayrı içerik tipiyle ve boyut sınırıyla aktarılır. Harita, karo adresini yerel BFF yolundan kurar. TileJSON içindeki uzak adresler kullanılmaz. Araştırma yanıtları `private, no-store` taşır.

[Atlas](EARTHQUAKE_ATLAS_FINAL_INTEGRATION.md) · [Laboratuvarlar](EARTHQUAKE_SCIENTIFIC_LABS_FINAL_INTEGRATION.md) · [Tehlike](EARTHQUAKE_HAZARD_FRONTEND_INTEGRATION.md) · [Kabul matrisi](../reports/EQ_FI_ACCEPTANCE_MATRIX.md)
