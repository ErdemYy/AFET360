# Sınanabilir araştırma boşlukları

Bu boşluklar incelenen çalışmalar ve ürün belgeleriyle sınırlı. Yerleşik yöntemlerin varlığı kabul ediliyor. Tüm literatürde bir özelliğin bulunmadığı iddia edilmiyor. [Kanıt seti](LITERATURE_REVIEW.md) · [Platformlar](COMPETITIVE_ANALYSIS.md)

| Boşluk | En yakın kanıt | AFET360 deney kapısı |
| --- | --- | --- |
| İhraç-zamanı sosyal/meteoroloji revizyonları ve coverage eşlenmiş skor | EFFIS/PREV/SINGLE ürünlerinde forecast var. Mersin aday FWI ve birden fazla bölgesel çalışma retrospektif veri kullanıyor. Point-in-time join yerleşik. | E007/E012/E015, aynı hedefte reanalysis ile archived issue farkı ve audit'te sıfır geleceğe bakma. Varsayıma dayalı lag ile operasyon skorunu ayır. |
| Nadir VIIRS tespitinde yokluk kanıtı ve tahminden kaçınmanın ortak raporlanması | VIIRS ürün çalışmaları sensör yanlılıklarını açıklar. SelectiveNet ve OOD/AOA yöntemleri genel literatürde. | E009/E010, gerçek mask ve kapsama, eş coverage'da FAR/POD, unknown oranı ve tam evrende uyarısız olaylar. |
| Muğla 24/48/72 saat için yerel/transfer ablation | EFFIS fiziksel FWI, Gelabert ve ark. yerel/ortak RF tutuşma olurunu kıyaslar. SeasFire ve yayılan yangın benchmark'ları farklı hedef ve ölçekler. | E001/004/011/013, aynı VIIRS hedefi, kilitli split ve yeterli dış veri. |
| Yangın sonrası etki ve belirsizlikli karar desteği | Staley/Rengers havza ve eşikleri, Galaitsi karar araçları. Türkiye sıcaklık-kuraklık-yangın birlikteliği zincirin üst kısmı. | E016, bağımsız yağış ve havza event. Yalnız veri kapısı açılırsa ek bilgi, yoksa senaryo. |

Birincil tezin çekirdeği ilk iki boşluk ve Muğla ablation. H4/H6 dış veri ya da zaman yetersizliğinde tez kabulü için zorunlu yapılmaz.
