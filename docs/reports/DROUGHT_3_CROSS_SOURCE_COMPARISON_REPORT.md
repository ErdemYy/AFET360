# AFET360 — DROUGHT-3 Çapraz Kaynak Karşılaştırma Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Kaynaklar Arası Karşılaştırma Durumu

| Kaynak / Referans | Kapsam | Durum | Temel Bulgular |
|---|---|---|---|
| **DROUGHT-2R V2 ERA5-Land SPI (`1991–2020`)** | 8.258 hücre × 6 pencere × 420 ay | `COMPARED` | `1991–2020` referansında $r = 0,938..0,966$, $\text{SPEI}-\text{SPI} \approx 0$; `2021–2025` değerlendirmesinde W12 `-0,1647`, W24 `-0,2464` kurak kayma. |
| **ERA5-Land Sağlayıcı `pev` (`228251`) vs FAO-56 Yakl. `ET0`** | 8.258 hücre, 1991–2020 | `COMPARED` | Ulusal ortalama `pev = 1.716,67 mm/yıl` vs `ET0 = 757,64 mm/yıl` (2,27× fark — açık su/tava ≠ referans çim). |
| **ERA5-Land Gerçek Buharlaşma (`e`) vs `ET0`** | 8.258 hücre, 1991–2020 | `COMPARED` | Ulusal ortalama `e = 542,24 mm/yıl <= ET0 = 757,64 mm/yıl`; su-kısıtlı İç Anadolu'da (Konya) `e = 374,0 mm ≈ P = 376,1 mm`. |
| **Thornthwaite (1948) Keşifsel PET vs FAO-56 Yakl. `ET0`** | 8.258 hücre, 1991–2020 | `COMPARED` | Ulusal ortalama `689,06 mm/yıl` vs `757,64 mm/yıl`; soğuk/yüksek Doğu Anadolu'da (Erzurum) Thornthwaite `502,8 mm` ile FAO-56'nın (`644,4 mm`) altında kalır. |
| **MGM Resmî Yıllık Özetleri (2023 İklim Raporu / 2024 Yağış)** | Ulusal yağış bağlamı | `CONTEXTUAL_ONLY` | V2 onarılmış ERA5-Land 2023 yağışı (`800,64 mm`, normal `702,52 mm`'nin `+%14,0` üzerinde) MGM'nin `+%11,9` ıslak yıl yönüyle uyumludur. Ham MGM/MEVBİS verisi edinilmemiştir. |
| **CHIRPS / GPCC / Bağımsız Uydu ET (MODIS/GLEAM)** | Dış yağış / ET ürünleri | `NOT_ACQUIRED` | Bütçe ve erişim/lisans kısıtları gereği bu fazda indirilmedi (`0 B`); bağımsız yer gerçeği iddiası yapılmaz. |
