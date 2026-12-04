# AFET360 Deprem Modülü — Kümelendirme Parametre Protokolü (EQ-5)

**Kural:** Parametreler gerçek katalog çıktılarına bakılarak "en estetik kümeleri" üretmek amacıyla sonradan ayarlanmaz; fiziksel/sismolojik ölçeklere göre önceden sabitlenir ve duyarlılık pertürbasyonlarıyla sınanır.

---

## 1. Önceden Tanımlı Parametre Izgarası ve Bilimsel Gerekçeleri

| Cohort / Ölçek | Algoritma | `spatial_eps_km` | `temporal_eps_hours` | `min_samples` | `min_cluster_size` | Bilimsel Gerekçe |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **Ege Ana Katalog** (`eq2-aegean-v1`, `M >= 3.5`) | `DBSCAN` | `15.0` | — | `10` | — | Bölgesel episantr konum belirsizliği (`5–10 km`) + $M \ge 5.5$ artçı kırık uzunluğu ölçeği (`15–30 km`). |
| **Ege Ana Katalog** (`eq2-aegean-v1`, `M >= 3.5`) | `ST_DBSCAN` | `15.0` | `168.0` (`7 gün`) | `10` | — | Artçı sekanslarının ana sönümlenme penceresi (`Omori` ilk hafta) ile mekânsal ayrım. |
| **Ege Ana Katalog** (`eq2-aegean-v1`, `M >= 3.5`) | `HDBSCAN` | — | — | `10` | `20` | Yoğun artçı fırtınaları ile seyrek tektonik zonların tek `eps` olmadan ayrıştırılması. |
| **Muğla Düşük-$M$** (`eq4-mugla-offshore-lowmag-v2`, `M >= 2.0`) | `DBSCAN` / `ST_DBSCAN` | `8.0` / `10.0` | `72.0` (`3 gün`) | `15` | — | Yüksek olay yoğunluğunda (`48.934` olay) eşzamanlı sekansların yanlış zincirlenmesini (`chaining`) önlemek için sıkı eşikler. |
| **Muğla Tamlık-Filtreli** (`eq4-mugla-offshore-lowmag-v2`, `M >= 3.0`) | `ST_DBSCAN` / `HDBSCAN` | `12.0` | `168.0` (`7 gün`) | `8` | `15` | Mekânsal $M_c \le 3.0$ tamlık sınırı üzerinde bellek-sınırlı homojen karşılaştırma. |

---

## 2. Doğrulama & Kararlılık Kuralları

- **Gürültü oranı, küme sayısı veya silhouette skoru tek başına bilimsel doğruluk ölçütü değildir.**
- **Referans sekansları** (2017 Bodrum–Kos, 2020 Sisam–İzmir, 2017 Midilli, 2019 Denizli–Bozkurt) yalnızca parametre seçimi için değil, yöntem davranışının şeffaf karşılaştırması için kullanılır; farklı algoritmaların aynı küme sayısını vermesi zorunlu tutulmaz.
- **Kararlılık Pertürbasyonları:** `spatial_eps_km +20%`, `temporal_eps_hours +28%` ve `%85` deterministik alt-örneklem (`seed=20261128`) üzerinde ARI ve AMI hesaplanır.
