# AFET360 — LS-4 Öncül (Antecedent) Yağış ve Toprak Nemi Özellik Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-4 — Antecedent Trigger Features (`Open-Meteo ECMWF ERA5 0.25°`, `as_of_eligible = false`)

---

## 1. Gerçek Ölçülen Öncül Pencere Sonuçları (Sızıntısız `< cutoff_utc` + Ayrı `event_period`)

Her 5 doğrulanmış epizotta tüm 4 öncül pencere (`24s`, `72s`, `7g`, `30g`) **`%100` saatlik tamlık** (`completeness_fraction = 1.0`, `missing_hours = 0`) ile üretilmiş ve olay-dönemi yağışı (`event_period`) tamamen ayrı sınıfta tutulmuştur:

| Epizot | `cutoff_utc` | Pre-24s | Pre-72s | Pre-7g | Pre-30g | Maks Günlük (30g) | Olay Dönemi (`event_period`) | Olay Maks Saatlik | Pre-7g Toprak Nemi (`0–7 cm`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `hopa_2015` | `2015-08-24T00Z` | `4,4 mm` | `19,8 mm` | `57,6 mm` | `154,4 mm` | `36,4 mm` | **`88,2 mm`** | **`12,7 mm/s`** | `0,1065` |
| `persembe_2016` | `2016-07-04T00Z` | `4,0 mm` | `19,5 mm` | `35,3 mm` | `86,9 mm` | `16,6 mm` | **`10,5 mm`** | `0,5 mm/s` | `0,2139` |
| `besikduzu_2016` | `2016-09-21T00Z` | `0,4 mm` | `0,4 mm` | `18,9 mm` | `158,1 mm` | `46,1 mm` | **`63,4 mm`** | `6,7 mm/s` | `0,2330` |
| `kaptanpasa_2017` | `2017-09-27T00Z` | `0,8 mm` | `6,1 mm` | `43,0 mm` | `171,8 mm` | `34,7 mm` | **`172,3 mm`** | `7,8 mm/s` | `0,2884` |
| `dogankent_2020` | `2020-08-22T00Z` | `8,9 mm` | `9,3 mm` | `16,7 mm` | `78,8 mm` | `13,5 mm` | **`22,1 mm`** | `2,0 mm/s` | `0,3461` |

---

## 2. Kritik Bilimsel Bulgular ve Sızıntı Kontrolleri

- **Konvektif yağış yumuşatması (`dogankent_2020`):** `0.25°` (`~28 km`) ERA5 ızgarası, Doğankent/Dereli'deki yerel konvektif sağanağı `22,1 mm` (`2,0 mm/s`) düzeyine yumuşatırken yüksek öncül toprak nemini (`0,3461 m³/m³`) yakalamıştır. Bu durum kaba reanalysis verisinin MGM istasyon gözlemlerinin yerini tutamayacağını ampirik olarak kanıtlar.
- **Bağımsız örneklem sınırı:** Her epizotta tek bir ERA5 grid hücresini paylaşan yüzlerce/binlerce heyelan (ör. Doğankent `5.957` poligon) **`independent_meteorological_sample_count = 1`** olarak sayılır; asla bağımsız meteorolojik gözlem sayılmaz ve `30 m` DEM'e yeniden örneklenmez.
- **Sızıntı ve eksiklik koruması:** `window_end_utc <= reference_cutoff_utc` kuralı hem Python kodunda hem `ls_0006` PostgreSQL `CHECK` kısıtında zorunludur; eksik saatler asla `0,0 mm` doldurulmaz. Yağış eşiği aşımı heyelan tahmini **değildir**.
