# Deprem atlasında tarihsel zaman

UTC tarih aralığı dahil başlangıç ile bitiş gününün ertesi gece yarısını hariç tutan API filtresi kullanır. Büyüklük ve uzlaştırma sunucuda uygulanır. Derinlik, tercih edilen kaynak, bilinmeyen değer ve görüş alanı yüklenen kayıtlarda uygulanır.

Sayfa başına 100, sorgu başına en çok 1.500 tarayıcı kaydı yüklenir. Katalog üyeliği, yüklenen kayıtlar, görüş alanı ve kısmi sonuç ayrı gösterilir. Filtrelenmiş toplam API’de sunulmadığında “Bildirilmedi” görünür. Eski katalog kesitleri zaman filtresiyle istenir.

Histogram yalnızca yüklenen ve yerel filtrelerden geçen kayıtlara dayanır. UTC oluşum zamanları kronolojik sıralıdır. Oynatma imleci harita görünürlüğüne üst zaman sınırı uygular. Duraklatma, seek, adım, 1×/2×/4× ve sıfırlama vardır. Sekme gizlenince oynatma durur. Azaltılmış hareket altında manuel seçim desteklenir.

[Zaman çizelgesi](../../apps/web/app/earthquake/atlas/timeline.tsx) · [Sayfalama ve iptal](../../apps/web/app/earthquake/atlas/use-atlas.ts)
