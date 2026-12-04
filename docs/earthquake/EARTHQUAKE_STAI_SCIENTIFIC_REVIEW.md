# AFET360 — Kısa Dönem Artçı Eksikliği (STAI) Bilimsel İncelemesi (EQ-BE4)

- **Yöntem Sürümü:** `eq_be4.stai_empirical_diagnostics.v1`
- **Uç Nokta:** `GET /api/v1/earthquakes/aftershocks/sequences/{sequence_id}/stai`
- **Doğrulanmış Literatür Referansları:**
  - Helmstetter, A., Kagan, Y. Y., & Jackson, D. D. (2006), *BSSA* 96(1):90–106.
  - Hainzl, S. (2016), *Seismological Research Letters* 87(2A):337–344.

## 1. Kohort Bazlı Kalıcı Sonuçlar (`5` Kohort / `4` Fiziksel Ana Şok)

| Kohort | Durum (`validity_status`) | STAI Düzeltme Durumu | Bilimsel Yorum |
| --- | --- | --- | --- |
| `2017_Bodrum_Kos_M2.0` | `EMPIRICAL_DIAGNOSTIC_ONLY` | **`FEASIBILITY_ONLY`** | 6 erken zaman penceresi (`[0, 0.25d)`..`[30, 90d)`) kalıcılaştırıldı |
| `2017_Bodrum_Kos_M3.0` | `EMPIRICAL_DIAGNOSTIC_ONLY` | **`FEASIBILITY_ONLY`** | Aynı ana şokun yüksek eşik kohortu (ayrı fiziksel dizi sayılmaz) |
| `2017_Lesvos_Midilli_M3.5` | `EMPIRICAL_DIAGNOSTIC_ONLY` | **`FEASIBILITY_ONLY`** | Erken pencere medyan büyüklük kayması ve gözlenen hızlar kaydedildi |
| `2020_Samos_Izmir_M3.5_R70km_v2` | `EMPIRICAL_DIAGNOSTIC_ONLY` | **`FEASIBILITY_ONLY`** | `186` uygun artçı üzerinden erken dönem tanı; `60 km` (`184`) korundu |
| `2019_Denizli_Bozkurt_M3.5` | **`INSUFFICIENT_SAMPLE`** | **`FEASIBILITY_ONLY`** | Örneklem desteği yetersiz (`n_eligible < 50` / ilk 24 saat `< 10`) |

- **Bilimsel Sınır:** FDSN kataloglarında istasyon-düzeyi dalgaformu algılama eşiği bulunmadığı için gözlenmeyen fiziksel deprem sayısı uydurulmaz; `ZERO_OBSERVED_NOT_PROVEN_ZERO_PHYSICAL` ayrımı korunur ve tam parametrik STAI düzeltmesi **`FEASIBILITY_ONLY`** olarak kalır.
