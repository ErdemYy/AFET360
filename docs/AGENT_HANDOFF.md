# AFET360 ajanlar arası devir teslim

**25 Kasım 2026 · Europe/Istanbul**

| Alan | Değer |
| --- | --- |
| Son ajan | OpenAI Codex |
| Son kabul | Phase 2C ACCEPTED / CLOSED |
| Aktif geliştirme | Faz geçişi bekleniyor |
| Sonraki faz | Phase 2D NOT_STARTED |
| Git | Private `main`. Başlangıç `f8b0999171963b8f439f40ddf5cf9786f891b935`. Phase 2C checkpoint ve uzak CI kanıtı kabul kaydında izlenir. |

Phase 2C, NASA FIRMS VIIRS erişimi, uydu termal tespitleri ve salt okunur gözlem API'sini kapsar. Açılan yüksek öncelikli CSV gözlem kimliği ve credential taşıma bulguları düzeltildi. Son 127 hedefli vaka, 23 vaka regresyonu, Security profili, izole operasyon smoke, Ruff, mypy, sözleşme drift ve şema drift kontrolleri geçti. Önceki 166 test ve izole recovery kayıtları Antigravity tesliminde saklıdır. [Bağımsız denetim](reports/PHASE_2C_CODEX_AUDIT.md) · [Kabul kaydı](reports/PHASE_2C_ACCEPTANCE.md) · [Önceki teslim](reports/PHASE_2C_REPORT.md)

PostgreSQL `0006_firms_observations` head ve aynı volume ile çalışır. Web, API, worker ve scheduler yerelde aktiftir. FIRMS ve Open-Meteo otomatik toplaması kapalıdır. Üç gerçek pilot CSV başlıktan oluşur, üç hash ve revizyon zinciri çevrimdışı eşleşti. Pozitif persistence ve detail yalnızca izole fixture ile görüldü. Meteoroloji `3 / 3 / 1314` ve lineage korunur.

Codex ve Antigravity aynı Graphify 0.9.118 grafını kullanır. İzinli kaynaklar artımlı güncellendi, doğrulama sayıları QA'dadır. Ham veri, yerel secret, log ve çıktılar Git/Graphify dışında tutulur. [Graphify iş akışı](GRAPHIFY_WORKFLOW.md) · [QA](qa/phase-2c-codex-audit/verification.json)

Bilimsel kullanım için `coverage_status=UNKNOWN`, negatif etiket sayısı sıfır ve `as_of_eligible=false`. Gerçek pozitif gözlem, swath/bulut kanıtı ve Muğla resmî sınır lisansı açıktır. NASA yeni Suomi-NPP teslimini 2 Kasım 2026'da sonlandırdı. Tarihsel kart korunur. 30 Kasım Open-Meteo grid geçişinden sonra Phase 2B girdileri yeniden doğrulanmalı. Worker attempt retention ve Docker Exited 255 kök nedeni açıktır. [Risk kaydı](RISK_REGISTER.md)

Phase 2D için ayrı kullanıcı başlangıç onayı gerekir. Öneri AFAD/USGS erişim, kullanım hakkı ve katalog meta-model hazırlığını kapsar. [Kapsam önerisi](reports/PHASE_2C_CODEX_AUDIT.md#phase-2d-kapsam-önerisi)

Kalıcı rol paylaşımı AGENTS.md'dedir. Antigravity backend, veri ve altyapıdan sorumludur. Codex frontend, görselleştirme, mimari değerlendirme ve bağımsız kod denetiminden sorumludur.
