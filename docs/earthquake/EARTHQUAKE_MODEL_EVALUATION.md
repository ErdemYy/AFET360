# AFET360 Deprem Modülü — Kronolojik Model Değerlendirmesi ve `EQ-H4` Kararı (EQ-6)

**Değerlendirme Modu:** `RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT` (`train = [0.1, 30.0]` gün, `eval = [30.0, 90.0]` gün, `as_of_eligible = false`)

---

## 1. Gerçek Tarihsel Sekanslar Üzerinde Model Karşılaştırması

| Sekans & Snapshot | Uygun ($N$) | Omori (`p / c`) | Båth ($\Delta M$) | Temporal ETAS (`Durum / η_∞`) | Eval LL (Poisson / Omori / ETAS) | En İyi Model & `IGPE` |
| --- | ---: | --- | --- | --- | --- | --- |
| **2017 Bodrum–Kos** (`v2`, `M>=2.0`) | 3.187 | `0,869 / 0,332 d` | `1,32` (`DESCRIPTIVE`) | **`VALID_SUBCRITICAL` (`0,762`)** | `-2.946,95` / `-104,30` / **`+241,78`** | **`TEMPORAL_ETAS`** (`+6,47`) |
| **2017 Bodrum–Kos** (`v2`, `M>=3.0`) | 465 | `0,894 / 0,014 d` | `1,32` (`DESCRIPTIVE`) | **`VALID_SUBCRITICAL` (`0,747`)** | `-531,25` / `-93,62` / **`-75,14`** | **`TEMPORAL_ETAS`** (`+8,61`) |
| **2020 Sisam–İzmir** (`v1`, `M>=3.5`) | 184 | `1,293 / 0,087 d` | `1,79` (`DESCRIPTIVE`) | `REJECTED_SUPERCRITICAL` (`1,410`) | `-240,29` / **`-41,14`** / `None` | **`OMORI_UTSU`** (`+14,23`) |
| **2017 Midilli** (`v1`, `M>=3.5`) | 53 | `0,960 / 0,015 d` | `1,09` (`DESCRIPTIVE`) | `REJECTED_SUPERCRITICAL` (`1,811`) | `-81,33` / **`-13,88`** / `None` | **`OMORI_UTSU`** (`+22,48`) |
| **2019 Denizli–Bozkurt** (`v1`, `M>=3.5`) | 7 | `INSUFFICIENT` | `1,98` (`DESCRIPTIVE`) | `INSUFFICIENT_SAMPLE` | `-11,82` / `None` / `None` | `POISSON` *(yetersiz örneklem)* |

---

## 2. `EQ-H4` Bilimsel Değerlendirmesi

- **Hipotez (`EQ-H4`):** Modified Omori–Utsu ve Temporal ETAS modellerinin basit Poisson baseline'a göre tarihsel artçı aktivitesini daha iyi açıklayıp açıklamadığı.
- **Karar:** **`EQ-H4 = PARTIALLY_SUPPORTED`**.
  - Yeterli örnekleme sahip **4/4** gerçek cohort'ta Modified Omori–Utsu homojen Poisson'u açık ara geçmiştir (`IGPE = +5,77` – `+22,48` nat/olay).
  - Yoğun ve yüksek örneklemli **2017 Bodrum–Kos** (`M >= 2.0` ve `M >= 3.0`) sekanslarında Temporal ETAS alt-kritik (`η_∞ = 0,75–0,76`) yakınsayarak hem Poisson'u hem Omori–Utsu'yu geçmiştir.
  - Buna karşılık seyrek `M >= 3.5` Sisam–İzmir (`N=184`) ve Midilli (`N=53`) sekanslarında Temporal ETAS süperkritik çözüme kaydığı için fail-closed reddedilmiş, Denizli–Bozkurt (`N=7`) ise `INSUFFICIENT_SAMPLE` olarak ayrılmıştır. Tüm değerlendirmeler retrospektiftir (`as_of_eligible = false`).
