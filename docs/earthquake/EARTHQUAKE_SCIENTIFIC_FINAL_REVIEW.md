# AFET360 — Deprem Modülü Nihai Bilimsel Değerlendirme (EQ-0..EQ-7)

Bu belge EQ-0'dan EQ-7'ye kadar yürütülen tüm deprem araştırmalarının bilimsel bulgularını, hipotez durumlarını ve kabul edilmiş sınırlamalarını özetler.

## 1. Araştırma Hipotezleri Özeti (EQ-H1 .. EQ-H5)

| Hipotez | Faz | Durum | Özet Bilimsel Kanıt |
| --- | --- | --- | --- |
| `EQ-H1` (Çok kaynaklı katalog uzlaştırma tutarlılığı) | EQ-2 | `NOT_YET_PROVEN` | `eq2-aegean-v1` (19.582→11.026 kanonik, 387 belirsiz); yerel AFAD/KOERI kaynakları lisans/HTTPS engeli nedeniyle kapalı olduğundan tam ulusal çapraz doğrulama yapılamamıştır. |
| `EQ-H2` (Düşük magnitüd tamlık ve b-değeri kararlılığı) | EQ-4 | `PARTIALLY_SUPPORTED` | `eq4-mugla-offshore-lowmag-v2` (72.729→48.934 kanonik, EMSC 17/17 yıllık pencere tam), Tinti–Mulargia ayrık MLE ve 3.600 sentetik Monte Carlo katalog ile doğrulandı; ancak ISC 2023–2026 bülten gecikmesi ve mekânsal Mc heterojenliği nedeniyle tam destek yerine kısmi destek verildi. |
| `EQ-H3` (Fay–küme mekânsal yakınlığı) | EQ-5 | `PARTIALLY_SUPPORTED` | Dizi düzeyinde (`n=58`) Poisson boş modelinde `p=0.0080`, arka plan gürültü modelinde `p=0.0819`; 2B yüzey izi mesafesi tektonik nedensellik kanıtı değildir. |
| `EQ-H4` (Artçı sönüm ve koşullu ETAS üstünlüğü) | EQ-6 | `PARTIALLY_SUPPORTED` | 2017 Bodrum–Kos (`M >= 3.0`) dizisinde kronolojik koşullu tek-adım olabilirlik değerlendirmesinde Zamansal ETAS ve Omori–Utsu, homojen Poisson tabanını anlamlı ölçüde aşmıştır; `as_of_eligible=false` ve çok adımlı sabit-başlangıç tahmini değildir (`fixed_origin_multistep_forecast=false`). |
| `EQ-H5` (GMM/PSHA referans kaya senaryosu) | EQ-6 | `RESEARCH_SCENARIO_ONLY` | Akkar–Sandıkkaya–Bommer (2014) `R_JB` referans kaya (`Vs30=800 m/s`) senaryosu `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` olarak işaretlenmiştir; ESHM20 DOI metadata doğrulandı, EFEHR portalı `BLOCKED_TLS_CHAIN` nedeniyle erişilemezdir. |

## 2. EQ-6 Review Resolution Bilimsel Sertleştirmeleri (Doğrulandı)

1. `ScientificEvaluationRun` üzerinde `etas_evaluation_semantics = "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"` ve `fixed_origin_multistep_forecast = False` açıkça kodlandı; bitişik eğitim/değerlendirme sınırında `(e1, e2]` yarı-açık aralığı ile sınır olayının çift sayılması engellendi.
2. `GroundMotionScenario` üzerinde `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` ve `is_illustrative_parametric_distances = True` eklendi; eksik girdide `INSUFFICIENT_GROUND_MOTION_INPUTS` korunur.
3. `ClusteringConfiguration` üzerinde `approximation_status` (`EXACT_PRIM_MST` / `APPROXIMATE_SPARSE_KNN_MST`) eklendi.

## 3. Bilimsel Sınırlar (Değişmez)

- Resmî deprem erken uyarısı (`official_early_warning = false`) veya deterministik deprem tahmini üretilmez.
- Hiçbir çıktı `as_of_eligible = true` iddia etmez; sentetik ve gerçek veriler kesin olarak ayrılmıştır.
- Bloklu kaynaklar (AFAD, KOERI, MTA, EFEHR portalı) atlatılmaz; tüm açık kaynaklar (USGS, EMSC, ISC, GEM GAF-DB `CC-BY-SA-4.0`, ESHM20 DOI `CC-BY-4.0`) atıf ve lisans metadata'sı ile sunulur.
