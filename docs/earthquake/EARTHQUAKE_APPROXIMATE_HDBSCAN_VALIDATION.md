# AFET360 — Yaklaşık HDBSCAN Doğrulama ve Benchmark Raporu (EQ-BE2)

- **Yöntem Ayrımı:** `N <= 2500` → `EXACT_PRIM_MST` (korunan Ege `N=2000` çalışması: `e432b6f4-918d-5b33-9843-2ee295894eb8`); `N > 2500` → `APPROXIMATE_SPARSE_KNN_MST` (yoğun $N \times N$ matris oluşturulmaz; jeodezik uzamsal ızgara + seyrek $k$-NN karşılıklı erişilebilirlik grafı + Kruskal MST).

## 1. Exact vs. Approximate Benchmark (`eq2-aegean-v1`, $N = 2.000$)

| Metrik | Exact Prim MST | Approximate Sparse KNN-MST | Karşılaştırma |
| --- | ---: | ---: | --- |
| Küme Sayısı | `41` | `40` | `-1` |
| Gürültü Oranı | `0.3180` | `0.3155` | `-0.0025` |
| Çalışma Süresi | `0.922 s` | `1.219 s` | — |
| Tepe RAM | `3.45 MiB` | `5.83 MiB` | Sınırlı bellek |
| **ARI / AMI** | — | — | **`ARI = 0.9850` · `AMI = 0.9897`** |

## 2. Büyük Gerçek Kohort Kalıcı Çalıştırması (`eq2-aegean-v1`, $N = 11.026$)

- **Run ID:** `c497bae9-35c9-5fdc-87cf-722cb9061b7a` (`APPROXIMATE_SPARSE_KNN_MST`)
- **Sonuç:** `11.026` olay, **`117` küme**, **`3.112` gürültü (`%28.22`)**, çalışma süresi **`7.312 s`**, tepe RAM **`34.01 MiB`**.
- **Sınır:** Yaklaşık yöntem kesin HDBSCAN ile birebir özdeşlik garanti etmez ve ayrı etiketle (`APPROXIMATE_SPARSE_KNN_MST`) kalıcılaştırılmıştır; önceki `N = 2000` kesin çalışma korunmuştur.
