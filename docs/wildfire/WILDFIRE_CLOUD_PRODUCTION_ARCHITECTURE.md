# AFET360 — Bulut Üretim Veri Edinim Mimarisi (WF-4A-CLOUD-PRODUCTION)

## 1. Katmanlı Mimari

1. **Sözleşme Katmanı (`cloud_contracts.py`):** `DRY_RUN`, `SYNTHETIC`, `APPROVED_REAL_PILOT`, `APPROVED_REAL_PRODUCTION` yürütme modlarını kesin olarak ayırır.
2. **Güvenlik ve Kimlik Doğrulama Katmanı (`cloud_security.py`, `cloud_real_pilot.py`):**
   - `resolve_cloud_secrets` + `normalize_earthdata_token` her oturumda Colab Secrets'tan taze token okur (eski token fallback'i kapalıdır).
   - `verify_earthdata_authentication` gerçek indirme başlamadan önce LP DAAC ve LAADS DAAC için `Range: bytes=0-63` (`<= 1 MiB`) canlı doğrulama yapar.
3. **Bilimsel İşlemci (Paylaşımlı Tek Uygulama):**
   - `process_real_viirs_pair`, `compute_coverage_metrics` ve `MuglaSpatialContext` (`EPSG:32635`, `229` primary / `813` sensitivity, `MUGLA_REFERENCE_SHA256`) hem pilot hem üretim tarafından birebir kullanılır.
   - Ham HDF5/NetCDF-4 dosyaları yalnızca geçici yerel diskte (`<= 2 GiB`) işlenir ve doğrulanmış çıktı + journal + ledger commit'inden sonra silinir.
4. **Üretim Yürütme Motoru (`cloud_production.py`):**
   - Tek worker, CPU-only, maks `2` CPU thread, `<= 2 GiB` RAM.
   - Paket (`50 GiB`), küresel VIIRS (`1.500 GiB`), küresel toplam (`1.540 GiB`) ve kullanıcı seçilebilir oturum (`1/5/10/25 GiB`, süre, çift sayısı) bütçelerini her adımda denetler.
5. **Diğer Kaynak Profilleri (`SOURCE_EXECUTION_PROFILES`):**
   - `pkg-01` (meteoroloji), `pkg-02` (GFS), `pkg-03` (VNP13A1 NDVI) ayrı modüler profiller olarak tanımlanır (`REVIEW_REQUIRED_NOT_RUN_CLOUD`); VIIRS kaynak paketine gereksiz bağımlılık eklenmez.
