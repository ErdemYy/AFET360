# AFET360 — Tsunami Salt Okunur API Sözleşmesi (`TSUNAMI_API_CONTRACT.md`)

**Ön Ek:** `/api/v1/tsunami`
**Endpoint Sayısı:** **`11`** salt okunur `GET` (0 `POST`/`PUT`/`PATCH`/`DELETE`)
**Durum Kodları:** Boş DB `200 OK` (`database_status="CONNECTED_EMPTY"`), dolu DB `200 OK` (`CONNECTED_POPULATED`), erişilemeyen DB **`503 Service Unavailable`**, geçersiz sorgu parametresi **`422 Unprocessable Entity`**.
**Sorgu Güvenliği:** 5000 ms `statement_timeout`, sınırlı sayfalama (`limit` 1..200, `offset >= 0`), sahte olay veya sabit risk skoru **sıfır**.

## Endpoint Listesi (11/11 OpenAPI Paritesi)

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

Her yanıt değişmez bilimsel sınır alanlarını (`model_status="MODEL_NOT_TRAINED"`, `official_tsunami_warning=false`, `forecast_active=false` vb.) doğrudan taşır.
