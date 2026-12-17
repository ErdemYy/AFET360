# MET-FE-01 görsel QA

Yerel Chromium’da 12 rota × 5 genişlikte 60 ekran görüntüsü incelendi. 320 ve 768 px İngilizce/açık, 390, 1024 ve 1440 px Türkçe/koyu kullanır. Playwright ekran genişliğini ve yatay taşmayı ölçer. Görseller Git dışında `.local/met-fe-01/screenshots` altında saklanır.

Ekranlar gerçek FastAPI metadata yanıtı ve PostGIS bağlantı kesintisiyle çekildi. Atlas ekranları nötr altlık ve 503 durumu sabitlenince tekrar çekildi. Beş genişlikte yatay sayfa taşması görülmedi. `verification-chart-qa-fixture.png` kontrollü dolu tahmin–gözlem saçılımını gösterir. İzole Deprem, Flood ve Heyelan referans smoke görüntüleri aynı dizindedir.

Küçük ekran menüsü klavyeyle açılır, Escape ile kapanır ve odak menü düğmesine döner. Grafiklerin tablo karşılığı açılabilir. Tam WCAG AA denetimi, canlı dolu PostGIS ve raster görsel doğrulaması `NOT_RUN`.

## Kullanıcı görsel kabulü

Proje sahibi 17 Aralık 2026 tarihinde 12 ekranı `c3b22db7fc424b18954697021dc8a388fdcbd482` commit’inde kabul etti. Görsel durum `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. [Taslak PR #30](https://github.com/ErdemYy/AFET360/pull/30) · [Full CI 49997265104](https://github.com/ErdemYy/AFET360/actions/runs/49997265104) (SUCCESS, 19/19).
