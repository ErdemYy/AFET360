# AFET360 — AVALANCHE-5 Saatlik Rüzgâr Hızı ve Yönü Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yöntem ve Fiziksel Sınırlar

- Saatlik `u10` ve `v10` bileşenlerinden doğrudan saatlik rüzgâr hızı (`hypot(u10, v10)`) ve meteorolojik esiş yönü (`wind-from`, derece) hesaplanmıştır (`derived_from_daily_mean_uv = false`).
- Sakin (`< 0,5 m/s`) saatlerde sahte yön üretilmez (`wind_dir_from_deg = NULL`, `is_calm = true`).
- Dairesel ortalama yön ve yön değişkenliği (`1 - R`) yalnızca sakin olmayan saatlerden hesaplanmıştır.
- **`grid_wind_is_not_local_slope_wind = true`:** `0,1°` (~9 km) ERA5-Land grid rüzgârı dağ sırtı/yamacındaki yerel hızlanma ve türbülanslı rüzgârı temsil etmez (bu nedenle pik saatlik hızlar 2,1–5,6 m/s bandındadır).

## 2. Pilot × Epizot Maksimum Saatlik Rüzgâr Hızı ve Dairesel Ortalama Yön

| Pilot | `2020-02` Maks (m/s) / Yön (°) | `2022-03` Maks (m/s) / Yön (°) | `2024-02` Maks (m/s) / Yön (°) |
| --- | --- | --- | --- |
| `van_bahcesaray` | 3,287 / 189,69° | 2,230 / 166,84° | 2,278 / 162,92° |
| `bayburt_uzengili` | 4,618 / 198,26° | 3,845 / 356,13° | 4,133 / 167,24° |
| `rize_kackar` | 3,160 / 213,42° | 2,149 / 329,56° | 2,825 / 198,38° |
| `erzurum_palandoken` | 5,283 / 239,26° | 4,369 / 30,04° | **5,647 / 217,89°** |
| `hakkari_cilo` | 2,389 / 211,85° | 2,664 / 164,07° | 2,115 / 259,96° |
| `toroslar_aladaglar` | 5,243 / 218,89° | 4,062 / 320,30° | 2,968 / 194,24° |
