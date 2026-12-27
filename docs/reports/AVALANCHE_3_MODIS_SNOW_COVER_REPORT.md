# AFET360 — AVALANCHE-3 MODIS Terra ve Aqua Kar Örtüsü Raporu

**Tarih:** 27 Aralık 2026 · **Ürünler:** `MOD10A1.061` (Terra, 12 sahne) & `MYD10A1.061` (Aqua, 12 sahne) · **Çözünürlük:** Native `463,31 m` Sinusoidal

---

## 1. Sensör Ayrımı ve Kategorik QA Korumaları

- Terra (`~10:30 LT`) ve Aqua (`~13:30 LT`) verileri **birbirine karıştırılmamıştır**; sensörler arası geçiş zamanı farkı korunmuştur.
- `NDSI_Snow_Cover` (`0..100`, bulut `250`, su `237/239`, gece `211`, eksik `200/201/254/255`) ve `NDSI_Snow_Cover_Basic_QA` (`0..2` kabul) native tamsayı çözünürlükte okunmuştur (**bilinear interpolation = FALSE**).
- Bulut ve eksik pikseller **asla kar örtüsüz (snow-free)** sayılmamıştır.
- `NDSI_Snow_Cover` doğrudan kalibre edilmiş kesirli kar örtüsü (FSC) varsayılmamıştır (`ndsi_equals_fractional_snow_cover=false`).

## 2. Gerçek Gözlem Bulguları

- **Kış Zirvesi (Şubat–Mart 2024):** Van/Bahçesaray (`2024-02-20`) örneğinde MODIS Aqua öğleden sonra geçişi **%100 bulutlu** (`valid=0,00 km²`, `cloud=175,16 km²`, `snow_fraction=NULL`) iken aynı gün MODIS Terra sabah geçişi `79,21 km²` geçerli kar gözlemi (`f_valid=1,00`, `f_target=0,6782`) vermiştir.
- **Yaz Kontrolü (Ağustos 2024):** MODIS Terra 5/6 pilotta `%0,0` (Hakkâri/Cilo `%0,37` kalıcı kar/buzul) gösterirken, MODIS Aqua öğleden sonra geçişlerinde Bayburt/Üzengili (`%14,96`) ve Rize/Kaçkar (`%16,97`) bulut-kenarı pozitif sapması göstermiştir — Terra ve Aqua'nın neden ayrı tutulması gerektiğini kanıtlamaktadır.
