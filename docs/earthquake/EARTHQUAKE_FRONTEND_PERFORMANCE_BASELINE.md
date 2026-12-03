# EQ-8F frontend performans karşılaştırması

Edge, 1440×900, loopback üretim frontend’i, aynı PostGIS replay ve varsayılan vektör altlık tercihi. Sekiz yüzeyde üç yeni tarayıcı bağlamı ve her bağlamda aynı yüzeye bir sonraki yükleme kullanılır. Cold/warm ayrımı tarayıcı bağlamına aittir. Sonuçlar yereldir.

FCP/LCP ve layout shift Paint/PerformanceObserver üzerinden, uzun görevler tarayıcı gözlemcisinden, heap CDP üzerinden ölçülür. Script aktarımı aynı origin JS kaynaklarını, API sayısı örnekleme anına kadarki yerel API isteklerini kapsar. İçerik ankrajı Atlas’ta yüklenen olay etiketi, Sismisite/Kümelendirme’de kalıcı sonuç eksikken sayfa başlığı, Artçı’da Omori grafiği, Yer Hareketi’nde veri seti, Kaynak Merkezi’nde sicil, Genel Bakış’ta kanonik sayı ve Yetenekler’de yöntem listesidir.

Önceki yerel referanslar Omori 532 ms, Yer Hareketi 284 ms ve Kaynak Merkezi 326 ms olarak kaydedilmişti. EQ-8F eş koşul karşılaştırması kendi önce/sonra örneklerini kullanır. Sayısal tehlike grafiği ve kalıcı EQ-8C haritaları veri önkoşulu nedeniyle ölçüm dışında kalır.

Ham örnekler `.local/eq8f-review/before/performance.json` ve `.local/eq8f-review/after/performance.json` dosyalarındadır.

## Ölçülen medyanlar

Süreler ms, heap MiB, JS aktarımı bayt. Hücrelerde önce → sonra. LCP tarayıcıdan örnekleme anına kadar elde edilen adaydır. Tire ilgili metriğin yüzeyde bulunmadığını gösterir.

| Yüzey | Bağlam | FCP | LCP | İçerik | Harita | Grafik | Geçiş | Seçici | İnceleyici | Uzun görev | Heap | JS | API | CLS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overview | cold | 96 → 92 | 96 → 92 | 357 → 340 | — → — | — → — | 84 → 76 | — → — | — → — | 0 → 0 | 6.85 → 6.42 | 370644 → 281820 | 1 → 1 | 0.013 → 0.018 |
| overview | warm | 68 → 76 | 68 → 76 | 283 → 284 | — → — | — → — | 56 → 62 | — → — | — → — | 0 → 0 | 11.02 → 10.74 | 0 → 0 | 1 → 1 | 0.013 → 0.018 |
| atlas | cold | 120 → 104 | 120 → 104 | 207 → 201 | 1515 → 1539 | — → — | — → — | — → — | — → — | 1 → 1 | 19.39 → 21.15 | 660641 → 571817 | 5 → 5 | 0.010 → 0.010 |
| atlas | warm | 84 → 72 | 84 → 72 | 174 → 166 | 1110 → 1100 | — → — | — → — | — → — | — → — | 0 → 0 | 26.58 → 23.54 | 0 → 0 | 5 → 5 | 0.010 → 0.010 |
| seismicity | cold | 108 → 96 | 108 → 96 | 176 → 180 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 5.53 → 5.69 | 206238 → 208005 | 1 → 1 | 0.000 → 0.000 |
| seismicity | warm | 66 → 64 | 66 → 64 | 100 → 83 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 10.07 → 9.76 | 0 → 0 | 1 → 1 | 0.000 → 0.000 |
| clustering | cold | 96 → 100 | 96 → 100 | 184 → 182 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 6.04 → 6.19 | 208021 → 209467 | 1 → 1 | 0.000 → 0.000 |
| clustering | warm | 64 → 56 | 64 → 56 | 95 → 81 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 9.42 → 9.13 | 0 → 0 | 1 → 1 | 0.000 → 0.000 |
| aftershocks | cold | 124 → 120 | 124 → 120 | 365 → 390 | — → — | 365 → 390 | — → — | — → — | — → — | 0 → 0 | 8.94 → 8.1 | 377846 → 283847 | 11 → 11 | 0.420 → 0.411 |
| aftershocks | warm | 104 → 68 | 104 → 68 | 242 → 207 | — → — | 242 → 207 | — → — | — → — | — → — | 0 → 0 | 18.5 → 15.57 | 0 → 0 | 11 → 11 | 0.420 → 0.411 |
| ground-motion | cold | 100 → 100 | 100 → 100 | 275 → 258 | — → — | — → — | — → — | 21 → 21 | — → — | 0 → 0 | 8.53 → 8.15 | 208326 → 268522 | 7 → 7 | 0.211 → 0.224 |
| ground-motion | warm | 60 → 64 | 60 → 64 | 165 → 159 | — → — | — → — | — → — | 21 → 21 | — → — | 0 → 0 | 11.15 → 12.82 | 0 → 0 | 7 → 7 | 0.213 → 0.224 |
| capabilities | cold | 100 → 96 | 100 → 96 | 381 → 391 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 7.41 → 6.97 | 370644 → 281820 | 1 → 1 | 0.294 → 0.304 |
| capabilities | warm | 100 → 96 | 100 → 96 | 437 → 446 | — → — | — → — | — → — | — → — | — → — | 0 → 0 | 8.09 → 7.71 | 370644 → 281820 | 0 → 0 | 0.294 → 0.304 |
| sources | cold | 112 → 104 | 112 → 104 | 306 → 313 | — → — | — → — | — → — | — → — | 42 → 35 | 0 → 0 | 7.44 → 7.36 | 210042 → 270410 | 11 → 11 | 0.076 → 0.076 |
| sources | warm | 76 → 56 | 76 → 56 | 186 → 171 | — → — | — → — | — → — | — → — | 35 → 35 | 0 → 0 | 14.36 → 13.13 | 0 → 0 | 11 → 11 | 0.076 → 0.076 |
