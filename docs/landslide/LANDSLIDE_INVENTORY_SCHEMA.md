# AFET360 — Heyelan Tarihsel Envanter Veri Şeması (LS-2)

**Alembic Revizyonu:** `ls_0003_historical_inventory` (ebeveyn: `ls_0002_license_allowlist`)  
**Veritabanı Şeması:** `landslide` | **Uygulama Rolü:** `afet360_app` (`SELECT` salt okunur)

## 1. Tablo Mimarisi (8 Yeni Additive Tablo)

| Tablo | Amaç | Kritik Veritabanı Kısıtları (`CHECK` / `FK`) |
|---|---|---|
| `landslide_inventory_records` | Kaynak düzeyinde normalize edilmiş ham kayıtlar (tarihsiz ayak izleri dâhil) | `data_origin`, taksonomi, `occurrence_date_precision` ↔ `occurrence_date_utc` tutarlılığı, `occurrence_window_end_utc > start`, `FK(source_dataset_id, source_revision_id, province_id)` |
| `landslide_events` | Aday/kanonik olay kayıtları | `is_negative_observation = FALSE`; `HISTORICAL_LANDSLIDE_OBSERVATION` için `occurrence_date_precision <> 'UNKNOWN'`; `confirmed_independent_event = TRUE` yalnız `deduplication_verified = TRUE` ve özel yöntem ile mümkün |
| `landslide_event_source_records` | Olay ↔ kaynak kaydı çoktan-çoğa eşleştirmesi | `PK(event_id, record_id)`, `FK` bütünlüğü |
| `landslide_geometries` | EPSG:4326 geometrileri ve onarım denetimi | `geometry_role`, `geometry_precision`, `before/after_repair_sha256` (`^[0-9a-f]{64}$`), `ST_IsValid(geom)`, **`MAPPING_COVERAGE` asla `EXACT_FOOTPRINT` olamaz**, GiST indeks |
| `landslide_duplicate_relations` | Çift kayıt değerlendirme ilişkileri (otomatik birleştirme yok) | `record_id_a <> record_id_b`, `decision_status IN ('DISTINCT','POSSIBLE_DUPLICATE','MANUAL_REVIEW','CONFIRMED_DUPLICATE')` |
| `landslide_trigger_evidence` | Tetikleyici kanıt ve zamansal sıralama kayıtları | `causal_claim_allowed = FALSE` (kesin nedensellik kodlanmaz) |
| `landslide_mapping_coverage` | Envanter tarama kapsamı ve yanlılık metadata'sı | `negative_label_eligible = FALSE`, `ST_IsValid(geom)`, GiST indeks |
| `landslide_data_quality` | Kalite kapısı muhasebe ve karantina nedenleri | `status IN ('PASS','CONFLICTS_FOUND','FAIL','NOT_ASSESSED','NOT_APPLICABLE')`, negatif olmayan sayaçlar |

## 2. Kavram Ayrımı Garantisi

- `landslide_inventory_records` ≠ `landslide_events` (kaynak kaydı sayısı bağımsız fiziksel olay sayısı değildir).
- `LANDSLIDE_FOOTPRINT` ≠ `MAPPING_COVERAGE` ≠ `APPROXIMATE_POINT` (noktalar poligona buffer yapılmaz).
- `data_origin = 'SYNTHETIC'` satırları tüm üretim okuma sorgularından dışlanır.
