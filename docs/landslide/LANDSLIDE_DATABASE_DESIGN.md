# AFET360 — Heyelan Veritabanı Tasarımı ve Migration Çakışma Analizi (LS-0)

**Tarih:** 15 Aralık 2026 · **Hedef Şema:** `landslide` (PostgreSQL 16 + PostGIS) · **LS-0 Migration Politikası:** Yeni Alembic migration eklenmedi (`main` head `0010_terrain_raster_foundation` korundu)

## 1. Alembic Revision Graph ve Çakışma Analizi

LS-0 başlangıç denetiminde tüm aktif geliştirme dallarının `infrastructure/alembic/versions/` grafı incelenmiştir:

| Dal / PR | Alembic Head | Eklenen Revizyonlar | Çakışma Riski |
| --- | --- | --- | --- |
| `main` (`01c7b99`) | `0010_terrain_raster_foundation` | `0001`..`0010` | Taban |
| PR #6 (`antigravity/phase-4a-wildfire-historical-data`) | `0010_terrain_raster_foundation` | Yok | Yok |
| PR #7 (`antigravity/earthquake-eq0-foundation`) | `0010_terrain_raster_foundation` | Yok | Yok |
| PR #10 (`antigravity/flood-fl0-foundation`) | `0012_flood_geography_enrichment` | `0011_flood_geography`, `0012_flood_geography_enrichment` | **`0011`/`0012` dolu** |
| PR #11/#12 (`antigravity/flood-fl2/fl3-*`) | `0014_flood_fl2c_semantics` | `0013_flood_historical_events`, `0014_flood_fl2c_semantics` | **`0013`/`0014` dolu** |
| **LS-0 (`antigravity/landslide-ls0-foundation`)** | **`0010_terrain_raster_foundation`** | **LS-0'da eklenmedi** | **Sıfır çakışma** |
| **LS-1 (`antigravity/landslide-ls1-national-geography`)** | **`ls_0001_landslide_foundation`** | `ls_0001_landslide_foundation` (4 temel tablo: source_registry, source_revisions, provinces, province_basin_crosswalk) | **ID çakışması yok**; gelecekte Flood ile `main` birleşiminde standart `alembic merge heads` planlı |

### Tasarım Kararı (LS-0)
- **Neden LS-0'da migration uygulanmadı?**
  1. Flood PR #10–#12 henüz `main`'e merge edilmemişken `0011_*` veya `0015_*` numaralı yeni bir doğrusal revizyon açmak, gelecekteki merge sırasında çift Alembic head (`Multiple head revisions`) çakışması yaratır.
  2. LS-0 salt okunur temel API'si (`/api/v1/landslide/*`) veritabanı yazımı gerektirmez; kalıcı DB üzerinde write yapılmaması güvenlik kuralıdır.
  3. Gelecekteki LS-1 / LS-2 migration'ları, `main` üzerindeki merge sırası netleştiğinde `landslide` şemasına özel, çakışmasız adlandırma (`ls_0001_landslide_foundation` veya sıradaki doğrusal revizyon kimliği) ile additive olarak eklenecektir.
- **Namespace izolasyonu:** `landslide` PostgreSQL şeması mevcut `science`, `operational` ve Flood'un `flood` şemalarından tamamen ayrıdır; tablo veya tip adı çakışması yoktur.

## 2. Hedef `landslide` Şema Tasarımı (11 Tablo — LS-1..LS-3 İçin)

Mevcut `science.data_sources`, `science.source_datasets`, `science.source_revisions`, `science.provenance_records` ve `science.raster_datasets` tabloları yeniden kullanılır; heyelan modülüne özgü 11 tablo `landslide` şemasında konumlanır:

| Tablo Adı | Aşama | Amaç ve Bilimsel Kısıtlar |
| --- | :---: | --- |
| `landslide.landslide_source_registry` | LS-1 | Kaynak kimliği, lisans durumu (`LICENSE_REVIEW_REQUIRED` fail-closed), `turkey_coverage`, `production_ingestion_eligible` |
| `landslide.landslide_source_revisions` | LS-1 | Sürüm, `published_at` (null korunur), `retrieved_at`, SHA-256 içerik özeti, prob/manifest bağlantısı |
| `landslide.landslide_inventory_records` | LS-2 | Ham kaynak kaydı (`raw_movement_label` vb. korunur), `occurrence_date_utc` (tarihsiz kayıtta `NULL` zorunlu), `occurrence_date_precision`, `data_origin` |
| `landslide.landslide_events` | LS-2 | Kanonik tekilleştirilmiş fiziksel heyelan olayı (`concept_class` CHECK: tarihsiz poligon `LANDSLIDE_INVENTORY_GEOMETRY`), `is_negative_observation` her zaman `FALSE` |
| `landslide.landslide_event_source_records` | LS-2 | N:M bağ tablosu (birden fazla kaynak kaydı → tek kanonik olay) |
| `landslide.landslide_geometries` | LS-2 | PostGIS `geometry(Geometry, 4326)` + GiST indeks, `geometry_precision` (`EXACT_FOOTPRINT`, `APPROXIMATE_POINT`, `COARSE_REGION`, `UNKNOWN`), `mapping_scale`, `location_uncertainty_m` |
| `landslide.landslide_duplicate_relations` | LS-2 | Mükerrer kayıt ilişkileri, eşleştirme kuralı, güven puanı ve inceleme durumu |
| `landslide.landslide_trigger_evidence` | LS-2/6 | Olay–tetikleyici kanıtı (`trigger_type`, `evidence_class`, `temporal_ordering`, `causal_claim_allowed = FALSE`) |
| `landslide.landslide_coverage_metrics` | LS-4 | Bölge/dönem bazında gözlem kapsamı, raporlama yanlılığı göstergeleri (`UNKNOWN` varsayılan) |
| `landslide.landslide_terrain_assets` | LS-3 | Yerel COG/GeoParquet meta-referansı (SHA-256, CRS, DSM/DTM etiketi, `bytea` gömülmez) |
| `landslide.landslide_data_quality` | LS-2..4 | Şema, topoloji, tarih tutarlılığı ve karantina değerlendirme kayıtları |

