# AFET360 DROUGHT-1 — Native Grid ve Alan-Korunumlu Crosswalk Raporu

**Kod Referansı:** `apps/api/afet360_api/drought/national_data.py` (`build_era5_land_native_grid_cells`, `compute_area_conserving_crosswalk`)

## 1. ERA5-Land Native `0,10°` Türkiye Grid Özeti
- **Grid ID:** `era5_land_native_0p10_v1` (`EPSG:4326`, deterministik hücre kimliği `era5l_r{row:03d}_c{col:03d}`)
- **BBOX Hücre Sayısı (`71 × 196`):** `13.916`
- **Türkiye Sınırıyla Kesişen Hücre Sayısı:** **`8.613`**
- **Geçerli Kara Maskeli Hücre Sayısı:** **`8.258`** (`355` kıyı/deniz maskeli kenar hücresi ayrı etiketli)
- **Not:** Raster BBOX boyutu ülke kapsaması olarak raporlanmaz; yeniden örnekleme gerçek çözünürlük artışı sağlamaz.

## 2. Alan-Korunumlu Crosswalk Sonuçları (WGS84 Jeodezik `km²`)

| Crosswalk | Hedef Varlık | Bağlantı Sayısı | Hedef Toplam Alan (`km²`) | Kapsanan Alan (`km²`) | Kapsanmayan (`km²`) | Kapsama Oranı |
|---|---:|---:|---:|---:|---:|---:|
| `ERA5-Land 0,10° → 81 İl (ADM1_81)` | `81` | **`10.998`** | `780.043,46` | `780.043,25` | `0,21` | **`1,0000`** |
| `ERA5-Land 0,10° → HydroBASINS EU L6 (HYBAS_L6)` | `115` | **`11.391`** | `780.018,82` | `780.018,78` | `0,03` | **`1,0000`** |

- İç içe HydroBASINS seviyeleri (`target_level_tag`) ayrı tutulur; çift alan sayımı engellenmiştir.
