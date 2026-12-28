# AFET360 — Tsunami Veritabanı Tasarımı (`TSUNAMI_DATABASE_DESIGN.md`)

**Final Migration Head:** `ts_0010_ts8_verification` (10 additive migration)
**Zincir:** `av_0009_model_verification` → `ts_0001_foundation` → `ts_0002_ts0r_hardening` → `ts_0003_ts1_coastal_bathymetry` → `ts_0004_ts2_historical_inventory` → `ts_0005_ts3_source_char` → `ts_0006_ts4_wave_propagation` → `ts_0007_ts5_coastal_inundation` → `ts_0008_ts6_coastal_exposure` → `ts_0009_ts7_monitoring_ready` → `ts_0010_ts8_verification`
**Şema:** `tsunami` · **Toplam Tablo:** **`56`** · **BYTEA Sütun:** **`0`** · **GiST İndeks:** **`3`** · **Foreign Key:** **`17`**
**Uygulama Rolü:** `afet360_app` yalnızca `USAGE` ve 56 tablo üzerinde **`SELECT`** yetkisine sahiptir (`INSERT`/`UPDATE`/`DELETE` izole PostGIS üzerinde reddedilmiştir).
**İzole PostGIS QA:** `upgrade → downgrade (ts_0001) → re-upgrade (ts_0010)` PASS, `pg_dump` schema backup PASS, idempotent TS1R..TS8 gerçek veri aktarımı PASS. Kalıcı kullanıcı DB'sine dokunulmamıştır.
