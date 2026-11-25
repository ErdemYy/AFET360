# Phase 3B yerel teslim ve görsel inceleme

**REVIEW_REQUIRED** · 25 Kasım 2026 · [Yerel çalışma alanını aç](http://127.0.0.1:3000/)

Phase 3A CLOSED. Phase 3C ve Phase 4 NOT_STARTED. Ana dal başlangıç referansı `aa89da497a88a20247d72dd03c6274320fe35a2c`, inceleme dalı `codex/phase-3b-professional-map`. Görsel kullanıcı kabulü bekleniyor.

## Uygulama

- Altı çalışma görünümü. Ana Harita, Orman Yangını, Meteoroloji, Deprem, Veri Kalitesi ve Veri Kaynakları. Eski sistem sağlık ekranı `/system` altında çalışır.
- MapLibre GL JS v6.19.0 ve tarayıcıdaki yerel worker. OpenFreeMap Fiord ve Positron vektör stilleri, kendi tema renkleri ve görünür atıf. Tile kesintisinde nötr harita gerçek AOI ve grid ile açılır. Uydu altlığı için NASA GIBS günlük görüntü adayları incelendi. Tarihe bağlı, bulut ve swath içeren bu ürünler sürekli ayrıntılı altlık için seçilmedi. [Altlık ve lisanslar](../MAP_BASEMAP_LICENSES.md) · [NASA GIBS ürün örneği](https://gis.earthdata.nasa.gov/portal/home/item.html?id=780c03ffe3dc42e8bb03ca3b07bb283e)
- Koyu ve açık PNG referanslarının panel düzeni kullanıldı. Özgün SVG radar markası, Lucide ikonları, aydınlık ve koyu renk hiyerarşisi, responsive paneller ve TR/EN seçimleri eklendi. Görsel karşılaştırma ve düzeltmeler ayrı dosyada. [Referans analizi](../PHASE_3B_REFERENCE_ANALYSIS.md) · [Görsel QA ve 22 görüntü](PHASE_3B_VISUAL_QA.md)
- Grid çözünürlüğü, opaklık, aktif lejand, kamera kontrolleri, grid ve nokta seçimi, UTC tarih filtresi, kaynak ve ürün filtreleri, koordinat lookup ve kayıt kimliği arama yerel API'ye bağlı. Grid 229/813, tarihsel VIIRS 138, canlı ürün 0 ve üç önceki EMPTY_VALID makbuzu, tahmin örnekleri 3, arşiv edinimi 2 ve USGS 1 olay/1 revizyon olarak doğrulandı. GeoJSON sayfalama, 413 bölme, istek iptali ve eski yanıt koruması uygulanır. [Katman sözleşmeleri](../MAP_LAYER_CONTRACTS.md)
- Meteoroloji grafiklerinde saklanan tahmin değerleri ve gerçek birimler kullanılır. Tarihsel tahmin ve ERA5, manifest ve konumla incelenebilir. Tarihsel saatlik değerler, mevcut arşiv API'sinin salt metadata erişim sınırı nedeniyle grafikte yer almıyor. FIRMS güven ve FRP ayrı bilimsel ölçüler. USGS episantrına sarsıntı alanı eklenmedi. AFAD için erişim ve kalıcı saklama izni ayrı kalır.
- Kapsama UNKNOWN, as-of uygunluğu false, otomatik toplama kapalı. Yeni risk, tahmin, alarm veya negatif model etiketi yok. Yazılım testleri ve görsel QA bilimsel geçerleme yerine geçmez. Bu fazda bağımsız bilimsel tahmin doğrulaması yürütülmedi.

## Doğrulama

Yerel Full **19 PASS**, 0 FAIL, 0 BLOCKED, 0 NOT_RUN. Pytest 182 benzersiz test, Vitest 9 ve izole production Playwright 2. Ruff, mypy, derleme, TypeScript, ESLint, generated sözleşme ve migration drift, gerçek izole worker/scheduler, iki recovery örneği, Gitleaks, uv/pnpm audit ve actionlint geçti. Son UI düzenlemelerinin ardından lint, TypeScript, Vitest, production build ve izole Playwright yeniden geçti. [Kalite sonuç özeti](../qa/phase-3b/quality-summary.json)

İlk tamamlanan GitHub review koşusunda 18 kontrol geçti, temiz TypeScript adımı başarısız oldu. Next.js üretimi öncesinde araştırma rotasının `RouteContext` global tipi bulunmuyordu. Rota parametresi doğrudan tiplendi ve oluşturulmuş Next.js tipleri hariç ayrı TypeScript kontrolü geçti. [İlk review koşusu](https://github.com/ErdemYy/AFET360/actions/runs/45620491054)

Gerçek veri Chromium akışında AOI, 10/5 km grid, seçim, FIRMS, grafik, USGS, veri kalitesi, kaynaklar, tema, TR/EN, 6 ekran genişliği ve nötr altlık incelendi. Normal akışın konsol hata sayısı sıfır. Enjekte edilen tile ve 503 kesintileri kontrollü hata kanıtı verdi. Detay ekranı ve alt paneller klavye üzerinden kullanıldı. Tam WCAG denetimi, gerçek mobil donanım testi ve üretim yük testi kapsam dışında kaldı. [80 maddelik teknik değerlendirme](PHASE_3B_ACCEPTANCE_MATRIX.md)

Son gerçek veri ölçümünde AOI 702 ms, 10 km grid 1.440 ms, WebGL ve vektör altlığı 3.879 ms içinde hazırdı. 5 km geçişi 894 ms, grid seçimi 90 ms, görünürlük/lejand değişimi 66 ms, ilk tema geçişi 1.468 ms. 98 araştırma API ve 386 altlık isteği tüm mod, tema ve cihaz akışını kapsar. Tamamlayıcı örnekte Chromium V8 heap kullanımı 37,8 MiB. Sonuçlar tek yerel çalışmaya aittir. [Chromium ölçümleri](../qa/phase-3b/browser-summary.json)

Başlangıç Phase 3A manifesti, PostgreSQL kimliği ve Phase 2 kaynak satırlarının parmak izleri karşılaştırıldı. Phase 3A'nın çevrimdışı salt okunur üretimi eski manifestle eşleşti. Migration `0009_geospatial_foundation` ve API, web, PostgreSQL, worker ile scheduler yerel inceleme için açık. Önceki QA kanıtları ayrı klasörlerinde. Graphify kod, Markdown ve Phase 3A DDL ilişkileri yerel kapsamda doğrulandı. [Frontend mimarisi](../FRONTEND_ARCHITECTURE.md)

## Kullanıcı incelemesi

1. Ana Harita'da koyu ve açık temayı karşılaştırın. Panelleri ve lejandı 1920 px ile mobilde kontrol edin.
2. 10 km ile 5 km arasında geçip bir hücre seçin. Hücre alanı, kimliği, mevcudiyet ve UNKNOWN kapsam satırlarını kontrol edin.
3. Orman Yangını'nda tarihsel ve canlı ürün durumuna bakın. Meteoroloji'de örnek konumu ve saatlik grafiği, Deprem'de olay ve revizyonu açın.
4. Veri Kalitesi ve Veri Kaynakları'nda AFAD lisans durumunu, araştırma hazırlığını ve manifestleri inceleyin.
5. Tarih, katman opaklığı, koordinat araması, dil ve mobil çekmeceleri deneyin. Görsel kabulünüzü veya düzeltme istediğiniz öğeleri belirtin.
