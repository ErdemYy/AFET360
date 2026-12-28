# TS-FE-01 · Görsel kalite kontrolü

28 Aralık 2026 · Chromium · Yerel galeri `.local/gallery/index.html`. 12 ekranın varsayılan görünümlerinde 60 tam sayfa PNG üretildi. Geçici görseller Git ve Graphify dışında tutuldu.

| Genişlik | Tercihler | Ekran | Belge taşması |
|---|---|---:|---:|
| 320 | TR koyu | 12 | 0 |
| 390 | TR koyu | 12 | 0 |
| 768 | EN açık | 12 | 0 |
| 1024 | EN açık | 12 | 0 |
| 1440 | TR koyu | 12 | 0 |

PNG genişlikleri, belge genişliği, dil ve tema otomatik denetlendi. Ana metin, ikincil metin, kehribar ve seçim renkleri için beş token çiftinde kontrast en az 4,5:1. Tab odağı, mobil menü Escape sonrası odak dönüşü, yakınlaştırma, uzaklaştırma ve Türkiye görünümü sınandı. Geniş tablolar kendi içinde kaydırılır. Haritalı ekranlarda ilk yüklemede OpenFreeMap hazır duruma ulaştı. Grafiklerde sayısal etiketler, kayıt listesi veya ayrıntı alanları mevcut.

Masaüstü genel görünümü ve seçilmiş mobil/açık tema görüntüleri gözle incelendi. Tüm tarayıcılar, fiziksel cihaz, ekran okuyucu, her sekmenin her tema ve dilde tüm permütasyonları ve tam WCAG denetimi çalıştırılmadı. Ölçüm serisi boş olduğundan negatif değer ve eksik ölçüm davranışı birim testiyle sınandı.

Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. Proje sahibi PR #64 tabanındaki [PR #65](https://github.com/ErdemYy/AFET360/pull/65) için 12 ekranın tamamını görsel olarak onayladı. Kabul edilen sürüm `67b4189d2370b94f895cd1f82040973b8478316b`, [Full CI 52303405743](https://github.com/ErdemYy/AFET360/actions/runs/52303405743) 19/19 PASS.