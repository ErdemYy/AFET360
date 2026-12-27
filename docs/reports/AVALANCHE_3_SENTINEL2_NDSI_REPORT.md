# AFET360 — AVALANCHE-3 Sentinel-2 L2A NDSI Kar Örtüsü Raporu

**Tarih:** 27 Aralık 2026 · **Ürün:** `sentinel-2-l2a` (12 gerçek sahne, `PB 05.10`) · **İşlem Çözünürlüğü:** `20 m` (SWIR `B11` native hizalı)

---

## 1. Radyometrik ve Maskeleme Korumaları

- Formül: `NDSI = (Green - SWIR) / (Green + SWIR)` (`B03` 10 m → ortalama ile 20 m `B11` ızgarasına hizalandı; **20 m SWIR asla 10 m bağımsız gözlem gibi sunulmadı**).
- Ölçek ve ofset: `scale_factor = 1e-4`, `PB >= 04.00` için `additive_offset = -0.1000`.
- `SCL` (20 m, nearest-neighbor): Bulut (`8,9,10`), bulut/arazi gölgesi (`2,3`), su (`6`), nodata/doygun (`0,1`) geçerli kar paydasından çıkarıldı. Sıfır payda ve `NaN/Inf` değerler açıkça dışlandı.
- Eşik duyarlılığı (`0.20, 0.30, 0.40, 0.50`) literatür tabanlı araştırma parametresi olarak üretildi; Türkiye için doğrulanmış resmî eşik iddiası yapılmadı.

## 2. Gerçek 6 Pilot Sonuçları (`NDSI >= 0.40`, `Green >= 0.10`)

| Pilot Bölge | Kış Tarihi | Kış `f_valid` | Kış `f_target` | Yaz Kontrol Tarihi | Yaz `f_valid` |
| --- | --- | ---: | ---: | --- | ---: |
| Van / Bahçesaray | `2024-02-20` | `0,7827` | `0,5952` | `2024-08-23` | `0,0000` |
| Bayburt / Üzengili | `2024-02-11` | `0,9687` | `0,9428` | `2024-08-29` | `0,0001` |
| Rize / Kaçkarlar | `2024-02-26` | `0,9972` | `0,9778` | `2024-08-21` | `0,0045` (kalıcı kar) |
| Erzurum / Palandöken | `2024-02-11` | `0,8284` | `0,8539` | `2024-08-29` | `0,0000` |
| Hakkâri / Cilo | `2024-03-11` | `0,9867` | `0,3246` | `2024-08-23` | `0,0342` (Cilo buzulu/kar) |
| Toroslar / Aladağlar | `2024-02-24` | `0,8080` | `0,2301` | `2024-08-17` | `0,0000` |
