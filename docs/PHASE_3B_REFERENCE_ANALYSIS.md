# Phase 3B PNG referans incelemesi

Her iki dosya tarayıcı arayüzü geliştirilmeden önce doğrudan açıldı. Dosyalar `Design/References/Phase-3B/` altında çift uzantıyla bulunuyor. PNG imzası, boyutları ve SHA-256 değerleri kaydedildi.

| Gerçek ad | Boyut | SHA-256 |
| --- | --- | --- |
| AFET360_Map_Dark.png.png | 1672 × 941 | `6bc882eebe41b9de05a3622e4cd0c4e64504502b1fb7c03cfd457e1c7220fb40` |
| AFET360_Map_Light.png.png | 1672 × 941 | `126e164880680c624e689d72b2a3099fd2ec63810ec737593ba389a3a6e90337` |

## Koyu referans

Yatay üst çubukta turkuaz radar ve AFET360 kimliği solda, ince çizgi ikonlu birincil gezinme ortada. Seçili modda turkuaz alt çizgi ve hafif yüzey vurgusu var. Sol panel üç veri grubuna ayrılıyor. Katman ve filtre sekmeleri aynı genişlikte. Sağ panelde bağlam seçimi, hücre kimliği, veri özeti, ince yatay ayrımlar, küçük sayısal kartlar ve zaman grafiği var. İnce kenarlıklar koyu panelleri birbirinden ayırıyor. Harita geniş ve koyu deniz alanı, turkuaz AOI ve ince grid çizgileri arasında kontrast kuruyor. Alt iç çubukta lejand, bağımsız alt sırada zaman kontrolleri bulunuyor. Isı, yağış ve deprem halkaları örnek görsel öğeler.

## Açık referans

Beyaz üst çubuk ve yüzeyler, hafif mavi-gri ayraçlar, koyu lacivert metin ve daha koyu turkuaz aktif durum birlikte kullanılıyor. Sol panel daha dar, filtreler katmanların altında açık ve opaklık kaydırıcıları satırlarla eşleşiyor. Sağ panelde açık zeminli koordinat özeti, metrikler, çizgi grafiği ve veri kalitesi satırları var. Lejand beyaz kutu olarak harita üzerinde. Üst sağdaki konum kartı bağlamı güçlendiriyor. Alt bölüm tarih ve kaynak durumunu sıkıştırılmış yatay gruplara yerleştiriyor. Aynı harita hâkimiyetine karşın açık yüzeylerin sınırları gölgeye daha az, kenarlığa daha çok dayanıyor.

## Uygulama karşılığı

Radar işareti özgün SVG. Geniş ekranlarda üst gezinme, iki yan panel ve bağımsız zaman sırası kullanılıyor. Koyu vektör altlıkta deniz lacivert ve kara düşük doygunluklu yeşil-mavi. Açık altlıkta deniz mavi-gri ve kara açık krem. Bilimsel katmanlar çizgi ve nokta olarak ayrı. Kayıt kimliği, üç veri türünden hangilerinin bulunduğu ve UTC zaman serileri sunuluyor. Harita vektör altlık kullanıyor. VIIRS kümelerinin gerçek noktaları, USGS episantrı ve Open-Meteo örnekleri kendi geometri ve ürün anlamını koruyor. Tarayıcı ekran görüntüleri için [görsel QA](reports/PHASE_3B_VISUAL_QA.md) kaydına bakın.
