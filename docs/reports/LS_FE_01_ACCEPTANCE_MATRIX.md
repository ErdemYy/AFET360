# LS-FE-01 kabul matrisi

Yedi ekranın görsel kabulü 16 Aralık 2026 tarihinde topluca kaydedildi. Aşağıdaki ekran satırları teknik ve bilimsel inceleme durumlarını gösterir.

| Alan | Durum | İnceleme |
| --- | --- | --- |
| Genel Bakış | REVIEW_REQUIRED | 81 il, araştırma özeti ve PostGIS hata durumunu kontrol et |
| Atlas | REVIEW_REQUIRED | İl, opaklık, görünürlük, Türkiye merkezi, lejant ve klavye erişimini kontrol et |
| Envanter | REVIEW_REQUIRED | Kanonik ve kaynak görünümünü değiştir, il ve epizot filtrele |
| Arazi | REVIEW_REQUIRED_WITH_LIMITATIONS | Faktör, aday yamaç ve SoilGrids özetini aç. Canlı piksel desteği alanları sınırlı |
| Tetikleyiciler | REVIEW_REQUIRED_WITH_LIMITATIONS | Yıl hassasiyetli epizodu seç. Dolu canlı saatlik seri doğrulaması açık |
| Analiz | REVIEW_REQUIRED | Doğankent payını, 13 hazırlık kapısını, NULL ve model durumunu kontrol et |
| Kaynaklar | REVIEW_REQUIRED | Kaynak araması, lisans durumları ve açık engelleri kontrol et |
| Bağlı boş / erişilemiyor | TEST_FIXTURE | Boş sorgu sonucu ile HTTP 503 ayrı gözlemlendi |
| Üretim PostGIS ve izinli raster | BLOCKED | Yerel canlı PostGIS yok. Raster metadata mevcut, tile servisi yok |
| Görsel kullanıcı kabulü | USER_VISUAL_ACCEPTED | Erdem, 16 Aralık 2026, yerel frontend, `07c6f768015fbd85e3f1678522f093a440659709` |
| Bilimsel ve teknik genel durum | REVIEW_REQUIRED_WITH_LIMITATIONS | Canlı dolu PostGIS, arazi API eksikleri ve model doğrulaması açık |
| Raster sunumu | METADATA_ONLY | Raster metadata sunulur |
| Tam WCAG AA denetimi | NOT_RUN | Önceki hedefli erişilebilirlik kontrolleri görsel QA raporunda |
| Graphify kapsam doğrulaması ve güncelleme | NOT_RUN | Mevcut tek-graf politikası geçerli |
| Bilimsel doğrulama | NOT_RUN | Yazılım ve fixture testlerinden bağımsız |
