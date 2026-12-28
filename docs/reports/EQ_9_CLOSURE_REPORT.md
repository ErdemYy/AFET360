# AFET360 · EQ-9 kapanış raporu

4 Aralık 2026 · **EQ-9 ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**

Kullanıcının nihai kabulü kaydedildi. Kabul edilen ürün ve bilimsel kayıt referansı `8df260d596dc0fb0ff445b63d259690d016a2264`. Draft PR #7 bu SHA üzerinde doğrulandı. Review CI 47320297477 ve Push CI 47320287245 aynı SHA için SUCCESS ve ayrı ayrı 19/19 kalite kapısı sonucu verdi. [Review CI](https://github.com/ErdemYy/AFET360/actions/runs/47320297477) · [Push CI](https://github.com/ErdemYy/AFET360/actions/runs/47320287245)

| Alan | Nihai durum |
| --- | --- |
| EQ-9 | `ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS` |
| Deprem geliştirmesi | `FROZEN` |
| Yerel araştırma modülü | `LOCAL_RESEARCH_READY` |
| Açık üretim yayını | `NOT_AUTHORIZED` |
| Main birleşimi ve açık dağıtım | `NOT_PERFORMED` |
| Gelecekteki Wildfire entegrasyonu | `WAITING_FOR_WILDFIRE_COMPLETION` |

## Yeniden kullanılan kabul kanıtı

Sekiz araştırma yüzeyi, 82 salt okunur GET, 9/9 hedefli Edge ve Ana Harita gidiş-dönüş kontrolü, 34/34 tablo sayımı ile 17/17 içerik SHA-256 eşleşmesi ve önceki EQ-FI kanıtı kabulün temelidir. Kabul edilen EQ-9 CI koşularında 296/296 Pytest, 34/34 Vitest, migration drift ve izole backup-restore geçti. Yerel test, build, veri analizi ve ekran görüntüsü yeniden çalıştırılmadı. Kapanış değişiklikleri belgelerle sınırlıdır. Son kapanış SHA’sına ait CI ve Graphify doğrulaması kapanış kanıt dizininde tutulur. [EQ-9 raporu](EQ_9_REPORT.md) · [Kabul matrisi](EQ_9_ACCEPTANCE_MATRIX.md)

Dondurma, mevcut bilimsel backend `81086e704056a029a1162bd1cfdc755a90a06680`, kabul edilen frontend, migration zinciri, veri arşivi ve `afet360_eq_runtime_pgdata` volume’unu kapsar. Çalışma zamanı manifesti ve yerel kullanım kılavuzu geçerlidir. [Çalışma zamanı](../earthquake/EARTHQUAKE_RUNTIME_MANIFEST.md) · [Kullanım kılavuzu](../earthquake/EARTHQUAKE_USER_GUIDE.md)

## Belgelenmiş sınırlar

SA[1.00s] rasterı `BLOCKED_UPSTREAM`, doğrulanmış eğriler kullanılabilir. Parametrik STAI düzeltmesi ve Reasenberg `FEASIBILITY_ONLY`, Denizli `INSUFFICIENT_SAMPLE`, Sisam ve Midilli ETAS `REJECTED_SUPERCRITICAL`. ISC katkıları `LOCAL_RESEARCH_ONLY` ve kamuya sunum kapısı fail-closed. Bağımsız bilimsel doğrulama, fiziksel cihaz ve gerçek ekran okuyucu `NOT_RUN`. Kapsam dâhilindeki teknik kabul bu statüleri değiştirmez. [Kısıt sicili](../earthquake/EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)

Deprem geliştirme zinciri EQ-9 ile kapanmıştır. Wildfire tamamlanınca kullanılacak platform devri ve ayrı main birleşim/yayın yetkisi koşulları geçerlidir. [Platform devri](../earthquake/EARTHQUAKE_FINAL_PLATFORM_INTEGRATION_HANDOFF.md)
