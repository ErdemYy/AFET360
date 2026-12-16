# AFET360 — MET-6 Veri Kalitesi ve Bilimsel Doğrulama Raporu

**Tarih:** 2026-12-16

- **Gerçek Pilot Doğrulaması:** 4 vaka JSON dosyası (`59.546 B`, TLS doğrulamalı, SHA-256 hash kayıtlı). 120 profil-saatte toplam **231** yeraltı basınç seviyesi (`height_agl_m < 0` veya `p > p_sfc`) başarıyla dışlandı.
- **Çözünürlük Kapısı:** Çankırı (`738 m MSL`) vakasında 21/24 saatte yerüstü seviye sayısı < 8 olduğu için SRH sahte üretilmedi (`INSUFFICIENT_VERTICAL_RESOLUTION`).
- **Sentetik vs Gerçek Test Ayrımı:**
  - *Sentetik analitik testler:* Dağlık yeraltı dışlama, mükerrer basınç reddi, yoğun 14-seviyeli dönen hodografta pozitif Bunkers SRH, 3 geçişli terselme donma seviyesi, eksik LCL ile STP reddi.
  - *API / sözleşme testleri:* 15 salt okunur endpoint'in 503 (DB kapalı), 200 (boş DB = `0` canlı kayıt, offline pilot sayıları karıştırılmaz) ve `NULL` yıldırım/dolu/olasılık garantileri.
- **Graphify:** `NOT_RUN` (tek-graf politikası korundu).
- **Frontend (`apps/web/`):** `0` dosya değişikliği.
