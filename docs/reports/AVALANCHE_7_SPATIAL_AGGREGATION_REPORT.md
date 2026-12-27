# AFET360 — AVALANCHE-7 Mekânsal Agregasyon, Üç Ayrı Kapsam Oranı ve 81 İl Raporu

**Tarih:** 27 Aralık 2026 · **Ulusal Yüksek Çözünürlüklü Maruziyet Tamamlandı mı?** `false`

## 1. Üç Ayrı Ulusal Kapsam Oranı (Türkiye Referans Alanı: `780.043,46 km²`)

| Kapsam Katmanı | Alan (`km²`) | Türkiye Oranı (`%`) | Bilimsel Anlam |
| --- | ---: | ---: | --- |
| **1. AV-4R Ulusal Arazi Desteği** | `112.953,98` | **`%14,48`** | 19 DEM + WorldCover 10m + ERA5-Land ortak desteği |
| **2. AV-6R Hesaplanmış Yayılım Senaryosu Desteği** | `691,2438` | **`%0,0886`** | 6 pilot AOI penceresi (`643` PRA güzergâhı) |
| **3. AV-7 Edinilmiş Altyapı Envanteri Desteği** | `1.340,0711` | **`%0,1718`** | 6 pilot tamponlu Overpass OSM sorgu alanı |

AV-4R'nin `%14,48` olması AV-6R ve AV-7'nin de `%14,48` olduğu anlamına gelmez.

## 2. 81 İl Maruziyet Durum Muhasebesi (`ANGLE_24_RESEARCH`, Tüm 643 PRA)

- **Değerlendirilen İl (Pilot Kesişimi Bulunan):** **`9 / 81`** (`PILOT_SCENARIO_EXPOSURE_EVALUATED_NOT_FULL_PROVINCE`)
- **Değerlendirilmeyen İl:** **`72 / 81`** (`INSUFFICIENT_TERRAIN_SUPPORT` — asla `0` bina / `0` maruziyet olarak raporlanmaz!)
- **İl Toplamı vs Ulusal Benzersiz Muhasebe:** `24°` senaryosunda il toplamı `3` bina / `119` yol, ulusal benzersiz toplam `3` bina / `119` yoldur; il sınırını geçen varlıklar il özetlerinde ilgili her ilde görünürken ulusal toplamda tek sayılır.

| İl | `24°` Senaryo Alanı (`km²`) | Kesişen Bina | Kesişen Yol (`m`) | Kritik Altyapı |
| --- | ---: | ---: | ---: | ---: |
| `TR-08` Artvin (taşma) | `0,7845` | `0` | `0,00` | `0` |
| `TR-25` Erzurum | `5,2419` | `0` | `3.511,60` | `7` |
| `TR-30` Hakkâri | `1,7788` | `0` | `863,94` | `0` |
| `TR-38` Kayseri (taşma) | `1,2084` | `0` | `0,00` | `0` |
| `TR-51` Niğde | `1,4934` | `0` | `624,63` | `0` |
| `TR-53` Rize | `1,2278` | `0` | `587,46` | `0` |
| `TR-61` Trabzon (taşma) | `0,5057` | `0` | `230,58` | `0` |
| `TR-65` Van | `5,8745` | `3` | `6.077,57` | `0` |
| `TR-69` Bayburt | `7,3613` | `0` | `10.732,13` | `0` |
