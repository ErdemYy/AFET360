# AFET360 — AVALANCHE-1R Gerçek Raster Artifact Kapsamı Raporu (`AVALANCHE_1R_RASTER_ARTIFACT_COVERAGE_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-1R` · **Özet SHA-256:** `d57cce1de4cbaeb2fc53e7fcd9e59bb58aadb33d01e4ec982bc0429d401eeb9e`

---

## 1. Kalıcı Raster vs Özet-Yalnız Pafta Ayrımı

AV-1 ilk sürümünde yalnızca 1 referans pafta (`N38E042`, `7` katman) kalıcı GeoTIFF olarak yazılmış, kalan 18 pafta yalnızca özet istatistik olarak hesaplanmıştı. AV-1R'de bu ayrım şeffaf olarak ayrıştırılmış ve 5 GiB yerel disk bütçesi içinde **11 öncelikli Doğu Anadolu ve Doğu Karadeniz dağlık paftasının** tamamı için `7` türetilmiş fiziksel katman kalıcı GeoTIFF olarak üretilmiştir:

| Kapsam Metriği | AV-1 (Önce) | AV-1R (Sonra) | Açıklama |
| --- | --- | --- | --- |
| `evaluated_tile_count` | `19` | `19` | Sayısal türetimleri ve il kesişimleri değerlendirilen toplam DEM paftası |
| `persisted_derivative_tile_count` | `1` (`N38E042`) | `11` | Diskte kalıcı 7 katmanlı GeoTIFF türetimi bulunan öncelikli dağlık paftalar |
| `persisted_derivative_layer_count` | `7` | `77` | `11 pafta × 7 katman` (`slope`, `aspect`, `profile_curv`, `plan_curv`, `tri`, `local_relief`, `validity_mask`) |
| `summary_only_tile_count` | `18` | `8` | Yalnızca sayısal özet üretilen ve `reproducible_processing_manifest` ile kayıtlı paftalar |
| `renderable_raster_tile_count` | `0` | `0` | Web karo/tiler servisi kurulmadığından doğrudan render edilebilir harita karosu `0` |

> [!IMPORTANT]
> **`512×512` Boyut Açıklaması:** GeoTIFF profillerindeki `512×512` değeri rasterın mekânsal piksel boyutu değildir; GeoTIFF iç döşeme blok boyutudur (`blockxsize=512, blockysize=512`, `tiled=True`, `compress=DEFLATE`). Her bir türetilmiş rasterın gerçek boyutu **`3600×3600` piksel** (`EPSG:4326`, `1 arcsec ≈ 30 m`) olarak korunmuştur.

## 2. Kalıcı Olarak Üretilen 11 Öncelikli Dağlık Pafta (`77` GeoTIFF, `2.189,01 MiB`)

Aşağıdaki 11 pafta için 7'şer katman `.local/research/avalanche/av1/processed/v1r/` altında kalıcı olarak oluşturulmuş ve **`77/77` dosyanın gerçek on-disk SHA-256 özeti** doğrulanmıştır (`verify_artifact_manifest_hashes() -> 77/77 PASS`):

- **Doğu Anadolu Yüksek Dağlık Kuşak:** `N37E043` (Hakkâri/Cilo), `N37E044` (Hakkâri/Yüksekova), `N38E042` (Van/Bahçesaray/Bitlis), `N38E043` (Van/Çatak/Gürpınar), `N39E040` (Bingöl/Tunceli/Erzurum), `N39E041` (Erzurum/Palandöken/Muş), `N39E042` (Ağrı/Erzurum/Van kuzeyi)
- **Doğu Karadeniz / Kaçkarlar Kuşağı:** `N40E040` (Bayburt/Üzengili/Trabzon/Gümüşhane), `N40E041` (Rize/Erzurum/İspir), `N41E040` (Rize/Trabzon kıyı-dağ), `N41E041` (Rize/Artvin/Kaçkarlar)

Her kalıcı artifact manifest kaydı şu alanları içerir: `artifact_id`, `tile_id`, `layer_name`, `source_id`, `source_revision` (`copernicus_dem_glo30_public_2024`), `input_manifest_sha256`, `processing_method_version` (`av1r.terrain_engine.horn1981_zt1987_riley1999.v2`), `output_sha256`, `file_bytes`, `raster_shape` (`[3600, 3600]`), `geotiff_block_size` (`[512, 512]`), `native_crs` (`EPSG:4326`), `native_resolution` (`1 arcsec (~30 m)`), `nodata` (`0` veya `NaN`) ve `valid_coverage`.

## 3. Özet-Yalnız 8 Pafta (`reproducible_processing_manifest`)

5 GiB disk bütçesini aşmamak için aşağıdaki 8 pafta kalıcı GeoTIFF olarak diske yazılmamış, tam üretilmiş gibi gösterilmemiş ve girdi DEM SHA-256 + yöntem sürümüyle `reproducible_processing_manifest` içine kaydedilmiştir:
`N36E027`, `N36E028`, `N36E029`, `N37E027`, `N37E028`, `N37E029` (Muğla yeniden kullanım), `N37E035` (Toroslar/Aladağlar), `N38E041` (Bitlis/Diyarbakır/Muş batısı). İhtiyaç halinde AV-4/AV-6'da aynı pipeline ile bit-birebir yeniden üretilebilir.
