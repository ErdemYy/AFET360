# AFET360 — LIVE-0R HTTP Edinim Sertleştirme QA Raporu

**Tarih:** 29 Aralık 2026  
**Dal:** `antigravity/live1-continuous-acquisition` (Taban: PR #68 `a49d23750ab8bceb8e1f52cad1a56c41d37ff27e`)  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Kapatılan LIVE-0R Kusurları (`apps/api/afet360_api/live/ingestion.py`)

| # | Tespit Edilen Kusur (LIVE-0) | Uygulanan LIVE-0R Düzeltmesi | Doğrulama Testi |
| :---: | --- | --- | --- |
| 1 | Tam yanıt belleğe alındıktan sonra boyut kontrolü (`resp.content`) | `client.stream("GET", ...)` + `resp.iter_bytes()` ile indirme sırasında parça bazlı akış kontrolü | `test_live0r_streaming_budget_content_length_and_failed_byte_accounting` (PASS; 12+12=24 B'da durdu, 3. parçayı okumadı) |
| 2 | `Content-Length` ön kontrolü eksikti | Gövde okunmadan önce `Content-Length > max_response_bytes` veya bütçe aşımı kontrolü (`ResponseSizeExceededError` / `TransferBudgetExceededError`) | `test_live0r_streaming_budget_content_length_and_failed_byte_accounting` (PASS) |
| 3 | Başarısız ve yeniden denenen transferlerin byte muhasebesi eksikti | `total_transfer_bytes`, `failed_transfer_bytes` ve `retried_transfer_bytes` her denemede gerçek akış byte'ı ile güncellenir | `test_live0r_streaming_budget_content_length_and_failed_byte_accounting` (503 retry 32 B muhasebe PASS) |
| 4 | Sıkıştırma bombası (decompression bomb) koruması yoktu | Sert `max_decompressed_bytes` ve `max_decompression_ratio` (64 KiB üzeri) koruması (`DecompressionBombError`) | `test_live0r_decompression_bomb_protection` (200 KiB gzip PASS) |
| 5 | `HTTPStatusError` genel yakalaması nedeniyle retry edilemeyen 4xx cevapları tekrar deneniyordu | Yalnız `RETRYABLE_HTTP_STATUS_CODES = {408, 429, 500, 502, 503, 504}` yeniden denenir; 400/401/403/404/422 1. denemede anında sonlanır | `test_live0r_non_retryable_4xx_and_retry_after_http_date` (PASS; 5 durum kodu × `attempts == 1`) |
| 6 | `Retry-After` yalnız tam sayı saniye destekliyordu | `parse_retry_after_seconds` hem delta-saniye hem RFC 7231 HTTP-date formatını destekler ve üst sınırla kısıtlar | `test_live0r_non_retryable_4xx_and_retry_after_http_date` (PASS) |
| 7 | `follow_redirects=True` hedef doğrulaması olmadan yönlendirme izliyordu | `follow_redirects=False` + elle sınırlı yönlendirme döngüsü (`max_redirects=5`), her hopta `validate_endpoint_url` zorunlu | `test_live0r_endpoint_validation_ssrf_and_post_redirect_guard` (PASS; izin dışı host reddedildi) |
| 8 | SSRF / HTTPS / izinli host doğrulaması eksikti | `verify_tls=True` değiştirilemez, HTTPS zorunlu, gömülü kimlik bilgisi/loopback/özel IP/`localhost` reddedilir, kaynak bazlı `allowed_hosts` uygulanır | `test_live0r_endpoint_validation_ssrf_and_post_redirect_guard` (PASS) |
| 9 | Rate-limit bütçesi bellek içi tek aralıkla sınırlıydı | `PersistentRateLimitBudget` (kayan 60 sn RPM + günlük tavan) PostgreSQL `live.source_health.rate_limit_state_json` içinde kalıcı saklanır | `test_live0r_persistent_rate_budget_and_pagination` (PASS) |
| 10 | Sayfalama (pagination) yardımcısı eksikti | `fetch_paginated` (RFC 8288 `Link: rel="next"` veya callback, `max_pages` sınırı ve ortak byte/host/rate bütçesi) | `test_live0r_persistent_rate_budget_and_pagination` (PASS) |
| 11 | ETag/Last-Modified ve 304 tazelik semantiği | `If-None-Match` / `If-Modified-Since` gönderilir; `304 Not Modified` önceki gerçek gözlem/yayın/revizyon zamanını korur | `test_source_specific_freshness_thresholds_and_dynamic_recomputation` + DB QA (PASS) |

## 2. Güvenlik Değişmezleri

- `verify_tls=True` hiçbir koşulda devre dışı bırakılamaz.
- Hiçbir yeni üçüncü parti Python bağımlılığı eklenmemiştir (`httpx` + standart kütüphane).
