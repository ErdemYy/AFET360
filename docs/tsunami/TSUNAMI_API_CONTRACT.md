# AFET360 — Tsunami Salt Okunur API Sözleşmesi (`TSUNAMI_API_CONTRACT.md`)

**Ön Ek:** `/api/v1/tsunami`
**Endpoint Sayısı:** **`25`** salt okunur `GET` (`11` TSUNAMI-0/0R korunmuş + `14` TSUNAMI-1 yeni; `0` `POST`/`PUT`/`PATCH`/`DELETE`)
**Durum Kodları:** Boş DB `200 OK` (`database_status="CONNECTED_EMPTY"`), dolu DB `200 OK` (`CONNECTED_POPULATED`), erişilemeyen DB **`503 Service Unavailable`**, geçersiz sorgu parametresi **`422 Unprocessable Entity`**.
**Sorgu Güvenliği:** 5000 ms `statement_timeout`, sınırlı sayfalama (`limit` 1..200, `offset >= 0`), `bbox` WGS84 doğrulaması, `simplify` (`0..0,1°`), `<= 2 MiB` geometri yanıt sınırı, sahte katman/olay/risk skoru **sıfır**.

## Endpoint Listesi (25/25 OpenAPI Paritesi)

| # | Metod | Yol | Açıklama |
| --- | --- | --- | --- |
| 1 | `GET` | `/api/v1/tsunami/overview` | Modül özeti, değişmez bilimsel statüler, 8 ürün sınıfı ve kayıt sayıları |
| 2 | `GET` | `/api/v1/tsunami/capabilities` | TSUNAMI-0 etkin/devre dışı yetenekler ve DB durumu |
| 3 | `GET` | `/api/v1/tsunami/sources` | 23 fail-closed veri kaynağı + 10 statülü `access_status_counts` (`category`, `limit`, `offset` destekli) |
| 4 | `GET` | `/api/v1/tsunami/methods` | 13 fiziksel/sayısal yöntem ve çözücü (`category`, `limit`, `offset` destekli) |
| 5 | `GET` | `/api/v1/tsunami/variables` | 28 dikey datum korumalı fiziksel değişken (`category`, `limit`, `offset` destekli) |
| 6 | `GET` | `/api/v1/tsunami/geography` | 81 il (`PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION` 28 kıyı / 53 iç), 7 kıyı/kaynak sistemi ve 4 ayrı kapsama katmanı |
| 7 | `GET` | `/api/v1/tsunami/events/readiness` | 34 alanlı kanonik tarihsel olay sözleşmesi (`ts0r.contracts.v2`, 20 çekirdek alan uyumlu) ve hazırlık durumu (`0` kayıt) |
| 8 | `GET` | `/api/v1/tsunami/model-readiness` | Değişmez model statüleri (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`) ve kritik engeller |
| 9 | `GET` | `/api/v1/tsunami/data-quality` | 5 veri boyutunda dürüst kalite ve boşluk değerlendirmesi |
| 10 | `GET` | `/api/v1/tsunami/limitations` | Yapısal bilimsel sınırlamalar sicili (`TS0-LIM-001`..`006`) |
| 11 | `GET` | `/api/v1/tsunami/cross-hazard-handoffs` | Earthquake, Landslide, Flood ve Meteorology salt okunur handoff sözleşmeleri |
| 12 | `GET` | `/api/v1/tsunami/coastal-provinces` | 81 il kıyı doğrulaması ve 8 sınıflı sınır dökümü (`province_code`, `coastal_only`, `limit`, `offset`) |
| 13 | `GET` | `/api/v1/tsunami/coastal-segments` | Kıyı segmentleri (`province_code`, `segment_class`, `bbox`, `simplify`, `include_geometry`, `<= 2 MiB` sınırı) |
| 14 | `GET` | `/api/v1/tsunami/marine-systems` | 7 kıyı/kaynak sistemi (`system_id`, `bbox`, `simplify`, `include_geometry`) |
| 15 | `GET` | `/api/v1/tsunami/coastline-summary` | WGS84 geodezik kıyı uzunluğu özeti ve ölçek bağımlılığı beyanı |
| 16 | `GET` | `/api/v1/tsunami/national-coverage` | 81 il & 7 deniz sistemi × 9 kapsama metriği (`unit_type`, `limit`, `offset`) |
| 17 | `GET` | `/api/v1/tsunami/bathymetry/catalog` | GEBCO_2020 ve EMODnet DTM 2024 batimetri kataloğu |
| 18 | `GET` | `/api/v1/tsunami/rasters` | 14 alanlı SHA-256 doğrulamalı raster metadata kataloğu (`source_id`, `limit`, `offset`) |
| 19 | `GET` | `/api/v1/tsunami/dem-tiles` | Copernicus DEM GLO-30 kıyı DSM paftaları (yeniden kullanılan, yeni edinilen, eksik) |
| 20 | `GET` | `/api/v1/tsunami/grid-supports` | Native ve ortak grid destek tanımları |
| 21 | `GET` | `/api/v1/tsunami/coastal-profiles` | Kıyı profilleri (gerçek profil yoksa dürüst `CONNECTED_EMPTY`, sahte profil yok) |
| 22 | `GET` | `/api/v1/tsunami/bathymetry/comparisons` | GEBCO–EMODnet ortak destek karşılaştırmaları (`LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON`) |
| 23 | `GET` | `/api/v1/tsunami/vertical-datums` | Dikey datum dönüşüm durumu (`NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`) |
| 24 | `GET` | `/api/v1/tsunami/nearshore-adequacy` | Boğaz ve yakın kıyı çözünürlük yeterliliği (`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`) |
| 25 | `GET` | `/api/v1/tsunami/scientific-readiness` | TSUNAMI-1 kapsamlı bilimsel hazırlık ve değişmez sınırlar |

Her yanıt değişmez bilimsel sınır alanlarını (`model_status="MODEL_NOT_TRAINED"`, `official_tsunami_warning=false`, `forecast_active=false` vb.) doğrudan taşır.
