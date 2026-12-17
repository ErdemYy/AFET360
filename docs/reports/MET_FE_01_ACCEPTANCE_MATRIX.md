# MET-FE-01 inceleme matrisi

| Kabul alanı | Durum | Kanıt veya açık iş |
| --- | --- | --- |
| Checkpoint ve izole dal | PASS | PR #29 HEAD ve başlangıç CI GitHub üzerinden eşleşti |
| OpenAPI GET envanteri | PASS | 140 GET, canlı HTTP sözleşmesi ve rota matrisi |
| 12 rota / ana harita | PASS | Başlık ve araştırma kapsamı smoke, ana harita bağlantısı |
| Veri kapsamı, kaynak, QC | REVIEW_REQUIRED | Read-only veri görünümleri ve metadata. Canlı PostGIS sonuçları doğrulama bekliyor |
| Empty, NULL, 503 | Fixture + gerçek 503 | API bağlantısı, ayırt edilen boş ve eksik alanlar, yeniden deneme |
| Grafikler ve filtreler | REVIEW_REQUIRED | Fixture’da tahmin–gözlem saçılımı ve API filtresi. Diğer dolu grafiklerin tarayıcı verisi açık |
| Tarihsel ve araştırma sınırları | REVIEW_REQUIRED | Bilimsel bayraklar ve modül bağlamı. Bilimsel doğrulama `NOT_RUN` |
| Tüm ayrık araştırma özellikleri | PARTIAL | Rüzgâr gülü, ayrı sürekli fan bandı, tam profil/station alias katalog akışları ve bazı kayıt ilişkileri açık. [API matrisi](MET_FE_01_API_PARITY_MATRIX.md) |
| TypeScript, ESLint, Vitest ve production build | Yerel kalite | Vitest 12 test. Son exact-head sonucu PR kontrol sayfasında |
| Beş viewport | Tarayıcı QA | Dil, tema ve taşma ölçümü. [Görsel QA](MET_FE_01_VISUAL_QA_REPORT.md) |
| Tam WCAG AA | NOT_RUN | Klavye ile mobil menü, Escape, görünür odak, grafik tablo alternatifi kapsandı |
| Deprem / Flood / Heyelan regresyon | NOT_RUN | Tasarım kaynakları incelendi. Hedef tabanda bu araştırma ekranları yok |
| Dolu PostGIS | NOT_RUN | Docker Linux motoru erişilemedi |
| Backend ve migration farkı | PASS | 0 bilimsel motor, 0 API kaynağı, 0 migration |
| Graphify | NOT_RUN | Aynı graf politikası. MET-9 kapsamı doğrulanamadı |
| Görsel kullanıcı kabulü | BEKLENİYOR | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
