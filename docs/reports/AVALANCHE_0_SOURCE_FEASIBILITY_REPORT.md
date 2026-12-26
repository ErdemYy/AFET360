# AFET360 — AVALANCHE-0 Veri Kaynağı Fizibilite ve Mevcut Varlık Denetim Raporu (`AVALANCHE_0_SOURCE_FEASIBILITY_REPORT`)

**Tarih:** 2026-12-26 · **Yeni Dış Veri Transferi:** `0 B` (`<= 20 MiB` bütçe uyumlu) · **TLS Doğrulaması:** Açık

## 1. Mevcut AFET360 Veri Varlıklarının Salt Okunur Yeniden Kullanım Denetimi

AVALANCHE-0 kapsamında hiçbir ham veri tekrar indirilmemiş, diğer modüllerde **0 runtime değişikliği** yapılmıştır:

| Mevcut AFET360 Varlığı | Kaynak Modül | Yerel Doğrulanan Kapsam | Çığ Modülünde Kullanım Sınırı |
| --- | --- | --- | --- |
| `AvalancheMeteorologicalFeatureHandoff` (`met7r.avalanche_handoff.v2`) | Meteorology (`MET-7`) | 16 meteorolojik özellik şeması; 59 GHCN (`SNWD` 43/59, `SNOW` 0/59 -> `NULL`), 7 ISD saatlik istasyon (2023–2024) | SWE/yoğunluk `NULL` korunur; vadi/havaalanı istasyonları yüksek irtifa sırtlarını temsil etmez; `snow_transport_env_favorable` wind slab kanıtı değildir. |
| ERA5-Land Grup D Aylık Kar Arşivi (`1989–2025`, 444 ay) | Drought (`DROUGHT-6R`) | `8.258` geçerli kara hücresi (`0,10°` / ~9 km): `sd` (SWE), `sde` (kar derinliği), `rsn` (yoğunluk), `sf`, `smlt`, `snowc` | **Yalnız makro-klimatolojik kar varlığı bağlamıdır.** Aylık SWE, günlük kar tabakası kararlılığı veya stratigrafi ölçümü olarak **kesinlikle kullanılamaz**. |
| Copernicus DEM GLO-30 Pilot Arşivi | Terrain (`Phase 3C`) & Landslide (`LS-3`) | Muğla 6 pafta + 4 COG (`EPSG:32635`); Rize/Doğu Karadeniz 2 pafta (`N40_00_E040_00`, `N41_00_E040_00` DEM+WBM) | Kısmi pilot kapsamıdır; Doğu Anadolu ve Toroslar AV-1'de edinilecektir. |
| 81 İl Sınırları & Ulusal Grid Crosswalk'ları | Meteorology (`MET-1`) | `geoBoundaries ADM1 TUR` (`780.043,46 km²`, SHA-256 doğrulanmış), ERA5 `0,25°` (`1.467`), ERA5-Land `0,10°` (`8.258`), geçici `10 km` (`8.285`) | İdari/makro indeksleme içindir; `10 km` veya `0,10°` çığ başlangıç alanı çözünürlüğü değildir. |
| ESA WorldCover 2021 `10 m` Pilotu | Drought (`DROUGHT-5`) | 5 pilot pafta (`CC-BY-4.0`) | Ağaç örtüsü sınıfı (10) sağlar; tam dağ kuşağı AV-1'de tamamlanır. |

## 2. Harici Kaynak Fizibilite Özeti (14 Kaynak)

- **Doğrudan Açık / Atıfla Uygun (`OPEN_VERIFIED`):** Copernicus DEM GLO-30, Sentinel-1 GRD, Sentinel-2 L2A, ESA WorldCover 10 m, NOAA GHCN/ISD, geoBoundaries ADM1.
- **Hesap ve Lisans Onayıyla Uygun (`AUTH_AND_TERMS_REQUIRED`):** ERA5, ERA5-Land (CDS kuyruk kısıtı ve `2022-09..2024-02` bilinen aylık birikim hatası dikkate alınarak), MODIS `MOD10A1`/`MYD10A1` v061.
- **Share-Alike Koşullu (`OPEN_WITH_SHAREALIKE`):** OpenStreetMap (`ODbL 1.0`) — açık erişim ile yeniden dağıtım yetkisi ayrıdır.
- **İzin Kapısında Engelli (`BLOCKED_PERMISSION_REQUIRED`):** AFAD TABB tarihsel çığ arşivi, MGM yüksek irtifa kar/rüzgâr/sıcaklık arşivi, telifli akademik envanter tabloları.
