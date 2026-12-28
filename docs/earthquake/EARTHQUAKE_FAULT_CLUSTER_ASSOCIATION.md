# AFET360 Deprem Modülü — Aktif Fay Yakınlığı ve `EQ-H3` İstatistiksel Değerlendirmesi (EQ-5)

**Algoritma:** `eq5.fault_association.eqh3.v1` · **Fay Snapshot:** `gem-gaf-db-harmonized-v1` (`CC BY-SA 4.0`, `215/216` tamponlu Ege segmenti)  
**Katalog Snapshot:** `eq2-aegean-v1` (`11.026` canonical olay, `ST-DBSCAN` kümeleri)  
**Geometri & Sınırlar:** `2D_SURFACE_TRACE_ONLY` (3B fay düzlemi uzaklığı **değildir**), `UNCLASSIFIED_NO_VERIFIED_COASTLINE`, `causal_attribution = "NOT_ESTABLISHED"`, `official_warning = false`, `as_of_eligible = false`.

---

## 1. `EQ-H3` Hipotezi ve Çoklu Null Model Sonuçları (`500` Permütasyon, `seed = 20261128`)

**Araştırma Sorusu (`EQ-H3`):** Mekânsal-zamansal deprem kümeleri bilinen haritalı aktif fay geometrilerine rastgele mekânsal dağılımlardan daha yakın mıdır?  
**Çoklu Test Politikası:** İki null baseline için Bonferroni düzeltmesi ($\alpha = 0,05 / 2 = 0,025$).

| Null Model | Gözlenen Kümeli Medyan (km) | Null Medyan (km) | Etki Büyüklüğü (km) | İki Yönlü $p$-Değeri | `EQ-H3` Kararı |
| --- | ---: | ---: | ---: | ---: | --- |
| **1. Homogeneous Spatial Poisson** (Ege AOI içinde `1.000` uniform nokta) | **7,100** | 11,713 | **-4,613** | **0,002** | **`PARTIALLY_SUPPORTED`** |
| **2. Spatially Restricted Randomization** (gözlenen sismisite ayak izi içinde permütasyon) | **7,100** | 8,887 | **-1,787** | **0,002** | **`PARTIALLY_SUPPORTED`** |

---

## 2. Bilimsel Yorum ve Zorunlu Sınırlamalar

1. **İstatistiksel Bulgu:** Kümelenmiş olaylar (`ST-DBSCAN`) hem homojen Poisson dağılımına göre (`-4,61 km, p = 0,002`) hem de ağ gözlem geometrisi ve genel sismisite dağılımını kontrol eden **mekânsal olarak kısıtlı rastgeleleştirmeye** göre (`-1,79 km, p = 0,002`) haritalı GEM aktif fay izlerine istatistiksel olarak daha yakındır.
2. **Nedensellik Sınırı:** İstatistiksel yakınlık **tektonik nedensellik kanıtı değildir** (`causal_attribution = "NOT_ESTABLISHED"`).
3. **Haritalanmamış Açık Deniz Fayları & 2B Geometri:** GEM GAF-DB 2B yüzey izi sunar; dalım açılı (dipping) fay düzlemlerine 3B uzaklık hesaplanmamıştır. Açık denizde haritalanmamış faylar ve episantr konum belirsizliği (`5–10 km`) nedeniyle kara/deniz tabakalaması yapılmamıştır (`UNCLASSIFIED_NO_VERIFIED_COASTLINE`).
4. **Nihai `EQ-H3` Durumu:** **`PARTIALLY_SUPPORTED`** (gerçek istatistiksel kanıt mevcut, ancak 3B fay geometrisi ve açık deniz fay haritalama eksikliği nedeniyle tam kanıtlanmamıştır).
