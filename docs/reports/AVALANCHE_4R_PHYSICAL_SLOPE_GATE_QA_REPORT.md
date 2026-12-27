# AFET360 — AVALANCHE-4R Fiziksel Eğim Kapısı Kalite Güvence Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Tespit Edilen Sorun (AV-4 → AV-4R)

AV-4 (`av4.pra_susceptibility.v1`) aşamasındaki doğrusal ağırlıklı toplam (`WEIGHTED_LINEAR_SUM`) senaryolarında (özellikle Senaryo C, D ve E), eğim dışı ağırlıkların toplamı (`0,55`–`0,60`) aday skor eşiğini (`0,50`) aşabildiğinden, **eğim üyeliği sıfır (`slope_deg = 0°` veya `< 25°`) olan düz/az eğimli araziler dahi** diğer değişkenler (VRM, eğrilik, yerel rölyef, orman açıklığı, kar klimatolojisi) yüksek olduğunda `POTENTIAL_RELEASE_AREA_CANDIDATE` maskesine girebiliyordu.

## 2. AV-4R Çözümü: Üç Ayrı Bilimsel Ürün

`apps/api/afet360_api/avalanche/pra_engine.py` içinde `evaluate_pra_candidate_gate()` zorunlu kılınarak üç ürün birbirinden kesin olarak ayrıldı:

1. **`CONTINUOUS_TERRAIN_RESEARCH_SCORE`:** Tüm zorunlu girdileri geçerli olan piksellerde `[0, 1]` sürekli araştırma skoru (asla doğrudan başlangıç alanı maskesi değildir).
2. **`PHYSICAL_SLOPE_ELIGIBILITY`:** Senaryoya özgü fiziksel eğim uygunluk maskesi; ikili fiziksel aralık (`Broad 25°–60°`, `Standard 28°–55°`, `Core 30°–50°`) ile bulanık pozitif destek bandı (`fuzzy_membership > 0`) açıkça ayrılmıştır.
3. **`POTENTIAL_RELEASE_AREA_CANDIDATE`:** Yalnızca tüm zorunlu girdilerin mevcut olduğu (`combined_valid_mask`), fiziksel eğim kapısından geçen (`physical_slope_eligible_mask`), `slope_fuzzy_membership > 0` ve `score >= pra_candidate_threshold` koşullarının tamamını sağlayan pikseller.

## 3. 19 DEM Paftası ve Ulusal Sonuçlar (Önce / Sonra)

| Senaryo | AV-4 PRA Aday Alanı (km²) | AV-4R PRA Aday Alanı (km²) | Eğim Kapısı ile Bastırılan Alan (km²) |
| --- | ---: | ---: | ---: |
| `TERRAIN_SLOPE_BASELINE` (A) | 26.152,464 | **24.707,626** | 1.444,838 |
| `TERRAIN_MULTIVARIATE` (B) | 29.530,075 | **24.653,200** | 4.876,875 |
| `TERRAIN_LAND_COVER_CONTEXT` (C) | 45.386,813 | **21.471,070** | 23.849,993 |
| `TERRAIN_CLIMATOLOGICAL_SNOW_CONTEXT` (D) | 48.669,512 | **22.870,521** | 23.112,770 |
| `FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO` (E) | 77.578,422 | **19.649,604** | **53.422,664** |

- Ulusal Türkiye içi kesin piksel muhasebesinde Senaryo E PRA aday alanı `73.840,486 km²`'den **`18.760,008 km²`**'ye düzeltilmiştir (`52.398,354 km²` fiziksel olarak uygun olmayan/düz arazi bastırıldı).

## 4. Birim Test Kapsamı (`tests/avalanche/test_av4r_scientific_qa.py`)

- Düz arazi (`0°`) + yüksek diğer üyelikler (`1,0`): sürekli skor `0,60 >= 0,50`, ancak PRA adayı **`False`**.
- Sıfır eğim üyeliği (`15°`), eksik eğim (`NaN`), araştırma bandı dışı eğim (`26°`, `58°` Standard altında): PRA adayı **`False`**.
- Broad (`25°–60°`) vs Standard (`28°–55°`) vs Core (`30°–50°`) ayrımı doğrulandı.
- `WEIGHTED_LINEAR_SUM`, `FUZZY_GAMMA` ve `FUZZY_AND_MIN` kombinasyonlarının tamamında fiziksel eğim kapısı doğrulandı.
- Geçerli eğim (`35°`) + eksik orman veya kar bağlamı: **`UNASSESSED`** ve PRA adayı **`False`**.
