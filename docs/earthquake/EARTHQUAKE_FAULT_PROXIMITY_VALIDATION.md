# AFET360 Deprem Modülü — Fay Yakınlığı Bilimsel Doğrulama Raporu (EQ-3)

**Algoritma:** `eq3.fault_proximity.geodesic.v1` · **Fay Veri Seti:** `gem-gaf-db-harmonized-v1` (`215` tamponlu Ege segmenti)  
**Katalog Girdisi:** `eq2-aegean-v1` (`11.026` canonical deprem, salt-okunur)

---

## 1. Analitik Sentetik Doğrulama (Gerçek Pilottan Ayrı)

`tests/api/test_earthquake_eq3.py` içinde gerçek veriden ayrı olarak yürütülen analitik doğrulama testleri:
- **Nokta-Doğru (Point-to-Line) Doğruluğu:** Ekvator boyunca `(0.0, 0.0) -> (2.0, 0.0)` fay çizgisi ile orta nokta üzerindeki `(1.0, 0.1)` sorgu noktası arasında WGS84 elipsoidal mesafe `pyproj.Geod.inv(1.0, 0.1, 1.0, 0.0)` analitik değerini **`< 1 metre`** hata ile eşler (~11,06 km); köşe-tabanlı yaklaşımın üreteceği ~111,8 km hatası oluşmaz.
- **Sınır Etkisi (`BOUNDARY_LIMITED`):** Kapsama sınırına `~5,5 km` mesafede ancak en yakın haritalanmış faya `~250 km` uzaklıktaki noktada `coverage_status = "BOUNDARY_LIMITED"` bayrağı doğrulanmıştır.
- **Kapsama Dışı / Boş Veri Seti (`INSUFFICIENT_FAULT_COVERAGE`):** Kapsama dışı noktalarda mesafe uydurulmadan `distance_m = None`, `distance_km = None` döndürülür.

---

## 2. Gerçek Tarihsel Büyük Depremler Üzerinde Pilota Ait Yakınlık Sonuçları

| Referans Olay | Koordinat (WGS84) | Derinlik | En Yakın GEM Segmenti | Kinematik | 2B Yüzey Jeodezik Uzaklık | Kapsama Durumu | Nedensel İlişki |
| --- | --- | ---: | --- | --- | ---: | --- | --- |
| **2017 Bodrum–Kos ($M_w$ 6.6)** | `36.9293°N, 27.4139°E` | 7,0 km | `ME_TRCS913` | `Normal` | **0,7331 km** (`733,13 m`) | `OK` | `NOT_ESTABLISHED` |
| **2020 Sisam–İzmir ($M_w$ 7.0)** | `37.8973°N, 26.7838°E` | 21,0 km | `ME_GRCS912` | `Normal` | **7,8344 km** (`7.834,38 m`) | `OK` | `NOT_ESTABLISHED` |
| **2019 Denizli–Bozkurt ($M_w$ 6.0)** | `37.8550°N, 29.5850°E` | 10,0 km | `ME_TRCS303` | `Normal` | **2,6039 km** (`2.603,87 m`) | `OK` | `NOT_ESTABLISHED` |
| **2017 Midilli / Lesbos ($M_w$ 6.3)** | `38.9300°N, 26.3650°E` | 12,0 km | `ME_GRCS855` | `Normal` | **1,4174 km** (`1.417,44 m`) | `OK` | `NOT_ESTABLISHED` |
| **GB Sınır Testi (`35.05°N, 25.05°E`)** | `35.0500°N, 25.0500°E` | 10,0 km | `EUR_GRCS740` *(dış tamponda)* | `Normal` | **9,6506 km** (`9.650,56 m`) | `OK` | `NOT_ESTABLISHED` |

> **Önemli Bilimsel Not (2020 Sisam–İzmir Örneği):** 2020 Sisam ana şokunun yüzey episantrı kuzeye eğimli normal fay izinin ~7,83 km kuzeyindedir. Bu durum, **2B yatay yüzey uzaklığının (`is_3d_fault_plane_distance = false`) 3B fay düzlemi mesafesi olmadığını** açıkça kanıtlar.

---

## 3. Tam `eq2-aegean-v1` Katalog Toplu Yakınlık Özeti (`N = 11.026` Canonical Olay)

- **Hesaplama Süresi / Tepe RAM:** `32,16 s` / `173,84 MiB`.
- **Kapsama Dağılımı:** `OK` = **10.793** (`%97,89`), `BOUNDARY_LIMITED` = **233** (`%2,11`), `INSUFFICIENT_FAULT_COVERAGE` = **0**.
- **2B Yüzey Jeodezik Uzaklık Dağılımı (km):** `min = 0,0028`, `p10 = 1,73`, `p25 = 4,31`, **`medyan = 8,80`**, `ortalama = 17,51`, `p75 = 19,34`, `p90 = 50,00`, `maks = 133,87`.
- **EQ-H3 Bilimsel Durumu:** **`NOT_YET_PROVEN`**. Bu toplu betimsel istatistik, homojen Poisson boş hipotezine (null hypothesis) karşı mekânsal istatistiksel test içermez ve EQ-H3'ün kanıtı olarak sunulamaz.
