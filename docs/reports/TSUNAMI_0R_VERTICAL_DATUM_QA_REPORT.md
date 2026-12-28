# AFET360 — TSUNAMI-0R Dikey Datum Sözleşmesi QA Raporu (`TSUNAMI_0R_VERTICAL_DATUM_QA_REPORT.md`)

**Sözleşme Sürümü:** `ts0r.contracts.v2` (`apps/api/afet360_api/tsunami/contracts.py`)  
**Migration:** `ts_0002_ts0r_hardening` (`tsunami.tsunami_vertical_datum_transformations`)

## 1. Kapatılan Kritik Bilimsel Açıklar

1. **Boolean Kısayolunun Kaldırılması:** `validate_vertical_datum_compatibility(..., explicit_datum_transformation_applied=True)` çağrısı artık tek başına uyumluluk kanıtı değildir ve doğrudan `VERTICAL_DATUM_RECONCILIATION_REQUIRED` hatası yükseltir.
2. **12 Alanlı Dönüşüm Kanıtı (`VerticalDatumTransformationEvidence`):** Farklı datumlar veya farklı yerel referans yüzeyleri arasında uyumluluk yalnızca aşağıdaki 12 alanın tamamı dolu, `transformation_artifact_sha256` 64 haneli geçerli SHA-256, belirsizlik sonlu/negatif-olmayan ve `verification_status == "VERIFIED"` olduğunda kabul edilir:
   - `source_vertical_datum`, `target_vertical_datum`, `datum_realization`, `reference_epoch`, `geographical_applicability`, `transformation_method`, `transformation_authority`, `transformation_grid_or_model_version`, `transformation_artifact_sha256`, `estimated_transformation_uncertainty_m`, `verification_status`, `provenance`.
3. **Aynı Genel Datum Adlı Farklı Yerel Yüzeyler:**
   - `LOCAL_TIDE_GAUGE_ZERO` ve `RELATIVE_LOCAL_GROUND` için her iki tarafın da aynı boş-olmayan `realization` (istasyon/röper) ve uyumlu `epoch` değerini taşıması zorunludur; aksi hâlde `VERTICAL_DATUM_RECONCILIATION_REQUIRED` üretilir.
   - `MEAN_SEA_LEVEL_MSL`, `CHART_DATUM_LAT`, `EGM2008_ORTHOMETRIC`, `WGS84_ELLIPSOIDAL` ve `TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99` hiçbir koşulda birbirine eşitlenmez; aynı genel datum adında dahi farklı `realization` veya `epoch` otomatik uyumlu sayılmaz.
4. **Varsayılan MSL Atamasının Kaldırılması:** `TsunamiUncertaintyMetadata.vertical_datum` varsayılanı `"UNKNOWN"` yapılmıştır; `UNKNOWN` ve `UNVERIFIED` datumlar hiçbir karşılaştırmada uyumlu dönmez (`VERTICAL_DATUM_RECONCILIATION_REQUIRED`).
5. **İşaret ve Büyüklük Ayrımı (`validate_vertical_quantity_sign_convention`):**
   - `UNSIGNED_WATER_DEPTH` (`>= 0.0`),
   - `SIGNED_BATHYMETRIC_ELEVATION` (su altında `<= 0.0`),
   - `DATUM_RELATIVE_WATER_LEVEL` (negatif anomali ve dalga çekilmesi korunur).
