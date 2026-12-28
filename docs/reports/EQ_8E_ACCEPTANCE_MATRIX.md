# EQ-8E kabul matrisi

**VISUAL_ACCEPTED**. Kullanıcı EQ-8E görsel teslimini kabul etti. Teknik ve bilimsel durum **REVIEW_REQUIRED**. [Kapanış incelemesi](EQ_8E_CLOSURE_REPORT.md)

| # | Ölçüt | Durum | Kanıt veya sınırlama |
| --- | --- | --- | --- |
| 1 | EQ-8D görsel kabulü | PASS | Kullanıcının açık onayı kaydedildi. |
| 2 | EQ-8D teknik kapanış | BLOCKED | Güncel holdout ve EQ-8C kalıcı kayıtları eksik. |
| 3 | Gitleaks farklı referans çözümü | PASS | Immutable blob, kesin fingerprint ve platform/UTC türetimi. |
| 4 | EQ-8C runtime geri yüklemesi | BLOCKED | Yerel özetler tam payload ve üyelikleri karşılamıyor. |
| 5 | EQ-8C regresyonu | BLOCKED | Üç beklenti başarısız, bir test boş envanterde kurulum hatası verdi. |
| 6 | Bilimsel backend freeze | PASS | API, model, OpenAPI ve migration diff’i boş. |
| 7 | Worktree izolasyonu | PASS | Değişiklikler deprem dalında. Kalite DB’si ayrı fixture. |
| 8 | Yer Hareketi Araştırmaları | PASS | Üretim rotası ve aktif menü. |
| 9 | Bilimsel Kaynak Merkezi | PASS | Üretim rotası ve aktif menü. |
| 10 | Tasarım tutarlılığı | PASS | Ortak AFET360 tipografi, panel, grafik, gezinme ve tema. |
| 11 | Gerçek hazard API | PASS | Donmuş GET, metadata ve yöntem yanıtları. |
| 12 | Veri seti seçimi | PARTIAL | Canlı tek veri seti. İki kayıt seçimi ve geciken yanıt fixture. |
| 13 | Sayısal tehlike eğrisi | BLOCKED | Eşik–aşılma noktaları yok. İki kayıt metadata kapsamındadır. |
| 14 | Yer hareketi ölçütleri | PASS | PGA birimi, SA periyodu, ölçüte bağlı boş durum. |
| 15 | Aşılma semantiği | PASS | Kayıtlı 50 yıllık olasılık. Yıllık hız ve dönüş periyodu ayrı. |
| 16 | Referans kaya koşulu | PASS | API kaynaklı Vs30 koşulu ve açık kullanım sınırı. |
| 17 | GMM senaryo doğrulaması | PARTIAL | Güncel senaryo API’de boş. Geçerli ve kapsam dışı durumlar fixture. |
| 18 | Uzaklık ölçütü | PARTIAL | Donmuş Rjb kimliği ve uyumsuz uzaklık reddi fixture ve birim testi. |
| 19 | Belirsizlik | PARTIAL | P16/P84 ve tau/phi/sigma alanları. Epistemik bant ve canlı senaryo eksik. |
| 20 | Mekânsal geçerlilik | PARTIAL | Doğrulanmış AOI koordinat kutusu. Tehlike rasteri yok. |
| 21 | ESHM20 | PARTIAL | DOI ve CC BY 4.0 metadata canlı. EFEHR erişimi TLS zinciri nedeniyle engelli. |
| 22 | Kaynak envanteri | PASS | API kapıları ve sağlayıcı siciliyle bağlı. |
| 23 | Kaynak hazırlığı | PASS | API erişim ve hak durumları görünür. |
| 24 | Lisans ve haklar | PASS | ISC yerel, GEM CC BY-SA, kısıtlı haklar. |
| 25 | Kaynak atfı | PASS | Yayıncı, sağlayıcı ve veri seti atıfları. |
| 26 | Veri kökeni | PARTIAL | Canlı uzlaştırma ve kanonik üyelik. Kesit–edinim bağı sınırlı. |
| 27 | Araştırma yöntemleri | PASS | Donmuş yöntem kataloğu ve canlı yetenek durumu. |
| 28 | Akademik referanslar | PASS | Proje literatüründeki bibliyografya ve DOI. |
| 29 | Hipotez kanıtı | PASS | Nihai incelemedeki EQ-H1–H5 statüleri. |
| 30 | Arşiv/runtime ayrımı | PASS | Metadata, arşiv, fixture, eksik ve canlı kapsam filtreleri. |
| 31 | Bilimsel uyarılar | PASS | TR/EN zorunlu uyarılar yetenek API’sinden. |
| 32 | Açık/koyu tema | PASS | İki rotada Edge kanıtı. |
| 33 | TR/EN | PASS | İki rotada dil ve sayı/tarih gösterimi. |
| 34 | Duyarlı düzen | PASS | 1920, 1440, 1280, 768, 390 ve 320 px. |
| 35 | Erişilebilirlik | PARTIAL | Klavye ve semantik tablo. Ekran okuyucu, fiziksel cihaz ve bağımsız WCAG NOT_RUN. |
| 36 | Hata durumları | PASS | Kesinti, şema, boş veri ve gecikmiş yanıt fixture’ları. |
| 37 | Tarayıcı QA | PASS | Üretim derlemesinde canlı ve ayrı fixture kanıtları. |
| 38 | Performans | PARTIAL | Yerel Edge ölçümü. Fiziksel cihaz ve yayın ortamı ölçümü yok. |
| 39 | Önceki ekran regresyonu | PARTIAL | Genel Bakış, Atlas ve Artçı Deprem. Kalıcı EQ-8C veri önkoşulu açık. |
| 40 | Güvenlik | PASS | Yerel GET izin listesi, origin, loopback, no-store ve kaynak hakları. |
| 41 | Graphify | PASS | İzinli dosya hash’i ve artımlı kaynak ilişkileri. |
| 42 | Güncel HEAD kalite CI | PASS | İnceleme dalının uygulama ve tetikleyici SHA’sı `e07f805` üzerinde push olayı 19/19 PASS. Belge güncellemesinin exact SHA denetimi PR kontrollerinde. [Koşu](https://github.com/ErdemYy/AFET360/actions/runs/46934513150) · [Draft kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks) |
| 43 | EQ-8F | PASS | NOT_STARTED ve fizibilite ayrı kayıtlandı. |
| 44 | Main merge | PASS | PR #7 taslak ve açık. |
