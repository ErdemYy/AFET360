# AFET360 — TWI (Topographic Wetness Index) Doğrulama Raporu (FL-1)

**Tarih:** 14 Aralık 2026  
**Formül:** $\text{TWI} = \ln(\alpha / \max(\tan\beta, 10^{-4}))$ (`afet360-flood-terrain-v1.0`).

## 1. Analitik Sentetik Fixture Doğrulaması (`SYNTHETIC_TEST_FIXTURE_ONLY`)
- **Düz Arazi (`test_flat_terrain_twi_clamps_slope_without_inf_or_zero_corruption`):** Sıfır eğimli `11×11` düzlemde tüm `121` hücrede `tan_slope` tabanı (`1e-4`) uygulandı, sıfır `Inf`/`NaN` bozulması, `twi_flat_clamped_cells = 121` açıkça kaydedildi — **PASS**.
- **V-Vadi (`test_v_valley_hand_is_zero_on_channel_and_positive_on_hillslopes`):** Vadi tabanındaki TWI, dik yamaçtaki TWI'dan belirgin biçimde yüksek çıktı — **PASS**.

## 2. Gerçek Pilot Havza TWI Sonuçları (Copernicus DEM GLO-30, 30 m UTM)

| Pilot Havza | TWI Min | TWI Medyan | TWI Maks | Düz-Eğim Tabanlanan Hücre (`tanβ < 1e-4`) | Fiziksel Tutarlılık |
| --- | --- | --- | --- | --- | --- |
| **P1 Batı Karadeniz (Bozkurt/Ezine)** | `2,69` | **`5,96`** | `22,58` | `31.129` *(deniz/kıyı düzlüğü)* | En dik havza → en düşük medyan TWI |
| **P2 Meriç–Ergene (Edirne)** | `4,20` | **`8,01`** | `24,20` | `93` | Geniş taşkın ovası → yüksek TWI |
| **P3 Batı Akdeniz (Antalya Aksu)** | `3,81` | **`8,06`** | `23,00` | `15.696` *(kıyı/deniz)* | Kıyı ovası + vadi birikimi |
| **P4 Seyhan Aşağı (Çukurova Holdout)** | `5,03` | **`9,53`** | `24,28` | `143` | En düz delta ovası → en yüksek medyan TWI |

**Sınırlama:** TWI statik topoğrafik nem birikim göstergesidir; toprak geçirgenliği, kentsel kanalizasyon veya anlık yağış şiddetini temsil etmez.
