# Geliştirme protokolü

1. Başlangıçta güncel Git durumu, [proje durumu](PROJECT_STATUS.md), ilgili ADR ve faz bağımlılıklarını kontrol et. Kullanıcı kapsam başlangıcını açıkça onaylar.
2. Kabul edilmiş davranışı sürdür. Yerel değişikliği amaca yakın tut. Bilimsel veya mimari karar değişirse ilgili kayıt ve referansları güncelle.
3. Hedefli doğrulamalar [test stratejisinden](TEST_STRATEGY.md) seçilir. Riskli değişiklik ilgili entegrasyon ve regresyon kontrolü gerektirir. Sonuçlarda komut, ortam, kapsam ve gerçek durum yazılır. Bilimsel geçerleme ayrı kayıttır.
4. Faz sonunda teslim, Git durumu, açık risk, manuel kontrol ve kararlar raporlanır. Kullanıcı kabul edince durum güncellenir ve uygun olduğunda Graphify grafı yenilenir. Sonraki faz bağımsız açık onay gerektirir.

| Durum | Anlam |
| --- | --- |
| REVIEW_REQUIRED | Teslim hazır ve kullanıcı değerlendirmesinde. |
| ACCEPTED | Kullanıcı belirtilen faz kapsamını açıkça kabul etti. |
| CLOSED | Kabul işlemleri ve son kayıtlar tamamlandı. |
| BLOCKED | Belirli bağımlılık veya karar fazı engelliyor. |

Phase 0 kabulü kapatıldı. Phase 0B, Phase 1 öncesi ayrı bir ortam ve Graphify hazırlığıdır. Faz raporunda ortam seçimi, çalıştırılan doğrulamalar ve kullanıcı işlemleri kaydedilir. Planlanan fazlar aktif durum kazanmadıkça yol haritasında plan olarak kalır. Commit, push, public repo, deployment ve global sistem değişiklikleri açık yetkiyle yürür. [AGENTS](../AGENTS.md)

Phase 1D ile merkezi kalite kapısı yerel doğrulama ve CI komutlarını birleştirir. Kullanıcı kabulünde gerçek sonuç, dış bağımlılık engeli, izole recovery, çalıştırılmamış uzak CI ve benzersiz vaka ayrımı rapora kaydedilir. [Kalite kapıları](QUALITY_GATES.md)
