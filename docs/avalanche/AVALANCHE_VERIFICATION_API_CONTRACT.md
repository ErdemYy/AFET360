# AFET360 — Çığ Model Doğrulama ve Hazırlık API Sözleşmesi (`AVALANCHE_VERIFICATION_API_CONTRACT`)

**Tarih:** 27 Aralık 2026 · **Sürüm:** `av8.model_verification.v1` · **Toplam Çığ Salt Okunur GET Sayısı:** `138` (`122` önceki korundu + `16` yeni `/verification/*`)

## 1. Salt Okunur Endpoint Listesi (`/api/v1/avalanche/verification/*`)

1. `GET /api/v1/avalanche/verification/overview`
2. `GET /api/v1/avalanche/verification/protocols`
3. `GET /api/v1/avalanche/verification/datasets`
4. `GET /api/v1/avalanche/verification/label-readiness`
5. `GET /api/v1/avalanche/verification/spatial-validation`
6. `GET /api/v1/avalanche/verification/temporal-validation`
7. `GET /api/v1/avalanche/verification/baselines`
8. `GET /api/v1/avalanche/verification/deterministic-metrics`
9. `GET /api/v1/avalanche/verification/categorical-metrics`
10. `GET /api/v1/avalanche/verification/probabilistic-metrics`
11. `GET /api/v1/avalanche/verification/runout-verification`
12. `GET /api/v1/avalanche/verification/uncertainty`
13. `GET /api/v1/avalanche/verification/calibration-readiness`
14. `GET /api/v1/avalanche/verification/prospective-capture-readiness`
15. `GET /api/v1/avalanche/verification/data-quality`
16. `GET /api/v1/avalanche/verification/limitations`

## 2. Güvenlik ve Davranış Garantileri

- **Yalnızca `GET`:** Yazma, eğitim tetikleme veya harici veri çekme endpoint'i yoktur.
- **Boş DB / DB Kesintisi:** Boş tabloda HTTP `200` + `database_status = CONNECTED_EMPTY`; DB erişilemezse fail-closed HTTP `503`.
- **Sentetik & Superseded Ayrımı:** Varsayılan olarak `is_synthetic = FALSE` ve `is_superseded = FALSE` filtreleri uygulanır.
- **Sayfalama:** `limit` (`1..200`), `offset >= 0`.
