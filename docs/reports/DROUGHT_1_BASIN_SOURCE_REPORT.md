# AFET360 DROUGHT-1 — Resmî Havza ve HydroBASINS Kaynak Raporu

## 1. Resmî 25 Türkiye Havzası (SYGM / Tarım ve Orman Bakanlığı)

- `apps/api/afet360_api/drought/national_data.py` içindeki `TURKIYE_OFFICIAL_25_BASINS` kaydı 25 resmî havzanın (Meriç–Ergene'den Van Gölü'ne) kimlik ve adını kataloglar.
- **Erişim ve Lisans Durumu:** Resmî SYGM/DSİ havza sınır poligonları için açık lisanslı, doğrudan programatik yeniden dağıtılabilir bir kamu API'si bulunmadığından durum `BLOCKED_PERMISSION_REQUIRED` / `GEOMETRY_NOT_PUBLICLY_DOWNLOADABLE` olarak kaydedilmiştir.
- **Bilimsel Kural:** 25 isimden **kesinlikle sahte havza poligonu üretilmemiştir** (`synthetic_basin_polygons_fabricated=false`).

## 2. HydroBASINS v1.c (WWF / HydroSHEDS)

- **Ürün:** `hybas_eu_lev06_v1c.zip` (Lehner & Grill 2013, HydroBASINS v1.c, `EPSG:4326`).
- **Lisans:** Akademik ve ticari olmayan araştırma için ücretsiz; ticari kullanım ayrı izin gerektirir (`NON_COMMERCIAL_FREE_VERIFIED`).
- **Resmî Havza Ayrımı:** HydroBASINS Seviye 6 (`115` poligon) doğrudan "25 Resmî Türkiye Havzası" olarak adlandırılmaz (`basin_source_type = 'HYDROBASINS_RESEARCH'`, `hydrobasins_is_not_official_25_sygm = true`).
- **Topoloji ve Korunan Alanlar:** Her poligon için `HYBAS_ID`, `MAIN_BAS`, `NEXT_DOWN`, `ENDO`, `full_area_km2`, `turkiye_area_km2`, `turkiye_coverage_fraction`, `is_transboundary`, `original_geom_sha256` ve `repaired_geom_sha256` muhafaza edilir.
- **İç İçe Seviye Koruması:** Seviye 6 ile Seviye 8 asla aynı aggregation içinde toplanmaz (`target_level_tag` ayrımı zorunludur).
