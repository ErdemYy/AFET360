# AFET360 — AVALANCHE-6R Önce / Sonra (V1 vs V2) Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **V1:** `av6.v1` · **V2:** `av6r.v2`

## 1. Senaryo ve Yönlendirme Metrikleri Karşılaştırması

| Metrik / Senaryo | AV-6 (`v1`) | AV-6R (`v2`) | Fark ($\Delta$) | Bilimsel Kök Neden |
| --- | ---: | ---: | ---: | --- |
| Toplam PRA (`İç / Sınır`) | `643` (`535 / 108`) | **`643` (`535 / 108`)** | `0` | Aynı doğrulanmış AV-4R girdisi |
| Geçerli Güzergâh | `643` | **`643`** | `0` | Tümünde `HIGHEST_VALID_INTERIOR_PIXEL` |
| β-Noktası Bulunan | `616` | **`632`** | **`+16`** | Yatay mesafe tutarlılığı kıvrımlı yolları `18°` kesmeden `<=10°` eğime ulaştırdı |
| Kenar Sansürlü Güzergâh | `1` | **`0`** | **`-1`** | `0,06°` hesaplama penceresi + komşu DEM pafta devamlılığı |
| Gerçek Kesişen İl Sayısı | `6` (yalnız atanmış) | **`9`** (`6` + `3` taşma) | **`+3`** | Gerçek 81 il geometrisiyle kesişim (Artvin, Kayseri, Trabzon) |
| Kalıcı Zarf Senaryosu | `1 / 4` (yalnız S2) | **`4 / 4`** (`24` + `4` GeoJSON) | **`+3`** | Tüm senaryolar ve profiller V2'de tam kalıcılaştırıldı |
| `28°` Tam İç Birleşim (`km²`) | `8,7323` | **`7,9095`** | `-0,8228` | Gizli `-2,0°` koridor toleransının kaldırılması (`28°`'de baskın daralma) |
| `24°` Tam İç Birleşim (`km²`) | `16,5017` | **`17,6066`** | `+1,1049` | Yatay mesafe kullanımı kıvrımlı yollarda erişimi uzattı |
| `20°` Tam İç Birleşim (`km²`) | `25,5732` | **`28,5739`** | `+3,0007` | Yatay mesafe tutarlılığı (`sinuosity` medyan `1,1629`, maks `2,0174`) |
| `18°` Tam İç Birleşim (`km²`) | `30,9023` | **`34,1024`** | `+3,2001` | Yatay mesafe tutarlılığı + `0,06°` pencere devamlılığı |
| `28°` Tüm 643 Birleşim (`km²`) | `12,8392` | **`12,5294`** | `-0,3098` | Gizli `-2,0°` tolerans kaldırımı vs yatay mesafe dengesi |
| `24°` Tüm 643 Birleşim (`km²`) | `23,2211` | **`25,4764`** | `+2,2553` | Yatay mesafe tutarlılığı |
| `20°` Tüm 643 Birleşim (`km²`) | `34,9277` | **`39,2412`** | `+4,3135` | Yatay mesafe tutarlılığı |
| `18°` Tüm 643 Birleşim (`km²`) | `41,1929` | **`45,8189`** | `+4,6260` | Yatay mesafe tutarlılığı |

Önceki sayılar zorla korunmamış; tüm bilimsel düzeltmelerin gerçek sayısal etkileri dürüstçe raporlanmıştır.
