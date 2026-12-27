# AFET360 — AVALANCHE-5R Kaynak Bütçesi ve AV-4R Bellek Optimizasyonu QA Raporu

**Tarih:** 27 Aralık 2026 · **Kapsam:** AV-4R Residual QA (`av4r.v2r_memopt`) + AV-5R (`av5r.v2r`)

## 1. AV-4R Residual QA: Peak OS RSS Düzeltmesi (`2.071,72 MiB → 747,34 MiB`)

AV-4R (`av4r.v2r`, PR #48) çalışmasında ölçülen Peak OS RSS değeri **`2.071,72 MiB`** ile önceden belirlenen **`2.048 MiB`** sınırını aştığından `PASS` sayılamamıştır. PR #48 geçmişi değiştirilmeden, PR #49 üzerinde eklemeli düzeltme olarak `scripts/avalanche_av4_pipeline.py` optimize edilmiştir:

- **Yapılan optimizasyonlar:**
  1. `rasterio.Env(GDAL_CACHEMAX=64)` ile GDAL blok önbelleği `64 MiB` ile sınırlandırıldı (varsayılan sistem RAM %5 önbellek büyümesi engellendi).
  2. Raster şerit işleme yüksekliği `strip_h = 600` → `256` piksele indirildi (aynı 30 m DEM ve 10 m WorldCover native çözünürlüğü korundu).
  3. ERA5-Land yüklemesi sonrası geçici 3B küpler (`sd`, `swe_mm`, `jfm_cube`, `djf_cube`) ile şerit/pafta sonu geçici tamponlar açıkça serbest bırakıldı ve `gc.collect()` çağrıldı.
- **Önce / Sonra Doğrulama (Aynı 19 DEM Paftası, Sıfır Çözünürlük Kaybı):**

| Gösterge | AV-4R (`av4r.v2r`) | AV-4R Residual QA (`av4r.v2r_memopt`) | Sonuç |
| --- | ---: | ---: | --- |
| **Peak OS RSS (MiB)** | `2.071,72` (`> 2.048`) | **`747,34`** (`<= 2.048`, `-63,93%`) | **`PASS`** |
| Değerlendirilen DEM Paftası | `19` | **`19`** | Birebir |
| Ulusal Tam Fiziksel Destek (`km²` / `%`) | `112.953,982` (`%14,48`) | **`112.953,982`** (`%14,48`) | Birebir |
| Ulusal Senaryo E PRA (`km²`) | `18.760,008` | **`18.760,008`** | Birebir |
| 6 Pilot PRA Poligon Sayısı / İç Delik | `643` / `2.602` | **`643`** / **`2.602`** | Birebir |
| 6 Pilot Planimetrik / Geodezik Alan (`km²`) | `233,3004` / `233,3564` | **`233,3004`** / **`233,3564`** | Birebir |
| 36 Pilot Artifact (30 GeoTIFF + 6 GeoJSON) SHA-256 | Referans | **`36/36` Birebir Aynı SHA-256** | Bit-birebir |
| Yeni Özet Artifact SHA-256 (`av4r_pra_susceptibility_summary.json`) | `5dbc896b...` | **`2033193144294eb81b12c2aea8215bb3fda8c9a139dc6ca3c767f58a29b80149`** | Yeni revizyon |
| Çalışma Süresi (`s`) / Yeni Disk (`MiB`) | — / `13,70` | **`950,31 s`** / **`13,70 MiB`** | `PASS` |

## 2. AV-5R Kaynak Bütçesi Doğrulaması

| Kaynak | Bütçe Sınırı | AV-5R Gerçek Ölçüm | Durum |
| --- | --- | --- | --- |
| Yeni dış veri transferi | `<= 10 MiB` (tekrar indirme hedefi `0 B`) | **`0 B`** | **`PASS`** |
| Peak OS RSS (AV-5R pipeline) | `<= 2.048 MiB` | **`175,79 MiB`** | **`PASS`** |
| Peak OS RSS (AV-4R residual QA) | `<= 2.048 MiB` | **`747,34 MiB`** | **`PASS`** |
| Çalışma süresi (AV-5R pipeline) | — | **`27,19 s`** | **`PASS`** |
| CPU / Thread / TLS | CPU-only, `<= 2` thread, TLS açık | CPU-only, `2` thread, TLS açık | **`PASS`** |
| Yerel İzole PostGIS Import | Docker açıksa çalıştır | Yerel Docker daemon kapalı → **`NOT_RUN`** | `NOT_RUN` |
