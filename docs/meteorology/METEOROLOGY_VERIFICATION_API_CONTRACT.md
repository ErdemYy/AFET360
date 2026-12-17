# AFET360 Meteoroloji — MET-9 Doğrulama ve Kalibrasyon Hazırlığı API Sözleşmesi

**Faz:** MET-9 (`antigravity/meteorology-met9-verification-calibration`)  
**Migration:** `met_0009_verification` (önceki: `met_0008_nwp_ensemble`)  
**Toplam Meteoroloji Endpoint Sayısı:** 140 (MET-0..MET-8: 123 + MET-9: 17 salt okunur endpoint)  
**Güvenlik & Erişim:** Yalnız `GET`, `afet360_app` rolü için salt okunur `SELECT`, sorgu zaman aşımı korumalı (`_set_query_timeout`), ham `BYTEA` ikili veri içermez.

## 1. Bilimsel Dürüstlük ve Boş Veritabanı Sözleşmesi

- Veritabanı erişilebilir ancak ilgili tablo boşsa bütün endpoint'ler `HTTP 200` ve `"database_status": "CONNECTED_EMPTY"` döner; sentetik veya bellekte uydurma doğrulama sonucu üretmez.
- Veritabanı erişilemezse (`SQLAlchemyError`) `HTTP 503 Service Unavailable` döner.
- Tüm özet, hazırlık ve sınırlama yanıtları aşağıdaki değişmez bayrakları taşır:
  - `model_status: "MODEL_NOT_TRAINED"`
  - `readiness_status: "NOT_MODEL_READY"`
  - `calibration_status: "NOT_CALIBRATED"`
  - `baseline_frozen: false`
  - `forecast_active: false`
  - `official_warning: false`
  - `negative_label_count: 0`

## 2. MET-9 Salt Okunur Endpoint Envanteri (17 Endpoint)

| # | HTTP & Yol | Açıklama | Filtreler / Parametreler |
|---|------------|----------|--------------------------|
| 1 | `GET /api/v1/meteorology/verification/overview` | Genel doğrulama özeti, 17 kavramlık taksonomi sayısı, bilimsel bayraklar | — |
| 2 | `GET /api/v1/meteorology/verification/studies` | Kayıtlı doğrulama çalışmaları listesi | `include_synthetic=false`, `limit`, `offset` |
| 3 | `GET /api/v1/meteorology/verification/studies/{study_id}` | Tekil çalışma detayı (yoksa `404`) | `study_id` |
| 4 | `GET /api/v1/meteorology/verification/pairs` | Eşleşmiş tahmin–istasyon gözlem çiftleri | `study_id`, `variable_id`, `include_synthetic=false`, `limit`, `offset` |
| 5 | `GET /api/v1/meteorology/verification/deterministic` | Deterministik metrikler (Bias, MAE, RMSE, MedAE, std, Pearson r) | `study_id`, `limit`, `offset` |
| 6 | `GET /api/v1/meteorology/verification/categorical` | 2×2 eşik doğrulaması (Hit/Miss/FA/CN, POD, FAR, CSI, Frequency Bias, Specificity) | `study_id`, `limit`, `offset` |
| 7 | `GET /api/v1/meteorology/verification/ensemble` | Ensemble özet doğrulama (CRPS, Fair CRPS, Spread–Skill, roster kapsamı) | `study_id`, `limit`, `offset` |
| 8 | `GET /api/v1/meteorology/verification/crps` | Empirical ve Fair CRPS sonuçları | `limit`, `offset` |
| 9 | `GET /api/v1/meteorology/verification/brier` | Brier Score ve (bağımsız referans varsa) Brier Skill Score | `limit`, `offset` |
| 10 | `GET /api/v1/meteorology/verification/reliability` | Reliability diagram kutuları (boş kutular ve gözlem frekansları açık) | `limit`, `offset` |
| 11 | `GET /api/v1/meteorology/verification/rank-histogram` | Talagrand Rank Histogram (deterministik tie bölüşümü, kenar oranı) | `limit`, `offset` |
| 12 | `GET /api/v1/meteorology/verification/spread-skill` | RMS Ensemble Spread vs Ensemble Mean RMSE karşılaştırması | `limit`, `offset` |
| 13 | `GET /api/v1/meteorology/verification/baselines` | Persistence ve (yalnız donmuşsa) Klimatoloji referans beceri skorları | `limit`, `offset` |
| 14 | `GET /api/v1/meteorology/verification/calibration-readiness` | Kalibrasyon hazırlık değerlendirmesi ve açık blokaj listesi | — |
| 15 | `GET /api/v1/meteorology/verification/coverage` | Edinim/çözümleme/eşleştirme paket kapsamı ve transfer baytları | `limit`, `offset` |
| 16 | `GET /api/v1/meteorology/verification/quality` | Doğrulama veri kalitesi ve strict as-of uygunluk muhasebesi | `limit`, `offset` |
| 17 | `GET /api/v1/meteorology/verification/limitations` | Makine-okunur bilimsel sınırlamalar ve kapsam sınırları | — |