## 3. Güvenlik, Yetki ve Bütünlük Kuralları

- **Rol ayrımı:** `afet360_app` uygulama rolü tüm `landslide.*` tablolarında yalnız `SELECT` yetkisine sahip olur; yazma yetkisi yalnızca kontrollü ingestion/worker rolüne verilir.
- **Zaman bütünlüğü CHECK kısıtı:** `(occurrence_date_precision = 'UNKNOWN' AND occurrence_date_utc IS NULL) OR (occurrence_date_precision <> 'UNKNOWN' AND occurrence_date_utc IS NOT NULL)` veritabanı düzeyinde zorlanır.
- **Geometri bütünlüğü:** `ST_IsValid(geom)` ve SRID `4326` CHECK kısıtı; büyük rasterlar PostgreSQL `bytea` içine gömülmez (`.local/landslide/` altında SHA-256 manifestli COG/GeoParquet olarak tutulur).
- **Sentetik/Gerçek ayrımı:** `data_origin = 'SYNTHETIC'` kayıtları gerçek envanter sorgularından ve model eğitim görünümlerinden dışlanır.


---

## LS-2 Additive Migration (`ls_0003_historical_inventory`)

- **Revizyon Zinciri:** `0010_terrain_raster_foundation` → `ls_0001_landslide_foundation` → `ls_0002_license_allowlist` → **`ls_0003_historical_inventory`**.
- **Yeni Tablolar (8):** `landslide_inventory_records`, `landslide_events`, `landslide_event_source_records`, `landslide_geometries`, `landslide_duplicate_relations`, `landslide_trigger_evidence`, `landslide_mapping_coverage`, `landslide_data_quality`.
- **Rol & Koruma:** `afet360_app` yalnız `SELECT` yetkisine sahiptir; `is_negative_observation=FALSE`, `causal_claim_allowed=FALSE`, `negative_label_eligible=FALSE` ve `MAPPING_COVERAGE <> EXACT_FOOTPRINT` kısıtları DB seviyesinde zorunludur. Kalıcı yerel DB'ye migration uygulanmamıştır.

---

## LS-2R, LS-3 ve LS-4 Additive Migration Zinciri (`ls_0004` → `ls_0006`)

- **Güncel Revizyon Zinciri:** `0010_terrain_raster_foundation` → `ls_0001_landslide_foundation` → `ls_0002_license_allowlist` → `ls_0003_historical_inventory` → `ls_0004_inventory_hardening` → `ls_0005_terrain_foundation` → **`ls_0006_spatiotemporal_triggers`** (`31` karakter ≤ `varchar(32)`).
- **`ls_0004_inventory_hardening` (LS-2R):** Dataset–revision çapraz bütünlük kısıtı, boş geometri engeli ve lisans izolasyonu sertleştirmeleri.
- **`ls_0005_terrain_foundation` (LS-3, 5 tablo):** `landslide_terrain_assets`, `landslide_terrain_processing_runs`, `landslide_slope_units`, `landslide_inventory_terrain_features`, `landslide_terrain_quality`. Mutlak yerel dosya yolu POSIX regex `!~ '^(/|\\\\|[A-Za-z]:)'` ile DB düzeyinde reddedilir; büyük rasterlar `bytea` olarak saklanmaz.
- **`ls_0006_spatiotemporal_triggers` (LS-4, 7 tablo):**
  1. `landslide_rainfall_episodes` (8 epizot, dominant ağırlık ve örnekleme bağımsızlık kısıtları)
  2. `landslide_episode_temporal_evidence` (kaynak DOI/URL, tarih hassasiyeti `EXACT_DATE`/`YEAR`/`UNKNOWN`, belirsizlik)
  3. `landslide_meteorological_assets` (`CC BY 4.0` ERA5 yerel JSON manifest meta-referansı, SHA-256, mutlak yol engeli, `as_of_eligible=FALSE` varsayılanı)
  4. `landslide_trigger_time_series` (saatlik seri özeti, beklenen vs geçerli saat sayısı, eksik veri sıfır doldurulmaz)
  5. `landslide_antecedent_features` (`24h`/`72h`/`7d`/`30d` sıkı `< cutoff_utc` öncül pencereleri ve ayrı `event_period`; pencere sıralama CHECK kısıtı)
  6. `landslide_spatiotemporal_analysis_runs` (epizot-dengeli betimleyici çalıştırma kayıtları, pseudo-replication koruma bayrağı)
  7. `landslide_model_readiness_assessments` (13 boyutlu fail-closed LS-5 hazırlık değerlendirmesi, `model_trained=FALSE`, `negative_label_count=0`)
- **Güvenlik ve İzolasyon:** Tüm yeni tablolarda `afet360_app` yalnız `SELECT` yetkisine sahiptir; `SYNTHETIC` fixture kayıtları gerçek katalog sorgularından ayrılmıştır. Kalıcı yerel DB'ye migration veya yazma yapılmamış, tüm upgrade/downgrade ve kısıt doğrulamaları izole CI PostGIS üzerinde çalıştırılmıştır.
