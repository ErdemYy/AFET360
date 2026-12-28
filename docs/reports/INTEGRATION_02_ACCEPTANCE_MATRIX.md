# INTEGRATION-02 · Kabul matrisi

28 Aralık 2026 · **REVIEW_REQUIRED_WITH_LIMITATIONS** · [Taslak PR #67](https://github.com/ErdemYy/AFET360/pull/67)

| Denetim | Sonuç | Kanıt ve sınır |
|---|---|---|
| Kaynak ve izolasyon | PASS | [Yedi kabul sürümü ve ortak atalar](INTEGRATION_02_FRONTEND_REPORT.md). Backend, migration ve veri değişikliği yok. |
| Birleşik rotalar | PASS | [Rota matrisi](INTEGRATION_02_ROUTE_PARITY_MATRIX.md). Tek sunucu çifti ve izole DB. |
| GET karşılaştırması | PARTIAL | [API raporu](INTEGRATION_02_API_PARITY_REPORT.md). 742 tanım, 642 statik çağrı, tüm ayrıntı kimlikleri denenmedi. |
| TypeScript, ESLint ve Next.js | PASS | Yerel tsc --noEmit, eslint ve üretim build. Tip denetimi derleme sonrasında ayrı çalıştırıldı. |
| Vitest | PASS | 16 dosyada 70 test. |
| Playwright | PASS / SKIP | 23 geçti, 33 atlandı. Opt-in deprem arşivi, yerel görüntü ve hazır arazi koşulları. İl seçimi eklenince ortak navigasyon testi ve harita regresyonu ayrıca çalıştırıldı. Ortak sunucuda dört ek deprem testi geçti. Bunlar klavye gezinmesini ve yerel proxy kısıtlarını denetledi. |
| Erişilebilirlik ve bellek | PARTIAL | [Görsel QA](INTEGRATION_02_VISUAL_QA_REPORT.md). Uzun oturum, ekran okuyucu ve tüm cihazlar kapsam dışı kaldı. |
| Full / Integration / Recovery / Security | CI | Yerel Full çalıştırılmadı. Son HEAD için GitHub Actions koşusu ve kalite özeti PR #67 açıklamasında izlenir. Önceki SHA nihai kanıt sayılmaz. |
| INTEGRATION-01R | BLOCKED | Sabit güncellenmiş backend checkpoint'i bekleniyor. |
| Kullanıcı görsel kabulü | REVIEW_REQUIRED | Türkiye haritası, Afetler menüsü ve yedi ekran grubu kullanıcı tarafından incelenmeli. |
| Bilimsel doğrulama | NOT_RUN | Yazılım kontrolleri bilimsel kabul sağlamaz. [Açık sınırlamalar](INTEGRATION_02_LIMITATIONS_REGISTER.md). |
