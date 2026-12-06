# AFET360 — NASA AppEEARS `VNP13A1.002` Kimlik Doğrulama ve Bilimsel Eşdeğerlik Raporu (`pkg-03`)

**Tarih:** 6 Aralık 2026  
**Durum:** **`BLOCKED` (`APPEEARS_AUTH_REQUIRES_DEDICATED_LOGIN_TOKEN`)** — Tam-granül `~12,56 GiB` fallback kullanıcı onayı olmadan otomatik başlatılmamıştır.

---

## 1. Gerçek Kimlik Doğrulama ve Katalog Probu Bulguları

1. **Ürün Kataloğu (`GET /api/product/VNP13A1.002`):** **`HTTP 200`** — 4 zorunlu katman doğrulandı:
   - `500_m_16_days_NDVI` (`scale = 0,0001`, `fill = -15000`, `valid = [-1.0, 1.0]`)
   - `500_m_16_days_EVI` (`scale = 0,0001`, `fill = -15000`, `valid = [-1.0, 1.0]`)
   - `500_m_16_days_pixel_reliability` (`fill = -4`, `valid = [0.0, 11.0]`)
   - `500_m_16_days_VI_Quality` (`fill = 65535`, `valid = [0.0, 65534.0]`)
2. **Gerçek Görev Erişimi (`GET /api/task`, mevcut `.env` `EARTHDATA_TOKEN` ile):** **`HTTP 403`** (`You don't have the permission to access the requested resource`).
   - **Neden:** NASA AppEEARS, Earthdata Login (EDL) JWT `EARTHDATA_TOKEN` değerini doğrudan kabul etmez; kendi `POST /api/login` uç noktasından NASA Earthdata kullanıcı adı + parola (HTTP Basic Auth) ile alınan kısa ömürlü AppEEARS oturum token'ını gerektirir. Yerel `.env` ve kullanıcı dizininde `_netrc`/`.netrc` bulunmamaktadır.
3. **Bilimsel Eşdeğerlik Denetim Sözleşmesi (`evaluate_appeears_scientific_parity`):**
   - `apps/api/afet360_api/wildfire/vegetation_aoi.py` içinde birim testleriyle doğrulandı (`projection == "native"`, `resampling == "none"`, NDVI/EVI ortalama farkı `<= 1e-4`, yüksek kaliteli piksel sayısı farkı `0`, kompozit tarih eşleşmesi).
   - Gerçek AppEEARS görev teslimi ve canlı eşdeğerlik testi henüz yapılamadığı için **`NOT_EXECUTED_BLOCKED_ON_AUTH`** olarak kaydedilmiştir.

---

## 2. Kullanıcı İçin İki Güvenli Seçenek (Açık Onay Gerekir)

- **Seçenek 1 (Önerilen — ~%99 transfer tasarrufu, `~50–150 MiB`):** Kullanıcı kendi yerel `.env` dosyasına (sohbete yazmadan!) AppEEARS oturum token'ı (`APPEEARS_TOKEN=...`) veya yerel `%USERPROFILE%\_netrc` yapılandırması ekleyip AppEEARS pilotunu onaylar.
- **Seçenek 2 (Yedek — Mevcut Doğrulanmış Streaming, `~12,56 GiB`):** Mevcut `EARTHDATA_TOKEN` LP DAAC HDF5 streaming için geçerlidir (`20/240` tamamlandı). Kullanıcı `~12,56 GiB` ek transferi açıkça onaylarsa kalan `220` granül (`~1,1 MiB` kalıcı çıktı, `~30–50 dk`) yerelde streaming ile tamamlanabilir.
