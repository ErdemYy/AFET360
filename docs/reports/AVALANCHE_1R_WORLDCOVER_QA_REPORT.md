# AFET360 — AVALANCHE-1R ESA WorldCover 2021 10 m QA Raporu (`AVALANCHE_1R_WORLDCOVER_QA_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-1R` · **Kaynak:** ESA WorldCover 2021 v200 (`CC-BY-4.0`, `10 m`)

---

## 1. Native 10 m Pencereli Muhasebe vs 30 m Örnekleme Ayrımı

AV-1 ilk sürümünde `out_shape=(out_h, out_w)` (`stride=3`, yaklaşık `30 m` nearest-neighbor) örneklemesi yapılmış ancak çıktılar native 10 m sayımıyla aynı alanda sunulmuştu. AV-1R'de `4096×4096` pencereli **tam native 10 m** kategorik muhasebe uygulanmış ve tüm kavramlar ayrıştırılmıştır:

| Kavram | AV-1 (Önce) | AV-1R (Sonra) |
| --- | --- | --- |
| `native_source_resolution` | `10 m` | `10 m (0.00008333 deg)` |
| `analysis_sampling_resolution` | `~30 m (stride=3 nearest)` | **`10 m NATIVE WINDOWED (exact)`** |
| Toplam geçerli piksel (`21` il) | `~246,87 milyon` (örneklenmiş) | **`2.221.837.422` (`2,22 milyar` native 10 m piksel)** |
| `footprint_coverage_km2` (geodezik) | `147.227,09 km²` | `147.227,0860 km²` |
| `valid_data_coverage_km2` (10 m piksel alanı) | Raporlanmadı | `147.240,3337 km²` (fark `%0,009`) |
| Nodata piksel sayısı (`0`) | Ayrı raporlanmadı | `0` |
| Allowlist dışı sınıf kodu sayısı | Denetlenmedi | `0` (`{10,20,30,40,50,60,70,80,90,95,100}` tam uyum) |
| `categorical_interpolation_used` | `False` | `False` |

## 2. Native 10 m vs 30 m Örnekleme Pilot Kıyası (`tr_rize` — Rize)

| Metrik | Native 10 m (AV-1R) | Sampled 30 m Stride-3 (AV-1) | Mutlak Fark |
| --- | --- | --- | --- |
| Geçerli Piksel Sayısı | `59.071.141` | `6.563.527` | `9,00×` |
| Ağaç Örtüsü (`10`) | `67,6781%` | `67,7370%` | **`0,0589%`** (`0.000589`) |
| Çayır / Mera (`30`) | `27,9592%` | `27,9839%` | **`0,0247%`** (`0.000247`) |
| Çıplak / Seyrek (`60`) | `2,7496%` | `2,7295%` | **`0,0201%`** (`0.000201`) |

30 m nearest-neighbor örneklemesinin il ölçeğindeki kesir sapması `<= 0,06` yüzde puanı olsa da AV-1R'de **tam native 10 m** sınıf alanı (`exact_native_class_area_km2`) üretilmiştir.

## 3. 5 DR-5 Pilot Dosyası Denetimi ve 21 İl / 31 İl Uyuşmazlığının Çözümü

- **5 DR-5 WorldCover Pilot Dosyası Denetimi:** `AFET360-Drought-DR5/.local/research/drought/dr5/worldcover/` altındaki 5 dosya (`TR_CUKUROVA`, `TR_HARRAN_OVASI`, `TR_KONYA_OVASI`, `TR_RIZE`, `TR_TRAKYA`) tam `3°×3°` GeoTIFF değil, kompakt `.npz` pilot dizileridir (`1800×1800` / `1800×1200`). AV-1'deki `.tif` glob'u bu 5 dosyayı hiçbir zaman okumamıştır. AV-1R'de bu 5 dosya `dr5_pilot_npz_audit` içinde açıkça `included_in_av1_av1r_provincial_analysis = false` olarak belgelenmiş, böylece örtüşen Rize bölgesinde çifte alan sayımı önlenmiştir.
- **21 İl vs 31 İl Uyuşmazlığının Çözümü:** Gerçek arşivdeki 3 adet tam `3°×3°` GeoTIFF paftası (`N36E042`, `N39E039`, `N39E042`) Türkiye'nin 81 il poligonuyla kesiştirildiğinde (eşik `> 0 km²`, `< 1 km²` dilim sayısı = `0`) **tam olarak `21` il** kesişmektedir (`intersecting_provinces_total = 21`, `intersecting_provinces_ge_1km2 = 21`, `slivers = 0`). 31 il iddiası gerçek WorldCover GeoTIFF kesişiminden değil, farklı kapsam gruplarının karıştırılmasından kaynaklanmaktaydı; kanonik sayı **`21` ildir**.
- **Değişmez Uyarılar:** `is_live_forest_state = false` ve `forest_proves_avalanche_protection = false`.
