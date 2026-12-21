# DROUGHT-2R — Ulusal SPI-1/3/6/9/12/24 Yeniden Hesaplama Raporu (V2 Onarılmış)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Baseline:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`
- **Hücre Kapsamı:** `8.613` kesişen hücre → `8.258` uygun kara hücresi, `355` hariç (`284` kıyı + `71` iç su/kara).
- **Kanonik Okuyucu:** `load_canonical_444m_repaired_tp()` (güvenilir manifest SHA-256 + gerçek decoded UTC timestamp + CF unpack + `grid_fingerprint` + `check_known_provider_issues()`).

## 1. Pencere Bazlı V2 Sonuçları (Alt/Üst Kuyruk Kırpması Ayrı)

| Pencere | Denenen Fit | Yakınsayan | `max_iter` | Maks Artık | Ref SPI | Eval SPI | Alt Kuyruk Kırpma | Üst Kuyruk Kırpma | Etkilenen Pencere Aralığı |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **SPI-1** | 99.096 | 99.096 | 0 | `2,66e-15` | 2.972.880 | 495.480 | 115 | 0 | `2022-09..2024-02` |
| **SPI-3** | 99.096 | 99.096 | 0 | `1,89e-15` | 2.972.880 | 495.480 | 20 | 5 | `2022-09..2024-04` |
| **SPI-6** | 99.096 | 99.096 | 0 | `1,11e-15` | 2.972.880 | 495.480 | 16 | 0 | `2022-09..2024-07` |
| **SPI-9** | 99.096 | 99.096 | 0 | `8,88e-16` | 2.972.880 | 495.480 | 0 | 36 | `2022-09..2024-10` |
| **SPI-12** | 99.096 | 99.096 | 0 | `8,88e-16` | 2.972.880 | 495.480 | **0** | **0** | `2022-09..2025-01` |
| **SPI-24** | 99.096 | 99.096 | 0 | `8,88e-16` | 2.972.880 | 495.480 | 22 | 5 | `2022-09..2026-01`* |

*\*Mevcut arşiv `2025-12` tarihinde bittiğinden SPI-24'ün son etkilenen ayı (`2026-01`) arşiv dışındadır.*

## 2. Yeniden Üretilen Ulusal, 81 İl ve 115 Havza Özetleri
- **Ulusal SPI-12 En Kurak Aylar (1991–2025):** `2014-02` (`%89,50` geçerli alan / `%88,55` toplam alan, ort. SPI `−1,88`), `2001-04` (`%88,45`, `−1,59`), `2001-10` (`%86,37`, `−1,70`).
- **81 İl:** 81/81 il yeniden hesaplandı; `-4.7534` kırpma sınırına ulaşan il sayısı **`0/81`** (önceki V1'de `29/81` idi).
- **115 HydroBASINS EU L6:** 115/115 araştırma alt havzası yeniden hesaplandı.
- **Performans:** Toplam `169,54 s` (SPI fit+eval `63,56 s`), OS Peak RSS **`533,46 MiB`** (`<= 2 GiB`), traced `401,90 MiB`, yeni DR2R disk **`82,96 MiB`** (`<= 1 GiB`).
