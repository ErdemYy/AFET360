# INTEGRATION-02 · Görsel inceleme

28 Aralık 2026 · REVIEW_REQUIRED_WITH_LIMITATIONS

Tek Next.js üretim derlemesi, tek FastAPI ve izole PostGIS üzerinde Chromium kullanıldı. Yerel galeri `.local/qa/index.html` altındadır. Ana harita, Afetler menüsü, yedi giriş ekranı, altı atlas ve sistem sayfası 1440 × 960 pikselde çekildi. Görüntüler ve geçici test kayıtları Git dışında tutulur.

## Birleşik görsel kabul

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır.

## Kabul kapsamındaki ortak arayüz değişiklikleri

1. Tek modüle giden yedinci başlık bağlantısının yerini **Afetler** düğmesi ve mevcut dialog düzeni aldı. Altı eski harita modu kaldı. 1280 piksele kadar başlık iki sıraya geçer. 320 px ölçümünde logoya değen arama simgesi için 360 px ve altında logo ve dil düğmesi boşlukları küçültüldü. Modül içi başlık, yan menü, grafik, tablo, renk ve tipografi değişmedi.
2. Ana harita ulusal sicilin sınırlarına açılır. Sağ panelde il seçimi ve mavi geometrik merkezler, Türkiye ile Muğla pilotunun ayrımı ve kaynak atfı eklendi. Mevcut pilot odaklama kontrolü korundu.
3. Yangın moduna geliştirme durumu eklendi. Heyelan atlası sorguları ulusal sınırla kesişir. Dışarıda kalan görünüm ayrıca belirtilir.

## İnceleme bulguları

- 320 ve 768 px EN/açık, 390, 1024 ve 1440 px TR/koyu denendi. Her rotanın doğrudan açılışı, belge genişliği, dil, tema ve tarayıcı hataları ölçüldü. Eski `/system` sayfası bağımsız Türkçe sistem ekranıdır.
- Üç turda 21 modül girişi ve geri dönüş ile ileri gezinme çalıştı. Son üç çöp toplama ölçümünde belge sayısı 2, DOM düğümü 1316 kaldı. JS heap sırasıyla 15.789.232, 16.621.252 ve 17.110.376 bayt. Dokuz iptal edilen API isteği, sıfır yakalanmamış sayfa hatası. Artış nedeniyle uzun oturum sızıntı değerlendirmesi açık.
- Filtre, grafik ve tablo testleri arasında sel alt havza alanı, meteoroloji NULL grafiği ve istasyon seçimi, heyelan dönem ayrımı ve ortak grid sayfalaması yer alır. Kontrollü test yanıtları yalnız testlerde kullanıldı. Gerçek arşivle tüm sayısal eşleşmeler kanıtlanmadı.
- [Ana harita](http://127.0.0.1:3182/) ve modül girişleri görsel referanstır. Kullanıcı onayı atlanan testleri, kalıcı veri aktarımını veya bilimsel model geçerliliğini kapsamaz.
