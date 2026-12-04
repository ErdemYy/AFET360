# AFET360 — Deprem Yetenek Matrisi (EQ-7)

Bu tablo `GET /api/v1/earthquakes/capabilities` ucunun döndürdüğü 23 bilimsel yetenek ve 9 kaynak kapısının kanonik referansıdır.

## EQ-FI arayüz kapsamı

82 salt okunur GET, sözleşme envanteridir. Yöntem/yetenek sayısı 23 backend kayıt sınıfıdır. Kullanıcıya bağlı yollar ve ürün sınırları [EQ-FI entegrasyon kaydında](EARTHQUAKE_FINAL_FRONTEND_INTEGRATION.md) gösterilir. Frontend ürün envanteri, ESHM20 sayısal kaynağını eski portalın TLS kapısından ayrı sunar. Bilimsel hipotez statüleri korunur.

## EQ-9 doğrulaması

Canlı deprem OpenAPI yol/yöntem seti ve kalıcı yetenek kapsamı doğrulandı. Yerel ve kamuya açık ürün ayrımı, hipotez statüleri ve kaynak hakları korunur. [Nihai yetenek envanteri](EARTHQUAKE_FINAL_MODULE_INVENTORY.md) · [Kısıt sicili](EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)

## 1. 23 Bilimsel Yetenek Durumu

| # | Yetenek Anahtarı | Durum (`status`) | Kapsam / Bilimsel Sınır |
| --- | --- | --- | --- |
| 1 | `earthquake_catalogue` | `IMPLEMENTED_AND_VALIDATED` | `eq2-aegean-v1` (11.026), `eq4-mugla-offshore-lowmag-v1` (43.872), `eq4-mugla-offshore-lowmag-v2` (48.934; varsayılan frontend Muğla snapshot'ı) |
| 2 | `reconciliation` | `IMPLEMENTED_AND_VALIDATED` | Çok kaynaklı kanonik eşleştirme (`EQ-H1=NOT_YET_PROVEN`) |
| 3 | `active_faults` | `IMPLEMENTED_AND_VALIDATED` | GEM GAF-DB `gem-gaf-db-harmonized-v1` (215 segment, `CC-BY-SA-4.0`) |
| 4 | `fault_proximity` | `IMPLEMENTED_AND_VALIDATED` | 2B WGS84 yüzey izi mesafesi (`2D_SURFACE_TRACE_ONLY`, nedensellik kanıtı değil) |
| 5 | `mc_analysis` | `IMPLEMENTED_AND_VALIDATED` | MAXC, MBS, GFT + `15` mekânsal hücre + EQ-BE2 `30` örtüşmesiz zamansal $M_c(t)$ penceresi (`EQ-H2=PARTIALLY_SUPPORTED`) |
| 6 | `gutenberg_richter` | `IMPLEMENTED_AND_VALIDATED` | `AKI_UTSU` (`3` snapshot) + EQ-BE2 `TINTI_MULARGIA_DISCRETE` ayrık MLE (`3` snapshot kalıcı DB) |
| 7 | `dbscan` | `IMPLEMENTED_AND_VALIDATED` | Jeodezik mesafe matrisi ile uzamsal kümelendirme |
| 8 | `exact_hdbscan` | `IMPLEMENTED_AND_VALIDATED` | `N <= 2500` için `EXACT_PRIM_MST` (`ARI = 1.0000`) |
| 9 | `approximate_hdbscan` | `RESEARCH_ONLY` | `N > 2500` için `APPROXIMATE_SPARSE_KNN_MST` (EQ-BE2: `11.026` Ege olayı kalıcı DB, `N=2000` doğrulama `ARI=0.9850` / `AMI=0.9897`) |
| 10 | `st_dbscan` | `IMPLEMENTED_AND_VALIDATED` | Mekânsal-zamansal kümelendirme (`107` küme, `6.834` gürültü, max `928`, `11.026` üyelik; EQ-BE1 kalıcı volume üzerinde doğrulandı) |
| 11 | `kde` | `RESEARCH_ONLY` | Eşit-alanlı jeodezik KDE (`events_per_km2_per_year`) |
| 12 | `morans_i` | `IMPLEMENTED_AND_VALIDATED` | Global mekânsal otokorelasyon (`120 km` & `KNN-8`) |
| 13 | `gardner_knopoff` | `IMPLEMENTED_AND_VALIDATED` | Pencere tabanlı ayrıştırma (declustering) |
| 14 | `zaliapin_ben_zion` | `RESEARCH_ONLY` | En yakın komşu uzay-zaman-büyüklük ayrıştırması |
| 15 | `reasenberg` | `FEASIBILITY_ONLY` | Fizibilite belgeli; üretim uygulanmadı |
| 16 | `omori_utsu` | `RESEARCH_ONLY` | Modified Omori–Utsu MLE artçı sönüm modeli + EQ-BE4 ortak NHPP bootstrap eğri belirsizliği (`4` geçerli kohort `60/60`, Denizli `INSUFFICIENT_SAMPLE`) & 16-durumlu duyarlılık ızgarası |
| 17 | `bath_law` | `RESEARCH_ONLY` | Yalnızca betimsel (`DESCRIPTIVE_ONLY`) |
| 18 | `poisson_baseline` | `IMPLEMENTED_AND_VALIDATED` | Homojen Poisson taban karşılaştırması |
| 19 | `temporal_etas` | `RESEARCH_ONLY` | `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD` (`as_of_eligible=false`) |
| 20 | `spatiotemporal_etas` | `FEASIBILITY_ONLY` | Fizibilite belgeli; ileri faz araştırmasına erteli |
| 21 | `gmm` | `RESEARCH_ONLY` | Akkar–Sandıkkaya–Bommer (2014) `R_JB`, `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` |
| 22 | `psha` | `RESEARCH_ONLY (PARTIAL_PRODUCT_COVERAGE)` | ESHM20 `efehr-services.ethz.ch` strict TLS (`CC-BY-4.0`, `Vs30=800 m/s`): `252` doğrulanmış sayısal eğri (`PGA`, `SA(0.20s)`, `SA(1.00s)`) + `8` yerli `0.1°` COG (`PGA` & `SA(0.20s)` × `475`/`2475` yıl); `SA(1.00s)` harita ETH Zürich 5xx `BLOCKED`; legacy `hazard.efehr.org` `BLOCKED_TLS_CHAIN` |
| 23 | `official_early_warning` | `NOT_IMPLEMENTED` | Bilimsel ve yasal sınır gereği uygulanmaz (`official_early_warning=false`) |

## 2. Kaynak Lisans ve Erişim Kapıları (9)

| Kaynak | Durum |
| --- | --- |
| `usgs_neic` | `OPEN_PUBLIC_DOMAIN_NET_US_ONLY` |
| `emsc` | `OPEN_CC_BY_4_0` |
| `isc` | `ACADEMIC_CITATION_REQUIRED_BULLETIN_LAG_2023_2026` |
| `gem_gaf_db` | `OPEN_CC_BY_SA_4_0` |
| `eshm20_doi` | `METADATA_VERIFIED_CC_BY_4_0` |
| `afad` | `BLOCKED_RIGHTS_UNKNOWN` |
| `koeri` | `BLOCKED_NO_HTTPS` |
| `mta` | `BLOCKED_REDISTRIBUTION_RESTRICTED` |
| `efehr_portal` | `BLOCKED_TLS_CHAIN` |
| `efehr_services_ethz_rest` | `VERIFIED_STRICT_TLS_CC_BY_4_0` |
