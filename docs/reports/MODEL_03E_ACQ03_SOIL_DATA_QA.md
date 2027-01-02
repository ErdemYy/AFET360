# AFET360 — MODEL-03E-ACQ-03: Toprak Verisi Kalite Kontrolü (QA) Raporu

**Tarih:** 2027-01-02 · **Çözünürlük:** Native `250,0 m × 250,0 m` (`EPSG:152160` IGH) · **Hatalı Paket:** `0`

---

## 1. Kahramanmaraş Pilotu Fiziksel QA Sonuçları (`12 / 12 PASS`)

| Paket | Dönüştürülmüş Birim | Ortalama | Min | Maks | Aralık Dışı Piksel | QA |
| --- | --- | ---: | ---: | ---: | ---: | :-: |
| `pilot_km_clay_0-5cm_mean` | `%` | `34,3103` | `0,0` | `57,3` | `0` | `PASS` |
| `pilot_km_clay_30-60cm_mean` | `%` | `40,0821` | `0,0` | `68,7` | `0` | `PASS` |
| `pilot_km_sand_0-5cm_mean` | `%` | `25,1900` | `0,0` | `51,4` | `0` | `PASS` |
| `pilot_km_sand_30-60cm_mean` | `%` | `22,7916` | `0,0` | `49,0` | `0` | `PASS` |
| `pilot_km_silt_0-5cm_mean` | `%` | `37,7851` | `0,0` | `56,5` | `0` | `PASS` |
| `pilot_km_silt_30-60cm_mean` | `%` | `34,4120` | `0,0` | `51,0` | `0` | `PASS` |
| `pilot_km_bdod_0-5cm_mean` | `g/cm³` | `1,2459` | `1,04` | `1,43` | `0` | `PASS` |
| `pilot_km_bdod_30-60cm_mean` | `g/cm³` | `1,4375` | `1,23` | `1,58` | `0` | `PASS` |
| `pilot_km_soc_0-5cm_mean` | `g/kg` | `39,1998` | `0,0` | `122,9` | `0` | `PASS` |
| `pilot_km_soc_30-60cm_mean` | `g/kg` | `9,7941` | `0,0` | `94,3` | `0` | `PASS` |
| `pilot_km_cfvo_0-5cm_mean` | `%_vol` | `18,4730` | `0,0` | `34,8` | `0` | `PASS` |
| `pilot_km_cfvo_30-60cm_mean` | `%_vol` | `21,4017` | `0,0` | `39,6` | `0` | `PASS` |

- **Tekstür Toplam Tutarlılığı (`167.917` geçerli toprak pikseli, `bdod > 0`):**
  - `0-5cm`: ortalama **`%100,00`** (`%99,9 – %100,1`).
  - `30-60cm`: ortalama **`%100,00`** (`%99,9 – %100,1`).

---

## 2. Kritik Bilimsel QA Bulgusu: Kanonik Toprak Maskesi (`bdod > 0`)

- ISRIC WCS 2.0.1 `GEOTIFF_INT16` yanıtları deniz, göl (Van Gölü, Tuz Gölü) ve yoğun kentsel/topraksız pikselleri `0` değeriyle kodlar (`nodata = null`).
- Bu durum maskelenmediğinde kıyı illerinde (ör. İstanbul, Rize) deniz pikselleri kil/kum/silt ortalamalarını yapay olarak aşağı çekmektedir.
- **Uygulanan Bilimsel Düzeltme:** Tüm `81` il ve `239` L6 havza özetleri, aynı derinliğe ait **`bdod > 0` kanonik toprak maskesi** ile kesiştirilerek hesaplanmıştır (`valid_fraction` ulusal ortalaması **`0,8062`**).
- **Doğrulanan Temsili İl Sonuçları (`0–5 cm`, `bdod > 0` maskeli):**

| İl | `clay` (`%`) | `sand` (`%`) | `silt` (`%`) | Tekstür Toplamı | `bdod` (`g/cm³`) | `soc` (`g/kg`) | `cfvo` (`%_vol`) | Geçerli Toprak Piksel Oranı |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **53 Rize** | `25,81` | `35,24` | `38,95` | **`%100,00`** | `1,0584` | `91,82` | `16,71` | `0,7559` |
| **46 Kahramanmaraş** | `33,01` | `29,23` | `37,76` | **`%100,00`** | `1,2332` | `40,64` | `19,26` | `0,9879` |
| **34 İstanbul** | `31,49` | `28,67` | `39,84` | **`%100,00`** | `1,2363` | `59,94` | `11,39` | `0,3978` |
| **06 Ankara** | `30,51` | `31,62` | `37,86` | **`%100,00`** | `1,2865` | `38,51` | `14,24` | `0,9698` |

---

## 3. Bilimsel Sınırlar ve Yasaklar

- Eksik veya `bdod == 0` (su/kaya/kentsel) pikseller asla gerçek toprak ölçümü gibi doldurulmamıştır (`missing_pixel_imputation_forbidden = true`).
- `250 m` SoilGrids pikselleri `30 m` Copernicus GLO-30 DEM ile eşleştirilirken asla sahte `30 m` toprak çözünürlüğü üretilmez (`fake_30m_downscaling_forbidden = true`).
- İl ortalamaları tüm il içinde homojen yerel toprak özelliği olarak kullanılamaz; her birimde `mean`, `median`, `p10`, `p90` ve `valid_fraction` ayrı saklanmıştır.
