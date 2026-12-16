# AFET360 — LS-3 Bilimsel Veri Kalitesi ve Doğrulama Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Terrain Conditioning Factors  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Sentetik Kontrollü Yüzey Doğrulaması (Algoritma Doğruluğu)

> **Not:** Sentetik yüzey testlerinin geçmesi yalnızca matematiksel yazılım algoritmalarının doğruluğunu kanıtlar; gerçek saha arazi doğrulaması **değildir**.

| Sentetik Yüzey | Doğrulanan Matematiksel Kural | Sonuç |
|---|---|---|
| Düz düzlem (`Flat plane`) | `slope = 0°`, `aspect/northness/eastness = NaN`, `plan/profile/TRI/TPI/RR = 0`, kenar=`NaN` | **PASS** |
| Doğu eğimli düzlem (`45°`) | `slope = 45,0°`, `aspect = 90,0°`, `eastness = +1,0`, `northness = 0,0` | **PASS** |
| Güney eğimli düzlem (`30°`) | `slope = 30,0°`, `aspect = 180,0°`, `northness = -1,0`, `eastness = 0,0` | **PASS** |
| Çanak (`Bowl`) & Sırt (`Ridge`) | Çanak `TPI < 0, plan < 0`; Sırt `TPI > 0, plan > 0` | **PASS** |
| Kontrollü V-Vadi + Çukur | Priority-Flood çukuru doldurur, talveg akış birikimi maks, `dist=0`, vadide `TWI` yüksek | **PASS** |
| `NaN` Nodata Sınırı | 3×3 ve 5×5 pencerelerde sahte sonlu değer üretmeden `NaN` yayılımı | **PASS** |
| Dairesel Bakı (`355° / 5°`) | Kuzey sarmalamasında ortalama `~0°`, varyans `< 0,01` | **PASS** |

---

## 2. Gerçek Rize Pilotu Kalite Kapıları

| Kontrol | Durum | Kanıt |
|---|---|---|
| DEM ETag/MD5 & SHA-256 | **PASS** | 2/2 GLO-30 paftası birebir eşleşti (`42,52 MiB <= 100 MiB`). |
| CRS & Izgara Hizalaması | **PASS** | 17/17 COG `EPSG:32637`, `30 m`, `1.712 × 1.514`, ortak affine orijin. |
| Aralık ve Düzlük Politikası | **PASS** | Yükseklik `[-2,15, 3443,06] m`, eğim `[0, 65,53]°`, deniz yüzeyi bakıda `NaN`. |
| Hidroloji & Kenar Etkisi | **CONFLICTS_FOUND** | `16.530` DSM çukuru dolduruldu; pilot güney/doğu sınırında üst havza kesintisi mevcut. |
| Yamaç Birimi Topolojisi | **PASS** | `4.449` birim, `0` geçersiz geometri, `0` çakışma; `r.slopeunits` ortamda yok (`NOT_AVAILABLE`). |
| Footprint Piksel Desteği | **CONFLICTS_FOUND** | `800 / 1.211` (`%66,06`) footprint `< 4` piksel (`insufficient_pixel_support=True`). |
| SoilGrids Sıfır-Kodlu Maske | **CONFLICTS_FOUND** | `10.808` deniz pikseli GLO-30 ile doğrulandı; `6.337` kıyı/kentsel piksel hâlâ `unresolved`. |
| ML & Negatif Etiket Sınırı | **PASS** | `MODEL_NOT_TRAINED`, `negative_label_count = 0`, `forecast_active = false`, `official_warning = false`. |
