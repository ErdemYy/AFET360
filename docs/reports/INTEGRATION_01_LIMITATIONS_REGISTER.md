# AFET360 — INTEGRATION-01 Açık Teknik ve Bilimsel Sınırlamalar Kaydı

**Tarih:** 28 Aralık 2026  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Bilimsel Sınırlamalar
1. **Model Eğitimi ve Kalibrasyon Yoktur:** Hiçbir afet modülünde ulusal ölçekte eğitilmiş ve kalibre edilmiş operasyonel tahmin modeli yoktur (`MODEL_NOT_TRAINED` / `NOT_MODEL_READY` / `NOT_CALIBRATED`).
2. **Resmî Uyarı Yetkisi Yoktur:** Tüm modüllerde `official_warning = false`, `forecast_active = false`. AFET360, AFAD veya MGM yerine geçmez.
3. **Lisans ve Kurumsal Erişim Engelleri:** MTA 1:25.000 heyelan/jeoloji envanteri (`PURCHASE_REQUIRED`), MGM MEVBİS istasyon verileri (`PURCHASE_REQUIRED`), DFO Flood Records (`LICENSE_REVIEW_REQUIRED`) ve AFAD yeniden dağıtım izinleri açık kalmaktadır.
4. **Pilot vs Ulusal Kapsam Ayrımı:** Çığ (6 dağlık pilot AOI), Heyelan (Doğu Karadeniz pilotu), Tsunami (2B LSWE pilot havzaları, yakın kıyı LiDAR yok) ve Orman Yangını (Muğla pilotu, ayrı Kaggle VIIRS hattı) ulusal kapsamlı kalibre modeller değildir.
5. **Cross-Hazard Nedensellik Sınırı:** 11 cross-hazard sözleşmesi yalnızca veri ve değişken eşleme standardıdır; birlikte görülme nedensellik kanıtı değildir.
6. **Temporal `as-of` Sınırı:** Open-Meteo ve reanaliz serilerinde `as_of_eligible = false` korunur; `retrieved_at` asla tahmin ihraç zamanı yerine kullanılmaz.

## 2. Teknik Sınırlamalar
1. **Eksik Lokal Artifact'lar (`ARTIFACT_NOT_FOUND`):** `landslide_ls3_terrain_summary` ve `earthquake_eshm20_hazard_manifest` ilgili yollarda bulunamamış, uydurulmadan karantinaya kaydedilmiştir.
2. **İzole Test DB Kapsamı:** Gerçek artifact içe aktarımları yalnızca geçici izole PostGIS veritabanında (`afet360_int01_postgis`) test edilmiştir; kalıcı üretim DB doldurulmamıştır.
3. **Frontend Birleştirmesi Kapsam Dışıdır:** `apps/web/` dosyaları `0` değişiklikle korunmuştur; 7 modülün tek arayüzde birleştirilmesi `INTEGRATION-02` aşamasının kapsamındadır.
4. **Wildfire İzolasyonu:** Orman yangını Kaggle/Drive hattı (son bilinen referans `PKG-26`, `158/293`, ~%80,6664 — güncel varsayılmaz) bu entegrasyonun dışındadır.
