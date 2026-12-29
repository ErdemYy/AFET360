# AFET360 — Orman Yangını Coğrafi Kapsam Doğrulama Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Gerçek Kapsanan Alan:** **Muğla Pilot AOI v1** (`OSM TR-48 relation 223136 v78`, `MUGLA_REFERENCE_SHA256 = 2941b4e1...`)
- **Ulusal Kapsam Durumu:** `is_national_coverage = false` (**1 / 81 il** — yalnızca Muğla)

## 1. Doğrulanan Native Grid Sözleşmesi

| Özellik | Değer | Doğrulama |
| --- | --- | --- |
| CRS | `EPSG:32635` (WGS 84 / UTM Zone 35N) | `apps/api/afet360_api/wildfire/grid.py` doğrulandı |
| Birincil Grid (Primary) | `10 km × 10 km` — **`229` hücre** | Doğrulandı |
| Duyarlılık Gridi (Sensitivity) | `5 km × 5 km` — **`813` hücre** | Doğrulandı |
| 81 İl Kapsamı | **1 / 81 il (Muğla)** | Pilot AOI; Türkiye geneli DEĞİLDİR |
| Zaman Kapsamı (VIIRS Arşivi) | 2021–2025 Mayıs–Ekim (7.609 çift) + Şubat 15–28 kontrol (580 çift) | 28 paket envanterinden doğrulandı |

## 2. Pilot ve Ulusal Kapsam Ayrımı (Zorunlu Bilimsel Sınır)

- Mevcut 8.189 işlenmiş VIIRS kapsam dosyası yalnızca **Muğla Pilot AOI v1** üzerine iz düşürülmüştür.
- Muğla pilot sonuçları **asla Türkiye geneline ait ulusal eğitim verisi** olarak sunulamaz. `SpatialCoverageSummary` sözleşmesi `provinces_covered_count < 81` iken `is_national_coverage = True` atanmasını fail-closed reddeder.
- Hücre bazlı gözlem kapsamı, zaman bazlı coverage, uydu geçiş sıklığı (Suomi-NPP / NOAA-20 / NOAA-21) ve eksik/kıyı düşük pikselli hücre dağılımı Kaggle **Hücre 6** üzerinde 8.189 dosyanın tamamından hesaplanacaktır (yerel oturumda canlı Drive verisi olmadığı için `NOT_RUN`).

## 3. Ayrı Ulusal Kapsam Genişletme Planı (Başlatılmadı — Kullanıcı Onayı Gerekir)

Türkiye 81 il ulusal kapsamına geçiş için ayrı bir veri edinim fazı gerekir:
1. Landslide LS-1 / Meteorology MET-1 ulusal 81 il referans sınırları ve eş-alanlı ulusal grid sözleşmesi (`EPSG:3035` veya ulusal UTM/LAEA).
2. 81 il için VIIRS 14IMG+03IMG çok yıllı kapsam hacmi tahmini ve bulut bütçe onayı.
3. Ulusal Copernicus DEM GLO-30, ESA WorldCover 2021 ve ulusal saatlik meteoroloji/NWP eşleştirme planı.

**Not:** Bu genişletme planı kullanıcı açık onayı olmadan başlatılmaz (`national_expansion_requires_user_approval = true`).
