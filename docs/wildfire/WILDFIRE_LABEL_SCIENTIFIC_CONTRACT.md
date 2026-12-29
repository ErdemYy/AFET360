# AFET360 — Yangın Etiketi Bilimsel Sözleşmesi (WF-DATASET)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Uygulama:** `apps/api/afet360_api/wildfire_archive/contracts.py` ve `dataset_pipeline.py`

## 1. Aktif Yangın Gözlemi ile Fiziksel Yangın Başlangıcı Ayrımı

- VIIRS 375 m termal anomalisi bir **uydu aktif yangın gözlemidir** (`FIRE_DETECTED`); kesin fiziksel tutuşma zamanı, tutuşma koordinatı veya yangın çevresi iddiası değildir.
- Aynı yangın olayının farklı uydu geçişleri (Suomi-NPP, NOAA-20, NOAA-21, gündüz/gece) tarafından tekrar algılanması durumunda **gözlem sayısı** ile **bağımsız olay sayısı** (`independent_event_id`) `cluster_independent_fire_events()` ile kesin biçimde ayrılır.

## 2. Yedi Durumlu Gözlem Taksonomisi (`WildfireObservationStatus`)

| Durum | `fire_target` | Anlamı |
| --- | --- | --- |
| `FIRE_DETECTED` | `1` | Geçerli fire mask ile aktif yangın pikseli tespiti |
| `VALID_OBSERVATION_NO_FIRE_DETECTED` | `0` | Tüm bilimsel yeterlilik kapılarını geçen gözlemde tespit yok (kesin "yangın hiç olmadı" iddiası değildir) |
| `NOT_OBSERVED` | `None` | Pencere içinde uydu geçişi yok — **asla negatif (0) yapılmaz** |
| `CLOUD_OBSCURED` | `None` | Bulut oranı `> 0,25` — **asla negatif (0) yapılmaz** |
| `INVALID_OBSERVATION` | `None` | Geçersiz fire mask / sensör QC hatası — **asla negatif (0) yapılmaz** |
| `INSUFFICIENT_COVERAGE` | `None` | `valid_pixel_count < 50` veya `spatial_coverage_fraction < 0,70` (ör. kıyı hücreleri) |
| `UNKNOWN` | `None` | Eksik bulut bilgisi veya kısmi/tamamlanmamış zaman penceresi |

## 3. Negatif Etiket Bilimsel Yeterlilik Kapısı

`VALID_OBSERVATION_NO_FIRE_DETECTED` (`fire_target = 0`) yalnızca aşağıdaki 7 koşulun **tamamı aynı anda** sağlandığında üretilir:
1. `pass_count >= 1`
2. `fire_mask_valid == True`
3. `cloud_fraction is not None and cloud_fraction <= 0.25`
4. `spatial_coverage_fraction is not None and spatial_coverage_fraction >= 0.70`
5. `valid_pixel_count >= 50`
6. `temporal_completeness_verified == True`
7. `acquisition_complete == True`

## 4. Birbirinden Ayrı Üç Ürün Sözleşmesi

1. **`STATIC_WILDFIRE_SUSCEPTIBILITY`** — Uzun dönemli statik yangın duyarlılığı (ufuk `0`).
2. **`DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH`** — 24, 48 ve 72 saatlik geleceğe yönelik doğrulanmış yangın gözlem/küme olasılığı araştırma ürünü.
3. **`ACTIVE_FIRE_DETECTION`** — Gerçek uydu gözleminden aktif yangın adayı tespiti (ufuk `0`).

Bu üç ürün asla birbirinin yerine kullanılmaz (`forbidden_substitutions` ile kilitlidir) ve hiçbiri resmî uyarı (`operational_warning_claim = False`) değildir.
