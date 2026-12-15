# FL-FE-01 · İşlevsel kabul matrisi

| Alan | Sonuç | Kanıt ve sınır |
| --- | --- | --- |
| Branch izolasyonu ve backend koruma | PASS | PR #12 exact-head taban, ayrı worktree ve sıfır backend değişikliği. |
| Altı Next.js rotası | PASS | Production build ve fixture tarayıcı navigasyonu. |
| OpenAPI ve proxy allowlist | PASS | 32 GET, sorgu anahtarları, geçersiz yol ve tekrarlanan parametre testleri. |
| Katalog ve zaman anlamı | PASS · TEST_FIXTURE | Katalog filtresi ve seçili kayıtta bilinmeyen olay zamanı ile ayrı aktivasyon zamanı. |
| Olay, kaynak ve kanonik sayım | PASS · TEST_FIXTURE | Çalışma zamanı zarfı ve tarayıcı testi. |
| Atlas kontrolü ve kayıt seçimi | PASS · TEST_FIXTURE | Bbox, katman görünürlüğü, yaklaşık nokta sembolü, inspector. |
| Ulusal MVT / büyük geometri | PARTIAL | Kaynak sözleşmesi, z4–14, viewport sınırı ve 413 fixture kontrolü. Canlı PostGIS yüksek zoom ve payload ölçümü bekliyor. |
| SYGM, alternatif havza ve pilot ayırımı | PASS | Map manifesti ve coğrafi sözleşmeyle eşlendi. |
| Analiz kapsamı | PASS · TEST_FIXTURE | 2.000 satır sınırı, eksik olay zamanı, muhasebe doğrulaması, MODEL_NOT_TRAINED ve CLUSTERING_NOT_RUN. |
| Kaynak ve kalite gösterimi | PARTIAL | Lisans sicili, kalite kuralı ve dedup özeti. Ayrı Q09 batch/DB ile Q10 durumu API’de sunulmuyor. |
| Hata, boş sonuç, retry | PASS · TEST_FIXTURE | Boş üretim, 503, 413 ve doğrulanamayan payload için ayrı durumlar. |
| İptal ve yanlış kapsamı önleme | PASS | AbortSignal aktarımı, sorgu değişiminde önceki isteğin iptali, eski yanıtın yalnız aynı sorguda gösterimi. |
| TR/EN, klavye ve responsive | PASS · TEST_FIXTURE | Tema ve dil geçişi, 44 px kontroller, skip link, Escape, 390/768/1440 genişlik kontrolleri. |
| Canlı katalog, PostGIS, yeniden başlatma | BLOCKED | Docker ve kalıcı Flood DB erişimi yok. |
| Lisans ve model kapıları | OPEN | DFO lisansı ve GFD erişimi açık. MODEL_NOT_TRAINED ve CLUSTERING_NOT_RUN korunur. |
| Bilimsel saha geçerlemesi | NOT_RUN | Yazılım ve fixture denetiminden ayrı. |
| Kullanıcı görsel kabulü | USER_VISUAL_ACCEPTED | 15 Aralık 2026’da kullanıcı [PR #13](https://github.com/ErdemYy/AFET360/pull/13) üzerindeki altı ekranın görsel kabulünü açıkça onayladı. Görsel referans commit’i 8cdc22f486ab1c16030df7d30ae4a1216e8f4902. PR durumu OPEN / DRAFT. |

Görsel parite ayrı [tasarım kabul matrisinde](FL_FE_01_EARTHQUAKE_PARITY_MATRIX.md) izlenir.
