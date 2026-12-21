# DROUGHT-2R — Final Bilimsel ve Teknik Sözleşme QA Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Branch / PR:** `antigravity/drought-dr2-meteorological-drought` (PR #34)

## 1. API Revision Bütünlüğü (`routes.py`)
- `_apply_dr2_revision_filters()` eklendi ve `/meteorological/spi`, `/spi/timeseries`, `/episodes`, `/provinces`, `/basins` (ve ilgili özet endpoint'leri) varsayılan olarak:
  - Yalnızca aktif **`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`** revision'ını sorgular (V2 boşsa V1'e sessiz fallback yapmaz).
  - Yalnızca `is_synthetic = FALSE` gerçek kayıtları döner (`include_synthetic=true` ile açıkça istenmedikçe sentetik fixture kayıtları karışmaz).
  - Superseded `V1` revision'ı yalnız açık `baseline_id=ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` seçimiyle erişilebilir (`is_superseded_revision=true` bayrağıyla).
  - `COUNT(*)` ve satır sorguları birebir aynı `WHERE` koşulunu paylaşır; `aggregation_approach` filtresi desteklenir.
- Mevcut **53** salt okunur GET endpoint sözleşmesi kırılmadan korundu.

## 2. Provider Incident Guard Sertleştirmesi (`source_issues.py`)
- `RepairEvidenceRecord` eklendi: onarım uygunluğu artık yalnız tarihin `repaired_ym` kümesinde bulunmasına değil; `provider`, `dataset_id`, `product_type == monthly_averaged_reanalysis_by_hour_of_day`, `variable_id`, `ym`, `time_utc == 00:00`, 64-hex `sha256_hex`, `canonical_manifest_id`, 64-hex `grid_fingerprint`, `qa_result == PASS` ve `source_revision` kanıtlarına bağlıdır.
- Bilinmeyen `product_type` (`UNKNOWN_PRODUCT_TYPE_BLOCKED`) veya bilinmeyen değişken takma adı (`UNKNOWN_VARIABLE_ALIAS_BLOCKED`) ile muhafız atlatılamaz; mükerrer onarım ayı `ValueError` ile reddedilir.

## 3. CF NetCDF Okuyucu ve Doküman UTF-8 Bütünlüğü
- `_read_verified_nc_tp()` CF zaman birimi (`seconds since 1970-01-01`), takvim (`proleptic_gregorian`/`gregorian`/`standard`), `missing_value`, 3B şekil ve koordinat monotonluğu denetimleriyle genişletildi.
- `docs/drought/*.md`, `PROJECT_STATUS.md` ve `AGENT_HANDOFF.md` UTF-8 bütünlüğü doğrulandı; `DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md` eski V1 referansları V2 ile güncellendi.
