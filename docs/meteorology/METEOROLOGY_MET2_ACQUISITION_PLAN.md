# AFET360 — MET-2 Tarihsel Şiddetli Hava Olayları Envanteri Edinim Planı

**Durum:** Hazırlık ve fizibilite planı (MET-2 henüz başlatılmamıştır; kullanıcı onayı bekler).

| Kaynak | Kapsam | Erişim / Lisans Durumu | Tahmini Maliyet | MET-2 Politikası |
| --- | --- | --- | --- | --- |
| **MGM Yıllık Meteorolojik Afet Raporları (2024–2025)** | 81 il toplu istatistik (`MAbis`/`FEVK`) | `PUBLIC_VIEW_ONLY_NO_BULK` / `LICENSE_REVIEW_REQUIRED` | `~5–20 MiB` PDF (manuel referans) | Yalnız toplu istatistik referansı (`is_aggregate_summary=true`); asla olay koordinatı/tarihi uydurulmaz |
| **AFAD TABB Afet Envanteri** | 81 il etki kayıtları | `LICENSE_REVIEW_REQUIRED` | `~10–30 MiB` | Resmî kurum izni/lisans teyidi olmadan toplu çekim yapılmaz |
| **ESSL ESWD** | Türkiye hortum, dolu (`>=2 cm`), şiddetli rüzgâr, yoğun yağış (`QC0–QC2`) | `LICENSE_REVIEW_REQUIRED` (ücretsiz `<=25` kayıt sınırı) | `~1–10 MiB` (anlaşma ile) | 25 kayıt sınırı tekrarlı sorguyla bypass edilmez; yalnız resmî ESSL anlaşması ile toplu extract |
| **Açık Akademik Envanterler** | Kahraman & Markowski (2014) hortum, Kahraman et al. (2016) dolu vb. | Yayın lisansına tabi (açık ek tablolar) | `<5 MiB` | Yayın DOI + revizyon + raporlama yanlılığı metadata'sıyla kaynak bazlı kayıt |

## Açık Engeller ve Kabul Kriterleri
1. Kaynak düzeyi kayıtlar (`EventSourceRecordContract`) ile kanonik fiziksel olaylar (`CanonicalExtremeEventContract`) kesin ayrılır; çok ilçeli tek fırtına tek kanonik olay olarak uzlaştırılır.
2. `UNKNOWN` tarih hassasiyetinde zaman damgası `null` kalır; doğrulanmamış bağımsız olay sayısı `NULL` tutulur.
3. MGM MEVBİS (`PURCHASE_REQUIRED`), MGM radar/yıldırım ve MeteoUYARI kısıtlamaları MET-2'de de korunur.
