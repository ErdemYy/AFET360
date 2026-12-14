# AFET360 — HAND (Height Above Nearest Drainage) Doğrulama Raporu (FL-1)

**Tarih:** 14 Aralık 2026  
**Yöntem:** Hidrolojik bağlantılı D8 HAND (`afet360-flood-terrain-v1.0`, akarsu eşiği `0,5 km²`).

## 1. Analitik Sentetik Fixture Doğrulaması (`SYNTHETIC_TEST_FIXTURE_ONLY`)
- **V-Vadi Fixture (`test_v_valley_hand_is_zero_on_channel_and_positive_on_hillslopes`):** Kanal piksellerinde `HAND = 0,0 m`, yamaçta 4 hücre mesafede `HAND > 20,0 m` (kuramsal `24,0 m`) — **PASS**.
- **İç Çukur (`test_interior_depression_filled_by_priority_flood`):** 15 m derinlikli kapalı çukur doldurulup güney çıkışına kesintisiz akış sağlandı (`acc > 150` hücre) — **PASS**.
- **Nodata Bariyeri (`test_nodata_barrier_propagates_nan_cleanly`):** Nodata satırı `NaN` olarak korundu, sahte `0` yazılmadı — **PASS**.

## 2. Gerçek Pilot Havza HAND Sonuçları (Copernicus DEM GLO-30, 30 m UTM)

| Pilot Havza | CRS | Boyut (px) | Geçerli Piksel | Akarsu Hücresi | HAND Min / Medyan / Maks (m) | Çözümlenemeyen (Kenar) | Fiziksel Değerlendirme |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **P1 Batı Karadeniz (Bozkurt/Ezine)** | `EPSG:32636` | `532×400` | `206.949` | `4.095` | `0,00` / **`125,60`** / `676,98` | `22.767` | Çok dik Karadeniz kanyonu — yüksek rölyef, ani sel rejimi |
| **P2 Meriç–Ergene (Edirne)** | `EPSG:32635` | `529×398` | `207.644` | `5.641` | `0,00` / **`10,66`** / `108,25` | `11.065` | Geniş nehir taşkın ovası — düşük rölyef |
| **P3 Batı Akdeniz (Antalya Aksu)** | `EPSG:32636` | `536×436` | `222.290` | `7.211` | `0,00` / **`3,49`** / `172,01` | `12.715` | Kıyı ovasından Toros eteklerine hızlı geçiş |
| **P4 Seyhan Aşağı (Çukurova Holdout)** | `EPSG:32636` | `536×435` | `222.271` | `7.082` | `0,00` / **`0,76`** / `20,84` | `10.023` | Çok düz alüvyal delta taşkın ovası |

**Sınırlama:** Pencere sınırından doğrudan dışarı akan kenar pikselleri (`hand_unresolved_cells`) `NaN` olarak açıkça raporlanır; tam havza memba tamponu genişletildiğinde kenar etkisi azalır. HAND çıktısı doğrulanmış su derinliği haritası değildir.
