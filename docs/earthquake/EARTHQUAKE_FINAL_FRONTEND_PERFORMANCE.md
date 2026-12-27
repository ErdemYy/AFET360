# EQ-FI · Yerel tarayıcı ve API performansı

Edge üretim derlemesi, loopback frontend ve kalıcı EQ-BE4 PostGIS. Sekiz araştırma yüzeyi, altı viewport ve 1440/390 genişliklerinde iki tema ile ölçüldü. Önce ve sonra 64’er sayfa gözlemi bulunuyor. Aşağıdaki medyanlar viewport ve temaları birlikte özetler. Her oturumun ilk yükü Genel Bakış’tır. Bilimsel Yetenekler aynı Genel Bakış belgesindeki fragment’tir. FCP ilk boyamayı ölçer, veri anlamlı içerik süresini ayrıca ölçmek gerekir. Heap, sayfa örneklemesi sırasındaki Chromium değeridir ve sekmedeki önceki gezintilerden etkilenebilir.

| Yüzey | FCP önce → sonra (ms) | Yerel deprem API istekleri önce → sonra | Heap önce → sonra (MiB) |
| --- | ---: | ---: | ---: |
| Genel Bakış | 948 → 914 | 1 → 4 | 7,32 → 10,30 |
| Atlas | 98 → 78 | 4 → 5 | 26,21 → 28,51 |
| Sismisite | 84 → 80 | 9 → 10 | 40,63 → 42,94 |
| Kümelendirme | 80 → 72 | 9 → 10 | 43,54 → 35,04 |
| Artçı | 82 → 80 | 10,5 → 13,0 | 50,84 → 36,72 |
| Tehlike | 76 → 78 | 7,0 → 14,5 | 54,90 → 66,50 |
| Bilimsel Yetenekler | 62 → 64 | 1 → 4 | 39,50 → 44,70 |
| Kaynak | 76 → 72 | 11 → 13 | 48,30 → 38,56 |

Ek istekler, canlı envanter ve bilimsel ürünlerin kapsamını yansıtır. Tarayıcıdaki istek ve uzun görev kayıtları `.local/eq-fi-review/{before,after}/browser.json` içinde tutulur. Browser medyanları ile [EQ-8F](EARTHQUAKE_FRONTEND_PERFORMANCE_BASELINE.md) ve [EQ-BE4 servis ölçümleri](../reports/EQ_BE4_REPORT.md) farklı koşullara ve süre tanımlarına aittir.

## Üç tekrarlı canlı etkileşim

Edge 1440×900, tek tarayıcı, ardışık üç tekrar. Her ölçüm etkileşim başlangıcından ilgili ağ yanıtına veya görünür sonuç çapasına kadar sürer. Bazı çalışma ve kohort ölçümleri ilk sayfa dolaşımını içerir. Ortak bandın bekleme süresi, gözlenen seri açıldıktan sonraki ek süredir.

| Etkileşim | Medyan (ms) | Yerel istek medyanı |
| --- | ---: | ---: |
| Atlas ilk sayfa | 1955 | 6 |
| Atlas harita hazır durumu (ilk sayfadan sonra) | 4952 | 0 |
| Atlas filtre değişimi | 358 | 2 |
| Atlas granülarite değişimi | 384 | 1 |
| Atlas yoğunluk | 425 | 1 |
| Atlas MVT katmanı | 76 | 4 |
| Atlas zoom sonrası karo | 79 | 4 |
| Atlas olay inceleyicisi | 239 | 1 |
| Sismisite zamansal Mc içeriği | 428 | 12 |
| Kümelendirme çalışma seçimi | 391 | 18 |
| Kümelendirme üye görünümü | 145 | 1 |
| Artçı kohort ve gözlenen seri | 524 | 15 |
| Ortak NHPP bandı bekleme | 27 | 0 |
| Tehlike eğrisi seçimi | 436 | 13 |
| Raster değişimi | 203 | 5 |
| Raster nokta incelemesi | 155 | 1 |
| Kaynak kökeni anlamlı içerik | 366 | 13 |

## Aynı origin BFF ölçümü

Her sorgu kalıcı PostGIS’e karşı üç kez çalıştırıldı. Aşağıdaki süreler loopback HTTP gidiş-dönüşü ve yanıt gövdesini içerir.

- Atlas tam sayı ve ilk sayfa 22 ms, bbox/sağlayıcı/derinlik ilk sayfa 56 ms, UTC histogram 69 ms, yoğunluk 55 ms, MVT 55 ms.
- Doğrulanmış kaynak kökeni 17 ms. Sekiz COG için 256×256 gerçek PNG örneği incelendi. Sekiz örneğin her birinde saydam NoData ve renkli geçerli hücre bulundu.

Örnekler ve tarayıcı kontrol ayrıntıları `.local/eq-fi-review/after/features.json` ve `api-metrics.json` içindedir.
