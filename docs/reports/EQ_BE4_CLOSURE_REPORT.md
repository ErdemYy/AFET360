# AFET360 — EQ-BE4 kapanış raporu

4 Aralık 2026 · Codex · `ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS`

## Kapanış kanıtları

| Kontrol | Sonuç |
| --- | --- |
| Dondurulan backend | Draft PR #7 ve yerel HEAD `81086e704056a029a1162bd1cfdc755a90a06680` eşleşti. |
| GitHub kalite kapıları | [Review CI](https://github.com/ErdemYy/AFET360/actions/runs/47306369622) ve [Push CI](https://github.com/ErdemYy/AFET360/actions/runs/47306362039) aynı SHA üzerinde `SUCCESS`. Teslimde 296 CI Pytest, 31 Vitest ve 28 canlı Earthquake Edge testi kayıtlı. |
| Canlı çalışma ortamı | `afet360_eq_runtime` veritabanı, `afet360_eq_runtime_pgdata` volume ve `eq_be4_advanced_scientific` migrasyonu doğrulandı. `/health/ready` PostgreSQL ve PostGIS için `AVAILABLE` döndürdü. Canlı OpenAPI'de 82 deprem GET rotası sayıldı. |
| Kalıcılık | Saklanan restart öncesi/sonrası kanıtlar karşılaştırıldı. 34/34 tablo sayısı ve 17/17 içerik özeti eşleşti. |
| Bilimsel ürünler | Teslim matrisi 252 eğri, 8 COG, yoğunluk ve MVT ile 15 STAI, bootstrap ve duyarlılık çalışmasını belgeliyor. [Kabul matrisi](EQ_BE4_ACCEPTANCE_MATRIX.md) |

## Belgelenmiş sınırlar

- `SA[1.00s]` harita ürünü `BLOCKED_UPSTREAM`, sayısal eğrileri `VERIFIED_AVAILABLE`.
- Dört kohortun STAI sonucu `EMPIRICAL_DIAGNOSTIC_ONLY`. Parametrik düzeltme ve Reasenberg `FEASIBILITY_ONLY`. Denizli `INSUFFICIENT_SAMPLE`.
- ISC verileri `LOCAL_RESEARCH_ONLY` ve kamuya sunum fail-closed. Eski EFEHR servisi `BLOCKED_TLS_CHAIN`.
- Bağımsız bilimsel doğrulama `NOT_RUN`. Yazılım, veri kalıcılığı ve API kanıtı teknik kabul kapsamındadır.

## Tekrar çalıştırılmayan kontroller

Bu kapanışta kayıtlı restart karşılaştırması ve GitHub kalite sonuçları kullanıldı. Yerel restore, restart ve dış kaynaktan yeniden edinim `NOT_RUN`.

EQ-FI görsel incelemesi ve kullanıcı kabulü ayrı kayıtta izlenir. EQ-9 `NOT_STARTED`.
