# AFET360 — MET-1 Türkiye Ulusal Coğrafya, Grid ve Crosswalk Raporu

**Tarih:** 2026-12-16 · **Dal:** `antigravity/meteorology-met1-national-infrastructure`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`)

## 1. 81 İl İdari Referans Sicili (Salt Okunur Yeniden Kullanım)
- **Kaynak Artefakt:** `geoBoundaries-TUR-ADM1.geojson` (mevcut AFET360 Flood/Landslide yerel arşivinden salt okunur yeniden kullanıldı; yeniden indirme = `0 B`).
- **SHA-256 Doğrulaması:** `7f2bd35a9229932f484e1fd4a630073b502a2342b7037ed48c78efa95111f938` (`PASS`).
- **Kapsam:** **81 il**, toplam WGS84 geodezik alan **`780.043,46 km²`**, 7 coğrafi bölge (meteorolojik olarak 7 homojen iklim bölgesi değildir), il bazlı `geometry_sha256`, WGS84 bbox, temsil noktası ve `elevation_context_available` (yalnız Muğla DEM pilotu `true`).

## 2. İki Ayrı Ulusal Grid Mimarisi ve LS-1 CRS Karşılaştırması
1. **Native ERA5 `0,25°` Coğrafi Grid (`era5_native_025deg_v1`, `EPSG:4326`):** Türkiye kara sınırıyla kesişen **`1.467` hücre** (`is_native_meteorological_grid=true`, `provisional=false`).
2. **Provisional `10 km` Cross-Hazard Araştırma Grid'i (`tur_research_10km_epsg3035_provisional_v1`, `EPSG:3035` LAEA):** Türkiye kara sınırıyla kesişen **`8.285` hücre** (`100 km²` eşit alan, `provisional=true`, `is_native_meteorological_grid=false`).
   - **LS-1 CRS Hizalaması:** `EPSG:3035` doğuda Hakkâri'de `+%0,0001` alan sapmasıyla eşit alan korur; `EPSG:32635` (UTM 35N) Rize'de `+%3,31` ve Hakkâri'de `+%5,68` bozulma yarattığından tüm Türkiye'ye zorlanmamıştır.
   - **Bilimsel Sınır:** Kaba `0,25°` meteorolojik verinin `10 km` hücreyle kesiştirilmesi yeni bağımsız fiziksel ölçüm üretmez (`resampling_creates_new_measurement=false`).

## 3. Konservatif Alan Kesişimi Crosswalk Sonuçları
- **Native ERA5 `0,25°` → 81 İl:** **`2.403`** kesişim ilişkisi (`mapping_algorithm=CONSERVATIVE_AREA_INTERSECTION`, `is_downscaling_model=false`).
- **Native ERA5 `0,25°` → Provisional `10 km` Grid:** **`18.094`** kesişim ilişkisi (`is_downscaling_model=false`).
- Gelecekteki Flood, Landslide, Wildfire, Drought ve Avalanche modülleri için `CrossHazardGridAdapterContract` (`met1.cross_hazard_grid_adapter.v1`) tanımlanmıştır; diğer afet modüllerinde runtime değişikliği yapılmamıştır.
