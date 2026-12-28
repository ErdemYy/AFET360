# AV-FE-01 · Görsel ve yazılım denetimi

Proje sahibi 27 Aralık 2026 tarihinde PR #54 kapsamındaki 12 çığ araştırma ekranını görsel olarak onayladı (`USER_VISUAL_ACCEPTED`). Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak kaldı.

Görsel kabul HEAD’i `31e9232619c1bc6a1e78675549ba8ff7510dc16f` için [Full CI 52137436163](https://github.com/ErdemYy/AFET360/actions/runs/52137436163) 19/19 PASS ile tamamlandı.

Yerel galeri proje kökünde `.local/av-fe-01/index.html`. 12 rota × 5 genişlik, 60 tam sayfa PNG. Görseller Git ve Graphify dışında. Her ekranın ilk veri görünümü izole gerçek API ile kaydedildi. Tarayıcıda harici altlık istekleri kapatıldı ve ortak nötr altlık kullanıldı.

| Görünüm | Tema ve dil | Sayfa genişliği denetimi |
|---|---|---|
| 320 ve 390 | Koyu, TR | 24/24 |
| 768 ve 1024 | Açık, EN | 24/24 |
| 1440 | Koyu, TR | 12/12 |

Belge düzeyinde yatay taşma yok. Geniş tablolar kendi içinde kaydırılıyor. Tüm genişliklerde ana haritada yedi menü bağlantısı görünür sınırlar içinde kaldı. İl desteği 81 geometri, tarihsel olaylar 7 yaklaşık nokta, PRA ilk sayfa 20 geometri ile denetlendi. Pilot seçimi, ikinci saatlik sayfa, dört açı ve dokuz sözleşme satırı ayrıca kontrol edildi.

TypeScript, ESLint ve Next.js production build geçti. Vitest 4 dosya, 17 test geçti. Hedefli Playwright Chromium 1/1 geçti. İlk denemelerde test rota geçişini beklemeden yeniledi ve tek kullanımlık hata taklidi tükendi. Son test URL ve başlığı bekliyor, kullanıcı yeniden deneyene kadar kesintiyi koruyor. Test ana menü, klavye, TR/EN, tema, 12 rota, 503, boş yanıt ve NULL fixture denetimlerini içeriyor.

Yerel tam entegrasyon, recovery ve security paketi ayrıca çalıştırılmadı. Bunlar PR CI kapsamındadır. Diğer afetlerin bağımsız tarayıcı paketleri, gerçek cihazlar ve ekran okuyucu denetimi yapılmadı. Bilimsel doğrulama eksikleri sürüyor. Graphify kapsamı doğrulanamadığı için güncelleme `NOT_RUN`.

## PR #54 ek kontrolü

398be50 için 52136645126 Full CI çalışmasında 18/19 kontrol geçti. Çığ Playwright testi geçti. Ana harita testinde eski altı bağlantı beklentisi kaldığı için Playwright kapısı başarısız oldu. Test yedi bağlantının tam listesini, TR/EN çığ bağlantısını ve ek 320 px genişliği denetleyecek şekilde güncellendi. Yerel production önizlemede önceki altı menü geçişi ve çığ Playwright testi geçti. Son commit sonucu aynı PR üzerindeki AFET360 quality kaydındadır.

Next.js üzerinden tüm 138 GET gerçek API ile denendi. 137 HTTP 200 ve terrain/coverage için bir HTTP 503 alındı. Web sunucusunda geri dönüş verisi kullanılmadı.
