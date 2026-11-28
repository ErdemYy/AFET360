# AFET360 Deprem Modülü — EQ-5 Sentetik ve Gerçek Referans Doğrulama Raporu

**Kural:** Sentetik doğrulama deneyleri gerçek deprem kataloglarından kesin olarak ayrı tutulur; gerçek katalogda doğrulanmış ground truth olmadığından ARI/AMI yalnızca sentetik deneyler ve kararlılık pertürbasyonları için hesaplanır.

---

## 1. Sentetik Doğrulama Matrisi (`seed = 20261128`)

| Sentetik Senaryo | $N$ | DBSCAN (Küme / Gürültü / ARI) | ST-DBSCAN (Küme / Gürültü / ARI) | HDBSCAN (Küme / Gürültü / ARI) | Doğrulama |
| --- | ---: | --- | --- | --- | --- |
| **Belirgin Ayrık Kümeler** | 120 | `3 / 0,0% / 1,000` | `3 / 0,0% / 1,000` | `3 / 0,0% / 1,000` | **PASS** |
| **Farklı Yoğunluklu Kümeler** | 90 | `2 / 0,0% / 1,000` | `2 / 0,0% / 1,000` | `2 / 0,0% / 1,000` | **PASS** |
| **Uniform Mekânsal Poisson** | 120 | `0 / 100,0% / 1,000` | `0 / 100,0% / 1,000` | `0 / 100,0% / 1,000` | **PASS** |
| **Zamansal Poisson** | 100 | `1 / 0,0% / —` *(yalnız 2B)* | `0 / 100,0% / 1,000` | `0 / 100,0% / 1,000` | **PASS** |
| **Birbirine Yakın Diziler** | 70 | `2 / 0,0% / 1,000` | `2 / 0,0% / 1,000` | `2 / 0,0% / 1,000` | **PASS** |
| **Mekânsal Çakışan, Zamansal Ayrı** | 70 | `1 / 0,0% / 0,000` *(2B birleşir)* | **`2 / 0,0% / 1,000`** | `0 / 100,0% / 0,000` | **PASS** *(ST-DBSCAN zamansal ayrım doğrulandı)* |
| **Gürültü / Aykırı Değer + Eksik Derinlik** | 110 | `2 / 27,3% / 1,000` | `2 / 27,3% / 1,000` | `2 / 0,0% / 0,588` | **PASS** |

---

## 2. Gerçek Tarihsel Referans Sekansları ve Aktivite Rejimleri

| Referans Pencere | Uygun Olay ($N$) | DBSCAN (Küme / En Büyük / Gürültü) | ST-DBSCAN (Küme / En Büyük / Gürültü) | HDBSCAN (Küme / En Büyük / Gürültü) |
| --- | ---: | --- | --- | --- |
| **2017 Bodrum–Kos** (Muğla v2, `2017-07-20..10-20`) | 3.454 | `4 / 3.191 / %5,6` | `3 / 3.094 / %9,5` | `13 / 1.945 / %16,9` |
| **2020 Sisam–İzmir** (Ege v1, `2020-10-30..2021-01-30`) | 241 | `2 / 189 / %14,9` | `2 / 168 / %27,0` | `2 / 195 / %4,6` |
| **2017 Midilli** (Ege v1, `2017-06-12..09-12`) | 256 | `2 / 150 / %21,5` | `2 / 141 / %26,2` | `3 / 126 / %19,9` |
| **2019 Denizli–Bozkurt** (Ege v1, `2019-08-08..11-08`) | 71 | `3 / 13 / %57,8` | `1 / 7 / %90,1` | `4 / 14 / %38,0` |
| **Düşük Aktivite (2014 Muğla)** | 2.246 | `16 / 1.146 / %12,8` | `13 / 209 / %62,1` | `30 / 651 / %24,5` |
| **Orta Aktivite (2016 Muğla)** | 2.072 | `19 / 730 / %16,4` | `11 / 49 / %87,2` | `32 / 271 / %27,8` |
| **Yoğun Artçı (2017 Q3 Muğla)** | 3.318 | `4 / 3.084 / %5,6` | `2 / 3.014 / %8,8` | `11 / 1.869 / %17,4` |

---

## 3. Küme Kararlılığı (`eq2-aegean-v1` ST-DBSCAN)

- **Parametre Pertürbasyonu (`spatial_eps_km: 15 -> 18 km`, +%20):** `ARI = 0,9770` → **`STABLE`**
- **Zaman Penceresi Pertürbasyonu (`temporal_eps_hours: 168 -> 216 s`, +%28):** `ARI = 0,9677` → **`STABLE`**
- **Alt-Örneklem Duyarlılığı (`%85` deterministik, `seed=20261128`):** `ARI = 0,9765` → **`STABLE`**
