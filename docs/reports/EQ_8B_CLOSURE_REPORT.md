# EQ-8B nihai kapanışı

2 Aralık 2026 · **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. Kullanıcı Atlas görsellerini ve belgelenen mevcut kapsamı kabul etti.

Draft PR #7 üzerinde önceki atlas uygulaması `2664417` için Review CI `46876580830`, inceleme teslimi `bf90d8c22ec47d2c5943f9653a1552eaebfe4d2b` için Review CI `46877829351` başarılı. Kapanış referansı e00a3e96e56a6d3baf8ab78d4362f4c38bb1c5f8 için [Review CI 46886256530](https://github.com/ErdemYy/AFET360/actions/runs/46886256530) başarılı ve PR #7 taslak/açık.

Atlas, yüklenen olay kapsamını harita ve zaman çizelgesinin yanında açıklıyor. Beşeri inceleme için katalog ölçeği ayrı backend işine aktarıldı. Yüklenen örneklem katalog toplamından ayrıdır. 48.934 katalog kaydının aynı anda haritada gösterimi doğrulama kapsamı dışındadır. [Birleşik backend devri](../earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

Onaylı Muğla arşivindeki Copernicus GLO-30 Public COG v1 yükseklik, eğim, bakı ve gölgeleme dosyalarının SHA-256 değerleri çevrimdışı benchmark kayıtlarıyla eşleşti. Dört COG, edinim manifesti, benchmark ve onaylı pilot sınırı doğrulanıp izole dizine kopyalandı. Altı ham pafta orijinal arşivde hash doğrulamasından geçti. İzole veritabanına mevcut AOI ve terrain katalog işlevleri üzerinden kayıt yapıldı. Manifest `NOT_GENERATED` durumundan `DISPLAY_READY` durumuna geçti. Kapsam Muğla pilot DSM, EGM2008, 30 m. Atlas 3B etkinleştirildiğinde kamerayı pilot kapsamına getirir ve episantrları yüzeye izdüşürür. Deniz tabanı verisi yoktur.

Microsoft Edge tarayıcısında 3B kontrolü etkinleştirildi. İzole uçtan `200 image/png` Terrarium döşemesi alındı. Copernicus atfı, pilot kapsamı ve 3B harita görüntüsü doğrulandı. Görsel kanıt `.local/eq8c-review/` altında saklanıyor. Bilimsel DEM kalite kabulü önceki Muğla pilotu kapsamında kalır.
