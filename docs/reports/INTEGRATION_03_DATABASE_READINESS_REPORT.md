# AFET360 — INTEGRATION-03 Ortak Araştırma Veritabanı Hazırlık Raporu

**Tarih:** 29 Aralık 2026  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**  
**İzolasyon Garantisi:** Kullanıcıya ait mevcut yerel/kalıcı DB'lere (`afet360`, `afet360_tsfe01`, `agnobet-*`) **0 temas / 0 migration / 0 yazma**.

---

## 1. Kalıcı İzole Araştırma Veritabanı Altyapısı

- **Docker Compose Tanımı:** `infrastructure/research-db/compose.research.yaml`
  - Görüntü: `postgis/postgis:17-3.6`
  - Kalıcı izole Docker volume: `afet360_research_pgdata`
  - Yalnız loopback bağlama: `127.0.0.1:${AFET360_RESEARCH_PORT:-54329}:5432`
  - Veritabanı adı: `afet360_test_research` (`afet360_test_*` fail-closed güvenlik kilidine uyumlu)
- **Tekrarlanabilir Provisioning & Kurtarma CLI:** `scripts/integration03_research_db_provision.py`
  - Disk bütçesi ön kontrolü (`>= 5 GiB` zorunlu; ölçülen `72,32 GiB` boş → **PASS**).
  - Alembic zinciri: 69 revizyon → tekil head **`int_0002_permissions_and_audit`** (`488` tablo, `9` şema).
  - En az yetkili roller: `afet360_app` (`SELECT`-only, `DELETE=False`) ve `afet360_importer` (`NOLOGIN`, `NOSUPERUSER`, `DELETE=False`).
  - Dataset bazlı checkpoint/resume: `.local/integration01r/import_checkpoint.json` (Git dışı).
  - Ham bilimsel arşivler: salt okunur disk referansları (0 BYTEA raster, 0 ham dosya kopyalama/silme).

## 2. Yeniden Üretilebilir 7 Afet + EQ-BE2/BE3/BE4 Import Sonuçları

| Şema / Modül | Toplam Tablo | Dolu Tablo | Önceki Satır (01R) | Yeni Satır (INTEGRATION-03) | Fark |
| --- | ---: | ---: | ---: | ---: | ---: |
| `science` (Earthquake + EQ-BE2/BE3/BE4) | 58 | **37** *(+6)* | 339.019 | **357.143** | **+18.124** |
| `landslide` | 24 | 6 | 1.236 | **1.236** | 0 |
| `tsunami` | 56 | 31 | 580 | **580** | 0 |
| `flood` | 21 | 2 | 241 | **241** | 0 |
| `avalanche` | 104 | 8 | 141 | **141** | 0 |
| `meteorology` | 91 | 6 | 74 | **74** | 0 |
| `drought` | 121 | 12 | 56 | **56** | 0 |
| `integration` (audit & quarantine) | 2 | 2 | 55 | **20** *(temiz tek koşu)* | — |
| **TOPLAM (7 Afet Verisi)** | **475** | **102** | **341.347** | **359.471** | **+18.124** |

- **Toplam DB Boyutu:** `258,0 MiB` (`258,42 s` süre, `0 B` yeni büyük arşiv indirmesi).

## 3. Yedekleme ve Geri Yükleme (`pg_dump` → `pg_restore`) Doğrulaması

- **Sıkıştırılmış Dump (`-Fc`):** `42,46 MiB` → izole `afet360_test_research_restore_chk` veritabanına geri yüklendi.
- **Birebir Satır Paritesi (`exact_parity: true`):**
  - `canonical_earthquake_events`: `103.832 == 103.832`
  - `earthquake_numerical_hazard_curves` (ESHM20): **`252 == 252`**
  - `earthquake_numerical_hazard_rasters` (ESHM20): **`8 == 8`**
  - `earthquake_aftershock_uncertainty_studies` (EQ-BE4): **`15 == 15`**
  - `flood_basins`: `239 == 239`, `landslide_events`: `1.211 == 1.211`, `meteorology_stations`: `59 == 59`, `drought_agricultural_statistics`: `34 == 34`, `tsunami_sea_level_stations`: `131 == 131`.
