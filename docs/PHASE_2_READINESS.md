# Phase 2 hazırlık notu

24 Kasım 2026 tarihli belge incelemesi. Provider kayıtları, sürümlü arayüz, retry, rate limit, sağlık, provenance ve test adapter mevcut. Gerçek provider bağlantısı için kaynak onayı, izin, erişim ve veri kanıtı kapısı açık.

| Ön koşul | Gerekli doğrulama |
| --- | --- |
| NASA FIRMS | Kullanıcı kendi e-posta adresiyle MAP_KEY isteyebilir. Anahtar yerel gizli dosya olarak yönetilir. Alan, ürün, zaman ve lisans için küçük ilk pilot tanımlanır. Hotspot termal tespittir. [NASA FIRMS MAP_KEY](https://firms.modaps.eosdis.nasa.gov/api/map_key/) |
| Open-Meteo | Ücretsiz API kullanım koşulu ve veri atfı ayrı kaydedilir. Tahmin modeli, değişken, ufuk ve kota pilot bazında seçilir. [Kullanım koşulları](https://open-meteo.com/en/terms) |
| Tarihsel NWP | Historical Forecast zaman serisi ve tek model koşuları farklı ürünler. 24/48/72 saat ile yayın ve erişim kanıtı Single Runs ve arşiv metadata’sıyla ayrı sınanır. [Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api) |
| USGS ve AFAD | USGS ComCat sorgusu ve feed sözleşmesi aday. AFAD sertifika zinciri, ürün erişimi ve yeniden dağıtım izni açık. TLS ve hostname doğrulaması korunur. Deprem veri entegrasyonu için Phase 7 bağımlılıkları değerlendirilir. [USGS FDSN](https://earthquake.usgs.gov/fdsnws/event/1/) · [Yerel risk kaydı](RISK_REGISTER.md) |
| Muğla sınırı ve VIIRS kapsaması | OSM TR-48 sürüm 78 akademik pilot referansı onaylandı. AOI türetimi ve üretim grid orijini Phase 3'e bağlı. Negatif etiket için geçiş/bulut ve gözlem fırsatı kanıtı gerekir. [Pilot referansı](MUGLA_PILOT_BOUNDARY.md) |
| Zaman ve yeniden dağıtım | Her üründe gözlem, yayın, erişim, ingest, geçerlilik, kaynak revizyonu ve kanıt ayrı korunur. Saklama, türev veri ve yeniden dağıtım koşulları ürün bazında onaylanır. [Zaman semantiği](TEMPORAL_SEMANTICS.md) |

Phase 2A kaynak sicili, lisans, erişim ve TLS hazırlığı. 2B Open-Meteo tahmin adapter ve zaman metadata’sı. 2C FIRMS aktif yangın gözlemi ve küçük AOI smoke. 2D USGS/AFAD erişim hazırlığı ve sözleşme değerlendirmesi, gerçek deprem entegrasyonu Phase 7 yol haritasına bağlı. 2E kalite, lineage, dedup, kontrollü tarihsel pilot ve entegrasyon kabulü. Mevcut 2A–2C yol haritası bu alt kapılarla ayrıntılanabilir. Gerçek veriye erişim testi, anahtar isteme, büyük indirme ve canlı zamanlayıcı bu belge çalışması kapsamında yapılmadı. [Yol haritası](ROADMAP.md)
