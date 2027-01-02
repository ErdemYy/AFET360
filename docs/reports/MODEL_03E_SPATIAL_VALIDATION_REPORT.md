# AFET360 — MODEL-03E: Mekânsal Doğrulama, Blok Duyarlılığı ve Sızıntı Raporu

- **Tarih:** 2 Ocak 2027
- **Sızıntı Denetimi:** `landslide_geometry_leakage_count = 0` · `spatial_block_leakage_count = 0` · `fold_specific_preprocessing = True`

---

## 1. Blok Boyutu Duyarlılık Analizi

| Blok Boyutu | Toplam Atomik Blok | Pozitif Atomik Blok | 5-Katlı Mekânsal CV | Ayrı Mekânsal Holdout |
| ---: | ---: | ---: | :-: | --- |
| `5.000 m` (`5 km`) | `80` | `5` | **UYGUN** | **`INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`** |
| `7.500 m` (`7,5 km`) | `35` | `5` | **UYGUN** | **`INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`** |
| `10.000 m` (`10 km`) | — | **`3`** | **FAIL-CLOSED (`< 5` blok)** | **YETERSİZ** |

---

## 2. Nested Spatial CV ve Leave-One-Event-Out (LOEO) Fail-Closed Kararı

- **Nested Spatial CV:** **`FAIL_CLOSED_INSUFFICIENT_POSITIVE_BLOCKS_ONLY_5`** — dış test fold'u ayrıldığında iç döngüde yeterli bağımsız pozitif blok kalmadığından zorla çalıştırılmamıştır.
- **Leave-One-Event-Out (LOEO):** **`FAIL_CLOSED_INSUFFICIENT_BALANCED_EVENTS_ONLY_3_EPISODES_94PCT_IN_SINGLE_EVENT`** — mevcut 3 epizodun `%94,3`'ü (`1.135/1.204`) tek bir 2017 Kaptanpaşa olayında toplandığından istatistiksel olarak geçerli bir LOEO transfer testi mümkün değildir.
- **Yeniden Kullanılan Doğrulama Beyanı:** `5` pozitif `5 km` bloğu `LS-P1` ile aynıdır; yeni bağımsız test seti olarak sunulmaz.
