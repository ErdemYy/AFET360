# AFET360 — Harita ve Mekânsal Servis Katman Sözleşmesi (Codex FL-9 Hazırlığı)

**Tarih:** 14 Aralık 2026  
**Uç Nokta:** `GET /api/v1/flood/map/layers` *(FL-1'de frontend görselleştirmesi başlatılmamıştır)*

| Katman ID | Geometri | Sunum Modu | Yakınlaştırma | Doğal Çözünürlük | Gösterim Politikası | Lisans |
| --- | --- | --- | --- | --- | --- | --- |
| `flood-provinces-81` | `MultiPolygon` | Sadeleştirilmiş GeoJSON / MVT | `z4–z12` | Vektör (`geoBoundaries TUR ADM1`) | Kaynak geometri bozulmaz, `EPSG:3857` gösterim | CC BY-SA 2.0 |
| `flood-hydrobasins-l6` | `MultiPolygon` | MVT / TileJSON | `z4–z11` | 15s (~500 m) | Sınır aşan memba görünür; SYGM yaklaşık crosswalk etiketi | HydroSHEDS Akademik |
| `flood-hydrorivers-v10` | `MultiLineString` | MVT / TileJSON | `z5–z14` | 15s (~500 m) | `z5–7: Strahler>=4`, `z8–10: >=3`, `z11+: tümü` (tek sınırsız GeoJSON yasak) | HydroSHEDS Akademik |
| `flood-pilot-terrain-hand` | `Raster (COG)` | COG karo / nokta örnekleme (4 pilot) | `z8–z15` | 30 m (`GLO-30 DSM`) | "Arazi göstergesi — taşkın derinliği değil" kalıcı lejand notu | Copernicus DEM |
