# FL-FE-01 · Görsel QA

15 Aralık 2026 · Chromium, production Next.js build · **TEST_FIXTURE**, **EMPTY_STATE** ve **ERROR_STATE**.

| Görünüm | Flood koşulu | Earthquake eşlemesi |
| --- | --- | --- |
| 1440×900 koyu / TR | Altı ekran görüntüsü | PR #7 EQ-8F `after` dizisindeki aynı viewport, tema ve dil |
| 1440×900 açık / TR | Altı ekran görüntüsü | Aynı |
| 768×900 koyu / TR | Altı ekran için başlık, tema, dil ve yatay taşma kontrolü | Flood tablet doğrulaması |
| 390×844 açık / EN | Altı ekran görüntüsü | PR #7 EQ-8F `after` dizisindeki aynı viewport, tema ve dil |
| Boş ve hata | Boş katalog ve 503 genel bakış ekran görüntüsü, 413 Atlas durumu | Flood durum doğrulaması |

Chromium 7/7 Playwright testi geçti. Altı ekranın 24 viewport/tema/dil kontrolünde yatay sayfa taşması görülmedi. 18 ana fixture görseli ve iki durum görseli üretildi. QA çıktısının `comparison` dizinindeki 21 çift, solda kayıtlı Earthquake referansını ve sağda Flood fixture ekranını içerir. Flood Atlas testinde dış altlık isteği engellenerek nötr altlık, görünür yaklaşık nokta ve inspector seçimi denetlendi. Pilot raster ve canlı karo kapsamı bu kanıtlardan çıkarılamaz.

Görsel kontrol sırasında başlık ve rail seçicilerinin kapsamlandırması düzeltildi. Mobil Atlas, Earthquake gibi haritayı önce gösteriyor. Katman ve denetçi dar ekranda diyalog olarak açılıyor. Escape kapatıyor ve odağı açan kontrole döndürüyor. Bilimsel grafik etkileşimi ve veri tablosu alternatifi PR #7 bileşeninden geliyor.

Görseller yerel QA çıktısıdır ve Git dışında tutulur. Canlı Flood tabanı, fiziksel cihaz ve gerçek ekran okuyucu **NOT_RUN**. Karşılaştırma durumları [tasarım kabul matrisinde](FL_FE_01_EARTHQUAKE_PARITY_MATRIX.md) kayıtlıdır.
