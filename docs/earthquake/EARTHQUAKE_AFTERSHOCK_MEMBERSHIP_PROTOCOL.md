# AFET360 — Artçı Deprem Üyelik Protokolü (EQ-BE2)

- **Tablo:** `science.earthquake_sequence_members` (değişmez eklemeli, `uq_eq_be2_seq_member_event` tekil indeks)
- **Uç Nokta:** `GET /api/v1/earthquakes/aftershocks/sequences/{sequence_id}/members`
- **Ayrım:** Ana şok (`mainshock.excluded_from_members = true`) her zaman üye listesinden hariç tutulur ve ayrı `mainshock` nesnesinde sunulur.

## 1. Kalıcılaştırılan 5 Kohort (`4` Fiziksel Ana Şok) ve Üyelik Sayıları

| Kohort (`sequence_key`) | Snapshot | Yarıçap / Pencere / $M_c$ | Toplam Aday | Uygun (`ELIGIBLE`) | Dışlanan ($< M_c$) | Durum |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `2017_Bodrum_Kos_M2.0` | `eq4-mugla-offshore-lowmag-v2` | `60 km` / `90 g` / `2.0` | `3.203` | **`3.187`** | `16` | Doğrulandı |
| `2017_Bodrum_Kos_M3.0` | `eq4-mugla-offshore-lowmag-v2` | `60 km` / `90 g` / `3.0` | `3.203` | **`465`** | `2.738` | Doğrulandı |
| `2020_Samos_Izmir_M3.5_R70km_v2` | `eq2-aegean-v1` | `70 km` / `90 g` / `3.5` | `190` | **`186`** | `4` | Sisam v2 doğrulandı |
| `2017_Lesvos_Midilli_M3.5` | `eq2-aegean-v1` | `60 km` / `90 g` / `3.5` | `53` | **`53`** | `0` | Doğrulandı |
| `2019_Denizli_Bozkurt_M3.5` | `eq2-aegean-v1` | `50 km` / `90 g` / `3.5` | `7` | **`7`** | `0` | Doğrulandı |
| **Toplam** | — | — | **`6.656`** | **`3.898`** | **`2.758`** | **%100 Uzlaştı** |

> `2017_Bodrum_Kos_M2.0` ve `2017_Bodrum_Kos_M3.0` aynı fiziksel depremin duyarlılık kohortlarıdır; 5 kohort **4 ayrı fiziksel ana şoku** temsil eder. Mesafe metriği `WGS84_HAVERSINE_KM`, veri hakkı `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`.
