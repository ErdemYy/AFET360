# INTEGRATION-02 · Kabul matrisi

28 Aralık 2026 · **REVIEW_REQUIRED_WITH_LIMITATIONS** · [Taslak PR #67](https://github.com/ErdemYy/AFET360/pull/67)

## Görsel kabul checkpoint’i

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır.

## Teknik doğrulama checkpoint’i

Teknik doğrulama için [PR #66](https://github.com/ErdemYy/AFET360/pull/66) INTEGRATION-01R sürümü `689ed627308e4c00b08adb4fc1473e735ed15ef9` kullanıldı. [Full CI 52337786134](https://github.com/ErdemYy/AFET360/actions/runs/52337786134) aynı SHA üzerinde SUCCESS, 19/19 PASS. Birleşik regresyon commit’i `4a95769c0c9199e17a87aa5bee4184306eaeaf62`.

Görsel kabul kaydı `7039a40f2416bcaf76bde9a31903997ec8a4543c` commitinde oluşturuldu. PR #67 son dokümantasyon HEAD’inin Full CI sonucu ayrıca PR üzerinde tutulur.

| Denetim | Sonuç | Kanıt ve sınır |
|---|---|---|
| Kaynak ve izolasyon | PASS | [Yedi kabul sürümü ve ortak atalar](INTEGRATION_02_FRONTEND_REPORT.md). Backend, migration ve veri değişikliği yok. |
| Birleşik rotalar | PASS | [Rota matrisi](INTEGRATION_02_ROUTE_PARITY_MATRIX.md). Tek sunucu çifti ve izole DB. |
| GET karşılaştırması | PARTIAL | [API raporu](INTEGRATION_02_API_PARITY_REPORT.md). 742 tanım, 642 statik çağrı, tüm ayrıntı kimlikleri denenmedi. |
| TypeScript, ESLint ve Next.js | PASS | Yerel tsc --noEmit, eslint ve üretim build. Tip denetimi derleme sonrasında ayrı çalıştırıldı. |
| Vitest | PASS | 16 dosyada 70 test. |
| Playwright | PASS / SKIP | 23 geçti, 33 atlandı. Opt-in deprem arşivi, yerel görüntü ve hazır arazi koşulları. İl seçimi eklenince ortak navigasyon testi ve harita regresyonu ayrıca çalıştırıldı. Ortak sunucuda dört ek deprem testi geçti. Bunlar klavye gezinmesini ve yerel proxy kısıtlarını denetledi. |
| Erişilebilirlik ve bellek | PARTIAL | [Görsel QA](INTEGRATION_02_VISUAL_QA_REPORT.md). Uzun oturum, ekran okuyucu ve tüm cihazlar kapsam dışı kaldı. |
| Görsel sürümün Full CI kontrolü | PASS | 19/19 kontrol geçti. Pytest 295, Vitest 70, Playwright 23 geçti ve 33 atlandı. İzole operasyon, kurtarma ve güvenlik kontrolleri geçti. |
| INTEGRATION-01R | PASS · CI ve entegrasyon testleri | #66 Full CI 19/19. Birleşik dalda `pytest tests/integration` 23/23 geçti. [API ve tarayıcı regresyonu](INTEGRATION_02_API_PARITY_REPORT.md). |
| Kullanıcı görsel kabulü | USER_VISUAL_ACCEPTED | 28 Aralık 2026 · PR #67 · `468746b` · [Görsel kapsam](INTEGRATION_02_VISUAL_QA_REPORT.md) |
| Ek deprem Playwright koşusu | FAIL / SKIP | Dolu geçici DB ile 32 testten 28 geçti, 3 başarısız, 1 atlandı. Bu koşu Full CI içindeki 33 atlamayı değiştirmez. |
| Bilimsel doğrulama | NOT_RUN | Yazılım kontrolleri bilimsel kabul sağlamaz. [Açık sınırlamalar](INTEGRATION_02_LIMITATIONS_REGISTER.md). |
