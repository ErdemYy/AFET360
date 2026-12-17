# AFET360 DROUGHT-0 — Ulusal Kuraklık Araştırma Modülü Foundation Raporu

**Tarih:** 17 Aralık 2026  
**Worktree / Branch:** `AFET360-Drought-Foundation` / `antigravity/drought-dr0-foundation`  
**Base Checkpoint:** MET-9R `209b066399e12a8669e1b2c2537ce11a7f3f4b75` (CI `49992488408` SUCCESS)  
**Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `operational_drought_declaration=false`, `official_drought_declaration=false`, `forecast_active=false`)  
**Yeni Dış Veri Transferi (DROUGHT-0):** **`0 B`** (<= `25 MiB` bütçe; büyük raster/uydu/CDS/SMAP/MODIS/GRACE indirmesi yapılmadı)  
**Frontend (`apps/web/`) Değişikliği:** **`0` dosya**

## 1. Teslim Edilen Yazılım ve Altyapı Bileşenleri

- **Yeni Python Paketi (`apps/api/afet360_api/drought/`):**
  - `contracts.py`: 14 strictly typed Pydantic sözleşmesi, SPI/SPEI yeterlilik kapıları (`evaluate_spi_adequacy`, `evaluate_spei_adequacy`), fitting–evaluation ayrım koruması, 3'lü flash drought ailesi, bileşik sıcaklık–kuraklık sözleşmesi, NaN/Inf reddi ve UTC doğrulaması.
  - `taxonomy.py`: 12 fiziksel olarak ayrılmış kuraklık kavramı + 6 çapraz afet devir sözleşmesi.
  - `source_registry.py`: 5 kategoride (A–E) 30 fail-closed veri kaynağı + `is_source_eligible_for_acquisition()` lisans kapısı.
  - `variable_registry.py`: 37 değişkenlik birim/derinlik/eşdeğersizlik sicili (`ET0 ≠ PET ≠ AET`, `TWSA ≠ yeraltı suyu`, `alan ≠ hacim`, `SNWD ≠ SWE`).
  - `indicator_registry.py`: 16 kuraklık indeks/yöntem ailesi ve bilimsel şiddet şemaları (`official_declaration_allowed=false`).
  - `readiness.py`: Dürüst hazırlık (`0/59` GHCN PRCP, `0/105` ERA5, smoke `2/3`), coğrafya/havza fizibilitesi ve kalite sicili.
  - `routes.py`: `/api/v1/drought/*` altında 13 salt okunur GET endpoint'i (`CONNECTED_EMPTY`, `503`, bounded pagination, 5000 ms timeout), `main.py` içine bağlı.
- **Additive PostGIS Migration:** `dr_0001_foundation` (`down_revision = met_0009_verification`), ayrı `drought` şeması, 12 tablo, lisans allowlist `CHECK`, `BYTEA` yok, `afet360_app` yalnız `SELECT`, `scripts/quality_recovery.py` güncellendi.
- **Testler:** `tests/drought/test_dr0_foundation.py` + tüm meteoroloji regresyon testleri.
- **Dokümantasyon:** 12 `docs/drought/*.md` + 5 `docs/reports/DROUGHT_0_*.md` + `PROJECT_STATUS.md` ve `AGENT_HANDOFF.md` güncellemesi.
