# AFET360 Phase 1 nihai kabul kaydı

**24 Kasım 2026 · ACCEPTED / CLOSED**

| Alt faz | Durum | Dayanak |
| --- | --- | --- |
| 1A | CLOSED | Platform ve kullanıcı manuel QA kabulü. [Teslim](PHASE_1A_REPORT.md) |
| 1A-R | CLOSED | Bilimsel pilot ve yöntem kabulü. [Teslim](PHASE_1A_R_REPORT.md) |
| 1B | CLOSED | Bilimsel sözleşmeler, zamansal bütünlük ve PostGIS. [Kabul](PHASE_1B_ACCEPTANCE.md) |
| 1C | CLOSED | Operasyonel temel ve güvenli yerel checkpoint. [Kabul](PHASE_1C_ACCEPTANCE.md) |
| 1D | CLOSED | Full 19/19, 90 benzersiz test, izole DB restore ve yerel güvenlik. [Kabul matrisi](PHASE_1D_REPORT.md#phase-1d-kabul-matrisi) |
| Phase 1 genel | CLOSED | Kullanıcı, koşullar doğrulandığında yerel teknik kabulün kapatılmasına izin verdi. |

| Genel kabul alanı | Durum | Kanıt |
| --- | --- | --- |
| Yerel kurulum ve çalışan stack | PASS | Frozen bağımlılıklar, web/API 200, DB sağlıklı |
| Bilimsel sözleşmeler ve migration | PASS | Drift, 18 bilimsel tablo ve görünüm, izole ilişkisel regresyon |
| Operasyon ve güvenilirlik | PASS | Worker/scheduler recovery, idempotency, ayrık rol ve sağlık |
| Web ve API kontratı | PASS | Vitest, Playwright üretim build, iki kesinti ve toparlanma |
| Güvenlik ve kurtarma | PASS | Sır taraması, iki advisory sorgusu, iki başarılı izole restore |
| CI yapılandırması | PASS | Pinned workflow ve actionlint |
| Gerçek uzak GitHub Actions | NOT_RUN | Uzak repo ve yetkili çalıştırma bulunmuyor |
| Bağımsız temiz makine | NOT_RUN | Ayrı Windows dizininde temiz locked bağımlılık doğrulandı |

19 kalite kapısı, 90 benzersiz test, önceki QA bütünlüğü ve izole geri yükleme doğrulandı. Yerel teknik Phase 1 kabulü kaydedildi. Uzak GitHub Actions sonucu açık. Temel altyapı kapsamı, Phase 2 veri izinlerini veya gerçek bilimsel sonucu karşılamaz. Phase 2’de canlı veriden önce kaynak hazırlığı, lisans, erişim, yayın zamanı ve gözlem kapsamı kapıları bulunur. [Phase 2 hazırlık notu](../PHASE_2_READINESS.md)

Manuel incelemede [frontend](http://127.0.0.1:3000/), [operasyon özeti](http://127.0.0.1:8000/api/v1/operations), [Swagger](http://127.0.0.1:8000/docs) ve [QA](../qa/phase-1d/verification.json) kullanılabilir. Phase 1D ve Phase 1 kabulü kapatıldı. Kullanıcı yalnız Phase 2A başlangıcını ayrıca onayladı.
