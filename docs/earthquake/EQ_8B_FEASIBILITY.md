# EQ-8B deprem atlası fizibilitesi

Başlangıç fizibilite kaydı. EQ-8A kapanışından sonra atlas geliştirildi ve EQ-8B **REVIEW_REQUIRED** durumundadır. İzole runtime'ın yerel arazi varlığı sağlamaması durumunda 3B kapalı kalır. [Teslim](../reports/EQ_8B_REPORT.md)

1. `/earthquake/atlas` rotasını çalışma alanının tema, çeviri, snapshot ve yerel API sınırlarıyla birleştir. AOI sınırlarını `/aois` coğrafi koordinatlarından üret. Atlasın ilk açılışında veri katmanları için kaynak ve zaman kapsamını göster.
2. `/canonical-events` sözleşmesindeki snapshot, AOI, dönem, büyüklük ve sayfalama filtrelerini koru. Bu donmuş uç, harita bbox parametresi kabul etmiyor. Tam atlas için bbox veya tile sorgusu ayrı backend sözleşme incelemesi gerektirir. Yerel prototipte açıkça sınırlanmış bir sayfanın harita filtresi ve MapLibre GeoJSON nokta kümelendirmesi denenebilir. Görünümde sayfa truncation, yükleme bütçesi ve zoom kapsaması görünür olmalı. Binlerce DOM marker oluşturma.
3. `/faults/geojson` uç noktasının bbox süzmesini ve segment ayrıntılarını kullan. GEM GAF-DB için atıf ve CC BY-SA 4.0 koşulunu harita üzerinde koru. Uygun yetkiler olmadan engelli fay kaynaklarını dahil etme.
4. Mevcut MapLibre [harita](../../apps/web/app/workspace/map-view.tsx) ve [arazi](../../apps/web/app/workspace/terrain.tsx) mantığındaki katman, seçim, azaltılmış hareket ve 2B/3B kontrollerini devral. DEM alanı ve zoom kapsamı bilinmeden Ege AOI'nin tamamına topografya atama. Derinlik km olarak ayrı görsel değişken ve yazılı açıklamayla gösterilmeli. Düşey abartı, yüzey arazi modeli ve odak derinliği ayrı açıklanmalı.
5. Seçili kanonik olaya bağlı detay, kaynak revizyonları ve 2B fay yakınlığı denetçisini kur. Kimlik, kaynak önceliği, derinlik bilinmiyor/sabit, orijinal magnitude türü ve belirsizlikleri koru. Kayıt düzeyinde ISC katkısı için mevcut yerel erişim sınırı geçerlidir.
6. Playwright ile klavyeyle olay ve katman seçimi, erişilebilir eşdeğer liste, renk körlüğüne uygun katmanlar, 2B/3B geri dönüş, sahada veri yokluğu, hızlı pan/zoom iptalleri ve ağ/sunum bütçesi ölçülür. Bilimsel harita yorumları bağımsız incelenir.

[API envanteri](EARTHQUAKE_API_ENDPOINT_INVENTORY.md) · [Frontend sözleşmesi](EARTHQUAKE_FRONTEND_API_INTEGRATION.md) · [ISC sunum sınırları](EARTHQUAKE_BACKEND_FREEZE.md)
