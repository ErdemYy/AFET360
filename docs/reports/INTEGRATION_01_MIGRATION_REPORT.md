# AFET360 — INTEGRATION-01 Birleşik Migration ve PostGIS Altyapı Raporu

**Tarih:** 28 Aralık 2026  
**Veritabanı Motoru:** PostgreSQL `17.11` · PostGIS `3.6.4` (izole geçici konteyner `afet360_int01_postgis`, port `127.0.0.1:55491`, izole DB `afet360_test_00000000000000000000000000000001`)

## 1. Alembic Revision Zinciri ve Tekil Head
- Mevcut `67` migration dosyasına geriye dönük hiçbir değişiklik yapılmamıştır.
- 4 ayrı afet migration dalı (`ts_0010_ts8_verification`, `eq_be4_advanced_scientific`, `fl_0004_flood_fl2c_semantics`, `ls_0006_spatiotemporal_triggers`), eklemeli (additive) **`int_0001_multihazard_merge`** revizyonuyla birleştirilmiştir.
- Eklemeli **`int_0002_permissions_and_audit`** revizyonu ile:
  1. `dr_0006_satellite_vegetation_stress.sql` içinde eksik bırakılan **10 Kuraklık uydu/bitki tablosu** için `afet360_app` `SELECT` izinleri verilmiştir.
  2. İzole `integration` şeması ve `integration.import_audit_journal`, `integration.import_quarantine` tabloları oluşturulmuştur.
  3. En az yetkili `afet360_importer` (`NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION`) rolü tanımlanmış; yalnız izinli afet ve `integration` tablolarında `SELECT, INSERT, UPDATE` yetkisi verilmiştir (`DELETE=False`, `operational.jobs SELECT=False`).
- **Toplam Alembic Revizyonu:** `69` · **Tekil Migration Head:** `int_0002_permissions_and_audit`

## 2. Şema İzolasyonu ve Tablo Sayıları

| Şema | Tablo Sayısı | `afet360_app` Okuma | `afet360_app` Yazma |
| --- | --- | --- | --- |
| `avalanche` | 104 | `104/104 SELECT` | `0` |
| `drought` | 121 | `121/121 SELECT` (10 tablo onarıldı) | `0` |
| `flood` | 21 | `21/21 SELECT` | `0` |
| `integration` | 2 | `2/2 SELECT` | `0` |
| `landslide` | 24 | `24/24 SELECT` | `0` |
| `meteorology` | 91 | `91/91 SELECT` | `0` |
| `operational` | 11 | Yalnız izinli view/durum tabloları (8 iç tablo kapalı) | `0` |
| `science` | 58 | `58/58 SELECT` | 18 Phase 1B append-only `INSERT` (`UPDATE/DELETE=False`) |
| `tsunami` | 56 | `56/56 SELECT` | `0` |
| **TOPLAM** | **488** | **0 eksik afet `SELECT` izni** | **0 gereksiz geniş yetki** |

## 3. Onarılan 10 Kuraklık Uydu ve Bitki Tablosu (`SELECT` İzni)
1. `drought.drought_satellite_products`
2. `drought.drought_satellite_vi_observations`
3. `drought.drought_satellite_lst_observations`
4. `drought.drought_vegetation_climatology`
5. `drought.drought_vegetation_stress_indices`
6. `drought.drought_land_cover_fractions`
7. `drought.drought_evaporative_stress_exploratory`
8. `drought.drought_vegetation_stress_episodes`
9. `drought.drought_vegetation_spatial_summaries`
10. `drought.drought_vegetation_cross_indicator`

## 4. Doğrulama Sonuçları
- **Migration Drift (`alembic check`):** `PASS` (`No new upgrade operations detected`)
- **PostGIS Geometri / SRID:** `57` geometri sütunu (`EPSG:4326`: 44, `EPSG:32635`: 1, `EPSG:4329`: 1, PostGIS/tiger `4269`: 11), `42` GiST mekânsal indeks, `0` doğrulanmamış kısıt (`unvalidated=0`).
- **Artımlı Downgrade / Re-Upgrade (`int_0002 -> int_0001 -> int_0002`):** `PASS`
- **Tam Döngü (`upgrade head -> downgrade base -> upgrade head`):** `PASS` (base sonrası kalan uygulama şeması `0`, re-upgrade sonrası `488` tablo).
- **Backup / Restore (`pg_dump --format=custom` -> `pg_restore`):** `PASS` (`1.907.717 B` arşiv, `afet360_restore_check` veritabanında `488/488` tablo geri yüklendi).
- **İzole PostGIS Disk Kullanımı:** Boş şema `55,11 MiB` (VACUUM/test sonrası `45,44 MiB`).
