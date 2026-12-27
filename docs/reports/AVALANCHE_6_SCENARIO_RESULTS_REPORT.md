# AFET360 — AVALANCHE-6 Senaryo Bazlı Yayılım Sonuçları Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6.runout_modeling.v1` · **Toplam Senaryo Zarfı:** `2.572` (`643 × 4`)

## 1. Senaryo Bazlı Toplam Yayılım Alanları (Çift Sayımsız `unary_union` vs Ham Toplam)

| Senaryo | Açı ($\alpha$) | Tam İç PRA Ham Toplam (`km²`) | Tam İç PRA Birleşim (`km²`) | Önlenen Çift Sayım (`km²`) | Tüm 643 PRA Birleşim (`km²`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `S1_ALPHA28` | `28°` | `8,7859` | **`8,7323`** | `0,0536` | **`12,8392`** |
| `S2_ALPHA24` | `24°` | `17,7500` | **`16,5017`** | `1,2483` | **`23,2211`** |
| `S3_ALPHA20` | `20°` | `30,8538` | **`25,5732`** | `5,2806` | **`34,9277`** |
| `S4_ALPHA18` | `18°` | `39,9184` | **`30,9023`** | `9,0161` | **`41,1929`** |

## 2. Duyarlılık Yorumu

- Ulaşım açısı `28° → 18°` azaldıkça (daha uzun erişim varsayımı), tam iç PRA birleşim alanı `8,7323 km²`'den `30,9023 km²`'ye (`3,54×`) artmaktadır.
- Aynı zamanda örtüşen yayılım koridorlarının çakışma alanı da keskin biçimde büyür (`0,0536 km² → 9,0161 km²`; tüm 643 PRA'da `11,3341 km²`). Bu bulgu, ham poligon alanlarının doğrudan toplanmasının ciddi çift sayım hatası üreteceğini ve `unary_union` birleştirmenin zorunlu olduğunu kanıtlar.
- Tüm senaryo çıktıları `UNCALIBRATED_RESEARCH_SCENARIO` niteliğindedir; olasılık veya resmî tehlike sınıfı değildir.
