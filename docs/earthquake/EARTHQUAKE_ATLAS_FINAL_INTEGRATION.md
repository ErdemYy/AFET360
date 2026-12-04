# EQ-FI · Deprem Atlası

Atlas veri kesitini ve çalışma kimliğini birlikte gönderir. API zaman aralığını UTC `[start, end)` biçiminde uygular. Büyüklük ve türü, derinlik ve eksik derinlik, sağlayıcı ve katkı kapsamı, uzlaştırma ve görüş alanı bbox sunucuda süzülür. Tam eşleşme, yüklenen sayfa, sayfa kayıtları ve görünür olay sayısı ayrı sayılır. Görüş alanı değişikliği debounced isteğe bağlanır. İstek kimliği ve iptal ile eski kesit yanıtı etkin listeyi değiştiremez. Tarayıcı en fazla 1.500 olay saklar.

- Zaman çizelgesi ay, hafta, gün, saat veya yıl için tam filtreli katalogdaki UTC kovalarını kullanır. Seyrek kovalar gerçek zamansal konuma yerleştirilir. Geniş tarih sorgularında çok ince kova seçimi kadar kapsam daraltma gerekebilir. Sıfır katalog kaydı ve fiziksel olay yokluğu ayrı olgulardır.
- Oynatma, kayıtlı agregasyon zamanına göre tarayıcıda yüklü olayları süzer. Oynatma sırasında ağ isteği her karede tekrarlanmaz. Tam filtrelenmiş histogram sabit kalır.
- Yoğunluk gerçek WGS84 hücre sayımını ve `not_physical_hazard_map=true` işaretini kullanır. Hücre büyüklüğü 0,05°–1° aralığındadır. Kısmi ürün uzlaştırma durumu ile sunulur.
- MVT, z4–14 aralığında 500/1.500/3.000 olay/karo üst sınırıyla çalışır. MVT API bbox kabul etmediğinden görüş alanı bbox etkinse bu görünüm kapalıdır. MVT çizimi yerel olay noktalarının üstüne bindirilmez. Exact sayı ayrı katalog sorgusundan gelir.
- GEM fay izleri, AOI ve Muğla Copernicus DSM katmanı mevcut veri hakları ve atıf ile çalışır. 3B görünümde episantr yüzeye izdüşürülür. Hiposantr derinliği olay kaydındaki ayrı ölçüdür.
