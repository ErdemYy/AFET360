# AFET360 — Wildfire Özellik Mühendisliği ve Mekânsal Hizalama (`WILDFIRE_FEATURE_ENGINEERING`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/engineering.py`](../../apps/api/afet360_api/wildfire_ml/engineering.py)

## 1. ERA5 vs. CDS ERA5-Land Kesin Ayrımı

- Open-Meteo ERA5 (`0.25°`, `~28 km`) ile Copernicus CDS ERA5-Land (`0.1°`, `~9 km`) asla aynı zaman serisinde birleştirilmez (`assert_distinct_meteorology_series` → `SeriesMixingError`).
- Doğrulanmamış DEM lapse-rate sıcaklık düzeltmesi yasaklanmıştır.
- **ERA5-Land 00:00→01:00 UTC Birikim Sıfırlama (`deaccumulate_era5_land_series`):** `tp` (`m → mm`) ve `ssrd` (`J/m² → W/m²`) saatlik de-accumulation işleminde `01:00 UTC` günlük sıfırlaması işlenir; sıfırlama dışındaki negatif farklar **asla sessizce sıfıra kırpılmaz**, `MissingReason.INVALID_MEASUREMENT` olarak işaretlenir.

## 2. NOAA GFS 0.25° Tahmin Hazırlığı

- `validate_gfs_lead_alignment`: `00Z` koşumu `f012/f030/f054/f078` lead sözleşmelerini denetler.
- Tek bir anlık lead'in `24/48/72` saatlik outcome penceresi ortalaması gibi kullanılması yasaktır.
- `APCP` birikim aralıklarının tamlığı doğrulanır; eksik aralık varsa `apcp_complete = False`.
- S3 `Last-Modified` tek başına tarihsel erişilebilirlik kanıtı değildir (`strict_as_of_eligible = False`).

## 3. NASA VNP13A1 v002 Bitki Örtüsü (NDVI/EVI)

- Çift fill değerleri (`-15000`, `-13000`) reddedilir (`MissingReason.FILL_VALUE_REJECTED`).
- VIIRS v002 QA rank eşlemesi korunur: `rank 8 = snow_ice`, `rank 9 = cloud`, `water = -4`, kabul edilen `0..4`.
- Bulutlu veya fill-reddedilmiş hücrelere **asla `NDVI = 0` atanmaz**; `None` + açık `MissingReason.CLOUD_CONTAMINATION` döndürülür.

## 4. Topografya (Dairesel İstatistikler) ve WorldCover 2021

- **Aspect:** `compute_circular_aspect_stats`, `0°/360°` süreksizliğini korumak için `northness = mean(cos(aspect))`, `eastness = mean(sin(aspect))` ve `atan2` dairesel ortalaması kullanır; doğrudan aritmetik derece ortalaması yasaktır. Copernicus GLO-30'un `2011–2015 DSM` olduğu korunur.
- **WorldCover 2021:** Resmi kodlar (`10..100`) doğrulanır, statik `2021` proxy (`published_at = 2022-10-01Z`) olduğu kaydedilir ve kategorik sınıflara sürekli (bilinear/area-mean) interpolasyon uygulanması `SpatialAlignmentRecord` doğrulayıcısıyla reddedilir.
- **Kaba→İnce Hizalama Uyarısı:** `0.25°` meteorolojinin `5 km` grid'e hizalanmasında `downscaling_warning` eklenir; yeni bağımsız ölçüm çözünürlüğü üretilmiş gibi davranılmaz.

## 5. Eksik Veri ve Yalnız-Eğitim İmputasyon Sözleşmesi

- 10 ayrı `MissingReason` saklanır; eksik değerler sorgulamadan `0` ile doldurulmaz.
- `TrainingOnlyImputer.fit()` yalnızca `split == "TRAIN"` satırlarını kabul eder; `VALIDATION` veya `TEST` satırı verilirse `PreprocessingLeakageError` fırlatır.
