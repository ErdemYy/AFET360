# EQ-8B inceleme çözümü

Durum **REVIEW_REQUIRED**. Kullanıcı görsel incelemesi bekleniyor.

Draft PR #7 üzerinde önceki atlas uygulaması `2664417` için Review CI `46876580830`, inceleme teslimi `bf90d8c22ec47d2c5943f9653a1552eaebfe4d2b` için Review CI `46877829351` başarılı. Yeni teslimin CI kanıtı EQ-8C teslim raporunda izlenir.

Atlas, yüklenen olay kapsamını harita ve zaman çizelgesinin yanında açıklıyor. Beşeri inceleme için katalog ölçeği ayrı backend işine aktarıldı. [Atlas backend devri](../earthquake/EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md)

Onaylı Muğla arşivindeki Copernicus GLO-30 Public COG v1 yükseklik, eğim, bakı ve gölgeleme dosyalarının SHA-256 değerleri çevrimdışı benchmark kayıtlarıyla eşleşti. Dört COG, edinim manifesti, benchmark ve onaylı pilot sınırı doğrulanıp izole dizine kopyalandı. Altı ham pafta orijinal arşivde hash doğrulamasından geçti. İzole veritabanına mevcut AOI ve terrain katalog işlevleri üzerinden kayıt yapıldı. Manifest `NOT_GENERATED` durumundan `DISPLAY_READY` durumuna geçti. Kapsam Muğla pilot DSM, EGM2008, 30 m. Atlas 3B etkinleştirildiğinde kamerayı pilot kapsamına getirir ve episantrları yüzeye izdüşürür. Deniz tabanı verisi yoktur.

Microsoft Edge tarayıcısında 3B kontrolü etkinleştirildi. İzole uçtan `200 image/png` Terrarium döşemesi alındı. Copernicus atfı, pilot kapsamı ve 3B harita görüntüsü doğrulandı. Görsel kanıt `.local/eq8c-review/` altında saklanıyor. Bilimsel DEM kalite kabulü önceki Muğla pilotu kapsamında kalır.
