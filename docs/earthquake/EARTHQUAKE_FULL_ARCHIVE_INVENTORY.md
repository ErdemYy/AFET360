# AFET360 — Deprem Tam Bilimsel Arşiv Envanteri (EQ-7R)

Bu belge yerel `.local/research/earthquake/` bilimsel arşivinin salt-okunur, eksiksiz ve SHA-256 doğrulamalı envanterini sunar. Hiçbir arşiv dosyası değiştirilmemiş veya uydurulmamıştır.

## 1. Tarihsel Katalog Snapshot'ları

| Snapshot | Dosya | Boyut (bayt) | SHA-256 (ilk 16) | Sağlayıcı Kaydı | İzinli (EMSC+USGS) | Lisans Dışı (ISC ham) | Kanonik Olay | Belirsiz Çift | Lisans / Kalıcılık |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `eq2-aegean-v1` | `eq2-aegean-v1/provider_records.ndjson` | 24.742.568 | `77f4fdd507f5a0e0` | 19.582 | 11.629 | 7.953 | 11.026 | 387 | EMSC `CC-BY-4.0` + USGS `Public Domain` persist; ISC `may_persist_isc=False` fail-closed |
| `eq4-mugla-offshore-lowmag-v1` | `eq4-mugla-offshore-lowmag-v1/provider_records.ndjson` | 57.955.370 | `817d6c54e4d26bb9` | 51.086 | 9.170 | 41.916 | 43.872 | 127 | Bilimsel yeniden üretilebilirlik için korundu (v2 ebeveyni) |
| `eq4-mugla-offshore-lowmag-v2` | `eq4-mugla-offshore-lowmag-v2/provider_records.ndjson` | 84.635.763 | `90646b2cf41412f5` | 72.729 | 30.813 | 41.916 | 48.934 | 146 | EMSC 17/17 yıllık kurtarma tam; ISC 2023–2026 bülten gecikmesi metadata'lı |
| `eq4-mugla-offshore-lowmag-v2` | `eq4-mugla-offshore-lowmag-v2/canonical_events.ndjson` | 46.344.960 | `348906de1166d7cb` | — | — | — | 48.934 | — | `reconcile_catalog` çıktısıyla 1:1 tutarlı |

> **Önemli Tekilleştirme Notu:** Aynı fiziksel deprem birden fazla snapshot içinde bulunabilir. Üç snapshot toplamı olan `103.832` (`11.026 + 43.872 + 48.934`) **bağımsız benzersiz deprem sayısı değildir**; snapshot-bazlı kanonik kayıt sayısıdır. Benzer şekilde `40.710` benzersiz sağlayıcı revizyonu, 3 snapshot genelindeki izinli EMSC+USGS kayıtlarının (`11.629 + 8.283 yeni / 887 paylaşımlı + 20.798 yeni / 10.015 paylaşımlı`) deterministik UUIDv5 tekilleştirmesidir.

## 2. Aktif Faylar ve Türetilmiş Bilimsel Çalışma Özetleri

| Alan | Dosya | Boyut (bayt) | SHA-256 (ilk 16) | Kapsam / Not |
| --- | --- | ---: | --- | --- |
| Aktif Faylar (`EQ-3`) | `faults/gem-gaf-v1/gem_active_faults_harmonized.geojson` | 10.622.730 | `37babb516edfac22` | `215` tamponlu Ege segmenti (`181` Ege AOI, `47` Muğla Açıkları), `430` geometri revizyonu, `CC-BY-SA-4.0` |
| Fay Pilot Özeti (`EQ-3`) | `faults/gem-gaf-v1/eq3_pilot_summary.json` | 8.311 | `5bc28300898474cc` | `11.026` Ege olayı için 2B WGS84 yakınlık (`32,16 s`) |
| Sismisite & GR (`EQ-4`) | `eq4_scientific_analytics_summary.json` | 78.029 | `85161e0f1bfe64a1` | Ege + Muğla v1 kohort analizleri |
| Sismisite v2 & MC (`EQ-4`) | `eq4_v2_reassessment_summary.json` & `eq4_gr_monte_carlo_validation.json` | 19.990 / 10.095 | `f18565bc6850755b` / `5fe0ffb39720e39f` | Muğla v2 yeniden değerlendirme + 3.600 sentetik Monte Carlo katalog |
| Kümelendirme (`EQ-5`) | `eq5_scientific_studies_summary.json` | 25.408 | `e09be886a9f88c08` | DBSCAN, Exact Prim HDBSCAN, ST-DBSCAN, KDE, Moran's I, `EQ-H3` |
| Artçı & Tehlike (`EQ-6`) | `eq6_scientific_studies_summary.json` | 62.691 | `6f5b0406850151a3` | 5 referans dizi/kohort (`Bodrum-Kos M2.0/M3.0`, `Samos`, `Lesvos`, `Denizli`), 3 GMM senaryosu, ESHM20 DOI metadata |
| EQ-7R Canlı Doğrulama | `eq7r_full_verification_summary.json` | Yerel çıktı | Yerel üretim | 28 tablo, 10 içerik checksum'ı, 63 canlı API, benchmark, backup/restore |
