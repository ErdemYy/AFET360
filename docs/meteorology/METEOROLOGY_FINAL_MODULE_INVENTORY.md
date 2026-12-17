# AFET360 Meteoroloji Backend — Nihai Modül Envanteri (MET-0..MET-9)

**Tarih:** 16 Aralık 2026  
**Stack Zinciri:** `main (01c7b99b)` → PR #19 (MET-0R) → PR #20 (MET-1R) → PR #21 (MET-2R) → PR #22 (MET-3R) → PR #23 (MET-4R) → PR #24 (MET-5R) → PR #26 (MET-6R) → PR #27 (MET-7R) → PR #28 (MET-8R) → MET-9 Draft PR  
**Bilimsel ve Teknik Kapanış Durumu:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Faz ve Migration Zinciri (9 Alembic Migration, 140 Salt Okunur API)

| Faz | Branch / PR | Alembic Revision | Ana Python Servisleri | Eklenen Endpoint |
|-----|-------------|------------------|-----------------------|------------------|
| **MET-0 / 0R** | PR #19 (`f93b6779`) | `met_0001_foundation` | `contracts.py`, `source_registry.py`, `variable_registry.py` | 12 |
| **MET-1 / 1R** | PR #20 (`aeb3bb89`) | `met_0002_stations` | `station_normalization.py` (59 GHCN + 7 ISD) | 14 |
| **MET-2 / 2R** | PR #21 (`2b219ced`) | `met_0003_events` | `events.py` (olay/kaynak/geometri ayrımı) | 12 |
| **MET-3 / 3R** | PR #22 (`fd36162b`) | `met_0004_climatology` | `climatology_engine.py`, `climatology_acquisition.py` | 15 |
| **MET-4 / 4R** | PR #23 (`648ad7c8`) | `met_0005_temperature_extremes` | `temperature_extremes.py` | 16 |
| **MET-5 / 5R** | PR #24 (`e19017a3`) | `met_0006_precip_wind` | `precipitation_wind.py` | 16 |
| **MET-6 / 6R** | PR #26 (`0cb3ddff`) | `met_0007_convective` | `convective_environments.py` | 11 |
| **MET-7 / 7R** | PR #27 (`e1196c82`) | `met_0007_winter_atmosphere` | `winter_hazards.py`, `atmospheric_dust.py` | 11 |
| **MET-8 / 8R** | PR #28 (`879a1fe6`) | `met_0008_nwp_ensemble` | `nwp_ensemble.py`, `nwp_acquisition.py` | 16 |
| **MET-9** | MET-9 Draft PR | `met_0009_verification` | `verification_engine.py` | 17 |
| **TOPLAM** | **10 Faz (0R..9)** | **Head: `met_0009_verification`** | **14 Bilimsel Servis Modülü** | **140 Salt Okunur GET** |

## 2. Gerçek Veri Varlıkları ve Değişmez Bilimsel Sınırlar

- **NOAA GHCN-Daily:** 59 Türkiye istasyonu (1991–2025); günlük Tmax/Tmin/PRCP/SNWD (`SNOW` 0/59).
- **NOAA ISD Global Hourly:** 7 istasyon, 14 istasyon-yıl (2023–2024), 55.167 ham gözlem satırı.
- **MET-6 Atmosferik Profiller:** 4 gerçek Türkiye vakası (Giresun, Edirne, Çankırı, Kütahya), Open-Meteo Historical Forecast (`strict_as_of_eligible = false`).
- **MET-8 NWP Smoke Pilotu:** `2026-12-15 00Z` GFS `0.25°` (16 mesaj) + GEFS `0.50°` (8/31 üye, `14.622.885 B`), `0/24` strict as-of.
- **MET-9 Tarihsel Doğrulama Pilotu:** 2023–2024 mevsimsel katmanlı 16 GFS günü (`f012/f024/f048/f072`) + 8 tam **31/31 üyeli GEFS** günü (`f024`), 7 ISD istasyonuyla eşleştirilmiş (`HISTORICAL_ARCHIVE_VERIFICATION`, `strict_as_of_eligible = false`).
- **ERA5 CDS Checkpoint:** `smoke_tmax_2024_07.nc` (`27.686 B`, SHA-256 `3beb8b50...f89eb`), Tmin isteği `5c1d87e1-7f92-4246-9ead-00fc81c45d33` CDS tarafında `successful` durumuna geçmiş olup MET-3 aktarım defteri (`75.273.766 B / 1,25 GiB`) korunmuştur (`Smoke 1/3`, `Production 0/105`, `baseline_frozen = false`).
- **CAMS ADS:** `AUTH_REQUIRED / METADATA_ONLY`.
- **Sabit Korunan Bayraklar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `baseline_frozen = false`, `forecast_active = false`, `official_warning = false`, `negative_label_count = 0`.
