# Atlas katalog sorguları

Mevcut salt okunur uç snapshot, run, AOI, UTC tarih, büyüklük ve uzlaştırma süzgeçleriyle sayfa başına en çok 100 kayıt döndürüyor. Atlas en çok 1.500 olay yükler. Derinlik, sağlayıcı ve harita görüşü yüklenmiş kayıtlarla sınırlıdır. Üyelik sayısı, süzülmüş sorgu toplamından ayrı gösterilir.

- Sürüm kontrollü sözleşmeye WGS84 görüş kutusu, bilinmeyen derinliğin açık seçimi ve sağlayıcı kohortu eklenebilir. Tarih çizgisi geçişi, boş kapsama, koordinat aralıkları ve UTC sınırlarının dahil olma biçimi sözleşmede tanımlanmalıdır.
- Sunucu aynı koşullar ve değişmez run/snapshot üzerinden kesin ya da açıkça yaklaşık toplam, kararlı cursor ve aynı kapsamda UTC zaman dilimi toplamları döndürmelidir. Özetin kapsamı, ölçek ve kovalar istemciye bildirilmelidir.
- Yakınlaştırma düzeyine bağlı gösterim agregaları veya vektör döşemeleri ayrı katman olmalıdır. Görselleştirme kümeleri bilimsel kümelendirmeden ayrı tanımlanır. Düşük zoom çıktıları için bile veri kaynağı hakları denetlenir.
- PostGIS planları, p50/p95 gecikme, sayfa ve döşeme boyutları ile iptalin sunucuya etkisi farklı görüş ve katalog boyutlarında ölçülmelidir. Zaman bütçesi, sınırlı paralellik ve kararlı sayfalama regresyon kapsamına alınmalıdır.
- Uçlar salt okunur kalmalı ve harici veri toplama tetiklememelidir. ISC BY-NC kapsamı yerel araştırma ve fail-closed servis politikasıyla korunmalıdır. API ve UI değişiklikleri için ayrı backend onayı gerekir.
