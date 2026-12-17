# MET-FE-01 afetler arası tasarım uyumu

| Yüzey | İncelenen referans | Meteoroloji uygulaması |
| --- | --- | --- |
| Başlık ve araştırma alanı | Deprem başlık, rail ve bilimsel denetim paneli | Aynı marka, çalışma alanı yönlendirmesi, içerik atlama bağlantısı ve sınır paneli |
| Görsel tokenlar | Flood araştırma CSS ve Heyelan kabuk bileşeni | Koyu lacivert, açık panel, turkuaz seçim, kehribar sınırlama. Flood kabuk kuralları Meteoroloji kapsamına alındı |
| Ana harita afet menüsü | Flood yedi girişli küçük ekran yerleşimi | Yedi girişli responsive menü ve Meteoroloji bağlantısı |
| Harita | AFET360 MapLibre ve Heyelan atlası | Ortak MapView, il seçimi, istasyon nokta katmanı, bbox, yakınlaştırma ve erişilebilir seçim listeleri |
| Rapor alanı | Flood ve Heyelan filtre, tablo ve kaynak panelleri | Seçili araştırma görünümü, şema koşullu filtre, sayfalama, ayrıntılar ve grafik tablosu |
| Dil ve tema | Deprem, Flood ve Heyelan tercihleri | Ortak tema ve dil saklama anahtarı. Backend kaynak metni özgün dilinde görüntülenir |

Deprem, Flood ve Heyelan kaynakları salt okunur incelendi. Bu afetlerin araştırma sayfaları MET-9 tabanında bulunmuyor. Kabul edilen kaynakların izole kopyalarında, Chromium 390 px ile `/earthquake`, `/flood` ve `/landslide` ana ekranları 200 ve beklenen başlıkla açıldı. Bu smoke mevcut tasarım referanslarını kapsar. MET-9 dalında birleşik afet regresyonu `NOT_RUN`. Ana harita navigasyonu Playwright kapsamındadır.

## Bağlayıcı tasarım referansları

Deprem, Flood, Heyelan ve Meteoroloji sonraki AFET360 modülleri için bağlayıcı ortak tasarım referanslarıdır. Başlık, gezinme, tema, harita, veri tablosu, erişilebilirlik ve küçük ekran davranışları [ortak tasarım sistemi](../FRONTEND_DESIGN_SYSTEM.md) kapsamında uygulanır.

Meteoroloji görsel kabulü `USER_VISUAL_ACCEPTED`, incelenen commit `c3b22db7fc424b18954697021dc8a388fdcbd482`, bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. [Full CI 49997265104](https://github.com/ErdemYy/AFET360/actions/runs/49997265104) (SUCCESS, 19/19).

[Deprem PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [Flood PR #13](https://github.com/ErdemYy/AFET360/pull/13) · [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25) · [Taslak PR #30](https://github.com/ErdemYy/AFET360/pull/30)
