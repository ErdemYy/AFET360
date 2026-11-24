# Bilimsel sınırlar

| Çıktı | Geçerli bilimsel ifade |
| --- | --- |
| Sismik tehlike | Belirli süre ve varsayımlar altında yer hareketi aşımı. Kesin zaman, konum veya büyüklük öngörüsü yasaktır. |
| Deprem senaryosu | Varsayılan kaynak parametreleri altında olası sarsıntı. Bina güvenliği veya hasar hükmü için saha ve mühendislik verisi gerekir. |
| Sismik olay tespiti | Başlamış olayın sensör veya katalog ile tanımlanması. |
| Deprem erken uyarısı | Deprem başladıktan sonra ilk dalga gözlemleriyle çalışır. Yakın alanda uyarı gelmeden sarsıntı başlayabilir. |
| Yangın hava tehlikesi | Meteorolojik koşullar ve yanıcılık göstergeleri. Yüksek değer yangının çıkacağını garanti etmez. |
| Yangın tespit olasılığı | Belirli grid, ufuk ve uydu gözlem protokolünde tespit edilebilir yeni küme olasılığı. Tutuşma olasılığı ayrı bir hedef ve etiket gerektirir. |
| Sıcak nokta gözlemi | Uydu algılaması, edinim zamanı ve kalite bayrağı. Nokta kesin yangın çevresi veya tutuşma koordinatı sayılmaz. |
| Yayılım | Koşullu simülasyon. Varsayım, başlangıç koşulu, mekânsal çözünürlük ve belirsizlik gösterilir. |
| Sel ve heyelan | Nehir taşkını, ani şehir seli, heyelan duyarlılığı ve tetikleyici tehlike ayrı model hedefleridir. Izgara, ufuk ve belirsizlik açıklanır. |
| Zincirleme tehlike | Grafik bağımlılığı, istatistiksel ilişki ve nedensel kanıt ayrı tanımlanır. Doğrulanmamış bağlar hipotez olarak kalır. |

Endeks birimi, ölçeği ve anlamı tanımlanır. Yüzde olasılık için olay tanımı, hedef pencere, kapsam ve tutulmuş testte kalibrasyon gerekir. Geçerli model yoksa NOT_AVAILABLE, girdi veya kanıt yetmiyorsa INSUFFICIENT_DATA kullanılır. Eksik ve eski ölçümlere sahte değer eklenmez. Gözlem, tahmin, reanaliz, model çıktısı, sentetik veri ve simülasyon açıkça sınıflandırılır.

Resmî uyarının otoritesi ve orijinal metni korunur. Araştırma bildirimi ayrı kanaldadır. AFET360, AFAD, MGM ve diğer yetkili kurumların yerine geçmez. Operasyonel doğrulama olmadan halka acil tahliye talimatı yayımlanmaz. LLM yalnızca doğrulanmış sonuçları açıklayabilir. Kaynaksız bilimsel değer, yeni uyarı veya kesin hüküm üretemez.

Her analiz [veri sözleşmesindeki](DATA_CONTRACTS.md) izlenebilirlik alanlarını sunar. Bilimsel kabul [araştırma metriklerinden](research/ACCEPTANCE_METRICS.md) geçer.

Kaynaklar [USGS deprem öngörüsü](https://www.usgs.gov/faqs/can-you-predict-earthquakes), [USGS erken uyarı kör bölgesi](https://www.usgs.gov/programs/earthquake-hazards/science/blind-zone-earthquake-early-warning), [EFFIS yangın tehlikesi](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast) ve [VIIRS algoritması](https://doi.org/10.1016/j.rse.2013.12.008).
