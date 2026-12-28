# AFET360 — İkinci Aktif Fay Yakınlığı Null Modeli Raporu (EQ-BE2)

- **Çalışma ID:** `2323dbb5-a0df-5f6a-8dc7-3e92bc8b8456` (`science.earthquake_spatial_statistics_studies`)
- **Kümelendirme Referansı:** `eq2-aegean-v1` ST-DBSCAN (`11.026` olay, `107` küme)
- **Fay Veri Seti:** `gem-gaf-db-harmonized-v1` (`215` segment, `CC-BY-SA-4.0`)

## 1. İki Bağımsız Null Modelin Karşılaştırması

| Null Model | Varsayım | Gözlenen Küme Medyanı | Null Medyanı | Etki Büyüklüğü | $p$-değeri | `EQ-H3` Statüsü |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 1. `SPATIALLY_RESTRICTED_RANDOMIZATION` (EQ-5/EQ-BE1) | Gözlenen olay konumları üzerinde küme/gürültü etiketi permütasyonu (ağ kapsamını kontrol eder) | `7.318 km` | Gözlenen katalog tabanı | Negatif | `< 0.025` | `PARTIALLY_SUPPORTED` |
| 2. `HOMOGENEOUS_SPATIAL_POISSON` (EQ-BE2, `seed = 20261203`) | Ege AOI içinde küresel alan-tekdüze (`sin(lat)`) `2.000` rastgele nokta (`199` permütasyon) | **`7.318 km`** | **`12.156 km`** | **`-4.838 km`** | **`0.005`** | **`PARTIALLY_SUPPORTED`** |

## 2. Bilimsel Sınırlar

- İki null model arasında Bonferroni çoklu karşılaştırma eşiği ($\alpha = 0.025$) uygulanmıştır.
- Mesafe **2B WGS84 yüzey izi mesafesidir** (hiposantral veya 3B kırık düzlemi mesafesi değildir).
- İstatistiksel yakınlık **tektonik nedensellik kanıtı değildir**; haritalanmamış denizaltı fayları ve kıyı-açık deniz ağ kapsamı yanlılığı nedeniyle `EQ-H3` statüsü `PARTIALLY_SUPPORTED` olarak korunmuştur.
