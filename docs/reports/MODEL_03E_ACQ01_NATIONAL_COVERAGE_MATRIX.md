# AFET360 — MODEL-03E-ACQ-01: Ulusal Kapsam ve Çeşitlilik Matrisi

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Kapsam:** `MODEL-03E-ACQ-01`

> [!IMPORTANT]
> Bu matris **poligon düzeyli doğrulanmış heyelan envanteri** (`VERIFIED_LANDSLIDE_POLYGON`) ile **alt-havza yıllık toplulaştırılmış kayıtlarını** (`SUBBASIN_ANNUAL_AGGREGATED_RECORD`) kesin olarak ayırır. `81/81` aday ilde alt-havza kaydı bulunması **81 il operasyonel veya poligon-düzeyli model yeterliliği** anlamına gelmez.

---

## 1. Edinim Öncesi ve Sonrası Karşılaştırma

| Metrik | Edinim Öncesi (Yalnız Rize `LS-P1` / `LS-P1R`) | Edinim Sonrası — Poligon Katmanı (`VERIFIED_LANDSLIDE_POLYGON`) | Edinim Sonrası — Ulusal Alt-Havza Katmanı (`SUBBASIN_ANNUAL_AGGREGATED_RECORD`) |
| --- | --- | --- | --- |
| **Kapsanan il sayısı** | `1` (Rize `53`) | `11` (`53` + Kahramanmaraş `01, 02, 23, 27, 31, 38, 44, 46, 63, 80`) | `81/81` aday il (`L_b > 0`, `1.870` aktif alt-havza) |
| **Kapsanan coğrafi bölge** | `1` (Karadeniz) | `5` (Karadeniz + Akdeniz, Doğu Anadolu, Güneydoğu Anadolu, İç Anadolu) | `7/7` bölge (tüm Türkiye) |
| **Benzersiz fiziksel poligon / kayıt** | `1.204` poligon (`43` pozitif yamaç birimi) | `10.775` doğrulanmış poligon (`1.204` yağış + `9.571` sismik) | `8.265` yıllık alt-havza kaydı (`1.870` pozitif alt-havza; `4.603` `L_b=0` `UNLABELED`) |
| **Bağımsız heyelan epizodu** | `3` (Rize `2017/2021/2023`) | `4` ana epizot (`3` yağış + `1` 6 Şubat 2023 çift depremi) | `30` yıllık seri (`1991–2020`, yıllık çözünürlük; tekil olay gün-saat ayrımı yok) |
| **En büyük olay grubunun oranı** | **`%94,3`** (2017 Kaptanpaşa) | **`%88,8`** (`9.571 / 10.775`, 2023 Kahramanmaraş sismik) | Yıllık ve alt-havza bazında dağılımlı (tek epizot baskınlığı yok) |
| **`5 km` pozitif mekânsal blok (`EPSG:3035`)** | `5` | `394` (`5` Rize + `389` Kahramanmaraş) | `1.858` (`L_b > 0` aktif alt-havzalar) |
| **`10 km` pozitif mekânsal blok (`EPSG:3035`)** | `3` | `176` (`3` Rize + `173` Kahramanmaraş) | `1.730` (`L_b > 0` aktif alt-havzalar) |
| **Kaynaklar arası mükerrer kayıt** | `0` | `0` (farklı iller ve farklı yıllar: `2017–2023` Rize vs `2023` GD Anadolu) | Rize `2017` alt-havza toplamları (`1991–2020`) poligon katmanıyla birleştirilmez |
| **Etiket tarih aralığı** | `2017–2023` | `2017–2023` | `1991–2020` (`30` yıl) |
| **Doğrulanmış negatif etiket** | `0` | **`0`** | **`0`** (`L_b == 0` alt-havzalar `UNLABELED` kalır) |

---

## 2. Coğrafi Bölge Bazlı Kapsam Özeti

