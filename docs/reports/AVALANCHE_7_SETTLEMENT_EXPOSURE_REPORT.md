# AFET360 — AVALANCHE-7 Yerleşim Maruziyeti Raporu

**Tarih:** 27 Aralık 2026 · **Ürün Modu:** `EXPOSURE_RESEARCH_OVERLAY_ONLY`

## 1. Yerleşim Temsillerinin Kesin Ayrımı

- **Edinilen Toplam Yerleşim Kaydı:** **`274`**
  - `SETTLEMENT_POINT_REFERENCE` (`place=*` düğümleri): **`116`**
  - `SETTLEMENT_LANDUSE_POLYGON` (`landuse=residential` poligonları): **`158`**
  - İdari sınırlar (`geoBoundaries-TUR-ADM1`) ve nüfus rasterı (`WorldPop 2020 100m`) yerleşim envanterinden ayrı tutulur.
- `point_in_scenario_equals_full_settlement_exposed = false`: bir yerleşim referans noktasının senaryo zarfında bulunması tüm yerleşimin maruz kaldığı anlamına gelmez.

## 2. Dört Senaryo Boyunca Yerleşim Kesişimleri

| Senaryo | Tam İç — Toplam (`Nokta / Poligon`) | Tam İç — Poligon Alanı (`m²`) | Tüm 643 — Toplam (`Nokta / Poligon`) | Tüm 643 — Poligon Alanı (`m²`) |
| --- | ---: | ---: | ---: | ---: |
| `ANGLE_28_RESEARCH` | `3` (`0 / 3`) | `1.282,49` | `4` (`0 / 4`) | `2.997,97` |
| `ANGLE_24_RESEARCH` | `7` (`1 / 6`) | `31.349,93` | `9` (`1 / 8`) | `38.265,42` |
| `ANGLE_20_RESEARCH` | `20` (`1 / 19`) | `55.054,16` | `28` (`3 / 25`) | `87.940,87` |
| `ANGLE_18_RESEARCH` | `27` (`3 / 24`) | `91.313,13` | `35` (`5 / 30`) | `122.616,83` |
