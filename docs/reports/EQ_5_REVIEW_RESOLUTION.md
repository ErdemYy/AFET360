# AFET360 Deprem Modülü — EQ-5 Bağımsız İnceleme Çözüm ve Kapanış Raporu

**Faz:** `EQ-5` · **Önceki Durum:** `REVIEW_REQUIRED` (`13e3f7aa`, CI `46140559932` 19/19 SUCCESS, 244/244 Pytest, 0 skipped)  
**Nihai Durum:** **`ACCEPTED / CLOSED`** · **Tarih:** 2026-11-28 · **Otomatik Toplama:** `DISABLED`

---

## 1. EQ-5 Bağımsız İnceleme Bulguları ve Çözümleri

| # | Denetim Maddesi | Bulgu ve Kök Neden | Uygulanan Düzeltme & Kanıt | Durum |
| ---: | --- | --- | --- | --- |
| 1 | **EQ-5 Review CI & Kabul Matrisi** | Madde 35 `PENDING_CI` idi. | GitHub Actions Run `46140559932` (`headSha = 13e3f7aa`, `conclusion = success`, 19/19 kalite kapısı, 244/244 Pytest, 12/12 Vitest, 3/3 Playwright) doğrulandı ve `EQ_5_ACCEPTANCE_MATRIX.md` güncellendi. | **RESOLVED** |
| 2 | **HDBSCAN Bağımsız Algoritma Denetimi** | `run_hdbscan` gerçek Campello et al. (2013) HDBSCAN adımlarının tamamını (core distances, mutual reachability, MST, single-linkage, condensed tree, EOM, persistence, membership strength) uygular; ancak tam-pairwise Prim MST referansına karşı `NOISE_CONTAMINATION` senaryosunda seyrek k-NN bileşen birleştirme yaklaşımı nedeniyle `ARI = 0,7456` (`ours_noise=0` vs `ref_noise=12`) sapması tespit edildi. | `clustering.py` içinde $N \le 2500$ için $O(N)$-bellekli **kesin Prim MST** (`EXACT_PRIM_MUTUAL_REACHABILITY_MST`, sıfır $N \times N$ matris) eklendi; $N > 2500$ için bellek-sınırlı `SPARSE_KNN_MUTUAL_REACHABILITY_MST` açıkça etiketlendi. Tüm 5 sentetik kıyaslamada (`NOISE_CONTAMINATION` dahil) kesin tam-MST referansına göre **`ARI = 1,0000`** doğrulandı. | **RESOLVED** |
| 3 | **Muğla `M >= 3.0` Katalog Tamlığı Etiketi** | `eq4-mugla-offshore-lowmag-v2` `M >= 3.0` (`4.922` olay) alt-cohort'u EQ-5 raporunda "tamlık-filtreli" olarak anılmıştı; oysa EQ-4 v2'de `ML GFT95 = 3.2`, `ML MBS = 3.3`, `MW Mc = 3.6` olduğundan `M >= 3.0` tüm magnitüd aileleri için tam katalog kanıtı değildir. | Eski koşular overwrite edilmeden bu alt-cohort **`MAGNITUDE_THRESHOLD_FILTERED`** olarak yeniden sınıflandırıldı; EQ-6'da her modelleme cohort'u için `magnitude_type`, `provider` ve `Mc` uygunluğu ayrı tanımlanacaktır. | **RESOLVED** |
| 4 | **GEM `215` vs `216` Segment Farkı** | EQ-3 `215` tamponlu Ege segmenti, EQ-5 betiği `216` bildirmişti. | GEM snapshot ham SHA-256 (`37babb516edfac22b5ae91744495d8546b3ae4676b4d4f68cc77da8222df20e1`, `13.696` global özellik) **hiç değişmemiştir**. Gerçek geometri kesişimi (`geom.intersects(box(24.5, 34.5, 32.0, 41.0))`) tam **`215`** tamponlu Ege, **`181`** Ege AOI ve **`47`** Muğla segmenti verir. Ek `1` kayıt (`PB_5446.0`, index `11735`) yalnızca bounding-box örtüşmesinden gelip tamponlu poligonla kesişmemektedir (`intersects = False`). | **RESOLVED** |
| 5 | **Moran's I Ağırlık Matrisi & `EQ-H3` Sekans Düzeyi Denetimi** | (a) `0.5°` Ege ızgarasında `37.5°N` enleminde `d_lat=55,6 km`, `d_lon=44,1 km`, köşegen `70,9 km <= 75 km` ve `2*d_lon=88,2 km > 75 km` olduğundan `75 km` bandı Queen komşuluğuyla matematiksel olarak özdeşti. (b) Olay düzeyindeki `EQ-H3` (`p=0,002`) aynı artçı sekansındaki olayların mekânsal bağımlılığını içeriyordu. | (a) Farklı ağırlıklar doğrulandı: `120 km` bandı `I=0,1335 (p=0,002)`, `KNN-8` `I=0,1603 (p=0,002)`. (b) Bağımsız sekans düzeyinde (`n=58` ST-DBSCAN küme merkezi, kesin `215` GEM segmenti): gözlenen medyan **`6,419 km`** vs Homogeneous Poisson `11,806 km` (**`p=0,0080`** < `0,025`) vs Arka Plan Gürültü Ayak İzi `10,227 km` (**`p=0,0819`** > `0,025`, sekans düzeyinde anlamlı değil). **`EQ-H3 = PARTIALLY_SUPPORTED`** statüsü yalnızca sekans düzeyindeki bu sınırlama açıkça eklenerek ve `causal_attribution = NOT_ESTABLISHED` korunarak sürdürüldü. | **RESOLVED** |

---

## 2. EQ-5 Kapanış Kapısı Kararı

10/10 kapanış koşulu (CI `46140559932` doğrulaması, kabul matrisi, HDBSCAN kesin referans eşdeğerliği, `MAGNITUDE_THRESHOLD_FILTERED` ayrımı, GEM `215` doğrulaması, `EQ-H3` sekans düzeyi denetimi, snapshot korunması, Wildfire izolasyonu, güvenlik kapıları ve frontend freeze) sağlanmıştır.

**Karar:** **EQ-5 -> `ACCEPTED / CLOSED`**. EQ-6 artçı deprem modelleme ve sismik tehlike araştırma fazına geçiş koşulları sağlanmıştır.
