# AFET360 — Deprem API Sözleşmeleri (EQ-7)

- **Makine-okunur OpenAPI 3.1 çıktısı:** [`earthquake_openapi_eq7.json`](contracts/earthquake_openapi_eq7.json)
- **Yöntem kısıtı:** Tüm 63 uç nokta salt-okunur `GET` yöntemidir; gövde (`Content-Length > 0` veya `Transfer-Encoding`) gönderimi `413 Request body not allowed` ile reddedilir.

## 1. Evrensel Bilimsel Zarf (Scientific Envelope)

Tüm deprem bilimsel uç noktaları aşağıdaki değişmez güvenlik ve sınır alanlarını taşır:

| Alan | Değer | Anlamı |
| --- | --- | --- |
| `official_warning` | `false` | Resmî AFAD/devlet uyarısı değildir |
| `official_early_warning` | `false` | Gerçek zamanlı deprem erken uyarı sistemi değildir |
| `as_of_eligible` | `false` | Canlı operasyonel öngörü / as-of kanıtı içermez |
| `automatic_collection_enabled` | `false` | Otomatik arka plan veri toplama kapalıdır |
| `disclaimer` | `string` | İngilizce bilimsel araştırma sınırı beyanı (`capabilities` içinde TR + EN tam metin) |

## 2. EQ-6 Review Resolution ile Eklenen Semantik Alanlar

- **ETAS Değerlendirme Semantiği (`ScientificEvaluationRun`):**
  - `etas_evaluation_semantics`: `"CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"`
  - `fixed_origin_multistep_forecast`: `false`
  - Bitişik eğitim/değerlendirme pencerelerinde değerlendirme yarı-açık `(e1, e2]` olarak kesilir (sınır olayının çift sayılması engellenir).
- **GMM Senaryo Durumu (`GroundMotionScenario`):**
  - `scientific_status`: `"ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO"` (referans kaya `Vs30=800 m/s`, parametrik `R_JB`) veya eksik girdide `"INSUFFICIENT_GROUND_MOTION_INPUTS"`.
  - `is_illustrative_parametric_distances`: `true`
- **HDBSCAN Yaklaşıklık Durumu (`ClusteringConfiguration`):**
  - `approximation_status`: `"EXACT_PRIM_MST"` (`N <= 2500`) veya `"APPROXIMATE_SPARSE_KNN_MST"` (`N > 2500`).

## 3. Hata ve Doğrulama Sözleşmesi

| HTTP Kodu | Tetikleyici | Yanıt Formatı | Güvenlik Garantisi |
| --- | --- | --- | --- |
| `404` | Bulunmayan kaynak veya bilinmeyen rota | `{"detail": "..."}` | Stack trace / DB bilgisi yok |
| `413` | `GET` isteğinde beklenmeyen gövde | `{"detail": "Request body not allowed"}` | Gövde işlenmeden reddedilir |
| `422` | Geçersiz UUID, `limit`/`offset` aşımı, geçersiz `bbox` | `{"detail": "Invalid request"}` | İç Pydantic ayrıntısı sızdırılmaz |
| `500` | Beklenmeyen sunucu hatası | `{"detail": "Internal service error"}` | `sanitize_errors` middleware maskeler |
| `503` | Veritabanı geçici erişilemez | `{"detail": "Operational data unavailable"}` | Bağlantı dizesi / şifre sızdırılmaz |

## 4. Sayfalama ve GeoJSON Sınırları

- Standart listeler: `limit` (`1..100` veya uç noktaya göre `1..200`), `offset` (`0..10000`).
- Aktif fay GeoJSON (`/api/v1/earthquakes/faults/geojson`): en fazla `500` segment ve en fazla `2 MiB` kodlanmış JSON; aşım durumunda `422` veya `truncated: true` ile korunur.
