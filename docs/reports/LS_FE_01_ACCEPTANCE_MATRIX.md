# LS-FE-01 kabul matrisi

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
| Görsel kullanıcı kabulü | REVIEW_REQUIRED | Dört genişlik, TR/EN ve açık/koyu/sistem teması |
| Bilimsel doğrulama | NOT_RUN | Yazılım ve fixture testlerinden bağımsız |
