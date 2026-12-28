# AFET360 — INTEGRATION-01 Ortak Ulusal Coğrafya Altyapı Raporu

**Tarih:** 28 Aralık 2026  
**Kanonik Kayıt Modülü:** `apps/api/afet360_api/integration/geography.py` · `GET /api/v1/integration/geography/registry`

## 1. Temel Coğrafi Mimari İlkeleri
- **Ulusal Kapsam:** Türkiye `81` il (`TR-01..TR-81`), yatay kanonik CRS `EPSG:4326` (WGS84), bbox `[25.5, 35.8, 45.0, 42.2]`.
- **Tek Çözünürlüğe Zorlama Yasağı (`forced_single_resolution_prohibited = true`):** Her afet modülü kendi doğal (native) çözünürlüğünü ve düşey datumunu korur; kayıplı yeniden örnekleme yapılmaz.
- **Raster Depolama Politikası (`raster_bytea_storage_prohibited = true`):** Hiçbir GeoTIFF/COG/NetCDF raster dosyası PostgreSQL `BYTEA` sütunlarına yüklenmemiştir; veritabanında yalnızca doğrulanmış metadata ve SHA-256 işaretçileri tutulur.

## 2. Modül Bazlı Mekânsal Destek ve Kapsam Ayrımı

| Modül | Coğrafi Kapsam | Valid-Data Kapsamı | Doğal Çözünürlük & Grid | Düşey Datum | Sınır / Uyarı |
| --- | --- | --- | --- | --- | --- |
| `earthquake` | 81 il + çevre sismik zon | Katalog + diri fay + ESHM20 | Nokta/çizgi + ESHM20 `0,10°` | Kaynak hiposantr derinliği (km) | Bölgesel olasılıksal tehlike; parsel/bina mühendisliği değil |
| `flood` | 81 il + 25 ana havza | HydroBASINS L6/L8 + pilot DEM/HAND | Copernicus DEM `30 m` + vektör havza | EGM2008 | Kentsel 2B hidrolik su derinliği modellenmedi |
| `landslide` | 81 il + Doğu Karadeniz pilotu | Doğu Karadeniz `30 m` eğim birimleri | Copernicus DEM `30 m` | EGM2008 | MTA 1:25.000 envanteri `PURCHASE_REQUIRED` |
| `meteorology` | 81 il | GHCN istasyon + ERA5 `0,25°` + `10 km` grid | Native `0,25°` ve `10 km` araştırma gridi **ayrı** | İstasyon rakımı (m) / jeopotansiyel | MGM MEVBİS `PURCHASE_REQUIRED`; NWP `as_of_eligible=false` |
| `drought` | 81 il + 25 araştırma havzası | ERA5-Land `0,10°` (1989–2025) | `0,10°` (~9 km) korunur + konservatif crosswalk | ERA5-Land yüzey referansı | Aktif: SPI V2, SPEI V2, SSMI V2, SRI V3, Compound V2 |
| `avalanche` | Ulusal DEM + Doğu Anadolu pilot AOI | 6 dağlık pilot AOI (`30 m`) | Copernicus DEM `30 m` + WorldCover `10 m` | EGM2008 | Pilot AOI kapsamı **asla** ulusal çığ kapsamı gibi sunulmaz |
| `tsunami` | 28 kıyı ili (4 deniz) | GEBCO + EMODnet + DEM + 2B LSWE pilot | GEBCO `~450 m`, EMODnet `~115 m`, DEM `30 m` | MSL / LAT / EGM2008 / WGS84 açık ayrımı | Yakın kıyı LiDAR/multibeam yok; baskın tarama düzeyinde |