| Coğrafi Bölge | Mevcut DEM (`GLO-30` DSM) | Poligon Katmanı (`VERIFIED_LANDSLIDE_POLYGON`) | Ulusal Alt-Havza Katmanı (`1991–2020`, `L_b > 0`) | Litoloji Desteği | SoilGrids (`250 m`) |
| --- | --- | --- | --- | --- | --- |
| **Doğu Karadeniz** | Var (`114/118` ulusal pafta) | Rize (`1.204` poligon, yağış) | Var (`1991–2020`) | Yalnız Rize pilotu | Rize (`1` il) |
| **Batı & Orta Karadeniz** | Var | Yok (`0` poligon) | Var (`1991–2020`) | Yok (`MTA` kısıtlı) | Yok |
| **Marmara** | Var | Yok (`0` poligon) | Var (`1991–2020`) | Yok (`MTA` kısıtlı) | Yok |
| **Ege** | Var | Yok (`0` poligon) | Var (`1991–2020`) | Yok (`MTA` kısıtlı) | Yok |
| **Akdeniz** | Var | Adana/Hatay/Kahramanmaraş/Osmaniye (`2023` sismik) | Var (`1991–2020`) | GD çalışma alanı (`14` sınıf) | Yok |
| **Doğu Anadolu** | Var | Elazığ/Malatya (`2023` sismik) | Var (`1991–2020`) | Kısmi GD çalışma alanı | Yok |
| **Güneydoğu Anadolu** | Var | Adıyaman/Gaziantep/Şanlıurfa (`2023` sismik) | Var (`1991–2020`) | GD çalışma alanı (`14` sınıf) | Yok |
| **İç Anadolu** | Var | Kayseri sınırı (`2023` sismik) | Var (`1991–2020`) | Yok (`MTA` kısıtlı) | Yok |

---

## 3. Mevcut Ortak Katmanlar, DSM ≠ DTM Ayrımı ve Yamaç Birimi Maliyet Tahmini

- **DEM Yeniden Kullanımı (`0 B` yeni indirme):** Mevcut `114/118` Copernicus DEM GLO-30 paftası (`76/81` tam, `5/81` kısmi il kapsamı) ve `FL-1` il/havza sınırları yeniden kullanılmıştır.
- **DSM ≠ DTM Sınırı:** Copernicus GLO-30 bir **Sayısal Yüzey Modeli (DSM)** olup orman örtüsü ve yapı üst yüzeylerini içerir; çıplak zemin **DTM** olarak sunulmaz.
- **Çok-Bölgesel Yamaç Birimi (`r.slopeunits` / havza tabanlı) ve Özellik Üretimi Kaynak Tahmini:**
  - **Kahramanmaraş poligon çalışma alanı (`~10` il sınırı, `389` adet `5 km` blok):** Mevcut `GLO-30` paftalarından türetilmiş eğim/bakı/eğrilik/TWI üretimi yerel CPU'da (`<= 2` thread, `<= 2 GiB` RSS, karolu işleme) yaklaşık `25–45 dk` ve `~400–700 MiB` ara disk alanı gerektirir; çalışma alanı litolojisi (`14` sınıf, `CC-BY-4.0`) halihazırda yereldir.
  - **Ulusal Alt-Havza Katmanı (`6.473` alt-havza, `81` il):** Yamaç birimi üretimi gerektirmez; alt-havza bazlı topografik özetler mevcut `114/118` DEM paftasından yerel CPU'da (`<= 2` thread, `<= 2 GiB` RSS) yaklaşık `15–30 dk` içinde hesaplanabilir.
  - **Eksik Ulusal Ortak Özellikler:** `SoilGrids 2.0` (`80/81` il eksik, tahmini `80–160 MiB`, ayrı `M03E-ACQ-03` onayı gerekir), ulusal `MTA 1:100.000` jeoloji (`0/81`, kurumsal izin gerekir) ve `105/105` günlük ulusal `ERA5` (aktif PowerShell süreci devam ediyor).
