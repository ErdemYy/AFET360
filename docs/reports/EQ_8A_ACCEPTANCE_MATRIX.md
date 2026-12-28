# EQ-8A kabul matrisi

1 Aralık 2026 · **ACCEPTED / CLOSED**. Görsel kullanıcı kabulü ve teknik kapanış doğrulandı.

| # | Kontrol | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | Backend freeze | PASS | `0ad7dd10` ile backend, migrations, sözleşme, script ve Python kilidi diff'i boş |
| 2 | Worktree izolasyonu | PASS | Diğer üç çalışma ağacının HEAD'leri başlangıç/son eşit, ayrı test ve deprem konteynerleri |
| 3 | Wildfire indirmesi | PASS | Yeni edinim yok, otomatik toplama kapalı |
| 4 | Gerçek runtime | PASS | PostGIS/health 200, üç yerel arşiv snapshot'ı |
| 5 | OpenAPI sözleşmesi | PASS | 11 GET yolu, snapshot/run sorgu parametreleri ve Zod |
| 6 | Tasarım sistemi | PASS | Tema token'ları, tipografi, araştırma durumu, kademeli bilgi düzeni |
| 7 | Marka | PASS | AFET360 işareti ve mevcut ikon/font dizisi |
| 8 | Koyu tema | PASS | Edge 1920, 1440 ve 390 px görseli |
| 9 | Açık tema | PASS | Edge 1280 ve 768 px görseli |
| 10 | TR | PASS | TR sayı/tarih, arayüz ve backend uyarıları |
| 11 | EN | PASS | EN sayı/tarih, arayüz ve backend uyarıları |
| 12 | Araştırma navigasyonu | PASS | Yerel bağlantılar, planlanan alanlar ve eski platform katmanı |
| 13 | Gerçek Genel Bakış | PASS | Katalog, gerçek AOI kutusu, analiz dönemi, kesim, provenans, Mc |
| 14 | Snapshot seçimi | PASS | Üç üyelik sayısı, URL ve yeniden yükleme |
| 15 | Yetenek gezgini | PASS | 23 kayıt, doğrulama/araştırma/fizibilite/uygulanmadı durumları |
| 16 | Kaynak hazırlığı | PASS | Dokuz kapı, dört engel, lisans, TLS ve atıf |
| 17 | Bilimsel uyarılar | PASS | API'nin TR/EN uyarıları ve false bayrakları |
| 18 | ISC araştırma kapısı | PASS | Loopback, no-store, kapalı cross-site, özet DTO, görünür fail-closed kuralı |
| 19 | Loading | PASS | Geciktirilmiş fixture ve yükleniyor durumu |
| 20 | Empty | PASS | Boş uzlaştırma/tamlık/AOI kaydında ölçü uydurulmadı |
| 21 | Error | PASS | 503, sınırlı retry ve şema hatası |
| 22 | Offline | PASS | Önceki doğrulanmış görünüm, offline işareti ve çevrimiçi toparlanma |
| 23 | Duyarlı düzen | PASS | Beş genişlikte taşma kontrolü |
| 24 | Klavye erişilebilirliği | PASS | İçeriğe geç, açıklama açma, odak ve erişilebilir ad |
| 25 | Azaltılmış hareket | PASS | Sistem tercihiyle geçiş süresi 0 sn |
| 26 | Graphify | PASS | 310 kapsam hash'i, yerel AST ve CSS/OpenAPI ilişki doğrulaması |
| 27 | Gerçek tarayıcı QA | PASS | İki canlı Edge testi, beklenmeyen konsol veya HTTP hatası yok |
| 28 | Görsel kanıt | PASS | Beş viewport ve kaynak merkezi ekran görüntüsü |
| 29 | Üretim build | PASS | Next.js 16.4.6, yerel üretim sunucusu |
| 30 | TypeScript | PASS | Strict typecheck ve build |
| 31 | Frontend testleri | PASS | Vitest 16, platform 3 Playwright, EQ-8A 4 Playwright |
| 32 | Backend regresyon | PASS | İzole DB üzerinde Selector döngüsüyle 261/261 |
| 33 | Güvenlik denetimi | PASS | Birleşik Full'da Gitleaks, JS/Python audit ve Actionlint geçti. Üç tarihsel yanlış pozitif için commit ve satır doğrulaması. |
| 34 | Review CI | PASS | `46af47e` · [46742065120](https://github.com/ErdemYy/AFET360/actions/runs/46742065120) |
| 35 | EQ-8B NOT_STARTED | PASS | Fizibilite belgesi hazır, atlas rotası uygulanmadı |
| 36 | Main merge yapılmadı | PASS | İnceleme commit'i yalnız EQ dalında |

Çalıştırılmayan veya ayrı yürütülen doğrulamalar [kapanış raporunda](EQ_8A_CLOSURE_REPORT.md) ayrıntılıdır. EQ-0–EQ-7R ACCEPTED/CLOSED. EQ-8B kullanıcı onayıyla ayrı fazda yürütülür.
