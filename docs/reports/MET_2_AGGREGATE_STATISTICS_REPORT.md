# AFET360 — MET-2 Kurumsal Toplu İstatistikler Raporu (MGM Aggregate Summaries)

**Tarih:** 2026-12-16 · **Tablo:** `meteorology.meteorology_aggregate_statistics` (`is_aggregate_summary = TRUE`, `can_generate_event_level_records = FALSE`).

## 1. Doğrulanmış MGM Yıllık Meteorolojik Afet Toplamları (Referans Özeti)
| Stat ID | Yayın Yılı | Rapor Dönemi | Kategori | Ulusal Toplam | Metodoloji ve Karşılaştırılabilirlik Sınırı |
| --- | ---: | --- | --- | ---: | --- |
| `mgm_annual_total_2023` | `2024` | `2023` | `ALL_METEOROLOGICAL_DISASTERS_MABIS_FEVK` | `1.475` | 1940–2023 dönemi en yüksek kayıtlı toplam; gözlem/raporlama kapsamı dönem içinde değişmiştir |
| `mgm_annual_total_2025` | `2026` | `2025` | `ALL_METEOROLOGICAL_DISASTERS_MABIS_FEVK` | `1.011` | `%27` fırtına, `%23` şiddetli yağış/sel, `%17` dolu, `%11` kar, `%7` don, `%5` yıldırım, `%2` hortum |

## 2. Değişmez Ayrım Kuralları
- MGM toplu yıllık sayıları asla bireysel olay kaydına (`meteorology_extreme_events`) dönüştürülmez (`CHECK (source_is_aggregate_summary = FALSE)` veritabanı kısıtıyla engellenmiştir).
- İl/ulusal toplam sayılardan il merkezine uydurma koordinat yerleştirilmez ve toplu yıllık sayılar olay düzeyi katalog kayıtlarıyla toplanarak birleşik olay sayısı oluşturulmaz.
