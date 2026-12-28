# TS-FE-01 · Afetler arası tasarım uyumu

TS9 tabanında diğer araştırma ekranlarının kaynakları yok. Altı PR başlığındaki Git sürümlerinin frontend ve sözleşme dosyaları geçici dizinlerde sınandı. Referans çalışma ağaçlarına yazılmadı.

| Modül | PR | Sürüm | Vitest |
|---|---:|---|---:|
| Deprem | 7 | 0b73b71 | 34/34 |
| Sel | 13 | 77f5d85 | 19/19 |
| Heyelan | 25 | e5b079a | 20/20 |
| Meteoroloji | 30 | 6abc1ff | 15/15 |
| Kuraklık | 44 | 4f0e07e | 15/15 |
| Çığ | 54 | 935a1ae | 17/17 |

Deprem testlerinde ilk kopyada eksik olan OpenAPI dosyaları aynı commit’ten eklenerek tekrar çalıştırıldı. Sonuçlar ayrı sürümlere aittir. Birleşik yedi modüllü tarayıcı regresyonu yapılmadı.

Deprem referansından gelen açık/koyu renkler, başlık ölçeği, klavye odağı, marka ve sol navigasyon Çığ kabuğundan uyarlandı. Bilimsel denetçi, alan kartları ve mobil seçici aynı düzeni kullanır. Geniş ekranlarda veri görünümleri sekme düğmeleriyle açılır. Ana haritanın mevcut altı bağlantısı korunarak yedinci bağlantı eklendi. MapLibre çizgi renkleri ve çizgi seçimi yalnız ilgili katmanlarda etkinleştirildi. Kaynak metinleri, bilimsel kodlar ve bazı teknik alan adları özgün dilde kalır.

## Kabul edilen tasarım referansları

Earthquake PR #7, Flood PR #13, Landslide PR #25, Meteorology PR #30, Drought PR #44, Avalanche PR #54 ve Tsunami PR #65 bağlayıcı ortak tasarım referanslarıdır.

Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. Proje sahibi PR #64 tabanındaki [PR #65](https://github.com/ErdemYy/AFET360/pull/65) için 12 ekranın tamamını görsel olarak onayladı. Kabul edilen sürüm `67b4189d2370b94f895cd1f82040973b8478316b`, [Full CI 52303405743](https://github.com/ErdemYy/AFET360/actions/runs/52303405743) 19/19 PASS.
