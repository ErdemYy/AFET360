# AFET360 — Heyelan Tarihsel Envanter ve Olay API Sözleşmesi (LS-2)

**Taban Yol:** `/api/v1/landslide`  
**Faz:** `LS-2` (`MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`)  
**Erişim Modeli:** Yalnız salt okunur (`GET`), `afet360_app` read-only veritabanı rolü.

## 1. LS-2 Salt Okunur Uç Noktaları (11 Yeni Uç Nokta)

Mevcut 6 LS-0 ve 8 LS-1 uç noktası korunmuştur; toplam **25 salt okunur uç nokta** sunulur.

| Uç Nokta | Kavram Sınıfı | Filtreler / Sınırlar | Davranış |
|---|---|---|---|
| `GET /events` | `HISTORICAL_LANDSLIDE_OBSERVATION` | `province_id`, `trigger_type`, `rainfall_episode_id`, `bbox`, `sort_by` (allowlist), `limit≤100`, `offset` | Yalnız tarihli tarihsel olaylar; tarihsiz envanter, sentetik ve kısıtlı lisanslı kayıtlar hariç. |
| `GET /events/statistics` | `HISTORICAL_LANDSLIDE_OBSERVATION` | — | Aday olay sayısı, epizot sayısı, hassasiyet dağılımı; doğrulama yoksa `confirmed_independent_event_count=null`, `negative_label_count=0`. |
| `GET /events/geojson` | `HISTORICAL_LANDSLIDE_OBSERVATION` | `bbox`, `limit≤250` | Geçerli PostGIS geometrileri (`MAPPING_COVERAGE` kesinlikle hariç). |
| `GET /events/{event_id}` | `HISTORICAL_LANDSLIDE_OBSERVATION` | `event_id` | Tekil tarihli olay detayı (`SYNTHETIC` için `404`). |
| `GET /events/{event_id}/sources` | `HISTORICAL_LANDSLIDE_OBSERVATION` | `event_id` | Yalnız `redistribution_eligible=TRUE` kaynak bağlantıları. |
| `GET /events/{event_id}/geometry` | `LANDSLIDE_INVENTORY_GEOMETRY` | `event_id` | Geometri onarım SHA-256 ve alan farkı metadata'sı (`MAPPING_COVERAGE` hariç). |
| `GET /inventory` | `LANDSLIDE_INVENTORY_GEOMETRY` | `source_dataset_id`, `province_id`, `rainfall_episode_id`, `sort_by`, `limit≤100`, `offset` | Tarihsiz ayak izleri dâhil ham/normalize kaynak kayıtları (`SYNTHETIC` ve kısıtlı kaynaklar hariç). |
| `GET /inventory/statistics` | `LANDSLIDE_INVENTORY_GEOMETRY` | — | Kayıt, tarihsiz kayıt, epizot ve duplicate karar dağılımı (`negative_label_count=0`). |
| `GET /inventory/{record_id}` | `LANDSLIDE_INVENTORY_GEOMETRY` | `record_id` | Tekil kaynak kaydı ve ham `raw_attributes` (`redistribution_eligible=FALSE` için `404`). |
| `GET /coverage` | `METADATA_FOUNDATION` | — | Haritalama kapsamı ve yanlılık notları (`negative_label_generation_allowed=false`). |
| `GET /data-quality` | `METADATA_FOUNDATION` | `source_dataset_id` | Kalite kapısı sonuçları (`PASS`, `CONFLICTS_FOUND`, `FAIL`, `NOT_ASSESSED`, `NOT_APPLICABLE`). |

## 2. Veritabanı Durum Sözleşmesi

- **DB Erişilemez:** HTTP **`503 Service Unavailable`** (`Landslide database unavailable`). Çevrimdışı manifest sayıları canlı DB sonucu gibi sunulmaz.
- **DB Bağlı ve Boş:** HTTP `200`, `capability_state="NOT_AVAILABLE"`, `data.database_status="CONNECTED_EMPTY"`, `record_count=0`.
- **DB Bağlı ve Dolu:** HTTP `200`, `capability_state="AVAILABLE"`, `data.database_status="CONNECTED_POPULATED"`.
