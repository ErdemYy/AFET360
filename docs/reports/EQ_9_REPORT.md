# AFET360 · EQ-9 nihai teslim hazırlığı

4 Aralık 2026 · **EQ-9 ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS** · **LOCAL_RESEARCH_READY · FROZEN**. [Kapanış](EQ_9_CLOSURE_REPORT.md)

## Kapanış ve teslim kapsamı

EQ-FI, kullanıcının açık görsel kabulüyle **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS** olarak ayrı commit’te kapatıldı. EQ-9 sekiz araştırma yüzeyini, dondurulan bilimsel veriyi, kaynak haklarını, ortak platform gezintisini ve yeniden üretilebilirlik belgelerini doğruladı. Ürün uygulama kodunda değişiklik gerekmedi. [EQ-FI kapanışı](EQ_FI_CLOSURE_REPORT.md) · [EQ-9 kabul matrisi](EQ_9_ACCEPTANCE_MATRIX.md)

Canlı çalışma zamanı 82 salt okunur GET, üç kanonik snapshot ve üç sismisite çalışması, 26.052 küme üyeliği, beş artçı kohortu ve dört fiziksel ana şok, 15 gözlenen seri, beş holdout, 15 ileri bilimsel çalışma, 252 ESHM20 eğrisi, sekiz COG ve üç ASB14 kaydı sağlıyor. Bu sayıların paydaları birbirinden ayrıdır. Üç FK/manifest köken kaydı doğrulandı. [Nihai envanter](../earthquake/EARTHQUAKE_FINAL_MODULE_INVENTORY.md)

EQ-H1 `NOT_YET_PROVEN`, EQ-H2–H4 `PARTIALLY_SUPPORTED` ve EQ-H5 `RESEARCH_SCENARIO_ONLY`. SA[1.00s] rasterı ve eski EFEHR TLS kapısı engelli. SA[1.00s] eğrileri kullanılabilir. Parametrik STAI ve Reasenberg fizibilite, Denizli yetersiz örneklem, Sisam/Midilli süperkritik ETAS reddi. [Hipotez kanıtı](../earthquake/EARTHQUAKE_FINAL_HYPOTHESIS_EVIDENCE.md) · [Sınırlar](../earthquake/EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)

## Kalite kapsamı

| Kanıt | Bu oturumdaki durum |
| --- | --- |
| Yerel Edge | 9/9 hedefli gerçek runtime regresyon/smoke. Hazır arayüzde Ana Harita ↔ Deprem gidiş dönüşü, EN ve açık tema için ayrıca PASS. |
| API ve veri | Canlı OpenAPI deprem yolları ve HTTP yöntemleri sözleşmeyle eşleşti. Salt okunur rol yetkisi doğrulandı. Mevcut PostGIS’te 34/34 tablo sayısı ve 17/17 SHA-256 içeriği kayıtlı EQ-BE4 restart sonrasıyla eşleşti. |
| Dondurma | `81086e7` referansına göre bilimsel backend, migration ve bilimsel runtime araçları korunmuş. Uygulama değişikliği yok. |
| Yeniden kullanılan EQ-FI | Yerel 32/32 Edge, 34/34 Vitest, 4/4 Security, altı viewport, 16 otomatik Axe örneğinde 0 ihlal, önceden korunan 65 tasarım referansı. Atlas filtre 358 ms, MVT 76 ms medyan. |
| Kabul edilen EQ-9 CI | `8df260d` üzerinde Review 47320297477 ve Push 47320287245 SUCCESS, ayrı ayrı 19/19. Tam CI testleri ile yerel canlı test kapsamı ayrı tutulur. [Kapanış](EQ_9_CLOSURE_REPORT.md) |
| Yerelde tekrar edilmedi | Full/Integration, restore/restart, performans matrisi, tam görsel matris, gerçek ekran okuyucu ve fiziksel mobil cihaz. Bağımsız dış bilimsel doğrulama `NOT_RUN`. |

Graphify için 438 dosyalık EQ-FI başlangıç kapsamı denetlendi. İzinli proje ve teknik belge değişiklikleri yerel artımlı güncelleme kapsamındadır. Çalışma anındaki graf ve kaynak özetleri yerel `graphify-out/scope-manifest.json` içinde, CI ve hedefli QA kanıtı `.local/eq9-review/` altındadır.

## Faz durumları

EQ-0–EQ-7R ACCEPTED/CLOSED. EQ-8A–EQ-8F kapanmış teslim zinciridir, faza özgü belgelenmiş sınırlar geçerlidir. EQ-BE1 ve EQ-BE2 ACCEPTED/CLOSED, EQ-BE3 ACCEPTED/CLOSED — DOCUMENTED_PRODUCT_LIMITATION, EQ-BE4 ve EQ-FI ACCEPTED/CLOSED — DOCUMENTED_LIMITATIONS. EQ-9 ACCEPTED/CLOSED — DOCUMENTED_LIMITATIONS. [Proje durum kaydı](../PROJECT_STATUS.md)

## Platform ve yayın

Yerel araştırma ve yerel dahili demo hazır. Public production `NOT_AUTHORIZED`. ISC katkıları yerel araştırma ile sınırlı ve kamu sunumu fail-closed. Bağlantı, lisans ve veri sözleşmesi koşulları gelecekteki platform sürümünde ayrı denetlenir. Main merge ve public deployment uygulanmadı. PR #7 taslak olarak kalır. Wildfire araştırması bağımsızdır. [Platform entegrasyon devri](../earthquake/EARTHQUAKE_FINAL_PLATFORM_INTEGRATION_HANDOFF.md) · [Yeniden üretilebilirlik](../earthquake/EARTHQUAKE_REPRODUCIBILITY_GUIDE.md) · [Türkçe kullanıcı kılavuzu](../earthquake/EARTHQUAKE_USER_GUIDE.md)
