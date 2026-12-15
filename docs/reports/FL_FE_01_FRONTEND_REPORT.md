# FL-FE-01 · Sel ve taşkın araştırma arayüzü

15 Aralık 2026 · Görsel kabul **USER_VISUAL_ACCEPTED** · Teknik ve bilimsel durum **REVIEW_REQUIRED_WITH_LIMITATIONS**

15 Aralık 2026’da kullanıcı [PR #13](https://github.com/ErdemYy/AFET360/pull/13) üzerindeki altı ekranın görsel kabulünü açıkça onayladı. Görsel referans commit’i 8cdc22f486ab1c16030df7d30ae4a1216e8f4902. PR durumu OPEN / DRAFT.

Canlı Flood PostGIS tarayıcı doğrulaması, kalıcı DB yeniden başlatma testi (FL1-R17), Q09 batch/veritabanı ayrımı, Q10 çatışma durumu, DFO lisans incelemesi, GFD erişim koşulu ve bilimsel model engelleri (MODEL_NOT_TRAINED, CLUSTERING_NOT_RUN) açık.

## Başlangıç

| PR | Uzak ve yerel HEAD | Doğrulama |
| --- | --- | --- |
| [#7 Earthquake](https://github.com/ErdemYy/AFET360/pull/7) | `0b73b711016fd99483de24836abb0ea8c3161784` | Açık taslak. EQ-9 yerel araştırma modülü dondurulmuş. |
| [#10 FL-0/1](https://github.com/ErdemYy/AFET360/pull/10) | `7cfd30b906778ad4aada165da973ee77ad94f004` | Açık taslak. |
| [#11 FL-2C](https://github.com/ErdemYy/AFET360/pull/11) | `439ecd0bc73b611b39b962ea1a0b576010254a76` | Açık taslak. [CI 49542563460](https://github.com/ErdemYy/AFET360/actions/runs/49542563460) SUCCESS. |
| [#12 FL-3R](https://github.com/ErdemYy/AFET360/pull/12) | `50812c04f293e6b862079ba69ef474ba50867d33` | Açık taslak. [CI 49544501103](https://github.com/ErdemYy/AFET360/actions/runs/49544501103) SUCCESS. |

PR #10 → #11 → #12 atalık zinciri doğrulandı. Earthquake ile FL-3R ortak tabanı `01c7b99b243de47cac9e4471cf4b19e30781a492`. Başlangıçta ana çalışılan ağaç, Earthquake ve FL-3R worktree’leri temizdi. Frontend değişiklikleri PR #12 tabanlı `codex/flood-fl-fe-01-research-workspace` dalının izole worktree’sindedir. Backend dosyası değişikliği **0**.

## Arayüz ve sözleşmeler

| Rota | Araştırma akışı |
| --- | --- |
| `/flood` | Saklanan olay satırları, üretime uygun kaynak kayıtları ve kanonik değerlendirme ayrı. Ulusal coğrafi kapsam, yetenekler ve model durumu kaynak API’den okunur. |
| `/flood/atlas` | Türkiye varsayılan görünümü. İl referansı, alternatif HydroBASINS L6/L8 ve HydroRIVERS katmanları MVT. Tarihsel olay GeoJSON’u görünümle sınırlı. Kaynak atfı, opaklık, legend, harita ve klavye kayıt seçimi. |
| `/flood/history` | API filtreleri, sayfalama, seçili geometri, olay ve aktivasyon zamanları, hassasiyet, geometri rolü, kanıt ve etkiler. |
| `/flood/hydrology` | SYGM sicili, il referansları, alternatif havza geometrisi kayıtları, akarsu, Strahler, crosswalk, pilot alan ve arazi metadata’sı. |
| `/flood/analysis` | Yıllık ve aylık seriler, kapsam ve kesilme muhasebesi, hassasiyet ve dışlama sayımları, nokta kohortları, model kapıları ve durum. |
| `/flood/sources` | Erişim filtresi, lisans ve kaynak kökeni, veritabanı kalite kuralları ve dedup karar özetleri. |

Doğrudan yeniden kullanılanlar `MapView`, `BrandMark`, `Fields`, UTC ve sayı biçimleyicileri, tarayıcı tercih modeli, OpenFreeMap altlık ve MapLibre yaşam döngüsü. `MapView` için PR #7’deki hazır harita callback’i isteğe bağlı olarak eklendi. Ana platformun mevcut modları, Muğla grid, terrain, meteoroloji, yangın ve deprem gözlem akışları yerindedir. Ana gezinmeye Flood bağlantısı eklendi.

Flood’a eklenenler `apps/web/app/flood/` altında ortak başlık ve rail uyarlaması, sayfalar, Atlas MVT/GeoJSON katmanı, filtre ve inspector panelleri ile yükleme, hata, önceki yanıt, boş ve kısmi kapsam durumları. PR #7’nin CSS kuralları kullanılan seçicilerle sınırlandırıldı. Bilimsel SVG grafik bileşeni aynı kaynak sürümünden aktarıldı. Ortak mağaza tercihleriyle TR/EN ve açık, koyu, sistem temaları çalışır. Mobilde gezinme açılır menüsü, Atlas filtre ve denetçi diyalogları bulunur.

`create_app().openapi()` FL-3R kaynağından DB bağlantısı açılmadan üretildi. 32 GET yolu ve sorgu parametreleri denetlendi. `apps/web/app/api/flood/[...path]/route.ts` ve `apps/web/lib/flood-proxy.ts` kesin path ve path başına query anahtarlarına izin verir, hedefi sunucuda çözer, yönlendirmeyi reddeder ve durum kodu ile GeoJSON/MVT içerik türünü korur. `apps/web/lib/flood.ts` temel yanıt ve geometri sözleşmelerini doğrular. Haritada MVT z4–14 sunucu sınırı, katman bazlı minimum zoom ve backend Strahler politikası korunur. Tarihsel GeoJSON en fazla 100 kayıt ister ve kısmi yükü açıkça etiketler.

## Bilimsel sınırlar ve açık kontroller

- Tarihsel zaman eksikse bilinmiyor gösterilir. Aktivasyon ayrı alandır. Boş etki değeri sıfıra çevrilmez. Üretim kaynak ve olay satırı sayıları ayrıdır. Kanonik sayı yalnız API doğruladığında sayısal görünür.
- İl referans geometrisi ve HydroBASINS alternatif araştırma verisidir. SYGM resmî kayıtları metadata düzeyindedir. Bölgesel/aktivasyon geometrileri kesikli bağlam çizgisi, yaklaşık noktalar içi boş sembol kullanır. Pilot alanlar metadata olarak gösterilir.
- HAND/TWI arazi ürünleri raster metadata olarak incelenir. Model eğitimi, tahmin, operasyonel uyarı ve fiziksel hotspot gösterimi yayımlanmaz. Kapsam, kesilme ve model engelleri bilimsel laboratuvarda görünür.
- DFO lisans kapısı ve GFD yetki koşulu kaynak merkezinde ayrı görünür. Q09 batch ile DB karşılaştırması ve Q10 çatışma sınıfları canlı kalite zarfında ayrı alan hâlinde sunulmuyor. Arayüz bu alanları varsaymaz. Mekânsal ve zaman hassasiyeti katalogda incelenir, FL-3R etkin katalog sorgusu bu alanları filtre parametresi olarak sunmaz.
- Canlı Flood PostGIS kalıcılığı, yeniden başlatma ve sahadaki bilimsel doğrulama **NOT_RUN**. Docker servisi kapalıydı. Playwright kanıtlarının veri kaynağı fixture’dır.

## Kalite ve kabul

| Kontrol | Sonuç |
| --- | --- |
| Node 24.22.3 ile ESLint ve TypeScript | PASS |
| Vitest | PASS · 19/19 |
| Next.js production build | PASS · Altı Flood rotası |
| Chromium Playwright Flood | PASS · 7/7 fixture, 24 görünüm kontrolü |
| Ana menü responsive regresyonu | PASS · 768 ve 390 px, TR/EN, 7 bağlantı, taşma yok |
| FL-3R hedefli pytest | PASS · 8; izole PostGIS testi 1 SKIP |
| BFF production HTTP smoke | PASS · 200 Flood sayfası, 503 kapalı API, 405 POST, 422 sınırsız HydroRIVERS GeoJSON, 404 ham DFO yolu |
| BFF izole HTTP fixture | PASS · GeoJSON 200, MVT 200/204 ve binary bütünlüğü, 413 aktarımı ve yönlendirme reddi |
| pnpm audit ve staged Gitleaks | PASS · Bilinen açık ya da sızıntı raporlanmadı |
| Yerel canlı veri, DB kalıcılığı ve geri yükleme | BLOCKED · Docker/PostGIS erişimi yok |
| Bilimsel geçerleme ve fiziksel cihaz | NOT_RUN |


[İlk Full koşusu](https://github.com/ErdemYy/AFET360/actions/runs/49579508834) 18/19 kapı ve 9/10 Playwright sonucu verdi. Önceki ana menü regresyonu altı bağlantı bekliyordu. Test yedi bağlantı ve Flood hedefini doğrulayacak şekilde güncellendi. Mevcut viewport ve taşma beklentileri korunur. [İkinci Full koşusunda](https://github.com/ErdemYy/AFET360/actions/runs/49581173303) bağlantı sayısı geçildi. Linux Chromium’da bir etiket hücre sınırı denetimi başarısız oldu. Geniş yazı tipiyle yerelde aynı taşma yeniden üretildi. Dar ekran ızgarasında uzun kaynak etiketlerine daha geniş hücre ayrıldı ve sözcükler hücre içinde sarılabilir.

[İşlevsel matris](FL_FE_01_ACCEPTANCE_MATRIX.md) · [Görsel QA](FL_FE_01_VISUAL_QA_REPORT.md) · [Ayrı tasarım kabul matrisi](FL_FE_01_EARTHQUAKE_PARITY_MATRIX.md)

Graphify EQ-9 raporu exact-head ve 444/444 dosya hash’i ile doğrulandı. `graphify explain ResearchHeader` ve `graphify path AtlasMap MapView` sonuçları kaynak dosyalarla karşılaştırıldı. FL-3R graf raporu `1ba8784d` tabanında kaldığından son sözleşme otoritesi olarak kullanılmadı. Flood grafı kullanıcı kabulünden sonra FL-3R grafını taban alarak yerel ve artımlı güncellendi. Flood kapsamı ve kaynak SHA-256 doğrulaması yerel graphify-out/scope-manifest.json dosyasında kayıtlıdır. Yerel artım 314 taranan dosyadan 38’ini yeniden çıkardı. Graf 2.511 düğüm ve 6.828 ilişki içerir. Altı rota girişi dahil 18 Flood TypeScript kaynağı temsil edilir. İzinli Markdown belgeleri başlık düzeyinde işlendi. CSS ve SQL AST kapsamı sınırlıdır. CI sonucu PR kontrollerinde izlenir. Ham veri, ekran görüntüsü ve yerel loglar graf girdisi dışındadır.

Görsel onay için kullanılan tarayıcı kanıtları fixture kapsamındadır. Canlı geometri ve PostGIS sayıları backend doğrulamasında kaydedilecektir.
