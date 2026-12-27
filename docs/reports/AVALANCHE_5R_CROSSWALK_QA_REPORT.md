# AFET360 — AVALANCHE-5R PRA–Meteorolojik Grid Crosswalk QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av5r.v2r` · **Yöntem:** `av5r.dynamic_triggers.v2`

## 1. Düzeltilen AV-5 Crosswalk Kusurları

- **Gerçek pilot sınırları:** Yalnız DEM `tile_id` eşleştirmesi ve manuel yaklaşık `PILOT_CENTERS_LATLON` kaldırıldı; `PILOT_REGIONS` gerçek coğrafi sınırları kullanıldı.
- **Fail-closed sınır koruması:** Bilinmeyen pilotun grid ortasına düşürülmesi ve NetCDF bbox dışındaki koordinatların en yakın hücreye sessizce eşlenmesi yasaklandı (`_select_native_cell_strict` hata fırlatır).
- **Tüm kesişen native `0,1°` hücreler:** Her pilot için tek hücre yerine tüm kesişen native `0,1°` ERA5-Land hücreleri ile kesin WGS84 geodezik alan kesişimi hesaplandı.
- **Sıfır alanlı sınır teması reddi:** `inter.area <= 0` veya geodezik alanı `<= 0 m²` olan nokta/çizgi temasları alan ilişkisi sayılmaz (`zero_area_boundary_touches_rejected = 0`).
- **Tam artifact:** 50 kayıtlık örnek kesmesi kaldırıldı; tüm `2.169` ilişki `av5r_full_pra_weather_crosswalk.json` (SHA-256: `bdb845a4d1748b21736fa2fa8f86194685f6b1a556b8f10e37eb2e5ccfd8a8cf`) içine tam olarak kaydedildi.
- **Çözünürlük beyanı:** `is_downscaling_model = false`, `native_resolution_preserved = true` (`0,1°` ≈ 9 km).

## 2. Ayrı Raporlanan Crosswalk Muhasebesi

| Metrik | AV-5 (`av5.v1`) | AV-5R (`av5r.v2r`) |
| --- | ---: | ---: |
| Benzersiz PRA Poligon Sayısı (`unique_pra_count`) | Kısmi (Bayburt = `0`) | **`643`** (`643/643`, `%100`) |
| Benzersiz Meteorolojik Grid Hücresi (`unique_meteo_cell_count`) | `6` (tek hücre/pilot) | **`26`** (native `0,1°` hücre) |
| Benzersiz Mekânsal İlişki (`unique_spatial_link_count`) | `176` | **`723`** |
| Epizotlarla Genişletilmiş İlişki (`episode_expanded_link_count`) | `528` (50 satır örnek) | **`2.169`** (tam artifact) |
| Toplam Pilot PRA Alanı (`km²`) | Raporlanmadı | **`232,8547 km²`** (`232.854.658,64 m²`) |
| Gerçek Kapsanan PRA Alanı (`km²`) | Raporlanmadı | **`232,8546 km²`** (`232.854.638,18 m²`) |
| Eksik Meteorolojik Destek Alanı (`m²`) | Raporlanmadı | **`20,47 m²`** (`0,0000 km²`, sayısal sınır yuvarlaması) |

## 3. Pilot Bazında Crosswalk Dağılımı

| Pilot | Benzersiz PRA | Native `0,1°` Hücre | Benzersiz İlişki | Kapsanan Alan (`km²`) | Eksik Destek (`m²`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `bayburt_uzengili` | `196` | `4` | `212` | `26,1308` | `0,02` |
| `erzurum_palandoken` | `139` | `4` | `157` | `11,9484` | `0,03` |
| `hakkari_cilo` | `25` | `4` | `34` | `32,9116` | `0,01` |
| `rize_kackar` | `52` | `4` | `57` | `55,3433` | `2,41` |
| `toroslar_aladaglar` | `81` | `4` | `90` | `48,2603` | `1,71` |
| `van_bahcesaray` | `150` | `6` | `173` | `58,2603` | `16,29` |
| **Toplam** | **`643`** | **`26`** | **`723`** | **`232,8546`** | **`20,47`** |
