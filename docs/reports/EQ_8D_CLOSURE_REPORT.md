# EQ-8D kapanış incelemesi

Kullanıcı Artçı Deprem Laboratuvarı’nın görsel teslimini kabul etti. Teknik durum **REVIEW_REQUIRED**. Canlı EQ-8C regresyonlarını besleyen exact kayıtlar ve güncel retrospektif holdout hâlâ eksik. Kullanıcı EQ-8E çalışmasını ayrıca onayladı. [EQ-8D matrisi](EQ_8D_ACCEPTANCE_MATRIX.md)

## Güvenlik

Deprem HEAD geçmişi ve izlenen çalışma ağacı sıfır sınıflandırılmamış eşleşme verdi. Tüm referansları tarayan Gitleaks’in önceki 128 eşleşmesi `f99a7799` commit’indeki tek envanter blob’una ait. JSON’daki 292 anahtarın platform ve UTC edinim zamanından türetildiği yeniden doğrulandı. Kural yalnız kesin commit, dosya, blob SHA-256, rapor fingerprint’i ve doğrulanmış `pair_key` satırı birlikte eşleştiğinde uygulanır. Diğer dallara bir değişiklik gönderilmedi. Güncellenen tüm referans güvenlik taraması geçti. Kanıt `.local/eq8e-closure-security-verified/results.json`.

## Arşiv geri yükleme ve bilimsel kapsam

Yerel EQ-4 ve EQ-5 özetleri, donmuş kalıcı sözleşme için gereken tam analiz girdilerini, histogramları, kümeleri ve olay üyeliklerini taşımıyor. EQ-7R kanıtı önceki çalıştırma kimliklerini ve toplamları içeriyor. Canlı kalıcı EQ-4 ve EQ-5 envanterleri boş. Dört veri bağımlı tarayıcı kontrolünün üçü beklenen kalıcı analiz bulunmadığından başarısız, gecikmiş çalışma kontrolü ise boş envanter nedeniyle kurulum hatası verdi. Kanıt `.local/eq8e-review/recovery.xml`. Kalıcı kayıt geri yükleme ayrı backend takibindedir.

EQ-6 arşiv değerlendirmelerinde `etas_evaluation_semantics` ve `fixed_origin_multistep_forecast` yok. Sisam için arşiv 184, EQ-7R kanıtı 186 uygun olay bildiriyor. Kalıcı kayıt veya örneklem düzeltilmedi. Üye geometrisi, gözlenen zaman serisi, ortak Omori güven bandı ve Muğla ayrıştırması açık. Fixture karşılaştırma kanıtı, ekran okuyucu/WCAG ve cihaz/yayın performansı kapsamı matriste önceki durumunu korur. [Backend devri](../earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

> **EQ-BE1 Teknik Kurtarma Güncellemesi (3 Aralık 2026):** Sisam 184/186 farkı 2 sınır olayı (`60.29 km`, `61.19 km`) ile kanıtlandı ve çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2` (`186`) kalıcılaştırıldı; `5` retrospektif holdout (`[0.1, 30]` / `(30, 90]`, `as_of_eligible=false`) ve tüm EQ-8C kalıcı kayıtları kurtarıldı (Edge **28/28 PASS**). [Sisam Uzlaştırması](../earthquake/EARTHQUAKE_SAMOS_COHORT_RECONCILIATION.md) · [Holdout Raporu](../earthquake/EARTHQUAKE_HOLDOUT_RECOVERY_REPORT.md)
