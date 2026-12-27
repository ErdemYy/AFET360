# AFET360 — AVALANCHE-7R WorldPop Nüfus Doğrulama ve 28°–24° Anomali Raporu

**Tarih:** 27 Aralık 2026 · **Ürün:** `tur_ppp_2020_UNadj_constrained.tif` (`CC-BY-4.0`, 100 m BSGM Constrained UN-Adjusted 2020)

## 1. Raster Bütünlük Denetimi

| Özellik | Gerçek Değer | QA Sonucu |
| --- | --- | --- |
| CRS | `EPSG:4326` | **PASS** |
| Boyut | `7.549 × 23.004` piksel (`float32`) | **PASS** |
| Native Hücre Boyutu | `0.0008333333° × 0.0008333333°` (`3 arc-sec`, ~`6.500–6.600 m²` @ 40°N) | **PASS** |
| NoData Değeri | `-99999.0` | **PASS** |
| Türkiye Geçerli Piksel | `3.114.364` (negatif: `0`, non-finite: `0`, maks: `4.044,33`, toplam: `84.339.064,0`) | **PASS** |
| SHA-256 Doğrulama | Beklenen ile gerçek dosya birebir eşleşti (`0 B` tekrar indirme) | **PASS** |

## 2. Dört Ayrı Raster Destek Statüsü

- `COMPLETE_RASTER_SUPPORT`: Senaryo alanının `>= %99,9`'u geçerli sonlu hücrelerle kaplı ve nüfus `> 0`.
- `VALID_ZERO_POPULATION`: Senaryo alanının `>= %99,9`'u geçerli sonlu `0.0` hücrelerle kaplı.
- `PARTIAL_RASTER_SUPPORT`: Geçerli hücreler mevcut ancak NoData/kapsam dışı alan da bulunuyor (WorldPop constrained BSGM yapısız araziyi `-99999` NoData kodladığı için dağlık senaryoların tamamı bu sınıftadır).
- `NO_RASTER_SUPPORT`: Senaryo geometrisinde geçerli raster hücresi yok (`estimated_resident_population = NULL`; örn. `hakkari_cilo`, `TR-08 Artvin`, `TR-61 Trabzon`).

## 3. Ulusal Birleşim Nüfus Sonuçları (Erken Yuvarlamasız)

| Senaryo | Grup | Alan (`km²`) | Ulusal Birleşim (Tam) | Gösterim | Pilot Toplam Farkı | Raster Statüsü |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `ANGLE_28_RESEARCH` | Tam İç PRA | 7,9095 | `9,349484` | `9,35` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_28_RESEARCH` | Tümü (643 PRA) | 12,5294 | `18,515249` | `18,52` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_24_RESEARCH` | Tam İç PRA | 17,6066 | `1.408,634605` | `1.408,63` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_24_RESEARCH` | Tümü (643 PRA) | 25,4764 | `1.417,800369` | `1.417,80` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_20_RESEARCH` | Tam İç PRA | 28,5739 | `1.472,934335` | `1.472,93` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_20_RESEARCH` | Tümü (643 PRA) | 39,2412 | `1.482,100099` | `1.482,10` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_18_RESEARCH` | Tam İç PRA | 34,1024 | `1.489,562534` | `1.489,56` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |
| `ANGLE_18_RESEARCH` | Tümü (643 PRA) | 45,8189 | `1.509,038934` | `1.509,04` | `0,000000` | `PARTIAL_RASTER_SUPPORT` |

## 4. 28° → 24° Büyük Nüfus Farkı (`18,52 → 1.417,80`, `Δ = +1.399,2851`) Kök Neden İncelemesi

- **Sınıflandırma:** `VERIFIED_REAL_GEOGRAPHIC_AND_CONSTRAINED_DISAGGREGATION_EFFECT_NOT_A_COMPUTATION_BUG`
- **Pilot Katkıları:**
  - `erzurum_palandoken`: **`+1.354,9518`** (**`%96,83`**), `4` native hücre, `23.456,8 m²` kesişim alanı
  - `rize_kackar`: `+34,9825` (`%2,50`), `4` native hücre, `13.722,3 m²`
  - `bayburt_uzengili`: `+9,3508` (`%0,67`), `2` native hücre, `2.905,9 m²`
  - Diğer 3 pilot (`van_bahcesaray`, `hakkari_cilo`, `toroslar_aladaglar`): `+0,0000`
- **Erzurum Palandöken'deki 4 Belirleyici Native Hücre:**

| Merkez Boylam | Merkez Enlem | Hücre Değeri (kişi) | Hücre Alanı (`m²`) | Kesişim Alanı (`m²`) | Oran | Katkı (kişi) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `41,27583` | `39,85833` | `419,395` | `6.597,9` | `5.863,6` | `0,8887` | `372,720` |
| `41,27667` | `39,85667` | `399,866` | `6.598,1` | `5.865,1` | `0,8889` | `355,447` |
| `41,27750` | `39,85500` | `314,544` | `6.598,2` | `6.597,3` | `0,9999` | `314,501` |
| `41,27583` | `39,85750` | `401,593` | `6.598,0` | `5.130,7` | `0,7776` | `312,284` |

**Bilimsel Yorum:** WorldPop 2020 *constrained* (BSGM) ürünü ilçe/metropol nüfusunu yalnızca yapılaşmış yerleşim piksellerine dağıtır. Palandöken kuzey yamacında kalibre edilmemiş geometrik ulaşım açısı 28°'den 24°'ye gevşetildiğinde, senaryo zarfı Erzurum güney kent çeperi / Palandöken kayak merkezi yapılaşmış hücrelerine ulaşmaktadır. Değer gerçek bir coğrafi ve BSGM-dağıtım sonucudur; silinmeden kanıtıyla korunmuştur. Bu sayı **anlık doluluk, turist sayısı, kesin risk altındaki kişi sayısı veya can kaybı tahmini değildir**.
