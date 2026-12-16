# AFET360 — LS-3 Arazi İşleme ve Hidrolojik Türetim Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Terrain Conditioning Factors (`rize_ebs_pilot_v1`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. CRS, Yeniden Örnekleme ve Kenar Tamponu Politikası

- **Kaynak CRS:** `EPSG:4326` (Copernicus GLO-30, 1 arc-second, `EGM2008`).
- **İşleme CRS:** `EPSG:32637` (WGS84 / UTM Zone 37N — LS-1 ulusal CRS araştırmasına göre Rize/Doğu Karadeniz için uygun metrik projeksiyon; Muğla `EPSG:32635` kullanılmamıştır).
- **Görselleştirme CRS:** `EPSG:4326`.
- **Hedef ızgara:** `30,0 m × 30,0 m`, `1.712 × 1.514` (`2.591.968` piksel), orijin `(617370.0, 4562910.0)`, `2.332,77 km²`.
- **Tampon politikası:** Kenar konvolüsyon ve hidrolojik kesinti artefaktlarını önlemek için `600 m` (`20` piksel) tamponlu ızgara üzerinde türetimler hesaplanmış, ardından pilot sınırına kırpılmıştır.
- **Yeniden örnekleme:** Sürekli yükseklik DSM için `Resampling.bilinear`; kategorik katmanlar için `nearest`; SoilGrids 250 m katmanları **yeniden örneklenmeden native 250 m** korunmuştur.

---

## 2. Üretilen 17 COG Arazi ve Hidroloji Katmanı

| Katman | Birim | Geçerli Oran | Min / Ort / Maks | SHA-256 (İlk 16) |
|---|---|---:|---|---|
| `elevation_dsm_30m.cog.tif` | `m` | `%98,98` | `-2,15 / 718,15 / 3443,06` | `aea0cb16a48a9d3e` |
| `slope_deg_30m.cog.tif` | `derece` | `%98,92` | `0,00 / 19,35 / 65,53` | `d3054774418d6343` |
| `aspect_deg_30m.cog.tif` | `derece` | `%74,31` | `0,00 / 187,54 / 360,00` (düzlük=`NaN`) | `7fbd24749c0e4532` |
| `northness_30m.cog.tif` | `birimsiz` | `%74,31` | `-1,00 / +0,1158 / +1,00` | `78919259c84efe88` |
| `eastness_30m.cog.tif` | `birimsiz` | `%74,31` | `-1,00 / -0,0590 / +1,00` | `b155ce3a56a43e9b` |
| `plan_curvature_30m.cog.tif` | `m^-1` | `%98,92` | Zevenbergen & Thorne (1987) (+ dışbükey) | `4ec72c85d62aa2a5` |
| `profile_curvature_30m.cog.tif` | `m^-1` | `%98,92` | Zevenbergen & Thorne (1987) (+ hızlanan) | Manifest JSON kayıtlı |
| `tri_30m.cog.tif` | `m` | `%98,92` | Riley et al. (1999) 3×3 | Manifest JSON kayıtlı |
| `tpi_30m.cog.tif` | `m` | `%98,92` | Weiss (2001) 3×3 | Manifest JSON kayıtlı |
| `relative_relief_5x5_30m.cog.tif` | `m` | `%98,9` | 5×5 (`150×150 m`) yerel rölyef | Manifest JSON kayıtlı |
| `conditioned_dem_30m.cog.tif` | `m` | Kara pikselleri | Barnes (2014) Priority-Flood koşullu DSM | Manifest JSON kayıtlı |
| `flow_accumulation_d8_30m.cog.tif` | `hücre` | Kara pikselleri | D8 topolojik sıralı akış birikimi | Manifest JSON kayıtlı |
| `sca_30m.cog.tif` | `m^2/m` | Kara pikselleri | Özgül drenaj alanı (`FA × 30 m`) | Manifest JSON kayıtlı |
| `twi_30m.cog.tif` | `ln(m)` | Kara pikselleri | `tan(slope) >= tan(0.001 rad)` korumalı | Manifest JSON kayıtlı |
| `spi_30m.cog.tif` | `m^2/m` | Kara pikselleri | `SCA × tan(slope)` | Manifest JSON kayıtlı |
| `drainage_distance_30m.cog.tif` | `m` | Kara pikselleri | `FA >= 100` (`0,09 km²`) kanal mesafesi | Manifest JSON kayıtlı |
| `drainage_density_30m.cog.tif` | `km/km²` | Kara pikselleri | `17×17` (`510×510 m`) kanal yoğunluğu | Manifest JSON kayıtlı |

---

## 3. Hidrolojik Koşullandırma ve Bilimsel Sınırlar

- **Ham DSM vs Koşullu DSM ayrımı:** Priority-Flood (Barnes et al., 2014) depresyon doldurma işlemi **`16.530`** hücreyi doldurmuştur (maksimum doldurma derinliği `61,80 m` — dik Kaçkar vadilerindeki DSM kanopi/köprü çukurları). Ham DSM ayrı katman olarak korunmuştur.
- **Drenaj ağı:** `FA >= 100` eşiğinde **`102.719`** kanal hücresi belirlenmiştir.
- **Bilimsel sınır:** `TWI` ve `SPI` yalnızca topografik göstergelerdir; gözlenmiş toprak nemi, nehir debisi veya heyelan olasılığı **değildir**. Pilot güney/doğu sınırından kesilen üst havzalar kenar etkisine açıktır.

---

## 4. Ölçülen Performans ve Bütçe Uyumu (CPU-Only, 2 Thread)

- **Toplam duvar süresi:** **`96,60 s`** (`1,53 s` topografya türetimleri, `16,54 s` hidroloji, `51,74 s` yamaç birimleri, `5,47 s` footprint/SoilGrids zenginleştirme).
- **Kalıcı işlenmiş disk:** **`146,48 MiB`** (`<= 1 GiB` bütçe sınırının `%14,3`'ü).
- **Bellek hedefi:** `<= 2 GiB` sınırına uygun (float32 ızgara başına `~10 MiB` bellek ayak izi).
