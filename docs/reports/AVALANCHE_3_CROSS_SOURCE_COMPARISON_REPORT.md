# AFET360 — AVALANCHE-3 Çapraz Kaynak Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **Toplam Karşılaştırma:** `36` (12 Terra–Aqua, 12 MODIS–Sentinel-2, 12 Sentinel-2–ERA5-Land bağlam)

---

## 1. Aynı Gün MODIS Terra vs Aqua & MODIS Terra vs Sentinel-2

| Pilot Bölge | Mevsim | Terra vs Aqua (`n` / Uyum) | Terra vs Sentinel-2 (`n` / MAE / Uyum) |
| --- | --- | --- | --- |
| Van / Bahçesaray | Kış (`2024-02-20`) | `n=0` (Aqua %100 bulutlu) | `n=151` / `0,2045` / **`0,9338`** |
| Bayburt / Üzengili | Kış (`2024-02-11`) | `n=423` / **`1,0000`** | `n=318` / `0,2709` / **`0,9874`** |
| Rize / Kaçkarlar | Kış (`2024-02-26`) | `n=774` / **`1,0000`** | `n=531` / `0,1632` / **`1,0000`** |
| Erzurum / Palandöken | Kış (`2024-02-11`) | `n=80` / **`0,9625`** | `n=91` / `0,2358` / **`0,7912`** |
| Hakkâri / Cilo | Kış (`2024-03-11`) | `n=768` / **`1,0000`** | `n=196` / `0,2804` / **`1,0000`** |
| Toroslar / Aladağlar | Kış (`2024-02-24`) | `n=508` / **`1,0000`** | `n=124` / `0,2654` / **`0,9919`** |

## 2. Fiziksel Eşdeğersizlik ve Doğruluk Sınırı

- Farklı tarihlerdeki görüntüler aynı zamanın gözlemi olarak karşılaştırılmamıştır (`Time mismatch` koduyla engellenir).
- MODIS `NDSI_Snow_Cover/100` (500 m) ile Sentinel-2 20 m ikili kar oranı aynı fiziksel büyüklük değildir; bu nedenle kış MAE değerleri `0,16..0,28` düzeyindedir (kategorik kar/kar-yok uyumu `%79,1..%100`).
- Yer istasyonu/arazi ölçümü bulunmadığından uydu kaynakları arası uyum **kesin doğruluk (ground-truth accuracy) değildir** (`is_ground_truth_accuracy=false`).
