# AFET360 — DROUGHT-5 Uydu Kaynak Erişim ve Kimlik Doğrulama Kapısı Raporu

- **Faz:** `DROUGHT-5`
- **Doğrulama Tarihi:** `2026-12-24`
- **TLS Doğrulama:** `STRICT_ENABLED` (`ssl.create_default_context()`)
- **Kimlik Bilgisi Güvenliği:** Hiçbir hesap/token uydurulmadı; Git veya raporlara hiçbir kimlik bilgisi yazılmadı.

## 1. NASA Earthdata Kimlik Doğrulama Kapısı

- Yerel ortamda `.netrc` veya `EARTHDATA_TOKEN` bulunmamaktadır.
- **Sonuç:** **`AUTH_REQUIRED`**
- **Doğrudan Etkisi:** NASA Earthdata / AppEEARS gerektiren `MOD13C2.061` (0.05° küresel aylık CMG), `MOD11C3.061` (0.05° küresel aylık CMG) ve `NASA/USDA ALEXI ESI` ürünleri **indirilmedi** (`AUTH_REQUIRED` / `FEASIBILITY_ONLY`).

## 2. İzinli Açık Kaynak STAC/COG Erişim Matrisi

| Kaynak / Ürün | Sağlayıcı | Kimlik Doğrulama | Lisans | Erişim Durumu | Alt Küme (Subsetting) | Kullanım Kapsamı |
|---|---|---|---|---|---|---|
| `MOD13A1.061` (`modis-13A1-061`) | NASA LP DAAC / Microsoft Planetary Computer STAC + SAS COG | Yok (anonim SAS imzalama) | NASA Open Data Policy | `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` (`HTTP 206`) | Native 500m COG pencere okuma (`overview_level=None`) | 5 Türkiye agro-iklim pilot bölgesi (`2001–2025` gerçek veri) |
| `MOD11A2.061` (`modis-11A2-061`) | NASA LP DAAC / Microsoft Planetary Computer STAC + SAS COG | Yok (anonim SAS imzalama) | NASA Open Data Policy | `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` (`HTTP 206`) | Native 1km COG pencere okuma (`overview_level=None`) | 5 Türkiye agro-iklim pilot bölgesi (`2001–2025` gerçek veri) |
| `ESA_WorldCover_10m_2021_v200` (`esa-worldcover`) | ESA / Microsoft Planetary Computer STAC + SAS COG | Yok (anonim SAS imzalama) | `CC-BY-4.0` | `ACCESSIBLE_OPEN_COG_NATIVE_WINDOW` (`HTTP 206`) | Native 10m COG pencere okuma | 5 Türkiye pilot bölgesi kesirsel arazi örtüsü (`2021`) |
| `MOD13C2.061` / `MOD11C3.061` | NASA LP DAAC / Earthdata | Earthdata Login | NASA Open Data Policy | `AUTH_REQUIRED` | AppEEARS / CMR | Edilmedi (81 il wall-to-wall CMG kapsamı yok) |
| `NASA/USDA ALEXI ESI` | NASA SERVIR / USDA ARS | Portal / Auth | Open Scientific | `FEASIBILITY_ONLY` | — | Edilmedi; standart ESI üretilmedi |
| `CORINE Land Cover 2018` | Copernicus CLMS | CLMS Auth | Copernicus Open | `FEASIBILITY_ONLY_NOT_ACQUIRED` | — | Edilmedi |
| `ERA5-Land` (`DROUGHT-2R/3R/4R`) | Yerel salt okunur yeniden kullanım | Yok (`0 B` transfer) | Copernicus C3S | `LOCAL_READONLY_REUSE` | Ulusal `8.258` kara hücresi | Çapraz gösterge doğrulama + keşifsel buharlaşma kesri |

## 3. Kritik Teknik Bulgu: COG Overview Interpolasyonu

- Planetary Computer `modis-13A1-061` COG dosyalarının overview piramitleri (`overviews=[2, 4, 8]`) ara-değerleme (resampling) ile üretilmiştir; `overview_level=2` okumasında `pixel_reliability` kategorik bayrakları `{0, 1, 2, 3}` dışına taşarak `[0..7]` bozulmuş değerler ve NDVI `[-32768, 32767]` taşmaları üretmiştir.
- **Karar:** DROUGHT-5 genelinde **yalnızca native çözünürlükte (`overview_level=None`)** pencere okuma zorunlu kılınmıştır.
