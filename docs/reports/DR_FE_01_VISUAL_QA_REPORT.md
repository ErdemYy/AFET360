# DR-FE-01 · Görsel QA

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`.

Playwright Chromium ile http://127.0.0.1:3310/drought üzerinden 12 rota × 320, 390, 768, 1024, 1440 px × TR/EN × açık/koyu tema olmak üzere 240 yerleşim kontrolü yapıldı. Her kombinasyonda beklenen dil ve tema seçildi, belge genişliği ekrana sığdı. Bu kontrol bütün bileşenlerin kırpılmadığını kanıtlamaz.

Yerel `.local/screens/` dizininde 24 ekran görüntüsü var. Her satır için 1440×990 TR koyu ve 390×844 EN açık görünümü saklandı. Git kapsamı dışındadır. Görüntülerde nötr altlık ve gerçek boş izole veritabanı kullanıldı.

| Ekran | Masaüstü | Mobil |
|---|---|---|
| overview | overview-1440.png | overview-390.png |
| atlas | atlas-1440.png | atlas-390.png |
| meteorological | meteorological-1440.png | meteorological-390.png |
| evapotranspiration | evapotranspiration-1440.png | evapotranspiration-390.png |
| soil-moisture | soil-moisture-1440.png | soil-moisture-390.png |
| vegetation | vegetation-1440.png | vegetation-390.png |
| hydrological | hydrological-1440.png | hydrological-390.png |
| compound | compound-1440.png | compound-390.png |
| flash-drought | flash-drought-1440.png | flash-drought-390.png |
| impacts | impacts-1440.png | impacts-390.png |
| forecasts | forecasts-1440.png | forecasts-390.png |
| readiness | readiness-1440.png | readiness-390.png |

Playwright üretim testi mobil menüyü açtı, Escape ile odağın geri dönmesini, Atlas gezinmesini, yakınlaştırma ve Türkiye görünümü denetimlerini, tema/dil değişimini, sayfalamayı, filtreyi, 503 sonrası toparlanmayı ve boş grafiği sınadı. Üç aylık test dizisinde ortadaki null değer çizilmedi. Gerçek uydu/vektör altlık kalitesi, ekran okuyucu, Firefox ve WebKit NOT_RUN.
