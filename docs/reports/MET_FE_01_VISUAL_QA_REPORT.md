# MET-FE-01 görsel QA

Yerel Chromium görsel QA hedefi 12 rota × 5 genişliktir. 320 ve 768 px İngilizce/açık, 390, 1024 ve 1440 px Türkçe/koyu kullanır. Playwright ekran genişliğini ve yatay taşmayı ölçer. Görseller Git dışında `.local/met-fe-01/screenshots` altında saklanır.

Ekranlar gerçek FastAPI metadata yanıtı ve PostGIS bağlantı kesintisiyle çekilir. Dolu tahmin–gözlem saçılımı, eksik değer ve filtre senaryosu ayrı Playwright fixture’ıdır.

Küçük ekran menüsü klavyeyle açılır, Escape ile kapanır ve odak menü düğmesine döner. Grafiklerin tablo karşılığı açılabilir. Tam WCAG AA denetimi, canlı dolu PostGIS ve raster görsel doğrulaması `NOT_RUN`. Kullanıcı görsel incelemesi açık.
