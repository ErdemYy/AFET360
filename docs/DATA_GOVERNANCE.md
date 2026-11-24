# Veri yönetişimi

Her ürün için sahibi, sağlayıcı, kaynak URL'si, erişim yöntemi, sürüm, lisans, kullanım amacı, atıf, saklama ve paylaşım kararı bulunan bir kayıt açılır. Onaysız kaynak karantinada kalır. Araştırma, türev ürün, ticari kullanım ve yeniden dağıtım kararları ayrı kaydedilir. Kaynak koşulu değiştiğinde yeni edinim gözden geçirilir, eski görünüm açıkça işaretlenir.

1. **Raw** değişmez obje ve manifest. İçerik hash'i, indirme zamanı, kaynak zamanı, ürün kimliği ve koşul sürümü tutulur.
2. **Quality** şema, birim, CRS, geometri, zaman, aralık, tekrar, NoData ve kapsama ölçülür. Girdi içeriği sebepleriyle kabul veya karantinaya ayrılır.
3. **Normalized** UTC ve ortak veri modeli, kaynak değer ve revizyon bilgisiyle saklanır. Geç gelen revizyon ayrı tutulur.
4. **Derived** kod sürümü, model, girdi manifesti, parametre, iş kimliği ve çıktı hash'iyle izlenir. Tek bir analizden tüm girdilere geriye gidilebilir.
5. **Published** veri kökeni, lisans atfı, kalite, kaynak gecikmesi ve belirsizlik arayüz ve dışa aktarımda görünür.

Partner kaynağıyla kısıt yoksa Phase 2 için önerilen varsayılanlar, geçici indirme 24 saat, karantina 30 gün, yenilenebilir raw cache 90 gün. Deney girdileri lisans ve araştırma saklama onayıyla hash veya izinli immutable kopya kullanır. Pilot ortak disk üst sınırı 20 GiB. Saklama işi referanslı kanıtı veya yasal koruma altındaki kaydı silmeden önce kontrol eder. Kişisel bölge/kimlik verisi minimum tutulur, silme talebi ana kayıt, bildirim ve yedek saklama politikasına yansır.

Sağlayıcı için milyar ölçekli global istek yerine AOI, tarih ve değişken kısıtları uygulanır. Gözlenen freshness sağlayıcının beyan ettiği yayın aralığıyla birlikte raporlanır. Eski veriye STALE, eksik kapsam için PARTIAL veya INSUFFICIENT_DATA uygulanır. Tek kaynak kesintisi başka kaynağı eşdeğer gözlem olarak göstermeyi gerektirmez.

[Kaynak envanteri](DATA_SOURCES.md) · [Sözleşmeler](DATA_CONTRACTS.md) · [Güvenlik](SECURITY_MODEL.md)
