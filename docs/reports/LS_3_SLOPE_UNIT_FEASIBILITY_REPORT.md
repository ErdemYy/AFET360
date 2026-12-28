# AFET360 — LS-3 Yamaç Birimi (Slope Unit) Fizibilite ve Pilot Üretim Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Slope Unit Feasibility (`rize_ebs_pilot_v1`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Alvioli et al. (2016) `r.slopeunits` Fizibilite Değerlendirmesi

- **Hedef yöntem:** Alvioli et al. (2016) `r.slopeunits` (GRASS GIS eklentisi), dairesel bakı varyansı ve alan eşiklerini yinelemeli olarak optimize ederek yamaç birimleri üretir ve LS-5 modellemesi için birincil adaydır.
- **Mevcut çalışma ortamı engeli (`r_slopeunits_available = false`):** Mevcut yalın Python/Windows ve GitHub Actions CI ortamında GRASS GIS ve `r.slopeunits` eklentisi kurulu değildir.
- **Karar:** Basit kare grid veya idari sınırlar **kesinlikle** yamaç birimi olarak yeniden adlandırılmamıştır. Bunun yerine açık ve bilimsel olarak belgelenmiş **havza/su bölümü tabanlı vadi-yamacı yarı-havza (watershed/divide valley-side half-basin)** segmentasyonu uygulanmıştır.

---

## 2. Uygulanan Yöntem ve Parametreler

1. D8 akış birikimi (`FA >= 400` hücre ≈ `0,36 km²`) üzerinden kavşaklar arası akarsu kolları ayrıştırılır.
2. Her kara hücresi D8 akış yönü boyunca ulaştığı akarsu koluna izlenerek su bölümü çizgileri boyunca kesin alt-havzalar oluşturulur.
3. Her alt-havza kendi ortalama bakı eksenine dik olarak iki karşıt vadi yamacına (sol/sağ yamaç birimi) bölünür.
4. `min_unit_area_km2 = 0,05 km²` altındaki parçalar sliver olarak filtrelenir (`max_unit_area_km2 = 5,0 km²` üst sınırı denetlenir).

---

## 3. Gerçek Rize Pilotu Topolojik QA Sonuçları

| Metrik | Ölçülen Değer |
|---|---:|
| Yöntem | `WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN` |
| Kabul edilen yamaç birimi sayısı | **`4.449`** |
| Filtrelenen sliver sayısı (`< 0,05 km²`) | **`205`** |
| Geçersiz geometri sayısı (`ST_IsValid=FALSE`) | **`0`** |
| Topolojik çakışma (overlap) sayısı | **`0`** (ayrık raster bölümlemesi) |
| Maksimum alan politikasını aşan birim (`> 5,0 km²`) | **`0`** |
| GeoJSON artefaktı SHA-256 | `dbb40377b993cc55f016282f8182c92648a6bd648b114db50e111bb675a4342e` |

Her birim için geometri, alan, piksel sayısı, yükseklik min/ort/maks, rölyef, eğim ort/std/maks, dairesel bakı ortalaması ve dairesel bakı varyansı kaydedilmiştir.
