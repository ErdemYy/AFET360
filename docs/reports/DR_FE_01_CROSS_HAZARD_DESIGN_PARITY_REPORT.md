# DR-FE-01 · Afetler arası tasarım tutarlılığı

| Referans | İncelenen öğeler |
|---|---|
| Deprem #7 · 0b73b71 | Araştırma başlığı, sol gezinme, bilimsel inceleme paneli ve durum etiketleri |
| Sel #13 · 77f5d853 | Atlas, seçim, kayıt ve ayrıntı akışı |
| Heyelan #25 · e5b079a | MapView, katmanlar ve yakınlaştırma denetimleri |
| Meteoroloji #30 · 6abc1ff | Kapsamlı CSS, tercih saklama, rota kabuğu, salt okunur geçit, filtreler ve sayfalama |
| Kuraklık #44 · bc3edd54 | 12 araştırma ekranı, kapsam göstergeleri, eksik veri ve bilimsel sınır sunumu |

PR #42 ağacında bu dört araştırma arayüzü yer almıyor. Meteoroloji kabuğu ve Deprem referans stilleri Kuraklık kapsamına uyarlandı. Ortak BrandMark, MapView, çeviri ve tercih altyapısı kullanıldı. Ana haritada yeni bağlantı ve yedi öğe için duyarlı yerleşim var.

Referans commit’lerinin web kaynakları geçici dizinde birleştirildi. Tabanın ortak dosyaları ve yeni ana harita gezinmesi ile mevcut Vitest testleri çalıştırıldı. İlk denemede üç deprem testi eksik dondurulmuş şema dosyaları nedeniyle durdu. Aynı commit’ten şemalar eklenince 12 dosyada 52/52 geçti. Bu sayı ortak testleri de içerir. Dört bağımsız dalın tarayıcı paketleri ve piksel karşılaştırması NOT_RUN. Referans dallar değiştirilmedi.

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`. Bu beş modül sonraki afet arayüzleri için [bağlayıcı ortak tasarım referanslarıdır](../FRONTEND_DESIGN_SYSTEM.md).
