# AFET360 — AVALANCHE-9 Migration ve İzole PostGIS QA Raporu (`AVALANCHE_9_MIGRATION_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Migration Head:** `av_0009_model_verification` (yeni migration eklenmedi; gerçek hata bulunmadı)

## 1. 9-Revizyonlu Çığ Migration Zinciri (`dr_0010_forecast_verification` → `av_0009_model_verification`)

| # | Revizyon | Down Revision | Tablo | BYTEA | PostGIS GiST | Foreign Key | `afet360_app` SELECT-Only |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `av_0001_foundation` | `dr_0010_forecast_verification` | 12 | 0 | 0 | 10 | `PASS` |
| 2 | `av_0002_national_terrain` | `av_0001_foundation` | 10 | 0 | 1 | 9 | `PASS` |
| 3 | `av_0003_historical_inventory` | `av_0002_national_terrain` | 10 | 0 | 0 | 11 | `PASS` |
| 4 | `av_0004_snow_observations` | `av_0003_historical_inventory` | 12 | 0 | 0 | 5 | `PASS` |
| 5 | `av_0005_release_susceptibility` | `av_0004_snow_observations` | 12 | 0 | 0 | 2 | `PASS` |
| 6 | `av_0006_dynamic_triggers` | `av_0005_release_susceptibility` | 12 | 0 | 0 | 0 | `PASS` |
| 7 | `av_0007_runout_modeling` | `av_0006_dynamic_triggers` | 12 | 0 | 2 | 3 | `PASS` |
| 8 | `av_0008_exposure_research` | `av_0007_runout_modeling` | 12 | 0 | 4 | 5 | `PASS` |
| 9 | `av_0009_model_verification` | `av_0008_exposure_research` | 12 | 0 | 0 | 2 | `PASS` |
| **Toplam** | **Tek Head (`av_0009_model_verification`)** | **Kesintisiz Zincir** | **104** | **0** | **7** | **47** | **9/9 PASS** |

## 2. Gerçek İzole PostGIS Doğrulama Sonuçları (`afet360_test_av9`)

Yerel önbellekteki `postgis/postgis:17-3.6` imajı ile geçici, izole, `--rm` bayraklı `afet360_test_av9_pg` (`127.0.0.1:55439`, `0 B` dış transfer, kalıcı kullanıcı DB'sine dokunulmadan) üzerinde aşağıdaki gerçek doğrulamalar yürütülmüştür:

- **Upgrade → Head:** `av_0009_model_verification`, `104` tablo, `0` BYTEA, `7` PostGIS GiST indeksi, `47` FK (`PASS`).
- **Downgrade → `dr_0010_forecast_verification`:** `avalanche` şemasındaki tüm `104` tablo temiz biçimde kaldırıldı (`0` tablo, `isolated_database` kilidi doğrulandı, `PASS`).
- **Yeniden Upgrade → Head:** `av_0009_model_verification`, `104` tablo hatasız yeniden oluşturuldu (`PASS`).
- **`afet360_app` SELECT-Only Güvenliği:** `SELECT` başarılı; `INSERT` işlemi PostgreSQL izin hatasıyla engellendi (`insert_blocked=True`, `PASS`).
- **Recovery & Backup/Restore:** GitHub Actions Full CI (`scripts/quality_recovery.py`) kapsamında izole DB üzerinde ayrıca doğrulanır.
