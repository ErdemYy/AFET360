# AFET360 — Phase FL-2 Hazırlık Raporu (Tarihsel Taşkın Olay Kataloğu)

**Tarih:** 14 Aralık 2026  
**Durum:** Yalnızca hazırlık belgesi (**FL-2 uygulaması, olay etiketi üretimi ve model eğitimi başlatılmamıştır**)

## 1. FL-2 Amaç ve Aday Kaynaklar
FL-2, Türkiye için çok kaynaklı, tekilleştirilmiş ve bilimsel kökenli bir **Tarihsel Taşkın Olay Kataloğu** oluşturmayı hedefler:
- **Copernicus EMS Rapid Mapping (CEMS):** Türkiye aktivasyonları (yüksek konumsal doğruluk, ancak yalnız büyük afetler — eksik kayıt != taşkın yok).
- **Global Flood Database v1 (2000–2018, CC BY-NC 4.0):** MODIS 250 m olay bazlı Türkiye alt kümesi (ticari olmayan kullanım).
- **Doğrulanmış Akademik Envanterler:** Koç & Thieken (2018), Haltas vd. (2020), Bozkurt 2021 hakemli yayınları.
- **Resmî Kurumsal Kaynaklar (Erişim/TLS Engeline Bağlı):** AFAD TABB (yerel TLS issuer hatası + kapalı API), SYGM 25 Havza Taşkın Yönetim Planı olay özetleri.

## 2. FL-2 Tasarım Sözleşmeleri (Ön Taslak)
- **Olay Kimliği (`event_uid`):** Deterministik `tr-flood-<YYYYMMDD>-<basin_code>-<short_hash>` anahtarı.
- **Tekilleştirme (Deduplication):** $\pm 3$ gün zaman penceresi + aynı alt havza / 25 km mekânsal tampon içinde çok kaynaklı kayıtların tek kanonik olaya bağlanması (`flood_event_sources`).
- **Geometri Kalite Statüleri:** `EXACT_POLYGON_SATELLITE`, `SUBBASIN_ASSIGNED`, `DISTRICT_CENTROID_APPROX`, `PROVINCE_ONLY_COARSE`.
- **Zaman Belirsizliği:** `occurred_at_precision` (`HOUR`, `DAY`, `MONTH`, `UNKNOWN`) ve `reported_at` ayrımı; haber kaynakları asla tek başına yer gerçeği (ground truth) kabul edilmez.
- **FL-2 Başlangıç Engelleri:** (1) FL-1 kullanıcı kabulü, (2) CEMS / GFD Türkiye olay listesinin sınırlı metadata keşfi, (3) AFAD TLS/kurumsal erişim kararı (olmadan da CEMS + GFD + hakemli literatürle kısmi katalog kurulabilir).
