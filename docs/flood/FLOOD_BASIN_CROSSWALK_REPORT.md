# AFET360 — İdari İl ve Hidrolojik Havza Crosswalk Raporu (FL-1)

**Tarih:** 14 Aralık 2026  
**Yöntem:** `EPSG:3035` (ETRS89 / LAEA Europe) eşit-alan projeksiyonu üzerinde deterministik çoktan-çoğa (many-to-many) poligon kesişimi (`compute_spatial_crosswalk`).

## Ölçülen Gerçek Sonuçlar (`81 İl ↔ HydroBASINS Seviye 6`)
- **Toplam Kesişim Bağlantısı:** **`438`**
- **Geçerli Örtüşme (`>= 0,25 km²`):** **`433`**
- **Sınır/Kıyı Sliver Bağlantısı (`< 0,25 km²`):** **`5`** (`sliver_flag = true` ile açıkça işaretli)
- **Yetki Statüsü:** `APPROXIMATE_CROSSWALK`
- **Normalizasyon Kuralı:** Bir il birden fazla havzayla, bir havza birden fazla ille kesişir. Kıyı veya sınır uyumsuzluklarında kapsam oranları sessizce `%100`'e zorlanmamıştır; ham `source_area_fraction` ve `target_area_fraction` değerleri korunmuştur.
- **API Erişimi:** `GET /api/v1/flood/geography/crosswalk?province_code=...&hybas_id=...&exclude_slivers=true`
