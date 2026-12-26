# AFET360 — AVALANCHE-1R Arazi Bilimsel QA Raporu (`AVALANCHE_1R_TERRAIN_SCIENTIFIC_QA_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-1R` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Yöntem Sürümü:** `av1r.terrain_engine.horn1981_zt1987_riley1999.v2`  
**Değişmez Bilimsel Statüler:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_avalanche_warning=false` · `operational_avalanche_forecast=false` · `forecast_active=false` · `is_calibrated_probability=false` · `background_downloader_active=false` · `TERRAIN_RESEARCH_CANDIDATE_ONLY`

---

## 1. Yönetici Özeti

AV-1R revizyonu, AV-1 ulusal arazi altyapısında (`PR #45`, taban `d9187dee96059f3e527059576477e343933d40c8`) tespit edilen bilimsel ve teknik eksikleri sıfır yeni dış veri transferi (`0 B <= 10 MiB`), mevcut 19 Copernicus DEM GLO-30 paftasının ve 3 ESA WorldCover 2021 paftasının yeniden işlenmesiyle gidermiştir:

- **Kalıcı Raster Kapsamı:** `evaluated_tile_count = 19`, `persisted_derivative_tile_count = 11` (`77` kalıcı GeoTIFF katmanı, tamamı disk üzerinde SHA-256 doğrulamalı), `summary_only_tile_count = 8` (reproducible processing manifest ile kayıtlı), `renderable_raster_tile_count = 0`. `512×512` ifadesinin raster boyutu (`3600×3600`) değil GeoTIFF iç blok boyutu olduğu açıkça belgelenmiştir.
- **Mekânsal Alan Muhasebesi:** Geodezik DEM kaplaması (`138.738,7536 km²`), geçerli DEM desteği (`138.738,7536 km²`), geçerli türetim desteği (`138.590,6906 km²`), piksel-merkez rasterizasyon yaklaşımı (`138.735,4588 km²`, fark `-3,2948 km²`) ve değerlendirilmemiş alan (`641.304,7084 km²`) birbirinden ayrılmış; 81 il ve ulusal düzeyde 4 temel eşitsizlik/eşitlik (`valid_derivative <= valid_dem <= dem_covered`, `candidate <= valid_derivative`, `assessed + unassessed = target`) doğrulanmıştır.
- **Sayısal QA:** `mean_slope`, `mean_tri` ve `mean_local_relief` pay ve paydaları aynı geçerli iç piksel maskesine (`p_vint`) sabitlenmiş; boş örneklemde `0.0` yerine `NULL`, düz yüzeyde tanımsız yönlü eğrilik (`p² <= 1e-12`) için `0.0` yerine `NaN/NULL` üretilmiş; pafta kantilleri `EXACT_FULL_TILE_FINITE_INTERIOR` yöntemiyle tam raster üzerinden hesaplanmıştır (`12/12` sentetik analitik test PASS).
- **Pafta Sınırı (Seam) QA:** 21 komşu pafta çifti `AREA_OR_POINT=Point`, piksel ızgara hizalaması (`21/21` hizalı, `0` ortak/mükerrer piksel, `0` sınır nodata) ve pafta-içi komşu gradyan kıyasıyla incelenmiştir (`19 CONSISTENT_WITH_LOCAL_ADJACENT_GRADIENT`, `2 ELEVATED_SEAM_STEP_REQUIRES_REVIEW`). `N37E043_E_N37E044` çiftindeki `78,045 m` farkı varsayımla değil, Cilo–Sat sarp kaya profiliyle (`[3614.86, 3660.93, 3738.97, 3796.59] m`, `24,563 m` merkez aralığı, pafta-içi maksimum `79,786 m` > `78,045 m`, oran `0,978`) kanıtlanarak sınıflandırılmıştır.
- **WorldCover 10 m QA:** 3 tam `3°×3°` GeoTIFF paftası üzerinde `4096×4096` pencereli **native 10 m** sayım yapılmış (`2.221.837.422` geçerli piksel, `0` nodata, `0` allowlist dışı kod), Rize pilotunda native 10 m ile AV-1 30 m örneklemesi arasındaki maksimum sınıf farkı `0,0589%` ölçülmüş, 5 DR-5 `.npz` pilotunun il analizine dahil edilmediği ve gerçek kesişen il sayısının `21` olduğu doğrulanmıştır.
- **Dağlık Araştırma Grupları:** 4 dağlık bölge grubunun il poligonları toplamına dayandığı doğrulanmış ve `ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP` (`is_physical_mountain_polygon = false`, `research_priority_is_risk_or_susceptibility = false`) olarak etiketlenmiştir.
- **İzole DB Import:** `scripts/avalanche_av1_import_isolated.py` artifact SHA-256 ön doğrulaması, gerçek `region_en`, gerçek `turkey_intersection_km2` ve `avalanche_province_tile_crosswalk` aktarımı ile sertleştirilmiştir. Yerel ortamda Docker daemon kapalı olduğu için yerel canlı Docker DB çalıştırması `NOT_RUN_DOCKER_DAEMON_UNAVAILABLE` olarak bırakılmış; gerçek PostGIS migration/recovery/security doğrulaması GitHub Actions Full CI üzerinden yürütülmüştür.

## 2. Kaynak ve Donanım Bütçesi Gerçekleşmeleri

| Metrik | AV-1R Bütçe Sınırı | Gerçekleşen Değer | Durum |
| --- | --- | --- | --- |
| Yeni dış veri transferi (AV-1R) | `<= 10 MiB` | `0 B` (`0,00 MiB`) | `PASS` |
| Mevcut 19 DEM paftası yeniden indirme | `0` | `0` | `PASS` |
| Yeni yerel disk (toplam `av1/`) | `<= 5 GiB` (`5.120 MiB`) | `2.993,16 MiB` (`2,92 GiB`) | `PASS` |
| Peak OS RSS | `<= 2 GiB` (`2.048 MiB`) | `1.663,57 MiB` | `PASS` |
| CPU-only thread sınırı | `<= 2 thread` | `2` (`OMP/OPENBLAS/GDAL=2`) | `PASS` |
| İşlem süresi | — | `560,41 s` (`9 dk 28 sn`) | `RECORDED` |
