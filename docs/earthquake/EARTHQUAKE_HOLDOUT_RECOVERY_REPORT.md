# AFET360 — Gerçek Retrospektif Holdout Kurtarma Raporu (EQ-BE1)

- **Değerlendirme Modu:** `RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT`
- **ETAS Semantiği:** `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD`
- **Zorunlu Bilimsel Bayraklar:** `fixed_origin_multistep_forecast = false`, `as_of_eligible = false`, `research_only = true`, `official_warning = false`, `official_early_warning = false`
- **Pencere Semantiği:** Eğitim `[0.1, 30.0]` gün (kapalı) · Değerlendirme `(30.0, 90.0]` gün (sol yarı-açık; tam `t = 30.0` sınır olayı eğitime dahildir, değerlendirmeye sızmaz).

---

## 1. Neden Eski EQ-6 Arşiv Özetleri Doğrudan Aktarılmadı?

`.local/research/earthquake/eq6_scientific_studies_summary.json` içindeki eski değerlendirme özetleri `INCOMPATIBLE_SCHEMA` olarak sınıflandırılmıştır; çünkü EQ-7R sözleşmesinde zorunlu kılınan `etas_evaluation_semantics` ve `fixed_origin_multistep_forecast` alanlarını içermemektedir. Bunun yerine, doğrulanmış yerel katalog kesitleri (`eq2-aegean-v1` ve `eq4-mugla-offshore-lowmag-v2`) üzerinde mevcut `evaluate_models_chronologically()` bilimsel motoru ile **`REPRODUCIBLE_LOCAL_RECOMPUTATION`** kapsamında `5` gerçek retrospektif holdout değerlendirmesi üretilip `science.earthquake_model_evaluations` tablosuna kalıcılaştırılmıştır.

---

## 2. Kalıcılaştırılan 5 Retrospektif Holdout Değerlendirmesi

| Kohort (`sequence_key`) | Fiziksel Ana Şok | Snapshot | $M_c$ | Eğitim `[0.1, 30]` | Eval `(30, 90]` | Omori Durumu | ETAS Durumu | En İyi Model (LL) |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `2017_Bodrum_Kos_M2.0` | 2017 Bodrum–Kos $M_w$ 6.6 (duyarlılık kohortu) | `eq4-mugla-offshore-lowmag-v2` | `2.0` | `2.456` | `512` | `BOUNDARY_SOLUTION` | `VALID_SUBCRITICAL` | `TEMPORAL_ETAS` |
| `2017_Bodrum_Kos_M3.0` | 2017 Bodrum–Kos $M_w$ 6.6 | `eq4-mugla-offshore-lowmag-v2` | `3.0` | `376` | `46` | `BOUNDARY_SOLUTION` | `VALID_SUBCRITICAL` | `TEMPORAL_ETAS` |
| `2020_Samos_Izmir_M3.5_R70km_v2` | 2020 Sisam–İzmir $M_w$ 7.0 | `eq2-aegean-v1` | `3.5` | `132` | `14` | `VALID` | `REJECTED_SUPERCRITICAL` | `OMORI_UTSU` |
| `2017_Lesvos_Midilli_M3.5` | 2017 Midilli $M_w$ 6.3 | `eq2-aegean-v1` | `3.5` | `43` | `5` | `VALID` | `REJECTED_SUPERCRITICAL` | `OMORI_UTSU` |
| `2019_Denizli_Bozkurt_M3.5` | 2019 Denizli–Bozkurt $M_w$ 6.0 | `eq2-aegean-v1` | `3.5` | `5` | `1` | `INSUFFICIENT_SAMPLE` | `INSUFFICIENT_SAMPLE` | `POISSON` |

> **Önemli Tekilleştirme Notu:** `2017_Bodrum_Kos_M2.0` ve `2017_Bodrum_Kos_M3.0` aynı fiziksel depremin farklı büyüklük eşiği duyarlılık kohortlarıdır; 5 kohort **4 ayrı fiziksel deprem dizisini** (Bodrum–Kos, Sisam–İzmir, Midilli, Denizli–Bozkurt) temsil eder.

---

## 3. Sızıntı Denetimi ve Bilimsel Sınırlar

- **Kronolojik Sızıntı Koruması:** `assert_no_chronological_leakage()` ve `recovery.py` zarf doğrulaması `train_end <= eval_start` koşulunu fail-closed denetler; `t = 30.0` sınır olayı yalnız eğitime gider.
- **Süperkritik ETAS Koruması:** Sisam–İzmir ve Midilli için `REJECTED_SUPERCRITICAL` statüsü ve `etas_eval_ll = null` değeri korunmuştur; süperkritik modeller başarılı model olarak yeniden sınıflandırılmamıştır.
- **Yetersiz Örneklem Koruması:** Denizli–Bozkurt (`N = 7`, `train = 5`, `eval = 1`) için `INSUFFICIENT_SAMPLE` statüsü korunmuştur.
- **Yorum Sınırı:** Bu sonuçlar gözden geçirilmiş tarihsel kataloglar üzerinde **retrospektif koşullu bir-adım olasılık** değerlendirmesidir; prospektif deprem öngörüsü başarısı değildir ve `EQ-H4` hipotez statüsü otomatik yükseltilmemiştir.
