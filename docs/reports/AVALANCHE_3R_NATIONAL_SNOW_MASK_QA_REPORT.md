# AFET360 — AVALANCHE-3R Ulusal Türkiye Kar Maskesi QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av3r_conservative_v2` · **Yöntem Sürümü:** `av3r.snow_observations.v2`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Yeni Dış Transfer:** `0 B`

## 1. Tespit Edilen AV-3 Hatası ve Düzeltme Özeti

Önceki AV-3 boru hattı (`scripts/avalanche_av3_pipeline.py`), ulusal kar klimatolojisini yaklaşık enlem/boylam dikdörtgen kutusu (`[35.8..42.15°N, 25.65..44.85°E]`) ve sonlu `sd` değerleri üzerinden **`9763`** hücre ile hesaplamıştır. Bu dikdörtgen maske Türkiye kara sınırı dışındaki komşu ülke kara hücrelerini içerdiğinden ulusal ortalama bozulmuştur.

AV-3R aşamasında **DROUGHT-2R / DROUGHT-6R konservatif mekânsal crosswalk** altyapısı (`build_turkiye_cell_and_admin_mappings`, geoBoundaries 81 il sınır birleşimi) doğrudan yeniden kullanılmıştır.

## 2. Grid ve Sınır Doğrulama Sonuçları

| Kontrol | AV-3 (Önce) | AV-3R (Sonra) | Durum |
| --- | --- | --- | --- |
| ERA5-Land Grid Fingerprint | Doğrulanmadı | `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda` | `PASS` |
| Enlem Sıralaması | Ham dizi | `42.50 -> 35.50 (descending, n=71)` | `PASS` |
| Boylam Sıralaması | Ham dizi | `25.50 -> 45.00 (ascending, n=196)` | `PASS` |
| Zaman Parity (444 ay, 1989-01..2025-12) | Uzunluk kontrolü | Tam UTC `(year, month)` parity | `PASS` |
| Türkiye Sınır Alanı | Dikdörtgen kutu | `780043.4620 km²` | `PASS` |
| Kesişen ERA5-Land Hücresi | N/A | **`8613`** | `PASS` |
| Geçerli Kara Hücresi (444 ay sonlu) | `9763` | **`8258`** | `PASS` |
| Geçersiz / Deniz Hücresi | N/A | **`355`** | `PASS` |
| Geçerli Kara Kesişim Alanı | Eşit hücre ağırlığı | `771766.6081 km²` | `PASS` |
| Türkiye Dışı Hücre Hariç Tutma | `FALSE` | `TRUE` (`1505` hücre elendi) | `PASS` |
| Ulusal Ağırlıklandırma | Ağırlıksız ortalama | `CONSERVATIVE_TURKIYE_INTERSECTION_AREA_KM2` | `PASS` |
