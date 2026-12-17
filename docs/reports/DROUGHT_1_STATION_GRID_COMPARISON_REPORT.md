# AFET360 DROUGHT-1 — ERA5-Land Aylık vs GHCN-Daily İstasyon–Grid Karşılaştırma QA Raporu

**Seçim Kuralı:** `1991–2025` arasında en yüksek strict-tam ay sayısına sahip, farklı coğrafi bölgeleri ve rakımları (`37 m – 1.757 m`) temsil eden ilk **6** GHCN-Daily Türkiye istasyonu.  
**Katı Kural:** Yalnız **strict tam istasyon ayları** (ay boyunca `0` eksik gün, `0` QC reddi) karşılaştırılmıştır; eksik günlü GHCN toplamları asla tam ERA5-Land aylık toplamına eşitlenmemiştir.  
**Bilimsel Sınır:** Bu analiz keşif amaçlı reanaliz–istasyon tanısıdır; bağımsız operasyonel tahmin doğrulaması **değildir**.

| İstasyon | Bölge / Rakım (`m`) | Native Hücre (`0,10°`) | Strict Eşleşen Ay (`n`) | Bias (`mm/ay`) | MAE (`mm/ay`) | RMSE (`mm/ay`) | Pearson `r` |
|---|---:|---|---:|---:|---:|---:|---:|
| `TUM00017260` Oğuzeli (Gaziantep) | `705,6` | `era5l_r056_c120` | `137` | `-0,35` | `10,56` | `16,54` | **`0,9236`** |
| `TUM00017300` Antalya | `53,9` | `era5l_r056_c053` | `122` | `+8,01` | `33,42` | `55,35` | **`0,8916`** |
| `TUM00017237` Denizli | `425,0` | `era5l_r047_c036` | `156` | `-12,94` | `18,14` | `28,20` | **`0,8618`** |
| `TUM00017096` Erzurum | `1.756,6` | `era5l_r025_c157` | `111` | `+22,53` | `27,55` | `34,45` | `0,7027` |
| `TU000017170` Van | `1.662,0` | `era5l_r040_c178` | `115` | `+3,61` | `14,05` | `19,89` | `0,6965` |
| `TUM00017034` Giresun | `37,0` | `era5l_r016_c129` | `117` | `+46,77` | `61,56` | `81,40` | `0,5880` |

## Bilimsel Yorum
- İç/Güneydoğu ve Akdeniz/Ege ovalarında (Oğuzeli `r=0,924`, Antalya `r=0,892`, Denizli `r=0,862`) ERA5-Land aylık yağış değişkenliği istasyon gözlemleriyle yüksek korelasyon göstermektedir.
- Dik kıyı-orografi geçişinde (Giresun `Bias = +46,77 mm/ay`, `r = 0,588`) ve yüksek rakımlı Doğu Anadolu'da (Erzurum `1.757 m`, `Bias = +22,53 mm/ay`) `0,10°` (~9 km) grid–nokta temsil farkı ve orografik yaş yanlılığı belirgindir; DROUGHT-2 SPI analizinde bölgesel belirsizlik olarak taşınacaktır.
