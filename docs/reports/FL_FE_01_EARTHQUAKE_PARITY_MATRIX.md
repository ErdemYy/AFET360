# FL-FE-01 · Earthquake tasarım tutarlılığı kabul matrisi

Referans [PR #7](https://github.com/ErdemYy/AFET360/pull/7), `0b73b711016fd99483de24836abb0ea8c3161784`. Eş koşullar 1440×900 koyu/TR, 1440×900 açık/TR ve 390×844 açık/EN. 768×900 ayrıca Flood taşma kontrolüne dahildir.

| Earthquake ekranı | Flood karşılığı | Kabul ölçütü | Sonuç |
| --- | --- | --- | --- |
| Genel Bakış | Genel Bakış | Başlık ölçeği, rail, bölünmüş katalog, aynı kart kenarı, şema ve bilimsel sınır paneli | PASS · TEST_FIXTURE |
| Atlas | Sel ve Taşkın Atlası | Filtre–harita–denetçi, kontrol yerleşimi, atıf, opaklık, legend ve dar ekranda harita önceliği | PARTIAL · Kontrol ve seçim fixture PASS. Canlı altlık ve PostGIS katman karşılaştırması açık. |
| Sismisite | Bilimsel Analiz Laboratuvarı | Başlık, grafik eksenleri, SVG panel, veri tablosu alternatifi ve durum alanı | PASS · TEST_FIXTURE |
| Mekânsal Kümelendirme | Bilimsel Analiz Laboratuvarı | Ortak analiz panelleri, yöntem/kohort açıklaması ve denetlenebilir kapsam | PASS · TEST_FIXTURE |
| Artçı Deprem | Tarihsel Katalog | Kayıt kapsamı ve filtreler üstte, seçilen kayıt ve kanıt sayfanın devamında | PASS · TEST_FIXTURE |
| Yer Hareketi | Hidroloji ve Arazi | Metadata kartı, kaynak bilgisi, bilimsel sınır ve kullanılamayan ürün durumu | PARTIAL · Görsel düzen fixture ile, gerçek dolu hidroloji ve raster metadata DB koşusu açık. |
| Bilimsel Kaynak Merkezi | Bilimsel Kaynak Merkezi | Hak/erişim filtresi, açılır kaynak satırı, durum etiketi, köken/kalite hiyerarşisi | PASS · TEST_FIXTURE |
| Ortak başlık, rail ve kontroller | Altı Flood rotası | AFET360 işareti, 67 px masaüstü başlık, aynı renkler, tipografi, grid, border ve odak | PASS · TEST_FIXTURE |
| Mobil gezinme ve Atlas paneli | Altı Flood rotası | Aynı breakpoint ailesi, etkin alan etiketi, Escape ve odak dönüşü | PASS · TEST_FIXTURE |
| Ortak tema ve dil | Ana platform ve Flood | Tercihin aynı depolama anahtarında kalması, TR/EN, koyu/açık/sistem | PASS · TEST_FIXTURE |
| Kullanıcı görsel onayı | Genel Bakış, Atlas, Tarihsel Katalog, Hidroloji ve Arazi, Bilimsel Analiz Laboratuvarı ve Bilimsel Kaynak Merkezi | 15 Aralık 2026’da kullanıcı [PR #13](https://github.com/ErdemYy/AFET360/pull/13) üzerindeki altı ekranın görsel kabulünü açıkça onayladı. Görsel referans commit’i 8cdc22f486ab1c16030df7d30ae4a1216e8f4902. PR durumu OPEN / DRAFT. | USER_VISUAL_ACCEPTED |

Canlı Flood PostGIS tarayıcı doğrulaması, kalıcı DB yeniden başlatma testi (FL1-R17), Q09 batch/veritabanı ayrımı, Q10 çatışma durumu, DFO lisans incelemesi, GFD erişim koşulu ve bilimsel model engelleri (MODEL_NOT_TRAINED, CLUSTERING_NOT_RUN) açık.

Earthquake bilimsel işlevleri örneğin snapshot seçimi, sismisite modeli, artçı dizisi ve DSM katmanı kendi modülünde kalır. Flood eş sayfa yapısı üzerinden kendi API ürünlerini sunar.
