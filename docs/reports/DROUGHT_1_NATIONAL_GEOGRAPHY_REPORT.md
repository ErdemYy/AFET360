# AFET360 DROUGHT-1 — Türkiye Ulusal Hidrolojik Coğrafya Raporu

**Tarih:** 17 Aralık 2026  
**Branch / Worktree:** `antigravity/drought-dr1-national-data-infrastructure` (`AFET360-Drought-DR1`)

## 1. Üç Ayrı Coğrafi Katman (İkame Edilemezlik Kuralı)

| Katman | Kaynak & Sürüm | Varlık Sayısı | Alan (Jeodezik WGS84 `km²`) | Onarılan Geometri | Yeni Transfer |
|---|---|---:|---:|---:|---:|
| **A. İdari İller (81 İl)** | `geoBoundaries-TUR-ADM1-gbOpen-v6.0` (salt okunur yeniden kullanım) | `81` | `780.043,46` (`toplam = birleşim`) | `0` | `0 B` |
| **B. Resmî Türkiye 25 Havzası** | SYGM / Tarım ve Orman Bakanlığı (katalog metadata) | `25` (yalnız kimlik/isim) | Açık poligon indirimi yok (**0 sahte poligon**) | N/A | `0 B` |
| **C. HydroBASINS Araştırma Alt Havzaları** | WWF HydroSHEDS `hybas_eu_lev06_v1c.zip` (salt okunur yeniden kullanım) | `115` kesişen havza | `780.018,82` (`%99,9968` Türkiye kapsaması; `24,65 km²` kıyı boşluğu) | `9` (orijinal & onarılmış SHA-256 ayrı) | `0 B` |

## 2. Geometri ve Alan QA Özeti

- Tüm alan hesapları **WGS84 jeodezik (`pyproj.Geod`)** ile `km²` cinsinden yapılmıştır (`EPSG:4326` derece² kesinlikle kullanılmamıştır).
- `0` boş geometri, `0` mükerrer `HYBAS_ID`, tüm geometriler `MultiPolygon` olarak normalize edilmiştir.
- `115` HydroBASINS Seviye 6 poligonunun **`45` tanesi sınır aşan (transboundary)** (`turkiye_fraction < 0,995`) ve **`16` tanesi kapalı havza (endorheic: `ENDO > 0`)** olarak etiketlenmiştir. Sınır aşan havzalarda tam havza alanı ile Türkiye içi alan ayrı tutulur; sınır dışı upstream alanı yok sayılmaz.
- Avrupa (`hybas_eu_lev06_v1c`) parçasının Türkiye'yi `%99,9968` oranında kapsadığı (Fırat–Dicle, Aras, Van Gölü dahil) ampirik olarak doğrulandığından ayrı `hybas_as` indirilmesine gerek kalmamıştır.
